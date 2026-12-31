"""De quoi parle un film, une série ou un livre : ses deux premières phrases, d'après sa page Wikipédia.

Elles viennent de la partie « Synopsis », « Résumé », « Plot »… et sont reprises telles quelles, sans les parenthèses. Sans page, ou si le texte ne se lit pas
proprement, il n'y a pas de résumé : l'écran mène à la page de la source. Le texte est sous licence CC BY-SA : l'écran cite Wikipédia, avec le lien vers la page.

Les mots du résumé n'entrent pas dans le classement. Ceux du catalogue sont livrés avec l'app (histoires.json, fabriqué par tools/histoires.py) ; les autres se rangent dans
myia_histoires, sous le numéro de l'œuvre.
"""
from __future__ import annotations

import datetime
import html
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from pymongo import ReplaceOne

from . import oeuvres, rayons, wiki
from .db import now

LANGS = ("fr", "en")
READ = {"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main", "formatversion": 2}
LOT = 20                # œuvres lues en une fois
KEEP, AGAIN = 180, 10   # jours avant de relire une histoire ; avant de rechercher celle qu'on n'a pas trouvée
SHORT, LONG = 54, 260   # signes : une phrase plus courte ne raconte rien (« Le film a deux parties. »)
_PART = re.compile(r"^==\s*(?:synopsis|r[ée]sum[ée]|histoire|intrigue|argument|trame|sc[ée]nario|plot|premise|story|summary)\b[^=\n]*==\s*$", re.I | re.M)
_ABBR = re.compile(r"(?:\b(?:J\.-C|M|MM|Mr|Mrs|Ms|Dr|St|Ste|Jr|Sr|av|apr|J|C|etc|vs|Lt|Sgt|Cap|Col|Gen)|\b[A-ZÉ])\.$")


HOLE = "\0"             # là où un modèle inconnu tenait un mot : la phrase ne se lit plus
_ASIDE = re.compile(r"source|section|ébauche|référence|refnec|loupe|article|voir|infobox|r[ée]vision|clear|note|sfn|harv|#|citation needed|main|see also|efn|better|cn$|when|clarify", re.I)


def _template(m) -> str:
    """Le mot qu'un modèle de Wikipédia affiche : « {{unité|10000|$}} », « {{Mme}} », « {{lien|langue=en|trad=…}} ». HOLE s'il n'est pas connu."""
    name, *args = (x.strip() for x in m.group(1).split("|"))
    key, named = name.lower().replace("_", " "), {a.split("=", 1)[0].strip().lower(): a.split("=", 1)[1].strip() for a in args if re.match(r"\s*[\w-]+\s*=", a)}
    said = [a for a in args if a and not re.match(r"\s*[\w-]+\s*=", a)]
    if key in (",", "-", "clr") or _ASIDE.match(key):
        return "," if key == "," else ""
    if key in ("...", "…", "!", "'"):
        return {"!": "|", "'": "’"}.get(key, "…")
    if key in ("lang", "langue") and len(said) > 1:
        return said[1]
    if key in ("lien", "ill", "interlanguage link"):
        return named.get("texte") or named.get("lt") or named.get("trad") or named.get("fr") or (said[0] if said else HOLE)
    if key in ("nobr", "nowrap", "citation", "incise", "japonais", "nihongo", "anglais", "titre en italique", "langue", "lnobr", "formatnum:") and said:
        return ", %s," % said[0] if key == "incise" else "« %s »" % said[0] if key == "citation" else said[0]
    if key in ("unité", "nombre", "date", "date-", "date+", "convert", "cvt") and said:
        return " ".join(said[:2] if key in ("convert", "cvt") else said)
    if key == "heure" and said:
        return " h ".join(said[:2])
    if key in ("s", "s-", "siècle") and said:
        return said[0].upper() + "e siècle"
    if key.rstrip(".") in ("m", "mme", "mlle", "dr", "mm", "me", "st", "ste"):
        return " ".join([name] + said[:1])
    if re.fullmatch(r"\d{1,3}(?:e|re|er)|[IVX]{1,5}", name):
        return " ".join([name] + said[:1])
    if re.fullmatch(r"(av|ap)r?\.? ?j\.?-?c\.?", key):
        return "av. J.-C." if key[:2] == "av" else "apr. J.-C."
    return name if not args and re.fullmatch(r"[A-ZÀ-Þ][\w’' -]{2,30}", name) else HOLE


def plain(text: str) -> str:
    """Le texte d'une page, sans sa mise en forme : ni notes, ni modèles, ni liens. Les paragraphes restent."""
    text = re.sub(r"<!--.*?-->|<ref[^>/]*/>|<ref.*?</ref>|<(gallery|table|math|timeline)\b.*?</\1>|\{\|.*?\n\|\}", "", text, flags=re.S | re.I)
    text = re.sub(r"\[\[(?:fichier|file|image|catégorie|category)\s*:(?:[^\[\]]|\[\[[^\[\]]*\]\])*\]\]", "", text, flags=re.I)
    link = lambda some: re.sub(r"\[\[(?:[^\[\]|]*\|)?([^\[\]|]*)\]\]", r"\1", some)
    text = link(text)                                       # avant les modèles, dont ils couperaient les morceaux ; puis ceux que les modèles ont complétés
    while re.search(r"\{\{[^{}]*\}\}", text):             # de l'intérieur vers l'extérieur
        text = link(re.sub(r"\{\{([^{}]*)\}\}", _template, text))
    text = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text)).replace("'''", "").replace("''", "")
    return re.sub(r"[ \t\u00a0\u202f]+", " ", text)


def short(text: str, most: int = LONG) -> str:
    """Le début d'un texte, coupé entre deux phrases : deux au plus, et jamais plus que most. Une phrase trop longue est coupée entre deux mots."""
    said, many = "", 0
    for bit in re.split(r"(?<=[.!?…])\s+(?=[«\"“A-ZÀ-Þ0-9])", " ".join(text.split())):
        if said and _ABBR.search(said):                   # « M. Dupont » ne finit pas une phrase
            said += " " + bit
        elif many > 1 or said and len(said) + len(bit) > most:
            break
        else:
            said, many = (said + " " + bit).strip(), many + 1
    return said[:most].rsplit(" ", 1)[0].rstrip(" ,;:") + "…" if len(said) > most + 40 else said


def begin(page: str) -> str:
    """Les premières phrases de l'histoire racontée par cette page, ou « »."""
    part = _PART.search(page or "")
    if not part:
        return ""
    body = page[part.end():]
    after = re.search(r"^==[^=].*$", body, re.M)
    lines = [x.strip() for x in plain(body[:after.start()] if after else body).split("\n")]
    first = next((x for x in lines if len(x) > 12 and x[0] not in "=;|!" and not re.match(r"note\b", x, re.I)), "")          # le premier paragraphe, et lui seul : le deuxième suppose qu'on l'a lu
    first = re.sub(r"\s+([,.])|^[…\s]+", lambda m: m.group(1) or "", re.sub(r"\s*\([^()]*\)", "", first)).strip()          # une parenthèse donne le nom de qui joue : il est ailleurs
    return sound(short(first))


def sound(said: str) -> str:
    """Ce texte se lit-il d'un bout à l'autre ? Sinon « »."""
    return said if len(said) > SHORT and said[-1] in ".!?…»\"”" and said[0] not in "*#:," and not re.search(r"[\0{}\[\]|<>]|https?:|:\.", said) else ""


def _late(t):
    return {"$or": [{"at": {"$gte": t - datetime.timedelta(days=AGAIN)}}, {"found": True, "at": {"$gte": t - datetime.timedelta(days=KEEP)}}]}


def learn(db, ids, seconds: float, wait: float = wiki.TIMEOUT) -> int:
    """Lit les histoires qui manquent : les pages d'une œuvre dans Wikidata, puis leur texte. Rend ce qu'il reste à lire."""
    begun, t = time.monotonic(), now()
    ids = list(dict.fromkeys(q for q in ids if wiki.is_qid(q)))
    there = {r["_id"] for r in db.myia_histoires.find({"_id": {"$in": ids}, **_late(t)}, {"_id": 1})}
    todo = [q for q in ids if q not in there]
    while todo and time.monotonic() - begun < seconds:
        lot, todo = todo[:LOT], todo[LOT:]
        sites = wiki.get_json("https://www.wikidata.org/w/api.php", {"action": "wbgetentities", "ids": "|".join(lot), "props": "sitelinks", "sitefilter": "|".join(x + "wiki" for x in LANGS), "format": "json"}, wait).get("entities") or {}
        rows = {q: {"at": t} for q in lot}
        by_lang = {lang: {x["title"]: q for q in lot for x in (((sites.get(q) or {}).get("sitelinks") or {}).get(lang + "wiki"),) if x} for lang in LANGS}
        ask = lambda lang: wiki.get_json("https://%s.wikipedia.org/w/api.php" % lang, {**READ, "titles": "|".join(by_lang[lang]), "format": "json"}, wait) if by_lang[lang] else {}
        with ThreadPoolExecutor(2) as pool:
            read = dict(zip(LANGS, pool.map(ask, LANGS)))
        for lang, by in by_lang.items():
            for p in (read[lang].get("query") or {}).get("pages") or ():
                text = begin((((p.get("revisions") or [{}])[0].get("slots") or {}).get("main") or {}).get("content") or "")
                if text and p.get("title") in by:
                    rows[by[p["title"]]].update({lang: [text, p["title"]], "found": True})
        db.myia_histoires.bulk_write([ReplaceOne({"_id": q}, row, upsert=True) for q, row in rows.items()])
    return len(todo)


# ---------------------------------------------------------------- une œuvre dont on n'a que le titre et l'auteur

_TAGS = {"film": ("film", "film, %d"), "docu": ("film", "film, %d"), "serie": ("série télévisée", "mini-série"), "roman": ("roman",), "lettres": ("roman", "livre"), "nouvelles": ("recueil", "nouvelle"), "essai": ("livre", "essai"),
         "album": ("bande dessinée",), "manga": ("manga",), "piece": ("pièce de théâtre",), "poemes": ("recueil",), "audio": ("roman", "nouvelle", "pièce de théâtre")}
_SCREEN = re.compile(r"infobox (?:cin[ée]ma|s[ée]rie|t[ée]l[ée]vision|film)|est une? (?:(?:mini-?)?s[ée]rie|(?:long|court|moyen)[ -]m[ée]trage|film|t[ée]l[ée]film|documentaire)", re.I)
_PAPER = re.compile(r"infobox (?:livre|bande dessin|manga|ouvrage|pi[èe]ce|po[èe]me|litt)|(?:est|sont) (?:une?|le|la|les|des) (?:[\w-]+ ){0,4}(?:romans?|essais?|livres?|ouvrages?|recueils?|nouvelles?|r[ée]cits?|bandes? dessin[ée]es?|album|manga|pi[èe]ces?|contes?|po[èe]mes?|m[ée]moires|autobiographie)\b", re.I)
_WRITES = re.compile(r"[ée]criv|romanci|auteu|autrice|po[èée]t|philosoph|histori|essayist|journalist|dessinat|sc[ée]narist|dramaturg|sociolog|anthropolog|ethnolog|critique|psych|universitair|profess|linguist|scientifi|physici|chimist|biolog|math[ée]mati|"
                     r"[ée]conomist|politolog|g[ée]ograph|arch[ée]olog|pal[ée]o|illustrat|tradu|[ée]dit|artist|peintr|photograph|architect|musicolog|naturalist|botanist|navigat|explorat|r[ée]alisat|cin[ée]ast|mangaka|conteu|philolog|chroniqueu|neuro", re.I)


def names(sheet: dict) -> list:
    """Les titres sous lesquels Wikipédia peut ranger cette œuvre."""
    title = sheet["title"].replace("|", " ").strip()
    return [title] + ["%s (%s)" % (title, tag % sheet.get("year") if "%" in tag else tag) for tag in _TAGS.get(sheet["form"], ()) if "%" not in tag or sheet.get("year")]


def its(page: str, sheet: dict) -> bool:
    """Cette page parle-t-elle de cette œuvre ? Le nom de famille de l'auteur et le genre de l'œuvre y sont écrits dès le début."""
    top, who = page[:6000], sheet["author"].split(",")[0].split()
    return bool(who) and oeuvres.flat(who[-1]) in oeuvres.flat(top) and bool((_SCREEN if sheet["form"] in ("film", "docu", "serie") else _PAPER).search(top))


def opening(page: str) -> str:
    """La phrase qui ouvre la page : « … est un recueil de nouvelles de… »."""
    text = plain(re.split(r"^==", page, 1, re.M)[0])
    line = next((x.strip() for x in text.split("\n") if len(x.strip()) > SHORT and re.search(r"\b(?:est|sont|était)\b", x) and x.strip()[0] not in "=*#:;|!{"), "")
    return sound(re.sub(r"\s+([,.])", r"\1", short(re.sub(r"\s*\([^()]*\)", "", line))))


def told(sheet: dict, texts: dict):
    """[histoire, page] de cette œuvre parmi ces pages {titre: page}, ou None. « Titre (roman) » d'abord : le titre seul peut être autre chose."""
    for name in reversed(names(sheet)):
        page = texts.get(name) or {}
        text = (((page.get("revisions") or [{}])[0].get("slots") or {}).get("main") or {}).get("content") or ""
        said = (begin(text) or opening(text)) if text and its(text, sheet) else ""
        if said:
            return [said, page["title"]]
    return None


def find(db, sheets: list, wait: float) -> None:
    """Cherche dans Wikipédia les œuvres sans numéro : leur page, par le titre, et ce que fait leur auteur, par son nom."""
    t = now()
    there = {r["_id"] for r in db.myia_histoires.find({"_id": {"$in": [o["_id"] for o in sheets]}, **_late(t)}, {"_id": 1})}
    todo = [o for o in sheets if o["_id"] not in there]
    if not todo:
        return
    ask = lambda titles, **more: _pages(wiki.get_json("https://fr.wikipedia.org/w/api.php", {"action": "query", "titles": "|".join(dict.fromkeys(titles)), "redirects": 1, "format": "json", "formatversion": 2, **more}, wait).get("query") or {}, titles)
    writers = {o["_id"]: o["author"].split(",")[0].strip().replace("|", " ") for o in todo if o["form"] not in ("film", "docu", "serie")}
    with ThreadPoolExecutor(2) as pool:
        texts = pool.submit(ask, [n for o in todo for n in names(o)], **READ)
        people = pool.submit(ask, list(writers.values()), prop="description|pageprops", ppprop="disambiguation") if writers else None
        texts, people = texts.result(), people.result() if people else {}
    rows = []
    for o in todo:
        said = told(o, texts)
        row = {"at": t, **({"fr": said, "found": True} if said else {})}
        who = people.get(writers.get(o["_id"])) or {}
        if "disambiguation" not in (who.get("pageprops") or {}) and _WRITES.search(who.get("description") or "") and len(who["description"]) < 70:
            row["who"] = who["description"]
        rows.append(ReplaceOne({"_id": o["_id"]}, row, upsert=True))
    db.myia_histoires.bulk_write(rows)


def _pages(found: dict, titles) -> dict:
    """{titre demandé: page trouvée}, en suivant les redirections."""
    moved = {x["from"]: x["to"] for x in (found.get("normalized") or []) + (found.get("redirects") or [])}
    pages, out = {p["title"]: p for p in found.get("pages") or () if not p.get("missing")}, {}
    for title in titles:
        end = title
        for _ in range(3):
            end = moved.get(end, end)
        if end in pages:
            out[title] = pages[end]
    return out


# ---------------------------------------------------------------- ce qu'on montre

_paused, _kept = {"until": 0.0}, {}


def ready() -> dict:
    """{numéro ou fiche: [histoire, page]} : les histoires livrées avec l'app."""
    if "fr" not in _kept:
        _kept["fr"] = rayons.read("histoires.json").get("fr") or {}
    return _kept["fr"]


def tell(db, sheets: list, lang: str) -> dict:
    """{fiche: {"text", "page", "who"}} : l'histoire des œuvres qu'on va montrer. Ce qui manque se lit tout de suite, en deux secondes au plus par demande ; en panne,
    l'écran s'en passe et l'on n'insiste pas pendant une minute."""
    sheets = [o for o in sheets if not o.get("lead") or o.get("told")]          # Wikipédia passe avant la présentation d'Open Library, pas avant celle de l'éditeur
    lack = [o for o in sheets if (o.get("q") or o["_id"]) not in ready() or lang != "fr" and o.get("q")]
    known, bare = [o["q"] for o in lack if o.get("q")], [o for o in lack if not o.get("q") and o.get("author") and o["form"] in _TAGS]
    if time.monotonic() >= _paused["until"]:
        try:
            with ThreadPoolExecutor(2) as pool:
                jobs = [pool.submit(*job) for job in ((learn, db, known, 2.0, 2.0), (find, db, bare, 2.0)) if job[2]]
                for job in jobs:
                    job.result()
        except wiki.WikiUnavailable:
            _paused["until"] = time.monotonic() + 60
    rows = {r["_id"]: r for r in db.myia_histoires.find({"_id": {"$in": known + [o["_id"] for o in bare]}})}
    out = {}
    for o in sheets:
        key = o.get("q") or o["_id"]
        row = {**({"fr": ready()[key]} if key in ready() else {}), **(rows.get(key) or {})}
        there = next((x for x in (lang, *LANGS) if x in row), None)
        out[o["_id"]] = {"who": row.get("who") or "", **({"text": row[there][0], "page": "https://%s.wikipedia.org/wiki/%s" % (there, urllib.parse.quote(row[there][1].replace(" ", "_")))} if there else {})}
    return out
