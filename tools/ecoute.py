"""Fabrique server/ecoute.json : ce que MyIA peut proposer à écouter.

    python3 tools/ecoute.py DOSSIER     garde dans ce dossier ce que chaque éditeur a répondu ; relancé, il part de ce que le dossier contient

Deux familles :
  - les émissions, entretiens et conférences que des institutions et ARTE Radio publient dans un flux ouvert à toute application de podcast (SHOWS). On en
    garde le titre, l'émission, qui parle, la durée, la date, le lien officiel, l'adresse de l'image du flux et le début du texte de présentation (presents). Pas le
    son. Ce texte sert aussi, ici, à reconnaître un sujet sensible et les noms cités ;
  - les livres audio en français de LibriVox, lus par des volontaires et versés au domaine public, avec la durée de leur premier chapitre.

Un épisode entre s'il est en français, s'il dure au moins deux minutes, et si on peut commencer par lui : d'une série en plusieurs parties, seulement la première.
À relancer quand on veut ; une fois par mois suffit.
"""
import collections
import datetime
import email.utils
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import histoires, oeuvres, reperes, sorties, wiki  # noqa: E402

OUT = os.path.join(ROOT, "server", "ecoute.json")
ITUNES = {"i": "http://www.itunes.com/dtds/podcast-1.0.dtd"}
COLLEGE, ACAST = "https://podcast.college-de-france.fr/%s.xml", "https://feeds.acast.com/public/shows/%s"
RADIO = "https://www.arteradio.com/xml_%s&partner=applepodcast"

# clé : (source, l'adresse du flux, le format, les goûts de toute l'émission)
SHOWS = {
    "cdf-selection": ("college", COLLEGE % "xml/general", "cours", ()),
    **{"cdf-" + key: ("college", COLLEGE % ("xml2/" + path), "cours", tastes) for key, path, tastes in (
        ("marx", "cdf10-137", ("litterature",)), ("compagnon", "cdf10-27", ("litterature",)), ("zink", "cdf10-26", ("litterature", "medieval")), ("edwards", "cdf10-29", ("litterature", "poesie")),
        ("manguel", "cdf8-154", ("litterature",)), ("mouawad", "wajdi-mouawad", ("theatre",)), ("denis", "claire-denis", ("cinema",)), ("peeters", "bpeeters", ("bd",)), ("boucheron", "cdf8-100", ("histoire",)),
        ("lumieres", "histoiredeslumieres-alilti", ("histoire",)), ("hublin", "cdf4-78", ("prehistoire",)), ("brunet", "cdf4-9", ("prehistoire",)), ("coulon", "coulon-civilisation", ("antique",)), ("brun", "cdf8-65", ("antique",)),
        ("mantovani", "cdf8-132", ("antique",)), ("fauvelle", "cdf8-133", ("histoire", "afriques")), ("subrahmanyam", "cdf8-112", ("histoire",)), ("robert", "cdf8-53", ("japon",)), ("cohen", "cdf8-82", ("architecture",)),
        ("recht", "cdf8-48", ("anciens", "medieval")), ("clement", "cdf14-52", ("nature",)), ("combes", "cdf11-86", ("espace",)), ("berry", "cdf11-60", ("numerique",)), ("lecun", "cdf11-106", ("numerique",)),
        ("sagot", "benoit-sagot", ("numerique",)), ("menger", "cdf5-69", ("humaines",)), ("descola", "cdf7-15", ("humaines",)))},
    "bnf": ("bnf", ACAST % "5d84d37cf721f89940031fb4", "cours", ()),
    "bpi": ("bpi", ACAST % "67a4efdb340a5590cd606bf2", "entretien", ("litterature",)),
    "pompidou-oeuvres": ("pompidou", ACAST % "5c9e34e6e81c98457cad4a32", "podcast", ("moderne",)),
    "pompidou-expositions": ("pompidou", ACAST % "5c9e4fc6fc1410f3090ab07a", "podcast", ("moderne",)),
    "museum": ("museum", ACAST % "bb1d4404-da44-4fd7-829b-2172ec8242d3", "podcast", ("nature", "sciences")),
    "cnrs": ("cnrs", "https://feed.ausha.co/k11jwfkmvn27", "podcast", ("sciences",)),
    "parismusees": ("parismusees", "https://feed.ausha.co/DP02VFLp8G0v", "podcast", ("paris",)),
    "philharmonie": ("philharmonie", "https://feeds.megaphone.fm/cles-du-classique", "podcast", ("classique",)),
    "cinematheque": ("cinematheque", "https://feeds.soundcloud.com/users/soundcloud:users:26334342/sounds.rss", "entretien", ("cinema",)),
    "bookmakers": ("arteradio", RADIO % "sound_serie?seriename=%22Bookmakers%22", "entretien", ("litterature",)),
    "dates": ("arteradio", RADIO % "sound_emission?emissionname=quand-l-histoire-fait-dates", "podcast", ("histoire",)),
    "beatmakers": ("arteradio", RADIO % "sound_emission?emissionname=beatmakers-0", "podcast", ("rap", "electro")),
    "yeux": ("arteradio", RADIO % "flux?fluxname=%22fermez%20les%20yeux%22", "podcast", ()),
    "profils": ("arteradio", RADIO % "flux?fluxname=%22Profils%22", "podcast", ()),
    "suivre": ("arteradio", RADIO % "flux?fluxname=%22A%20suivre%22", "podcast", ()),
}
# Le nom d'une émission, quand celui du flux ne le dit pas bien.
NAMES = {"philharmonie": "Les Clés du classique", "bookmakers": "Bookmakers", "bpi": "Par Effractions", "cinematheque": "", "bnf": "", "museum": "Pour que nature vive", "cnrs": "Qu'est-ce que tu cherches ?", "parismusees": "Chefs-d'œuvre en réserves",
         "dates": "Quand l'histoire fait dates", "beatmakers": "Beatmakers", "yeux": "Fermez les yeux", "profils": "Profils", "suivre": "À suivre", "pompidou-oeuvres": "Les Enquêtes du Centre Pompidou", "pompidou-expositions": "Les Expositions du Centre Pompidou"}
# Là où l'on parle d'une œuvre, d'un auteur ou de l'Antiquité : tout le monde est proposé de la même façon, sans regarder les mots du titre.
FREE = {"bookmakers", "bpi", "cinematheque", "philharmonie", "parismusees", "beatmakers", "cdf-peeters", "cdf-coulon", "cdf-brun", "cdf-mantovani", "cdf-combes", "cdf-berry", "cdf-lecun", "cdf-sagot", "cdf-robert", "cdf-recht", "cdf-zink", "cdf-edwards"}
OPAQUE = ("yeux", "profils", "suivre")          # des titres courts et des feuilletons : l'épisode n'entre que si on devine de quoi il parle, et d'un feuilleton le premier seulement
# Les cycles de la BnF : ce qu'ils disent du format et du goût.
CYCLES = [(re.compile(pattern, re.I), form, tastes) for pattern, form, tastes in (
    (r"visiteurs du soir|en lisant en [ée]crivant|auteurs en r[ée]sidence|nouvelles [ée]critures", "entretien", ("litterature",)), (r"oulipo|perec", "cours", ("litterature",)), (r"autrices oubli[ée]es|portraits de la bnf|p[ée]trarque|baudelaire|proust", "cours", ("litterature",)),
    (r"voix haute|biblioth[èe]que parlante", "fiction", ("litterature",)), (r"contes scintillants", "fiction", ("contes",)), (r"philosophie", "cours", ("philosophie",)), (r"l.art en histoire|degas|manet|exposition", "cours", ("anciens",)), (r"cartier-bresson|photograph", "cours", ("photo",)),
    (r"entendre le th[ée][âa]tre|th[ée][âa]tre", "cours", ("theatre",)), (r"arch[ée]ologie", "cours", ("antique",)), (r"science|cerveau", "cours", ("sciences",)), (r"tolkien|fantasy", "cours", ("imaginaire",)), (r"jeu vid[ée]o", "cours", ("gaming",)), (r"\bbd\b|bande dessin", "cours", ("bd",)),
    (r"printemps des po[èe]tes", "fiction", ("poesie",)), (r"[ée]crire\s+l.histoire|histoire de la presse|histoire transnationale", "cours", ("histoire",)), (r"cnlj|jeunesse", "cours", ("litterature",)))]
_PART = re.compile(r"\s*[\[(]?(?:Saison \d+ - )?(\d+)\s?/\s?(\d+)\]?\)?")
_NOISE = re.compile(r"bande[- ]annonce|teaser|trailer|\bENG?\b|\bGB$|#PompidouVIP|Building a Climate|c[ée]r[ée]monie de|soir[ée]e de lancement|english|version anglaise|espa[ñn]ol|en langue des signes|audiodescription|replay|best of", re.I)
_ENGLISH = set("the of and in for to from with on is are how what why between his her its their an into towards toward as by at not we you new like i am here this that my estoy aquí el los una und der die das".split())
_FRENCH = set("le la les de du des et en un une au aux dans pour par sur qui que est ou à l d s qu ce cette son sa ses leur avec sans entre comment pourquoi".split())
_EMPTY = re.compile(r"^(?:conclusions?|introduction|ouverture|discussion|table ronde|cours|s[ée]ance|suite(?: et fin)?|pr[ée]sentation|questions?)\b[ \w']{0,30}$|discussion (?:g[ée]n[ée]rale|finale|entre)|ouverture d[ue]|conclusion d[ue]", re.I)


_KIND = r"(Leçon inaugurale|Leçon de clôture|Séminaire|Grand événement)"
_PERSON = re.compile(r"(?!(?:Les?|La|Une?|Des|Vers|Sur|Images?|Nature|Prix)\b)[A-ZÀ-Ý][\w'’.-]+(?: [A-Z]\.)? (?:(?:de|du|von|van|le|la|el|al|ben|den|der) |d['’])*[A-ZÀ-Ý][\w'’-]+(?: [A-ZÀ-Ý][\w'’-]+)?$")


def person(text: str) -> bool:
    """« Louis Langrée », « Étienne Parizot & Michel Cassé » : quelqu'un, et pas le titre d'un cycle."""
    return bool(text) and all(_PERSON.match(p) for p in re.split(r" et | & |, ", text))


def french(title: str) -> bool:
    words = re.findall(r"[a-zà-ÿœ]+", title.lower())
    return sum(w in _ENGLISH for w in words) <= sum(w in _FRENCH for w in words) or not sum(w in _ENGLISH for w in words)


def fetch(address: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": wiki.user_agent()}), timeout=60) as answer:
        return answer.read()


def kept(folder: str, name: str, address: str) -> bytes:
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        body = fetch(address)
        with open(path, "wb") as file:
            file.write(body)
    with open(path, "rb") as file:
        return file.read()


def seconds(text) -> int:
    parts = [int(float(p)) for p in (text or "0").strip().split(":") if re.fullmatch(r"\d+(?:\.\d+)?", p)]
    return sum(p * 60 ** i for i, p in enumerate(reversed(parts[-3:])))


SMALLER = ((r"^(https://megaphone-images\.spotifycdn\.com/[^?]+).*$", r"\1?max-w=600&max-h=600&fit=crop&auto=format,compress"), (r"^(https://i1\.sndcdn\.com/.+)-original\.(\w+)$", r"\1-t500x500.\2"), (r"^(https://image\.ausha\.co/\w+)_1400x1400\.", r"\1_400x400."))
HEAVY = 1_000_000         # octets : une image plus lourde ferait attendre sur un téléphone


def picture(x) -> str:
    """L'adresse de l'image d'un épisode ou d'une émission, dans une taille d'écran quand son hébergeur en propose une."""
    there = x.find("i:image", ITUNES)
    url = ((there.get("href") if there is not None else "") or x.findtext("image/url") or "").strip()
    for pattern, smaller in SMALLER:
        url = re.sub(pattern, smaller, url)
    return url if re.fullmatch(r"https://[^\s\"'<>]{8,300}", url) else ""


def weights(folder: str, urls: list) -> dict:
    """{image: son poids}, sans la lire : on demande seulement son en-tête. 0 : elle ne répond pas."""
    path = os.path.join(folder, "images.json")
    done = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}

    def weigh(url):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers={"User-Agent": wiki.user_agent()}), timeout=15) as answer:
                return int(answer.headers.get("Content-Length") or 1)
        except (OSError, ValueError):
            return 0
    todo = [u for u in urls if u not in done]
    with ThreadPoolExecutor(6) as pool:
        done.update(zip(todo, pool.map(weigh, todo)))
    json.dump(done, open(path, "w", encoding="utf-8"))
    return done


def items(body: bytes) -> list:
    """[{title, url, minutes, day, says, image}] d'un flux."""
    out = []
    for x in xml.etree.ElementTree.fromstring(body).iter("item"):
        text = lambda tag: " ".join(html.unescape(x.findtext(tag, "", ITUNES) or "").split())
        sound, date = x.find("enclosure"), email.utils.parsedate_to_datetime(x.findtext("pubDate")) if x.findtext("pubDate") else None
        length = seconds(x.findtext("i:duration", "", ITUNES))
        address = text("link") or (sound.get("url") if sound is not None else "") or ""
        if text("title") and date and length and address.startswith("https://") and text("i:explicit").lower() not in ("yes", "true") and text("i:episodeType") not in ("trailer", "bonus"):
            raw = html.unescape(x.findtext("description") or "")
            out.append({"title": text("title"), "url": address, "minutes": max(1, round(length / 60)), "seconds": length, "day": date.date().isoformat(), "head": plain(raw.split("<")[0])[:160], "says": plain(raw), "image": picture(x), "parts": phrases(raw)})
    often = collections.Counter(p for x in out for p in set(x["parts"]))
    return [{**x, "says_1": presents([p for p in x["parts"] if often[p] < 3], x["title"])} for x in out]


_ASIDE = re.compile(r"https?:|www\.|@|©|\bcookies?\b|acast\.com|ausha|cr[ée]dits?\b|enregistre?ment|r[ée]alisation\s*:|mixage|abonne|newsletter|retrouvez|h[ée]berg|podcast (?:est|produit)|saison \d|#\d|^(?:bonne [ée]coute|merci|avec\b.{0,60}$|par\b)|^conf[ée]rence de\b|ann[ée]e \d{4}|^intervenant|^voix\b|^prise de son", re.I)


def phrases(raw: str) -> list:
    """Les phrases entières d'un texte de présentation. Un titre, une signature, une ligne de crédits n'en sont pas."""
    lines = [plain(x) for x in re.split(r"<br\s*/?>|</?p\b[^>]*>|</div>|</li>|</h\d>|[\r\n]", re.sub("[\ufeff\u200b\u00ad]", "", raw))]
    return [p.strip() for x in lines if len(x) > 40 for p in re.split(r"(?<=[.!?…])\s+(?=[«\"“A-ZÀ-Þ0-9])", x) if x[-1] in ".!?…»\"”:"]


def presents(parts: list, title: str) -> str:
    """Le début de la présentation : une ou deux phrases qui se suivent, sans celles qui reviennent d'un épisode à l'autre ni celles qui n'annoncent rien de lui."""
    while parts and (_ASIDE.search(parts[0]) or len(parts[0]) < 25 or parts[0][-1] not in ".!?…»\"”" or not french(parts[0]) or reperes.key(parts[0]) == reperes.key(title)):
        parts = parts[1:]
    kept = [p for p in parts[:2] if not _ASIDE.search(p)][:2]
    said = histoires.short(" ".join(kept), 210) if kept else ""
    return re.sub(r"\s+([,.])", r"\1", said) if len(said) > 40 else ""


def plain(text) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", " ".join(text) if isinstance(text, list) else text or "")).split())


# ---------------------------------------------------------------- lire un titre

def college(rows: list, chair: bool) -> list:
    """Les titres du Collège de France disent le format, qui parle et le sujet : « Leçon inaugurale - Nom : Titre », « 03 - Cours : Leçon ». On les sépare.
    D'un cours dont les leçons n'ont pas de titre, seulement la première ; d'un colloque, les interventions qui disent leur sujet."""
    out, course = [], []

    def close():
        names = [x["rest"] for x in course]
        head = os.path.commonprefix(names)
        cut = max(head.rfind(" : "), head.rfind(" - "), head.rfind(" – ")) if len(set(names)) > 1 else len(head)
        name = head[:cut].strip(" :-–") if cut > 0 else ""
        for x in course:
            lesson = x["rest"][cut + 3:].strip(" :-–") if len(set(names)) > 1 and cut > 0 else ""
            if lesson and not _EMPTY.search(lesson) and lesson.lower() != name.lower():
                out.append({**x, "title": upper(lesson), "sub": "Cours « %s »" % name, "cycle": name})
            elif x["number"] == 1 and "(suite" not in name + x["rest"]:
                out.append({**x, "title": name or x["rest"], "sub": "Cours, première leçon", "cycle": name or x["rest"]})
        course.clear()

    for x in sorted(rows, key=lambda x: x["day"]):
        numbered = re.match(r"(\d\d?)\s*[-–]\s*(.+)", x["title"])
        if numbered and chair:
            number, rest = int(numbered.group(1)), " ".join(numbered.group(2).split())
            if course and (number <= course[-1]["number"] or (datetime.date.fromisoformat(x["day"]) - datetime.date.fromisoformat(course[-1]["day"])).days > 120):
                close()
            if not re.match(r"(?:Colloque|S[ée]minaire|Conf[ée]rence)\b", rest):
                course.append({**x, "number": number, "rest": rest})
            continue
        found = re.match(_KIND + r"(?:\s+[-–]\s+|\s*:\s+)(?:(.+?)\s+[-–]\s+)?([^:]{3,70}?)\s*:\s+(.+)", x["title"]) or re.match(_KIND + r"()()(?:\s+[-–]\s+|\s*:\s+)(.+)", x["title"])
        if found and (chair or found.group(1) != "Séminaire"):
            kind, cycle, who, title = (g or "" for g in found.groups())
            if not person(who):                             # le nom est à la place du cycle, ou en tête du titre
                head, _, tail = title.partition(" - ")
                if person(cycle):
                    who, cycle, title = cycle, "", who + " : " + title if who else title
                elif not who and person(head) and tail:
                    who, title = head, tail
                elif not who and not cycle and tail and kind == "Séminaire":
                    cycle, title = head, tail
                else:
                    who, cycle = "", cycle or who
            cycle = _PART.sub("", cycle).strip()
            if not _EMPTY.search(title):
                out.append({**x, "title": upper(title), "sub": kind + (" « %s »" % cycle if cycle else ""), "who": who, "cycle": cycle or kind + x["day"]})
    close()
    return out


def cards(folder: str) -> dict:
    """{jour: [(titre simplifié, adresse de la page)]} : les pages du Collège de France, relevées dans son agenda (cdf-cartes.json, facultatif). Une page a la vidéo et le son."""
    path, out = os.path.join(folder, "cdf-cartes.json"), collections.defaultdict(list)
    if os.path.exists(path):
        for address, x in json.load(open(path, encoding="utf-8")).items():
            day = sorties.paris(datetime.datetime.fromisoformat(x["at"].replace("Z", ""))).date().isoformat()
            out[day].append((reperes.key(x["title"]), "https://www.college-de-france.fr" + address))
    return out


def page(x: dict, there: dict) -> str:
    """La page de cette leçon : le même jour, et le même titre à très peu près. Sinon, l'adresse du son."""
    title = reperes.key(x["title"])
    same = [a for t, a in there.get(x["day"], ()) if t == title or len(title) > 12 and (t.startswith(title) or title.startswith(t) and len(t) > 12)]
    return same[0] if len(same) == 1 else x["url"]


def cycle(x: dict, often: collections.Counter) -> dict:
    """« Cycle #3 - Titre » : le cycle d'un côté, le titre de l'autre."""
    found = re.match(r"(.+?)(?:\s*#\s?(\d+))?\s*(?:\s[–—-]\s|\s:\s|(?<=\d)\s)(.+)", x["title"])
    if found and often[_cycle(x["title"])] > 1:
        return {**x, "title": upper(found.group(3).strip(" «»") if found.group(3).count("«") != found.group(3).count("»") else found.group(3)), "sub": found.group(1), "cycle": _cycle(x["title"])}
    return {**x, "sub": "", "cycle": ""}


def _cycle(title: str) -> str:
    return reperes.key(re.split(r"\s*(?:#\s*\d+|\s[–—-]\s| : )", title)[0])


def upper(text: str) -> str:
    return text[:1].upper() + text[1:]


def lower(text: str) -> str:
    """« SUR GODARD - Jacques Aumont » : « Sur Godard - Jacques Aumont ». Un sigle seul reste comme il est."""
    return upper(re.sub(r"\b[A-ZÀ-Ý]{2,}(?:\s+[A-ZÀ-Ý]{2,})+\b", lambda m: " ".join(w.lower() if len(w) < 4 else w.capitalize() for w in m[0].split()), text))


def clear(title: str) -> bool:
    """Un titre qui dit quelque chose : deux mots pleins au moins. « Colère », « Sans titre », « Et maintenant » n'aident personne à choisir."""
    return len([w for w in re.findall(r"[a-zà-ÿœ]{4,}|[a-zà-ÿ]{3}(?=\b)", title.lower()) if w not in _FRENCH and w not in ("sans", "titre", "maintenant", "début", "les", "mon", "mes", "ton", "suis", "vaux", "bien", "ici")]) > 1


def episodes(key: str, body: bytes, there: dict) -> list:
    src, _, form, tastes = SHOWS[key]
    rows, show, cover = items(body), NAMES.get(key, ""), picture(xml.etree.ElementTree.fromstring(body).find("channel"))
    if src == "college":
        rows = [{**x, "url": page(x, there)} for x in college(rows, key != "cdf-selection")]
        speaker = plain(xml.etree.ElementTree.fromstring(body).findtext("channel/title")).rsplit(" - ", 1)
        rows = [{**x, "who": x.get("who") or (speaker[1] if len(speaker) > 1 and key != "cdf-selection" and x["sub"][:4] in ("Cour", "Leço") else "")} for x in rows]
    elif src == "bnf":
        often = collections.Counter(_cycle(x["title"]) for x in rows)
        rows = [cycle(x, often) for x in rows]
    elif key == "bookmakers":
        rows = [{**x, "who": x["title"].split(" : ")[0], "sub": "Entretien en plusieurs parties"} for x in rows if " : " in x["title"]]
    elif key == "cnrs":
        rows = [{**x, "title": x["title"].split(" | ")[0].strip(), "who": x["title"].split(" | ")[1].replace("(CNRS)", "").strip() if " | " in x["title"] else ""} for x in rows]
    elif key == "philharmonie":
        rows = [{**x, "title": x["title"].split(" | ")[0].strip()} for x in rows]
    elif key == "bpi":
        rows = [{**x, "who": re.sub(r"^#\d+\s*-\s*", "", x["title"]), "title": "Rencontre avec " + re.sub(r"^#\d+\s*-\s*", "", x["title"])} for x in rows]
    if key in OPAQUE:                                       # « La marée : le port », « La marée : la mer » : seulement le premier. « Les histoires de… » se lisent dans n'importe quel ordre
        firsts = {}
        for x in sorted(rows, key=lambda x: x["day"]):
            firsts.setdefault(re.sub(r"\s*\(.*?\)", "", x["title"].split(" : ")[0]), x["title"])
        rows = [x for x in rows if " : " not in x["title"] or x["title"].startswith("Les histoires de") or _PART.search(x["title"]) or firsts[re.sub(r"\s*\(.*?\)", "", x["title"].split(" : ")[0])] == x["title"]]
        rows = [{**x, "title": re.sub(r"\s*\((?:prologue|1)\)", "", x["title"])} for x in rows if clear(x["title"]) and not re.search(r"\bS[2-9]\b|true crime", x["title"], re.I)]
    out, times = [], collections.Counter(reperes.key(x["title"]) for x in rows)
    for x in rows:
        part = _PART.search(x["title"])
        of = re.match(r"(.+?) [-–] .+#(\d+)$", x["title"]) if src == "pompidou" else None
        if part and int(part.group(1)) > 1 and key != "beatmakers" or of and int(of.group(2)) > 1 or re.search(r"\(\d+\)(?:$| :)", x["title"]) or " / " in x["title"] and not french(x["title"].split(" / ")[1]) or x["seconds"] < 120 or _NOISE.search(x["title"]) or not french(x["title"]) or times[reperes.key(x["title"])] > 1:
            continue
        title = re.sub(r"\s{2,}", " ", _PART.sub("", x["title"], count=1) if part else re.sub(r"\s*#1$", "", x["title"])).strip(" :")
        shape, more = form, tastes
        if src == "bnf":
            shape, more = next(((f, t) for pattern, f, t in CYCLES if pattern.search(x["sub"] + " " + x["title"])), (form, tastes))
        if key == "suivre" and re.search(r"\bfiction", x["says"], re.I):
            shape = "fiction"
        if key == "cinematheque" and re.search(r"cin[ée]-?club|pr[ée]sentation|ouverture|page de cin[ée]ma", title, re.I):
            shape = "podcast"
        title = lower(title) if key == "cinematheque" else title
        said = oeuvres.told(title, x.get("sub") or "", wide=key not in OPAQUE and key != "cinematheque", author=x.get("who") or "")          # « Du sang dans le désert » : un titre de film, pas un sujet
        said += oeuvres.names(title, x.get("sub") or "", True, x.get("who") or "") if key == "cinematheque" else []
        if key == "beatmakers":
            title = re.sub(r"\s*\[Saison[^\]]*\]", "", x["title"])
        if key in OPAQUE:
            said += [(taste, "s") for taste, _ in oeuvres.told(x["head"], "", wide=True) if taste not in ("histoire", "documentaire")]
            if not said and shape != "fiction":
                continue
        who = x.get("who") or ""
        links = [(t, "r") for t in more] + said + [(q, "a") for q in artists(who)] + [(q, "p") for q in oeuvres.cited(x["says"][:4000])]
        aside = key not in FREE and (oeuvres.tender(title + " . " + (x.get("sub") or "") + " . " + x["head"]) or key in OPAQUE and oeuvres.tender(x["says"][:400]))
        out.append([src + "-" + sorties._id(key + "|" + x["title"] + "|" + x["day"]), title, x.get("sub") or "", who, shape, oeuvres.pack(links), int(aside), x.get("number", 0), show, int(x["day"][:4]), x["minutes"], x["url"], src,
                    "s:" + key + ("|" + reperes.key(x.get("cycle") or "") if x.get("cycle") else ""), 0, "", x.get("says_1") or "", (x.get("image") or cover, cover)])
    return out


ARTISTS = {oeuvres.flat(w["title"]): q for q, w in reperes.NAMES.items() if w["kind"] != "oeuvre" and " " in w["title"]}


def artists(who: str) -> list:
    return [ARTISTS[n] for n in (oeuvres.flat(p) for p in re.split(r" et | & |, ", who)) if n in ARTISTS]


# ---------------------------------------------------------------- les livres audio

FIELDS = ("identifier", "title", "creator", "runtime", "subject", "licenseurl", "description", "language")
SKIP = re.compile(r"librivox|audio|livre (?:lu|parl|audio)|litt?[ée]rature|literature|^french$|^fran[cç]ais$|^roman$|^france$|^lib?rivox$|\d", re.I)
_FAITH = re.compile(r"\bbible\b|segond|imitation de j[ée]sus|histoire sainte|nomm[ée] chr[ée]tien|[ée]vangile|\bcoran\b|cat[ée]chisme", re.I)


def writer(name) -> str:
    """« Dumas, Alexandre » : Alexandre Dumas."""
    name = " et ".join(name[:2]) if isinstance(name, list) else name or ""
    out = [" ".join(reversed(p.split(", "))) if p.count(", ") == 1 and "baron" not in p else p for p in re.split(r"\s*;\s*", name)]
    return {"Various": "Auteurs divers", "Anonymous": "Anonyme"}.get(name, " et ".join(out[:2]))


def library() -> str:
    return "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode([("q", "collection:librivoxaudio AND (language:fre OR language:fra OR language:French OR language:french)"), ("rows", "2000"), ("output", "json")] + [("fl[]", f) for f in FIELDS])


def chapters(folder: str, ids: list) -> dict:
    """{livre: [secondes, fichier]} : le premier chapitre de chaque livre. Une demande par livre, une par seconde ; relancé, le programme reprend où il en était."""
    path = os.path.join(folder, "chapitres.json")
    done = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    for i, book in enumerate(b for b in ids if b not in done):
        files = json.loads(fetch("https://archive.org/metadata/" + urllib.parse.quote(book) + "/files")).get("result") or []
        sounds = sorted((f for f in files if f.get("name", "").endswith(".mp3") and "64kb" not in f["name"] and seconds(f.get("length"))), key=lambda f: f["name"])
        done[book] = next(([seconds(f["length"]), f["name"]] for f in sounds if seconds(f["length"]) >= 90), [0, ""])
        if i % 20 == 0:
            json.dump(done, open(path, "w", encoding="utf-8"))
        time.sleep(1)
    json.dump(done, open(path, "w", encoding="utf-8"))
    return done


_READER = re.compile(r"librivox|\blue?s? (?:pour|par|en)\b|\bread (?:in|by|for)\b|\benregistr|\brecording\b|\bvolunteer|\bby\b|\bt[ée]l[ée]charge|(?:\b[\w ]{2,22}; ){2}|: \w+ \w+: ", re.I)
_VOICES = re.compile(r"\bRead (?:in French )?by ((?:[^;.]{2,40}; ?)+)")       # la liste des lecteurs, séparés par des points-virgules
_SIGNED = re.compile(r"[-–(\s]*(?:Summary|R[ée]sum[ée]) (?:by|de|par)\b.*$")


def voices(rows: list) -> set:
    """Les noms des lecteurs, relevés dans toutes les listes : le dernier d'une liste n'est séparé de la suite par rien."""
    return {n.strip() for x in rows for found in _VOICES.findall(plain(x.get("description"))) for n in found.split(";") if n.strip()}


def _unread(text: str, readers: set) -> str:
    """Le texte sans la liste de ses lecteurs."""
    found = _VOICES.search(text)
    if not found:
        return text
    rest = text[found.end():]
    last = next((n for n in (" ".join(rest.split()[:k]) for k in (3, 2, 1)) if n.rstrip(".") in readers), rest.split()[0] if rest else "")
    return text[:found.start()] + "LibriVox. " + rest[len(last):].strip()


def lead(text, known: str = "", readers=frozenset()) -> str:
    """Le début de la présentation du livre, en français, sans la signature du lecteur ni les liens. known : le titre et l'auteur, qu'on ne répète pas."""
    text = _SIGNED.sub("", _unread(plain(text), readers))
    text = re.split(r"\(English|\(?(?:Summary|R[ée]sum[ée]|by|par) (?:by |de |par )?[A-Z][\w. ]{2,24}\)|For further information|For more|Pour (?:vous renseigner|plus d)|M4B|Download|http", text)[0]
    text = re.sub(r"\bRead (?:in French )?by [A-Z][\w-]+\.?\s+(?=[A-ZÀ-Ý«])", "LibriVox. ", text)
    parts = [p.strip() for p in re.split(r"(?<=[.!?…])\s+(?=[A-ZÀ-Ý«])", text)]
    while parts and (_READER.search(parts[0]) or len(parts[0]) < 25 and len(parts) > 1):
        parts.pop(0)
    text = re.sub(r"^Jehanne\s*;?\s*", "", " ".join(p for p in parts if not _READER.search(p)))
    if not re.search(r"\b(?:le|la|les|des|une?|est|dans|qui|du)\b", text, re.I) or re.search(r"\bthe\b.*\bof\b", text):
        return ""
    if not set(re.findall(r"\w{4,}", text.lower())) - set(re.findall(r"\w{4,}", known.lower())):
        return ""
    if len(text) <= 230:
        return text
    cut = text[:230]
    return cut[:cut.rfind(". ") + 1] if ". " in cut[80:] else cut[:cut.rfind(" ")].rstrip(",;:") + "…"


def name(title: str, most: int = 84) -> str:
    """Un titre très long s'arrête à la fin d'un mot."""
    return title if len(title) <= most else re.sub(r"[\s,.:;(–—-]+(?:\w{1,3}\W*)?$", "", title[:most].rsplit(" ", 1)[0]) + "…"


def books(folder: str) -> list:
    rows = json.loads(kept(folder, "librivox.json", library()))["response"]["docs"]
    out, readers = [], voices(rows)
    first = chapters(folder, [x["identifier"] for x in rows if re.fullmatch(r"[\w.-]+", x["identifier"])])
    for x in rows:
        author, title, length = writer(x.get("creator")), " ".join((x.get("title") or "").split()), round(seconds(x.get("runtime")) / 60)
        subject = x.get("subject") or []
        subject = subject if isinstance(subject, list) else re.split(r"[;,]", subject)
        if "publicdomain" not in (x.get("licenseurl") or "") or not title or not author or length < 5 or not re.fullmatch(r"[\w.-]+", x["identifier"]) or _FAITH.search(title + " " + author):
            continue
        words, says = " . ".join(w.strip().lower() for w in subject if w.strip() and not SKIP.search(w.strip())), lead(x.get("description"), title + " " + author, readers)
        links = [("litterature", "g")] + [(t, "g") for t, _ in oeuvres.told(words, "") if t in reperes.TASTES] + oeuvres.told(title, says) + [(q, "a") for q in artists(author)]
        known = {q for q, who in reperes.NAMES.items() if who["kind"] == "oeuvre" and (oeuvres.flat(title) == oeuvres.flat(who["title"]) or oeuvres.flat(title).startswith(oeuvres.flat(who["title"])) and len(who["title"]) > 5)
                 and (not who["by"] or any(oeuvres.flat(reperes.NAMES[b]["title"]).split()[-1] in oeuvres.flat(author) for b in who["by"]))}
        length_1, file = first.get(x["identifier"]) or [0, ""]
        chapter = [round(length_1 / 60) or 2, "https://archive.org/download/%s/%s" % (x["identifier"], urllib.parse.quote(file))] if file and length_1 / 60 < 0.8 * length else [0, ""]
        out.append([re.sub(r"_?librivox$", "", x["identifier"]), name(title), "", author[:90], "audio", oeuvres.pack(links + [(q, "o") for q in known]), int(oeuvres.tender(title + " . " + says)), 0, "LibriVox", 0, length,
                    "https://archive.org/details/" + x["identifier"], "librivox", "a:" + oeuvres.flat(author), chapter[0], chapter[1], says, ("", "")])
    return out


def main() -> None:
    folder = sys.argv[1]
    with ThreadPoolExecutor(3) as pool:
        bodies = dict(zip(SHOWS, pool.map(lambda key: kept(folder, key + ".xml", SHOWS[key][1]), SHOWS)))
    there, rows, seen = cards(folder), [], set()
    for key, body in bodies.items():
        for row in episodes(key, body, there):
            same = (reperes.key(row[1]), row[9])
            if same not in seen:                              # une leçon inaugurale est dans la sélection et dans le flux de sa chaire
                seen.add(same)
                rows.append(row)
    rows += books(folder)
    heavy = weights(folder, list(dict.fromkeys(u for r in rows for u in r[-1] if u)))
    rows = [r[:-1] + [next((u for u in r[-1] if u and 0 < heavy[u] <= HEAVY), "")] for r in rows]          # l'image de l'épisode ; trop lourde, celle de l'émission
    images = list(dict.fromkeys(r[-1] for r in rows if r[-1]))        # une émission a souvent la même image d'un épisode à l'autre : elle est écrite une fois
    rank = {url: i for i, url in enumerate(images, 1)}
    rows = [r[:-1] + [rank.get(r[-1], 0)] for r in rows]
    with open(OUT + ".tmp", "w", encoding="utf-8") as file:
        json.dump({"read": time.strftime("%Y-%m-%d"), "v": reperes.VERSION, "images": images, "rows": rows}, file, ensure_ascii=False, separators=(",", ":"))
    os.replace(OUT + ".tmp", OUT)
    print("%d à écouter, dont %d à part, %d Ko" % (len(rows), sum(r[6] for r in rows), os.path.getsize(OUT) // 1024))
    print("éditeurs :", dict(collections.Counter(r[12] for r in rows)), "\nformats :", dict(collections.Counter(r[4] for r in rows)), "\nau plus 5, 15, 30, 60 min :", [sum(r[10] <= m or 0 < r[14] <= m for r in rows) for m in (5, 15, 30, 60)])


if __name__ == "__main__":
    main()
