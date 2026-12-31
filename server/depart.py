"""Les premières cartes de MyIA : dix pages de culture à noter, pour que ses premières idées partent de quelque chose.

C'est le geste et le dessin de « Noter ». Les réponses, elles, servent à MyIA seulement : elles restent dans le navigateur, qui les renvoie avec chaque demande
(« refs »). Elles n'entrent ni dans les notes de la personne, ni dans un résultat, ni dans un classement d'Opidia. Elles comptent comme une référence qu'on précise
soi-même dans « Affiner » (conseil.liked) : une bonne note rapproche ce qui lui ressemble, une mauvaise l'écarte.

Le choix est le même pour tous, au tirage près :
  1. PLACES dit ce que chaque carte peut être, pour que les cinq portes aient de quoi partir : un film, un artiste, un livre, une série…
  2. pour chaque place, les KNOWN premières pages de la liste de « Noter », dans son ordre ; elles ont une photo, et disent un goût (reperes.of_topic). Ce sont des
     œuvres et des genres ; une personne n'y est que si le lexique des goûts la nomme (reperes.NAMES). Un film ou une série y est si sa fiche dit son genre. Une page
     fermée, de politique, de religion ou de santé n'en est jamais (reperes.eligible), ni un film dont la fiche en parle (oeuvres.tender) ;
  3. le tirage de la séance choisit parmi elles, d'abord une carte qui parle d'un goût dont les précédentes n'ont pas parlé.
"""
from __future__ import annotations

import hashlib

from . import oeuvres, reperes, sorties, topics

MUSIC, BOOKS = ("musicien", "groupe", "rappeur", "chanteur", "musique"), ("livre", "ecrivain", "bd")
PLACES = (("film",), MUSIC, BOOKS, ("serie",), ("artiste_visuel", "art"), ("jeu_video", "bd", "univers"), ("film",), MUSIC, BOOKS, ("espace", "animal", "scientifique"))
WORKS = {"film", "serie", "livre", "bd", "art", "musique", "jeu_video", "univers", "espace", "animal"}
SCREEN = {"film", "serie"}
KNOWN = 30
PLAIN = {"cinema", "series", "litterature", "humour"}          # tout film dit « cinéma » : ce goût-là ne distingue pas deux cartes
_FIELDS = {"titles": 1, "pages.fr.desc": 1, "pages.fr.extract": 1, "pages.fr.image": 1, "pages.en.desc": 1, "pages.en.extract": 1, "roles": 1, "section": 1, "category": 1, "closed": 1, "human": 1, "seed": 1}
_kept = {"key": None, "rows": []}


def _pages(db) -> list:
    """[(numéro, rôles, goûts)], dans l'ordre de la liste. Gardé une journée : ce sont les mêmes pages pour tout le monde."""
    key = (db.name, sorties.today().isoformat(), db.topics.estimated_document_count())
    if _kept["key"] != key:
        rows = []
        for t in db.topics.find({"closed": None, "roles": {"$in": sorted({r for place in PLACES for r in place})}, "seed": {"$ne": None}}, _FIELDS).sort([("seed", 1), ("_id", 1)]):
            if ((t.get("pages") or {}).get("fr") or {}).get("image"):
                tastes, screen = {to for to, how, _ in reperes.of_topic(t) if how in ("theme", "genre")}, not SCREEN.isdisjoint(t["roles"])
                if tastes and not (screen and (tastes <= PLAIN or oeuvres.tender(reperes.sheet(t)))) and (t["_id"] in reperes.NAMES or not t.get("human") and not WORKS.isdisjoint(t["roles"])):
                    rows.append((t["_id"], set(t["roles"]), tastes))
        _kept.update(key=key, rows=rows)
    return _kept["rows"]


def draw(rows: list, seed: str, seen=()) -> list:
    """Les numéros des cartes, dans l'ordre où elles sont montrées."""
    chance = lambda one: hashlib.blake2b((seed + "|" + one).encode(), digest_size=8).digest()
    out, told, gone = [], set(), set(seen)
    for place in PLACES:
        among = sorted([x for x in rows if x[0] not in gone and not x[1].isdisjoint(place)][:KNOWN], key=lambda x: chance(x[0]))
        if among:
            one = next((x for x in among if x[2] - told - PLAIN), among[0])
            out.append(one[0])
            gone.add(one[0])
            told |= one[2]
    return out


def cards(db, lang: str, seed: str, seen=()) -> list:
    ids = draw(_pages(db), seed, seen)
    pages = {t["_id"]: t for t in db.topics.find({"_id": {"$in": ids}, "closed": None}, topics.NO_EXTRACT)}
    views = [topics.row_view(pages[i], lang) for i in ids if i in pages]
    return [{**{k: v[k] for k in ("id", "title", "desc", "group", "roles")}, "image": v["image"] or pages[v["id"]]["pages"]["fr"]["image"]} for v in views]
