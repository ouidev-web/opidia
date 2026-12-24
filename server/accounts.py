"""Les comptes. Comment on y entre dépend de l'étape du lancement (OPIDIA_PHASE). Sans réglage, c'est
le pilote (depuis la version 2026.12.24, celle qui l'ouvre) ; OPIDIA_PHASE=test rend la version de test.

  test     la version de test : un code à 6 chiffres. Il se devine : il ne protège rien d'important,
           et la page d'inscription le dit.
  pilote   le pilote (du 25 décembre 2026 à fin février 2027) : une clé d'accès, et rien d'autre (server/passkey.py). Avec elle
           on lit tout ; nationalité, sexe et année de naissance ne sont demandés qu'au moment de noter
           ou d'écrire. Les comptes ne sont pas vérifiés, et chaque résultat le dit.

La suite : le téléphone (mars et avril 2027), puis la pièce d'identité (de mai à août 2027),
avec l'effacement des données des comptes non vérifiés au bout de chacune. Elle n'est pas encore construite.
"""
from __future__ import annotations

import datetime
import hashlib
import hmac
import os
import random
import re
import secrets

from pymongo.errors import DuplicateKeyError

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
    return db.accounts.find_one({"_id": account["_id"]})


def set_town(db, account: dict, town) -> dict:
    """La ville se change ou s'efface à tout moment : on déménage, et rien n'oblige à la donner."""
    db.accounts.update_one({"_id": account["_id"]}, {"$set": {"town": town}} if town else {"$unset": {"town": ""}})
    return db.accounts.find_one({"_id": account["_id"]})


def migrate(db) -> None:
    """Les comptes créés avant le 21 décembre 2026 gardaient la date de naissance entière : il n'en reste
    que l'année. Sans effet quand c'est déjà fait."""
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


def private_view(account: dict) -> dict:
    """Ce que la personne voit de son propre compte. Jamais le code, ni la clé."""
    return {"pseudo": account["pseudo"], "complete": is_complete(account),
            "country": account.get("country"), "sex": account.get("sex"),
            "age": age_range(account["birth_year"]) if account.get("birth_year") else None,
            "town": account.get("town"),
            "welcomed": bool(account.get("welcomed")),       # l'accueil d'après l'inscription a été vu (server/admin.py)
            "papers": list(account.get("papers") or [])}     # « Mes journaux » : ceux de sa une (server/posts.py)


def author_view(account) -> dict:
    """Ce que les autres voient à côté d'un commentaire. Ni la ville, ni l'année de naissance."""
    if not is_complete(account):
        return {"pseudo": None}
    return {"pseudo": account["pseudo"], "country": account["country"], "sex": account["sex"],
            "age": age_range(account["birth_year"])}
