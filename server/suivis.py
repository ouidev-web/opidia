"""« Mes suivis » : les pages qu'une personne garde pour y revenir et voir ce qui change. Un sujet, une personnalité ou un article.

Ils sont rangés dans son compte (saved), comme ses réglages : elle seule les voit, et ils s'effacent avec le compte.
Avec un sujet, on garde l'avis général du moment où elle a commencé à le suivre (was) : la liste dit s'il a changé depuis.
Suivre une page n'est pas la noter : rien n'en est compté, aucun résultat ni aucun classement n'en dépend.
"""
from __future__ import annotations

from . import posts, topics
from .db import ApiError, iso, now

MOST = 200              # pages suivies par une personne, au plus
KINDS = ("topic", "link")


def _mine(account: dict) -> list:
    return [s for s in account.get("saved") or [] if isinstance(s, dict) and s.get("kind") in KINDS]


def keys(account: dict) -> list:
    """Ce que l'app garde en mémoire pour dessiner le bouton : « topic|Q42 », « link|… »."""
    return ["%s|%s" % (s["kind"], s["id"]) for s in _mine(account)]


def _word(row: dict):
    """L'avis général tel qu'il est publié ; None tant qu'il manque des notes."""
    return {"median": row["median"], "split": row["split"]} if row["open"] else None


def follow(db, account: dict, kind, item_id, on) -> dict:
    """Commence ou arrête de suivre une page. Une page fermée ou retirée ne se suit pas."""
    if kind not in KINDS or not isinstance(item_id, str):
        raise ApiError(400, "item", "Élément inconnu.")
    kept = [s for s in _mine(account) if (s["kind"], s["id"]) != (kind, item_id)]
    if on:
        if kind == "topic":
            was = _word(topics.row_view(topics.opened(db, item_id), "fr"))
        else:
            posts._visible(db, "link", item_id)
            was = None
        if len(kept) >= MOST:
            raise ApiError(409, "saved_full", "Vous suivez déjà beaucoup de pages. Retirez-en une d'abord.")
        kept.append({"kind": kind, "id": item_id, "at": now(), "was": was})
    db.accounts.update_one({"_id": account["_id"]}, {"$set": {"saved": kept}} if kept else {"$unset": {"saved": ""}})
    return {"saved": bool(on), "keys": ["%s|%s" % (s["kind"], s["id"]) for s in kept]}


def mine(db, account: dict, lang: str) -> dict:
    """La liste, de la page suivie le plus récemment à la plus ancienne. Une page fermée ou retirée depuis n'y est plus montrée."""
    saved = _mine(account)[::-1]          # rangés dans l'ordre où ils ont été ajoutés : le dernier d'abord
    found = {t["_id"]: t for t in db.topics.find({"_id": {"$in": [s["id"] for s in saved if s["kind"] == "topic"]}}, topics.NO_EXTRACT)}
    links = list(db.links.find({"_id": {"$in": [s["id"] for s in saved if s["kind"] == "link"]}, "hidden": False}))
    views = {v["id"]: v for v in posts.link_views(db, account, links, lang)}
    items = []
    for s in saved:
        if s["kind"] == "topic" and s["id"] in found and not found[s["id"]].get("closed"):
            items.append(dict(topics.row_view(found[s["id"]], lang), type="topic", since=iso(s["at"]), was=s.get("was")))
        elif s["kind"] == "link" and s["id"] in views:
            items.append(dict(views[s["id"]], since=iso(s["at"])))
    return {"items": items, "most": MOST}
