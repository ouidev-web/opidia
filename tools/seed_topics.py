"""Écrit la base de server/seed.json : les sujets du simulateur, sans aucune note.

    python3 tools/seed_topics.py            tout relire chez Wikipédia (puis lancer tools/pile_topics.py)
    python3 tools/seed_topics.py --ranger   seulement refaire les catégories, sans relire les pages

La grande pile (environ 1 000 pages) est faite ensuite, par tools/pile_topics.py, à partir de cette base.

Ce sont les sujets du simulateur (SEED, dans web/index.html), lus sur Wikipédia en
français et en anglais : une vingtaine de requêtes, espacées (10 par minute au plus).
Le numéro de la liste augmente à chaque écriture : au prochain démarrage, les
nouveaux sujets sont ajoutés et ceux qui n'étaient pas encore rangés le sont (server/topics.py).

Chaque sujet reçoit sa catégorie (une personnalité ou un sujet, et de quel genre) d'après
Wikidata, avec les mêmes règles que pour une page ajoutée par quelqu'un (server/categories.py).
"""
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from server import categories, wiki  # noqa: E402

SEED = os.path.join(ROOT, "server", "seed.json")
SECTION = {"tech": "science", "education": "society"}      # rubriques fondues dans une autre


def simulator_topics():
    with open(os.path.join(ROOT, "web", "index.html"), encoding="utf-8") as handle:
        page = handle.read()
    start = page.index("var SEED = ")
    text = r"(?:'((?:[^'\\]|\\.)*)'|\"([^\"]*)\")"
    for line in page[start:page.index("\n  ];", start)].split("\n")[1:]:
        match = re.match(r"\s*\['\w+', '(\w+)', %s, %s" % (text, text), line)
        if match:
            title = (match.group(4) or match.group(5)).replace("\\'", "'").replace("_", " ")
            yield SECTION.get(match.group(1), match.group(1)), title


def paced(function, *args):
    time.sleep(6.5)
    return function(*args)


def classify_all(topics: dict) -> None:
    """Range chaque sujet : sa nature et, pour une personne, son métier (Wikidata)."""
    order, facts = list(topics), {}
    for start in range(0, len(order), wiki.BATCH):
        for qid, entity in paced(wiki.entities, order[start:start + wiki.BATCH]).items():
            facts[qid] = entity["facts"]
            topics[qid]["titles"] = dict(entity["titles"], **topics[qid]["titles"])
    with open(os.path.join(ROOT, "server", "wd_classes.json"), encoding="utf-8") as handle:
        known = json.load(handle)        # l'arbre des classes courantes, livré avec le serveur
    parents = {}
    frontier = set().union(*(categories.start_classes(q, facts[q]) for q in order))
    seen = set(frontier)
    for _ in range(categories.MAX_DEPTH):
        found = {q: known[q] for q in frontier if q in known}
        missing = sorted(frontier - set(found))
        for start in range(0, len(missing), wiki.BATCH):
            found.update(paced(wiki.class_parents, missing[start:start + wiki.BATCH]))
        parents.update(found)
        frontier = {p for q in frontier for p in found.get(q, ())} - seen
        seen |= frontier
    for qid in order:
        french = (topics[qid]["pages"].get("fr") or {}).get("desc", "")
        topics[qid]["category"] = categories.classify(qid, facts[qid], parents, french)["category"]
        topics[qid]["class_version"] = categories.VERSION


def write(mixed: list, base=None) -> None:
    """base : les sujets du simulateur, que la grande pile garde toujours."""
    with open(SEED, encoding="utf-8") as handle:
        old = json.load(handle)
    with open(SEED, "w", encoding="utf-8") as handle:
        json.dump({"version": old["version"] + 1, "base": base or old["base"], "topics": mixed}, handle,
                  ensure_ascii=False, indent=1)


def classify_only():
    with open(SEED, encoding="utf-8") as handle:
        mixed = json.load(handle)["topics"]
    classify_all({t["_id"]: t for t in mixed})
    write(mixed)
    for t in mixed:
        print("%-14s %s" % (t["category"], t["titles"].get("fr") or t["titles"].get("en")))


def main():
    wanted = list(simulator_topics())
    topics, order = {}, []
    for start in range(0, len(wanted), 20):
        part = wanted[start:start + 20]
        found = paced(wiki.pages, "en", [title for _, title in part])
        for section, title in part:
            page = found.get(title)
            if not page:
                print("absent :", title)
                continue
            qid = page.pop("qid")
            if qid not in topics:
                order.append(qid)
                topics[qid] = {"_id": qid, "titles": {"en": page["title"]}, "pages": {"en": page},
                               "category": "other", "section": section,
                               "class_version": categories.VERSION}
    for start in range(0, len(order), wiki.BATCH):
        for qid, entity in paced(wiki.entities, order[start:start + wiki.BATCH]).items():
            topics[qid]["titles"].update(entity["titles"])
    french = [q for q in order if "fr" in topics[q]["titles"]]
    for start in range(0, len(french), 20):
        part = french[start:start + 20]
        found = paced(wiki.pages, "fr", [topics[q]["titles"]["fr"] for q in part])
        for qid in part:
            page = found.get(topics[qid]["titles"]["fr"])
            if page and page.pop("qid") == qid:
                topics[qid]["pages"]["fr"] = page
    classify_all(topics)
    # Une rubrique après l'autre, pour que le début de la liste soit varié.
    by_section = {}
    for qid in order:
        by_section.setdefault(topics[qid]["section"], []).append(qid)
    mixed = []
    while any(by_section.values()):
        for name in ("culture", "sports", "society", "places", "science", "economy", "environment",
                     "health", "politics"):
            if by_section.get(name):
                mixed.append(topics[by_section[name].pop(0)])
    write(mixed, [t["_id"] for t in mixed])
    print(len(mixed), "sujets ;", sum("fr" in t["pages"] for t in mixed), "avec leur page française ;",
          sum(bool((t["pages"].get("fr") or t["pages"]["en"])["image"]) for t in mixed), "avec une image")


if __name__ == "__main__":
    classify_only() if "--ranger" in sys.argv else main()
