"""La Une des communautés : un service à part, qui ne connaît aucun compte.

Une personne crée la Une d'un groupe, envoie une invitation, et chacun propose des articles et les range avec ▲ et ▼.

Ce service a sa propre adresse, sa propre base et ses propres accès. Il ne lit jamais la base d'Opidia, ne reçoit jamais le cookie du compte,
et n'importe aucun des fichiers qui le connaissent (un essai le vérifie). Une copie des deux bases ne dit donc pas quel compte est dans quel groupe.

L'accès : en rejoignant un groupe, le navigateur reçoit une autorisation tirée au hasard, qui ne vaut que pour ce groupe. Dans un même groupe, le
service reconnaît donc deux gestes faits avec le même accès : il le faut pour changer d'avis, pour ne pas soutenir sa propre proposition et pour
tout effacer en partant. D'un groupe à l'autre, rien ne se ressemble.
  - le cookie « a-… » ne part qu'avec les demandes de ce groupe (Path) et aucun programme de la page ne peut le lire (HttpOnly) ;
  - l'en-tête X-Opidia-Local dit pour qui le navigateur est ouvert : une valeur calculée dans le navigateur, différente dans chaque groupe. Sans elle,
    le cookie ne vaut rien : sur un ordinateur partagé, la personne suivante n'ouvre pas les groupes de la précédente.

LIMITE CONNUE. Le service vérifie l'invitation, pas l'inscription à Opidia : c'est la page qui demande de se connecter avant de participer. Une
personne qui a l'invitation peut donc avoir deux accès, par exemple avec deux appareils. On compte des accès, pas des personnes vérifiées.

Ce qui est gardé, et jusqu'à quand :
  groupes      le nom, l'article d'accueil ; effacé après IDLE jours sans visite
  acces        un accès à un groupe : l'empreinte de son secret, et s'il gère le groupe ; effacé après IDLE jours sans visite
  invitations  l'empreinte du secret, jamais le secret ; INVITE jours
  articles     l'adresse, le titre et le journal, l'heure sans les minutes, l'accès qui l'a proposé ; KEEP jours
  reactions    ▲ ou ▼ d'un accès sur un article, au quart d'heure près ; HOURS heures
  apercus      le titre donné par le journal, sans le groupe ; une heure
  signalements ce que lit l'équipe (tools/communautes.py) ; KEEP jours
  bloques, limits : les adresses retirées par l'équipe, et les compteurs contre les abus (deux heures)
"""
from __future__ import annotations

import datetime
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import traceback
from http.cookies import CookieError, SimpleCookie
from urllib.parse import urlsplit, urlunsplit

from pymongo.errors import DuplicateKeyError, PyMongoError

from . import medias, press, une
from .db import DB_NAME, ApiError, clean_text, database, hit, now

BASE = os.environ.get("OPIDIA_COMMUNAUTES_DB") or DB_NAME + "_communautes"
SITE = "OPIDIA_SITE"                    # l'adresse d'Opidia, pour « Tout Opidia » et pour se connecter
MAX_BODY = 8 * 1024
MAX_NAME = 60
KEEP, IDLE, INVITE = 30, 30, 7          # jours : un article, un accès sans visite, une invitation
HOURS = une.HOURS                       # les ▲ et les ▼ comptent pendant trois jours, puis sont effacés
WINDOW = datetime.timedelta(hours=HOURS)
ENOUGH = une.ENOUGH                     # accès différents avant de classer un article
STEP = 15                               # minutes : l'ordre est refait à heure fixe, pour qu'on ne voie pas l'effet d'une réaction à l'instant où elle est donnée
SHOWN = 100                             # articles montrés, au plus
ID = r"[0-9a-f]{24}"
HEADERS = (("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
           ("Referrer-Policy", "no-referrer"), ("Strict-Transport-Security", "max-age=31536000"))


class Request:
    """Une demande. Seuls le cookie et l'en-tête du groupe sont lus : le reste des en-têtes n'est pas gardé."""

    def __init__(self, method: str, path: str, query: str = "", headers=None, body: bytes = b"", ip: str = ""):
        headers = {k.lower(): v for k, v in (headers or {}).items()}
        self.method, self.path, self.ip, self.raw = method, path, ip or "?", body
        self.lock, self.cookies, self.sent = headers.get("x-opidia-local") or "", headers.get("cookie") or "", None
        self.db = None

    def json(self) -> dict:
        if len(self.raw) > MAX_BODY:
            raise ApiError(413, "too_big", "Demande trop longue.")
        try:
            found = json.loads(self.raw or b"{}")
        except ValueError:
            found = None
        if not isinstance(found, dict):
            raise ApiError(400, "request", "Demande illisible.")
        return found


# ------------------------------------------------------------------ outils

def _print(text) -> str:
    """L'empreinte d'un secret : la base ne garde qu'elle."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest() if isinstance(text, str) and 20 <= len(text) <= 100 else ""


def _in(days: int) -> datetime.datetime:
    """Dans `days` jours au plus, à minuit : la base ne garde pas l'heure d'une visite."""
    return now().replace(hour=0, minute=0, second=0, microsecond=0) + datetime.timedelta(days=days)


def _calm(r: Request, what: str, most: int) -> None:
    """Une limite par adresse de connexion, sur une heure. L'adresse est brouillée avec le jour, et le groupe n'y est pas."""
    who = hmac.new((os.environ.get("OPIDIA_SECRET") or "essai").encode(), ("%s|%s" % (now().date(), r.ip)).encode(), hashlib.sha256).hexdigest()[:20]
    if not hit(r.db, what + "|" + who, most, 3600):
        raise ApiError(429, "too_many", "Beaucoup de demandes. Réessayez plus tard.")


def prepare(db) -> None:
    db.groupes.create_index("until", expireAfterSeconds=3 * 86400)          # d'abord le ménage (_sweep), puis, s'il n'a pas eu lieu, la base elle-même
    db.acces.create_index("until", expireAfterSeconds=3 * 86400)
    db.acces.create_index("group")
    db.acces.create_index("leaving", sparse=True)
    db.acces.create_index("key", unique=True)
    db.invitations.create_index("until", expireAfterSeconds=0)
    db.invitations.create_index("group")
    db.articles.create_index("until", expireAfterSeconds=0)
    db.articles.create_index([("group", 1), ("key", 1)], unique=True)
    db.reactions.create_index("until", expireAfterSeconds=0)
    db.reactions.create_index([("article", 1), ("access", 1)], unique=True)
    db.reactions.create_index("group")
    db.reactions.create_index("access")
    db.signalements.create_index("until", expireAfterSeconds=0)
    db.signalements.create_index([("article", 1), ("access", 1)], unique=True, partialFilterExpression={"access": {"$exists": True}})
    db.apercus.create_index("until", expireAfterSeconds=0)
    db.limits.create_index("expires_at", expireAfterSeconds=0)


# ------------------------------------------------------------------ l'accès

def _cookie_name(lock: str) -> str:
    """Un cookie par personne et par groupe : deux personnes sur le même ordinateur ne s'effacent pas l'une l'autre."""
    return "a-" + _print(lock)[:16]


def _set_cookie(r: Request, group: str, secret: str) -> None:
    safe = "" if os.environ.get("OPIDIA_INSECURE_COOKIE") else "; Secure"
    r.sent = "%s=%s; Path=/api/g/%s; Max-Age=%d; HttpOnly; SameSite=Strict%s" % (
        _cookie_name(r.lock), secret, group, IDLE * 86400 if secret else 0, safe)


def _access(r: Request, group: str):
    """L'accès présenté pour ce groupe, ou None. Il faut le cookie et la valeur locale qui vont ensemble."""
    try:
        found = SimpleCookie(r.cookies).get(_cookie_name(r.lock)) if _print(r.lock) else None
    except CookieError:
        found = None
    key = _print(found.value) if found else ""
    access = r.db.acces.find_one({"key": key, "group": group, "lock": _print(r.lock), "leaving": None, "until": {"$gt": now()}}) if key else None
    if access and access["until"] < _in(IDLE):          # une visite prolonge l'accès et le groupe : une écriture par jour, pas une par clic
        r.db.acces.update_one({"_id": access["_id"]}, {"$set": {"until": _in(IDLE)}})
        r.db.groupes.update_one({"_id": group}, {"$set": {"until": _in(IDLE)}})
        _set_cookie(r, group, found.value)
    return access


def _member(r: Request, group: str) -> dict:
    access = _access(r, group)
    if access is None:
        raise ApiError(403, "no_access", "Ouvrez une invitation pour entrer dans cette communauté.")
    return access


def _manager(r: Request, group: str) -> dict:
    access = _member(r, group)
    if not access["manage"]:
        raise ApiError(403, "not_manager", "Seule la personne qui gère la communauté peut faire cela.")
    return access


def _admit(r: Request, group: str, manage: bool) -> str:
    """Un nouvel accès, propre à ce groupe. Rien, ici, ne vient du compte. C'est la seule porte d'entrée : une preuve anonyme d'inscription
    se vérifierait ici."""
    if not _print(r.lock):
        raise ApiError(400, "request", "Demande incomplète.")
    secret, access = secrets.token_urlsafe(32), secrets.token_hex(12)
    r.db.acces.insert_one({"_id": access, "group": group, "key": _print(secret), "lock": _print(r.lock), "manage": manage, "until": _in(IDLE)})
    _set_cookie(r, group, secret)
    return access


def _invited(r: Request, secret, group: str = "") -> dict:
    """Le groupe où mène une invitation encore valable."""
    found = r.db.invitations.find_one({"_id": _print(secret), "kind": "entrer", "until": {"$gt": now()}}) if _print(secret) else None
    there = r.db.groupes.find_one({"_id": found["group"]}) if found and found["group"] == (group or found["group"]) else None
    if there is None:
        raise ApiError(404, "invite", "Cette invitation n'est plus valable.")
    return there


def _invite(db, group: str, kind: str = "entrer") -> str:
    secret = secrets.token_urlsafe(24)
    db.invitations.insert_one({"_id": _print(secret), "group": group, "kind": kind, "until": _in(INVITE)})
    return secret


# ------------------------------------------------------------------ les articles

def _address(value) -> str:
    """L'adresse publique d'un article, et rien d'autre : ce qui suit « ? » peut désigner la personne qui partage, ou ouvrir un article réservé."""
    parts = urlsplit(press.clean_url(value))
    url = urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    if not medias.listed(press.source(url)):
        raise ApiError(400, "not_listed", "Ce site n'est pas dans la liste des médias d'Opidia.")
    if not medias.article(url):
        raise ApiError(400, "not_article", "Cette adresse mène à un accueil ou à une rubrique, pas à un article.")
    return url


def _read(r: Request, url: str) -> dict:
    """Le titre que donne le journal. S'il ne le donne pas : les mots de son adresse. Personne n'écrit de titre ici."""
    if r.db.bloques.find_one({"_id": press.key(url)}):
        raise ApiError(409, "link_hidden", "Cet article a été retiré.")
    known = r.db.apercus.find_one({"_id": press.key(url)})
    found = known or press.look(url) or {}
    if found.get("missing"):
        raise ApiError(400, "link_missing", "Le journal répond que cette page n'existe pas.")
    title = found.get("title") or press.guess_title(url)
    if found.get("title") and not known:
        r.db.apercus.replace_one({"_id": press.key(url)}, {"title": title, "until": now() + datetime.timedelta(hours=1)}, upsert=True)
    if not title:
        raise ApiError(400, "no_title", "Le journal ne donne pas le titre de cet article.")
    return {"key": press.key(url), "url": url, "title": title, "source": press.source(url)}


def _add(db, group: str, access: str, article: dict) -> tuple:
    """(article, nouveau ?). Déjà proposé dans ce groupe : le premier reste à sa place, avec sa date et ses réactions."""
    hour = now().replace(minute=0, second=0, microsecond=0)           # l'heure, puis le rang dans l'heure : l'ordre, sans l'instant exact
    at = hour + datetime.timedelta(seconds=min(db.articles.count_documents({"group": group, "at": {"$gte": hour}}), 3599))
    item = dict(article, _id=secrets.token_hex(12), group=group, by=access, at=at, until=_in(KEEP))
    try:
        db.articles.insert_one(item)
    except DuplicateKeyError:
        return db.articles.find_one({"group": group, "key": article["key"]}) or item, False
    return item, True


def _view(item: dict, **more) -> dict:
    """Ce qu'on voit d'un article : ni qui l'a proposé, ni l'heure."""
    return dict({"id": item["_id"], "url": item["url"], "title": item["title"], "source": item["source"],
                 "day": (item["at"] + datetime.timedelta(hours=1)).date().isoformat()}, **more)          # le jour à Paris et à Rabat, à une heure près


def _counted() -> datetime.datetime:
    """Les réactions données avant ce moment comptent dans l'ordre ; les suivantes attendent le prochain quart d'heure."""
    moment = now()
    return moment.replace(minute=moment.minute - moment.minute % STEP, second=0, microsecond=0)


def _une(db, group: str, access=None) -> list:
    """La Une du groupe : les articles classés, puis les autres, du plus récent au plus ancien.

    Le calcul est celui de la Une générale (une.py) : ENOUGH accès différents en HOURS heures, plus de ▲ que de ▼, et le même score. En dessous,
    aucun rang, et rien ne dit combien il en manque. Aucun nombre n'est envoyé : dans un petit groupe, il ferait deviner qui a réagi."""
    items = list(db.articles.find({"group": group, "until": {"$gt": now()}}).sort("at", -1).limit(SHOWN))
    counts, mine, last = {}, {}, _counted() + WINDOW
    for x in db.reactions.find({"group": group, "until": {"$gt": now()}}):
        if x["until"] <= last:
            counts.setdefault(x["article"], []).append(x["value"])
        if access and x["access"] == access["_id"]:
            mine[x["article"]] = x["value"]
    seen = {q: une.score(v.count(1), v.count(-1)) for q, v in counts.items() if len(v) >= ENOUGH and sum(v) > 0}
    ranked = sorted((x for x in items if x["_id"] in seen), key=lambda x: (-seen[x["_id"]], -x["at"].timestamp()))
    kept, also = une.gather(ranked + [x for x in items if x["_id"] not in seen])
    ranks = {x["_id"]: i + 1 for i, x in enumerate([x for x in kept if x["_id"] in seen])}

    def show(x: dict) -> dict:
        return _view(x, my=mine.get(x["_id"], 0), own=bool(access and x["by"] == access["_id"]))
    return [dict(show(x), rank=ranks.get(x["_id"]), also=[show(o) for o in also.get(x["_id"], [])]) for x in kept]


def _of(db, group: str, article: str) -> dict:
    found = db.articles.find_one({"_id": article, "group": group, "until": {"$gt": now()}})
    if found is None:
        raise ApiError(404, "gone", "Cet article n'est plus dans la communauté.")
    return found


def _held(db, items: list, access: str) -> set:
    """Parmi ces articles, ceux qu'une autre personne soutient en ce moment."""
    return set(db.reactions.distinct("article", {"article": {"$in": [x["_id"] for x in items]}, "value": 1, "until": {"$gt": now()}, "access": {"$ne": access}}))


def _withdraw(db, items: list, access: str) -> set:
    """Retire des propositions. Si une autre personne soutient l'article en ce moment, le lien vers le journal reste, sans rien qui mène à qui
    l'a proposé. Rend ceux qui restent."""
    held = _held(db, items, access)
    gone = [x["_id"] for x in items if x["_id"] not in held]
    db.articles.update_many({"_id": {"$in": list(held)}}, {"$set": {"by": None}})
    db.reactions.delete_many({"article": {"$in": gone}})
    db.signalements.delete_many({"article": {"$in": gone}})
    db.articles.delete_many({"_id": {"$in": gone}})
    return held


# ------------------------------------------------------------------ partir

def _close(db, group: str) -> None:
    """Efface un groupe et tout ce qu'il contient. Les accès en dernier : tant qu'il en reste un, le ménage recommence."""
    for name in ("invitations", "reactions", "signalements", "articles"):
        db[name].delete_many({"group": group})
    db.groupes.delete_one({"_id": group})
    db.acces.delete_many({"group": group})


def _depart(db, access: dict) -> None:
    """Efface un accès et ce qu'il a laissé. Chaque étape peut être refaite : arrêté au milieu, le ménage suivant reprend (_sweep)."""
    who, group = access["_id"], access["group"]
    db.acces.update_one({"_id": who}, {"$set": {"leaving": True}})                      # plus aucun geste avec cet accès
    if not db.acces.find_one({"group": group, "leaving": None, "until": {"$gt": now()}}):
        _close(db, group)
        return
    db.reactions.delete_many({"access": who})
    _withdraw(db, list(db.articles.find({"group": group, "by": who})), who)
    db.signalements.update_many({"access": who}, {"$unset": {"access": ""}})            # l'équipe garde le signalement, pas qui l'a envoyé
    db.limits.delete_many({"_id": {"$regex": r"^(proposer|reagir)\|%s\|" % who}})
    if access["manage"]:                                                                # sans personne pour gérer : plus de nouvelles entrées
        db.invitations.delete_many({"group": group})
    db.acces.delete_one({"_id": who})


def _sweep(db) -> None:
    """Les accès sans visite depuis IDLE jours, et les départs restés au milieu : le même ménage que pour un départ."""
    for access in list(db.acces.find({"$or": [{"until": {"$lte": now()}}, {"leaving": True}]}).limit(20)):
        _depart(db, access)


# ------------------------------------------------------------------ les demandes

def site(r):
    return {"site": (os.environ.get(SITE) or "").rstrip("/")}


def open_invite(r):
    """Une invitation ouverte, sans compte : le nom du groupe et l'article d'accueil. Rien n'est enregistré. all : toute la Une, si on la demande."""
    _calm(r, "ouvrir", 300)
    asked = r.json()
    group = _invited(r, asked.get("invite"))
    first = r.db.articles.find_one({"_id": group["first"], "group": group["_id"], "until": {"$gt": now()}}) if group["first"] else None
    return dict({"id": group["_id"], "name": group["name"], "first": _view(first) if first else None},
                **({"items": _une(r.db, group["_id"])} if asked.get("all") is True else {}))


def look(r):
    """L'article derrière une adresse collée, avant de créer ou de proposer."""
    _calm(r, "apercu", 60)
    found = _read(r, _address(r.json().get("url")))
    return {"url": found["url"], "title": found["title"], "source": found["source"]}


def create(r, group):
    """Une communauté, avec son premier article. L'identifiant est tiré par le navigateur : une demande répétée ne crée pas deux groupes."""
    asked = r.json()
    if r.db.groupes.find_one({"_id": group}, {"_id": 1}):
        _member(r, group)
        return {"id": group, "invite": _invite(r.db, group)}
    name = clean_text(asked.get("name"), MAX_NAME, "name").replace("\n", " ")
    _calm(r, "creer", 10)
    article = _read(r, _address(asked.get("url")))
    try:
        r.db.groupes.insert_one({"_id": group, "name": name, "first": None, "until": _in(IDLE)})
    except DuplicateKeyError:
        raise ApiError(409, "request", "Cette communauté existe déjà.")
    try:
        by = _admit(r, group, True)
        first, _ = _add(r.db, group, by, article)
        r.db.groupes.update_one({"_id": group}, {"$set": {"first": first["_id"]}})
        return {"id": group, "invite": _invite(r.db, group)}
    except Exception:           # une étape a manqué : rien ne reste
        _close(r.db, group)
        r.sent = None
        raise


def enter(r, group):
    """Rejoindre, avec une invitation. Déjà entré avec cet accès : rien de plus."""
    there = _invited(r, r.json().get("invite"), group)
    if _access(r, group) is None:
        _calm(r, "entrer", 60)
        _admit(r, group, False)
        r.db.groupes.update_one({"_id": group}, {"$set": {"until": _in(IDLE)}})
    return {"id": group, "name": there["name"]}


def show(r, group):
    _sweep(r.db)
    access = _member(r, group)
    there = r.db.groupes.find_one({"_id": group})
    if there is None:
        raise ApiError(403, "no_access", "Cette communauté n'existe plus.")
    items = _une(r.db, group, access)
    out = {"id": group, "name": there["name"], "manage": access["manage"], "items": items}
    if access["manage"]:
        first = r.db.articles.find_one({"_id": there["first"]}, {"_id": 1}) if there["first"] else None
        out.update(first=first and first["_id"], invites=r.db.invitations.count_documents({"group": group, "kind": "entrer", "until": {"$gt": now()}}))
    return out


def add(r, group):
    access = _member(r, group)
    if not hit(r.db, "proposer|" + access["_id"], 40, 3600):
        raise ApiError(429, "too_many", "Beaucoup de propositions. Réessayez plus tard.")
    url = _address(r.json().get("url"))
    known = r.db.articles.find_one({"group": group, "key": press.key(url), "until": {"$gt": now()}})
    item, new = (known, False) if known else _add(r.db, group, access["_id"], _read(r, url))
    return {"id": item["_id"], "title": item["title"], "new": new}


def react(r, group, article):
    """▲ (1), ▼ (-1), ou rien (0). Changer d'avis remplace ; répéter le même choix ne prolonge pas son délai."""
    access, value = _member(r, group), r.json().get("value")
    if isinstance(value, bool) or value not in (1, 0, -1):
        raise ApiError(400, "value", "Valeur inconnue.")
    item = _of(r.db, group, article)
    if item["by"] == access["_id"]:
        raise ApiError(403, "own_item", "On ne pousse pas ce qu'on a proposé soi-même.")
    if not hit(r.db, "reagir|" + access["_id"], 300, 3600):
        raise ApiError(429, "too_many", "Beaucoup de réactions. Réessayez plus tard.")
    mine = {"article": article, "access": access["_id"]}
    if not value:
        r.db.reactions.delete_one(mine)
    elif not r.db.reactions.find_one(dict(mine, value=value, until={"$gt": now()})):
        until = _counted() + datetime.timedelta(minutes=STEP) + WINDOW          # à partir du prochain quart d'heure : l'instant exact n'est pas gardé
        for _ in range(2):          # deux clics au même instant : le second remplace le premier
            try:
                r.db.reactions.update_one(mine, {"$set": {"group": group, "value": value, "until": until},
                                                 "$setOnInsert": {"_id": secrets.token_hex(12)}}, upsert=True)          # un numéro de MongoDB contiendrait l'heure
                break
            except DuplicateKeyError:
                pass
    return {"my": value}


def take_back(r, group, article):
    access, item = _member(r, group), _of(r.db, group, article)
    if item["by"] != access["_id"]:
        raise ApiError(403, "not_yours", "Cet article a été proposé par une autre personne.")
    return {"removed": not _withdraw(r.db, [item], access["_id"])}


def report(r, group, article=None):
    """Un signalement pour l'équipe d'Opidia, une fois par accès. Il ne masque rien et ne dit pas aux autres membres qui l'a envoyé.
    `remove` : la personne qui a proposé un article demande son retrait, parce qu'il est sensible et que d'autres le soutiennent."""
    access, remove = _member(r, group), r.json().get("remove") is True
    if article:
        _of(r.db, group, article)
    try:
        r.db.signalements.insert_one({"_id": secrets.token_hex(12), "group": group, "article": article or group, "access": access["_id"],
                                      "remove": remove, "until": _in(KEEP)})
    except DuplicateKeyError:
        pass
    return {"ok": True}


def invite(r, group):
    """Une invitation de plus. `renew` : les précédentes ne valent plus rien. Les personnes déjà entrées gardent leur accès."""
    _manager(r, group)
    if r.json().get("renew") is True:
        r.db.invitations.delete_many({"group": group, "kind": "entrer"})
    if r.db.invitations.count_documents({"group": group}) >= 50:
        raise ApiError(429, "too_many", "Beaucoup d'invitations. Annulez les précédentes.")
    return {"invite": _invite(r.db, group), "days": INVITE}


def revoke(r, group):
    _manager(r, group)
    r.db.invitations.delete_many({"group": group})
    return {"ok": True}


def set_first(r, group):
    """L'article que voient les personnes invitées. Aucun autre ne prend sa place tout seul."""
    _manager(r, group)
    article = _of(r.db, group, str(r.json().get("article") or ""))
    r.db.groupes.update_one({"_id": group}, {"$set": {"first": article["_id"]}})
    return {"first": article["_id"]}


def hand_over(r, group):
    """Un lien à usage unique pour confier la gestion. Il ne dit pas qui sont les membres."""
    _manager(r, group)
    r.db.invitations.delete_many({"group": group, "kind": "gerer"})
    return {"code": _invite(r.db, group, "gerer"), "days": INVITE}


def take_over(r, group):
    access = _member(r, group)
    code = _print(r.json().get("code"))
    if not code or not r.db.invitations.find_one_and_delete({"_id": code, "group": group, "kind": "gerer", "until": {"$gt": now()}}):
        raise ApiError(404, "invite", "Ce lien n'est plus valable.")
    r.db.acces.update_one({"_id": access["_id"]}, {"$set": {"manage": True}})
    r.db.acces.update_many({"group": group, "_id": {"$ne": access["_id"]}}, {"$set": {"manage": False}})
    return {"manage": True}


def before_leaving(r, group):
    """Ce que deviendront ses propositions, avant de confirmer le départ."""
    access = _member(r, group)
    mine = list(r.db.articles.find({"group": group, "by": access["_id"], "until": {"$gt": now()}}))
    held = _held(r.db, mine, access["_id"])
    others = r.db.acces.find_one({"group": group, "_id": {"$ne": access["_id"]}, "leaving": None, "until": {"$gt": now()}}, {"_id": 1})
    return {"removed": len(mine) - len(held), "kept": [{"id": x["_id"], "title": x["title"]} for x in mine if x["_id"] in held],
            "manage": access["manage"], "last": others is None}


def leave(r, group):
    _depart(r.db, _member(r, group))
    _set_cookie(r, group, "")
    return {"ok": True}


def forget(r, group):
    """Oublier sur cet appareil : seul le cookie s'en va. L'accès et ses contributions suivent leur durée normale."""
    if _print(r.lock):
        _set_cookie(r, group, "")
    return {"ok": True}


G = r"/api/g/(" + ID + r")"
ROUTES = tuple((method, re.compile(pattern), function) for method, pattern, function in (
    ("GET", r"/api/site", site),
    ("POST", r"/api/ouvrir", open_invite),
    ("POST", r"/api/apercu", look),
    ("PUT", G, create),
    ("GET", G, show),
    ("DELETE", G, leave),
    ("POST", G + "/entrer", enter),
    ("POST", G + "/oublier", forget),
    ("GET", G + "/depart", before_leaving),
    ("POST", G + "/invitation", invite),
    ("DELETE", G + "/invitation", revoke),
    ("PUT", G + "/accueil", set_first),
    ("POST", G + "/confier", hand_over),
    ("POST", G + "/gerer", take_over),
    ("POST", G + "/signaler", report),
    ("POST", G + "/articles", add),
    ("PUT", G + "/articles/(" + ID + ")", react),
    ("DELETE", G + "/articles/(" + ID + ")", take_back),
    ("POST", G + "/articles/(" + ID + ")/signaler", report),
))
_ready = set()


def handle(r: Request):
    """Renvoie (statut, [(en-tête, valeur)], corps). Une erreur est écrite sans l'adresse demandée, sans le groupe et sans qui demande."""
    status, payload = 404, {"error": "address", "message": "Adresse inconnue."}
    try:
        for method, pattern, function in ROUTES:
            match = pattern.fullmatch(r.path)
            if match and method == r.method:
                r.db = r.db if r.db is not None else database(BASE)
                if r.db.name not in _ready:
                    prepare(r.db)
                    _ready.add(r.db.name)
                status, payload = 200, function(r, *match.groups())
                break
    except ApiError as error:
        status, payload = error.status, {"error": error.code, "message": error.message}
    except PyMongoError as error:
        print("communautes : base", type(error).__name__, file=sys.stderr)
        status, payload = 503, {"error": "database", "message": "Base de données injoignable."}
    except Exception:
        print("communautes :", sys.exc_info()[0].__name__, "".join(traceback.format_tb(sys.exc_info()[2])), file=sys.stderr)
        status, payload = 500, {"error": "server", "message": "Erreur interne du serveur."}
    headers = list(HEADERS) + ([("Set-Cookie", r.sent)] if r.sent else [])
    return status, headers, json.dumps(payload, ensure_ascii=False).encode("utf-8")
