"""Entrée pour AWS Lambda de la Une des communautés : une fonction à part, avec sa propre adresse et sa propre base.

Gestionnaire à indiquer dans Lambda : server.aws_communautes.handler
Le paquet est le même que celui de l'API ; ce fichier n'importe rien de ce qui connaît les comptes (un essai le vérifie).

Cinq variables, toutes obligatoires. S'il en manque une, le service ne répond à rien et dit laquelle :
  MONGODB_URI             un accès à la base des communautés, et à elle seule
  OPIDIA_COMMUNAUTES_DB   le nom de cette base ; jamais celle des comptes
  OPIDIA_SECRET           une valeur tirée au hasard, propre à ce service : elle brouille les adresses de connexion dans les limites
  OPIDIA_ORIGIN           la valeur que CloudFront ajoute à chaque appel (l'en-tête « x-opidia-origin »), propre à ce service
  OPIDIA_SITE             l'adresse d'Opidia, où l'on se connecte

L'adresse d'une demande contient le groupe : elle ne doit être écrite dans aucun journal. Ce fichier n'écrit rien. Les journaux d'accès de
CloudFront et du pare-feu se règlent dans AWS, pas ici.
"""
from __future__ import annotations

import base64
import hmac
import json
import os

from . import communautes
from .db import DB_NAME

NEEDED = ("MONGODB_URI", "OPIDIA_COMMUNAUTES_DB", "OPIDIA_SECRET", "OPIDIA_ORIGIN", "OPIDIA_SITE")
STATUS = {400: 422, 403: 409, 404: 410}         # comme dans aws.py : CloudFront peut remplacer les réponses 400, 403 et 404 par une page
READ = ("cookie", "x-opidia-local")             # les seuls en-têtes transmis au service


def _refuse(status: int, error: str, message: str) -> dict:
    return {"statusCode": status, "isBase64Encoded": False, "headers": dict(communautes.HEADERS),
            "body": json.dumps({"error": error, "message": message}, ensure_ascii=False)}


def _setup() -> str:
    """Le réglage qui empêche d'ouvrir, ou rien."""
    for name in NEEDED:
        if not (os.environ.get(name) or "").strip():
            return "Réglage manquant sur le serveur : %s." % name
    if communautes.BASE == DB_NAME:
        return "La base des communautés doit être à part de celle des comptes : OPIDIA_COMMUNAUTES_DB."
    return ""


def handler(event, context):
    wrong = _setup()
    if wrong:
        return _refuse(503, "setup", wrong)
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    if not hmac.compare_digest((headers.get("x-opidia-origin") or "").encode(), os.environ["OPIDIA_ORIGIN"].strip().encode()):
        return _refuse(STATUS[403], "origin", "Passez par l'adresse des communautés.")
    if event.get("cookies"):
        headers["cookie"] = "; ".join(event["cookies"])
    http, body = event["requestContext"]["http"], event.get("body") or ""
    forwarded = [ip.strip() for ip in (headers.get("x-forwarded-for") or "").split(",") if ip.strip()]
    status, out, payload = communautes.handle(communautes.Request(
        http["method"], event.get("rawPath") or "/", "", {k: headers[k] for k in READ if k in headers},
        base64.b64decode(body) if event.get("isBase64Encoded") else body.encode("utf-8"),
        forwarded[-1] if forwarded else http.get("sourceIp") or ""))         # la dernière : AWS l'écrit lui-même (voir _visitor_ip, dans aws.py)
    return {"statusCode": STATUS.get(status, status), "body": payload.decode("utf-8"), "isBase64Encoded": False,
            "headers": {k: v for k, v in out if k != "Set-Cookie"}, "cookies": [v for k, v in out if k == "Set-Cookie"]}
