"""Au cinéma à Paris : les films à l'affiche et leurs séances, d'après MesSeances (messeances.fr).

Un jour se lit en deux demandes : le programme (les films, leurs réalisateurs, les adresses des salles) et la grille (toutes les séances de toutes les salles).
Un film est une fiche, quel que soit le nombre de ses séances : projeté 176 fois, il a une chance, comme un film projeté une fois. Le nombre de séances n'entre
nulle part dans le classement.

Les goûts d'un film viennent de Wikidata, par son numéro : ses genres, qui l'a réalisé, qui y joue, le livre dont il est tiré. On demande une fois par film.
Les affiches et les résumés ne sont pas repris : leurs droits ne sont pas les nôtres. L'image d'un film vient de Wikimedia Commons (photos.py).

Ce qui n'est pas dit reste inconnu : ni prix, ni places restantes. Un lien de réservation ne prouve pas qu'il reste une place.
MesSeances donne les heures en temps universel : elles sont converties ici, une fois.
"""
from __future__ import annotations

import datetime
import gzip
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter

from pymongo import ReplaceOne

from . import oeuvres, photos, reperes, sorties, wiki
from .db import now

API = "https://messeances.fr/api/v1/"
SITE = "https://messeances.fr/"
DAYS = 7                # jours lus d'avance, aujourd'hui compris
FRESH = (2, 4)          # heures avant de relire : aujourd'hui et demain ; puis FAR pour les jours suivants
FAR = 12
STALE = 36              # heures : au-delà, un jour qui n'a pas pu être relu n'est plus proposé
TIMEOUT = 12
NEW, OLD = 28, 550      # jours depuis la sortie en France : une nouveauté ; au-delà, une reprise
ASK_AGAIN = 10          # jours avant de redemander à Wikidata un film qu'il ne connaissait pas
FORMATS = {"nouveau": ("Nouveauté", "New release"), "affiche": ("À l'affiche", "Now showing"), "reprise": ("Reprise", "Back on screen")}
VERSIONS = {"VOSTFR": "vost", "VO": "vo", "VF": "vf", "VFSTF": "vfst", "VF_SME": "sme"}


def _ask(path: str, **params) -> dict:
    request = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(params, safe=","), headers={
        "User-Agent": wiki.user_agent(), "Accept": "application/json", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
            raw = answer.read()
            return json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
    except (OSError, ValueError, urllib.error.URLError) as error:
        raise sorties.Unavailable(type(error).__name__) from None


def _local(text, day: str):
    """« 2026-12-31T19:20:00Z » : les minutes depuis minuit à Paris, le jour demandé. Après minuit, on dépasse 1440. None si ce n'est pas une heure."""
    m = re.match(r"(\d{4}-\d\d-\d\d)T(\d\d):(\d\d)", text or "")
    if not m:
        return None
    here = sorties.paris(datetime.datetime.fromisoformat("%sT%s:%s" % m.groups()))
    return (here.date() - datetime.date.fromisoformat(day)).days * 1440 + here.hour * 60 + here.minute


def zone(room: dict) -> int:
    """L'arrondissement d'une salle, d'après son code postal. 0 : hors de Paris, ou inconnu."""
    code = room.get("postal_code") or ""
    return 16 if code == "75116" else int(code[3:]) if re.fullmatch(r"750\d\d", code) and 1 <= int(code[3:]) <= 20 else 0


def _street(address: str) -> str:
    """« Forum des Halles - Niveau -3 75001 PARIS » : la rue seule."""
    return re.sub(r"[\s,]*\b75\d{3}\b.*$", "", " ".join((address or "").split()))[:90]


def day(programme: dict, grid: dict, on: str) -> dict:
    """Les deux réponses d'un jour, réduites à ce qui sert : {"rooms": [[nom, arrondissement, adresse, page]], "films": [{…, "seances": [[début, fin, version, salle, lien, format]]}]}.
    fin négative : une estimation. Une séance dont l'heure ne se lit pas est laissée de côté."""
    rooms, at = [], {}
    for r in programme.get("theaters") or ():
        if zone(r):
            at[r["id"]] = len(rooms)
            rooms.append([r["name"], zone(r), _street(r.get("address")), r.get("slug") or ""])
    films = {}
    for x in programme.get("items") or ():
        m = x.get("movie") or {}
        if m.get("slug"):
            films[m["slug"]] = {"id": m["slug"], "title": m.get("title") or "", "other": m.get("original_title") or "", "lang": m.get("original_language") or "", "minutes": m.get("runtime_minutes") or 0,
                                "tmdb": str(m.get("tmdb_id") or ""), "real": [d["name"] for d in (x.get("directors") or [])[:3] if d.get("name")], "out": (x.get("release_date") or "")[:10],
                                "fr": (x.get("french_release_date") or "")[:10], "seances": []}
    for t in grid.get("theaters") or ():
        if t.get("id") not in at:
            continue
        for s in t.get("showtimes") or ():
            film, start = films.get((s.get("movie") or {}).get("slug")), _local(s.get("start_time"), on)
            if film is None or start is None or not 0 <= start < 1680:
                continue
            end = _local(s.get("end_time"), on)
            if end is None or end <= start:
                end = _local(s.get("estimated_end_time"), on)
                end = -end if end and end > start else None
            url = s.get("booking_url") or ""
            film["seances"].append([start, end, VERSIONS.get(s.get("language"), ""), at[t["id"]], url if re.match(r"https?://[^\s\"'<>]+$", url) else "", "" if s.get("format") in (None, "", "2D") else s["format"][:20]])
    out = [f for f in films.values() if f["seances"] and f["title"]]
    for f in out:
        f["seances"].sort(key=lambda s: (s[0], s[3]))
    return {"rooms": rooms, "films": out}


# ---------------------------------------------------------------- relire

def _state(db) -> dict:
    return db.myia_state.find_one({"_id": "cinema"}) or {}


def _wanted() -> list:
    first = sorties.today()
    return [(first + datetime.timedelta(days=i)).isoformat() for i in range(DAYS)]


def _old(on: str, at, t) -> bool:
    ahead = (datetime.date.fromisoformat(on) - sorties.today()).days
    return at is None or (t - at).total_seconds() / 3600 > (FRESH[ahead] if 0 <= ahead < len(FRESH) else FAR)


def _take(db, seconds: float):
    """Une seule relecture à la fois pour tout le site. None : quelqu'un d'autre s'en occupe."""
    t = now()
    db.myia_state.update_one({"_id": "cinema"}, {"$setOnInsert": {"lease": t - datetime.timedelta(1)}}, upsert=True)
    return db.myia_state.find_one_and_update({"_id": "cinema", "lease": {"$not": {"$gt": t}}}, {"$set": {"lease": t + datetime.timedelta(seconds=seconds)}})


def read_day(db, on: str) -> int:
    """Lit un jour et le garde. Le nombre de films."""
    programme = _ask("cities/paris/programme", date=on, limit=400)
    ids = [r["id"] for r in programme.get("theaters") or () if r.get("id")]
    if not ids:
        raise sorties.Unavailable("pas de salle")
    row = day(programme, _ask("timeline", date=on, theaters=",".join(ids)), on)
    if not row["films"] and _state(db).get("n", 0) > 20:
        raise sorties.Unavailable("jour vide")               # une panne ne vide pas l'affiche
    db.myia_seances.replace_one({"_id": on}, {**row, "at": now()}, upsert=True)
    db.myia_state.update_one({"_id": "cinema"}, {"$set": {"checked": now(), "n": len(row["films"])}, "$inc": {"turn": 1}, "$unset": {"tried": ""}})
    return len(row["films"])


def know(db, seconds: float = 6.0) -> int:
    """Demande à Wikidata les films qu'on ne connaît pas encore : quarante numéros par recherche, cinquante fiches par lecture. Rend ce qu'il reste à demander."""
    begun, t = time.monotonic(), now()
    ids = {f["tmdb"] for row in db.myia_seances.find({"_id": {"$in": _wanted()}}, {"films.tmdb": 1}) for f in row["films"] if f.get("tmdb")}
    known = {r["_id"][5:] for r in db.myia_films.find({"$or": [{"q": {"$ne": ""}}, {"at": {"$gte": t - datetime.timedelta(days=ASK_AGAIN)}}]}, {"_id": 1})}
    todo = sorted(ids - known)
    while todo and time.monotonic() - begun < seconds:
        lot, todo = todo[:40], todo[40:]
        found = wiki.get_json("https://www.wikidata.org/w/api.php", {"action": "query", "list": "search", "srsearch": "haswbstatement:" + "|".join("P4947=" + i for i in lot), "srlimit": 50, "srprop": "", "format": "json"})
        qids = [x["title"] for x in (found.get("query") or {}).get("search") or () if wiki.is_qid(x.get("title"))]
        entities = wiki.get_json("https://www.wikidata.org/w/api.php", {"action": "wbgetentities", "ids": "|".join(qids[:50]), "props": "claims", "format": "json"}).get("entities") or {} if qids else {}
        by = {}
        for e in entities.values():
            facts = oeuvres.film_facts(e)
            if facts.get("tmdb") in lot:
                by.setdefault(facts["tmdb"], facts)
        db.myia_films.bulk_write([ReplaceOne({"_id": "tmdb:" + i}, {"q": by.get(i, {}).get("id") or "", "facts": by.get(i) or {}, "at": t}, upsert=True) for i in lot])
        db.myia_state.update_one({"_id": "cinema"}, {"$inc": {"turn": 1}})
    if not todo:                                             # tous les films sont reconnus : au tour de leurs photos
        before = db.myia_photos.estimated_document_count()
        films = [r["facts"] for r in db.myia_films.find({"_id": {"$in": ["tmdb:" + i for i in ids]}, "q": {"$ne": ""}}, {"facts": 1})]
        left = photos.learn(db, films, seconds - (time.monotonic() - begun))
        if db.myia_photos.estimated_document_count() != before:
            db.myia_state.update_one({"_id": "cinema"}, {"$inc": {"turn": 1}})
        return left
    return len(todo)


def refresh(db, seconds: float = 6.0) -> dict:
    """Relit au plus un jour, puis demande les goûts des films nouveaux. La suite est pour l'appel d'après."""
    t = now()
    if not sorties.allowed("messeances", "cache"):
        return {"left": 0, "read": 0}
    there = {r["_id"]: r["at"] for r in db.myia_seances.find({}, {"at": 1})}
    late = [d for d in _wanted() if _old(d, there.get(d), t)]
    state = _state(db)
    if state.get("tried") and (t - state["tried"]).total_seconds() < 600:
        return {"left": 0, "read": 0}
    if not _take(db, 40):
        return {"left": -1, "read": 0}
    try:
        read = 0
        if late:
            read, late = read_day(db, late[0]), late[1:]
            db.myia_seances.delete_many({"_id": {"$lt": sorties.today().isoformat()}})
        more = 0
        try:
            more = know(db, seconds)
        except wiki.WikiUnavailable:                         # sans Wikidata, l'affiche reste ; les goûts viendront à la prochaine relecture
            pass
        return {"left": len(late) + (more > 0), "read": read}
    except sorties.Unavailable:
        db.myia_state.update_one({"_id": "cinema"}, {"$set": {"tried": t}})
        return {"left": 0, "read": 0}
    finally:
        db.myia_state.update_one({"_id": "cinema"}, {"$set": {"lease": now()}})


def ensure(db, days) -> None:
    """Avant de répondre : le jour demandé doit être là. S'il manque, on le lit tout de suite ; sinon, on répond avec ce qu'on a et la relecture vient après."""
    missing = [d for d in (days or _wanted()[:1]) if d in _wanted() and not db.myia_seances.find_one({"_id": d}, {"_id": 1})]
    for d in missing[:2]:
        state = _state(db)
        if state.get("tried") and (now() - state["tried"]).total_seconds() < 60 or not _take(db, 30):
            return
        try:
            read_day(db, d)
        except sorties.Unavailable:
            db.myia_state.update_one({"_id": "cinema"}, {"$set": {"tried": now()}})
        finally:
            db.myia_state.update_one({"_id": "cinema"}, {"$set": {"lease": now()}})


# ---------------------------------------------------------------- le catalogue en mémoire

_kept, _lock = {"turn": None}, threading.Lock()


def load(db) -> dict:
    """{"offers": [une fiche par film], "at", "n": films, "seances", "rooms", "days"}. Le même pour tous."""
    turn = (db.name, _state(db).get("turn"), sorties.today().isoformat(), reperes.VERSION)
    with _lock:
        if _kept["turn"] != turn:
            rows = [r for r in db.myia_seances.find({"_id": {"$gte": sorties.today().isoformat()}, "at": {"$gte": now() - datetime.timedelta(hours=STALE)}}).sort("_id", 1)]
            facts = {r["_id"][5:]: r for r in db.myia_films.find({}, {"q": 1, "facts": 1})}
            _kept.update(turn=turn, at=min((r["at"] for r in rows), default=None), days=[r["_id"] for r in rows], offers=_films(rows, facts, photos.known(db)),
                         seances=sum(len(f["seances"]) for r in rows[:1] for f in r["films"]), rooms=len({room for r in rows[:1] for f in r["films"] for room in [s[3] for s in f["seances"]]}))
        return {"offers": _kept["offers"], "at": _kept["at"], "n": len(_kept["offers"]), "left": 0, "days": _kept["days"], "seances": _kept["seances"], "rooms": _kept["rooms"]}


def _films(rows: list, facts: dict, pictures: dict) -> list:
    """Une fiche par film, avec ses séances de tous les jours gardés. Le même film sous deux numéros (une version longue, une avant-première) n'en fait qu'une."""
    films = {}
    for r in rows:
        for f in r["films"]:
            known = (facts.get(f["tmdb"]) or {}) if f["tmdb"] else {}
            tkey = oeuvres.identity("film", f["title"], f["real"][0] if f["real"] else "")
            mine = films.setdefault(tkey, {"film": f, "facts": known.get("facts") or {}, "shows": {}})
            spots = mine["shows"].setdefault(r["_id"], [])
            spots += [(s[0], s[1], s[2], tuple(r["rooms"][s[3]]), s[4], s[5]) for s in f["seances"]]
    out = [{**_sheet(key, x["film"], x["facts"], x["shows"]), "photo": photos.of_facts(x["facts"], pictures, x["film"]["real"])} for key, x in films.items()]
    rare = oeuvres.rarity(Counter(to for o in out for to in o["near"]), len(out))
    return [{**o, "rare": rare} for o in out]


def _sheet(tkey: str, f: dict, facts: dict, shows: dict) -> dict:
    since = (sorties.today() - datetime.date.fromisoformat(f["fr"] or f["out"])).days if re.fullmatch(r"\d{4}-\d\d-\d\d", f["fr"] or f["out"]) else None
    form = "affiche" if since is None else "nouveau" if since <= NEW else "reprise" if since > OLD else "affiche"
    year = int((f["out"] or f["fr"] or "0")[:4])
    links = [("cinema", "g")] + oeuvres.film_links(facts) + [x for x in oeuvres.names(f["title"]) if x[0] != facts.get("id")]
    for day_ in shows.values():
        day_.sort(key=lambda s: (s[0], s[3][0]))
    return oeuvres.sheet("film:" + tkey, "messeances", form, f["title"], SITE + "film/" + f["id"], oeuvres.unpack(oeuvres.pack(links), f["title"]), [{"type": "seance", "shows": shows, "lang": f["lang"]}], author=", ".join(f["real"]), year=year,
                         names={oeuvres.flat(n): "createur" for n in f["real"]},
                         minutes=f["minutes"] or facts.get("minutes") or 0, tkey=tkey, q=facts.get("id") or "", family=bool(oeuvres.FAMILY & set(facts.get("genres") or ())),
                         quiet="documentaire" in oeuvres.tastes(facts.get("genres") or ()) and oeuvres.tender(f["title"]), other=f["other"] if reperes.key(f["other"]) != reperes.key(f["title"]) else "")
