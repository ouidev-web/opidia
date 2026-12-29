"""« En bref » sur un article de presse : son résumé, écrit par l'IA quand quelqu'un le demande, puis gardé DAYS jours.

Le serveur lit l'article chez le journal sous son vrai nom, comme il lit son titre (press.py) : le journal ne voit pas qui lit. Un journal
qui refuse, ou qui ne montre que quelques lignes, n'a pas de résumé (text vide) ; on le retient aussi, pour ne pas lui redemander à chaque
fois. Seuls le titre et le texte de l'article partent chez le fournisseur de l'IA (ia.py) : rien sur la personne qui demande.

L'IA qui vient de lire l'article dit aussi de quels thèmes il parle, dans la même réponse. Ce qu'on en fait à la Une : themes.py.

Le résumé est rangé sous l'adresse de l'article et la langue. Le même article, à la Une et dans une communauté, n'est donc lu et résumé
qu'une fois, et rien n'y dit où ni par qui il a été demandé.
"""
from __future__ import annotations

import datetime

from . import ia, press, topics
from .db import ApiError, iso, now

DAYS = 7                # jours pendant lesquels un résumé est gardé ; ensuite il est effacé, et récrit si on le redemande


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
