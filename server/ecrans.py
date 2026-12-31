"""Chez moi : des films, des séries, des documentaires et des spectacles à regarder ce soir.

Deux sources, et ce que chacune permet de dire :
  ARTE            ce qui est en ligne ou diffusé : la durée, la date de fin, l'heure de passage, le lien. C'est gratuit, et vérifié à la date affichée ;
  bibliothèques   les films que les bibliothèques de Paris prêtent en DVD (films.json, licence ODbL), avec ce que Wikidata sait de chacun. MyIA ne sait pas sur
                  quel service ils sont ce soir : elle écrit « Vérifier où le voir », et ne les propose pas à qui veut un titre disponible tout de suite.

Une œuvre présente dans les deux n'a qu'une fiche, avec deux offres. Quand le replay expire, cette offre-là disparaît ; la fiche reste si l'autre tient.

ARTE demande 42 secondes entre deux pages : on lit une page à la fois, son guide des programmes d'abord. On en garde des faits (titre, durée, dates, lien),
l'adresse de l'image du programme et la phrase qui le présente, montrée avec le nom d'ARTE. Ses mots n'entrent pas dans le classement. Le journal et les magazines
d'actualité n'entrent pas.
"""
from __future__ import annotations

import datetime
import gzip
import json
import math
import re
import threading
import urllib.error
import urllib.request

from pymongo import ReplaceOne

from . import histoires, oeuvres, photos, rayons, reperes, sorties, wiki
from .db import now

ARTE = "https://www.arte.tv"
PAUSE = 45              # secondes au moins entre deux pages d'ARTE
TIMEOUT = 15
STALE = 21              # jours sans confirmation : l'offre n'est plus proposée, même si sa date de fin est plus loin
FORMATS = {"film": ("Film", "Film"), "serie": ("Série", "Series"), "docu": ("Documentaire", "Documentary"), "emission": ("Émission", "Show"), "scene": ("Spectacle", "Performance")}
KINDS = {"film": ("film",), "serie": ("serie",), "docu": ("docu",), "autre": ("emission", "scene")}
NEWS = {"arte journal", "arte journal junior", "28 minutes", "arte regards", "arte reportage", "le dessous des images", "le dessous des cartes", "arte info plus", "tracks east"}
FRANCE = {"DE_FR", "EUR_DE_FR", "SAT", "ALL", "EUR_PLUS", "FR", None, ""}
_ADULT = re.compile(r"\b(?:sex\w*|porno\w*|[ée]roti\w*)", re.I)


# ---------------------------------------------------------------- lire une page d'ARTE

def _flight(page: str) -> str:
    """Les données que la page transporte pour s'afficher."""
    return "".join(json.loads(m[1]) for m in re.finditer(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', page))


def teasers(page: str) -> list:
    """Les programmes d'une page, tels qu'ARTE les décrit. Une page dont la forme a changé n'en donne aucun : on garde alors ce qu'on a."""
    text, out, decoder = _flight(page), {}, json.JSONDecoder()
    for m in re.finditer(r'"type":"teaser"', text):
        depth, i = 0, m.start()
        while i > 0:
            i -= 1
            if text[i] == "}":
                depth += 1
            elif text[i] == "{":
                if not depth:
                    break
                depth -= 1
        try:
            found, _ = decoder.raw_decode(text[i:])
        except ValueError:
            continue
        if found.get("programId"):
            out[found["programId"]] = found
    return list(out.values())


def _date(text):
    try:
        return datetime.datetime.fromisoformat((text or "").replace("Z", "+00:00"))
    except ValueError:
        return None


def image(x: dict) -> str:
    """L'adresse de l'image d'un programme, dans une largeur d'écran."""
    url = ((x.get("mainImage") or {}).get("url") or "").replace("__SIZE__", "940x530")
    return url if re.fullmatch(r"https://[\w.-]+\.arte\.tv/[^\s\"'<>]{4,300}", url) else ""


def programme(x: dict) -> dict:
    """Un programme d'ARTE réduit à ses faits. {} s'il n'a rien à faire ici : le journal, une page de rubrique, une vidéo courte ou réservée à un autre pays."""
    genre, title, sub = x.get("genre") or {}, " ".join((x.get("title") or "").split()), " ".join((x.get("subtitle") or "").split())
    label, item = genre.get("label") or genre.get("genreName") or "", genre.get("itemLabel") or ""
    form = {"Cinéma": "film", "Séries et fictions": "serie" if item == "Série" else "film", "Documentaires et reportages": "docu", "Concert": "scene", "Émissions": "emission"}.get(label)
    geo, info, there = (x.get("geoblocking") or {}).get("code"), x.get("episodeInfo") or {}, x.get("availability") or {}
    if not form or not title or geo not in FRANCE or reperes.key(re.sub(r" - \d.*$", "", title)) in NEWS or (x.get("ageRating") or 0) >= 18:
        return {}
    url = x.get("url") or ""
    # D'un film, ARTE donne une accroche et non un sous-titre : on regarde seulement s'il faut le laisser à part.
    out = {"title": title, "says": histoires.short(x.get("teaserText") or x.get("shortDescription") or ""), "sub": "" if form == "film" else sub, "form": form, "url": ARTE + url if url.startswith("/fr/") else url, "rating": x.get("ageRating") or 0, "image": image(x), "aside": form == "film" and bool(_ADULT.search(title + " . " + sub))}
    if not out["url"].startswith(ARTE + "/fr/"):
        return {}
    if (x.get("kind") or {}).get("code") == "TV_SERIES":
        return {**out, "whole": True} if form == "serie" else {}
    minutes, until = math.ceil((x.get("duration") or 0) / 60), _date(there.get("end"))
    if minutes < 10 or not until:
        return {}
    first, since, air = info.get("absoluteEpisode") or info.get("episode") or 0, _date(there.get("start")), _date(there.get("upcomingDate"))
    live = there.get("type") == "LIVESTREAM_TV"         # il passe en ce moment à la télévision : ces dates sont celles de la diffusion, pas d'une mise en ligne
    return {**out, "minutes": minutes, "until": until, "since": since, "air": since if live else air if air != since else None, "replay": not live, "episode": first, "episodes": info.get("totalEpisodes") or 0}


def joined(old: dict, new: dict, t) -> dict:
    """Deux pages d'ARTE parlent du même programme : l'une dit jusqu'à quand il est en ligne, l'autre à quelle heure il passe. On garde les deux, et la prochaine
    diffusion. seen : quand la mise en ligne a été lue pour la dernière fois."""
    online = old.get("replay") and old["until"] > t and not new["replay"]
    return {**old, **new, **({k: old.get(k) for k in ("replay", "until", "since", "seen")} if online else {}), "air": min((a for a in (old.get("air"), new.get("air")) if a and a > t - datetime.timedelta(minutes=5)), default=None)}


def fetch(path: str) -> list:
    request = urllib.request.Request(ARTE + path, headers={"User-Agent": wiki.user_agent(), "Accept-Language": "fr", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
            raw = answer.read()
        return teasers((gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8", "replace"))
    except (OSError, ValueError, urllib.error.URLError) as error:
        raise sorties.Unavailable(type(error).__name__) from None


# ---------------------------------------------------------------- les pages à relire

def plan(done: dict, series=(), today=None) -> list:
    """Les pages à relire, la plus en retard d'abord. done : {page: dernière lecture}."""
    today, t = today or sorties.today(), now()
    guide = lambda i: "/fr/guide/%s/" % (today + datetime.timedelta(days=i)).strftime("%Y%m%d")
    pages = [(guide(0), 6), (guide(1), 12), ("/fr/videos/cinema/films/", 12), ("/fr/videos/series-et-fictions/", 24), ("/fr/videos/documentaires-et-reportages/", 24), ("/fr/arte-concert/", 24)]
    pages += [(guide(-i), 10 ** 6) for i in range(1, 7)]                # les jours passés, une seule fois : leurs programmes sont souvent en ligne pour des semaines
    pages += [(p, 24 * 7) for p in series]
    late = [((t - done[p]).total_seconds() / 3600 / hours if p in done else 10 ** 3 - i, p) for i, (p, hours) in enumerate(pages)]
    return [p for score, p in sorted(late, reverse=True) if score >= 1]


def refresh(db) -> dict:
    """Lit une page d'ARTE, s'il est temps et si la dernière a plus de PAUSE secondes."""
    t = now()
    if not sorties.allowed("arte", "cache"):
        return {"left": 0, "read": 0}
    db.myia_state.update_one({"_id": "arte"}, {"$setOnInsert": {"lease": t - datetime.timedelta(1)}}, upsert=True)
    state = db.myia_state.find_one_and_update({"_id": "arte", "lease": {"$not": {"$gt": t}}}, {"$set": {"lease": t + datetime.timedelta(seconds=PAUSE)}})
    if not state:
        return {"left": 0, "read": 0}
    series = [r["url"][len(ARTE):] for r in db.myia_offers.find({"src": "arte", "whole": True}, {"url": 1}).limit(40)]
    todo = plan(state.get("pages") or {}, series)
    if not todo:
        return {"left": 0, "read": 0}
    try:
        rows = {x["programId"]: programme(x) for x in fetch(todo[0])}
        rows = {i: r for i, r in rows.items() if r}
        if "/RC-" in todo[0]:                               # la page d'une série : son premier épisode, le seul qu'on propose à qui ne la connaît pas
            rows = {i: {**r, "of": todo[0]} for i, r in rows.items() if r.get("episode") == 1}
        if rows:
            had = {r["_id"][5:]: r for r in db.myia_offers.find({"_id": {"$in": ["arte:" + i for i in rows]}})}
            db.myia_offers.bulk_write([ReplaceOne({"_id": "arte:" + i}, {**(joined(had.get(i) or {}, {**r, "seen": t}, t) if "until" in r else {**r, "seen": t}), "src": "arte"}, upsert=True) for i, r in rows.items()])
        db.myia_offers.delete_many({"src": "arte", "until": {"$lt": t}, "whole": {"$exists": False}})
        db.myia_state.update_one({"_id": "arte"}, {"$set": {"pages": {**{p: a for p, a in (state.get("pages") or {}).items() if (t - a).days < 9}, todo[0]: t}, "checked": t}, "$inc": {"turn": 1}})
        try:
            know(db)
        except wiki.WikiUnavailable:                        # sans Wikidata, les films restent, sans leur genre
            pass
        return {"left": 0, "read": len(rows)}
    except sorties.Unavailable:
        db.myia_state.update_one({"_id": "arte"}, {"$set": {"lease": t + datetime.timedelta(minutes=20)}})
        return {"left": 0, "read": 0}


# ---------------------------------------------------------------- ce que Wikidata sait d'un film d'ARTE

def know(db) -> None:
    """ARTE donne le titre et la durée, pas le réalisateur. Un film est reconnu par son titre dans Wikipédia, et par une durée proche : à la télévision, vingt-cinq
    images par seconde au lieu de vingt-quatre le raccourcissent de quatre pour cent. Quatre demandes au plus, une fois par film."""
    t = now()
    films = {sorties.title_key(r["title"]): r for r in db.myia_offers.find({"src": "arte", "form": "film"}, {"title": 1, "minutes": 1})}
    known = {r["_id"][5:] for r in db.myia_films.find({"_id": {"$in": ["arte:" + k for k in films]}, "$or": [{"q": {"$ne": ""}}, {"at": {"$gte": t - datetime.timedelta(days=15)}}]}, {"_id": 1})}
    todo = [(k, r) for k, r in films.items() if k not in known and "|" not in r["title"]][:25]
    if not todo:
        return
    found = recognise([(r["title"], r["minutes"]) for _, r in todo])
    db.myia_films.bulk_write([ReplaceOne({"_id": "arte:" + k}, {"q": facts.get("id") or "", "facts": facts, "at": t}, upsert=True) for (k, _), facts in zip(todo, found)])
    db.myia_state.update_one({"_id": "arte"}, {"$inc": {"turn": 1}})


def recognise(films: list) -> list:
    """films : [(titre, minutes)], vingt-cinq au plus. [ce que Wikidata sait de chacun, ou {}]"""
    asked = {title + tail: i for i, (title, _) in enumerate(films) for tail in ("", " (film)")}
    found = wiki.get_json("https://fr.wikipedia.org/w/api.php", {"action": "query", "titles": "|".join(asked), "redirects": 1, "prop": "pageprops", "ppprop": "wikibase_item|disambiguation", "format": "json"}).get("query") or {}
    moved = {x["from"]: x["to"] for x in (found.get("normalized") or []) + (found.get("redirects") or [])}
    ids = {p["title"]: p["pageprops"].get("wikibase_item") for p in (found.get("pages") or {}).values() if "disambiguation" not in (p.get("pageprops") or {"disambiguation": 1})}
    pages = {}
    for title, i in asked.items():
        end = title
        for _ in range(3):
            end = moved.get(end, end)
        if ids.get(end):
            pages.setdefault(ids[end], set()).add(i)
    if not pages:
        return [{} for _ in films]
    entities = wiki.get_json("https://www.wikidata.org/w/api.php", {"action": "wbgetentities", "ids": "|".join(sorted(pages)[:50]), "props": "claims", "format": "json"}).get("entities") or {}
    out = [{} for _ in films]
    for q, where in pages.items():
        facts = oeuvres.film_facts(entities.get(q) or {})
        for i in where:
            if same_length(facts, films[i][1]):
                out[i] = facts
    return out


def same_length(facts: dict, minutes: int) -> bool:
    """Ce film de Wikidata dure-t-il ce que dit ARTE ?"""
    return bool(facts and facts["kind"] == "film" and facts["minutes"]) and -3 <= facts["minutes"] - minutes <= 3 + 0.05 * facts["minutes"]


# ---------------------------------------------------------------- le catalogue en mémoire

_kept, _lock = {"turn": None}, threading.Lock()
SHELF_FORMS = ("film", "serie", "docu", "scene")


def shelf() -> rayons.Shelf:
    """Les films des bibliothèques. Rangés une fois : ils sont les mêmes pour tous."""
    if "shelf" not in _kept:
        _kept["shelf"] = rayons.Shelf("films.json", _film, "dvd", ((8, "joue"), (9, "sujet")))
    return _kept["shelf"]


def load(db) -> dict:
    """{"offers": les programmes d'ARTE encore disponibles, "shelf": les films des bibliothèques, "at", "n", "online"}."""
    state = (db.myia_state.find_one({"_id": "arte"}, {"turn": 1, "checked": 1}) or {}) if db is not None else {}
    turn = (db.name if db is not None else "", state.get("turn"), sorties.today().isoformat(), reperes.VERSION)
    with _lock:
        if _kept["turn"] != turn:
            t, seed = now(), rayons.read("arte.json")       # arte.json : ce qui était en ligne à la dernière version du site, de quoi répondre à la première visite
            facts = dict(seed.get("films") or {})
            rows = {i: {**r, "until": _date(r.get("until")), "since": _date(r.get("since")), "air": _date(r.get("air")), "seen": _date(seed["read"])} for i, r in (seed.get("rows") or {}).items()}
            if db is not None:
                rows.update({i: joined(rows.get(i) or {}, r, t) if "until" in r else r for r in db.myia_offers.find({"src": "arte"}) for i in (r["_id"][5:],)})
                facts.update({r["_id"][5:]: r["facts"] for r in db.myia_films.find({"_id": {"$regex": "^arte:"}, "q": {"$ne": ""}}, {"facts": 1})})
            online = [(i, r) for i, r in rows.items() if not r.get("whole") and r.get("until") and r["until"] > t and r["seen"] > t - datetime.timedelta(days=STALE)]
            offers = [{**_program(i, r, facts.get(sorties.title_key(r["title"])) or {}), "rare": shelf().rare} for i, r in _once(online)]
            _kept.update(turn=turn, offers=offers, twins=_twins(offers), online=len(online), at=max((r["seen"] for _, r in online), default=None))
        return {"offers": _kept["offers"], "shelf": shelf(), "twins": _kept["twins"], "at": _kept["at"] or now(), "n": len(_kept["offers"]) + len(shelf().rows), "left": 0, "online": _kept["online"]}


def _once(online: list) -> list:
    """D'une série, un seul épisode : celui par où commencer. D'une émission rediffusée, un seul passage."""
    best = {}
    for i, r in online:
        first = r.get("of") or (sorties.title_key(r["title"]) if r["form"] == "serie" else i)
        rank = (r.get("episode") or 99, -r["until"].timestamp())
        if r["form"] == "serie" and not r.get("of") and r.get("episode") not in (0, 1):
            continue
        if first not in best or rank < best[first][0]:
            best[first] = (rank, i, r)
    return [(i, r) for _, i, r in best.values()]


def _program(ref: str, r: dict, facts: dict) -> dict:
    title, sub, form = r["title"], r.get("sub") or "", r["form"]
    wide = form in ("docu", "emission", "scene")
    said = oeuvres.told(title, sub, wide)
    links = [({"film": "cinema", "serie": "series", "docu": "documentaire"}[form], "g")] if form in ("film", "serie", "docu") else []
    links += (oeuvres.film_links(facts) if form == "film" else []) + (said if wide else oeuvres.names(title, sub))
    until, since = _paris(r["until"]), _paris(r["since"]) if r.get("since") else None
    offers = [{"type": "replay", "by": "ARTE", "access": "gratuit", "minutes": r["minutes"], "since": since, "until": until, "url": r["url"], "checked": r["seen"]}] if r.get("replay", True) else []
    if r.get("air") and r["air"] > now() - datetime.timedelta(minutes=5):
        offers.append({"type": "diffusion_tv", "by": "ARTE", "access": "gratuit", "minutes": r["minutes"], "at": _paris(r["air"]), "url": ARTE + "/fr/direct/", "checked": r["seen"]})
    tender = oeuvres.tender(title + " . " + sub) if form != "film" else bool(r.get("aside"))
    return oeuvres.sheet("arte:" + ref, "arte", form, title, r["url"], oeuvres.unpack(oeuvres.pack(links), title), offers, sub=sub, lead=(r.get("says") or "") if sorties.allowed("arte", "text") else "", by="ARTE", minutes=r["minutes"], rating=r.get("rating") or 0, year=facts.get("year") or 0,
                         q=facts.get("id") or "", tkey=oeuvres.identity("film" if form in ("film", "docu") else form, title), group="s:" + sorties.title_key(title), family=bool(oeuvres.FAMILY & set(facts.get("genres") or ())),
                         quiet=tender or wide and not said, episode=r.get("episode") or 0, episodes=r.get("episodes") or 0,
                         photo=photos.of_source("arte", r.get("image") or "") or photos.of_work(facts.get("id") or "", "", ""))


def _paris(utc: datetime.datetime) -> tuple:
    """(jour, minutes depuis minuit) à Paris."""
    here = sorties.paris(utc.astimezone(datetime.timezone.utc).replace(tzinfo=None))
    return here.date().isoformat(), here.hour * 60 + here.minute


def _film(r: list, links: dict) -> dict:
    """Une ligne de films.json (tools/bibliotheques.py)."""
    ref, title, sub, real, form, _, quiet, shelf_, cast, wrote, minutes, many, year, family, q = r
    names = {**{oeuvres.flat(n): "sujet" for n in wrote.split(";") if n}, **{oeuvres.flat(n): "joue" for n in cast.split(";") if n}, **{oeuvres.flat(n): "createur" for n in real.split(";") if n}}
    first = real.split(";")[0]
    return oeuvres.sheet("dvd:%d" % ref, "bibliotheques", form, title, "", links, [{"type": "pret", "by": "Bibliothèques de Paris", "access": "", "minutes": minutes, "n": shelf_, "url": ""}], sub=sub,
                         author=", ".join(real.split(";")[:2]), minutes=minutes, year=year, whole=-many if many < 0 else 0, episodes=max(many, 0), q=q, family=bool(family), names=names, quiet=bool(quiet), photo=photos.of_work(q, cast, real),
                         tkey=oeuvres.identity("film" if form in ("film", "docu") else form, title, first), group="s:" + sorties.title_key(title) if form == "serie" else "w:dvd:%d" % ref)


def _twins(online: list) -> dict:
    """{fiche d'ARTE: rang du même film dans les bibliothèques} : le même titre entier, une durée à cinq minutes près, et le même numéro Wikidata quand les deux en
    ont un. Une œuvre n'a qu'une fiche, avec ses deux offres ; au moindre doute, on garde deux fiches."""
    out, films = {}, shelf()
    for o in online:
        if o["form"] == "film":
            same = [i for i in films.titled(o["title"]) if films.rows[i][4] == "film" and films.rows[i][10] and abs(films.rows[i][10] - o["minutes"]) <= 5 and (not o["q"] or films.rows[i][14] in ("", o["q"]))]
            if len(same) == 1:
                out[o["_id"]] = same[0]
    return out


def merged(o: dict, x: dict) -> dict:
    """La fiche d'ARTE, avec ce que celle des bibliothèques sait de plus : son réalisateur, ses goûts, son offre."""
    more = {k: v for k, v in o.items() if k not in ("_near", "_set", "_full", "_proof", "_core")}
    near = {**x["near"], **{to: max(p, x["near"].get(to, 0)) for to, p in o["near"].items()}}
    return {**more, "author": x["author"], "names": x["names"], "year": o["year"] or x["year"], "q": o["q"] or x["q"], "tkey": x["tkey"], "work": x["work"], "group": x["group"], "family": o["family"] or x["family"], "photo": o.get("photo") or x.get("photo") or {},
            "near": near, "why": {**x["why"], **o["why"]}, "offers": o["offers"] + x["offers"]}


def gather(catalog: dict, keys, names, must, keep, seed: str, only_online: bool = False) -> list:
    """Les fiches à classer : tout ce qui est en ligne, et les films des bibliothèques que la demande concerne."""
    films, twins = catalog["shelf"], catalog["twins"]
    online = [merged(o, films.sheet(twins[o["_id"]])) if o["_id"] in twins else o for o in catalog["offers"]]
    online, taken = oeuvres.attach(online, names), {films.rows[i][0] for i in twins.values()}
    return online + ([] if only_online else [o for o in films.pick(keys, names, must, lambda r: r[0] not in taken and keep(r), seed)])
