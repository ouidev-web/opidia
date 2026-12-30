"""« Mes enregistrements » : les pages qu'une personne garde pour y revenir. Un sujet, une personnalité ou un article.

Ils sont rangés dans son compte (saved), comme ses réglages : elle seule les voit, et ils s'effacent avec le compte.
Avec un sujet, on garde l'avis général du jour de l'ajout (was) : la liste dit s'il a changé depuis.
Enregistrer une page n'est pas la noter : rien n'en est compté, aucun résultat ni aucun classement n'en dépend.
"""
from __future__ import annotations

import datetime

from . import posts, topics
from .db import ApiError, iso, now

MOST = 200              # pages enregistrées par une personne, au plus
KINDS = ("topic", "link")


def _mine(account: dict) -> list:
    return [s for s in (account or {}).get("saved") or [] if isinstance(s, dict) and s.get("kind") in KINDS]


def keys(account: dict) -> list:
    """Ce que l'app garde en mémoire pour dessiner les signets : « topic|Q42 », « link|… »."""
    return ["%s|%s" % (s["kind"], s["id"]) for s in _mine(account)]


def _word(row: dict):
    """L'avis général tel qu'il est publié ; None tant qu'il manque des notes."""
    return {"median": row["median"], "split": row["split"]} if row["open"] else None


def _before(back) -> dict:
    """« Annuler » un retrait : la date et l'avis général que la page avait dans la liste, tels que keep les avait rendus. Le reste est ignoré."""
    if not isinstance(back, dict) or not isinstance(back.get("since"), str):
        return {}
    try:
        at = datetime.datetime.fromisoformat(back["since"].replace("Z", "+00:00"))
    except ValueError:
        return {}
    was = back.get("was")
    known = isinstance(was, dict) and type(was.get("median")) is int and was["median"] in topics.VALUES and isinstance(was.get("split"), bool)
    return {"at": at, "was": {"median": was["median"], "split": was["split"]} if known else None} if at.tzinfo and at <= now() else {}


def keep(db, account: dict, kind, item_id, on, back=None) -> dict:
    """Enregistre une page, ou la retire. Une page fermée ou retirée ne s'enregistre pas. Deux fois le même geste : une seule ligne, avec sa première date.
    Chaque geste ne touche que sa ligne : deux envois au même instant ne s'effacent pas l'un l'autre.
    Un retrait rend ce qu'il enlève (back) ; renvoyé avec « on », il remet la page à sa place, avec l'avis général du jour où elle avait été ajoutée."""
    if kind not in KINDS or not isinstance(item_id, str):
        raise ApiError(400, "item", "Élément inconnu.")
    me, page, gone = {"_id": account["_id"]}, {"kind": kind, "id": item_id}, None
    if on:
        if kind == "topic":
            was = _word(topics.row_view(topics.opened(db, item_id), "fr"))
        else:
            posts._visible(db, "link", item_id)
            was = None
        free = {"saved": {"$not": {"$elemMatch": page}}, "saved.%d" % (MOST - 1): {"$exists": False}}
        db.accounts.update_one(dict(me, **free), {"$push": {"saved": dict(dict(page, at=now(), was=was), **_before(back))}})
    else:
        old = db.accounts.find_one_and_update(me, {"$pull": {"saved": page}}, {"saved": 1})
        db.accounts.update_one(dict(me, saved=[]), {"$unset": {"saved": ""}})          # la dernière page retirée, il n'en reste rien
        gone = next(({"since": iso(s["at"]), "was": s.get("was")} for s in _mine(old) if (s["kind"], s["id"]) == (kind, item_id)), None)
    kept = keys(db.accounts.find_one(me, {"saved": 1}))
    if on and "%s|%s" % (kind, item_id) not in kept:
        raise ApiError(409, "saved_full", "Votre liste est pleine. Retirez une page d'abord.")
    return {"saved": bool(on), "keys": kept, "back": gone}


def mine(db, account: dict, lang: str, top=None) -> dict:
    """La liste, de la page enregistrée le plus récemment à la plus ancienne. Une page fermée ou retirée depuis n'y est plus montrée.
    top : les premières seulement, pour l'aperçu du profil ; n dit combien il y en a en tout. rated : la personne a donné une note
    (« Pas d'avis » n'en est pas une)."""
    saved = sorted(_mine(account), key=lambda s: s["at"], reverse=True)

    def ids(kind, among):
        return [s["id"] for s in among if s["kind"] == kind]
    there = {("topic", t["_id"]) for t in db.topics.find({"_id": {"$in": ids("topic", saved)}, "closed": None}, {"_id": 1})}
    there |= {("link", x["_id"]) for x in db.links.find({"_id": {"$in": ids("link", saved)}, "hidden": False}, {"_id": 1})}
    saved = [s for s in saved if (s["kind"], s["id"]) in there]
    rows = saved[:top]
    pages = {t["_id"]: t for t in db.topics.find({"_id": {"$in": ids("topic", rows)}}, topics.NO_EXTRACT)}
    rated = {r["topic"] for r in db.ratings.find({"account": account["_id"], "topic": {"$in": list(pages)}, "value": {"$ne": None}}, {"topic": 1})}
    views = {v["id"]: v for v in posts.link_views(db, account, list(db.links.find({"_id": {"$in": ids("link", rows)}})), lang)}
    return {"n": len(saved), "most": MOST, "items": [
        dict(topics.row_view(pages[s["id"]], lang, s["id"] in rated), type="topic", since=iso(s["at"]), was=s.get("was")) if s["kind"] == "topic"
        else dict(views[s["id"]], since=iso(s["at"])) for s in rows if s["id"] in (pages if s["kind"] == "topic" else views)]}
