"""Les comptes. Comment on y entre dépend de l'étape du lancement (OPIDIA_PHASE). Sans réglage, c'est
le pilote (depuis la version 2026.12.24, celle qui l'ouvre) ; OPIDIA_PHASE=test rend la version de test.

  test     la version de test : un code à 6 chiffres. Il se devine : il ne protège rien d'important,
           et la page d'inscription le dit.
  pilote   le pilote (du 25 décembre 2026 à fin février 2027) : une clé d'accès, et rien d'autre (server/passkey.py). Avec elle
           on lit tout ; nationalité, sexe et année de naissance ne sont demandés qu'au moment de noter
           ou d'écrire. Les comptes ne sont pas vérifiés, et chaque résultat le dit.

La suite : le téléphone (mars et avril 2027), puis la pièce d'identité (de mai à août 2027),
avec l'effacement des données des comptes non vérifiés au bout de chacune. Elle n'est pas encore construite.

Manifeste : « Dans le pilote, vos notes sont liées à un compte sous pseudonyme. » On n'y demande ni nom, ni e-mail, ni
numéro : le compte tient à un pseudonyme et à une clé.
Transparence : « Sur Opidia, la vérification par téléphone ne sera donc qu'une étape intermédiaire. » Pas encore construite, comme la pièce
d'identité et l'empreinte contre les doubles inscriptions : une personne peut donc ouvrir plusieurs comptes.
"""
from __future__ import annotations

import datetime
import hashlib
import hmac
import os
import random
import re
import secrets

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from . import titres
from .countries import COUNTRIES
from .db import ApiError, count, hit, now

PHASES = ("test", "pilote")
PHASE = os.environ.get("OPIDIA_PHASE") or "pilote"
if PHASE not in PHASES:
    raise RuntimeError("OPIDIA_PHASE vaut « test » ou « pilote ».")

# Ce que l'inscription propose : deux sexes.
SEXES = ("F", "M")
# Avant le 19 décembre 2026 l'inscription proposait aussi « Autre » ("X"). Les comptes de test créés alors le gardent :
# leurs notes restent comptées, et leur groupe reste dans les résultats par sexe (masqué s'il est trop petit).
SEXES_KNOWN = SEXES + ("X",)
AGES = ((18, "18-24"), (25, "25-34"), (35, "35-49"), (50, "50-64"), (65, "65+"))
MIN_AGE = 18
SESSION_DAYS = 90
VISIT = datetime.timedelta(hours=8)          # huit heures après l'inscription, on est à une autre visite

# Essais ratés : par adresse, puis, dans la version de test, pour tout le site (quelqu'un qui change d'adresse pour
# deviner un code à 6 chiffres). Une clé d'accès ne se devine pas : au pilote, cette deuxième limite ne ferait
# qu'offrir à n'importe qui le moyen de fermer l'entrée à tout le monde.
WINDOW = 600
MAX_FAILS_PER_IP = 10
MAX_FAILS_TOTAL = 60
MAX_NEW_PER_IP = 30          # comptes créés par heure et par adresse (un bureau partage la sienne)

_ANIMALS = ("Renard Hibou Loutre Panda Tortue Moineau Pingouin Castor Gecko Faucon Lynx Dauphin "
            "Koala Corbeau Ecureuil Homard Colibri Bison Toucan Marmotte").split()
_MOODS = ("Curieux Calme Rapide Pensif Discret Rieur Tranquille Agile Bavard Fidele Sage "
          "Timide Solaire Audacieux Reveur Malin Paisible Espiegle Zen Franc").split()


def _secret() -> bytes:
    value = os.environ.get("OPIDIA_SECRET") or ""
    if len(value) < 16:
        raise RuntimeError("La variable OPIDIA_SECRET manque (au moins 16 caractères).")
    return value.encode("utf-8")


def _code_hash(code) -> str:
    if not isinstance(code, str) or not re.fullmatch(r"[0-9]{6}", code):
        raise ApiError(400, "code_format", "Le code doit avoir exactement 6 chiffres.")
    return hmac.new(_secret(), code.encode("ascii"), hashlib.sha256).hexdigest()


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ------------------------------------------------------------ essais ratés

def check_fails(db, ip: str) -> None:
    if count(db, "fail|" + ip, WINDOW) >= MAX_FAILS_PER_IP \
            or PHASE == "test" and count(db, "fail", WINDOW) >= MAX_FAILS_TOTAL:
        raise ApiError(429, "too_many", "Trop d'essais. Réessayez dans 10 minutes.")


def failed(db, ip: str) -> None:
    hit(db, "fail|" + ip, MAX_FAILS_PER_IP, WINDOW)
    hit(db, "fail", MAX_FAILS_TOTAL, WINDOW)


# ----------------------------------------------------------------- compte

def _pseudo(attempt: int = 0) -> str:
    return "%s_%s_%d" % (random.choice(_ANIMALS), random.choice(_MOODS),
                         random.randint(10, 99 if attempt < 10 else 99999))


def free_pseudo(db) -> str:
    """Un pseudonyme que personne ne porte à cet instant."""
    for attempt in range(20):
        pseudo = _pseudo(attempt)
        if not db.accounts.find_one({"pseudo_key": pseudo.lower()}, {"_id": 1}):
            return pseudo
    raise ApiError(500, "server", "Aucun pseudo libre.")


def new(db, entry: dict, ip: str, pseudo=None) -> dict:
    """Crée un compte. `entry` dit comment on y entre : {"code": …} (version de test) ou {"key": …}
    (clé d'accès). Le pseudonyme proposé est pris s'il est encore libre ; sinon un autre est tiré."""
    if not hit(db, "new|" + ip, MAX_NEW_PER_IP, 3600):
        raise ApiError(429, "too_many", "Trop de comptes créés. Réessayez plus tard.")
    for attempt in range(20):
        pseudo = pseudo or _pseudo(attempt)
        account = dict(entry, _id=secrets.token_hex(12), pseudo=pseudo, pseudo_key=pseudo.lower(),
                       country=None, sex=None, birth_year=None, created_at=now())
        try:
            db.accounts.insert_one(account)
            return account
        except DuplicateKeyError as error:
            if "pseudo_key" not in str(error):      # le code, ou la clé, est déjà pris
                raise
            pseudo = None
    raise ApiError(500, "server", "Aucun pseudo libre.")


def create(db, code, ip: str) -> dict:
    digest = _code_hash(code)
    check_fails(db, ip)
    if db.accounts.find_one({"code": digest}, {"_id": 1}):
        failed(db, ip)      # sinon, il suffirait de « créer » pour trouver les codes pris
        raise ApiError(409, "code_taken", "Ce code est déjà pris.")
    try:
        return new(db, {"code": digest}, ip)
    except DuplicateKeyError:
        raise ApiError(409, "code_taken", "Ce code est déjà pris.")


def login(db, code, ip: str) -> dict:
    digest = _code_hash(code)
    check_fails(db, ip)
    account = db.accounts.find_one({"code": digest})
    if account is None:
        failed(db, ip)
        raise ApiError(404, "code_unknown", "Aucun compte avec ce code.")
    return account


def open_session(db, account: dict) -> str:
    token = secrets.token_urlsafe(32)
    moment = now()
    db.sessions.insert_one({"_id": _token_hash(token), "account": account["_id"], "at": moment,
                            "expires_at": moment + datetime.timedelta(days=SESSION_DAYS)})
    return token


def close_session(db, token) -> None:
    if token:
        db.sessions.delete_one({"_id": _token_hash(token)})


def from_token(db, token):
    if not token or len(token) > 100:
        return None
    session = db.sessions.find_one({"_id": _token_hash(token), "expires_at": {"$gt": now()}})
    return db.accounts.find_one({"_id": session["account"]}) if session else None


# ----------------------------------------------------------------- profil

# De la naissance, le compte ne garde que l'année. Elle sert à
# faire passer la personne d'une tranche d'âge à la suivante. Ni le jour ni le mois ne sont demandés ni gardés.

def age_in(year: int, today=None) -> int:
    """L'âge atteint dans l'année : sans le jour ni le mois, on ne peut pas dire mieux."""
    return (today or now().date()).year - year


def age_range(year: int, today=None) -> str:
    age = age_in(year, today)
    return [label for start, label in AGES if age >= start][-1]


def is_complete(account) -> bool:
    return bool(account and account.get("country") and account.get("sex") and account.get("birth_year"))


def _year(birth) -> int:
    """L'année écrite par la personne : « 1990 ». Une page restée ouverte depuis l'ancienne version envoie
    encore la date entière (« 1990-05-17 ») : elle est acceptée, et seule son année est gardée."""
    if not isinstance(birth, str) or not re.fullmatch(r"[0-9]{4}(-[0-9]{2}-[0-9]{2})?", birth):
        raise ValueError
    if len(birth) > 4:
        datetime.date.fromisoformat(birth)
    return int(birth[:4])


def set_identity(db, account: dict, country, sex, birth, town=None) -> dict:
    """Nationalité, sexe, année de naissance : demandés une fois. Dans la version de test, juste après
    le code ; au pilote, la première fois que la personne veut noter ou écrire. `town` : la ville, si elle
    l'a donnée (towns.choose)."""
    if country not in COUNTRIES:
        raise ApiError(400, "country", "Nationalité inconnue.")
    if sex not in SEXES:
        raise ApiError(400, "sex", "Sexe inconnu.")
    try:
        year = _year(birth)
    except ValueError:
        raise ApiError(400, "birth", "Année de naissance invalide.")
    age = age_in(year)
    if not 0 <= age <= 120:
        raise ApiError(400, "birth", "Année de naissance invalide.")
    if age < MIN_AGE:
        raise ApiError(400, "too_young", "Ce test est réservé aux adultes.")
    if is_complete(account):
        raise ApiError(409, "identity_set", "Ces informations sont déjà enregistrées.")
    db.accounts.update_one({"_id": account["_id"]},
                           {"$set": dict({"country": country, "sex": sex, "birth_year": year},
                                         **({"town": town} if town else {}))})
    _pioneer(db, account["_id"])
    return db.accounts.find_one({"_id": account["_id"]})


# Les pionniers : les cent premiers comptes à donner leur avis (c'est à ce moment que nationalité, sexe et année de naissance
# sont demandés). Un compte ouvert et jamais utilisé ne prend donc pas de place.
# Une place se garde en participant : après deux semaines sans rien apporter, elle passe à la personne suivante. Tant que personne
# n'attend, elle reste à qui l'a. La place d'un compte supprimé est de nouveau libre.
# Ce que cela change : écrire dans la Fabrique (fabrique.py), et un badge que la personne peut cacher. Rien d'autre : ni les
# résultats, ni la une, ni le nombre de commentaires permis ne lisent ce champ.
PIONEERS = 100
SILENCE = datetime.timedelta(days=14)
# Ce qui compte comme une participation : une note (ou « Pas d'avis »), un commentaire, un ▲ ou un ▼, un article, un texte long, une voix
# donnée, et tout ce qu'on fait dans la Fabrique. Pas une simple visite. Chaque ligne a déjà son compte et sa date : rien de plus n'est gardé.
SIGNS = ("ratings", "comments", "pushes", "links", "blogs", "voices", "fabrique", "fabrique_notes", "fabrique_checks")


def _signs(db, ids: list, since) -> dict:
    """La dernière participation de chaque compte depuis cette date. Un compte absent n'a rien fait."""
    last = {}
    for name in SIGNS:
        for row in db[name].aggregate([{"$match": {"account": {"$in": ids}, "at": {"$gt": since}}},
                                       {"$group": {"_id": "$account", "at": {"$max": "$at"}}}]):
            last[row["_id"]] = max(row["at"], last.get(row["_id"], row["at"]))
    return last


def _free(db) -> list:
    held = {a["pioneer"] for a in db.accounts.find({"pioneer": {"$exists": True}}, {"pioneer": 1})}
    return [n for n in range(1, PIONEERS + 1) if n not in held]


def _seat(db, account_id: str, place: int) -> bool:
    """Deux comptes ne peuvent pas avoir la même place : la base le refuse (db.py, l'index sur `pioneer`)."""
    try:
        return bool(db.accounts.update_one({"_id": account_id, "pioneer": {"$exists": False}},
                                           {"$set": {"pioneer": place, "pioneer_at": now()}, "$unset": {"pioneer_lost": ""}}).modified_count)
    except DuplicateKeyError:
        return False


def _pioneer(db, account_id: str) -> None:
    """Donne la première place libre, s'il en reste."""
    any(_seat(db, account_id, place) for place in _free(db))


def places(db) -> int:
    """Combien de places de pionnier il reste."""
    return max(0, PIONEERS - db.accounts.count_documents({"pioneer": {"$exists": True}}))


def pass_on(db) -> bool:
    """Une fois par heure au plus : les places libres, puis celles des pionniers silencieux, vont aux personnes qui attendent. La première
    inscrite passe la première, si elle a elle-même participé depuis deux semaines. Qui a déjà perdu sa place attend après les autres."""
    moment = now()
    if not db.meta.update_one({"_id": "pioneers", "checked_at": {"$not": {"$gt": moment - datetime.timedelta(hours=1)}}},
                              {"$set": {"checked_at": moment}}).modified_count:
        return False
    line = [a["_id"] for a in db.accounts.find({"country": {"$ne": None}, "pioneer": {"$exists": False}}, {"_id": 1})
            .sort([("pioneer_lost", 1), ("created_at", 1)]).limit(1000)]
    if not line:
        return False
    since = moment - SILENCE
    holders = list(db.accounts.find({"pioneer": {"$exists": True}}, {"pioneer": 1, "pioneer_at": 1}).sort("pioneer_at", 1))
    signs = _signs(db, line + [a["_id"] for a in holders], since)
    free = _free(db)
    silent = [a for a in holders if a["_id"] not in signs and a["pioneer_at"] <= since]
    for account_id in line:
        if account_id not in signs:
            continue
        if not free:
            if not silent:
                break
            old = silent.pop(0)
            db.accounts.update_one({"_id": old["_id"]}, {"$unset": {"pioneer": "", "pioneer_at": ""}, "$set": {"pioneer_lost": moment}})
            free.append(old["pioneer"])
        _seat(db, account_id, free.pop(0))
    return True


def kept_until(db, account: dict):
    """Jusqu'à quand un pionnier garde sa place s'il ne fait plus rien ; None pour les autres."""
    if not account.get("pioneer"):
        return None
    last = _signs(db, [account["_id"]], account["pioneer_at"]).get(account["_id"], account["pioneer_at"])
    return last + SILENCE


def show_badge(db, account: dict, show) -> dict:
    if not isinstance(show, bool):
        raise ApiError(400, "request", "« badge » vaut vrai ou faux.")
    db.accounts.update_one({"_id": account["_id"]}, {"$unset": {"badge_off": ""}} if show else {"$set": {"badge_off": True}})
    return db.accounts.find_one({"_id": account["_id"]})


def set_town(db, account: dict, town) -> dict:
    """La ville se change ou s'efface à tout moment : on déménage, et rien n'oblige à la donner."""
    db.accounts.update_one({"_id": account["_id"]}, {"$set": {"town": town}} if town else {"$unset": {"town": ""}})
    return db.accounts.find_one({"_id": account["_id"]})


def migrate(db) -> None:
    """Les comptes créés avant le 21 décembre 2026 gardaient la date de naissance entière : il n'en reste
    que l'année. Et ceux qui ont donné leur avis avant qu'il y ait des pionniers prennent les premières places, dans l'ordre
    de leur inscription ; leurs deux semaines commencent ce jour-là. Sans effet quand c'est déjà fait."""
    db.accounts.update_many({"pioneer": {"$exists": True}, "pioneer_at": {"$exists": False}}, {"$set": {"pioneer_at": now()}})
    try:
        db.meta.insert_one({"_id": "pioneers"})
        for account in db.accounts.find({"country": {"$ne": None}, "pioneer": {"$exists": False}},
                                        {"_id": 1}).sort("created_at", 1).limit(PIONEERS):
            _pioneer(db, account["_id"])
    except DuplicateKeyError:
        pass
    for account in db.accounts.find({"birth": {"$exists": True}}, {"birth": 1, "birth_year": 1}):
        change = {"$unset": {"birth": ""}}
        if not account.get("birth_year"):
            try:
                change["$set"] = {"birth_year": _year(account["birth"])}
            except ValueError:
                change["$set"] = {"birth_year": None}
        db.accounts.update_one({"_id": account["_id"]}, change)


def set_pseudo(db, account: dict, pseudo) -> dict:
    pseudo = pseudo.strip() if isinstance(pseudo, str) else ""
    if not re.fullmatch(r"[^\W_][\w-]{2,23}", pseudo):
        raise ApiError(400, "pseudo_format", "De 3 à 24 lettres, chiffres, tirets.")
    try:
        db.accounts.update_one({"_id": account["_id"]},
                               {"$set": {"pseudo": pseudo, "pseudo_key": pseudo.lower()}})
    except DuplicateKeyError:
        raise ApiError(409, "pseudo_taken", "Ce pseudo est déjà pris.")
    return db.accounts.find_one({"_id": account["_id"]})


def set_lang(db, account: dict, lang) -> dict:
    """La langue de l'app, pour la retrouver sur un autre appareil."""
    if lang not in titres.LANGS:
        raise ApiError(400, "lang", "Langue inconnue.")
    db.accounts.update_one({"_id": account["_id"]}, {"$set": {"lang": lang}})
    return {"lang": lang}


def _turn(account: dict):
    """Ce que la personne n'a pas encore appris en venant à la Fabrique : "in", elle est pionnière ; "out", sa place est passée au suivant."""
    changed, seen = account.get("pioneer_at") or account.get("pioneer_lost"), account.get("fabrique_at")
    return None if not changed or seen and seen >= changed else "in" if account.get("pioneer") else "out"


def shelf(account: dict) -> str:
    """Le nom du tiroir où le navigateur range ce qu'il garde pour ce compte : les cartes passées. Il ne dit pas de quel compte il s'agit,
    et un autre compte sur le même appareil a le sien."""
    return hmac.new(_secret(), b"tiroir|" + str(account["_id"]).encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def private_view(account: dict) -> dict:
    """Ce que la personne voit de son propre compte. Jamais le code, ni la clé."""
    return {"pseudo": account["pseudo"], "complete": is_complete(account),
            "country": account.get("country"), "sex": account.get("sex"),
            "age": age_range(account["birth_year"]) if account.get("birth_year") else None,
            "town": account.get("town"),
            "lang": account.get("lang"),                     # la langue de l'app, si la personne l'a choisie
            "pioneer": account.get("pioneer"), "badge": not account.get("badge_off"), "turn": _turn(account),
            "workshop": bool(account.get("fabrique_at")),          # déjà venue à la Fabrique
            "shelf": shelf(account),                         # où le navigateur range les cartes passées
            "welcomed": bool(account.get("welcomed")),       # l'accueil d'après l'inscription a été vu (server/admin.py)
            "ask_why": bool(account.get("to_ask")) and account["created_at"] < now() - VISIT,       # la question sur le projet, à la visite suivante
            "themed": bool((account.get("pile") or {}).get("interest_order")),      # des centres d'intérêt : « Noter » s'ouvre sur « Pour vous »
            "fit": bool(account.get("fit")),                 # on lui a demandé si les suggestions lui correspondent
            "papers": list(account.get("papers") or [])}     # « Mes journaux », à côté de la une (server/posts.py)


def author_view(account) -> dict:
    """Ce que les autres voient à côté d'un commentaire. Ni la ville, ni l'année de naissance. Pour un pionnier, son badge
    s'il ne l'a pas caché, jamais sa place : elle dirait dans quel ordre les gens sont arrivés."""
    if not is_complete(account):
        return {"pseudo": None}
    return {"pseudo": account["pseudo"], "country": account["country"], "sex": account["sex"],
            "age": age_range(account["birth_year"]), "pioneer": bool(account.get("pioneer")) and not account.get("badge_off")}
