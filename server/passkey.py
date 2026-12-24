"""La clé d'accès (« passkey », norme WebAuthn). Elle remplace le code à 6 chiffres à l'ouverture du pilote.

Le téléphone ou l'ordinateur fabrique une paire de clés. La clé secrète ne quitte jamais l'appareil, qui
la protège par l'empreinte, le visage ou son code. Opidia ne reçoit que la clé publique, à la création du
compte. Pour entrer, le serveur tire un défi au hasard, l'appareil le signe, et le serveur contrôle la
signature avec la clé publique. Aucun mot de passe, aucun e-mail : la base
ne contient rien qui permette d'entrer dans un compte.
Transparence : « La clé d'accès vous permet de revenir sans donner de nom, d'e-mail ou de numéro de téléphone. »
La clé reconnaît un compte, pas une personne : elle ne prouve pas une identité.

Tout est écrit ici, sans bibliothèque : lire le message de l'appareil (format CBOR), puis contrôler la
signature (ES256, sur la courbe P-256 ; ou RS256, pour les ordinateurs qui ne connaissent que RSA).
Contrôler une signature ne manipule aucun secret : tout ce qui entre dans le calcul est public. Les
contrôles automatiques rejouent des signatures faites par un autre programme (OpenSSL) et l'exemple de
la norme RFC 6979.
"""
from __future__ import annotations

import base64
import datetime
import hashlib
import hmac
import json
import os
import re
import secrets
from urllib.parse import urlsplit

from pymongo.errors import DuplicateKeyError

from . import accounts
from .db import ApiError, hit, now

ES256, RS256 = -7, -257
CHALLENGE_SECONDS = 300         # le temps de poser le doigt : cinq minutes
MAX_ASKS_PER_IP = 120           # défis demandés en dix minutes par une même adresse
TIMEOUT_MS = 120000

def _refused() -> ApiError:
    return ApiError(400, "key_refused", "Cette clé d'accès n'a pas pu être contrôlée.")


# ------------------------------------------------------------------ le site

def site() -> str:
    """L'adresse du site, sans barre finale : https://opidia.org. Une clé d'accès ne vaut que pour elle."""
    value = (os.environ.get("OPIDIA_SITE") or "").strip().rstrip("/")
    if not re.fullmatch(r"https?://[a-z0-9.-]+(:[0-9]+)?", value):
        raise RuntimeError("La variable OPIDIA_SITE manque : l'adresse du site, par exemple https://opidia.org")
    return value


def rp_id() -> str:
    """Le nom auquel la clé est attachée : opidia.org, avec ou sans www."""
    host = urlsplit(site()).hostname
    return host[4:] if host.startswith("www.") else host


def origins() -> set:
    parts = urlsplit(site())
    port = ":%d" % parts.port if parts.port else ""
    return {"%s://%s%s%s" % (parts.scheme, www, rp_id(), port) for www in ("", "www.")}


# ------------------------------------------------------------- les formats

def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64(text) -> bytes:
    if not isinstance(text, str) or len(text) > 16384 or not re.fullmatch(r"[A-Za-z0-9_-]+", text):
        raise ValueError("base64")
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def cbor(data: bytes, at: int = 0, depth: int = 0):
    """Lit une valeur CBOR à partir de `at`. Rend (valeur, position suivante). Ce qu'une clé d'accès
    n'emploie jamais (longueurs ouvertes, nombres à virgule, étiquettes) est refusé."""
    if depth > 6:
        raise ValueError("cbor")
    major, info = data[at] >> 5, data[at] & 31
    at += 1
    if info < 24:
        n = info
    elif info < 28:
        size = 1 << (info - 24)
        if at + size > len(data):
            raise ValueError("cbor")
        n, at = int.from_bytes(data[at:at + size], "big"), at + size
    else:
        raise ValueError("cbor")
    if major == 0:
        return n, at
    if major == 1:
        return -1 - n, at
    if major in (2, 3):
        if at + n > len(data):
            raise ValueError("cbor")
        raw = data[at:at + n]
        return (raw if major == 2 else raw.decode("utf-8")), at + n
    if major in (4, 5) and n > len(data):       # plus d'éléments annoncés que d'octets reçus
        raise ValueError("cbor")
    if major == 4:
        items = []
        for _ in range(n):
            item, at = cbor(data, at, depth + 1)
            items.append(item)
        return items, at
    if major == 5:
        pairs = {}
        for _ in range(n):
            key, at = cbor(data, at, depth + 1)
            value, at = cbor(data, at, depth + 1)
            if not isinstance(key, (int, str)):
                raise ValueError("cbor")
            pairs[key] = value
        return pairs, at
    if major == 7 and info in (20, 21, 22):
        return (False, True, None)[info - 20], at
    raise ValueError("cbor")


# ---------------------------------------------------- contrôler une signature

# La courbe P-256 (NIST, FIPS 186) : y² = x³ − 3x + b, modulo p. G est son point de départ, n son ordre.
_P = 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF
_N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
_B = 0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B
_G = (0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
      0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5)


def on_curve(x: int, y: int) -> bool:
    return 0 <= x < _P and 0 <= y < _P and (y * y - (x * x * x - 3 * x + _B)) % _P == 0


def add(one, two):
    """La somme de deux points de la courbe. None est le point à l'infini (le zéro de l'addition)."""
    if one is None:
        return two
    if two is None:
        return one
    (x1, y1), (x2, y2) = one, two
    if x1 == x2:
        if (y1 + y2) % _P == 0:
            return None
        slope = (3 * x1 * x1 - 3) * pow(2 * y1, -1, _P) % _P
    else:
        slope = (y2 - y1) * pow(x2 - x1, -1, _P) % _P
    x3 = (slope * slope - x1 - x2) % _P
    return x3, (slope * (x1 - x3) - y1) % _P


def times(k: int, point):
    """k fois un point : on double, et on ajoute quand le chiffre binaire de k vaut 1."""
    total = None
    while k:
        if k & 1:
            total = add(total, point)
        point = add(point, point)
        k >>= 1
    return total


def _der(signature: bytes):
    """Une signature ES256 arrive en deux nombres, r et s, écrits l'un après l'autre (format DER)."""
    if len(signature) < 8 or signature[0] != 0x30 or signature[1] != len(signature) - 2:
        raise ValueError("der")
    numbers, at = [], 2
    for _ in range(2):
        size = signature[at + 1]
        if signature[at] != 0x02 or not 1 <= size <= 33 or at + 2 + size > len(signature):
            raise ValueError("der")
        numbers.append(int.from_bytes(signature[at + 2:at + 2 + size], "big"))
        at += 2 + size
    if at != len(signature):
        raise ValueError("der")
    return numbers


def es256(x: int, y: int, message: bytes, signature: bytes) -> bool:
    """ECDSA sur P-256 avec SHA-256 (FIPS 186, « ES256 »)."""
    try:
        r, s = _der(signature)
    except (ValueError, IndexError):
        return False
    if not (0 < r < _N and 0 < s < _N and on_curve(x, y)):
        return False
    digest = int.from_bytes(hashlib.sha256(message).digest(), "big")
    inverse = pow(s, -1, _N)
    point = add(times(digest * inverse % _N, _G), times(r * inverse % _N, (x, y)))
    return point is not None and point[0] % _N == r


_SHA256 = bytes.fromhex("3031300d060960864801650304020105000420")      # « ce qui suit est un SHA-256 »


def rs256(n: int, e: int, message: bytes, signature: bytes) -> bool:
    """RSA, remplissage PKCS#1 v1.5, avec SHA-256 (RFC 8017, « RS256 »)."""
    size = (n.bit_length() + 7) // 8
    number = int.from_bytes(signature, "big")
    if not 256 <= size <= 1024 or len(signature) != size or number >= n or e < 3 or e % 2 == 0:
        return False
    digest = hashlib.sha256(message).digest()
    expected = b"\x00\x01" + b"\xff" * (size - 3 - len(_SHA256) - len(digest)) + b"\x00" + _SHA256 + digest
    return hmac.compare_digest(pow(number, e, n).to_bytes(size, "big"), expected)


def verify(key: dict, message: bytes, signature: bytes) -> bool:
    if key.get("alg") == ES256:
        return es256(int(key["x"], 16), int(key["y"], 16), message, signature)
    if key.get("alg") == RS256:
        return rs256(int(key["n"], 16), int(key["e"], 16), message, signature)
    return False


def public_key(cose: dict) -> dict:
    """La clé publique envoyée par l'appareil (format COSE), telle qu'on la garde : des nombres en hexadécimal."""
    if cose.get(1) == 2 and cose.get(3) == ES256 and cose.get(-1) == 1:
        x, y = cose.get(-2), cose.get(-3)
        if isinstance(x, bytes) and isinstance(y, bytes) and len(x) == len(y) == 32 \
                and on_curve(int.from_bytes(x, "big"), int.from_bytes(y, "big")):
            return {"alg": ES256, "x": x.hex(), "y": y.hex()}
    if cose.get(1) == 3 and cose.get(3) == RS256:
        n, e = cose.get(-1), cose.get(-2)
        if isinstance(n, bytes) and isinstance(e, bytes) and 256 <= len(n.lstrip(b"\x00")) <= 1024 \
                and 1 <= len(e) <= 4:
            return {"alg": RS256, "n": n.hex(), "e": e.hex()}
    raise ValueError("clé")


# ------------------------------------------------------------------ les défis

def _challenge(db, ip: str, kind: str, **more) -> str:
    if not hit(db, "ask|" + ip, MAX_ASKS_PER_IP, 600):
        raise ApiError(429, "too_many", "Trop d'essais. Réessayez dans 10 minutes.")
    challenge = b64(secrets.token_bytes(32))
    db.challenges.insert_one(dict(more, _id=challenge, kind=kind,
                                  expires_at=now() + datetime.timedelta(seconds=CHALLENGE_SECONDS)))
    return challenge


def _answer(db, credential, kind: str):
    """Ce que le navigateur dit avoir signé : le bon geste, sur le bon site, pour un défi tiré par nous il
    y a moins de cinq minutes. Un défi ne sert qu'une fois. Rend (le texte signé, le défi retrouvé)."""
    if not isinstance(credential, dict):
        raise ValueError("réponse")
    raw = unb64(credential.get("clientDataJSON"))
    client = json.loads(raw.decode("utf-8"))
    if not isinstance(client, dict) or client.get("type") != "webauthn." + ("create" if kind == "new" else "get") \
            or client.get("origin") not in origins() or not isinstance(client.get("challenge"), str):
        raise ValueError("réponse")
    asked = db.challenges.find_one_and_delete({"_id": client["challenge"], "kind": kind,
                                               "expires_at": {"$gt": now()}})
    if asked is None:
        raise ApiError(400, "key_expired", "Trop de temps a passé. Recommencez.")
    return raw, asked


def _device(data: bytes) -> int:
    """Le début de ce que l'appareil signe : le site (son empreinte SHA-256), puis des drapeaux.
    On exige le site d'Opidia et le premier drapeau : une personne était là."""
    if len(data) < 37 or not hmac.compare_digest(data[:32], hashlib.sha256(rp_id().encode("ascii")).digest()) \
            or not data[32] & 0x01:
        raise ValueError("appareil")
    return data[32]


# ------------------------------------------------------------ créer, entrer

def start_new(db, ip: str) -> dict:
    """Ce qu'il faut au navigateur pour fabriquer une clé. Le pseudonyme est tiré maintenant : c'est le nom
    que l'appareil affichera à côté de la clé. L'identifiant « user.id » est tiré au hasard et n'est pas gardé."""
    pseudo = accounts.free_pseudo(db)
    challenge = _challenge(db, ip, "new", pseudo=pseudo)
    return {"publicKey": {
        "challenge": challenge, "rp": {"name": "Opidia", "id": rp_id()},
        "user": {"id": b64(secrets.token_bytes(16)), "name": pseudo, "displayName": pseudo},
        "pubKeyCredParams": [{"type": "public-key", "alg": ES256}, {"type": "public-key", "alg": RS256}],
        "authenticatorSelection": {"residentKey": "required", "requireResidentKey": True,
                                   "userVerification": "preferred"},
        "attestation": "none", "timeout": TIMEOUT_MS}}


def create(db, credential, ip: str) -> dict:
    """Crée le compte : la clé publique est lue dans la réponse de l'appareil et gardée avec le compte."""
    try:
        _, asked = _answer(db, credential, "new")
        statement, _ = cbor(unb64(credential.get("attestationObject")))
        data = statement["authData"]
        size = int.from_bytes(data[53:55], "big")
        if not _device(data) & 0x40 or not 16 <= size <= 1023 or len(data) < 55 + size:
            raise ValueError("appareil")
        cose, _ = cbor(data, 55 + size)
        key = dict(public_key(cose), id=b64(data[55:55 + size]))
    except ApiError:
        raise
    except (ValueError, IndexError, KeyError, TypeError, AttributeError):
        raise _refused()
    try:
        return accounts.new(db, {"key": key}, ip, asked.get("pseudo"))
    except DuplicateKeyError:
        raise ApiError(409, "key_taken", "Cette clé d'accès a déjà un compte.")


def start_in(db, ip: str) -> dict:
    """Pour entrer : un défi, et rien d'autre. L'appareil propose lui-même les clés qu'il garde pour Opidia."""
    return {"publicKey": {"challenge": _challenge(db, ip, "in"), "rpId": rp_id(),
                          "userVerification": "preferred", "timeout": TIMEOUT_MS}}


def login(db, credential, ip: str) -> dict:
    accounts.check_fails(db, ip)
    try:
        raw, _ = _answer(db, credential, "in")
        data = unb64(credential.get("authenticatorData"))
        signature = unb64(credential.get("signature"))
        _device(data)
        key_id = credential.get("id")
        if not isinstance(key_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{16,1400}", key_id):
            raise ValueError("clé")
    except ApiError:
        raise
    except (ValueError, IndexError, KeyError, TypeError, AttributeError):
        raise _refused()
    account = db.accounts.find_one({"key.id": key_id})
    if account is None:
        accounts.failed(db, ip)
        raise ApiError(404, "key_unknown", "Aucun compte ne correspond à cette clé d'accès.")
    if not verify(account["key"], data + hashlib.sha256(raw).digest(), signature):
        accounts.failed(db, ip)
        raise _refused()
    return account
