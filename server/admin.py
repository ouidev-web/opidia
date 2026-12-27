"""Le suivi d'Opidia, pour l'équipe : la page admin.html. Et les messages reçus par « Votre avis sur Opidia ».

On y entre avec la clé de l'équipe, la variable OPIDIA_ADMIN (24 caractères au moins). Sans elle, le suivi est
fermé et ses adresses répondent « inconnue ». Changer la clé déconnecte tout le monde.

Le suivi donne des totaux : combien de comptes, de quelles nationalités, combien de notes par jour. Il ne donne ni la
liste des comptes, ni ce qu'une personne a noté. L'équipe y tient aussi la Fabrique (fabrique.py) : elle y voit ce que tout
le monde peut y lire, et y publie ses réponses. Le site promet de ne pas mesurer son audience : le
nombre de visiteurs n'y est donc pas.
"""
from __future__ import annotations

import datetime
import hashlib
import hmac
import os
import secrets

from . import accounts, topics
from .db import ApiError, count, hit, iso, now
from .version import VERSION

MIN_KEY = 24
DAYS = 30                    # connexion ouverte, et longueur des courbes
ZONE = "Europe/Paris"        # une journée commence à minuit à Paris
KINDS = ("idea", "problem", "other")
MAX_MESSAGE = 2000
MAX_PER_DAY = 10             # messages par compte et par jour
PAGE = 50


# ------------------------------------------------------------------ la clé

def _key() -> str:
    value = (os.environ.get("OPIDIA_ADMIN") or "").strip()
    if len(value) < MIN_KEY:
        raise ApiError(404, "address", "Le suivi est fermé : la variable OPIDIA_ADMIN manque.")
    return value


def _print(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def enter(db, key, ip: str) -> str:
    """Rend le jeton de la connexion, à garder dans un cookie."""
    good = _key()
    if count(db, "admin|" + ip, accounts.WINDOW) >= accounts.MAX_FAILS_PER_IP:
        raise ApiError(429, "too_many", "Trop d'essais. Réessayez dans 10 minutes.")
    if not isinstance(key, str) or not hmac.compare_digest(_print(key.strip()), _print(good)):
        hit(db, "admin|" + ip, accounts.MAX_FAILS_PER_IP, accounts.WINDOW)
        raise ApiError(403, "key", "Ce n'est pas la bonne clé.")
    token, moment = secrets.token_urlsafe(32), now()
    db.sessions.insert_one({"_id": _print(token), "account": None, "admin": _print(good), "at": moment,
                            "expires_at": moment + datetime.timedelta(days=DAYS)})
    return token


def check(db, token) -> None:
    good = _key()
    if not token or len(token) > 100 or not db.sessions.find_one(
            {"_id": _print(token), "admin": _print(good), "expires_at": {"$gt": now()}}, {"_id": 1}):
        raise ApiError(401, "admin", "Entrez la clé de l'équipe.")


def leave(db, token) -> None:
    if token:
        db.sessions.delete_one({"_id": _print(token), "account": None})


# ------------------------------------------------------- l'accueil d'un nouveau compte
#
# Après l'inscription, on remercie, on rassure sur la clé d'accès, puis chacun choisit ses centres d'intérêt (pile.py).
# À la visite suivante, une question : « Qu'est-ce qui vous intéresse dans le projet ? ». Les réponses sont gardées sans le
# compte, comme les messages : on sait combien de fois chaque raison a été choisie, jamais par qui. Elles parlent du projet : elles
# ne servent pas à choisir des cartes.
# Le compte retient seulement que l'accueil a été vu, et que la question reste à poser, pour ne rien montrer deux fois.

INTERESTS = ("voice", "others", "anonymous", "no_bots", "front", "feed", "advice", "my_ai", "alternative", "curious")


def welcome(db, account: dict, choices, lang: str) -> dict:
    """choices : None, l'accueil est vu ; une liste, la réponse à la question, une seule fois (vide : la question est passée)."""
    if choices is None:
        db.accounts.update_one({"_id": account["_id"], "welcomed": {"$ne": True}}, {"$set": {"welcomed": True, "to_ask": True}})
    else:
        choices = [c for c in INTERESTS if isinstance(choices, list) and c in choices]
        first = db.accounts.update_one({"_id": account["_id"], "$or": [{"to_ask": True}, {"welcomed": {"$ne": True}}]},
                                       {"$set": {"welcomed": True}, "$unset": {"to_ask": ""}})
        if first.modified_count and choices:
            db.interests.insert_one({"_id": secrets.token_hex(12), "choices": choices, "lang": lang,
                                     "day": now().strftime("%Y-%m-%d")})
    return db.accounts.find_one({"_id": account["_id"]})


def others(db) -> dict:
    """« Et les autres, pourquoi sont-ils là ? » : ce que les inscrits ont coché, montré à celui qui vient de répondre.

    Des totaux seulement, et comme tout résultat d'Opidia, pas avant topics.MIN_NOTES réponses : avec deux ou trois
    réponses, on devinerait ce qu'a coché la personne d'avant."""
    found = _interests(db)
    need = max(0, topics.MIN_NOTES - found["answers"])
    return {"answers": found["answers"], "min": topics.MIN_NOTES, "need": need,
            "choices": [] if need else found["choices"]}


def _interests(db) -> dict:
    counts = {c["_id"]: c["n"] for c in db.interests.aggregate(
        [{"$unwind": "$choices"}, {"$group": {"_id": "$choices", "n": {"$sum": 1}}}])}
    return {"answers": db.interests.count_documents({}),
            "choices": [{"id": c, "n": counts.get(c, 0)} for c in INTERESTS]}


# « Ces suggestions vous correspondent-elles ? » : demandé une fois, après dix cartes choisies d'après les centres d'intérêt.
# Trois compteurs, un par réponse, et pour chacun le total des cartes passées parmi ces dix premières. Ni le compte, ni ses thèmes, ni
# ses notes : rien ne dit qui a répondu quoi. Le compte retient seulement que la question a été posée.

FITS, FIRST = ("yes", "partly", "no"), 10


def fit(db, account: dict, answer, passed) -> None:
    if answer is not None and (answer not in FITS or type(passed) is not int or not 0 <= passed <= FIRST):
        raise ApiError(400, "request", "Oui, en partie ou non.")
    first = db.accounts.update_one({"_id": account["_id"], "fit": {"$ne": True}}, {"$set": {"fit": True}})
    if first.modified_count and answer:
        db.fits.update_one({"_id": answer}, {"$inc": {"n": 1, "passed": passed}}, upsert=True)


def _fits(db) -> dict:
    kept = {f["_id"]: f for f in db.fits.find()}
    return {"first": FIRST, "answers": [{"id": a, "n": kept.get(a, {}).get("n", 0), "passed": kept.get(a, {}).get("passed", 0)} for a in FITS]}


# ------------------------------------------------------------- les messages

def send(db, account: dict, kind, text, lang: str) -> None:
    """« Votre avis sur Opidia ». Le message est gardé sans le compte : rien ne dit qui l'a écrit.
    Manifeste : « L'anonymat protège la liberté de parole. »"""
    text = text.strip() if isinstance(text, str) else ""
    if kind not in KINDS:
        raise ApiError(400, "kind", "Genre de message inconnu.")
    if not text:
        raise ApiError(400, "text_empty", "Le message est vide.")
    if len(text) > MAX_MESSAGE:
        raise ApiError(400, "text_long", "Le message est trop long.")
    if not hit(db, "feedback|" + account["_id"], MAX_PER_DAY, 86400):
        raise ApiError(429, "feedback_many", "Beaucoup de messages aujourd'hui.")
    db.feedback.insert_one({"_id": secrets.token_hex(12), "kind": kind, "text": text, "lang": lang,
                            "version": VERSION, "at": now(), "done": False})


def messages(db, kind: str, page: int) -> dict:
    """Les plus récents d'abord ; ceux qui sont déjà traités passent à la fin."""
    query = {"kind": kind} if kind in KINDS else {}
    found = list(db.feedback.find(query).sort([("done", 1), ("at", -1), ("_id", 1)]).skip(page * PAGE).limit(PAGE + 1))
    return {"items": [{"id": m["_id"], "kind": m["kind"], "text": m["text"], "lang": m["lang"],
                       "version": m["version"], "at": iso(m["at"]), "done": m["done"]} for m in found[:PAGE]],
            "more": len(found) > PAGE,
            "todo": {k: db.feedback.count_documents({"kind": k, "done": False}) for k in KINDS}}


def mark(db, message_id: str, done) -> None:
    if not isinstance(done, bool):
        raise ApiError(400, "request", "« done » vaut vrai ou faux.")
    if not db.feedback.update_one({"_id": message_id}, {"$set": {"done": done}}).matched_count:
        raise ApiError(404, "item", "Message introuvable.")


# --------------------------------------------------------------- les totaux

def _groups(collection, field: str, query=None) -> list:
    """[(valeur, nombre)], du plus grand au plus petit."""
    rows = collection.aggregate([{"$match": query or {}}, {"$group": {"_id": "$" + field, "n": {"$sum": 1}}}])
    return sorted(((r["_id"], r["n"]) for r in rows), key=lambda r: (-r[1], str(r[0])))


def _per_day(collection, field: str, since, amount=1) -> dict:
    rows = collection.aggregate([
        {"$match": {field: {"$gte": since}}},
        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$" + field, "timezone": ZONE}},
                    "n": {"$sum": amount}}}])
    return {r["_id"]: r["n"] for r in rows}


def _new_ratings(db, since) -> int:
    """D'après le journal des notes, comme la courbe : une note changée n'est pas une note de plus."""
    row = next(db.events.aggregate([{"$match": {"at": {"$gte": since}}}, {"$group": {"_id": None, "n": {"$sum": "$new"}}}]), None)
    return max(0, row["n"]) if row else 0


def _activity(db, day, week) -> list:
    """Ce que les gens ont fait : en tout, depuis sept jours, depuis vingt-quatre heures."""
    kept = {"deleted": False}
    ratings = {"id": "ratings", "total": db.ratings.count_documents({"value": {"$ne": None}}),
               "week": _new_ratings(db, week), "day": _new_ratings(db, day)}
    rows = (("none", db.ratings, {"value": None}),
            ("comments", db.comments, kept), ("links", db.links, {}), ("blogs", db.blogs, {}),
            ("pushes", db.pushes, {}), ("voices", db.voices, {}))
    return [ratings] + [{"id": name, "total": box.count_documents(query),
                         "week": box.count_documents(dict(query, at={"$gte": week})),
                         "day": box.count_documents(dict(query, at={"$gte": day}))} for name, box, query in rows]


def stats(db, lang: str) -> dict:
    moment = now()
    day, week = moment - datetime.timedelta(days=1), moment - datetime.timedelta(days=7)
    # Une journée de plus que la courbe : la première n'est pas coupée au milieu.
    since = moment - datetime.timedelta(days=DAYS + 1)
    active = set()
    for box in (db.ratings, db.comments, db.links, db.blogs, db.pushes):
        active.update(box.distinct("account", {"at": {"$gte": week}}))
    ages = {}
    for year, n in _groups(db.accounts, "birth_year"):
        label = accounts.age_range(year) if year else None
        ages[label] = ages.get(label, 0) + n
    order = [label for _, label in accounts.AGES] + [None]
    topics = db.topics.find({"stats.n": {"$gt": 0}, "closed": None}, {"titles": 1, "name": 1, "stats.n": 1}).sort([("stats.n", -1), ("_id", 1)]).limit(10)
    return {
        "at": iso(moment), "phase": accounts.PHASE, "version": VERSION, "days_shown": DAYS,
        "accounts": {"total": db.accounts.count_documents({}),
                     "week": db.accounts.count_documents({"created_at": {"$gte": week}}),
                     "day": db.accounts.count_documents({"created_at": {"$gte": day}}),
                     "active": len(active - {None})},
        "countries": [{"id": c, "n": n} for c, n in _groups(db.accounts, "country")],
        "sexes": [{"id": s, "n": n} for s, n in _groups(db.accounts, "sex")],
        "ages": [{"id": a, "n": ages[a]} for a in order if a in ages],
        "days": {"accounts": _per_day(db.accounts, "created_at", since),
                 "ratings": _per_day(db.events, "at", since, "$new")},
        "activity": _activity(db, day, week),
        "topics": [{"id": t["_id"], "n": t["stats"]["n"],
                    "title": t["titles"].get(lang) or t["titles"].get("fr") or t.get("name") or next(iter(t["titles"].values()), t["_id"])}
                   for t in topics],
        "feedback": {"total": db.feedback.count_documents({}),
                     "todo": db.feedback.count_documents({"done": False})},
        "interests": _interests(db), "fits": _fits(db)}
