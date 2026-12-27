"""Met les personnalités de tools/pile_premiers.txt, puis les sujets de tools/pile_sujets.txt, en tête de la liste
de départ (server/seed.json).

    python3 tools/pile_premiers.py lire DOSSIER      lit les fiches qui manquent (dix minutes)
    python3 tools/pile_premiers.py ecrire DOSSIER    les ajoute, met les listes dans l'ordre, écrit server/seed.json

Chacune a sa jumelle (pile_premiers_x.txt, pile_sujets_x.txt) : ce dont on parle le plus sur X. Les deux se mêlent, une page
de l'une puis une page de l'autre.

Les footballeurs de tools/pile_foot.txt viennent ensuite, mêlés au reste de la liste de départ : une page sur EVERY.

Ces listes passent avant tout le reste, même avant les pages écartées à la main (tools/pile_exclus.txt).
Les pays sont ouverts à la note, mais ils ferment la marche : on les cherche et on les note, sans les mettre en avant.
Exceptions : les personnes de moins de 18 ans, et une page qui n'est pas du bon genre (une personne dans la première liste,
tout sauf une personne dans la seconde). Une page fermée à la note (server/categories.py) le reste.

Tout est gardé dans DOSSIER au fur et à mesure : on peut arrêter et reprendre. À relancer après tools/pile_topics.py,
et avant tools/roles_topics.py, qui range les nouvelles pages.
"""
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import categories, topics as rules, wiki  # noqa: E402
from tools.pile_topics import COUNTRY, SEED, Kept, paced  # noqa: E402

wiki.TIMEOUT = 30       # secondes : vingt fiches à la fois, c'est parfois long à venir
FIRST = os.path.join(ROOT, "tools", "pile_premiers.txt")        # des personnes
THINGS = os.path.join(ROOT, "tools", "pile_sujets.txt")         # tout le reste
FOOT = os.path.join(ROOT, "tools", "pile_foot.txt")            # des footballeurs, après ces deux listes
EVERY = 2
MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
BORN = re.compile(r"\bn[ée]e?\b[^().]{0,60}?(?:\b(\d{1,2})(?:er)? (%s) )?((?:19|20)\d\d)\b" % "|".join(MONTHS))


def minor(text: str) -> bool:
    """Moins de 18 ans aujourd'hui, d'après le début de la fiche. Sans jour ni mois : au bénéfice du doute, oui."""
    found = BORN.search(text)
    if not found:
        return False
    day, month, year = found.groups()
    today = datetime.date.today()
    born = (int(year), MONTHS.index(month) + 1, int(day)) if month else (int(year), 12, 31)
    return (today.year - born[0]) - ((today.month, today.day) < born[1:]) < 18


def _rows(path) -> dict:
    with open(path, encoding="utf-8") as handle:
        rows = [line.strip().split(" | ", 1) for line in handle if line.strip() and line[0] != "#"]
    assert all(wiki.is_qid(qid) for qid, _ in rows) and len({q for q, _ in rows}) == len(rows), path
    return dict(rows)


def wanted(path=FIRST) -> dict:
    """{identifiant: titre}, dans l'ordre : une page de la liste, une page de celle de X, sans jamais répéter."""
    out, piles = {}, [iter(_rows(path).items()), iter(_rows(path[:-4] + "_x.txt").items())]
    while piles:
        for pile in list(piles):
            found = next(((qid, title) for qid, title in pile if qid not in out), None)
            if found:
                out[found[0]] = found[1]
            else:
                piles.remove(pile)
    return out


def seed():
    with open(SEED, encoding="utf-8") as handle:
        return json.load(handle)


def _pages(folder, lang, titles):
    kept = Kept(folder, lang)
    todo = [t for t in dict.fromkeys(titles) if t not in kept.data]
    for start in range(0, len(todo), 20):
        found = paced(wiki.pages, lang, todo[start:start + 20])
        kept.data.update({t: found.get(t) for t in todo[start:start + 20]})
        kept.save()
        print(lang, min(len(todo), start + 20), "/", len(todo), flush=True)
    return kept.data


def read(folder):
    there = {t["_id"] for t in seed()["topics"]}
    new = {q: title for q, title in dict(_rows(FOOT), **wanted(), **wanted(THINGS)).items() if q not in there}
    _pages(folder, "fr", new.values())
    facts = Kept(folder, "nature")
    todo = [q for q in new if q not in facts.data]
    for start in range(0, len(todo), wiki.BATCH):
        facts.data.update(paced(wiki.entities, todo[start:start + wiki.BATCH]))
        facts.save()
        print("nature", min(len(todo), start + wiki.BATCH), "/", len(todo), flush=True)
    _pages(folder, "en", [facts.data[q]["titles"]["en"] for q in new if facts.data[q]["titles"].get("en")])
    print("lecture finie", flush=True)


def is_country(topic, facts) -> bool:
    """Un pays : d'après sa rubrique ou, pour une page qui n'est pas encore rangée, d'après Wikidata."""
    known = facts.get(topic["_id"]) or {"facts": {"instance_of": []}}
    return "pays" in topic.get("roles", ()) or bool(COUNTRY & set(known["facts"]["instance_of"]))


def mixed(some, rest) -> list:
    """some réparti dans rest, chacun dans son ordre : une page sur EVERY."""
    out, rest = [], list(rest)
    for page in some:
        out += [page] + rest[:EVERY - 1]
        rest = rest[EVERY - 1:]
    return out + rest


def write(folder):
    data, people, foot = seed(), wanted(), _rows(FOOT)
    first = dict(people, **wanted(THINGS))
    assert len(first) == len(people) + len(wanted(THINGS)), "une page est dans les deux listes"
    kept = {t["_id"]: t for t in data["topics"]}
    french, facts, english = (Kept(folder, name).data for name in ("fr", "nature", "en"))
    why = {}
    for qid, title in dict(first, **foot).items():
        if qid in kept:
            continue
        page = dict(french.get(title) or {})
        reason = "page introuvable ou d'un autre sujet" if page.pop("qid", None) != qid else \
            "pas du bon genre" if (categories.HUMAN in facts[qid]["facts"]["instance_of"]) != (qid in people or qid in foot) else \
            "moins de 18 ans" if (qid in people or qid in foot) and minor(page["extract"]) else ""
        if reason:
            why.setdefault(reason, []).append(title)
            continue
        titles, pages = dict(facts[qid]["titles"], fr=page["title"]), {"fr": page}
        other = dict(english.get(titles.get("en")) or {})
        if other and other.pop("qid") == qid:
            pages["en"] = other
        category = categories.classify(qid, facts[qid]["facts"], rules._known_classes(), page["desc"])["category"]
        kept[qid] = {"_id": qid, "titles": titles, "pages": pages, "category": category,
                     "section": rules._SECTION_OF[category], "class_version": categories.VERSION}
    order = [q for q in first if q in kept] + mixed([q for q in foot if q in kept and q not in first],
                                                    [q for q in kept if q not in first and q not in foot])
    order.sort(key=lambda q: is_country(kept[q], facts))        # les pays à la fin, le reste dans le même ordre
    with open(SEED, "w", encoding="utf-8") as handle:
        json.dump(dict(data, version=data["version"] + 1, topics=[kept[q] for q in order]), handle,
                  ensure_ascii=False, separators=(",", ": "))
    for reason, titles in why.items():
        print(len(titles), reason, ":", " | ".join(titles))
    print("sans photo :", " | ".join(kept[q]["titles"]["fr"] for q in dict(first, **foot) if q in kept and not any(
        p["image"] for p in kept[q]["pages"].values())))
    print("écrit : %d pages, dont %d des deux listes en tête, et %d footballeurs mêlés à la suite" % (
        len(order), len([q for q in first if q in kept]), len([q for q in foot if q in kept and q not in first])))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("lire", "ecrire") or not os.path.isdir(sys.argv[2]):
        sys.exit(__doc__)
    read(sys.argv[2]) if sys.argv[1] == "lire" else write(sys.argv[2])
