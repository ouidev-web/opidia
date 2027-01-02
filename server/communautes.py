"""Les groupes : un groupe choisit ensemble les articles qu'il lit, et voit ce qu'il pense d'un sujet.

Une personne crée un groupe et envoie une invitation. Chacun propose des articles, rangés avec ▲ et ▼ (« Notre Une »), et des sujets, notés comme
partout sur Opidia (« Nos avis »). Les deux ne se mélangent pas : ▲ ne dit rien du sujet, une note ne change pas la Une.

UNE PERSONNE, UNE NOTE PAR SUJET. Noter dans un groupe enregistre la note sur Opidia (topics.rate), et dans les groupes où la personne a choisi de noter
ce sujet. Noter sur Opidia met à jour ces mêmes groupes (follow). Un groupe où elle ne l'a pas noté ne reçoit rien, et ne dit pas qu'une note existe
ailleurs. L'écran ne montre jamais la note donnée.

CE QUI RELIE UN COMPTE À UN GROUPE. Rien, dans la base. Un membre y est rangé sous un code (code) : le compte et le groupe, brouillés ensemble avec
OPIDIA_SECRET, qui est un réglage du serveur et n'est pas dans la base. Le serveur le recalcule quand la personne est connectée. Donc :
  - une copie de la base ne dit pas quel compte est dans quel groupe, et ne relie pas un groupe aux notes d'une personne ;
  - la même personne a un code différent dans chaque groupe ;
  - elle retrouve ses groupes sur tous ses appareils, avec sa clé, et compte une seule fois par groupe ;
  - une note y est rangée sous un autre code, différent pour chaque sujet (_mark), et sa valeur est brouillée (_seal) : une copie de la base dit combien
    de notes un sujet a reçues dans un groupe, ni lesquelles, ni que deux d'entre elles viennent de la même personne.

LES LIMITES
  - Qui aurait à la fois la base et OPIDIA_SECRET pourrait refaire le lien. Et changer OPIDIA_SECRET fait perdre à tout le monde l'accès à ses groupes.
  - Quand il y a peu de membres, une date ou un article partagé aussi ailleurs peuvent faire deviner qui est qui. Les dates sont donc arrondies.
  - Dans un petit groupe, le contexte peut suffire.
  - Une note de groupe est aussi une note d'Opidia : si seul un groupe a noté un sujet, une copie de la base montre quels comptes l'ont noté.

Ce qui est gardé, et jusqu'à quand :
  groupes               le nom, l'article ou le sujet d'accueil ; effacé après IDLE jours sans visite
  groupes_acces         un membre : son code, et s'il gère le groupe ; effacé après IDLE jours sans visite
  groupes_invitations   l'empreinte du secret, jamais le secret ; INVITE jours
  groupes_articles      l'adresse, le titre, le journal et l'adresse de sa photo, l'heure sans les minutes, le code de qui l'a proposé ; KEEP jours
  groupes_reactions     ▲ ou ▼ d'un membre sur un article, au quart d'heure près ; HOURS heures
  groupes_sujets        un sujet proposé : son identifiant, l'heure sans les minutes, le code de qui l'a proposé ; tant que le groupe existe
  groupes_avis          une note, brouillée, sous un code propre à la personne, au groupe et au sujet. Pendant un quart d'heure au plus, celle d'avant et le
                        moment où la nouvelle comptera (_put) ; tant que le groupe existe, ou jusqu'au départ de la personne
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

from . import accounts, bref, medias, press, topics, une
from .db import ApiError, clean_text, hit, now

MAX_NAME = 60
KEEP, IDLE, INVITE = 30, 30, 7          # jours : un article, un membre sans visite, une invitation
HOURS = une.HOURS                       # les ▲ et les ▼ comptent pendant trois jours, puis sont effacés
WINDOW = datetime.timedelta(hours=HOURS)
ENOUGH = une.ENOUGH                     # membres différents avant de classer un article
TOGETHER = 2                            # avis avant de montrer ce qu'un groupe pense d'un sujet : à deux, on le voit ; seul, on reverrait sa propre note
LIVE = 5                                # jusqu'à ce nombre d'avis, un nouvel avis se voit tout de suite
STEP = 15                               # minutes : l'ordre est refait à heure fixe, pour qu'on ne voie pas l'effet d'une réaction à l'instant où elle est donnée
SHOWN = 100                             # articles, et sujets, montrés au plus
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
    db.groupes_sujets.create_index([("group", 1), ("topic", 1)], unique=True)
    db.groupes_sujets.create_index("topic")
    db.groupes_avis.create_index([("group", 1), ("topic", 1)])
    db.groupes_avis.create_index("at", sparse=True)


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
        raise ApiError(403, "no_access", "Ouvrez une invitation pour entrer dans ce groupe.")
    return access


def _manager(r, group: str) -> dict:
    access = _member(r, group)
    if not access["manage"]:
        raise ApiError(403, "not_manager", "Seule la personne qui gère le groupe peut faire cela.")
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
    """Le compte est supprimé : c'est un départ de chacun de ses groupes. Ses notes s'effacent aussi là où son accès s'était déjà effacé."""
    _erase(db, account)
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


def _rank(rows, group: str) -> datetime.datetime:
    """L'heure, puis le rang dans l'heure : l'ordre des propositions, sans l'instant exact."""
    hour = now().replace(minute=0, second=0, microsecond=0)
    return hour + datetime.timedelta(seconds=min(rows.count_documents({"group": group, "at": {"$gte": hour}}), 3599))


def _welcome(db, group: str, first: str) -> None:
    """Un groupe créé vide : ce qu'on y propose en premier devient ce que voient les personnes invitées."""
    db.groupes.update_one({"_id": group, "first": None}, {"$set": {"first": first}})


def _add(db, group: str, access: str, article: dict) -> tuple:
    """(article, nouveau ?). Déjà proposé dans ce groupe : le premier reste à sa place, avec sa date et ses réactions."""
    item = dict(article, _id=secrets.token_hex(12), group=group, by=access, at=_rank(db.groupes_articles, group), until=_in(KEEP))
    try:
        db.groupes_articles.insert_one(item)
    except DuplicateKeyError:
        return db.groupes_articles.find_one({"group": group, "key": article["key"]}) or item, False
    _welcome(db, group, item["_id"])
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
        raise ApiError(404, "gone", "Cet article n'est plus dans le groupe.")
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


# ------------------------------------------------------------------ les avis

def _mark(account: dict, group: str, topic: str) -> str:
    """Où est rangée la note d'une personne sur un sujet, dans un groupe. Un autre code que celui de membre : d'un sujet à l'autre, rien ne montre
    que deux notes viennent de la même personne."""
    return hmac.digest(accounts._secret(), ("avis|%s|%s|%s" % (group, topic, account["_id"])).encode("utf-8"), "sha256").hex()[:24]


def _seal(mark: str, value: int) -> str:
    """Une note, illisible sans OPIDIA_SECRET."""
    return hmac.digest(accounts._secret(), ("note|%s|%d" % (mark, value)).encode("utf-8"), "sha256").hex()[:16]


def _dist(rows, moment) -> list:
    """Les notes qui comptent en ce moment, valeur par valeur. Chacune se retrouve en essayant les cinq valeurs."""
    dist = [0] * len(topics.VALUES)
    for x in rows:
        sealed = x.get("was") if x.get("at") and x["at"] > moment else x["v"]
        if sealed:
            dist[[_seal(x["_id"], value) for value in topics.VALUES].index(sealed)] += 1
    return dist


def _result(rows) -> dict:
    """Ce qu'on montre : le même calcul que pour tout sujet d'Opidia (topics.shown), dès TOGETHER avis. Un avis retiré qui fait passer en dessous
    ferme le résultat tout de suite."""
    s = topics.shown(_dist(rows, now()), TOGETHER) if sum(1 for x in rows if x["v"]) >= TOGETHER else {"open": False}
    return {"open": True, **{k: s[k] for k in ("n", "dist", "median", "avg", "split", "half")}} if s["open"] else {"open": False}


def _put(db, account: dict, group: str, topic: str, value, new: bool = False) -> None:
    """Range la note d'une personne dans un groupe ; None la retire. Sans `new`, seulement si elle y a déjà noté ce sujet.

    Les premiers avis se voient tout de suite (LIVE). Ensuite, ou pour un avis changé ou retiré, le résultat bouge au prochain quart d'heure, comme
    l'ordre de la Une : sur un téléphone prêté, toucher une autre note ne dit pas aussitôt celle d'avant."""
    mark, moment, here = _mark(account, group, topic), now(), {"group": group, "topic": topic}
    old = db.groupes_avis.find_one({"_id": mark})
    sealed = None if value is None else _seal(mark, value)
    if (old["v"] if old else None) == sealed or not new and not (old and old["v"]):
        return
    was = (old.get("was") if old.get("at") and old["at"] > moment else old["v"]) if old else None
    live = was is None and sealed and db.groupes_avis.count_documents(dict(here, _id={"$ne": mark}, v={"$ne": None})) < LIVE
    later = {} if live else {"was": was, "at": _counted() + datetime.timedelta(minutes=STEP)}
    db.groupes_avis.replace_one({"_id": mark}, dict(here, v=sealed, **later), upsert=True)
    _tidy(db)


def _tidy(db) -> None:
    """Le quart d'heure est passé : la note d'avant et l'heure s'effacent, et les avis retirés avec."""
    db.groupes_avis.update_many({"at": {"$lte": now()}}, {"$unset": {"at": "", "was": ""}})
    db.groupes_avis.delete_many({"v": None, "at": None})


def follow(db, account: dict, topic: str, value) -> None:
    """Une note donnée, changée ou retirée sur Opidia : les groupes où cette personne a noté ce sujet suivent."""
    for x in db.groupes_sujets.find({"topic": topic}, {"group": 1}):
        _put(db, account, x["group"], topic, value)


def _erase(db, account: dict, group: str = "") -> int:
    """Efface les notes d'une personne dans un groupe, ou dans tous. Rend leur nombre."""
    marks = [_mark(account, x["group"], x["topic"]) for x in db.groupes_sujets.find({"group": group} if group else {}, {"group": 1, "topic": 1})]
    return db.groupes_avis.delete_many({"_id": {"$in": marks}}).deleted_count if marks else 0


def _topic(db, group: str, topic: str) -> dict:
    found = db.groupes_sujets.find_one({"group": group, "topic": topic})
    if found is None:
        raise ApiError(404, "gone_topic", "Ce sujet n'est plus dans le groupe.")
    return found


def _page(page: dict, lang: str) -> dict:
    """Un sujet, sans rien de ses résultats sur Opidia, ni de ce que la personne en a fait ailleurs."""
    row = topics.row_view(page, lang)
    return {"id": row["id"], "title": row["title"], "desc": row["desc"] or page["pages"][topics.page_lang(page, lang)]["desc"], "image": row["image"]}


def _topics(r, group: str, access: dict) -> list:
    """« Nos avis » : les sujets du groupe, du plus récent au plus ancien. done : la personne a noté ce sujet ici ; jamais combien."""
    rows = list(r.db.groupes_sujets.find({"group": group}).sort("at", -1).limit(SHOWN))
    pages = {x["_id"]: x for x in r.db.topics.find({"_id": {"$in": [x["topic"] for x in rows]}, "closed": None})}
    notes = {}
    for x in r.db.groupes_avis.find({"group": group}):
        notes.setdefault(x["topic"], []).append(x)
    return [_row(r, group, access, x, pages[x["topic"]], notes.get(x["topic"], [])) for x in rows if x["topic"] in pages]


def _row(r, group: str, access: dict, item: dict, page: dict, notes: list) -> dict:
    mark = _mark(r.account, group, item["topic"])
    return dict(_page(page, r.lang), **_result(notes), done=any(x["_id"] == mark and x["v"] for x in notes), own=item["by"] == access["_id"])


def _leave_topics(db, items: list) -> int:
    """Retire des sujets proposés. Un sujet que quelqu'un a noté reste, sans rien qui mène à qui l'a proposé. Rend le nombre de ceux qui partent."""
    gone = [x["_id"] for x in items if not db.groupes_avis.find_one({"group": x["group"], "topic": x["topic"], "v": {"$ne": None}}, {"_id": 1})]
    for x in items:
        if x["_id"] in gone:
            db.groupes_avis.delete_many({"group": x["group"], "topic": x["topic"]})
    db.groupes_sujets.delete_many({"_id": {"$in": gone}})
    db.groupes_sujets.update_many({"_id": {"$in": [x["_id"] for x in items]}}, {"$set": {"by": None}})
    return len(gone)


# ------------------------------------------------------------------ partir

def _close(db, group: str) -> None:
    """Efface un groupe et tout ce qu'il contient. Les accès en dernier : tant qu'il en reste un, le ménage recommence."""
    for name in ("groupes_invitations", "groupes_reactions", "groupes_signalements", "groupes_articles", "groupes_avis", "groupes_sujets"):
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
    _leave_topics(db, list(db.groupes_sujets.find({"group": group, "by": who})))
    db.groupes_signalements.update_many({"access": who}, {"$unset": {"access": ""}})            # l'équipe garde le signalement, pas qui l'a envoyé
    db.limits.delete_many({"_id": {"$regex": r"^groupes-(proposer|reagir)\|%s\|" % who}})
    if access["manage"]:                                                                # sans personne pour gérer : plus de nouvelles entrées
        db.groupes_invitations.delete_many({"group": group})
    db.groupes_acces.delete_one({"_id": who})


def _sweep(db) -> None:
    """Les membres sans visite depuis IDLE jours, et les départs restés au milieu : le même ménage que pour un départ. Leurs notes restent, tant
    qu'ils ne les retirent pas : rien dans la base ne dit lesquelles sont les leurs."""
    for access in list(db.groupes_acces.find({"$or": [{"until": {"$lte": now()}}, {"leaving": True}]}).limit(20)):
        _depart(db, access)
    _tidy(db)


# ------------------------------------------------------------------ les demandes

def mine(r):
    """« Mes groupes », par ordre alphabétique."""
    here = [x["group"] for x in _all(r.db, r.account) if not x.get("leaving") and x["until"] > now()]
    return {"items": sorted(({"id": x["_id"], "name": x["name"]} for x in r.db.groupes.find({"_id": {"$in": here}}, {"name": 1})), key=lambda x: x["name"].lower())}


def _sharing(r, topic: str) -> list:
    """Parmi ses groupes, ceux où ce sujet est proposé."""
    there = {x["group"] for x in r.db.groupes_sujets.find({"topic": topic}, {"group": 1})}
    return [x for x in mine(r)["items"] if x["id"] in there]


def open_invite(r):
    """Une invitation ouverte, sans compte : le nom du groupe, et l'article ou le sujet d'accueil, ou le sujet que le lien désigne. Rien n'est enregistré,
    et aucun résultat n'est donné. all : toute la Une, si on la demande."""
    _calm(r, "ouvrir", 300)
    asked = r.json()
    group = _invited(r, asked.get("invite"))
    first = str(asked.get("topic") or group["first"] or "")
    article = r.db.groupes_articles.find_one({"_id": first, "group": group["_id"], "until": {"$gt": now()}})
    page = r.db.topics.find_one({"_id": first, "closed": None}) if r.db.groupes_sujets.find_one({"group": group["_id"], "topic": first}) else None
    return dict({"id": group["_id"], "name": group["name"], "first": _view(article) if article else None, "topic": _page(page, r.lang) if page else None,
                 "empty": group["first"] is None},
                **({"items": _une(r.db, group["_id"])} if asked.get("all") is True else {}))


def look(r):
    """L'article derrière une adresse collée, ou un sujet, avant de créer ou de proposer."""
    _calm(r, "apercu", 60)
    if r.json().get("topic"):
        return _page(topics.opened(r.db, r.json()["topic"]), r.lang)
    found = _read(r, _address(r.json().get("url")))
    return {"url": found["url"], "title": found["title"], "source": found["source"]}


def create(r, group):
    """Un groupe : un nom, et un premier article ou un premier sujet si on en a un. L'identifiant est tiré par le navigateur : une demande répétée
    ne crée pas deux groupes."""
    asked = r.json()
    if r.db.groupes.find_one({"_id": group}, {"_id": 1}):
        _manager(r, group)
        return {"id": group, "invite": _invite(r.db, group)}
    name = clean_text(asked.get("name"), MAX_NAME, "name").replace("\n", " ")
    _calm(r, "creer", 10)
    article = _read(r, _address(asked["url"])) if asked.get("url") else None
    topic = topics.opened(r.db, asked["topic"]) if asked.get("topic") else None
    try:
        r.db.groupes.insert_one({"_id": group, "name": name, "first": None, "until": _in(IDLE)})
    except DuplicateKeyError:
        raise ApiError(409, "request", "Ce groupe existe déjà.")
    try:
        by = _admit(r, group, True)
        if article:
            _add(r.db, group, by, article)
        if topic:
            _propose(r.db, group, by, topic["_id"])
        return {"id": group, "invite": _invite(r.db, group)}
    except Exception:           # une étape a manqué : rien ne reste
        _close(r.db, group)
        raise


def enter(r, group):
    """Rejoindre, avec une invitation. Déjà entrée : rien de plus."""
    old = r.db.groupes_acces.find_one({"_id": code(r.account, group), "$or": [{"until": {"$lte": now()}}, {"leaving": True}]})
    if old:                     # partie, ou sans visite depuis longtemps : le ménage d'abord, puis elle entre comme une nouvelle personne
        if old.get("leaving"):
            _erase(r.db, r.account, group)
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
        raise ApiError(403, "no_access", "Ce groupe n'existe plus.")
    items = _une(r.db, group, access)
    out = {"id": group, "name": there["name"], "manage": access["manage"], "items": items, "topics": _topics(r, group, access)}
    if access["manage"]:
        known = [x["id"] for x in out["topics"]] + r.db.groupes_articles.distinct("_id", {"_id": there["first"]})
        out.update(first=there["first"] if there["first"] in known else None, invites=r.db.groupes_invitations.count_documents({"group": group, "kind": "entrer", "until": {"$gt": now()}}))
    return out


def add(r, group):
    access = _member(r, group)
    if not hit(r.db, "groupes-proposer|" + access["_id"], 40, 3600):
        raise ApiError(429, "too_many", "Beaucoup de propositions. Réessayez plus tard.")
    url = _address(r.json().get("url"))
    known = r.db.groupes_articles.find_one({"group": group, "key": press.key(url), "until": {"$gt": now()}})
    item, new = (known, False) if known else _add(r.db, group, access["_id"], _read(r, url))
    return {"id": item["_id"], "title": item["title"], "new": new}


def _propose(db, group: str, access: str, topic: str) -> bool:
    """Un sujet de plus dans le groupe ; faux s'il y est déjà. Il arrive sans aucune note, même si qui le propose l'a noté ailleurs."""
    try:
        db.groupes_sujets.insert_one({"_id": secrets.token_hex(12), "group": group, "topic": topic, "by": access, "at": _rank(db.groupes_sujets, group)})
    except DuplicateKeyError:
        return False
    _welcome(db, group, topic)
    return True


def add_topic(r, group):
    access, asked = _member(r, group), r.json().get("topic")
    if not hit(r.db, "groupes-proposer|" + access["_id"], 40, 3600) or r.db.groupes_sujets.count_documents({"group": group}) >= 2 * SHOWN:
        raise ApiError(429, "too_many", "Beaucoup de propositions. Réessayez plus tard.")
    found = topics.opened(r.db, asked)          # une page fermée ne se propose pas
    return {"id": found["_id"], "new": _propose(r.db, group, access["_id"], found["_id"])}


def show_topic(r, group, topic):
    """Un sujet dans un groupe. others : ses autres groupes où il est proposé et où elle ne l'a pas encore noté. Rien ne dit si elle l'a noté sur Opidia."""
    access, item = _member(r, group), _topic(r.db, group, topic)
    _tidy(r.db)
    page = topics.complete(r.db, topics.opened(r.db, topic), r.lang)
    there = page["pages"][topics.page_lang(page, r.lang)]
    groups = _sharing(r, topic)
    rated = {x["_id"] for x in r.db.groupes_avis.find({"_id": {"$in": [_mark(r.account, x["id"], topic) for x in groups]}, "v": {"$ne": None}}, {"_id": 1})}
    return dict(_row(r, group, access, item, page, list(r.db.groupes_avis.find({"group": group, "topic": topic}))), url=there["url"],
                group=r.db.groupes.find_one({"_id": group})["name"], manage=access["manage"], compare=len(groups) > 1,
                others=[x for x in groups if x["id"] != group and _mark(r.account, x["id"], topic) not in rated])


def rate(r, group, topic):
    """Donner ou changer son avis : sur Opidia, dans ce groupe, dans ceux qu'elle a cochés (also), et dans ceux où elle l'a déjà noté."""
    access, value, also = _member(r, group), r.json().get("value"), r.json().get("also") or []
    _topic(r.db, group, topic)
    if isinstance(value, bool) or value not in topics.VALUES:
        raise ApiError(400, "value", "Les notes possibles sont -10, -3, 0, +3 et +10.")
    allowed = {x["id"] for x in _sharing(r, topic)} if also else set()
    if not isinstance(also, list) or not all(isinstance(x, str) and x in allowed for x in also):
        raise ApiError(403, "no_access", "Vous n'êtes pas dans ce groupe.")
    if not hit(r.db, "groupes-reagir|" + access["_id"], 300, 3600):
        raise ApiError(429, "too_many", "Beaucoup d'avis à la suite. Réessayez plus tard.")
    topics.rate(r.db, r.account, topic, value)
    for one in [group] + also:
        _put(r.db, r.account, one, topic, value, True)
    follow(r.db, r.account, topic, value)
    mine = r.db.groupes_avis.find_one({"_id": _mark(r.account, group, topic)})
    return dict(show_topic(r, group, topic), later=bool(mine and mine.get("at")))          # later : cet avis se verra au prochain quart d'heure


def unrate(r, group, topic):
    """Retirer son avis de ce groupe. Il ne change ni sur Opidia ni ailleurs, et ce groupe ne suit plus."""
    _member(r, group)
    _put(r.db, r.account, group, topic, None)
    return show_topic(r, group, topic)


def take_topic_back(r, group, topic):
    access, item = _member(r, group), _topic(r.db, group, topic)
    if item["by"] != access["_id"]:
        raise ApiError(403, "not_yours", "Ce sujet a été proposé par une autre personne.")
    return {"removed": bool(_leave_topics(r.db, [item]))}


def compare(r, topic):
    """Un même sujet, dans chacun de ses groupes et sur Opidia. Chaque ligne suit la même règle, et rien ne s'additionne."""
    page, notes, groups = topics.opened(r.db, topic), {}, _sharing(r, topic)
    for x in r.db.groupes_avis.find({"topic": topic, "group": {"$in": [x["id"] for x in groups]}}):
        notes.setdefault(x["group"], []).append(x)
    s = topics.shown(page["stats"]["dist"])
    return {"title": _page(page, r.lang)["title"], "items": [dict(x, **_result(notes.get(x["id"], []))) for x in groups],
            "all": {k: s[k] for k in ("open", "n", "median", "split")}}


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
    """L'article ou le sujet que voient les personnes invitées. Aucun autre ne prend sa place tout seul."""
    _manager(r, group)
    asked = r.json()
    first = _topic(r.db, group, str(asked["topic"]))["topic"] if asked.get("topic") else _of(r.db, group, str(asked.get("article") or ""))["_id"]
    r.db.groupes.update_one({"_id": group}, {"$set": {"first": first}})
    return {"first": first}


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
            "notes": r.db.groupes_avis.count_documents({"_id": {"$in": [_mark(r.account, group, x["topic"]) for x in r.db.groupes_sujets.find({"group": group}, {"topic": 1})]}, "v": {"$ne": None}}),
            "manage": access["manage"], "last": others is None}


def leave(r, group):
    access = _member(r, group)
    _erase(r.db, r.account, group)
    _depart(r.db, access)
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
    """Ferme un groupe, avec tout ce qu'il contient. Faux s'il n'existe pas."""
    if db.groupes.find_one({"_id": group}) is None:
        return False
    _close(db, group)
    return True


def settle(db, item: str, what) -> None:
    """Un signalement lu : `keep` ne change rien, `remove` retire l'article partout, `close` ferme le groupe."""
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


G, QID = r"/api/groupes/(" + ID + r")", r"(Q[0-9]{1,12})"
ROUTES = tuple((method, pattern, who, _when_open(function)) for method, pattern, who, function in (      # who : comme dans app.py ; 0, sans compte
    ("GET", r"/api/groupes", 1, mine),
    ("POST", r"/api/groupes/ouvrir", 0, open_invite),
    ("POST", r"/api/groupes/apercu", 1, look),
    ("GET", r"/api/groupes/photo/(" + ID + ")", 0, photo),
    ("POST", r"/api/groupes/bref/(" + ID + ")", 0, brief),
    ("GET", r"/api/groupes/comparer/" + QID, 1, compare),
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
    ("POST", G + "/sujets", 1, add_topic),
    ("GET", G + "/sujets/" + QID, 1, show_topic),
    ("DELETE", G + "/sujets/" + QID, 1, take_topic_back),
    ("PUT", G + "/sujets/" + QID + "/avis", 2, rate),          # une note compte aussi sur Opidia : il faut avoir répondu aux trois questions
    ("DELETE", G + "/sujets/" + QID + "/avis", 1, unrate),
))
