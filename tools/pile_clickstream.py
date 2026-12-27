"""Fabrique server/clickstream.json : pour chaque page du catalogue, celles que les lecteurs de Wikipédia ouvrent juste après.

    python3 tools/pile_clickstream.py DOSSIER

DOSSIER contient les fichiers d'un même mois, un par langue, pris sur https://dumps.wikimedia.org/other/clickstream/ (CC0) :
clickstream-frwiki-2026-11.tsv.gz et clickstream-arwiki-2026-11.tsv.gz. Ce sont des totaux publics, sans aucun lecteur dedans.
À relancer après un changement du catalogue (server/seed.json) ou des thèmes (server/themes.json), et une fois par mois si on veut.

Les liens gardés :
  - un passage par un lien de la page, au moins LEAST fois dans le mois, entre deux pages ouvertes à la note ;
  - deux pages d'un même thème (server/themes.json) ; un film, une série et les gens de cinéma vont ensemble ;
  - entre deux personnalités, seulement dans le sport, et si les lecteurs passent aussi de l'une et de l'autre à une même page, ou
    l'inverse : un club, une équipe, une compétition ; entre une personnalité et un courant d'idées, aucun ;
  - vers un pays, aucun : les pays ferment la marche dans les cartes.

Le score, de FLOOR à 1000 : 1000 × racine(n / le lien le plus suivi de la page) × n / (n + 50). Un petit nombre de passages compte peu.
Avec deux langues, on garde le meilleur des deux scores. MOST liens par page, au plus.
"""
import collections
import glob
import gzip
import json
import math
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import pile, priorites, topics as rules  # noqa: E402

SEED, OUT = (os.path.join(ROOT, "server", name) for name in ("seed.json", "clickstream.json"))
NAME = re.compile(r"clickstream-([a-z]+)wiki-(\d{4}-\d{2})\.tsv\.gz")
LEAST, MOST, FLOOR = 20, 24, 100
SCREEN = {"acteur", "realisateur", "film", "serie"}


def themes(page: dict) -> set:
    return set(priorites.themes_of(page)) | ({"ecran"} if SCREEN & set(page.get("roles") or ()) else set())


def together(one: dict, two: dict) -> bool:
    """Peut-on proposer la seconde après la première ?"""
    if "pays" in (two.get("roles") or ()):
        return False
    people = [rules.kind_of(p) == "people" for p in (one, two)]
    if all(people):
        return one["category"] == two["category"] == "p-sport"
    if any(people) and "courant" in (one.get("roles") or []) + (two.get("roles") or []):
        return False
    return bool(themes(one) & themes(two))


def _key(title: str) -> bytes:
    return unicodedata.normalize("NFC", title.replace(" ", "_")).encode("utf-8")


def titles(pages: dict, lang: str) -> dict:
    """{titre dans cette langue: page}. Deux pages du même titre : aucune des deux."""
    seen = collections.defaultdict(list)
    for qid, page in pages.items():
        if page["titles"].get(lang):
            seen[_key(page["titles"][lang])].append(qid)
    return {title: found[0] for title, found in seen.items() if len(found) == 1}


def passages(path: str, index: dict, pages: dict) -> dict:
    """{page: {page ouverte ensuite: nombre de passages}}."""
    out = collections.defaultdict(dict)
    with gzip.open(path, "rb") as lines:
        for line in lines:
            before, after, how, n = line.rstrip(b"\r\n").split(b"\t")
            one, two = index.get(before), index.get(after)
            if how == b"link" and one and two and one != two and int(n) >= LEAST and together(pages[one], pages[two]):
                out[one][two] = int(n)
    return out


def side_by_side(found: list, pages: dict) -> list:
    """Les mêmes passages, sans ceux entre deux personnalités qui n'ont aucune page en commun."""
    person = {q: rules.kind_of(page) == "people" for q, page in pages.items()}
    beside = collections.defaultdict(set)
    for links in found:
        for one, ways in links.items():
            for two in ways:
                if person[one] != person[two]:
                    beside[one].add(two)
                    beside[two].add(one)
    return [{one: {two: n for two, n in ways.items() if not (person[one] and person[two]) or beside[one] & beside[two]}
             for one, ways in links.items()} for links in found]


def build(folder: str) -> dict:
    with open(SEED, encoding="utf-8") as handle:
        every = {t["_id"]: t for t in json.load(handle)["topics"]}
    pages = {q: t for q, t in every.items() if not t.get("closed") and q not in pile.NEVER}
    files = {NAME.fullmatch(os.path.basename(path)): path for path in sorted(glob.glob(os.path.join(folder, "clickstream-*.tsv.gz")))}
    assert files and None not in files and len({name[2] for name in files}) == 1, "les fichiers d'un seul mois, avec leur nom d'origine"
    found = [passages(path, {title: q for title, q in titles(every, name[1]).items() if q in pages}, pages) for name, path in files.items()]
    graph = collections.defaultdict(dict)
    for links_of in side_by_side(found, pages):
        for one, links in links_of.items():
            most = max(links.values(), default=0)
            for two, n in links.items():
                graph[one][two] = max(graph[one].get(two, 0), round(1000 * math.sqrt(n / most) * n / (n + 50)))
    return {"month": next(iter(files))[2], "wikis": [name[1] for name in files], "graph": keep(graph)}


def keep(graph: dict) -> dict:
    out = {}
    for one in sorted(graph):
        links = sorted(((two, score) for two, score in graph[one].items() if score >= FLOOR), key=lambda l: (-l[1], l[0]))[:MOST]
        if links:
            out[one] = [list(link) for link in links]
    return out


def write(data: dict) -> None:
    with open(OUT, "w", encoding="utf-8") as handle:
        json.dump(data, handle, separators=(",", ":"))
        handle.write("\n")
    print("%s : %d pages de départ, %d liens" % (data["month"], len(data["graph"]), sum(map(len, data["graph"].values()))))


if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit(__doc__)
    write(build(sys.argv[1]))
