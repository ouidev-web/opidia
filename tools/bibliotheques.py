"""Fabrique server/livres.json et server/films.json : les livres et les films des bibliothèques de prêt de la Ville de Paris.

    python3 tools/bibliotheques.py DOSSIER     lit le catalogue ouvert de la Ville (licence ODbL), cent fiches à la fois, et le garde dans ce dossier ; relancé, il
                                               part de ce que le dossier contient
    python3 tools/genres.py DOSSIER            demande ensuite à Wikidata le genre et l'année des films, dans le même dossier ; puis relancer le premier

À refaire quand le lexique change (reperes.txt) : les liens des fiches sont écrits dans les fichiers, et un test vérifie qu'ils suivent le lexique du moment.

Ce qui entre : les livres et les films présents dans assez de bibliothèques (SHELVES) pour qu'on puisse les trouver. C'est la seule condition, la même pour
tous ; ce nombre ne compte ensuite jamais dans le classement. D'une série, seul le premier volume ou la première saison entre : c'est par là qu'on commence.
D'une œuvre qui a plusieurs éditions, une seule : la plus présente.

Ce qui n'entre pas : une édition « œuvres complètes », un guide de voyage, un manuel. Les rayons de la politique, de la société, de l'économie, du droit, de la
santé, de la psychologie et de la religion entrent à part (QUIET) : MyIA n'en propose rien d'elle-même, elle ne les ouvre qu'à qui cherche un sujet.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import oeuvres, reperes, sorties, wiki  # noqa: E402

API = "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/tous-les-documents-des-bibliotheques-de-pret/"
TYPE, IN = "libelle_v_smart_et_webopac", "nombre_de_localisations"
FIELDS = "ndeg_de_notice,langue,titre,editeur,date,format,collection,titre_de_serie,ndeg,auteur,%s,categorie_statistique_1,categorie_statistique_2,%s" % (IN, TYPE)
OUT = {"livres": os.path.join(ROOT, "server", "livres.json"), "films": os.path.join(ROOT, "server", "films.json")}

ARTS = ("D701", "D702", "D703", "D704", "D705", "D706", "D707", "D708", "D709", "D710", "D711", "D712", "D101", "D104", "D105", "D801", "D802", "D501", "D502", "D503", "D504", "D505", "D506",
        "D507", "D601", "D604", "D605", "D606", "D002", "D901", "D902", "D903", "D904", "D905", "D906", "D910")
QUIET = ("D301", "D302", "D303", "D305", "D306", "D307", "D308", "D103", "D201", "D202", "D203", "D204", "D602", "D004", "D304", "D607")
# (rayon, il faut au moins tant de bibliothèques) : assez pour en trouver un exemplaire près de chez soi
SHELVES = {
    "livres": ([('%s="Livre adulte" and startswith(categorie_statistique_1,"L")' % TYPE, 20), ('%s="Bande dessinée adulte"' % TYPE, 20)]
               + [('%s="Livre adulte" and startswith(categorie_statistique_1,"%s")' % (TYPE, c), 12) for c in ARTS] + [('%s="Livre adulte" and startswith(categorie_statistique_1,"%s")' % (TYPE, c), 15) for c in QUIET]),
    "films": [('%s="DVD tous publics"' % TYPE, 9), ('%s="DVD > 12 ans"' % TYPE, 9), ('%s="DVD jeunesse"' % TYPE, 14)],
}


def ask(where: str, offset: int) -> dict:
    url = API + "records?" + urllib.parse.urlencode({"select": FIELDS, "where": where, "order_by": "ndeg_de_notice", "limit": 100, "offset": offset})
    for wait in (3, 20, 60):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": wiki.user_agent()}), timeout=60) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as error:
            if error.code != 429 and error.code < 500:
                raise
            time.sleep(wait)
        except OSError:
            time.sleep(wait)
    raise SystemExit("Le catalogue de la Ville ne répond pas.")


def shelf(where: str, least: int) -> list:
    where, rows = "%s and %s>=%d" % (where, IN, least), []
    while True:
        found = ask(where, len(rows))["results"]
        rows += found
        if len(found) < 100 or len(rows) >= 9900:
            return rows


def fetch(kind: str, folder: str) -> list:
    path = os.path.join(folder, kind + ".json") if folder else ""
    if path and os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    with ThreadPoolExecutor(3) as pool:
        rows = [r for part in pool.map(lambda s: shelf(*s), SHELVES[kind]) for r in part]
    if path:
        json.dump(rows, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    return rows


# ---------------------------------------------------------------- lire une fiche

_KINDS = {"texte imprimé", "images animées", "ressource électronique", "texte noté", "image fixe", "multimédia multisupport", "enregistrement sonore", "musique imprimée"}
_CREDIT = re.compile(r"^(?:\[?et al|traduit|trad\.|trad\b|texte|scénario|sc[ée]n|dessin|\[?dessins|couleurs?|illustr|ill\.|préface|préf|postface|avant-propos|introduction|introd|sous la dir|dir\.|édition|[ée]d\.|"
                     r"[ée]tabli|publi[ée]|avec la coll|avec la contrib|adapt|d['’]après|propos recueillis|entretiens? avec|photogr|photos?\b|conception|par |de |story|lettrage|notes|présent|choix|roman traduit|\[par|"
                     r"en collaboration|commentaires? de|encrage|storyboard|réalis)", re.I)
_VOLUME = re.compile(r"^\[?(?:tome|vol\.?|volume|t\.|livre|partie|cycle|n°|saison|épisode)?\s*\[?(\d{1,3}|[ivx]{1,5})\]?\.?\]?$", re.I)
_FROM = re.compile(r"tradui\w* (?:et adapt\w* )?(?:du|de l['’]|de la|des|d['’])\s*([a-zéèêëîïôûüçñ-]+)", re.I)
_SKIP = re.compile(r"\b(?:[oœ]e?uvres? (?:compl[èe]tes|romanesques|choisies)|[oœ]uvres$|romans? et nouvelles$|code (?:de la route|civil|du travail|pénal)|annales|concours|manuel|bescherelle|dictionnaire|grammaire|"
                   r"guide du routard|lonely planet)\b", re.I)


def parts(title: str) -> tuple:
    """(titre, volume, [ce qui suit]). « L'amie prodigieuse | 2 | Texte imprimé | roman | Elena Ferrante »."""
    pieces = [" ".join(p.split()) for p in (title or "").split(" | ") if p.strip()]
    at = next((i for i, p in enumerate(pieces) if p.lower() in _KINDS), None)
    if at is None or not at:
        return "", "", []
    volume = next((m[1] for p in pieces[1:at] for m in [_VOLUME.match(p)] if m), "") or next((re.sub(r"\D", "", p) for p in pieces[1:at] if re.search(r"\d", p)), "")
    return re.sub(r"\s*\[.*?\]\s*$", "", pieces[0]).strip(" ;:,"), volume, pieces[at + 1:]


def person(name: str) -> str:
    """« Ferrante, Elena » : Elena Ferrante."""
    last, _, first = name.partition(", ")
    return " ".join((first + " " + last).split()) if first and not re.search(r"\d", first) else last.strip()


def under(rest: list, authors: list) -> str:
    """Le sous-titre : le premier morceau qui n'est ni un nom, ni une mention de responsabilité."""
    if not rest:
        return ""
    first, names = rest[0], {w for a in authors for w in reperes.key(a).split() if len(w) > 2}
    words = set(reperes.key(first).split())
    if _CREDIT.match(first) or words & names and len(words) <= 6 or re.search(r"\[et al|,\.\.\.", first) or len(rest) == 1 and re.fullmatch(r"(?:[A-ZÉ][\w.'’-]+ ?){2,4}", first):
        return ""
    return re.sub(r"\s*\[.*?\]", "", first)[:140].strip(" ;:,")


FORMS = (("nouvelles", r"\bnouvelles?\b|LNOU"), ("poesie", r"\bpo[ée](?:sie|me)s?\b|LPOE"), ("theatre", r"\bth[ée][âa]tre\b|\bpi[èe]ce en\b|LTH[EPM]"), ("roman", r"\bromans?\b|\bthriller\b|\bpolar\b|LROM|LPOL|LSFI|LHIS|LFAY|LFAN"))


def book(row: dict) -> list:
    """[notice, titre, sous-titre, auteurs, éditeur, année, pages, bibliothèques, rayon, genre, forme, langue d'origine, série] ou rien."""
    title, volume, rest = parts(row.get("titre"))
    authors = [person(a) for a in row.get("auteur") or [] if a][:2]
    shelf_, genre = ((row.get(k) or [""])[0].split(" ")[0] for k in ("categorie_statistique_1", "categorie_statistique_2"))
    genre = "" if genre == "pas" else genre
    number = re.sub(r"\D", "", str(row.get("ndeg") or "")) or volume
    if not title or not authors or (row.get("langue") or "français") != "français" or _SKIP.search(title) or number not in ("", "1", "01", "001", "I", "i") or len(title) > 120:
        return []
    sub = under(rest, authors)
    comic = "dessin" in (row.get(TYPE) or "").lower()
    if comic:
        form = "manga" if shelf_ == "LMAN" else "album"
    elif shelf_[:1] == "L":
        form = next((f for f, p in FORMS if re.search(p, sub + " " + genre + (" " + rest[1] if len(rest) > 1 else ""), re.I)), "lettres")
    else:
        form = "essai"
    known = {"roman", "romans", "nouvelles", "nouvelle", "poesie", "poemes", "theatre", "recit", "recits", "polar", "thriller"}
    sub = "" if set(reperes.key(sub).split()) <= known else sub
    year, pages = re.search(r"(?:19|20)\d\d", row.get("date") or ""), re.search(r"\((\d{2,4}) p", row.get("format") or "")
    source = next((m[1].lower() for m in map(_FROM.search, rest) if m), "")
    series = " ".join((row.get("titre_de_serie") or "").split()) if number else ""
    maker = re.sub(r"\s*\[.*?\]|, (?:impr|DL|cop)\.?$|^Paris$", "", (row.get("editeur") or [""])[0].strip()).strip()
    return [int(row["ndeg_de_notice"]), title, sub, authors, maker[:40], int(year[0]) if year else 0, int(pages[1]) if pages else 0, row[IN], shelf_, genre, form, source,
            series if series and reperes.key(series) != reperes.key(title) else ("=" if series else "")]


_ROLE = re.compile(r"^(.*?),\s*((?:r[ée]al|sc[ée]n|dial|act|comp|aut|idée|mise en sc|chor|adapt|prod|interv|participants?|narr|voix|dir|conception|images?|commentaires?|int)\b.*)$", re.I)


def credits(rest: list) -> dict:
    """{"real": [réalisateurs], "act": [acteurs], "aut": [auteurs adaptés], "comp": [compositeurs]}"""
    out = {"real": [], "act": [], "aut": [], "comp": []}
    for piece in rest:
        m = _ROLE.match(piece)
        if m:
            names = [n.strip(" .[]") for n in re.split(r",\s*|\s+et\s+|\s+&\s+", re.sub(r"\.\.\..*$|\[.*?\]", "", m[1])) if n.strip(" .[]")]
            for key, pattern in (("real", r"r[ée]al|mise en sc"), ("act", r"act|int\b|voix"), ("aut", r"aut"), ("comp", r"comp")):
                if re.search(pattern, m[2], re.I):
                    out[key] += [n for n in names if n not in out[key] and " " in n or key == "act" and n not in out[key]]
    return out


def lasts(text: str) -> tuple:
    """(minutes, nombre d'épisodes) : « (1 h 24 min) », ou « (12 x 45 min) » qui donne la durée d'un épisode."""
    text = re.sub(r"\bheures?\b", "h", text or "")
    many = re.search(r"\(?\s*(\d{1,2})\s*(?:x|fois|épisodes? de)\s*(?:env\.?\s*)?(?:(\d)\s*h)?\s*(\d{1,3})\s*(?:min|mn)", text)
    if many:
        return (int(many[2] or 0) * 60 + int(many[3]), int(many[1]))
    one = re.search(r"(\d{1,2})\s*h\.?\s*(\d{1,2})?\s*(?:min|mn|\))?", text)
    if one:
        return (int(one[1]) * 60 + int(one[2] or 0), 0)
    short = re.search(r"\((?:env\.\s*)?(\d{1,3})\s*(?:min|mn)", text)
    return (int(short[1]), 0) if short else (0, 0)


_NO_HOUR = re.compile(r"sur une simple face \((\d{1,2}) mn\)")        # une partie des fiches a perdu son heure : « (21 mn) » pour un film de 1 h 21


def film(row: dict) -> list:
    """[notice, titre, sous-titre, réalisateurs, acteurs, auteurs adaptés, compositeurs, minutes, épisodes (ou, en négatif, les minutes de la saison), bibliothèques, rayon, genre,
    forme, âge] ou rien."""
    pieces = [p.strip() for p in (row.get("titre") or "").split(" | ")]
    title, volume, rest = parts(row.get("titre"))
    shelf_, genre = ((row.get(k) or [""])[0].split(" ")[0] for k in ("categorie_statistique_1", "categorie_statistique_2"))
    genre, who, (minutes, episodes) = "" if genre == "pas" else genre, credits(rest), lasts(row.get("format"))
    season = re.search(r"saison\s*(\d+)", " ".join(pieces[1:3]), re.I)
    if not title or season and season[1].lstrip("0") != "1" or not season and volume.lstrip("0") not in ("", "1", "I", "i") or re.search(r"coffret|int[ée]grale|collection|\bvol\.", title, re.I):
        return []
    form = ("serie" if genre == "CSTV" or season or episodes > 1 else "docu" if genre == "CDOC" or shelf_[:1] in ("D", "M") else "scene" if shelf_ in ("CDAN", "CSPE") else "film")
    # Le boîtier d'une série dit la durée de la saison entière : celle d'un épisode n'est connue que si elle est écrite.
    whole, minutes = (0, minutes) if form != "serie" or episodes else (minutes, 0)
    if form in ("film", "scene") and _NO_HOUR.search(row.get("format") or ""):
        minutes = 0
    if form != "serie" and minutes and not 20 <= minutes <= 330 or form == "serie" and not (whole or minutes) or not (who["real"] or who["aut"] or who["act"]):
        return []
    sub = under(rest, who["real"] + who["act"] + who["aut"])
    sub = "" if _ROLE.match(rest[0] if rest else "") else sub
    age = 12 if "12" in (row.get(TYPE) or "") else 0
    return [int(row["ndeg_de_notice"]), re.sub(r"\s*[:.,]?\s*saison\s*\d+.*$", "", title, flags=re.I), sub, who["real"][:3], who["act"][:4], who["aut"][:2], who["comp"][:1], minutes, episodes or -whole, row[IN], shelf_, genre, form, age if "jeunesse" not in row[TYPE] else -1]


def only_one(rows: list, by: int, seen_in: int) -> list:
    """Une édition par œuvre : la plus présente dans les bibliothèques."""
    best = {}
    for r in rows:
        key = (sorties.title_key(r[1]), (reperes.key((r[by] or [""])[0]).split() or [""])[-1])
        if key not in best or r[seen_in] > best[key][seen_in]:
            best[key] = r
    return sorted(best.values(), key=lambda r: r[0])


# ---------------------------------------------------------------- ce que dit le rayon

SHELF = {"D705": "peinture", "D706": "photo", "D704": "design", "D703": "sculpture", "D702": "architecture", "D708": "cinema", "D709": "theatre", "D710": "danse", "D101": "philosophie", "D104": "philosophie", "D105": "philosophie",
         "D801": "litterature", "D802": "litterature", "D501": "sciences", "D502": "sciences", "D503": "nature", "D504": "prehistoire", "D505": "sciences", "D506": "nature", "D507": "animaux", "D604": "nature", "D606": "cuisine",
         "D002": "numerique", "D901": "histoire", "D902": "antique", "D903": "histoire", "D904": "histoire", "D905": "histoire", "D906": "paris", "D711": "sport", "LCHI": "asie", "LIND": "asie", "LAFR": "afriques",
         "LMMO": "mediterranee", "LLAT": "ameriques", "CCHI": "asie", "CIND": "asie", "CMMO": "mediterranee", "CAFR": "afriques", "CLAT": "ameriques", "CDAN": "danse"}
GENRE = {"LPOL": ("polar",), "LSFI": ("imaginaire",), "LFAY": ("imaginaire",), "LFAN": ("imaginaire",), "LHIS": ("histoire",), "LPOE": ("poesie",), "LTHE": ("theatre",), "LTHP": ("theatre",), "LTHM": ("theatre",), "LCON": ("contes",),
         "DBIO": ("humains",), "CDRA": ("drame",), "CCDR": ("comedie", "drame"), "CPOL": ("polar",), "CCOM": ("comedie",), "CSFI": ("imaginaire",), "CACT": ("aventure",), "CBIO": ("humains",), "CFAN": ("imaginaire",),
         "CHIS": ("histoire",), "CHOR": ("epouvante",), "CMUS": ("musical",), "CAMO": ("amour",), "CANI": ("animation",), "CWES": ("western",), "CFAY": ("imaginaire",), "CDOC": ("documentaire",)}
TONGUES = {"japonais": "japon", "coréen": "asie", "chinois": "asie", "vietnamien": "asie", "hindi": "asie", "bengali": "asie"}      # « Japon et Corée » sont un seul rayon : la langue d'origine les sépare
STRICT = ("D302", "D303", "D305", "D103", "D201", "D202", "D203", "D204", "D602", "D307")          # politique, économie, droit, psychologie, religion, santé : toujours à part
ASIDE = QUIET + ("D903", "D904", "D905")              # l'histoire récente : seulement si le titre dit une époque ou un sujet du lexique
ARTISTS = {oeuvres.flat(w["title"]): q for q, w in reperes.NAMES.items() if w["kind"] != "oeuvre" and " " in w["title"]}
_ADULT = re.compile(r"\b(?:sex\w*|porno\w*|[ée]roti\w*|prostitu\w*)", re.I)


def shelved_book(r: list) -> list:
    """Une ligne de livres.json : [notice, titre, sous-titre, auteurs, forme, liens, à part, bibliothèques, éditeur, année, pages, langue d'origine, série]."""
    ref, title, sub, authors, maker, year, pages, count, code, genre, form, lang, series = r
    essay = form == "essai"
    said = oeuvres.told(title, sub, essay, " ".join(authors))
    links = [("litterature", "g")] if not essay and form not in ("album", "manga") else [("bd", "g")] if form in ("album", "manga") else []
    links += [("manga", "g"), ("japon", "g")] if form == "manga" else []
    links += [({"poesie": "poesie", "theatre": "theatre"}[form], "g")] if form in ("poesie", "theatre") else []
    crime = essay and genre == "LPOL"                                 # un fait divers : de vraies victimes, pas un roman policier
    links += [(t, "g") for t in GENRE.get(genre, ()) if not crime] + ([(SHELF[code], "r")] if code in SHELF else [])
    links += [(TONGUES[lang], "g")] if lang in TONGUES and not essay else []
    links += said if essay else oeuvres.names(title, sub, False, " ".join(authors))          # le titre d'un roman ne dit pas de quoi il parle : « Le bal » n'est pas un livre sur la danse
    links += [(ARTISTS[oeuvres.flat(a)], "a") for a in authors if oeuvres.flat(a) in ARTISTS]
    text = title + " . " + sub
    if essay:
        # Un rayon à part peut avoir un livre de culture (« l'histoire de la photographie ») : il entre si le lexique y reconnaît un goût dans le titre, et rien de sensible.
        aside = crime or oeuvres.tender(text) or code in STRICT or code in ASIDE and not any(to in reperes.TASTES and to not in ("histoire", "nature", "sciences", "humains") for to, _ in said)
    else:
        aside = bool(_ADULT.search(text))
    form = {"poesie": "poemes", "theatre": "piece"}.get(form, form)          # les noms de livres.py : « théâtre » est déjà une sortie
    return [ref, title, sub, ";".join(a.replace(";", ",") for a in authors), form, oeuvres.pack(links), int(aside), count, maker, year, pages, lang, series]


_EDITION = re.compile(r"blu-?ray|int[ée]grale|version|director|\bvol(?:ume|\.)|\bcut\b|^le film$|[ée]pisode|saison|courts?[- ]m[ée]trage|\bdvd\b|\b3d\b|[ée]dition|coffret|restaur|bonus|film (?:de|r[ée]alis)", re.I)
_OURS = re.compile(r"\b(?:le|la|les|l|un|une|des|du|de|d|et|en|au|aux|nos|mon|ma|mes|sur|pour|dans|sous|sans)\b", re.I)


def whole_title(title: str, sub: str) -> str:
    """Le titre d'un film avec son vrai sous-titre : « Elizabeth : l'âge d'or » n'est pas « Elizabeth ». Son titre original et l'édition du disque n'en sont pas un."""
    sub = sub.split(" = ")[0].strip(" :-")
    if not sub or _EDITION.search(sub) or not (sub[0].islower() or _OURS.search(sub)) or oeuvres.flat(sub).strip() in oeuvres.flat(title):
        return title
    return title + (" " if sub.startswith("et ") else " : ") + sub


def shelved_film(r: list, facts) -> list:
    """Une ligne de films.json : [notice, titre, sous-titre, réalisateurs, forme, liens, à part, bibliothèques, acteurs, auteurs adaptés, minutes, épisodes, année, en famille, Wikidata]."""
    ref, title, sub, real, cast, wrote, _, minutes, many, count, code, genre, form, age = r
    facts = facts or {}
    known = form in ("docu", "scene")
    title = title if known else whole_title(title, sub)
    links = [({"serie": "series", "docu": "documentaire", "scene": "theatre"}.get(form, "cinema"), "g")] if form != "scene" else []
    links += [(t, "g") for t in GENRE.get(genre, ())] + ([(SHELF[code], "r")] if code in SHELF else []) + oeuvres.film_links(facts)
    links += oeuvres.told(title, sub, wide=True) if known else oeuvres.names(title, sub)
    links += [(ARTISTS[oeuvres.flat(n)], letter) for names, letter in ((real, "a"), (wrote, "f")) for n in names if oeuvres.flat(n) in ARTISTS]
    if form != "serie" and facts.get("minutes") and (not minutes or minutes < 45 <= facts["minutes"]):
        minutes = facts["minutes"]                                    # une durée qui a perdu son heure : celle de Wikidata
    aside = oeuvres.tender(title + " . " + sub) or code in ASIDE if known else bool(_ADULT.search(title))
    join = lambda names: ";".join(n.replace(";", ",") for n in names)
    return [ref, title, sub if known else "", join(real), form, oeuvres.pack([x for x in links if x[0] != facts.get("id") or x[1] == "o"]), int(aside), count, join(cast[:3]), join(wrote), minutes, many,
            facts.get("year") or 0, int(age < 0 or bool(oeuvres.FAMILY & set(facts.get("genres") or ()))), facts.get("id") or ""]


def write(name: str, rows: list, when: str) -> None:
    path = OUT[name]
    with open(path + ".tmp", "w", encoding="utf-8") as file:
        json.dump({"read": when, "v": reperes.VERSION, "rows": rows}, file, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)
    print("%s : %d gardés, dont %d à part, %d Ko" % (name, len(rows), sum(r[6] for r in rows), os.path.getsize(path) // 1024))


def films(folder: str) -> list:
    return only_one([x for x in map(film, fetch("films", folder)) if x], 3, 9)


def main() -> None:
    folder = next((a for a in sys.argv[1:] if not a.startswith("-")), "")
    when = time.strftime("%Y-%m-%d")
    write("livres", [shelved_book(r) for r in only_one([x for x in map(book, fetch("livres", folder)) if x], 3, 7)], when)
    path = os.path.join(folder, "wikidata.json") if folder else ""
    facts = json.load(open(path, encoding="utf-8")) if path and os.path.exists(path) else {}
    write("films", [shelved_film(r, facts.get(str(r[0]))) for r in films(folder)], when)


if __name__ == "__main__":
    main()
