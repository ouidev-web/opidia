"""Ce qu'on peut écouter dans MyIA : les livres audio en français de LibriVox, lus par des volontaires et versés au domaine public.

La liste est un fichier (ecoute.json, fabriqué par tools/ecoute.py). Le serveur ne demande rien à LibriVox, et LibriVox ne sait pas qui les ouvre avant
qu'on touche le lien. Les émissions et les podcasts d'un éditeur n'y sont pas : leur reprise demande son accord.
"""
from __future__ import annotations

import datetime
import json
import os
import re

from . import reperes, sorties

FORMATS = {"audio": ("Livre audio", "Audiobook")}
_kept = {}


def load() -> dict:
    """{"offers": [livres], "at": date de la liste} : la même forme que les sorties, avec une durée à la place d'une date et d'un lieu."""
    if not _kept:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ecoute.json"), encoding="utf-8") as file:
            data = json.load(file)
        books = [_offer(x) for x in data["books"]] if sorties.allowed("librivox", "reuse") else []
        sorties.families(books)
        # Une liste de livres du domaine public ne se périme pas comme un agenda : elle est réputée fraîche tant que le fichier est là.
        _kept.update(offers=books, at=None, read=data["read"], n=len(books), left=0)
    return dict(_kept, at=datetime.datetime.now(datetime.timezone.utc))


def _offer(x: dict) -> dict:
    links = {}
    for where, text in (("titre", x["title"]), ("source", " . ".join(x["words"])), ("chapeau", x["lead"])):
        found = reperes.words(text)
        for taste, spots in reperes.tastes_in(found, where == "titre").items():
            links.setdefault(taste, {"to": taste, "role": "theme", "sure": True, "why": reperes._cite(text, found, *spots[0]), "by": where})
    links.setdefault("litterature", {"to": "litterature", "role": "theme", "sure": True, "why": "livre audio", "by": "source"})
    author, title = reperes.key(x["author"]), reperes.key(x["title"])
    for qid, who in reperes.NAMES.items():
        name = reperes.key(who["title"])
        if who["kind"] != "oeuvre" and " " in name and name in author:
            links[qid] = {"to": qid, "role": "createur", "sure": True, "why": x["author"], "by": "source"}
        elif who["kind"] == "oeuvre" and len(name) > 5 and (title == name or title.startswith(name + " ")) and (not who["by"] or any(reperes.key(reperes.NAMES[b]["title"]).split()[-1] in author for b in who["by"])):
            links[qid] = {"to": qid, "role": "oeuvre", "sure": True, "why": x["title"], "by": "titre"}
    offer = {"_id": "audio:" + re.sub(r"_?librivox$", "", x["id"]), "src": "librivox", "url": "https://archive.org/details/" + x["id"], "title": x["title"], "lead": x["lead"], "form": "audio", "tags": [], "slots": [],
             "minutes": x["minutes"], "author": x["author"], "lang": "fr", "price": {"free": True}, "links": list(links.values()), "tkey": sorties.title_key(x["title"]), "lkey": "", "text": ""}
    sorties._prepare(offer, None)
    return offer
