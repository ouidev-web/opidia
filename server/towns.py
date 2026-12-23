"""La ville d'une personne, à partir de son code postal.

C'est facultatif et à titre indicatif : rien n'est vérifié. Les communes viennent d'un annuaire public,
celui de l'IGN (data.geopf.fr), donc de France seulement. (L'autre, geo.api.gouv.fr, donne les mêmes
villes mais reste souvent muet : mesuré le 21 décembre 2026.) Il ne reçoit que le code postal,
demandé par le serveur : ni la personne, ni son adresse IP, ni son compte. Sa réponse est gardée un mois
(collection `towns`), sans dire qui l'a demandée.
"""
from __future__ import annotations

import datetime
import http.client
import json
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

from .db import ApiError, hit, now

SOURCE = "https://data.geopf.fr/geocodage/search"
TIMEOUT, TRIES = 2, 3       # secondes, et essais. L'annuaire répond en moins d'une demi-seconde
KEEP = datetime.timedelta(days=30)
MAX_ASKS = 60               # recherches par personne et par heure
# L'annuaire découpe ces trois villes en arrondissements ; ici, c'est la ville qu'on garde.
SPLIT = {"Paris": "75056", "Lyon": "69123", "Marseille": "13055"}


def fetch(zip_code: str) -> dict:
    """Ce que répond l'annuaire. Il donne jusqu'à 50 communes ; 51300, l'un des codes les plus chargés, en a 46."""
    query = urllib.parse.urlencode({"q": zip_code, "postcode": zip_code, "type": "municipality", "limit": 50})
    for left in reversed(range(TRIES)):
        try:
            with urllib.request.urlopen(SOURCE + "?" + query, timeout=TIMEOUT) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError:
            raise                                    # il a répondu, et c'est non : on n'insiste pas
        except (OSError, http.client.HTTPException):
            if not left:
                raise


def _towns(answer: dict) -> list:
    found = {}
    for x in answer["features"]:
        name, code = str(x["properties"]["city"]), str(x["properties"]["citycode"])
        part = re.fullmatch(r"(Paris|Lyon|Marseille) [0-9]+er? Arrondissement", name)
        if part:
            name, code = part[1], SPLIT[part[1]]
        found[code] = name
    return sorted(({"code": code, "name": name} for code, name in found.items()), key=lambda x: unicodedata.normalize("NFD", x["name"]))      # É avec E


def find(db, zip_code) -> list:
    """Les communes d'un code postal : [{"code": "75056", "name": "Paris"}]. Un code postal de campagne
    en a souvent plusieurs. Aucune : ce code postal n'existe pas."""
    if not isinstance(zip_code, str) or not re.fullmatch(r"[0-9]{5}", zip_code):
        raise ApiError(400, "zip", "Un code postal a cinq chiffres.")
    known = db.towns.find_one({"_id": zip_code})
    if known:
        return known["towns"]
    try:
        found = _towns(fetch(zip_code))
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
        raise ApiError(502, "town_down", "L'annuaire des communes ne répond pas.")
    db.towns.replace_one({"_id": zip_code}, {"towns": found, "expires_at": now() + KEEP}, upsert=True)
    return found


def search(db, account: dict, zip_code) -> list:
    if not hit(db, "town|" + account["_id"], MAX_ASKS, 3600):
        raise ApiError(429, "too_many", "Trop de recherches.")
    return find(db, zip_code)


def choose(db, value):
    """La ville à garder, ou None quand la personne n'en donne pas. On garde ce que dit l'annuaire,
    jamais un nom écrit par la page."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ApiError(400, "town", "Ville inconnue.")
    for town in find(db, value.get("zip")):
        if town["code"] == value.get("code"):
            return {"zip": value["zip"], "code": town["code"], "name": town["name"]}
    raise ApiError(400, "town", "Ville inconnue.")
