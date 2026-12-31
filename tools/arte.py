"""Fabrique server/arte.json : ce qui est en ligne et gratuit chez ARTE le jour où l'outil passe. De quoi répondre dès la première visite ; ensuite, le serveur
relit ces pages lui-même, une à la fois (server/ecrans.py).

    python3 tools/arte.py DOSSIER     garde dans ce dossier ce qui a été lu ; relancé le même jour, il reprend où il en était

ARTE demande 42 secondes entre deux pages : compter une demi-heure. On en garde le titre, la durée, les dates, le lien, l'adresse de l'image et la phrase qui présente le programme.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import ecrans, oeuvres, sorties, wiki  # noqa: E402
from server.db import now  # noqa: E402

OUT = os.path.join(ROOT, "server", "arte.json")
SERIES = 16             # pages de séries lues au plus
SLOW = 13               # secondes entre deux couples de demandes à Wikimedia : dix par minute au plus


def plain(row: dict) -> dict:
    return {k: v.isoformat() if hasattr(v, "isoformat") else v for k, v in row.items() if v not in (None, "", False, 0) or k == "replay"}


def search(title: str, minutes: int) -> dict:
    """Un film que son seul titre ne suffit pas à reconnaître (« Le Mystère de la chambre jaune » est d'abord un roman) : on cherche ses homonymes dans Wikidata, et on
    garde celui dont le titre et la durée concordent, s'il est seul."""
    found = wiki.get_json("https://www.wikidata.org/w/api.php", {"action": "wbsearchentities", "search": title, "language": "fr", "type": "item", "limit": 20, "format": "json"}).get("search") or []
    ids = [x["id"] for x in found if sorties.title_key((x.get("match") or {}).get("text") or x.get("label") or "") == sorties.title_key(title)]
    if not ids:
        return {}
    entities = wiki.get_json("https://www.wikidata.org/w/api.php", {"action": "wbgetentities", "ids": "|".join(ids[:20]), "props": "claims", "format": "json"}).get("entities") or {}
    fine = [f for f in map(oeuvres.film_facts, entities.values()) if ecrans.same_length(f, minutes)]
    return fine[0] if len(fine) == 1 else {}


def patient(ask, *said):
    """La même demande, après l'attente que Wikimedia impose."""
    for _ in range(6):
        try:
            return ask(*said)
        except wiki.WikiBusy as busy:
            time.sleep(busy.retry_after + SLOW)
    raise SystemExit("Wikimedia ne répond pas : relancer plus tard, les pages d'ARTE du jour sont gardées.")


def main(folder: str) -> None:
    path = os.path.join(folder, "arte-pages.json")
    done = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    done = {p: x for p, x in done.items() if x["day"] == sorties.today().isoformat()}
    while True:
        series = [r["url"][len(ecrans.ARTE):] for x in done.values() for r in x["rows"].values() if r.get("whole")][:SERIES]
        todo = [p for p in ecrans.plan({}, dict.fromkeys(series)) if p not in done]
        if not todo:
            break
        rows = {x["programId"]: ecrans.programme(x) for x in ecrans.fetch(todo[0])}
        if "/RC-" in todo[0]:
            rows = {i: {**r, "of": todo[0]} for i, r in rows.items() if r.get("episode") == 1}
        done[todo[0]] = {"day": sorties.today().isoformat(), "rows": {i: plain(r) for i, r in rows.items() if r}}
        with open(path, "w", encoding="utf-8") as file:
            json.dump(done, file, ensure_ascii=False)
        print(time.strftime("%H:%M"), todo[0], len(done[todo[0]]["rows"]), "programmes, encore", len(todo) - 1, "pages", flush=True)
        time.sleep(ecrans.PAUSE)
    rows, dated = {}, lambda r: {**r, **{k: ecrans._date(r.get(k)) for k in ("until", "since", "air")}}
    for x in done.values():
        for i, r in x["rows"].items():
            if not r.get("whole"):
                rows[i] = ecrans.joined(rows.get(i, {}), dated(r), now())
    rows = {i: plain(r) for i, r in rows.items()}
    titles = {sorties.title_key(r["title"]): (r["title"], r["minutes"]) for r in rows.values() if r["form"] == "film" and "|" not in r["title"]}
    films = json.load(open(OUT, encoding="utf-8"))["films"] if os.path.exists(OUT) else {}         # un film reconnu une fois le reste : la recherche de Wikidata a des absences
    films = {k: f for k, f in films.items() if k in titles and ecrans.same_length(f, titles[k][1])}
    keys = [k for k in titles if k not in films]
    for i in range(0, len(keys), 25):
        films.update({k: facts for k, facts in zip(keys[i:i + 25], patient(ecrans.recognise, [titles[k] for k in keys[i:i + 25]])) if facts})
        time.sleep(SLOW)
    for k in keys:
        if k not in films:
            facts = patient(search, *titles[k])
            films.update({k: facts} if facts else {})
            time.sleep(SLOW)
    with open(OUT + ".tmp", "w", encoding="utf-8") as file:
        json.dump({"read": now().isoformat(), "rows": rows, "films": films}, file, ensure_ascii=False, separators=(",", ":"))
    os.replace(OUT + ".tmp", OUT)
    print("%d programmes, %d films reconnus sur %d, %d Ko" % (len(rows), len(films), len(titles), os.path.getsize(OUT) // 1024))


if __name__ == "__main__":
    main(sys.argv[1])
