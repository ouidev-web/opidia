"""Écrit server/wd_countries.json : pour chaque fiche Wikidata d'un pays d'aujourd'hui, son code à deux lettres.

    python3 tools/pays_wikidata.py

La fiche Wikidata d'une personne donne sa nationalité par une autre fiche (« France », « Royaume des Pays-Bas »). Ce fichier dit
à quel pays de server/countries.py elle correspond : les fiches qui portent un code ISO 3166-1 (P297) de cette liste. Plusieurs
fiches peuvent mener au même pays. Un pays disparu (une date de dissolution, P576) n'y est pas : il ne donne aucun pays.
Deux royaumes ont deux fiches, celle du pays et celle du royaume, et le code n'est que sur l'une : l'autre est ajoutée ici (ALSO).

Une trentaine de requêtes à Wikidata, espacées : cinq minutes. À relancer si la liste des pays change.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import wiki  # noqa: E402
from server.countries import COUNTRIES  # noqa: E402

API = "https://www.wikidata.org/w/api.php"
OUT = os.path.join(ROOT, "server", "wd_countries.json")
PAUSE = 7           # secondes entre deux requêtes : Wikimedia en accorde une dizaine par minute
LOT = 10            # fiches par requête
ALSO = {"Q55": "NL", "Q756617": "DK"}        # les Pays-Bas, le royaume du Danemark
wiki.TIMEOUT = 30   # une recherche dans tout Wikidata prend plus de temps que la lecture d'une fiche


def ask(params: dict) -> dict:
    time.sleep(PAUSE)
    return wiki.get_json(API, dict(params, format="json"))


def with_a_code() -> list:
    """Les fiches qui portent un code ISO 3166-1 à deux lettres."""
    found, more = [], {}
    while True:
        data = ask(dict({"action": "query", "list": "search", "srsearch": "haswbstatement:P297", "srnamespace": 0,
                         "srlimit": 500, "srinfo": "", "srprop": ""}, **more))
        found += [row["title"] for row in data["query"]["search"] if wiki.is_qid(row["title"])]
        more = data.get("continue")
        if not more:
            return found


def codes_of(entity: dict) -> list:
    """Ses codes en usage : ni retirés, ni datés d'une fin."""
    out = []
    for claim in (entity.get("claims") or {}).get("P297") or []:
        value = ((claim.get("mainsnak") or {}).get("datavalue") or {}).get("value")
        if claim.get("rank") != "deprecated" and "P582" not in (claim.get("qualifiers") or {}) and isinstance(value, str):
            out.append(value.upper())
    return out


def read(qids: list) -> dict:
    """Les fiches demandées. La fiche d'un pays est longue : au-delà d'une certaine taille, Wikidata coupe sa réponse et laisse
    des fiches de côté. On les redemande, par lots plus petits."""
    found, left, size = {}, list(qids), LOT
    while left:
        lot, left = left[:size], left[size:]
        data = ask({"action": "wbgetentities", "ids": "|".join(lot), "props": "claims"})
        got = {q: e for q, e in (data.get("entities") or {}).items() if isinstance(e, dict) and "claims" in e}
        found.update(got)
        cut = [q for q in lot if q not in got]
        if cut and size == 1:
            sys.exit("Wikidata ne rend pas la fiche %s. Rien n'est écrit." % cut[0])
        if cut:
            left, size = cut + left, max(1, size // 2)
    return found


def main():
    qids = with_a_code()
    table = {}
    for qid, entity in read(qids).items():
        if "P576" in entity["claims"]:
            continue
        for code in codes_of(entity):
            if code in COUNTRIES:
                table[qid] = code
    table.update(ALSO)
    missing = [c for c in COUNTRIES if c not in table.values()]
    if missing:
        sys.exit("Pas de fiche pour : %s. Rien n'est écrit." % " ".join(missing))
    table = dict(sorted(table.items(), key=lambda row: (COUNTRIES.index(row[1]), int(row[0][1:]))))
    with open(OUT, "w", encoding="utf-8") as handle:
        json.dump(table, handle, indent=0, separators=(",", ": "))
        handle.write("\n")
    print("%d fiches lues, %d gardées pour %d pays : %s" % (len(qids), len(table), len(set(table.values())), OUT))


if __name__ == "__main__":
    main()
