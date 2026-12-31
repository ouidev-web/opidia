"""Le catalogue des sorties de MyIA : l'agenda « Que faire à Paris ? » de la Ville de Paris.

Ce que ce module fait :
  - il demande à l'agenda la liste de ses fiches (un numéro, une date de mise à jour), puis relit seulement celles qui ont changé (refresh) ;
  - il tire de chaque fiche ce qui se vérifie : les séances, le prix, l'âge, l'accès, le lieu (read), et ce dont elle parle (reperes.py) ;
  - il range ensemble les fiches d'une même œuvre ou d'une même série (families) : une œuvre jouée dix fois n'occupe qu'une place.

Ce qu'une fiche ne dit pas reste inconnu. Un prix absent n'est pas « gratuit », une heure absente n'est pas « toute la journée » : MyIA le montre, et une
limite posée par la personne écarte ce qu'on ne peut pas vérifier.

Une fiche retirée de l'agenda n'est plus proposée. Une fiche que l'agenda n'a pas confirmée depuis STALE jours non plus.

Rien ici ne parle de personne : ce catalogue est le même pour tous. La photo d'une fiche n'est pas copiée : on
garde son adresse et son crédit, que l'agenda publie avec elle.
"""
from __future__ import annotations

import datetime
import gzip
import hashlib
import html
import json
import math
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

from pymongo import ReplaceOne, UpdateMany

from . import reperes, wiki
from .db import now

# Les droits de chaque source. Un droit absent coupe l'usage : c'est lu par le code (allowed), pas seulement écrit ici.
#   reuse    montrer la fiche ; cache : en garder une copie ; outside : l'envoyer à un service d'intelligence artificielle ;
#   training s'en servir pour un modèle commun ; media : montrer l'image qu'elle publie avec la fiche, depuis son adresse, avec son origine (photos.py) ;
#   text     montrer le début du texte qui la présente, avec le nom de la source
SOURCES = {
    "paris": {"name": "Que faire à Paris ?", "by": "Ville de Paris", "url": "https://opendata.paris.fr/explore/dataset/que-faire-a-paris-/", "licence": "ODbL",
              "reuse": True, "cache": True, "outside": True, "training": True, "media": True, "reviewed": "2026-12-30"},
    "librivox": {"name": "LibriVox", "by": "LibriVox", "url": "https://librivox.org/", "licence": "domaine public",
                 "reuse": True, "cache": True, "outside": True, "training": True, "media": False, "reviewed": "2026-12-30", "audio": True},
    "messeances": {"name": "MesSeances", "by": "MesSeances", "url": "https://messeances.fr/", "licence": "API ouverte, source à citer, horaires gratuits",
                   "reuse": True, "cache": True, "outside": False, "training": False, "media": False, "reviewed": "2026-12-30"},
    "wikidata": {"name": "Wikidata", "by": "Wikimedia", "url": "https://www.wikidata.org/", "licence": "CC0",
                 "reuse": True, "cache": True, "outside": True, "training": True, "media": False, "reviewed": "2026-12-30"},
    "arte": {"name": "ARTE", "by": "ARTE", "url": "https://www.arte.tv/fr/", "licence": "titre, durée, dates, image, phrase de présentation et lien vers la page officielle",
             "reuse": True, "cache": True, "outside": False, "training": False, "media": True, "text": True, "reviewed": "2026-12-30"},
    "bibliotheques": {"name": "Bibliothèques de prêt de la Ville de Paris", "by": "Ville de Paris", "url": "https://opendata.paris.fr/explore/dataset/tous-les-documents-des-bibliotheques-de-pret/", "licence": "ODbL",
                      "reuse": True, "cache": True, "outside": True, "training": True, "media": False, "reviewed": "2026-12-30"},
    # À écouter : des flux ouverts à toute application de podcast. On en garde des faits, un lien, l'adresse de l'image et le début du texte de présentation ; pas le son, et rien n'en part vers une IA.
    **{key: {"name": name, "by": name, "url": url, "licence": "titre, durée, date, image, début de la présentation et lien vers l'éditeur", "reuse": True, "cache": True, "outside": False, "training": False, "media": True, "text": True, "reviewed": "2026-12-30", "audio": True} for key, name, url in (
        ("college", "Collège de France", "https://www.college-de-france.fr/fr/podcasts"), ("bnf", "BnF", "https://www.bnf.fr/"), ("bpi", "Bpi", "https://balises.bpi.fr/"), ("pompidou", "Centre Pompidou", "https://www.centrepompidou.fr/fr/podcast"),
        ("museum", "Muséum national d'Histoire naturelle", "https://www.mnhn.fr/"), ("cnrs", "CNRS", "https://www.cnrs.fr/"), ("parismusees", "Paris Musées", "https://www.parismusees.paris.fr/"),
        ("philharmonie", "Philharmonie de Paris", "https://philharmoniedeparis.fr/"), ("cinematheque", "Cinémathèque française", "https://www.cinematheque.fr/"), ("arteradio", "ARTE Radio", "https://www.arteradio.com/"))},
}
API = "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/que-faire-a-paris-/"
CODE = 6                # à augmenter quand la lecture d'une fiche change : elles sont toutes relues
EVERY = 6 * 3600        # l'agenda est relu toutes les six heures
AGAIN = 30              # jours : une fiche inchangée est relue quand même, pour ses prochaines séances
STALE = 7               # jours sans confirmation de l'agenda : la fiche n'est plus proposée
LOT = 100               # fiches demandées en une fois
AHEAD = 60              # jours : ce qui commence plus tard sera lu en approchant
SLOTS = 160             # prochaines séances gardées par fiche
LEAST = 100             # une liste plus courte est une panne de l'agenda, pas un Paris sans rien à faire
TIMEOUT = 9


def allowed(source: str, use: str) -> bool:
    return bool(SOURCES.get(source, {}).get(use))


def paris(utc: datetime.datetime) -> datetime.datetime:
    """Du temps universel à l'heure de Paris : une heure de plus, deux du dernier dimanche de mars au dernier dimanche d'octobre, le changement se faisant à une heure
    du matin (temps universel). La règle est écrite ici : une machine peut ne pas avoir la liste des fuseaux horaires."""
    start, end = (datetime.datetime(utc.year, month, 31 - (datetime.date(utc.year, month, 31).weekday() + 1) % 7, 1) for month in (3, 10))
    return utc + datetime.timedelta(hours=2 if start <= utc < end else 1)


def _here() -> datetime.datetime:
    return paris(datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None))


def today() -> datetime.date:
    """La date à Paris."""
    return _here().date()


def minute() -> int:
    """L'heure de Paris, en minutes depuis minuit."""
    t = _here()
    return t.hour * 60 + t.minute


# ---------------------------------------------------------------- lire une fiche

def plain(text) -> str:
    text = re.sub(r"<(?:br|/p|/li|/h\d)[^>]*>", " · ", text or "")
    text = html.unescape(re.sub(r"<[^>]+>", " ", text)).replace("​", "").replace("\xad", "")
    return re.sub(r"(?: ·)+ (?=·)|^ ?· ?| ?· ?$", "", " ".join(text.split())).strip()


def slots(text: str, first: datetime.date) -> list:
    """« 2027-01-02T20:45/22:00 » : les séances à venir. Sans fin : « 2027-01-02T20:45/ ». Sans heure : « 2027-01-02 ».
    L'heure est lue telle qu'elle est écrite : l'agenda l'écrit en heure de Paris, avec un décalage qui, lui, est faux une partie de l'année."""
    out = set()
    for piece in (text or "").split(";"):
        m = re.fullmatch(r"(\d{4}-\d\d-\d\d)T(\d\d:\d\d)\S*?_(\d{4}-\d\d-\d\d)T(\d\d:\d\d)\S*", piece.strip())
        if not m or m[1] < first.isoformat():
            continue
        day, start, last, end = m.groups()
        if start == "00:00" and end in ("00:00", "23:59"):
            out.add(day)
        else:
            out.add("%sT%s/%s" % (day, start, "" if start == end and day == last else end))
    return sorted(out)[:SLOTS]


def when(slot: str) -> tuple:
    """(jour, début, fin) en minutes depuis minuit. Une fin après minuit dépasse 1440. None : inconnu."""
    if len(slot) == 10:
        return slot, None, None
    start, _, end = slot[11:].partition("/")
    start = int(start[:2]) * 60 + int(start[3:])
    end = int(end[:2]) * 60 + int(end[3:]) if end else None
    return slot[:10], start, end + 1440 if end is not None and end <= start else end


_AMOUNT = r"(\d{1,4}(?:[.,]\d{1,2})?)\s*(?:€|euros?\b|eur\b)"
_NOT_ONE = re.compile(r"\s*(?:ttc\s*)?(?:/|par|de|l['’]|le|la|les|pour|chaque)?\s*(?:h\b|heure|l['’]heure|groupe|an\b|année|trimestre|mois|semestre|semaine|famille|duo|deux|couple|"
                      r"\d+ (?:personnes|places|séances|cours|jours)|forfait|stage|week-end|saison)", re.I)
_PACK = re.compile(r"(?:forfait|duo|famille|famil|abonnement|adh[ée]sion|carnet|cycle|kit|groupe|pack|pass|à l['’]année|par an|supplément\w*|annuel\w*)[^€]{0,40}$", re.I)
_LESS = re.compile(r"(?:r[ée]duits?|enfants?|moins de|jeunes?|[ée]tudiant\w*|s[ée]niors?|solidaire|adh[ée]rent\w*|membres?|handicap\w*|ch[ôo]m\w*|demandeur\w*|habitants?|-\s?\d\d ans|\bTR|culture|"
                   r"accompag\w*)[^€|/]{0,34}$", re.I)
_SOON = re.compile(r"(?:early|pr[ée]vente\w*|promo|web|en ligne|adh[ée]rent\w*)[^€|/]{0,34}$", re.I)       # ouvert à tous, tant qu'il en reste
_SOME = re.compile(r"\b(?:1er|premier)s? dimanches?\b|gratuit\w* (?:pour les|aux) (?:moins de|-\s?\d|jeunes|enfants|[ée]tudiants|demandeurs|adh[ée]rents|habitants)", re.I)      # gratuit certains jours ou pour certains
_MORE = re.compile(r"(?:soutien|vip|prestige|carr[ée] or|premium|mécène)[^€|/]{0,20}$", re.I)            # au choix


def price(kind: str, detail: str) -> dict:
    """{"free": gratuit pour tout le monde, "full": le prix à payer sans condition, "low": le plus petit prix, "note": ce qui l'accompagne}.
    full absent : on ne sait pas. Le plein tarif, jamais le tarif réduit : une limite de 20 € doit tenir pour tout le monde."""
    text = plain(detail)
    drink = re.search(r"\bconso(?:mmation)?s?\b", text, re.I) and not re.search(r"consommations?[^.]{0,20}non compris", text, re.I)
    if kind == "gratuit" and re.search(_AMOUNT, text, re.I) and not re.search(r"gratuit|libre|offert", text, re.I):
        kind = "payant"                                 # l'étiquette dit « gratuit », la précision ne donne qu'un prix : c'est le prix qui compte
    if kind == "gratuit" and _SOME.search(text):
        kind = "gratuit sous condition"
    if kind == "gratuit":
        return {"free": not drink, "note": "conso"} if drink else {"free": True}
    if kind == "gratuit sous condition":
        return {"free": False, "note": "condition"}
    text = re.sub(r"(\d)\s(\d{3})(?=\s*€)", r"\1\2", text)
    text = re.sub(r"(\d+(?:[.,]\d\d?)?)\s*/\s*(?=\d+(?:[.,]\d\d?)?\s*(?:€|euros?))", r"\1 € / ", text)
    out = {"free": False}
    ranged = re.search(r"\b(?:de|entre|allant de)\s+(\d{1,4}(?:[.,]\d{1,2})?)\s*(?:€|euros?)?\s*(?:à|et)\s+" + _AMOUNT, text, re.I)
    if ranged:
        out["low"], out["full"] = sorted((_float(ranged[1]), _float(ranged[2])))
        return _tidy(out, drink)
    sure, less, soon = [], [], []
    for m in re.finditer(_AMOUNT, text, re.I):
        before, after = text[max(0, m.start() - 60):m.start()], text[m.end():m.end() + 26]
        before = re.split(_AMOUNT.replace("(", "(?:", 1), before, flags=re.I)[-1]
        if _NOT_ONE.match(after) or _PACK.search(before) or re.search(r"\+\s*$|frais[^€]{0,12}$|major[ée]e? de\s*$", before):
            continue
        elif re.search(r"[àa] partir de\s*:?\s*$|d[èe]s\s*$", before, re.I):
            out["low"] = min(out.get("low", 9999), _float(m[1]))
        elif not _MORE.search(before):
            (less if _LESS.search(before) else soon if _SOON.search(before) else sure).append(_float(m[1]))
    if not sure:
        sure, soon = soon, []
    less += soon
    if sure and "low" not in out:
        out["full"] = max(sure)
    if (less or len(sure) > 1) and "full" in out:
        out["low"] = min(less + sure)
    elif less and not sure:
        out["low"] = min(less + [out.get("low", 9999)])
    if re.search(r"billet[^€]{0,20}\+|conso\w* obligatoire", text, re.I):
        out.pop("full", None)
    return _tidy(out, drink)


def _float(text: str) -> float:
    return float(text.replace(",", "."))


def _tidy(out: dict, drink) -> dict:
    if out.get("low") == out.get("full"):
        out.pop("low", None)
    if out.get("full") == 0:
        out.pop("full")
    if drink:
        out["note"] = "conso"
    return out


def ages(text: str, lead: str = "", title: str = "") -> dict:
    """{"min", "max", "who": [tout-petits, enfants, jeunes, adultes]} d'après « Public enfants et jeunes. A partir de 7 ans. Jusqu'à 12 ans. »
    lead : une activité « réservée aux familles » est faite pour des enfants, même quand l'agenda la dit « tout public »."""
    text = plain(text).lower()
    who = [w for w in ("tout-petits", "enfants", "jeunes", "adultes") if w in text] or (["tout-petits", "enfants", "jeunes", "adultes"] if "tout public" in text else [])
    out = {"who": who}
    for field, words in (("min", r"partir de (\d+) ans"), ("max", r"jusqu['’]à (\d+) ans")):
        m = re.search(words, text)
        if m and int(m[1]) < 90:
            out[field] = int(m[1])
    m = re.search(r"\b(\d{1,2})\s*(?:/|-|–|à|et)\s*(\d{1,2})\s*ans\b", title)
    if m and int(m[1]) < int(m[2]) < 18:             # « visite-atelier 6/10 ans » : le titre précise ce que l'agenda n'a pas rempli
        out = {"who": [w for w in who if w != "adultes"] or ["enfants"], "min": int(m[1]), "max": int(m[2])}
    if _FAMILY.search(lead):
        m = re.search(r"(\d+) (?:à|et) (\d+) ans", lead)
        out = {"who": ["enfants"], "min": int(m[1]) if m else out.get("min", 3), "max": int(m[2]) if m else min(out.get("max", 12), 12)}
    return out


# Une fiche réservée à certaines personnes n'est pas proposée : MyIA ne demande à personne s'il en fait partie, et ne le devine pas.
_ONLY = re.compile(r"\b(?:r[ée]serv[ée]e?s?|exclusivement|uniquement) (?:aux|à la|à l['’]|au|pour les)\b(?! (?:guichets?|caisses?|adultes|familles|\d))|permet aux femmes|non[- ]mixte|mixit[ée] choisie|clubs? s[ée]niors?|"
                   r"\bs[ée]niors? connect|scolaires uniquement|professionnel(?:le)?s uniquement", re.I)
_FAMILY = re.compile(r"r[ée]serv[ée]e?s? aux familles", re.I)
_OFF = re.compile(r"\bannul[ée]e?s?\b|\breport[ée]e?s?\b|\bdeprogramm|\bdéprogramm", re.I)
_FULL = re.compile(r"\bCOMPLET\b|\bSOLD OUT\b|[\[(]\s*[Cc]omplet\s*[\])]")
_DRUG = re.compile(r"hallucinog[èe]ne|psilocyb|ayahuasca|\bcannabis\b|\bLSD\b|\bdrogues?\b|\bcoca[ïi]ne\b|\bCBD\b", re.I)          # une drogue n'est pas une idée de sortie
_CULT = re.compile(r"\b(?:messe|culte|pri[èe]re|office religieux|cat[ée]ch[èe]se|adoration|p[èe]lerinage|[ée]tude biblique)\b", re.I)
_SERVICE = re.compile(r"\bpermanences?\b|\br[ée]union publique\b|\bconseil (?:de quartier|d['’]arrondissement|municipal|de paris)\b|budget participatif|\bcollecte\b|\bd[ée]pistage\b|\bdon du sang\b|"
                      r"vaccination|aide aux devoirs|accompagnement num[ée]rique|\bguichet\b|portes ouvertes du conservatoire|\bconcours de nouvelles\b|appel à (?:projets|candidatures?|participation)|^aide (?:pour|à|au)\b|\baide num[ée]rique\b|groupe de parole|[ée]crivain public|^inscriptions?\b", re.I)

_AID = {"Solidarité", "Santé", "Prévention", "Handicap", "Senior", "Innovation", "Numérique"}       # sans autre étiquette : un service, pas une sortie

# Le format d'une fiche : ce qu'on y fait. La première ligne qui convient gagne.
FORMATS = {
    "atelier": ("Atelier", "Workshop"), "expo": ("Exposition", "Exhibition"), "concert": ("Concert", "Concert"), "theatre": ("Théâtre", "Theatre"), "humour": ("Humour", "Comedy"),
    "danse": ("Danse", "Dance"), "cirque": ("Cirque", "Circus"), "musical": ("Spectacle musical", "Musical show"), "projection": ("Projection", "Screening"),
    "conference": ("Rencontre", "Talk"), "lecture": ("Livres et lecture", "Books and reading"), "visite": ("Visite ou balade", "Tour or walk"), "sport": ("Sport", "Sport"),
    "fete": ("Soirée", "Night out"), "festival": ("Festival", "Festival"), "marche": ("Marché ou salon", "Market or fair"), "jeu": ("Jeux", "Games"), "loisir": ("Loisirs", "Leisure"),
}
_BY_TITLE = (
    ("marche", r"\b(?:brocante|march[ée] de no[ëe]l|vide[- ]grenier|salon (?:du|de|des|international)|march[ée] (?:aux|de cr[ée]ateurs))\b"),
    ("atelier", r"\b(?:ateliers?|stages?|cours|initiations?|master ?class(?:es)?|formation|apprene[zr])\b"),
    ("visite", r"\b(?:visites? (?:guid[ée]e|libre|insolite|cont[ée]e|dessin[ée]e|th[ée][âa]tralis[ée]e)s?|balades?|promenades?|jeu de piste|parcours|randonn[ée]es?|croisi[èe]res?)\b"),
    ("expo", r"\b(?:exposition|expo|vernissage)s?\b"),
    ("projection", r"\b(?:projection|cin[ée][- ]?club|cin[ée]ma|film|avant-premi[èe]re)s?\b"),
    ("fete", r"\b(?:dj ?sets?|soir[ée]e dansante|r[ée]veillon|nuit (?:rock|disco|metal|pop|new wave)|clubbing|bal|karaok[ée]|party)\b"),
    ("conference", r"\b(?:conf[ée]rence|rencontre|d[ée]bat|table[- ]ronde|s[ée]minaire|colloque)s?\b"),
    ("jeu", r"\b(?:jeux? (?:de soci[ée]t[ée]|vid[ée]o)s?|escape game|[ée]checs|quiz|loto)\b"),
)
_BY_TITLE = [(f, re.compile(p, re.I)) for f, p in _BY_TITLE]
_BY_TAG = (("Expo", "expo"), ("Concert", "concert"), ("Humour", "humour"), ("Cirque", "cirque"), ("Spectacle musical", "musical"), ("Théâtre", "theatre"), ("Danse", "danse"), ("Ecrans", "projection"),
           ("Balade urbaine", "visite"), ("Conférence", "conference"), ("Littérature", "lecture"), ("Sport", "sport"), ("Atelier", "atelier"), ("Brocante", "marche"), ("Salon", "marche"),
           ("Art contemporain", "expo"), ("Peinture", "expo"), ("Photo", "expo"), ("Festival", "festival"), ("Nuit", "fete"), ("Loisirs", "loisir"), ("Nature", "visite"), ("Gourmand", "loisir"))
LASTING = {"expo", "marche", "festival"}        # on y entre quand on veut pendant les heures d'ouverture ; le reste commence à une heure


def shape(title: str, tags: list) -> str:
    for name, pattern in _BY_TITLE:
        if pattern.search(title) and not (name == "projection" and "Concert" in tags) and not (name == "visite" and "Expo" in tags) and not (name == "conference" and "Concert" in tags):
            return name
    return next((name for tag, name in _BY_TAG if tag in tags), "loisir")


def _id(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def title_key(title: str) -> str:
    """L'œuvre, telle que son titre la nomme. C'est ce que garde « déjà vu » : il tient même quand la fiche disparaît de l'agenda."""
    words = [w for w in reperes.key(title).split() if w not in ("complet", "nouveau", "reprise", "prolongation", "spectacle", "l", "le", "la", "les", "au", "a", "de", "du", "des", "et", "en", "d")]
    return _id(" ".join(words) or title)


def _web(url) -> str:
    url = (url or "").strip()
    return url[:400] if re.match(r"https?://[^\s\"'<>]+$", url) else ""


def short(text: str, most: int = 260) -> str:
    """Coupé à la fin d'un mot, avec des points de suspension : jamais au milieu."""
    return text if len(text) <= most else text[:most - 1].rsplit(" ", 1)[0].rstrip(" ,;:.…-") + "…"


_NO_NAME = re.compile(r"^(?:lieu d[eu] r(?:dv|endez)|acc[eè]s pour)", re.I)            # une consigne écrite à la place du nom du lieu : la rue suffit


def picture(row: dict) -> dict:
    """La photo d'une fiche : son adresse et son crédit, tels que l'agenda les donne."""
    url = _web(row.get("cover_url"))
    return {"cover": {"url": url, "credit": plain(row.get("cover_credit"))[:90]}} if url.startswith("https://") else {}


def read(row: dict, reader: reperes.Reader, first: datetime.date) -> dict:
    """Une fiche de l'agenda, réduite à ce que MyIA utilise."""
    title, lead, text = plain(row.get("title"))[:200], plain(row.get("lead_text")), plain(row.get("description"))
    tags = [t.strip() for t in (row.get("qfap_tags") or "").split(";") if t.strip()]
    form = shape(title, tags)
    name = re.sub(r"\s*\(\s*", " (", plain(row.get("address_name"))[:90]).strip()
    place = {"name": "" if _NO_NAME.search(name) else name, "street": plain(row.get("address_street"))[:90], "zip": (row.get("address_zipcode") or "")[:5]}
    spot = row.get("lat_lon") or {}
    if isinstance(spot, dict) and spot.get("lat"):
        place["at"] = [round(float(spot["lat"]), 5), round(float(spot["lon"]), 5)]
    offer = {
        "_id": "paris:" + str(row["id"]), "src": "paris", "url": _web(row.get("url")), "title": title, "lead": short(lead), "form": form, "tags": tags,
        "slots": slots(row.get("occurrences"), first), "till": (row.get("date_end") or "")[:10], "since": (row.get("date_start") or "")[:10], "place": place,
        "price": price(row.get("price_type") or "", row.get("price_detail")), "ages": ages(row.get("audience"), lead, title),
        "book": {"obligatoire": "must", "conseillée": "should", "non": "no"}.get(row.get("access_type"), ""), "link": _web(row.get("access_link")),
        "pmr": row.get("pmr") if row.get("pmr") in (0, 1) else None, "lsf": row.get("sign_language") == 1, "inside": row.get("event_indoor") != 0,
        "org": plain(row.get("contact_organisation_name"))[:90], "part": plain(row.get("programs")).split(" (http")[0][:90],
        "links": reader.read({"title": title, "lead": lead, "text": text, "tags": tags, "shape": form, "home": row.get("address_name")}),
        "tkey": title_key(title), "lkey": _id(reperes.key(lead)) if len(reperes.key(lead)) > 40 else "",
        "text": _id("\n".join((title, lead, text, ";".join(tags)))),        # l'empreinte du texte utile : un prix ou un horaire changé n'y touche pas
        "updated": row.get("updated_at") or "", "v": version(), **picture(row),
    }
    if _OFF.search(title):
        offer["off"] = "annulee"
    elif _FULL.search(title) or re.match(r"\s*[\[(]?\s*complet\b", lead, re.I):
        offer["off"] = "complete"
    elif _ONLY.search(title + " . " + lead) or (offer["ages"].get("min") or 0) >= 50:
        offer["off"] = "reservee"
    elif _DRUG.search(title + " . " + lead):
        offer["off"] = "substance"
    elif _CULT.search(title) or _SERVICE.search(title) or form == "loisir" and not set(tags) - _AID and not (not tags and any(x["sure"] for x in offer["links"])):
        offer["off"] = "service"
    return offer


def version() -> str:
    return "%d/%s" % (CODE, reperes.VERSION)


# ---------------------------------------------------------------- les fiches d'une même œuvre

# Un début de titre qui dit seulement ce que c'est ne fait pas une série : dix « Visite guidée : … » sont dix visites.
_PLAIN_HEAD = set("""visite visites guidee guidees guide balade balades promenade atelier ateliers stage stages cours exposition expo concert concerts spectacle conference rencontre
rencontres projection cine club cinema theatre danse musique lecture lectures soiree jeu jeux enfant enfants famille familles adulte adultes jeune jeunes public initiation decouverte
en de du des d la le les l et pour a au aux avec un une the gratuit gratuite nocturne musee paris parisien""".split())


def _head(title: str) -> tuple:
    """(début, suite) d'un titre en deux parties : « Les Samedis en Famille · Crèche Convention ». Début vide : ce n'est pas le nom d'une série."""
    head = re.split(r"\s[·|–—-]\s|\s?:\s", title, maxsplit=1)
    words = reperes.key(head[0])
    fine = len(head) > 1 and len(words.split()) >= 2 and len(words) >= 12 and not set(words.split()) <= _PLAIN_HEAD
    return (words, reperes.key(head[1])) if fine else ("", reperes.key(title))


def families(offers: list) -> None:
    """Donne à chaque fiche son œuvre (« work ») et sa série (« group »). Une œuvre et une série n'occupent qu'une place dans une sélection.
    Même œuvre : le même titre, ou le même chapeau avec une suite de titre proche. Même série : le même chapeau, ou quatre fiches au même début de titre.
    Dans « Paris sport proximité : badminton » et « … : judo », la série est la même, l'œuvre non."""
    head, rest = {}, {}
    for o in offers:
        head[o["_id"]], rest[o["_id"]] = _head(o["title"])
    many = {h for h, n in Counter(h for h in head.values() if h).items() if n >= 4}
    root = {}

    def find(x):
        while root.setdefault(x, x) != x:
            root[x] = root[root[x]]
            x = root[x]
        return x

    def join(a, b):
        a, b = find(a), find(b)
        root[max(a, b)] = min(a, b)

    by_lead = defaultdict(list)
    for o in offers:
        join("w:" + o["_id"], "wt:" + o["tkey"])
        join("g:" + o["_id"], "gt:" + o["tkey"])
        if o["lkey"]:
            by_lead[o["lkey"]].append(o)
            join("g:" + o["_id"], "gl:" + o["lkey"])
        if head[o["_id"]] in many:
            join("g:" + o["_id"], "gh:" + head[o["_id"]])
    for same in by_lead.values():
        bags = [set((rest[o["_id"]] if head[o["_id"]] in many else reperes.key(o["title"])).split()) or {o["_id"]} for o in same]
        for a in range(1, len(same)):
            for b in range(a):
                if len(bags[a] & bags[b]) >= 0.5 * min(len(bags[a]), len(bags[b])):
                    join("w:" + same[a]["_id"], "w:" + same[b]["_id"])
                    break
    for o in offers:
        o["work"], o["group"] = find("w:" + o["_id"]), find("g:" + o["_id"])


# ---------------------------------------------------------------- demander les fiches

class Unavailable(Exception):
    """L'agenda n'a pas répondu : on garde ce qu'on a."""


def _ask(path: str, params: dict):
    request = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(params), headers={
        "User-Agent": wiki.user_agent(), "Accept": "application/json", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read()
            return json.loads(gzip.decompress(raw) if response.headers.get("Content-Encoding") == "gzip" else raw)
    except (OSError, ValueError, urllib.error.URLError) as error:
        raise Unavailable(type(error).__name__) from None


def listing() -> dict:
    """{numéro: date de mise à jour} de toutes les fiches de Paris, en cours ou à venir."""
    rows = _ask("exports/json", {"select": "id,updated_at", "where": "date_end >= now() and date_start <= now(days=+%d) and startswith(address_zipcode,'75')" % AHEAD, "limit": -1})
    return {str(r["id"]): r.get("updated_at") or "" for r in rows if r.get("id")}


def sheets(ids: list) -> list:
    return _ask("records", {"where": "id in (%s)" % ",".join('"%s"' % i for i in ids if re.fullmatch(r"\w{1,20}", i)), "limit": LOT})["results"]


def due(db) -> bool:
    """Faut-il relire l'agenda ? Oui s'il reste des fiches à lire, ou si la dernière visite date."""
    state = db.myia_state.find_one({"_id": "paris"}, {"checked": 1, "left": 1, "v": 1, "tried": 1}) or {}
    t = now()
    if state.get("tried") and (t - state["tried"]).total_seconds() < 600 and not state.get("left"):
        return False
    return bool(state.get("left")) or state.get("v") != version() or not state.get("checked") or (t - state["checked"]).total_seconds() > EVERY


def refresh(db, seconds: float = 5.0) -> dict:
    """Relit l'agenda pendant `seconds` au plus. La suite est pour l'appel d'après. Une seule relecture à la fois, pour tout le site."""
    begun, t = time.monotonic(), now()
    if not allowed("paris", "cache") or not due(db):
        return {"left": 0, "read": 0}
    db.myia_state.update_one({"_id": "paris"}, {"$setOnInsert": {"lease": t - datetime.timedelta(1)}}, upsert=True)
    state = db.myia_state.find_one_and_update({"_id": "paris", "lease": {"$not": {"$gt": t}}}, {"$set": {"lease": t + datetime.timedelta(seconds=seconds + 25)}})
    if not state:
        return {"left": -1, "read": 0}
    done = 0
    try:
        todo = state.get("todo") or []
        if not todo or state.get("v") != version():
            known = {str(o["_id"])[6:]: o for o in db.myia_offers.find({"src": "paris"}, {"updated": 1, "v": 1, "read": 1})}
            there, old = listing(), t - datetime.timedelta(days=AGAIN)
            if len(there) < max(LEAST, len(known) / 3):
                raise Unavailable("liste trop courte")          # une panne de l'agenda ne vide pas le catalogue
            gone = [i for i in known if i not in there]
            db.myia_offers.bulk_write([UpdateMany({"src": "paris", "_id": {"$in": ["paris:" + i for i in there]}}, {"$set": {"seen": t}})] +
                                      ([UpdateMany({"_id": {"$in": ["paris:" + i for i in gone]}}, {"$set": {"off": "retiree"}})] if gone else []))
            db.myia_offers.delete_many({"src": "paris", "off": "retiree", "seen": {"$lt": t - datetime.timedelta(days=60)}})
            todo = [i for i, updated in there.items() if i not in known or known[i].get("updated") != updated or known[i].get("v") != version() or known[i].get("read", t) < old]
            db.myia_state.update_one({"_id": "paris"}, {"$set": {"checked": t, "v": version(), "todo": todo, "left": len(todo), "n": len(there)}, "$inc": {"turn": 1}, "$unset": {"tried": ""}})
        reader, first = None, today()
        while todo and time.monotonic() - begun < seconds:
            part, reader = todo[:LOT], reader or reperes.Reader(db.topics.find({"human": True, "closed": None}, {"titles": 1, "roles": 1, "died": 1, "human": 1, "section": 1, "category": 1, "closed": 1}))
            rows = sheets(part)
            db.myia_offers.bulk_write([ReplaceOne({"_id": "paris:" + str(r["id"])}, {**read(r, reader, first), "read": t, "seen": t}, upsert=True) for r in rows] or [UpdateMany({"_id": ""}, {"$set": {"x": 1}})])
            todo, done = todo[LOT:], done + len(rows)
            db.myia_state.update_one({"_id": "paris"}, {"$set": {"todo": todo, "left": len(todo)}, "$inc": {"turn": 1}})
        return {"left": len(todo), "read": done}
    except Unavailable:
        db.myia_state.update_one({"_id": "paris"}, {"$set": {"tried": t}})
        return {"left": -1, "read": done}
    finally:
        db.myia_state.update_one({"_id": "paris"}, {"$set": {"lease": now()}})


# ---------------------------------------------------------------- le catalogue en mémoire

_kept, _lock = {"turn": None, "offers": []}, threading.Lock()


def load(db) -> dict:
    """{"offers": [fiches], "at": dernière confirmation, "n"}. Gardé en mémoire tant que l'agenda n'a pas été relu : ce sont les mêmes fiches pour tous."""
    state = db.myia_state.find_one({"_id": "paris"}, {"turn": 1, "checked": 1, "n": 1, "left": 1}) or {}
    turn = (db.name, state.get("turn"), today().isoformat())
    with _lock:
        if _kept["turn"] != turn:
            old = now() - datetime.timedelta(days=STALE)
            offers = [o for o in db.myia_offers.find({"src": "paris", "off": {"$exists": False}, "seen": {"$gte": old}}, {"updated": 0, "read": 0})]
            edges = {e["_id"]: e["links"] for e in db.myia_edges.find({"ok": True}, {"links": 1})}
            for o in offers:
                _prepare(o, edges.get(o["text"]))
            families(offers)
            _kept.update(turn=turn, offers=offers)
        return {"offers": _kept["offers"], "at": state.get("checked"), "n": state.get("n") or 0, "left": state.get("left") or 0}


def _prepare(offer: dict, found) -> None:
    """Ce qu'on calcule une fois par fiche : ses séances par jour, et ses liens sûrs par goût et par nom."""
    days = defaultdict(list)
    for slot in offer["slots"]:
        day, start, end = when(slot)
        days[day].append((start, end))
    offer["days"] = dict(days)
    links = {x["to"]: x for x in offer["links"] if x["sure"]}
    for x in found or ():               # ce que l'IA a lu, avec sa preuve (myia_ia.py) : cela complète, sans remplacer un lien déjà sûr
        links.setdefault(x["to"], x)
    offer["near"] = {to: reperes.NEAR.get(x["role"], reperes.THEME) for to, x in links.items() if reperes.NEAR.get(x["role"], reperes.THEME) > 0}
    offer["why"] = {to: x for to, x in links.items() if to in offer["near"]}


# Le centre de chaque arrondissement, pour « près de chez moi » sans demander où l'on est.
CENTRES = {1: (48.8625, 2.3364), 2: (48.8683, 2.3428), 3: (48.8629, 2.3600), 4: (48.8543, 2.3576), 5: (48.8445, 2.3507), 6: (48.8491, 2.3329), 7: (48.8562, 2.3122), 8: (48.8727, 2.3126),
           9: (48.8772, 2.3375), 10: (48.8761, 2.3607), 11: (48.8591, 2.3800), 12: (48.8402, 2.3950), 13: (48.8284, 2.3623), 14: (48.8292, 2.3266), 15: (48.8401, 2.2928), 16: (48.8604, 2.2700),
           17: (48.8873, 2.3068), 18: (48.8926, 2.3482), 19: (48.8871, 2.3848), 20: (48.8634, 2.4012)}


def ward(offer: dict) -> int:
    """L'arrondissement d'une fiche, 0 si on ne sait pas."""
    code = offer["place"].get("zip") or ""
    return 16 if code == "75116" else int(code[3:]) if re.fullmatch(r"750\d\d", code) and 1 <= int(code[3:]) <= 20 else 0


def far(offer: dict, near: int):
    """À vol d'oiseau, en kilomètres, du centre d'un arrondissement. None si on ne sait pas."""
    spot = offer["place"].get("at")
    if not spot or near not in CENTRES:
        return 0.0 if near and ward(offer) == near else None
    lat, lon = CENTRES[near]
    return 0.0 if ward(offer) == near else math.hypot((spot[0] - lat) * 111.2, (spot[1] - lon) * 73.2)
