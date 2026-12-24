"""La pile de cartes à noter : quelles pages on propose, et dans quel ordre.

C'est le premier réglage que chacun fait lui-même (« Autre », puis « Réglages »). On choisit :
  - ses catégories (aucune choisie : toutes) ;
  - pour les personnalités : en vie, disparues ou les deux, et un pays si l'on veut.
    L'année du décès vient de Wikidata ; le pays, de la fiche Wikipédia (server/ia.py) ;
  - une, deux ou trois règles : les plus connues, presque un résultat, au hasard.

La même règle vaut pour tout le monde. L'ordre ne dépend ni des notes déjà données, ni de l'âge, ni du
sexe, ni de la nationalité, ni de la ville. Et chaque carte dit quelle règle l'a amenée là.

L'équipe choisit la liste de départ et son ordre (seed.json, tools/pile_*.txt). La recherche ouvre toutes les autres pages de
Wikipédia.
"""
from __future__ import annotations

import random
import re

from . import topics
from .countries import COUNTRIES
from .db import ApiError

DECK = 20               # cartes envoyées en une fois
REACH = 60              # « les plus connues » : on tire au hasard parmi les 60 plus connues qui restent
# Jamais proposées, même au hasard et même si quelqu'un a ouvert leur page : des personnes connues comme victimes, qu'on ne
# met pas sous les yeux des gens pour les noter. Leur page se trouve toujours par la recherche.
NEVER = ("Q130240908", "Q2313220", "Q112175271")
SKIP_MAX = 500          # cartes passées qu'on accepte d'écarter en une demande

# known : ce qui a fait parler en 2026 (presse, web, Wikipédia), puis les autres pages les plus lues de Wikipédia ; les pays, en dernier. Leur
#         rang est dans seed.json (tools/pile_premiers.txt et tools/pile_sujets.txt, puis tools/pile_topics.py).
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


def _who(account: dict) -> tuple:
    """(en vie ou disparues, pays) : quelles personnalités la personne veut voir. Sans réglage : toutes."""
    kept = account.get("pile") or {}
    life, country = kept.get("life"), kept.get("country")
    return life if life in topics.LIVES else "", country if country in COUNTRIES else ""


def _people(life: str, country: str) -> dict:
    """La recherche en base qui correspond à ce tri. Une page sans pays connu ne sort pas quand on en choisit un."""
    query = dict(topics.LIVES.get(life) or {})
    if country:
        query["countries"] = country
    return query


def countries_there(db) -> list:
    """Les pays qu'on peut choisir : ceux d'au moins une personnalité, les plus fournis d'abord."""
    found = db.topics.aggregate([{"$match": {"countries": {"$exists": True, "$ne": []}, "closed": None}},
                                 {"$unwind": "$countries"}, {"$group": {"_id": "$countries", "n": {"$sum": 1}}}])
    return [{"id": c["_id"], "n": c["n"]} for c in sorted(found, key=lambda c: (-c["n"], c["_id"]))
            if c["_id"] in COUNTRIES]


def view(db, account: dict) -> dict:
    groups, rules = _of(account)
    life, country = _who(account)
    return {"groups": groups, "rules": list(rules), "shares": dict(zip(rules, SHARES[rules])),
            "life": life, "country": country, "countries": countries_there(db),
            "known": {kind: list(ids) for kind, ids in topics.GROUPS.items()}, "all_rules": list(RULES)}


def choose(db, account: dict, value: dict) -> dict:
    groups, rules = value.get("groups"), value.get("rules")
    life, country = value.get("life") or "", value.get("country") or ""
    every = [g for ids in topics.GROUPS.values() for g in ids]
    if not isinstance(groups, list) or not isinstance(rules, list) or not rules \
            or any(g not in every for g in groups) or any(r not in RULES for r in rules) \
            or life not in ("",) + tuple(topics.LIVES) or country not in ("",) + COUNTRIES:
        raise ApiError(400, "pile", "Choisissez des catégories de la liste, et au moins une règle.")
    kept = []
    for ids in topics.GROUPS.values():          # toutes les catégories d'une famille : c'est comme aucune
        mine = [g for g in ids if g in groups]
        kept += mine if len(mine) < len(ids) else []
    pile = {"groups": kept, "rules": [r for r in RULES if r in rules], "life": life, "country": country}
    default = pile == {"groups": [], "rules": list(RULES), "life": "", "country": ""}
    db.accounts.update_one({"_id": account["_id"]}, {"$unset": {"pile": ""}} if default else {"$set": {"pile": pile}})
    return view(db, {} if default else {"pile": pile})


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
    life, country = _who(account) if kind == "people" else ("", "")
    scope = dict(topics.scope(kind, group or mine), **_people(life, country))
    query = dict(scope, _id={"$nin": rated + skip + list(NEVER)})
    passed = db.topics.count_documents(dict(scope, _id={"$in": skip, "$nin": rated})) if skip else 0
    return {"kind": kind, "group": group, "skipped": passed, "mine": mine, "rated": len(rated),
            "life": life, "country": country,
            "known": topics.groups_there(db, kind), "left": db.topics.count_documents(query),
            "cards": [dict(topics.row_view(t, lang), why=rule) for t, rule in _mix(db, query, rules)]}
