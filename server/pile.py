"""La pile de cartes à noter : quelles pages on propose, et dans quel ordre.

C'est le premier réglage que chacun fait lui-même (« Autre », puis « Réglages »). On choisit :
  - ses catégories (aucune choisie : toutes) ;
  - une, deux ou trois règles : les plus connues, presque un résultat, au hasard.

La même règle vaut pour tout le monde. L'ordre ne dépend ni des notes déjà données, ni de l'âge, ni du
sexe, ni de la nationalité, ni de la ville. Et chaque carte dit quelle règle l'a amenée là.
"""
from __future__ import annotations

import datetime
import random
import re

from . import topics
from .db import ApiError, iso, now

DECK = 20               # cartes envoyées en une fois
REACH = 60              # « les plus connues » : on tire au hasard parmi les 60 plus connues qui restent
SKIP_MAX = 500          # cartes passées qu'on accepte d'écarter en une demande

# known : les pages les plus lues de Wikipédia (leur rang est dans seed.json).
# near  : les pages à qui il manque quelques notes pour montrer un premier résultat.
# any   : n'importe quelle page, même peu connue.
RULES = ("known", "near", "any")
# Sur 10 cartes, combien pour chaque règle, selon celles qu'on a choisies.
SHARES = {
    ("known", "near", "any"): (6, 3, 1),
    ("known", "near"): (7, 3),
    ("known", "any"): (8, 2),
    ("near", "any"): (7, 3),
    ("known",): (10,), ("near",): (10,), ("any",): (10,),
}


# ---------------------------------------------------------------- le réglage

def _of(account: dict) -> tuple:
    """(catégories, règles) de la personne. Sans réglage : toutes les catégories et les trois règles."""
    kept = account.get("pile") or {}
    return kept.get("groups") or [], tuple(kept.get("rules") or RULES)


def view(account: dict) -> dict:
    groups, rules = _of(account)
    return {"groups": groups, "rules": list(rules), "shares": dict(zip(rules, SHARES[rules])),
            "known": {kind: list(ids) for kind, ids in topics.GROUPS.items()}, "all_rules": list(RULES)}


def choose(db, account: dict, value: dict) -> dict:
    groups, rules = value.get("groups"), value.get("rules")
    every = [g for ids in topics.GROUPS.values() for g in ids]
    if not isinstance(groups, list) or not isinstance(rules, list) or not rules \
            or any(g not in every for g in groups) or any(r not in RULES for r in rules):
        raise ApiError(400, "pile", "Choisissez des catégories de la liste, et au moins une règle.")
    kept = []
    for ids in topics.GROUPS.values():          # toutes les catégories d'une famille : c'est comme aucune
        mine = [g for g in ids if g in groups]
        kept += mine if len(mine) < len(ids) else []
    pile = {"groups": kept, "rules": [r for r in RULES if r in rules]}
    default = pile == {"groups": [], "rules": list(RULES)}
    db.accounts.update_one({"_id": account["_id"]}, {"$unset": {"pile": ""}} if default else {"$set": {"pile": pile}})
    return view({} if default else {"pile": pile})


# ------------------------------------------------------------------ la pile

def _draw(db, query: dict, rule: str) -> list:
    """Les pages qu'une règle propose, dans l'ordre où elle les propose."""
    if rule == "known":
        found = list(db.topics.find(dict(query, seed={"$exists": True})).sort("seed", 1).limit(REACH))
        random.shuffle(found)
    elif rule == "near":        # celles à qui il manque le moins de notes d'abord ; à égalité, au hasard
        found = list(db.topics.find(dict(query, **{"stats.n": {"$gt": 0, "$lt": topics.MIN_NOTES}}))
                     .sort("stats.n", -1).limit(REACH))
        random.shuffle(found)
        found.sort(key=lambda t: -t["stats"]["n"])
    else:
        found = list(db.topics.aggregate([{"$match": query}, {"$sample": {"size": DECK}}]))
    return found


def _mix(db, query: dict, rules: tuple) -> list:
    """[(page, règle)] : les règles choisies, chacune selon sa part, bien réparties. Une règle qui n'a plus
    rien laisse sa place aux autres ; si aucune n'a plus rien, la suite est tirée au hasard."""
    parts, piles = dict(zip(rules, SHARES[rules])), {rule: _draw(db, query, rule) for rule in rules}
    given, seen, out = dict.fromkeys(parts, 0), set(), []
    while len(out) < DECK:
        ready = [rule for rule in rules if piles[rule]]
        if not ready:
            if "any" in piles:
                break
            piles, parts, given = {"any": _draw(db, query, "any")}, {"any": 10}, {"any": 0}
            rules = ("any",)
            continue
        # La règle la plus en retard sur sa part donne la carte suivante.
        rule = max(ready, key=lambda r: parts[r] * (len(out) + 1) - 10 * given[r])
        page = piles[rule].pop(0)
        if page["_id"] not in seen:
            seen.add(page["_id"])
            given[rule] += 1
            out.append((page, rule))
    return out


def deck(db, account: dict, lang: str, kind: str = "people", group: str = "", skip=None) -> dict:
    """Des sujets que la personne n'a pas encore notés, à noter un par un.

    group : une catégorie demandée sur le moment ; sinon, celles de son réglage.
    skip : les cartes que la personne vient de passer. Rien n'en est gardé : c'est son
    navigateur qui s'en souvient, le temps de la visite, pour qu'elles ne reviennent pas tout de suite."""
    kind = kind if kind in topics.KINDS else "people"
    group = group if group in topics.GROUPS[kind] else ""
    groups, rules = _of(account)
    mine = [g for g in groups if g in topics.GROUPS[kind]]
    skip = [q for q in (skip if isinstance(skip, list) else [])
            if isinstance(q, str) and re.fullmatch(r"Q[1-9][0-9]{0,11}", q)][:SKIP_MAX]
    rated = [r["topic"] for r in db.ratings.find({"account": account["_id"]}, {"topic": 1})]
    scope = topics.scope(kind, group or mine)
    query = dict(scope, _id={"$nin": rated + skip})
    passed = db.topics.count_documents(dict(scope, _id={"$in": skip, "$nin": rated})) if skip else 0
    return {"kind": kind, "group": group, "skipped": passed, "mine": mine, "rated": len(rated),
            "known": topics.groups_there(db, kind), "left": db.topics.count_documents(query),
            "cards": [dict(topics.row_view(t, lang), why=rule) for t, rule in _mix(db, query, rules)]}


# ---------------------------------------------------------- revoir ses notes

def review(db, account: dict, lang: str, start: str = "") -> dict:
    """Les sujets que la personne a déjà notés, ceux qu'elle n'a pas revus depuis le plus longtemps d'abord.

    Chaque carte dit quand la note a été donnée, jamais laquelle : une note ne se montre plus à personne,
    même pas à qui l'a donnée. start : le début de la visite (donné par la première réponse) ; ce qui a été
    revu depuis ne revient pas, donc on arrive au bout."""
    moment = now()
    if re.fullmatch(r"[0-9]{13}", start or ""):
        moment = min(moment, datetime.datetime.fromtimestamp(int(start) / 1000, datetime.timezone.utc))
    query = {"account": account["_id"], "$or": [{"seen": {"$exists": False}}, {"seen": {"$lt": moment}}]}
    rows = list(db.ratings.find(query, {"topic": 1, "at": 1}).sort([("seen", 1), ("at", 1)]).limit(DECK))
    pages = {t["_id"]: t for t in db.topics.find({"_id": {"$in": [r["topic"] for r in rows]}})}
    return {"start": str(int(moment.timestamp() * 1000)), "left": db.ratings.count_documents(query), "skipped": 0,
            "cards": [dict(topics.row_view(pages[r["topic"]], lang, True), given=iso(r["at"]))
                      for r in rows if r["topic"] in pages]}


def keep(db, account: dict, qid: str) -> None:
    """« Je garde ma note » : elle ne change pas, on retient seulement qu'elle a été revue, et quand."""
    db.ratings.update_one({"account": account["_id"], "topic": qid}, {"$set": {"seen": now()}})
