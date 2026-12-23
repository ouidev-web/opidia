#!/usr/bin/env python3
"""Photos du simulateur du site (web/index.html).

Le simulateur montre des sujets qui sont des pages Wikipedia. Ce script
demande à Wikipedia, pour chaque page, son image sous licence libre (une
vignette), l'auteur et la licence de cette image, ainsi que le titre de la
page française du sujet (pour les liens de la version française du site),
puis réécrit le bloc PHOTOS de web/index.html. Une page sans image libre
garde son pictogramme ; une page sans version française garde son lien
vers la page anglaise.

    python3 tools/sim_photos.py            met à jour web/index.html
    python3 tools/sim_photos.py --check    montre le résultat sans rien écrire

À relancer après avoir ajouté un sujet dans SEED ou RECOS. Une douzaine de
requêtes : au-delà de la limite de Wikipedia (10 par minute sans contact), le
script attend de lui-même que Wikipedia le laisse reprendre.
"""
import ast
import html
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from server import wiki  # noqa: E402

SITE = os.path.join(ROOT, "web", "index.html")
API = "https://en.wikipedia.org/w/api.php"
START = "/* PHOTOS:START"
END = "/* PHOTOS:END */"
THUMB, LARGE = 120, 500

# Sujets dont la page Wikipedia n'a pas d'image libre, ou seulement une carte,
# un schéma ou un graphique illisible en vignette : la photo est prise sur une
# autre page Wikipedia, qui montre le sujet.
ALIAS = {
    "Proportional_representation": "Ballot_box",
    "Compulsory_voting": "Polling_place",
    "Four-day_workweek": "Office",
    "Remote_work": "Laptop",
    "Daylight_saving_time": "Clock",
    "Rent_regulation": "Apartment",
    "Free_trade": "Container_ship",
    "Organic_farming": "Vegetable",
    "Genetically_modified_food": "Maize",
    "Artificial_intelligence": "Humanoid_robot",
    "Cryptocurrency": "Bitcoin",
    "Veganism": "Salad",
    "2030_FIFA_World_Cup": "FIFA_World_Cup_Trophy",
    "Streaming_media": "Television_set",
    "K-pop": "BTS",
    "Patagonia": "Torres_del_Paine_National_Park",
    "Chernobyl_(miniseries)": "Chernobyl_Nuclear_Power_Plant",
}

# Sujets qui gardent le pictogramme de leur catégorie : aucune image ne les
# montre bien (l'image de leur page est une vidéo ou une illustration).
SKIP = frozenset((
    "Universal_basic_income",
    "Social_media",
))

# Sujets dont la page anglaise n'est reliée à aucune page française dans
# Wikipedia : la page française qui traite le même sujet, choisie à la main.
FRENCH = {
    "Cash": "Monnaie_fiduciaire",
    "Solar_power": "Énergie_solaire",
}


def rows(source: str, opening: str, closing: str) -> list:
    """Les lignes d'un tableau de données du script de la page."""
    start = source.index(opening) + len(opening)
    block = source[start:source.index(closing, start)]
    found = []
    for line in block.splitlines():
        line = line.strip().rstrip(",")
        if line.startswith("["):
            found.append(ast.literal_eval(line))
    return found


def ask(params: dict) -> dict:
    """Une requête à Wikipedia, en attendant si elle demande de ralentir."""
    params = dict(params, action="query", format="json", formatversion="2")
    for _ in range(4):
        try:
            return wiki.get_json(API, params) or {}
        except wiki.WikiBusy as busy:
            print("  Wikipedia demande d'attendre %d s…" % busy.retry_after)
            time.sleep(busy.retry_after + 1)
    raise SystemExit("Wikipedia limite les requêtes : réessayer dans quelques minutes.")


def chunks(items: list, size: int = 50):
    for index in range(0, len(items), size):
        yield items[index:index + size]


def page_images(titles: list, width: int) -> dict:
    """{titre demandé: (adresse de la vignette, nom du fichier)}."""
    found = {}
    for chunk in chunks(titles):
        query = ask({"prop": "pageimages", "piprop": "thumbnail|name", "pithumbsize": width,
                     "pilicense": "free", "pilimit": "50", "redirects": "1",
                     "titles": "|".join(chunk)}).get("query") or {}
        renamed = {}
        for step in ("normalized", "redirects"):
            for item in query.get(step) or ():
                renamed[item["from"]] = item["to"]
        pages = {page["title"]: page for page in query.get("pages") or ()}
        for title in chunk:
            final = title
            for _ in range(3):
                final = renamed.get(final, final)
            page = pages.get(final) or {}
            if page.get("thumbnail") and page.get("pageimage"):
                found[title] = (page["thumbnail"]["source"], page["pageimage"])
        time.sleep(1)
    return found


def french_titles(titles: list) -> dict:
    """{titre anglais: titre de la page française}, pour les pages qui en ont une."""
    found = {}
    for chunk in chunks(titles):
        query = ask({"prop": "langlinks", "lllang": "fr", "lllimit": "max", "redirects": "1",
                     "titles": "|".join(chunk)}).get("query") or {}
        renamed = {}
        for step in ("normalized", "redirects"):
            for item in query.get(step) or ():
                renamed[item["from"]] = item["to"]
        pages = {page["title"]: page for page in query.get("pages") or ()}
        for title in chunk:
            final = title
            for _ in range(3):
                final = renamed.get(final, final)
            links = (pages.get(final) or {}).get("langlinks") or ()
            if links and links[0].get("title"):
                found[title] = links[0]["title"].replace(" ", "_")
        time.sleep(1)
    return found


def clean(text: str, limit: int = 70) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip(" .,;")
    assumed = re.match(r"No machine-readable author provided\. (.+?) assumed", text)
    if assumed:
        text = assumed.group(1)
    text = re.sub(r"\bUser:", "", text)
    return text if len(text) <= limit else text[:limit - 1].rstrip(" ,;") + "…"


def credits(files: list) -> dict:
    """{nom du fichier: « auteur, licence »}."""
    found = {}
    for chunk in chunks(files):
        query = ask({"prop": "imageinfo", "iiprop": "extmetadata",
                     "iiextmetadatafilter": "Artist|LicenseShortName",
                     "titles": "|".join("File:" + name for name in chunk)}).get("query") or {}
        renamed = {item["to"]: item["from"] for item in query.get("normalized") or ()}
        for page in query.get("pages") or ():
            asked = renamed.get(page["title"], page["title"])
            name = asked.split(":", 1)[1]
            meta = ((page.get("imageinfo") or [{}])[0]).get("extmetadata") or {}
            author = clean((meta.get("Artist") or {}).get("value"))
            licence = clean((meta.get("LicenseShortName") or {}).get("value"), 40)
            found[name] = ", ".join(part for part in (author, licence) if part) or "Wikimedia Commons"
        time.sleep(1)
    return found


def main() -> None:
    check = "--check" in sys.argv[1:]
    with open(SITE, encoding="utf-8") as handle:
        source = handle.read()
    topics = [row[3] for row in rows(source, "var SEED = [", "\n  ];") if row[3]]
    recos = [row[5] for row in rows(source, "var RECOS = [", "\n  ].map(") if row[5]]
    wanted = [title for title in dict.fromkeys(topics + recos) if title not in SKIP]
    print("%d pages Wikipedia (%d sujets, %d recommandations)" % (len(wanted), len(topics), len(recos)))

    source_of = {title: ALIAS.get(title, title) for title in wanted}
    sources = list(dict.fromkeys(source_of.values()))
    by_source = page_images(sources, THUMB)
    small = {title: by_source[page] for title, page in source_of.items() if page in by_source}
    # Large pictures, for every page: the cards to rate, the covers of the recommendations
    # and the first headline of the front page
    big = list(wanted)
    big_sources = list(dict.fromkeys(source_of[title] for title in big if title in small))
    by_big = page_images(big_sources, LARGE)
    large = {title: by_big[source_of[title]] for title in big if source_of.get(title) in by_big}
    names = sorted({name for _, name in small.values()})
    by_file = credits(names)

    photos = {}
    for title in wanted:
        if title not in small:
            continue
        url, name = small[title]
        entry = [url, name.replace("_", " "), by_file.get(name) or by_file.get(name.replace("_", " ")) or "Wikimedia Commons"]
        if title in large:
            entry.append(large[title][0])
        photos[title] = entry

    missing = [title for title in wanted if title not in photos]
    print("%d avec photo, %d sans (pictogramme) : %s" % (len(photos), len(missing), ", ".join(missing) or "aucune"))

    everything = list(dict.fromkeys(topics + recos))
    french = french_titles(everything)
    for title, name in FRENCH.items():
        if title in everything:
            french.setdefault(title, name)
    without = [title for title in everything if title not in french]
    print("%d avec une page en français, %d sans (lien vers la page anglaise) : %s"
          % (len(french), len(without), ", ".join(without) or "aucune"))

    lines = ["    %s: %s" % (json.dumps(title, ensure_ascii=False), json.dumps(entry, ensure_ascii=False))
             for title, entry in photos.items()]
    french_lines = ["    %s: %s" % (json.dumps(title, ensure_ascii=False), json.dumps(name, ensure_ascii=False))
                    for title, name in french.items()]
    block = ("  var PHOTOS = {\n" + ",\n".join(lines) + "\n  };\n"
             + "  var WIKI_FR = {\n" + ",\n".join(french_lines) + "\n  };\n  ")
    head = source.index(START)
    body_start = source.index("\n", head) + 1
    updated = source[:body_start] + block + source[source.index(END, body_start):]
    if check:
        print(block)
    elif updated != source:
        with open(SITE, "w", encoding="utf-8") as handle:
            handle.write(updated)
        print("web/index.html mis à jour.")
    else:
        print("Rien à changer.")


if __name__ == "__main__":
    main()
