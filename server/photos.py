"""L'image d'une idée de MyIA : son adresse, ce qu'elle montre, et d'où elle vient.

Opidia ne copie aucune image. Elle donne l'adresse que la source publie, et l'écran la montre avec son origine et un lien :
  sorties       la photo de la fiche, dans l'agenda ouvert de la Ville de Paris, avec le crédit qu'il indique ;
  podcasts      l'image que l'émission met dans son flux, faite pour les applications d'écoute ;
  ARTE          l'image de la page du programme, avec le lien vers elle, comme une photo d'article à la Une ;
  livres        la couverture, servie par Open Library ; à défaut, le portrait de l'auteur ;
  films         à l'affiche, l'image de la bande-annonce, servie par YouTube, avec le lien pour la regarder ; sinon une photo libre du film ; à défaut, le portrait d'une personne du générique (Wikimedia Commons). Son nom est écrit dessous. Les affiches n'y sont
                pas : elles demandent l'accord de leur éditeur.
Sans image, l'écran montre un fond uni.

La source de l'image reçoit la demande du navigateur, comme pour toute photo d'une page. Elle ne reçoit ni le compte, ni la demande faite à MyIA, ni l'adresse de la
page (« no-referrer »). Une fiche qui a sa propre image est plus facile à reconnaître : offres.quality en tient compte.

photos.json est fabriqué par tools/photos.py. Les films à l'affiche changent chaque semaine : leurs photos se demandent au fil des relectures (learn) et se gardent dans
myia_photos, qui ne parle de personne.
"""
from __future__ import annotations

import datetime
import hashlib
import re
import time
import urllib.parse

from pymongo import ReplaceOne

from . import oeuvres, rayons, sorties, wiki
from .db import now

WIDE = 500              # une des largeurs que Wikimedia sert toujours
_NO = re.compile(r"\.(?:svg|gif|tiff?|pdf|djvu|webm|ogv|stl|xcf)$|logo|signature|autograph|tombe|grave\b|graf\b|grab\b|plaque|s[ée]pult|cimeti|blason|coat.of.arms|\bmap\b|carte.de|\bcover\b|\bicon\b", re.I)
_OF_A_FILM = re.compile(r"poster|affiche|locandina|lobby card|\bstill\b|trailer|premi[eè]re|photocall|screening|cannes|berlinale|venezia|venice|mostra|goya|gaud[ií]|festival|\b(?:film|movie|cast|equipo?)\b", re.I)
_SCREEN = re.compile(r"\.png$|\btitle\b|\bwordmark\b", re.I)
_kept = {}


def _data() -> dict:
    if not _kept:
        _kept.update({"book": {}, "film": {}, "who": {}, **rayons.read("photos.json")})
    return _kept


def is_picture(name: str) -> bool:
    """Un fichier qui a des chances d'être une photo : ni un dessin technique, ni un logo, ni une signature, ni une tombe."""
    return bool(name) and not _NO.search(name.replace("_", " "))


def fits(name: str, title: str, people=()) -> bool:
    """Ce fichier montre-t-il le film ? Son nom porte le titre, une personne du générique, une projection ou une affiche libre. Un lieu ou un écran-titre, non : le
    portrait d'une personne du générique dit mieux ce que c'est."""
    if not name or _SCREEN.search(name.replace("_", " ")):
        return False
    said, words = oeuvres.flat(name.replace("_", " ")), [w for w in oeuvres.flat(title).split() if len(w) > 3]
    return bool(_OF_A_FILM.search(name.replace("_", " "))) or 2 * sum(" %s " % w in said for w in words) > len(words) or any(" %s " % oeuvres.flat(p).split()[-1] in said for p in people if p.strip())


def commons(name: str, wide: int = WIDE) -> str:
    """L'adresse d'un fichier de Wikimedia Commons. « =Nom.jpg » : l'image d'origine, plus petite que la vignette."""
    file = name.lstrip("=").replace(" ", "_")
    key, plain = hashlib.md5(file.encode()).hexdigest(), urllib.parse.quote(file)
    if name[:1] == "=":
        return "https://upload.wikimedia.org/wikipedia/commons/%s/%s/%s" % (key[0], key[:2], plain)
    return "https://upload.wikimedia.org/wikipedia/commons/thumb/%s/%s/%s/%dpx-%s" % (key[0], key[:2], plain, wide, plain)


def picture(page: dict) -> str:
    """Le fichier d'une page de Wikipédia ou de Wikidata, s'il est une vraie photo que la vignette standard sait servir. « =Nom.jpg » : l'image d'origine."""
    name, thumb = page.get("pageimage") or "", (page.get("thumbnail") or {}).get("source") or ""
    thumb = urllib.parse.unquote(thumb.split("?")[0]).replace("https://thumb.wikimedia.org", "https://upload.wikimedia.org")
    return next((kept for kept in (name, "=" + name) if urllib.parse.unquote(commons(kept)) == thumb), "") if is_picture(name) else ""


def names(who: str) -> list:
    """Les personnes d'une fiche, sans ce qui suit leur nom : « Bénédicte Chazaud (Inserm) »."""
    return [n for n in (re.sub(r"\s*\(.*", "", x).strip() for x in re.split(r";|, | & | et ", who or "")) if n]


def of_film(cast: str, real: str) -> list:
    """Dans l'ordre, les personnes dont le portrait peut illustrer un film : trois du générique, puis qui l'a réalisé."""
    return list(dict.fromkeys(names(cast)[:3] + names(real)[:1]))


def free(file: str, shows: str = "") -> dict:
    """Une image de Wikimedia Commons. shows : la personne qu'on y voit."""
    return {"url": commons(file), "shows": shows, "by": "Wikimedia Commons", "page": "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(file.lstrip("=").replace(" ", "_"))}


def of_source(src: str, url: str) -> dict:
    """L'image qu'un éditeur publie avec son programme ou son épisode, si ses droits le permettent (SOURCES)."""
    return {"url": url, "shows": "", "by": sorties.SOURCES[src]["name"], "page": ""} if url and sorties.allowed(src, "media") else {}


def frame(key: str, big: bool) -> str:
    """L'image qu'un distributeur a choisie pour sa vidéo, à l'adresse où YouTube la publie."""
    return "https://i.ytimg.com/vi/%s/%s.jpg" % (key, "maxresdefault" if big else "hqdefault")


def of_clip(clip) -> dict:
    """Une bande-annonce : son image, et l'adresse où la regarder."""
    return {"url": frame(*clip), "shows": "", "by": "YouTube", "page": "https://www.youtube.com/watch?v=" + clip[0], "clip": True} if clip else {}


def of_outing(offer: dict) -> dict:
    cover = offer.get("cover") or {}
    return {**of_source("paris", cover["url"]), "credit": cover.get("credit") or "", "page": offer.get("url") or ""} if cover and sorties.allowed("paris", "media") else {}


def portrait(people) -> dict:
    who = _data()["who"]
    return next((free(who[n], n) for n in people if who.get(n)), {})


def of_book(ref: str, author: str) -> dict:
    cover = _data()["book"].get(ref)
    return {"url": "https://covers.openlibrary.org/b/id/%d-L.jpg" % cover[0], "shows": "", "by": "Open Library", "page": "https://openlibrary.org/books/" + cover[1], "tall": True} if cover else portrait(names(author)[:1])


def about_book(ref: str) -> dict:
    """Ce que dit Open Library d'un livre : {"lead", "told"}, ou {}."""
    cover = _data()["book"].get(ref) or ()
    return {"lead": cover[2], "told": {"by": "Open Library", "page": "https://openlibrary.org/books/" + cover[1]}} if len(cover) > 2 and cover[2] else {}


def of_work(q: str, cast: str, real: str) -> dict:
    file = _data()["film"].get(q) if q else ""
    return free(file) if file else portrait(of_film(cast, real))


# ---------------------------------------------------------------- les films à l'affiche

ASK_AGAIN = 30          # jours : on redemande une photo qu'on n'a pas trouvée


def _who(facts: dict) -> list:
    """Les numéros dont l'image peut illustrer un film : lui, puis cinq personnes du générique, puis qui l'a réalisé."""
    return [q for q in [facts.get("id"), *(facts.get("cast") or ())[:5], *(facts.get("real") or ())[:1]] if q]


def learn(db, films: list, seconds: float) -> int:
    """Demande à Wikidata les images qui manquent, une personne à la fois et par film : dès qu'un film a la sienne, on s'arrête. Rend ce qu'il reste à demander."""
    begun, t = time.monotonic(), now()
    there = {r["_id"]: r["file"] for r in db.myia_photos.find({"$or": [{"file": {"$ne": ""}}, {"at": {"$gte": t - datetime.timedelta(days=ASK_AGAIN)}}]}, {"file": 1})}
    while True:
        todo = list(dict.fromkeys(next((q for q in _who(f) if q not in there), "") for f in films if not any(there.get(q) for q in _who(f))))
        todo = [q for q in todo if q]
        if not todo or time.monotonic() - begun > seconds:
            return len(todo)
        lot, ask = todo[:50], lambda **more: wiki.get_json("https://www.wikidata.org/w/api.php", {**more, "format": "json", "formatversion": 2})
        pages = (ask(action="query", titles="|".join(lot), prop="pageimages", piprop="name|thumbnail", pithumbsize=WIDE, pilimit=50, pilicense="free").get("query") or {}).get("pages") or ()
        files = {p.get("title"): picture(p) for p in pages}
        some = [q for q in lot if files.get(q)]
        named = (ask(action="wbgetentities", ids="|".join(some), props="labels", languages="fr|en|mul").get("entities") or {}) if some else {}
        label = lambda q: next((x["value"] for lang in ("fr", "mul", "en") for x in [((named.get(q) or {}).get("labels") or {}).get(lang)] if x), "")
        files.update({f["id"]: "" for f in films if f.get("id") in some and not fits(files[f["id"]], label(f["id"]))})
        db.myia_photos.bulk_write([ReplaceOne({"_id": q}, {"file": files.get(q) or "", "name": label(q), "at": t}, upsert=True) for q in lot])
        there.update({q: files.get(q) or "" for q in lot})


def known(db) -> dict:
    """{numéro: (fichier, nom)}"""
    return {r["_id"]: (r["file"], r.get("name") or "") for r in db.myia_photos.find({"file": {"$ne": ""}}, {"file": 1, "name": 1})}


def of_facts(facts: dict, pictures: dict, real: list) -> dict:
    found = next(((q, *pictures[q]) for q in _who(facts) if q in pictures), None)
    return free(found[1], "" if found[0] == facts.get("id") else found[2]) if found else of_work(facts.get("id") or "", "", ";".join(real))
