"""Fabrique server/photos.json : une image pour les livres et les films que MyIA propose.

    python3 tools/photos.py DOSSIER     garde dans ce dossier ce que chaque source a répondu ; relancé, il reprend où il en était

Trois sources, et rien d'autre :
  - la couverture d'un livre, par son ISBN : Open Library, qui les sert aux pages publiques. On ne garde que son numéro, avec les premières phrases de la présentation
    du livre quand Open Library en a une en français (blurb) ;
  - la photo d'un film, quand Wikimedia Commons en a une, par son numéro Wikidata ;
  - à défaut, le portrait libre d'une personne qui y joue, qui l'a réalisé ou qui a écrit le livre, sur Wikimedia Commons. La page trouvée doit porter ce nom et dire
    ce métier : un homonyme, un tombeau, une signature ou un logo n'entrent pas.
On garde un nom de fichier, jamais une image. À relancer après tools/bibliotheques.py et tools/ecoute.py. Wikimedia accorde dix demandes par minute : compter une
demi-heure la première fois.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import histoires, photos, rayons, sorties, wiki  # noqa: E402

OUT = os.path.join(ROOT, "server", "photos.json")
CITY = "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/tous-les-documents-des-bibliotheques-de-pret/records"
SLOW = 6.5              # secondes entre deux demandes à Wikimedia
PLAYS = re.compile(r"act(?:eu|ri)|com[ée]di|r[ée]alisat|cin[ée]aste|sc[ée]narist|humorist|metteu|chant|danseu|mannequin|musicien|compositeu|animat|documentarist|photograph|artiste|dramaturg|[ée]criv", re.I)
WRITES = re.compile(r"[ée]criv|romanci|auteu|autrice|po[èée]t|philosoph|histori|essayist|journalist|dessinat|sc[ée]narist|dramaturg|sociolog|anthropolog|ethnolog|critique|psych|universitair|profess|linguist|scientifi|physici|chimist|biolog|"
                    r"math[ée]mati|[ée]conomist|politolog|g[ée]ograph|arch[ée]olog|pr[ée]histor|pal[ée]o|illustrat|tradu|[ée]dit|artist|peintr|sculpt|photograph|architect|cuisini|p[âa]tissi|musicolog|naturalist|botanist|navigat|explorat|bd|bande"
                    r"|r[ée]alisat|cin[ée]ast|compositeu|mangaka|conteu|philolog|chroniqueu|m[ée]decin|neuro|informati|paysagist|jardini|r[ée]sistant|conserva|sp[ée]cialist|chercheu|th[ée]olog|juriste|avocat", re.I)


def get(url: str, params: dict) -> dict:
    request = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers={"User-Agent": wiki.user_agent(), "Accept": "application/json"})
    for wait in (5, 30, 90):
        try:
            with urllib.request.urlopen(request, timeout=40) as answer:
                return json.load(answer)
        except OSError as error:
            print("  attente", wait, type(error).__name__, flush=True)
            time.sleep(wait)
    raise SystemExit("Une source ne répond pas : relancer plus tard, l'outil reprendra.")


def slow(url: str, params: dict) -> dict:
    """Une demande à Wikimedia. S'il demande d'attendre, on attend ce qu'il dit."""
    time.sleep(SLOW)
    for _ in range(6):
        try:
            return wiki.get_json(url, params)
        except wiki.WikiBusy as busy:
            time.sleep(busy.retry_after + 1)
        except wiki.WikiUnavailable:
            time.sleep(20)
    raise SystemExit("Wikimedia ne répond pas : relancer plus tard, l'outil reprendra.")


def lots(items, size: int) -> list:
    items = list(items)
    return [items[i:i + size] for i in range(0, len(items), size)]


def books(rows: list, had: dict, save) -> None:
    """La couverture de chaque livre : {numéro de notice: [numéro de couverture, numéro d'édition]}, ou [] s'il n'y en a pas."""
    todo = [r[0] for r in rows if str(r[0]) not in had]

    def codes(lot):
        found = get(CITY, {"where": "ndeg_de_notice in (%s)" % ",".join('"%s"' % i for i in lot), "select": "ndeg_de_notice,isbn,ean", "limit": 100}).get("results") or []
        return {x["ndeg_de_notice"]: re.sub(r"[^0-9X]", "", (x.get("ean") or x.get("isbn") or "").upper()) for x in found}
    for four in lots(lots(todo, 100), 3):
        with ThreadPoolExecutor(3) as pool:
            isbn = {k: v for d in pool.map(codes, four) for k, v in d.items()}
        for lot in lots([i for l in four for i in l], 100):
            asked = {"ISBN:" + isbn[str(i)]: i for i in lot if len(isbn.get(str(i), "")) in (10, 13)}
            found = get("https://openlibrary.org/api/books", {"bibkeys": ",".join(asked), "format": "json"}) if asked else {}
            for i in lot:
                had[str(i)] = []
            for k, x in found.items():
                cover, page = re.search(r"/b/id/(\d+)-", x.get("thumbnail_url") or ""), re.search(r"/books/(OL\d+M)", x.get("info_url") or "")
                if cover and page and k in asked:
                    had[str(asked[k])] = [int(cover[1]), page[1]]
            time.sleep(1.2)
        save()
        print("livres", len(had), "couvertures", sum(bool(v) for v in had.values()), flush=True)


_PRAISE = re.compile(r"\b(?:Times|Journal|Magazine|Télérama|Figaro|Express|Libération|Le Monde|Elle|Guardian|Telegraph|Lire|prix|bestseller|best-seller|exemplaires|traduit|inédit|auteure? (?:de|du|d')|r[ée][ée]dition|quatri[èe]me de couverture|collection|présentation de l'éditeur)\b", re.I)


def blurb(text: str) -> str:
    """Une ou deux phrases en français qui disent de quoi parle le livre. « » si le texte est abîmé ou dans une autre langue."""
    text = re.sub(r"\*+|_{2,}|<[^>]+>|\[[^\]]*\]\([^)]*\)", "", text or "").replace("''", '"').strip()
    text = re.sub(r"^.{0,12}4e de couverture indique\s*:\s*\"?", "", text)
    lines = [" ".join(x.split()) for x in re.split(r"[\r\n]+| / / ", text)]
    parts = [p.strip() for x in lines for p in re.split(r"(?<=[a-zà-ÿ»)][.!?…])\s*(?=[«\"“A-ZÀ-Þ0-9])", x) if x]
    whole = len(parts)
    while parts and (len(parts[0]) < 40 or _PRAISE.search(parts[0]) or parts[0][-1] not in ".!?…»\"”" or parts[0][0] in "\"“«" or parts[0].count("«") != parts[0].count("»") or parts[0].count('"') % 2 or parts[0].upper() == parts[0] or re.match(r"(?:Roman|R[ée]cit|Nouvelles?|Th[ée][âa]tre) [\w ]{0,40}[.(]", parts[0])):
        parts.pop(0)
    if len(parts) < whole and re.match(r"(?:Il|Elle|Ils|Elles|Ce|Cet|Cette|Ces|C'|C’|Son|Sa|Ses|Leurs?|Et|Mais|Car|Or|Donc|Pourtant|Heureusement|Comme|Alors|Aussi|Puis|Ainsi|On)\b", parts[0] if parts else "Il"):
        return ""                                       # le début manque : la suite ne se comprend pas seule
    kept = parts[:1] + [p for p in parts[1:2] if not _PRAISE.search(p) and p[-1] in ".!?…"]
    said = histoires.short(" ".join(kept), 240)
    if len(said) < 50 or not re.search(r"\b(?:le|la|les|des|une?|est|dans|qui|du)\b", said) or re.search(r"\b(?:the|and|with|der|und|della|los)\b", said) or len(said) > 110 and not re.search(r"[éèàêçôîâ]", said) or re.search(r"[ʹ�]|\w\?\w|\b[ld] [a-zé]|\bqu [a-zé]| uvre", said):
        return ""
    return re.sub(r"\s+([,.])", r"\1", said)


_BARE = re.compile(r"\bnue?s?\b|[ée]roti|Helmut Newton|\bAraki\b", re.I)          # ces livres gardent la couverture dessinée par l'app


def texts(had: dict, says: dict, save) -> None:
    """says : {numéro d'édition: la présentation que donne Open Library, ou « »}."""
    for lot in lots([x[1] for x in had.values() if x and x[1] not in says], 90):
        found = get("https://openlibrary.org/api/books", {"bibkeys": ",".join("OLID:" + i for i in lot), "format": "json", "jscmd": "details"})
        for i in lot:
            text = ((found.get("OLID:" + i) or {}).get("details") or {}).get("description") or ""
            says[i] = text.get("value") or "" if isinstance(text, dict) else text
        save()
        time.sleep(1.2)


def films(ids: list, had: dict, save) -> None:
    for lot in lots([q for q in ids if q not in had], 50):
        found = slow("https://www.wikidata.org/w/api.php", {"action": "query", "titles": "|".join(lot), "prop": "pageimages", "piprop": "name|thumbnail", "pithumbsize": 500, "pilimit": 50, "pilicense": "free", "format": "json", "formatversion": 2})
        got = {p["title"]: photos.picture(p) for p in (found.get("query") or {}).get("pages") or ()}
        had.update({q: got.get(q, "") for q in lot})
        save()
        print("films", len(had), "photos", sum(bool(v) for v in had.values()), flush=True)


def people(names: dict, had: dict, save) -> None:
    """names : {nom: métier attendu}."""
    for lot in lots([n for n in names if n not in had and "|" not in n and 4 < len(n) < 60], 50):
        found = slow("https://fr.wikipedia.org/w/api.php", {"action": "query", "titles": "|".join(lot), "redirects": 1, "prop": "pageimages|description|pageprops", "ppprop": "disambiguation", "piprop": "name|thumbnail",
                                                             "pithumbsize": 500, "pilimit": 50, "pilicense": "free", "format": "json", "formatversion": 2}).get("query") or {}
        moved = {x["from"]: x["to"] for x in (found.get("normalized") or []) + (found.get("redirects") or [])}
        pages = {p["title"]: p for p in found.get("pages") or ()}
        for name in lot:
            end = name
            for _ in range(3):
                end = moved.get(end, end)
            page = pages.get(end) or {}
            fine = "disambiguation" not in (page.get("pageprops") or {}) and names[name].search(page.get("description") or "")
            had[name] = photos.picture(page) if fine else ""
        save()
        print("personnes", len(had), "portraits", sum(bool(v) for v in had.values()), flush=True)


def main(folder: str) -> None:
    path = os.path.join(folder, "photos-carnet.json")
    book = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"book": {}, "film": {}, "who": {}}

    def save():
        with open(path + ".neuf", "w", encoding="utf-8") as file:
            json.dump(book, file, ensure_ascii=False)
        os.replace(path + ".neuf", path)
    read, seen, heard = rayons.read("livres.json")["rows"], rayons.read("films.json")["rows"], rayons.read("ecoute.json")["rows"]
    books(read, book["book"], save)
    texts(book["book"], book.setdefault("says", {}), save)
    films(dict.fromkeys(r[14] for r in seen if r[14]), book["film"], save)
    own = lambda r: photos.fits(book["film"].get(r[14]) or "", r[1], photos.names(r[8]) + photos.names(r[3]))
    bare = lambda r: not own(r) and not any(book["who"].get(n) for n in photos.of_film(r[8], r[3]))
    people({**{photos.names(r[3])[0]: WRITES for r in read if r[3] and not book["book"][str(r[0])]}, **{photos.names(r[3])[0]: WRITES for r in heard if photos.names(r[3])}}, book["who"], save)
    for turn in range(4):                               # la première personne du générique ; pour les films encore sans image, la suivante
        people({n[turn]: PLAYS for r in seen if bare(r) for n in (photos.of_film(r[8], r[3]),) if len(n) > turn}, book["who"], save)
    used = {n for r in seen for n in photos.of_film(r[8], r[3])} | {n for r in read + heard for n in photos.names(r[3])[:1]}
    bare_ones = {str(r[0]) for r in read if _BARE.search(r[1] + " " + r[2] + " " + r[3])}
    out = {"read": sorties.today().isoformat(), "book": {k: v[:2] + [blurb(book["says"].get(v[1]))] for k, v in book["book"].items() if v and k not in bare_ones}, "film": {r[14]: book["film"][r[14]] for r in seen if r[14] and own(r)}, "who": {k: v for k, v in sorted(book["who"].items()) if v and k in used}}
    with open(OUT, "w", encoding="utf-8") as file:
        json.dump(out, file, ensure_ascii=False, separators=(",", ":"))
    print({k: len(v) for k, v in out.items() if k != "read"}, os.path.getsize(OUT) // 1000, "ko")


if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        raise SystemExit(__doc__)
    main(sys.argv[1])
