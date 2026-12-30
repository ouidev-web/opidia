"""Demande à Wikidata ce qu'il sait des films des bibliothèques : leur numéro, leur année, leurs genres, leurs auteurs, le livre dont ils sont tirés.

    python3 tools/genres.py DOSSIER     le dossier de tools/bibliotheques.py ; relancé, le programme reprend où il s'était arrêté

Le film est cherché par son titre dans Wikipédia, cinquante titres à la fois. Il n'est retenu que si son réalisateur est celui du catalogue : deux films peuvent
porter le même titre. Dix demandes par minute, comme Wikimedia le demande à qui ne donne pas d'adresse.
"""
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import oeuvres, reperes, wiki  # noqa: E402
from tools import bibliotheques  # noqa: E402

PACE = 6.2              # secondes entre deux demandes


class Notebook:
    def __init__(self, path: str):
        self.path = path
        self.data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"titles": {}, "films": {}, "names": {}}
        self.last = 0.0

    def ask(self, url: str, params: dict) -> dict:
        while True:
            time.sleep(max(0.0, self.last + PACE - time.monotonic()))
            self.last = time.monotonic()
            try:
                return wiki.get_json(url, {"format": "json", **params})
            except wiki.WikiBusy as busy:
                time.sleep(busy.retry_after + 5)
            except wiki.WikiUnavailable:
                time.sleep(20)

    def save(self) -> None:
        with open(self.path + ".tmp", "w", encoding="utf-8") as file:
            json.dump(self.data, file, ensure_ascii=False)
        os.replace(self.path + ".tmp", self.path)


def lots(items, size=50):
    items = list(items)
    return [items[i:i + size] for i in range(0, len(items), size)]


def find_titles(book: Notebook, titles) -> None:
    """{titre demandé: numéro Wikidata} en suivant les redirections. Une page d'homonymie ne donne rien."""
    todo = [t for t in dict.fromkeys(titles) if t not in book.data["titles"] and "|" not in t and "#" not in t and len(t) < 200]
    for lot in lots(todo):
        found = book.ask("https://fr.wikipedia.org/w/api.php", {"action": "query", "titles": "|".join(lot), "redirects": 1, "prop": "pageprops", "ppprop": "wikibase_item|disambiguation"}).get("query") or {}
        moved = {x["from"]: x["to"] for x in (found.get("normalized") or []) + (found.get("redirects") or [])}
        ids = {p["title"]: p["pageprops"].get("wikibase_item", "") for p in (found.get("pages") or {}).values() if p.get("pageprops") and "disambiguation" not in p["pageprops"]}
        for t in lot:
            end = t
            for _ in range(3):
                end = moved.get(end, end)
            book.data["titles"][t] = ids.get(end, "")
        book.save()


def read_films(book: Notebook, ids) -> None:
    todo = [q for q in dict.fromkeys(ids) if q and q not in book.data["films"]]
    for lot in lots(todo):
        entities = book.ask("https://www.wikidata.org/w/api.php", {"action": "wbgetentities", "ids": "|".join(lot), "props": "claims"}).get("entities") or {}
        for q in lot:
            book.data["films"][q] = oeuvres.film_facts(entities.get(q) or {})
        book.save()


def read_names(book: Notebook, ids) -> None:
    todo = [q for q in dict.fromkeys(ids) if q not in book.data["names"]]
    for lot in lots(todo):
        entities = book.ask("https://www.wikidata.org/w/api.php", {"action": "wbgetentities", "ids": "|".join(lot), "props": "labels", "languages": "fr|en|mul"}).get("entities") or {}
        for q in lot:
            labels = (entities.get(q) or {}).get("labels") or {}
            book.data["names"][q] = next((labels[l]["value"] for l in ("fr", "mul", "en") if l in labels), "")
        book.save()


def close(row: list, facts: dict) -> bool:
    """La même durée ? Un disque passe à vingt-cinq images par seconde : il est jusqu'à quatre pour cent plus court que la salle."""
    return bool(row[7] and facts["minutes"] and -3 <= facts["minutes"] - row[7] <= 3 + 0.05 * facts["minutes"])


def same(row: list, facts: dict, names: dict, whole: bool = True) -> bool:
    """Le même film ? Le nom de famille du réalisateur, ou, s'il manque au catalogue, la durée. whole : le titre demandé était le titre entier ; sinon, un autre
    film de la même série peut avoir le même réalisateur, et il faut aussi la durée."""
    if not facts or (facts["kind"] == "serie") != (row[12] == "serie") or not whole and not close(row, facts):
        return False
    mine = {(reperes.key(n).split() or [""])[-1] for n in row[3]} - {""}
    theirs = {(reperes.key(names.get(q)).split() or [""])[-1] for q in facts["real"]} - {""}
    if mine and theirs:
        return bool(mine & theirs)
    if row[12] == "serie":
        cast = {reperes.key(n) for n in row[4]}
        return bool(cast & {reperes.key(names.get(q)) for q in facts["cast"]})
    return close(row, facts)


def main(folder: str) -> None:
    book = Notebook(os.path.join(folder, "carnet.json"))
    rows = sorted(bibliotheques.films(folder), key=lambda r: -r[9])                # les plus présents d'abord : si on s'arrête en route, le principal est fait
    found = {}
    under = {r[0]: bibliotheques.whole_title(r[1], r[2]) if r[12] == "film" else r[1] for r in rows}
    long = lambda r: under[r[0]] != r[1]
    for passes in (lambda r: [under[r[0]], r[1] + ", " + r[2]] if long(r) else [r[1] + (" (série télévisée)" if r[12] == "serie" else " (film)")], lambda r: [r[1] + " (film)", r[1]] if long(r) else [r[1]],
                   lambda r: [r[1] + ", " + r[2], r[1] + " : " + r[2]] if r[2] and not long(r) else []):
        left = [r for r in rows if r[0] not in found]
        for part in lots(left, 1000):
            find_titles(book, [t for r in part for t in passes(r)])
            ids = {r[0]: [book.data["titles"].get(t, "") for t in passes(r)] for r in part}
            read_films(book, [q for r in part for q in ids[r[0]]])
            facts = {r[0]: [book.data["films"].get(q) for q in ids[r[0]] if q] for r in part}
            read_names(book, [q for r in part for f in facts[r[0]] if f for q in f["real"] + (f["cast"] if r[12] == "serie" else [])])
            for r in part:
                fine = next((f for t, q in zip(passes(r), ids[r[0]]) for f in (book.data["films"].get(q),) if f and same(r, f, book.data["names"], not long(r) or t.startswith((under[r[0]], r[1] + ", ")))), None)
                if fine:
                    found[r[0]] = fine
            write(os.path.join(folder, "wikidata.json"), found)
            print(time.strftime("%H:%M"), len(found), "films reconnus sur", len(rows), flush=True)


def write(path: str, found: dict) -> None:
    with open(path + ".tmp", "w", encoding="utf-8") as file:
        json.dump({str(k): f for k, f in found.items()}, file, ensure_ascii=False)
    os.replace(path + ".tmp", path)


if __name__ == "__main__":
    main(sys.argv[1])
