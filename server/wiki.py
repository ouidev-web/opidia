"""Accès à l'API publique de Wikipédia et de Wikidata.

Un sujet Opidia = une page Wikipédia, dans n'importe quelle langue. Son
identifiant est celui de Wikidata (« Q90 »), le même dans toutes les langues :
la page « Paris » et la page « باريس » sont un seul sujet, avec un seul score.
Transparence : « Wikipédia sert à reconnaître le sujet dont on parle. » Un livre et son film, quand chacun a sa page, se notent à part.

La recherche, elle, se fait depuis le navigateur de la personne. Le serveur
n'appelle Wikipédia que la première fois qu'un sujet est ouvert, et plus tard
pour la photo d'une page qui n'en avait pas.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 8
BATCH = 50          # nombre maximal d'identifiants par requête à Wikidata

# Les Wikipédias proposées dans la recherche. En ajouter une : son code ici, et dans
# la liste LANGS de web/app/app.js.
LANGS = ("fr", "en", "ar", "es", "de", "it", "pt", "nl", "pl", "sv", "tr", "ru", "uk", "he",
         "fa", "hi", "id", "vi", "ko", "ja", "zh")

_QID = re.compile(r"^Q[1-9][0-9]{0,11}$")
_blocked_until = 0.0


class WikiUnavailable(Exception):
    """Wikipédia n'a pas répondu (pas d'internet, ou service indisponible)."""


class WikiBusy(WikiUnavailable):
    """Wikimedia demande de ralentir (trop de requêtes en une minute)."""

    def __init__(self, retry_after: float):
        super().__init__("Trop de requêtes.")
        self.retry_after = max(1, int(retry_after + 0.999))


def is_qid(value) -> bool:
    return isinstance(value, str) and bool(_QID.match(value))


def user_agent() -> str:
    """Wikimedia accorde plus de requêtes aux outils qui donnent une adresse de
    contact (un site web suffit) : variable OPIDIA_CONTACT, réglée en ligne."""
    contact = (os.environ.get("OPIDIA_CONTACT") or "").strip()
    if re.fullmatch(r"[\w.+\-@:/~%]{5,120}", contact):
        return "OpidiaMVP/1.0 (%s)" % contact
    return "OpidiaMVP/1.0 (local development)"


def get_json(url: str, params: dict, wait: float = TIMEOUT):
    global _blocked_until
    if time.time() < _blocked_until:
        raise WikiBusy(_blocked_until - time.time())
    request = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers={
        "User-Agent": user_agent(), "Accept": "application/json", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(request, timeout=wait) as response:
            raw = response.read()
            if response.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            return json.loads(raw.decode("utf-8")) or {}
    except urllib.error.HTTPError as error:
        if error.code == 429:
            header = error.headers.get("Retry-After") or ""
            pause = min(300, int(header)) if header.isdigit() else 30
            _blocked_until = time.time() + pause
            raise WikiBusy(pause)
        raise WikiUnavailable("Wikipédia a répondu %d." % error.code)
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise WikiUnavailable(str(error))


def pages(lang: str, titles, wait: float = TIMEOUT) -> dict:
    """{titre demandé: fiche} pour au plus 20 pages d'une même Wikipédia."""
    titles = list(titles)[:20]
    data = get_json("https://%s.wikipedia.org/w/api.php" % lang, {
        "action": "query", "format": "json", "formatversion": "2", "redirects": "1",
        "titles": "|".join(titles), "prop": "pageprops|description|extracts|pageimages|info",
        "ppprop": "wikibase_item|disambiguation", "inprop": "url",
        "exintro": "1", "explaintext": "1", "exsentences": "3", "exlimit": "20",
        "piprop": "thumbnail|name", "pithumbsize": "400", "pilicense": "free", "pilimit": "20"}, wait)
    query = data.get("query") or {}
    moved = {}
    for step in ("normalized", "redirects"):
        for item in query.get(step) or []:
            moved[item.get("from")] = item.get("to")
    by_title = {page.get("title"): page for page in query.get("pages") or []}
    found = {}
    for title in titles:
        final = title
        for _ in range(3):
            final = moved.get(final, final)
        page = by_title.get(final) or {}
        props = page.get("pageprops") or {}
        if page.get("ns") != 0 or not is_qid(props.get("wikibase_item")) \
                or "disambiguation" in props:
            continue
        found[title] = {
            "qid": props["wikibase_item"],
            "title": page["title"],
            "desc": page.get("description") or "",
            "extract": (page.get("extract") or "").strip()[:900],
            "image": (page.get("thumbnail") or {}).get("source") or "",
            "file": page.get("pageimage") or "",
            "url": page.get("fullurl") or "",
        }
    return found


def page(lang: str, title: str, wait: float = TIMEOUT):
    """La fiche d'une page, ou None (page absente, ou page d'homonymie)."""
    return pages(lang, [title], wait).get(title)


# ------------------------------------------------- Wikidata : classement

def _claim_ids(entity: dict, prop: str) -> list:
    """Valeurs (identifiants Q…) d'une propriété, les « préférées » d'abord."""
    claims = [c for c in (entity.get("claims") or {}).get(prop) or []
              if c.get("rank") != "deprecated"]
    claims.sort(key=lambda c: 0 if c.get("rank") == "preferred" else 1)
    out = []
    for claim in claims:
        value = ((claim.get("mainsnak") or {}).get("datavalue") or {}).get("value")
        if isinstance(value, dict) and is_qid(value.get("id")) and value["id"] not in out:
            out.append(value["id"])
    return out


def _year(entity: dict, prop: str):
    """L'année d'une date (décès : P570 ; naissance : P569), ou None si la fiche n'en a pas. 0 : la date existe, Wikidata ne la connaît pas.
    Une ligne retirée par Wikidata (« deprecated ») ou qui dit « aucune valeur » ne compte pas."""
    for claim in (entity.get("claims") or {}).get(prop) or []:
        snak = claim.get("mainsnak") or {}
        if claim.get("rank") == "deprecated" or snak.get("snaktype") == "novalue":
            continue
        match = re.match(r"([+-]\d+)-", ((snak.get("datavalue") or {}).get("value") or {}).get("time") or "")
        return int(match.group(1)) if match else 0
    return None


def _entities(qids, props: str) -> dict:
    qids = [q for q in qids if is_qid(q)][:BATCH]
    if not qids:
        return {}
    data = get_json("https://www.wikidata.org/w/api.php", {
        "action": "wbgetentities", "format": "json", "ids": "|".join(qids), "props": props})
    found = {}
    for key, entity in (data.get("entities") or {}).items():
        if not isinstance(entity, dict) or "missing" in entity:
            continue
        found[key] = entity
        origin = (entity.get("redirects") or {}).get("from")
        if origin:
            found[origin] = entity
    return found


def entities(qids) -> dict:
    """Pour chaque sujet : sa nature selon Wikidata, et ses titres dans nos langues."""
    raw = _entities(qids, "claims|sitelinks")
    out = {}
    for qid in qids:
        entity = raw.get(qid) or {}
        links = entity.get("sitelinks") or {}
        out[qid] = {
            "facts": {
                "instance_of": _claim_ids(entity, "P31"),
                "subclass_of": _claim_ids(entity, "P279"),
                "occupations": _claim_ids(entity, "P106"),
                "positions": _claim_ids(entity, "P39"),
                "family": _claim_ids(entity, "P53"),
                "citizenships": _claim_ids(entity, "P27"),
                "dead": bool((entity.get("claims") or {}).get("P570")),
                "died": _year(entity, "P570"),
                "born": _year(entity, "P569"),
            },
            "titles": {lang: links[lang + "wiki"]["title"] for lang in LANGS
                       if (links.get(lang + "wiki") or {}).get("title")},
        }
    return out


def class_parents(qids) -> dict:
    """Pour chaque classe, les classes dont elle est une sous-classe (P279)."""
    raw = _entities(qids, "claims")
    return {qid: _claim_ids(raw.get(qid) or {}, "P279") for qid in qids}
