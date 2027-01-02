"""« En bref » sur un article de presse : son résumé, écrit par l'IA quand quelqu'un le demande, puis gardé DAYS jours.

Le serveur lit l'article chez le journal sous son vrai nom, comme il lit son titre (press.py) : le journal ne voit pas qui lit. Un journal
qui refuse, qui réserve l'article à ses abonnés ou qui n'en montre que quelques lignes n'a pas de résumé (text vide) ; on le retient aussi,
pour ne pas lui redemander à chaque fois. Le bouton ne se montre que sur un article qui se laisse lire : on le sait dès le partage, en lisant
son titre, et l'article garde oui ou non (« tldr »), jamais son texte. Seuls le titre et le texte de l'article partent chez le fournisseur de l'IA (ia.py) : rien sur la personne qui demande.

L'IA qui vient de lire l'article dit aussi de quels thèmes il parle, dans la même réponse. Ce qu'on en fait à la Une : themes.py.

Le résumé est rangé sous l'adresse de l'article et la langue. Le même article, à la Une et dans une communauté, n'est donc lu et résumé
qu'une fois, et rien n'y dit où ni par qui il a été demandé.
"""
from __future__ import annotations

import datetime
from concurrent.futures import ThreadPoolExecutor

from . import ia, press, topics
from .db import ApiError, hit, iso, now

DAYS = 7                # jours pendant lesquels un résumé est gardé ; ensuite il est effacé, et récrit si on le redemande
LOT, EACH = 12, 2       # articles lus à la fois quand on ne sait pas s'ils se laissent lire (fill), et au plus pour un même journal
TRIES = 3               # essais, une heure d'attente entre deux, quand le journal ne répond pas ; ensuite, c'est non
PER_MINUTE = 30         # lots, pour tout le monde


def of(db, url: str, title: str, source: str, lang: str, turn=None) -> dict:
    """Le résumé de l'article à cette adresse. `turn` : la limite de la personne qui demande, appelée seulement s'il faut l'écrire."""
    db.summaries.delete_many({"kind": "article", "until": {"$lt": now()}})
    key = "article|%s|%s" % (press.key(url), lang)
    kept = db.summaries.find_one({"_id": key})
    if not kept:
        if not ia.available():
            raise ApiError(503, "summary_off", "Le résumé n'est pas disponible pour le moment.")
        if turn:
            turn()
        text = press.article(url)
        read = ("", []) if text == "" else ia.brief(title, text, lang) if text and topics._ai_turn(db) else None
        if read is None:
            raise ApiError(503, "summary_off", "Le résumé n'est pas disponible pour le moment.")
        kept = {"_id": key, "kind": "article", "text": read[0], "themes": read[1], "at": now(), "until": now() + datetime.timedelta(days=DAYS)}
        db.summaries.replace_one({"_id": key}, kept, upsert=True)
    return {"text": kept["text"], "themes": kept.get("themes") or [], "source": source, "at": iso(kept["at"])}


def learn(shelf, item: dict, found: dict) -> None:
    """Un résumé demandé dit aussi si l'article se laisse lire. shelf : là où il est rangé, à la Une ou dans une communauté."""
    if item.get("tldr") is not bool(found["text"]):
        shelf.update_one({"_id": item["_id"]}, {"$set": {"tldr": bool(found["text"])}})


def _unknown() -> dict:
    """Ce qu'on demande à la base : on ne sait pas si l'article se laisse lire, et on n'a pas essayé depuis une heure."""
    return {"tldr": None, "$or": [{"tldr_at": None}, {"tldr_at": {"$lt": now() - datetime.timedelta(hours=1)}}]}


def fill(db) -> dict:
    """Essaie de lire les articles dont on ne sait rien encore : partagés avant cette règle, ou pendant une panne du journal. L'IA n'est pas
    appelée, et rien n'est gardé d'autre que oui ou non. {"done": {article de la Une: oui ou non}, "more": en reste-t-il ?}"""
    shelves = ((db.links, {"hidden": False}), (db.groupes_articles, {"until": {"$gt": now()}}))
    if not ia.available() or not hit(db, "tldr", PER_MINUTE, 60):
        return {"done": {}, "more": False}
    lot = {}
    for shelf, there in shelves:
        for item in shelf.find(dict(there, **_unknown()), {"url": 1, "source": 1}).sort("at", -1).limit(100):
            same = lot.setdefault(item["source"], [])
            if len(same) < EACH and sum(map(len, lot.values())) < LOT:
                same.append((shelf, item))

    def paper(items) -> list:          # un journal à la fois pour chaque fil : ses articles se lisent l'un après l'autre
        out = []
        for shelf, item in items:
            claimed = shelf.find_one_and_update(dict(_unknown(), _id=item["_id"]), {"$set": {"tldr_at": now()}, "$inc": {"tldr_n": 1}})
            if claimed:                 # sinon, quelqu'un d'autre vient de la demander
                text = press.article(item["url"])
                if text is not None or claimed.get("tldr_n", 0) + 1 >= TRIES:
                    shelf.update_one({"_id": item["_id"]}, {"$set": {"tldr": bool(text)}, "$unset": {"tldr_at": "", "tldr_n": ""}})
                    out.append((shelf.name == "links", item["_id"], bool(text)))
        return out
    with ThreadPoolExecutor(LOT // EACH) as pool:
        done = [x for found in pool.map(paper, [items for items in lot.values() if items]) for x in found]
    return {"done": {ref: yes for ours, ref, yes in done if ours}, "more": any(shelf.find_one(dict(there, **_unknown()), {"_id": 1}) for shelf, there in shelves)}
