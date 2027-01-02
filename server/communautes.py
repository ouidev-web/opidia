"""La Une des communautés : un groupe choisit ensemble les articles qu'il lit.

Une personne crée la Une d'un groupe, envoie une invitation, et chacun propose des articles et les range avec ▲ et ▼.

CE QUI RELIE UN COMPTE À UN GROUPE. Rien, dans la base. Un membre y est rangé sous un code (code) : le compte et le groupe, brouillés ensemble avec
OPIDIA_SECRET, qui est un réglage du serveur et n'est pas dans la base. Le serveur le recalcule quand la personne est connectée. Donc :
  - une copie de la base ne dit pas quel compte est dans quel groupe, et ne relie pas un groupe aux notes d'une personne ;
  - la même personne a un code différent dans chaque groupe ;
  - elle retrouve ses groupes sur tous ses appareils, avec sa clé, et compte une seule fois par groupe.

LES LIMITES
  - Qui aurait à la fois la base et OPIDIA_SECRET pourrait refaire le lien. Et changer OPIDIA_SECRET fait perdre à tout le monde l'accès à ses groupes.
  - Quand il y a peu de membres, une date ou un article partagé aussi ailleurs peuvent faire deviner qui est qui. Les dates sont donc arrondies.
  - Dans un petit groupe, le contexte peut suffire.

Ce qui est gardé, et jusqu'à quand :
  groupes               le nom, l'article d'accueil ; effacé après IDLE jours sans visite
  groupes_acces         un membre : son code, et s'il gère le groupe ; effacé après IDLE jours sans visite
  groupes_invitations   l'empreinte du secret, jamais le secret ; INVITE jours
  groupes_articles      l'adresse, le titre, le journal et l'adresse de sa photo, l'heure sans les minutes, le code de qui l'a proposé ; KEEP jours
  groupes_reactions     ▲ ou ▼ d'un membre sur un article, au quart d'heure près ; HOURS heures
  groupes_apercus       le titre et l'adresse de la photo donnés par le journal, sans le groupe ; deux heures au plus
  groupes_signalements  ce que lit l'équipe (admin.html, tools/communautes.py) ; KEEP jours
  groupes_bloques       les adresses retirées par l'équipe
  summaries             « En bref » : le résumé d'un article, rangé sous son adresse, sans le groupe ; bref.DAYS jours (bref.py)
Les photos passent par ce serveur (photo) : le journal ne voit pas qui les affiche, et le serveur ne les garde pas.
Ouverte, sauf si le réglage OPIDIA_COMMUNAUTES vaut autre chose que « oui » (is_open).
"""
from __future__ import annotations

import datetime
import hashlib
import hmac
import os
import secrets
from urllib.parse import urlsplit, urlunsplit

from pymongo.errors import DuplicateKeyError

from . import accounts, bref, medias, press, une
from .db import ApiError, clean_text, hit, now

MAX_NAME = 60
KEEP, IDLE, INVITE = 30, 30, 7          # jours : un article, un membre sans visite, une invitation
HOURS = une.HOURS                       # les ▲ et les ▼ comptent pendant trois jours, puis sont effacés
WINDOW = datetime.timedelta(hours=HOURS)
ENOUGH = une.ENOUGH                     # membres différents avant de classer un article
STEP = 15                               # minutes : l'ordre est refait à heure fixe, pour qu'on ne voie pas l'effet d'une réaction à l'instant où elle est donnée
SHOWN = 100                             # articles montrés, au plus
ID = r"[0-9a-f]{24}"


def is_open() -> bool:
    return os.environ.get("OPIDIA_COMMUNAUTES", "oui") == "oui"


# ------------------------------------------------------------------ outils

def _print(text) -> str:
    """L'empreinte d'une invitation : la base ne garde qu'elle."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest() if isinstance(text, str) and 20 <= len(text) <= 100 else ""


def _in(days: int) -> datetime.datetime:
    """Dans `days` jours au plus, à minuit : la base ne garde pas l'heure d'une visite."""
    return now().replace(hour=0, minute=0, second=0, microsecond=0) + datetime.timedelta(days=days)


def _calm(r, what: str, most: int) -> None:
    """Une limite par adresse de connexion, sur une heure. L'adresse est brouillée avec le jour ; ni le compte ni le groupe n'y sont."""
    who = hmac.new(accounts._secret(), ("%s|%s" % (now().date(), r.ip)).encode(), hashlib.sha256).hexdigest()[:20]
    if not hit(r.db, "groupes-%s|%s" % (what, who), most, 3600):
        raise ApiError(429, "too_many", "Beaucoup de demandes. Réessayez plus tard.")


def prepare(db) -> None:
    db.groupes.create_index("until", expireAfterSeconds=3 * 86400)          # d'abord le ménage (_sweep), puis, s'il n'a pas eu lieu, la base elle-même
    db.groupes_acces.create_index("until", expireAfterSeconds=3 * 86400)
    db.groupes_acces.create_index("group")
    db.groupes_acces.create_index("leaving", sparse=True)
    db.groupes_invitations.create_index("until", expireAfterSeconds=0)
    db.groupes_invitations.create_index("group")
    db.groupes_articles.create_index("until", expireAfterSeconds=0)
    db.groupes_articles.create_index([("group", 1), ("key", 1)], unique=True)
    db.groupes_reactions.create_index("until", expireAfterSeconds=0)
    db.groupes_reactions.create_index([("article", 1), ("access", 1)], unique=True)
    db.groupes_reactions.create_index("group")
    db.groupes_reactions.create_index("access")
    db.groupes_signalements.create_index("until", expireAfterSeconds=0)
    db.groupes_signalements.create_index([("article", 1), ("access", 1)], unique=True, partialFilterExpression={"access": {"$exists": True}})
    db.groupes_apercus.create_index("until", expireAfterSeconds=0)


# ------------------------------------------------------------------ les membres

def code(account: dict, group: str) -> str:
    """Le code d'une personne dans un groupe. Sans OPIDIA_SECRET, on ne peut ni le refaire à partir d'un compte, ni remonter au compte."""
    return hmac.new(accounts._secret(), ("groupe|%s|%s" % (group, account["_id"])).encode("utf-8"), hashlib.sha256).hexdigest()[:24]


def _access(r, group: str):
    """La personne connectée dans ce groupe, ou None."""
    access = r.db.groupes_acces.find_one({"_id": code(r.account, group), "leaving": None, "until": {"$gt": now()}})
    if access and access["until"] < _in(IDLE):          # une visite prolonge l'accès et le groupe : une écriture par jour, pas une par clic
        r.db.groupes_acces.update_one({"_id": access["_id"]}, {"$set": {"until": _in(IDLE)}})
        r.db.groupes.update_one({"_id": group}, {"$set": {"until": _in(IDLE)}})
    return access


def _member(r, group: str) -> dict:
    access = _access(r, group)
    if access is None:
        raise ApiError(403, "no_access", "Ouvrez une invitation pour entrer dans cette communauté.")
    return access


def _manager(r, group: str) -> dict:
    access = _member(r, group)
    if not access["manage"]:
        raise ApiError(403, "not_manager", "Seule la personne qui gère la communauté peut faire cela.")
    return access


def _admit(r, group: str, manage: bool) -> str:
    """Entrer dans un groupe. Déjà entrée : rien de plus."""
    who = code(r.account, group)
    try:
        r.db.groupes_acces.insert_one({"_id": who, "group": group, "manage": manage, "until": _in(IDLE)})
    except DuplicateKeyError:
        pass
    return who


def _all(db, account: dict) -> list:
    """Les accès d'une personne, dans tous les groupes. La base ne sait pas le dire : on calcule son code pour chacun."""
    codes = [code(account, x["_id"]) for x in db.groupes.find({}, {"_id": 1})]
    return list(db.groupes_acces.find({"_id": {"$in": codes}})) if codes else []


def forget(db, account: dict) -> None:
    """Le compte est supprimé : c'est un départ de chacun de ses groupes."""
    for access in _all(db, account):
        _depart(db, access)


def _invited(r, secret, group: str = "") -> dict:
    """Le groupe où mène une invitation encore valable."""
    found = r.db.groupes_invitations.find_one({"_id": _print(secret), "kind": "entrer", "until": {"$gt": now()}}) if _print(secret) else None
    there = r.db.groupes.find_one({"_id": found["group"]}) if found and found["group"] == (group or found["group"]) else None
    if there is None:
        raise ApiError(404, "invite", "Cette invitation n'est plus valable.")
    return there


def _invite(db, group: str, kind: str = "entrer") -> str:
    secret = secrets.token_urlsafe(24)
    db.groupes_invitations.insert_one({"_id": _print(secret), "group": group, "kind": kind, "until": _in(INVITE)})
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


def _read(r, url: str) -> dict:
    """Le titre que donne le journal. S'il ne le donne pas : les mots de son adresse. Personne n'écrit de titre ici."""
    if r.db.groupes_bloques.find_one({"_id": press.key(url)}):
        raise ApiError(409, "link_hidden", "Cet article a été retiré.")
    known = r.db.groupes_apercus.find_one({"_id": press.key(url)})
    found = known or press.look(url) or {}
    if found.get("missing"):
        raise ApiError(400, "link_missing", "Le journal répond que cette page n'existe pas.")
    title, image, tldr = found.get("title") or press.guess_title(url), found.get("image") or "", found.get("tldr")
    if found.get("title") and not known:
        r.db.groupes_apercus.replace_one({"_id": press.key(url)}, {"title": title, "image": image, "tldr": tldr, "until": now().replace(minute=0, second=0, microsecond=0) + datetime.timedelta(hours=2)}, upsert=True)
    if not title:
        raise ApiError(400, "no_title", "Le journal ne donne pas le titre de cet article.")
    return {"key": press.key(url), "url": url, "title": title, "image": image, "tldr": tldr, "source": press.source(url)}


def _add(db, group: str, access: str, article: dict) -> tuple:
    """(article, nouveau ?). Déjà proposé dans ce groupe : le premier reste à sa place, avec sa date et ses réactions."""
    hour = now().replace(minute=0, second=0, microsecond=0)           # l'heure, puis le rang dans l'heure : l'ordre, sans l'instant exact
    at = hour + datetime.timedelta(seconds=min(db.groupes_articles.count_documents({"group": group, "at": {"$gte": hour}}), 3599))
    item = dict(article, _id=secrets.token_hex(12), group=group, by=access, at=at, until=_in(KEEP))
    try:
        db.groupes_articles.insert_one(item)
    except DuplicateKeyError:
        return db.groupes_articles.find_one({"group": group, "key": article["key"]}) or item, False
    return item, True


def _view(item: dict, **more) -> dict:
    """Ce qu'on voit d'un article : ni qui l'a proposé, ni l'heure."""
    return dict({"id": item["_id"], "url": item["url"], "title": item["title"], "source": item["source"], "photo": bool(item.get("image")), "tldr": bool(item.get("tldr")),
                 "day": (item["at"] + datetime.timedelta(hours=1)).date().isoformat()}, **more)          # le jour à Paris et à Rabat, à une heure près


def _counted() -> datetime.datetime:
    """Les réactions données avant ce moment comptent dans l'ordre ; les suivantes attendent le prochain quart d'heure."""
    moment = now()
    return moment.replace(minute=moment.minute - moment.minute % STEP, second=0, microsecond=0)


def _une(db, group: str, access=None) -> list:
    """La Une du groupe : les articles classés, puis les autres, du plus récent au plus ancien.

    Le calcul est celui de la Une générale (une.py) : ENOUGH membres différents en HOURS heures, plus de ▲ que de ▼, et le même score. En dessous,
    aucun rang, et rien ne dit combien il en manque. Aucun nombre n'est envoyé : dans un petit groupe, il ferait deviner qui a réagi."""
    items = list(db.groupes_articles.find({"group": group, "until": {"$gt": now()}}).sort("at", -1).limit(SHOWN))
    counts, mine, last = {}, {}, _counted() + WINDOW
    for x in db.groupes_reactions.find({"group": group, "until": {"$gt": now()}}):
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
    found = db.groupes_articles.find_one({"_id": article, "group": group, "until": {"$gt": now()}})
    if found is None:
        raise ApiError(404, "gone", "Cet article n'est plus dans la communauté.")
    return found


def _held(db, items: list, access: str) -> set:
    """Parmi ces articles, ceux qu'une autre personne soutient en ce moment."""
    return set(db.groupes_reactions.distinct("article", {"article": {"$in": [x["_id"] for x in items]}, "value": 1, "until": {"$gt": now()}, "access": {"$ne": access}}))


def _withdraw(db, items: list, access: str) -> set:
    """Retire des propositions. Si une autre personne soutient l'article en ce moment, le lien vers le journal reste, sans rien qui mène à qui
    l'a proposé. Rend ceux qui restent."""
    held = _held(db, items, access)
    gone = [x["_id"] for x in items if x["_id"] not in held]
    db.groupes_articles.update_many({"_id": {"$in": list(held)}}, {"$set": {"by": None}})
    db.groupes_reactions.delete_many({"article": {"$in": gone}})
    db.groupes_signalements.delete_many({"article": {"$in": gone}})
    db.groupes_articles.delete_many({"_id": {"$in": gone}})
    return held


# ------------------------------------------------------------------ partir

def _close(db, group: str) -> None:
    """Efface un groupe et tout ce qu'il contient. Les accès en dernier : tant qu'il en reste un, le ménage recommence."""
    for name in ("groupes_invitations", "groupes_reactions", "groupes_signalements", "groupes_articles"):
        db[name].delete_many({"group": group})
    db.groupes.delete_one({"_id": group})
    db.groupes_acces.delete_many({"group": group})


def _depart(db, access: dict) -> None:
    """Efface un membre et ce qu'il a laissé. Chaque étape peut être refaite : arrêté au milieu, le ménage suivant reprend (_sweep)."""
    who, group = access["_id"], access["group"]
    db.groupes_acces.update_one({"_id": who}, {"$set": {"leaving": True}})                      # plus aucun geste avec cet accès
    if not db.groupes_acces.find_one({"group": group, "leaving": None, "until": {"$gt": now()}}):
        _close(db, group)
        return
    db.groupes_reactions.delete_many({"access": who})
    _withdraw(db, list(db.groupes_articles.find({"group": group, "by": who})), who)
    db.groupes_signalements.update_many({"access": who}, {"$unset": {"access": ""}})            # l'équipe garde le signalement, pas qui l'a envoyé
    db.limits.delete_many({"_id": {"$regex": r"^groupes-(proposer|reagir)\|%s\|" % who}})
    if access["manage"]:                                                                # sans personne pour gérer : plus de nouvelles entrées
        db.groupes_invitations.delete_many({"group": group})
    db.groupes_acces.delete_one({"_id": who})


def _sweep(db) -> None:
    """Les membres sans visite depuis IDLE jours, et les départs restés au milieu : le même ménage que pour un départ."""
    for access in list(db.groupes_acces.find({"$or": [{"until": {"$lte": now()}}, {"leaving": True}]}).limit(20)):
        _depart(db, access)


# ------------------------------------------------------------------ les demandes

def mine(r):
    """« Mes communautés », par ordre alphabétique."""
    here = [x["group"] for x in _all(r.db, r.account) if not x.get("leaving") and x["until"] > now()]
    return {"items": sorted(({"id": x["_id"], "name": x["name"]} for x in r.db.groupes.find({"_id": {"$in": here}}, {"name": 1})), key=lambda x: x["name"].lower())}


def open_invite(r):
    """Une invitation ouverte, sans compte : le nom du groupe et l'article d'accueil. Rien n'est enregistré. all : toute la Une, si on la demande."""
    _calm(r, "ouvrir", 300)
    asked = r.json()
    group = _invited(r, asked.get("invite"))
    first = r.db.groupes_articles.find_one({"_id": group["first"], "group": group["_id"], "until": {"$gt": now()}}) if group["first"] else None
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
        _manager(r, group)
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
        raise


def enter(r, group):
    """Rejoindre, avec une invitation. Déjà entrée : rien de plus."""
    old = r.db.groupes_acces.find_one({"_id": code(r.account, group), "$or": [{"until": {"$lte": now()}}, {"leaving": True}]})
    if old:                     # partie, ou sans visite depuis longtemps : le ménage d'abord, puis elle entre comme une nouvelle personne
        _depart(r.db, old)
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
        first = r.db.groupes_articles.find_one({"_id": there["first"]}, {"_id": 1}) if there["first"] else None
        out.update(first=first and first["_id"], invites=r.db.groupes_invitations.count_documents({"group": group, "kind": "entrer", "until": {"$gt": now()}}))
    return out


def add(r, group):
    access = _member(r, group)
    if not hit(r.db, "groupes-proposer|" + access["_id"], 40, 3600):
        raise ApiError(429, "too_many", "Beaucoup de propositions. Réessayez plus tard.")
    url = _address(r.json().get("url"))
    known = r.db.groupes_articles.find_one({"group": group, "key": press.key(url), "until": {"$gt": now()}})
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
    if not hit(r.db, "groupes-reagir|" + access["_id"], 300, 3600):
        raise ApiError(429, "too_many", "Beaucoup de réactions. Réessayez plus tard.")
    mine = {"article": article, "access": access["_id"]}
    if not value:
        r.db.groupes_reactions.delete_one(mine)
    elif not r.db.groupes_reactions.find_one(dict(mine, value=value, until={"$gt": now()})):
        until = _counted() + datetime.timedelta(minutes=STEP) + WINDOW          # à partir du prochain quart d'heure : l'instant exact n'est pas gardé
        for _ in range(2):          # deux clics au même instant : le second remplace le premier
            try:
                r.db.groupes_reactions.update_one(mine, {"$set": {"group": group, "value": value, "until": until},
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
    """Un signalement pour l'équipe d'Opidia, une fois par membre. Il ne masque rien et ne dit pas aux autres membres qui l'a envoyé.
    `remove` : la personne qui a proposé un article demande son retrait, parce qu'il est sensible et que d'autres le soutiennent."""
    access, remove = _member(r, group), r.json().get("remove") is True
    if article:
        _of(r.db, group, article)
    try:
        r.db.groupes_signalements.insert_one({"_id": secrets.token_hex(12), "group": group, "article": article or group, "access": access["_id"],
                                      "remove": remove, "until": _in(KEEP)})
    except DuplicateKeyError:
        pass
    return {"ok": True}


def invite(r, group):
    """Une invitation de plus. `renew` : les précédentes ne valent plus rien. Les personnes déjà entrées gardent leur accès."""
    _manager(r, group)
    if r.json().get("renew") is True:
        r.db.groupes_invitations.delete_many({"group": group, "kind": "entrer"})
    if r.db.groupes_invitations.count_documents({"group": group}) >= 50:
        raise ApiError(429, "too_many", "Beaucoup d'invitations. Annulez les précédentes.")
    return {"invite": _invite(r.db, group), "days": INVITE}


def revoke(r, group):
    _manager(r, group)
    r.db.groupes_invitations.delete_many({"group": group})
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
    r.db.groupes_invitations.delete_many({"group": group, "kind": "gerer"})
    return {"code": _invite(r.db, group, "gerer"), "days": INVITE}


def take_over(r, group):
    access = _member(r, group)
    given = _print(r.json().get("code"))
    if not given or not r.db.groupes_invitations.find_one_and_delete({"_id": given, "group": group, "kind": "gerer", "until": {"$gt": now()}}):
        raise ApiError(404, "invite", "Ce lien n'est plus valable.")
    r.db.groupes_acces.update_one({"_id": access["_id"]}, {"$set": {"manage": True}})
    r.db.groupes_acces.update_many({"group": group, "_id": {"$ne": access["_id"]}}, {"$set": {"manage": False}})
    return {"manage": True}


def photo(r, article):
    """La photo d'un article, demandée au journal par ce serveur. Sans compte, comme l'invitation : l'article est désigné par un numéro tiré au
    hasard, et une photo de presse est publique."""
    _calm(r, "photo", 3000)
    image = (r.db.groupes_articles.find_one({"_id": article, "until": {"$gt": now()}}, {"image": 1}) or {}).get("image")
    try:
        if image:
            return press.picture(image)
    except press.Unreadable:
        pass
    raise ApiError(404, "no_photo", "Pas de photo pour cet article.")


def brief(r, article):
    """« En bref » : le résumé d'un article, écrit par l'IA quand quelqu'un le demande (bref.py). Sans compte, comme l'invitation et la photo :
    l'article est désigné par un numéro tiré au hasard. Le résumé est rangé sous l'adresse de l'article, sans le groupe."""
    item = r.db.groupes_articles.find_one({"_id": article, "until": {"$gt": now()}}, {"url": 1, "title": 1, "source": 1, "tldr": 1})
    if item is None:
        raise ApiError(404, "article", "Cet article n'est plus là.")
    found = bref.of(r.db, item["url"], item["title"], item["source"], r.lang, lambda: _calm(r, "bref", 60))
    bref.learn(r.db.groupes_articles, item, found)
    return found


def before_leaving(r, group):
    """Ce que deviendront ses propositions, avant de confirmer le départ."""
    access = _member(r, group)
    mine = list(r.db.groupes_articles.find({"group": group, "by": access["_id"], "until": {"$gt": now()}}))
    held = _held(r.db, mine, access["_id"])
    others = r.db.groupes_acces.find_one({"group": group, "_id": {"$ne": access["_id"]}, "leaving": None, "until": {"$gt": now()}}, {"_id": 1})
    return {"removed": len(mine) - len(held), "kept": [{"id": x["_id"], "title": x["title"]} for x in mine if x["_id"] in held],
            "manage": access["manage"], "last": others is None}


def leave(r, group):
    _depart(r.db, _member(r, group))
    return {"ok": True}


# ------------------------------------------------------------------ l'équipe

def reported(db) -> list:
    """Ce qui est signalé, avec le nombre de signalements. Une demande de retrait passe devant. Ni les membres, ni qui a signalé."""
    seen = {}
    for x in db.groupes_signalements.find():
        item = seen.setdefault(x["article"], {"id": x["article"], "group": x["group"], "n": 0, "remove": False})
        item["n"] += 1
        item["remove"] |= bool(x.get("remove"))
    for item in seen.values():
        found = db.groupes_articles.find_one({"_id": item["id"]}) or db.groupes.find_one({"_id": item["id"]}) or {}
        item["what"], item["url"] = found.get("title") or found.get("name"), found.get("url")
    return sorted(seen.values(), key=lambda x: (not x["remove"], -x["n"]))


def remove(db, article: str) -> int:
    """Retire cet article partout où il est, et refuse son adresse à l'avenir."""
    found = db.groupes_articles.find_one({"_id": article})
    if found is None:
        return 0
    db.groupes_bloques.replace_one({"_id": found["key"]}, {}, upsert=True)
    ids = [x["_id"] for x in db.groupes_articles.find({"key": found["key"]}, {"_id": 1})]
    for name in ("groupes_reactions", "groupes_signalements"):
        db[name].delete_many({"article": {"$in": ids}})
    return db.groupes_articles.delete_many({"_id": {"$in": ids}}).deleted_count


def close(db, group: str) -> bool:
    """Ferme une communauté, avec tout ce qu'elle contient. Faux si elle n'existe pas."""
    if db.groupes.find_one({"_id": group}) is None:
        return False
    _close(db, group)
    return True


def settle(db, item: str, what) -> None:
    """Un signalement lu : `keep` ne change rien, `remove` retire l'article partout, `close` ferme la communauté."""
    if what not in ("keep", "remove", "close"):
        raise ApiError(400, "what", "Choix inconnu.")
    if what == "keep":
        db.groupes_signalements.delete_many({"article": item})
    elif not (remove if what == "remove" else close)(db, item):
        raise ApiError(404, "gone", "Déjà parti.")


def _when_open(function):
    def run(r, *found):
        if not is_open():
            raise ApiError(404, "address", "Adresse inconnue.")
        return function(r, *found)
    return run


G = r"/api/groupes/(" + ID + r")"
ROUTES = tuple((method, pattern, who, _when_open(function)) for method, pattern, who, function in (      # who : comme dans app.py ; 0, sans compte
    ("GET", r"/api/groupes", 1, mine),
    ("POST", r"/api/groupes/ouvrir", 0, open_invite),
    ("POST", r"/api/groupes/apercu", 1, look),
    ("GET", r"/api/groupes/photo/(" + ID + ")", 0, photo),
    ("POST", r"/api/groupes/bref/(" + ID + ")", 0, brief),
    ("PUT", G, 1, create),
    ("GET", G, 1, show),
    ("DELETE", G, 1, leave),
    ("POST", G + "/entrer", 1, enter),
    ("GET", G + "/depart", 1, before_leaving),
    ("POST", G + "/invitation", 1, invite),
    ("DELETE", G + "/invitation", 1, revoke),
    ("PUT", G + "/accueil", 1, set_first),
    ("POST", G + "/confier", 1, hand_over),
    ("POST", G + "/gerer", 1, take_over),
    ("POST", G + "/signaler", 1, report),
    ("POST", G + "/articles", 1, add),
    ("PUT", G + "/articles/(" + ID + ")", 1, react),
    ("DELETE", G + "/articles/(" + ID + ")", 1, take_back),
    ("POST", G + "/articles/(" + ID + ")/signaler", 1, report),
))
