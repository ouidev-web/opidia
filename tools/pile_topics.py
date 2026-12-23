"""Agrandit server/seed.json : les pages proposées dans la pile de cartes, sans aucune note.

    python3 tools/pile_topics.py lire DOSSIER      lit Wikipédia (une vingtaine de minutes)
    python3 tools/pile_topics.py ecrire DOSSIER    trie, puis écrit server/seed.json

« lire » demande à Wikimedia les 1 000 pages les plus lues de Wikipédia en français, pour chacun des
douze derniers mois, garde celles qui reviennent au moins MONTHS mois (une page très connue, pas un fait
divers), puis lit leur fiche en français et en anglais et leur nature sur Wikidata. Tout est gardé dans
DOSSIER au fur et à mesure : on peut arrêter et reprendre. Dix requêtes par minute au plus.

Ces pages-là sont surtout des personnes : tools/pile_ajouts.txt ajoute des sujets du quotidien.

« ecrire » retire ce qu'on ne propose pas (tools/pile_exclus.txt, relu à la main : ces pages restent
trouvables par la recherche), les pays et les personnes de moins de 18 ans, corrige les catégories
(tools/pile_rangement.txt), et range le reste de la page la plus lue à la moins lue. Les sujets du simulateur (« base ») restent toujours.
Un sujet qui sort de la liste ne disparaît pas d'Opidia, avec ses notes : il n'est plus dans « les plus connues ».
"""
import datetime
import json
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import categories, topics as rules, wiki  # noqa: E402

MONTHS = 3             # une page qui reste parmi les plus lues au moins trois mois sur douze
READ = 2200            # pages dont on lit la fiche : il en restera moins de la moitié
PAUSE = 6.5
wiki.user_agent = lambda: "page-list/1.0"
SEED = os.path.join(ROOT, "server", "seed.json")
OUT = os.path.join(ROOT, "tools", "pile_exclus.txt")
MORE = os.path.join(ROOT, "tools", "pile_ajouts.txt")
PLACE = os.path.join(ROOT, "tools", "pile_rangement.txt")
COUNTRY = {"Q6256", "Q3624078"}      # « pays », « État souverain »
BORN = re.compile(r"\bn[ée]e?\b[^.()]{0,60}?\b((?:19|20)\d\d)\b")

# Ce qui n'est pas un sujet : pages du site, listes, dates, saisons, épisodes.
NOT_A_TOPIC = re.compile(
    r"^(wikip[ée]dia|sp[ée]cial|portail|fichier|cat[ée]gorie|aide|mod[èe]le|projet|discussion|utilisateur)\b.*:|"
    r"^(liste|d[ée]c[èe]s|saison \d|épisodes?|discographie|filmographie|palmar[èe]s|classement|"
    r"[ée]lections?|[ée]lection|qualifications?|affaire|meurtres?|attentats?|assassinat|disparition)\b|"
    r"^\d{1,4}$|^(\d+er|\d{1,2}) (janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[ûu]t|septembre|octobre|"
    r"novembre|d[ée]cembre)\b|\bsaison \d|\(homonymie\)|^XX|^Porn", re.I)


def paced(function, *args):
    for wait in (0, 60, 120, 300):
        time.sleep(PAUSE + wait)
        try:
            return function(*args)
        except wiki.WikiUnavailable as error:
            print("  nouvel essai :", error, flush=True)
    raise SystemExit("Wikipédia ne répond pas : relancer plus tard, la lecture reprendra où elle en est.")


class Kept:
    """Un fichier JSON du dossier de travail, relu s'il existe déjà."""

    def __init__(self, folder, name):
        self.path = os.path.join(folder, name + ".json")
        self.data = json.load(open(self.path, encoding="utf-8")) if os.path.exists(self.path) else {}

    def save(self):
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle, ensure_ascii=False)


def months():
    day = datetime.date.today().replace(day=1)
    for _ in range(12):
        day = (day - datetime.timedelta(days=1)).replace(day=1)
        yield "%d/%02d" % (day.year, day.month)


def most_read(folder):
    """[(titre, lectures)] : les pages présentes au moins MONTHS mois, les plus lues d'abord."""
    seen = Kept(folder, "lectures")
    for month in months():
        if month not in seen.data:
            answer = paced(wiki.get_json, "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/"
                           "fr.wikipedia/all-access/%s/all-days" % month, {})
            seen.data[month] = {a["article"].replace("_", " "): a["views"]
                                for item in answer.get("items") or [] for a in item["articles"]}
            seen.save()
            print(month, len(seen.data[month]), flush=True)
    total, times = {}, {}
    for month in seen.data.values():
        for title, views in month.items():
            total[title] = total.get(title, 0) + views
            times[title] = times.get(title, 0) + 1
    return sorted(((t, v) for t, v in total.items() if times[t] >= MONTHS and not NOT_A_TOPIC.search(t)),
                  key=lambda x: -x[1])


def lines(path):
    with open(path, encoding="utf-8") as handle:
        return [t.strip() for line in handle if line.strip() and line[0] != "#" for t in line.split("|")]


def places():
    """{titre: catégorie} : les pages rangées à la main. Une catégorie mal écrite arrête tout."""
    out = {}
    with open(PLACE, encoding="utf-8") as handle:
        for line in handle:
            if line.strip() and line[0] != "#":
                category, _, titles = line.partition(" : ")
                assert category in rules._SECTION_OF, category
                out.update((t.strip(), category) for t in titles.split("|"))
    return out


def base():
    with open(SEED, encoding="utf-8") as handle:
        seed = json.load(handle)
    keep = seed.get("base") or [t["_id"] for t in seed["topics"]]
    return seed, [t for t in seed["topics"] if t["_id"] in keep]


def views(folder, titles):
    """Les lectures des trente derniers jours, ramenées à un an, pour les pages qui ne sont pas dans les listes."""
    seen = Kept(folder, "autres")
    todo = [t for t in titles if t not in seen.data]
    for start in range(0, len(todo), 20):
        part, more = todo[start:start + 20], {}
        found = dict.fromkeys(part, 0)
        while True:
            answer = paced(wiki.get_json, "https://fr.wikipedia.org/w/api.php", dict({
                "action": "query", "format": "json", "formatversion": "2", "redirects": "1",
                "prop": "pageviews", "pvipdays": "30", "titles": "|".join(part)}, **more))
            query = answer.get("query") or {}
            moved = {m["from"]: m["to"] for step in ("normalized", "redirects") for m in query.get(step) or []}
            count = {p["title"]: sum(v or 0 for v in (p.get("pageviews") or {}).values()) for p in query.get("pages") or []}
            for title in part:
                final = moved.get(moved.get(title, title), moved.get(title, title))
                found[title] = max(found[title], count.get(final, 0) * 365 // 30)
            more = answer.get("continue")
            if not more:
                break
        seen.data.update(found)
        seen.save()
        print("lectures", start + len(part), "/", len(todo), flush=True)
    return {t: seen.data[t] for t in titles}


def candidates(folder):
    """[(titre, lectures)] : les pages les plus lues, puis les ajouts et la base, avec leurs lectures."""
    ranked = dict(most_read(folder)[:READ])
    others = [t for t in lines(MORE) + [t["titles"]["fr"] for t in base()[1] if t["titles"].get("fr")] if t not in ranked]
    return sorted(dict(ranked, **views(folder, list(dict.fromkeys(others)))).items(), key=lambda x: -x[1])


def read(folder):
    ranked = candidates(folder)
    print(len(ranked), "pages à lire", flush=True)
    out = set(lines(OUT))
    titles = [t for t, _ in ranked if t not in out]
    french, facts, english = Kept(folder, "fr"), Kept(folder, "nature"), Kept(folder, "en")
    todo = [t for t in titles if t not in french.data]
    for start in range(0, len(todo), 20):
        part = todo[start:start + 20]
        found = paced(wiki.pages, "fr", part)
        french.data.update({t: found.get(t) for t in part})
        french.save()
        print("fr", start + len(part), "/", len(todo), flush=True)
    # Une carte est d'abord une photo : une page sans image libre n'est pas proposée.
    good = [french.data[t] for t in titles if french.data.get(t) and french.data[t]["image"]]
    qids = [p["qid"] for p in good]
    todo = [q for q in dict.fromkeys(qids) if q not in facts.data]
    for start in range(0, len(todo), wiki.BATCH):
        facts.data.update(paced(wiki.entities, todo[start:start + wiki.BATCH]))
        facts.save()
        print("nature", start, "/", len(todo), flush=True)
    todo = [facts.data[q]["titles"]["en"] for q in dict.fromkeys(qids)
            if facts.data[q]["titles"].get("en") and facts.data[q]["titles"]["en"] not in english.data]
    for start in range(0, len(todo), 20):
        part = todo[start:start + 20]
        found = paced(wiki.pages, "en", part)
        english.data.update({t: found.get(t) for t in part})
        english.save()
        print("en", start + len(part), "/", len(todo), flush=True)
    parents = Kept(folder, "classes")
    with open(os.path.join(ROOT, "server", "wd_classes.json"), encoding="utf-8") as handle:
        shipped = json.load(handle)
    frontier = set().union(*(categories.start_classes(q, facts.data[q]["facts"]) for q in dict.fromkeys(qids)))
    seen = set(frontier)
    for _ in range(categories.MAX_DEPTH):
        known = {q: shipped.get(q, parents.data.get(q)) for q in frontier if q in shipped or q in parents.data}
        missing = sorted(frontier - set(known))
        for start in range(0, len(missing), wiki.BATCH):
            fetched = paced(wiki.class_parents, missing[start:start + wiki.BATCH])
            parents.data.update(fetched)
            known.update(fetched)
            parents.save()
        print("classes", len(frontier), "dont lues", len(missing), flush=True)
        frontier = {p for q in frontier for p in known.get(q, ())} - seen
        seen |= frontier
    print("lecture finie", flush=True)


def write(folder):
    seed, old = base()
    old = {t["_id"]: t for t in old}
    french, facts, english = (Kept(folder, name).data for name in ("fr", "nature", "en"))
    with open(os.path.join(ROOT, "server", "wd_classes.json"), encoding="utf-8") as handle:
        parents = dict(Kept(folder, "classes").data, **json.load(handle))
    out, kept, why, by_hand = set(lines(OUT)), {}, {}, places()
    year = datetime.date.today().year
    for title, count in candidates(folder):
        page = dict(french.get(title) or {})
        qid = page.pop("qid", None)
        if not qid or qid in kept:
            continue
        born = BORN.search(page["extract"]) if "Q5" in (facts.get(qid) or {"facts": {"instance_of": []}})["facts"]["instance_of"] else None
        reason = "" if qid in old else "écartée à la main" if title in out or page["title"] in out else \
            "pas un sujet" if NOT_A_TOPIC.search(page["title"]) else "sans photo" if not page["image"] else \
            "pays" if COUNTRY & set(facts[qid]["facts"]["instance_of"]) else \
            "moins de 18 ans" if born and year - int(born.group(1)) <= 18 else ""
        if reason:
            why.setdefault(reason, []).append(page["title"])
            continue
        if qid in old:
            kept[qid] = old[qid]
            continue
        titles = dict(facts[qid]["titles"], fr=page["title"])
        pages = {"fr": page}
        other = dict(english.get(titles.get("en")) or {})
        if other and other.pop("qid") == qid:
            pages["en"] = other
        category = by_hand.pop(page["title"], None) or \
            categories.classify(qid, facts[qid]["facts"], parents, page["desc"])["category"]
        kept[qid] = {"_id": qid, "titles": titles, "pages": pages, "category": category,
                     "section": rules._SECTION_OF[category], "class_version": categories.VERSION}
    kept.update((q, t) for q, t in old.items() if q not in kept)          # jamais lues : à la fin
    with open(SEED, "w", encoding="utf-8") as handle:
        json.dump({"version": seed["version"] + 1, "base": list(old), "topics": list(kept.values())}, handle,
                  ensure_ascii=False, separators=(",", ": "))
    if by_hand:
        print("rangées à la main mais absentes de la liste :", " | ".join(by_hand))
    for reason, titles in why.items():
        print(len(titles), reason, ":", " | ".join(titles))
    count = {}
    for t in kept.values():
        count[t["category"]] = count.get(t["category"], 0) + 1
    print(len(kept), "pages ;", sorted(count.items(), key=lambda x: -x[1]))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("lire", "ecrire") or not os.path.isdir(sys.argv[2]):
        raise SystemExit(__doc__)
    read(sys.argv[2]) if sys.argv[1] == "lire" else write(sys.argv[2])
