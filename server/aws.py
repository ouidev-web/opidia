"""Entrée pour AWS Lambda (URL de fonction, ou API Gateway « HTTP API »).

Gestionnaire à indiquer dans Lambda : server.aws.handler
Variables : MONGODB_URI, OPIDIA_SECRET, OPIDIA_CONTACT (voir la notice).

OPIDIA_ORIGIN : une valeur tirée au hasard, que CloudFront ajoute à chaque appel de l'API (un en-tête
d'origine « x-opidia-origin »). Avec elle, l'API ne répond qu'aux appels passés par CloudFront : on ne
peut plus l'appeler directement en se faisant passer pour une autre adresse. (Le contrôle d'accès
d'origine d'AWS, l'autre moyen, demande au navigateur de signer chaque envoi : il ne convient pas ici.)
Au pilote, ce verrou est obligatoire : sans lui, l'API ne répond à rien et dit quel réglage manque.
"""
from __future__ import annotations

import base64
import hmac
import json
import os

from . import accounts
from .app import Request, handle

# CloudFront peut être réglé pour remplacer les réponses 400, 403 et 404 par la page
# d'erreur du site : la personne ne verrait plus le message de l'API. On répond donc avec
# des statuts que CloudFront laisse toujours passer. La page ne lit que le champ « error ».
STATUS = {400: 422, 403: 409, 404: 410}
ORIGIN = (os.environ.get("OPIDIA_ORIGIN") or "").strip()


def _visitor_ip(headers: dict, event: dict) -> str:
    """L'adresse du visiteur. Derrière CloudFront, celle de la connexion est celle de
    CloudFront. La vraie est la dernière que CloudFront a ajoutée à X-Forwarded-For :
    celles d'avant viennent du visiteur, qui peut y écrire ce qu'il veut.

    On ne lit pas l'en-tête « CloudFront-Viewer-Address » : avec la règle d'origine de la notice,
    CloudFront ne l'écrit pas, et un visiteur pourrait donc l'écrire lui-même pour changer d'adresse."""
    connection = event["requestContext"]["http"].get("sourceIp") or ""
    forwarded = [ip.strip() for ip in (headers.get("x-forwarded-for") or "").split(",")]
    return next((ip for ip in reversed(forwarded) if ip and ip != connection), connection)


def _refuse(status: int, error: str, message: str) -> dict:
    return {"statusCode": status, "isBase64Encoded": False, "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps({"error": error, "message": message}, ensure_ascii=False)}


def handler(event, context):
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    if not ORIGIN and accounts.PHASE != "test":
        # Le pilote est ouvert à tous : sans le verrou, on pourrait appeler l'API en direct et se faire
        # passer pour une autre adresse à chaque appel. Les limites par adresse ne tiendraient plus.
        return _refuse(503, "setup", "Réglage manquant sur le serveur : OPIDIA_ORIGIN (voir la notice).")
    if ORIGIN and not hmac.compare_digest((headers.get("x-opidia-origin") or "").encode(), ORIGIN.encode()):
        return _refuse(STATUS[403], "origin", "Passez par https://opidia.org.")
    if event.get("cookies"):
        headers["cookie"] = "; ".join(event["cookies"])
    body = event.get("body") or ""
    raw = base64.b64decode(body) if event.get("isBase64Encoded") else body.encode("utf-8")
    status, out, payload = handle(Request(
        event["requestContext"]["http"]["method"], event.get("rawPath") or "/",
        event.get("rawQueryString") or "", headers, raw, _visitor_ip(headers, event)))
    return {"statusCode": STATUS.get(status, status), "body": payload.decode("utf-8"), "isBase64Encoded": False,
            "headers": {k: v for k, v in out if k != "Set-Cookie"},
            "cookies": [v for k, v in out if k == "Set-Cookie"]}
