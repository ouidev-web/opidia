"""Fabrique server/histoires.json : de quoi parlent les films et les livres que MyIA propose, deux phrases au plus, d'après Wikipédia (server/histoires.py).

    python3 tools/histoires.py DOSSIER [MINUTES]     garde dans ce dossier ce qui a été lu ; relancé, il reprend où il en était. MINUTES : s'arrête après ce temps

Dans l'ordre : les films qui ont un numéro Wikidata, puis les livres qui ont une couverture, puis les autres livres et films, retrouvés par leur titre et leur auteur.
Wikimedia accorde dix demandes par minute : compter deux heures pour tout. Ce qui manque, le serveur le demande quand il va le montrer. À relancer après
tools/bibliotheques.py et tools/photos.py.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import ecrans, histoires, livres, rayons, sorties, wiki  # noqa: E402

OUT = os.path.join(ROOT, "server", "histoires.json")
SLOW = 6.5              # secondes entre deux demandes à Wikimedia


def ask(host: str, params: dict) -> dict:
    time.sleep(SLOW)
    for _ in range(6):
        try:
            return wiki.get_json("https://%s/w/api.php" % host, {**params, "format": "json"}, 40)
        except wiki.WikiBusy as busy:
            time.sleep(busy.retry_after + 1)
        except wiki.WikiUnavailable:
            time.sleep(20)
    raise SystemExit("Wikimedia ne répond pas : relancer plus tard, l'outil reprendra.")


def text(page: dict) -> str:
    return (((page.get("revisions") or [{}])[0].get("slots") or {}).get("main") or {}).get("content") or ""


def numbered(lot: list) -> dict:
    """{numéro Wikidata: [histoire, page] ou []}."""
    sites = ask("www.wikidata.org", {"action": "wbgetentities", "ids": "|".join(lot), "props": "sitelinks", "sitefilter": "frwiki"}).get("entities") or {}
    by = {x["title"]: q for q in lot for x in (((sites.get(q) or {}).get("sitelinks") or {}).get("frwiki"),) if x}
    pages = (ask("fr.wikipedia.org", {**histoires.READ, "titles": "|".join(by)}).get("query") or {}).get("pages") or () if by else ()
    said = {by[p["title"]]: [histoires.begin(text(p)), p["title"]] for p in pages if p.get("title") in by}
    return {q: said[q] if said.get(q, [""])[0] else [] for q in lot}


def titled(sheets: list) -> dict:
    """{fiche: [histoire, page] ou []}."""
    names = [n for o in sheets for n in histoires.names(o)]
    found = histoires._pages(ask("fr.wikipedia.org", {**histoires.READ, "redirects": 1, "titles": "|".join(dict.fromkeys(names))}).get("query") or {}, names)
    return {o["_id"]: histoires.told(o, found) or [] for o in sheets}


def main(folder: str, minutes: float) -> None:
    path, end = os.path.join(folder, "histoires-carnet.json"), time.time() + 60 * minutes
    book = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}

    def save():
        with open(path + ".neuf", "w", encoding="utf-8") as file:
            json.dump(book, file, ensure_ascii=False)
        os.replace(path + ".neuf", path)

    films, books = ecrans.shelf(), livres.shelf()
    qids = [q for q in dict.fromkeys([f["id"] for f in rayons.read("arte.json").get("films", {}).values()] + [r[14] for r in films.rows]) if q and q not in book]
    bare = [books.sheet(i) for i in range(len(books.rows))]
    bare = [o for o in bare if o["photo"].get("tall") and not o["lead"]] + [o for o in bare if not o["photo"].get("tall")] + [films.sheet(i) for i, r in enumerate(films.rows) if not r[14] and r[4] in ("film", "serie")]
    bare = [o for o in bare if o["author"] and o["_id"] not in book]
    while qids and time.time() < end:
        lot, qids = qids[:50], qids[50:]
        book.update(numbered(lot))
        save()
        print(time.strftime("%H:%M"), "films, encore", len(qids), "histoires", sum(bool(v) for v in book.values()), flush=True)
    while bare and time.time() < end:
        lot = []
        while bare and sum(len(histoires.names(o)) for o in lot + bare[:1]) <= 50:
            lot.append(bare.pop(0))
        book.update(titled(lot))
        save()
        print(time.strftime("%H:%M"), "par le titre, encore", len(bare), "histoires", sum(bool(v) for v in book.values()), flush=True)
    with open(OUT, "w", encoding="utf-8") as file:
        json.dump({"read": sorties.today().isoformat(), "fr": {k: v for k, v in sorted(book.items()) if v}}, file, ensure_ascii=False, separators=(",", ":"))
    print(sum(bool(v) for v in book.values()), "histoires,", os.path.getsize(OUT) // 1000, "ko")


if __name__ == "__main__":
    if len(sys.argv) < 2 or not os.path.isdir(sys.argv[1]):
        raise SystemExit(__doc__)
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 600)
