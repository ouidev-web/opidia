"""Met dans le catalogue (server/seed.json) la liste d'un pays : les personnalités qu'on propose d'abord aux membres de ce pays.

    python3 tools/pile_pays.py lire DOSSIER      lit les fiches qui manquent (dix minutes)
    python3 tools/pile_pays.py ecrire DOSSIER    ajoute les pages et note le rang de chacune, écrit server/seed.json

Une liste par pays : tools/pile_pays_ma.txt pour le Maroc, avec son code à deux lettres. Une personne par ligne, dans l'ordre
où on veut les proposer :

    identifiant Wikidata | nom | quelques mots en français

Les quelques mots ne servent que pour une page qui n'existe pas en français : la carte montre alors ce nom et ces mots, et la page
ouvre l'article en arabe ou en anglais.

Être dans la liste d'un pays ne dit rien de la nationalité de quelqu'un : le pays affiché sur sa page reste celui que donne
Wikipédia (tools/roles_topics.py). La liste agit seulement sur les cartes à noter (server/pile.py).

Les pages ajoutées ici se rangent après toutes les autres du catalogue, juste avant les pays : pour quelqu'un d'un autre pays,
rien ne change en tête de pile. À relancer après tools/pile_topics.py et tools/pile_premiers.py, et avant tools/roles_topics.py,
qui donne à chaque nouvelle page son rôle et son pays.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import categories, pile, topics as rules, wiki  # noqa: E402
from server.countries import COUNTRIES  # noqa: E402
from tools.pile_premiers import _pages, is_country, minor, seed  # noqa: E402
from tools.pile_topics import SEED, Kept, paced  # noqa: E402

wiki.TIMEOUT = 30       # secondes : vingt fiches à la fois, c'est parfois long à venir


def lists() -> dict:
    """{pays: [(identifiant, nom, quelques mots)]}, dans l'ordre des fichiers."""
    out = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "tools", "pile_pays_*.txt"))):
        code = re.search(r"pile_pays_([a-z]{2})\.txt$", path).group(1).upper()
        assert code in COUNTRIES, path
        with open(path, encoding="utf-8") as handle:
            rows = [(line.strip().split(" | ") + [""])[:3] for line in handle if line.strip() and line[0] != "#"]
        assert all(wiki.is_qid(q) for q, _, _ in rows) and len({q for q, _, _ in rows}) == len(rows), path
        out[code] = [tuple(row) for row in rows]
    return out


def read(folder):
    there = {t["_id"] for t in seed()["topics"]}
    new = [q for q in dict.fromkeys(q for rows in lists().values() for q, _, _ in rows) if q not in there]
    facts = Kept(folder, "nature")
    todo = [q for q in new if q not in facts.data]
    for start in range(0, len(todo), wiki.BATCH):
        facts.data.update(paced(wiki.entities, todo[start:start + wiki.BATCH]))
        facts.save()
        print("nature", min(len(todo), start + wiki.BATCH), "/", len(todo), flush=True)
    titles = [facts.data[q]["titles"] for q in new]
    for lang in ("fr", "en"):
        _pages(folder, lang, [t[lang] for t in titles if t.get(lang)])
    _pages(folder, "ar", [t["ar"] for t in titles if t.get("ar") and not t.get("fr")])
    print("lecture finie", flush=True)


def write(folder):
    data, wanted, why = seed(), lists(), {}
    kept = {t["_id"]: t for t in data["topics"]}
    for topic in kept.values():
        topic.pop("home", None)
    facts, read_pages = Kept(folder, "nature").data, {lang: Kept(folder, lang).data for lang in ("fr", "en", "ar")}
    new = []
    for code, rows in wanted.items():
        for rank, (qid, name, about) in enumerate(rows):
            if qid not in kept:
                titles, pages = dict(facts[qid]["titles"]), {}
                for lang in ("fr", "en") if titles.get("fr") else ("en", "ar"):
                    page = dict(read_pages[lang].get(titles.get(lang)) or {})
                    if page and page.pop("qid") == qid:
                        pages[lang], titles[lang] = page, page["title"]
                nature, shown = facts[qid]["facts"], next(iter(pages.values()), {})
                reason = "page introuvable" if not pages else \
                    "pas une personne" if categories.HUMAN not in nature["instance_of"] else \
                    "moins de 18 ans" if minor((pages.get("fr") or {}).get("extract", "")) \
                    or (nature.get("born") or 0) > rules.now().year - 18 else \
                    "jamais proposée" if qid in pile.NEVER else ""
                if reason:
                    why.setdefault(reason, []).append(name)
                    continue
                category = categories.classify(qid, nature, rules._known_classes(), shown["desc"])["category"]
                kept[qid] = {"_id": qid, "titles": titles, "pages": pages, "category": category,
                             "section": rules._SECTION_OF[category], "class_version": categories.VERSION}
                new.append(qid)
            topic = kept[qid]
            topic.setdefault("home", {})[code] = rank
            if "fr" not in topic["pages"]:
                assert about, "sans page en français, il faut quelques mots : " + name
                topic.update(name=name, about=about)
    nature = {q: f for q, f in facts.items() if q in kept}
    order = sorted([q for q in kept if q not in new] + new, key=lambda q: is_country(kept[q], nature))
    with open(SEED, "w", encoding="utf-8") as handle:
        json.dump(dict(data, version=data["version"] + 1, topics=[kept[q] for q in order]), handle,
                  ensure_ascii=False, separators=(",", ": "))
    for reason, names in why.items():
        print(len(names), reason, ":", " | ".join(names))
    for code, rows in wanted.items():
        print("%s : %d personnes dans la liste, dont %d nouvelles pages" % (code, len(rows), len([1 for q, _, _ in rows if q in new])))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("lire", "ecrire") or not os.path.isdir(sys.argv[2]):
        sys.exit(__doc__)
    read(sys.argv[2]) if sys.argv[1] == "lire" else write(sys.argv[2])
