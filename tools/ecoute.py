"""Fabrique server/ecoute.json : les livres audio en français de LibriVox, lus par des volontaires et versés au domaine public.

    python3 tools/ecoute.py            demande la liste à archive.org (une seule requête), où LibriVox range ses enregistrements
    python3 tools/ecoute.py FICHIER    prend une réponse déjà gardée

Un livre entre s'il a une licence « domaine public » écrite, une durée, un auteur et une adresse. Les textes religieux n'entrent pas, comme les offices dans
l'agenda des sorties. Rien n'est écouté ni recopié : MyIA donne un lien.
À relancer quand on veut, une fois par trimestre suffit.
"""
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import wiki  # noqa: E402

OUT = os.path.join(ROOT, "server", "ecoute.json")
FIELDS = ("identifier", "title", "creator", "runtime", "subject", "licenseurl", "description", "language")
SKIP = re.compile(r"librivox|audio|livre (?:lu|parl|audio)|litt?[ée]rature|literature|^french$|^fran[cç]ais$|^roman$|^france$|^lib?rivox$|\d", re.I)


_FAITH = re.compile(r"\bbible\b|segond|imitation de j[ée]sus|histoire sainte|nomm[ée] chr[ée]tien|[ée]vangile|\bcoran\b|cat[ée]chisme", re.I)


def writer(name) -> str:
    """« Dumas, Alexandre » : Alexandre Dumas."""
    name = " et ".join(name[:2]) if isinstance(name, list) else name or ""
    out = [" ".join(reversed(p.split(", "))) if p.count(", ") == 1 and "baron" not in p else p for p in re.split(r"\s*;\s*", name)]
    return {"Various": "Auteurs divers", "Anonymous": "Anonyme"}.get(name, " et ".join(out[:2]))


def fetch() -> dict:
    query = [("q", "collection:librivoxaudio AND (language:fre OR language:fra OR language:French OR language:french)"), ("rows", "2000"), ("output", "json")] + [("fl[]", f) for f in FIELDS]
    request = urllib.request.Request("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(query), headers={"User-Agent": wiki.user_agent()})
    with urllib.request.urlopen(request, timeout=40) as answer:
        return json.load(answer)


def minutes(text) -> int:
    parts = [int(p) for p in re.findall(r"\d+", (text or "").split(".")[0])]
    seconds = sum(p * 60 ** i for i, p in enumerate(reversed(parts[-3:])))
    return round(seconds / 60)


_READER = re.compile(r"librivox|\blue?s? (?:pour|par|en)\b|\bread (?:in|by|for)\b|\benregistr|\brecording\b|\bvolunteer|\bby\b|\bt[ée]l[ée]charge|(?:\b[\w ]{2,22}; ){2}|: \w+ \w+: ", re.I)
_VOICES = re.compile(r"\bRead (?:in French )?by ((?:[^;.]{2,40}; ?)+)")       # la liste des lecteurs, séparés par des points-virgules
_SIGNED = re.compile(r"[-–(\s]*(?:Summary|R[ée]sum[ée]) (?:by|de|par)\b.*$")


def plain(text) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", " ".join(text) if isinstance(text, list) else text or "")).split())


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


def main() -> None:
    rows = (json.load(open(sys.argv[1], encoding="utf-8")) if len(sys.argv) > 1 else fetch())["response"]["docs"]
    out, readers = [], voices(rows)
    for x in rows:
        author, title, length = writer(x.get("creator")), " ".join((x.get("title") or "").split()), minutes(x.get("runtime"))
        subject = x.get("subject") or []
        subject = subject if isinstance(subject, list) else re.split(r"[;,]", subject)
        if "publicdomain" not in (x.get("licenseurl") or "") or not title or not author or length < 5 or not re.fullmatch(r"[\w.-]+", x["identifier"]) or _FAITH.search(title + " " + author):
            continue
        out.append({"id": x["identifier"], "title": name(title), "author": author[:90], "minutes": length, "lead": lead(x.get("description"), title + " " + author, readers),
                    "words": list(dict.fromkeys(w.strip().lower() for w in subject if w.strip() and not SKIP.search(w.strip())))[:8]})
    out.sort(key=lambda x: x["id"])
    with open(OUT, "w", encoding="utf-8") as file:
        json.dump({"read": time.strftime("%Y-%m-%d"), "books": out}, file, ensure_ascii=False, separators=(",", ":"))
    print("%d livres gardés sur %d ; moins d'une heure : %d ; moins de trois heures : %d" % (len(out), len(rows), sum(x["minutes"] < 60 for x in out), sum(x["minutes"] < 180 for x in out)))


if __name__ == "__main__":
    main()
