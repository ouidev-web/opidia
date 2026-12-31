"""Le solde, les voix reçues et le statut de chaque personne, catégorie par catégorie.

Règles 4, 5 et 18 à 22 de PROPOSITION-REGLES.md. Les nombres sont tous ici : pour les
changer, il suffit de modifier les lignes qui suivent.

Ce qui est simplifié pendant le pilote : le statut est recalculé tout de suite (pas
le 1er du mois), une voix donnée n'expire pas au bout de 6 mois, et la limite de 2 réponses
par discussion n'est pas appliquée.

Charte : « Un million d'abonnés, un abonnement payant ou une part du capital ne donneront aucun poids supplémentaire à une note. »
Donner sa voix change ce que l'autre peut publier (LEVELS), et rien d'autre : ce fichier ne lit et n'écrit aucune note.

Le texte long (le blogue) a son propre solde, avec les nombres de l'article de presse. Il est
entré dans la proposition de règles le 19 décembre 2026 (règle 4 et tableau des statuts).
"""
from __future__ import annotations

import datetime

from pymongo import UpdateOne
from pymongo.errors import DuplicateKeyError

from . import accounts, press, une
from .db import ApiError, iso, now, recount
from .topics import SECTIONS

# Transparence : « Les soutiens reçus peuvent faire évoluer le statut de la personne choisie et augmenter ce qu'elle peut publier. » (LEVELS)
# Transparence : « Dans une rubrique, déléguer sa voix réduit d'un commentaire votre droit de parole hebdomadaire. » (VOICE_COST)
# statut : (commentaires, articles de presse, textes longs) par semaine et par catégorie
LEVELS = {"member": (3, 1, 1), "voice": (10, 2, 2), "big_voice": (25, 5, 5)}
# Voix reçues dans une catégorie. Pour devenir Voice, la règle proposée dit 500 : c'est 5 pendant
# le pilote. Le nombre écrit à l'écran (`v_3_p`, web/app/app.js) vient d'ici.
VOICE, BIG_VOICE = 5, 50000
VOICE_COST = 1                      # commentaires par semaine, pour qui donne sa voix
REPLIES = 10                        # réponses par jour, toutes catégories réunies
DEFAULT = "society"                 # un article dont on ne devine pas la catégorie
# Pendant ces phases, le fondateur d'Opidia partage des articles sans limite de nombre, depuis la page de l'équipe (posts.share, sans compte).
# L'app l'écrit dans les règles et sur chacun de ces articles. Ils sont classés comme les autres (une.py). À la phase suivante, c'est fermé.
FOUNDER_PHASES = ("test", "pilote")


def founder() -> bool:
    return accounts.PHASE in FOUNDER_PHASES


# ------------------------------------------------------------ les périodes (heure universelle)

def day_start() -> datetime.datetime:
    return now().replace(hour=0, minute=0, second=0, microsecond=0)


def week_start() -> datetime.datetime:
    return day_start() - datetime.timedelta(days=now().weekday())


def _week() -> str:
    return week_start().date().isoformat()


def check_section(section) -> str:
    if not isinstance(section, str) or section not in SECTIONS:
        raise ApiError(400, "section", "Catégorie inconnue.")
    return section


# --------------------------------------------------------------- le comptage

# Une ligne qui vient d'être créée, avant son premier comptage.
EMPTY = {"voices": 0, "level": "member", "week": "", "comments": 0, "articles": 0, "blogs": 0, "posts": 0}


def refresh(db, account_id, section) -> None:
    """Recompte la ligne d'une personne dans une catégorie, à partir de ce qui existe.
    Supprimer un commentaire de la semaine le rend donc au solde.
    Deux comptages au même instant : le plus récent reste (recount, dans db.py)."""
    if not account_id or section not in SECTIONS:
        return
    mine = {"account": account_id, "section": section}

    def line() -> dict:
        week = {"at": {"$gte": week_start()}}
        voices = db.voices.count_documents({"to": account_id, "section": section})
        return {
            "voices": voices, "level": _level(db, mine, voices), "week": _week(),
            "comments": db.comments.count_documents(dict(mine, parent=None, **week)),
            "articles": db.links.count_documents(dict(mine, **week)),
            "blogs": db.blogs.count_documents(dict(mine, **week)),
            "posts": sum(c.count_documents(dict(mine, hidden=False))
                         for c in (db.comments, db.links, db.blogs)),
            "at": now()}
    recount(db.standings, mine, "line", line, new=dict(EMPTY, at=now()))


def _level(db, mine: dict, voices: int) -> str:
    """Membre, Voice ou Big Voice. Il faut aussi plus de ▲ que de ▼ sur ce qu'on a écrit
    (commentaires et textes longs)."""
    if voices < VOICE:
        return "member"
    score = sum(next(c.aggregate([
        {"$match": mine}, {"$group": {"_id": None, "score": {"$sum": "$score"}}}]), {"score": 0})["score"]
        for c in (db.comments, db.blogs))
    if score <= 0:
        return "member"
    return "big_voice" if voices >= BIG_VOICE else "voice"


def balance(db, account: dict) -> dict:
    """Ce qu'il reste à écrire cette semaine, et à qui la personne a donné sa voix."""
    me = {"account": account["_id"]}
    lines = {d["section"]: d for d in db.standings.find(me)}
    given = {v["section"]: v["to"] for v in db.voices.find(me)}
    names = {a["_id"]: a["pseudo"] for a in db.accounts.find(
        {"_id": {"$in": list(given.values())}}, {"pseudo": 1})}
    sections = []
    for section in SECTIONS:
        line = lines.get(section) or {}
        level, fresh = line.get("level", "member"), line.get("week") == _week()
        comments, articles, blogs = LEVELS[level]
        if section in given:
            comments -= VOICE_COST
        sections.append({
            "section": section, "level": level, "voices": line.get("voices", 0),
            "comments": _left(comments, line["comments"] if fresh else 0),
            "articles": _left(articles, line["articles"] if fresh else 0),
            "blogs": _left(blogs, line.get("blogs", 0) if fresh else 0),
            "to": names.get(given.get(section))})
    used = db.comments.count_documents(dict(me, parent={"$ne": None}, at={"$gte": day_start()}))
    return {"comments": sum(s["comments"]["left"] for s in sections),
            "articles": sum(s["articles"]["left"] for s in sections),
            "blogs": sum(s["blogs"]["left"] for s in sections),
            "replies": _left(REPLIES, used), "sections": sections,
            "reset": iso(week_start() + datetime.timedelta(days=7)),
            "rules": {"comments": LEVELS["member"][0], "articles": LEVELS["member"][1],
                      "blogs": LEVELS["member"][2],
                      "replies": REPLIES, "voice": VOICE, "big_voice": BIG_VOICE, "founder": founder(),
                      "une": {"hours": une.HOURS, "enough": une.ENOUGH, "weight": une.WEIGHT, "first": une.FIRST,
                              "per_paper": une.PER_PAPER, "one_in": une.ONE_IN}}}          # l'app les écrit telles quelles


def _left(maximum: int, used: int) -> dict:
    return {"left": max(0, maximum - used), "max": maximum}


def check(db, account: dict, kind: str, section: str = "") -> None:
    """Refuse un commentaire, un article, un texte long ou une réponse quand le solde est vide."""
    seen = balance(db, account)
    if kind == "replies":
        left = seen["replies"]["left"]
    else:
        left = next(s for s in seen["sections"] if s["section"] == section)[kind]["left"]
    if not left:
        raise ApiError(409, "no_" + kind, "Le solde est vide.")


# ---------------------------------------------------------------- les voix

def give(db, account: dict, section, pseudo) -> None:
    """Donne sa voix dans une catégorie : une seule personne à la fois, la nouvelle
    remplace l'ancienne. Sans pseudo, la personne reprend sa voix."""
    query = {"account": account["_id"], "section": check_section(section)}
    if pseudo is None:
        old = db.voices.find_one_and_delete(query)
        if old:
            refresh(db, old["to"], section)
        return
    person = db.accounts.find_one({"pseudo_key": pseudo.lower()}) if isinstance(pseudo, str) else None
    if not accounts.is_complete(person):
        raise ApiError(404, "profile", "Profil introuvable.")
    if person["_id"] == account["_id"]:
        raise ApiError(403, "own_voice", "On ne se donne pas sa propre voix.")
    if not db.standings.find_one({"account": person["_id"], "section": section, "posts": {"$gt": 0}}):
        raise ApiError(409, "no_posts", "Cette personne n'a rien écrit dans cette catégorie.")
    change = {"$set": {"to": person["_id"], "at": now()}}
    try:
        old = db.voices.find_one_and_update(query, change, upsert=True)
    except DuplicateKeyError:          # deux envois au même instant : le second remplace
        old = db.voices.find_one_and_update(query, change)
    if old and old["to"] != person["_id"]:
        refresh(db, old["to"], section)
    refresh(db, person["_id"], section)


def public(db, account_id: str) -> list:
    """Ce que tout le monde voit sur un profil. Jamais qui a donné sa voix."""
    lines = {d["section"]: d for d in db.standings.find({"account": account_id})}
    return [{"section": s, "posts": lines[s]["posts"], "voices": lines[s]["voices"],
             "level": lines[s]["level"]}
            for s in SECTIONS if s in lines and (lines[s]["posts"] or lines[s]["voices"])]


def levels(db, ids) -> dict:
    """Les badges à montrer à côté des pseudos : {(compte, catégorie): statut}."""
    return {(d["account"], d["section"]): d["level"] for d in db.standings.find(
        {"account": {"$in": list(ids)}, "level": {"$ne": "member"}})}


def forget(db, account_id: str) -> None:
    """Le compte est supprimé : ses voix données et reçues disparaissent avec lui."""
    given = list(db.voices.find({"account": account_id}))
    db.voices.delete_many({"$or": [{"account": account_id}, {"to": account_id}]})
    for voice in given:
        refresh(db, voice["to"], voice["section"])
    db.standings.delete_many({"account": account_id})


# ------------------------------------------- ce qui a été écrit avant le solde

def migrate(db) -> None:
    """Range dans une catégorie ce qui a été publié avant, puis compte. Une seule fois, et de
    nouveau quand les seuils changent : chacun a tout de suite le bon statut."""
    done = {"version": 1, "limits": [VOICE, BIG_VOICE]}
    if db.meta.find_one(dict(done, _id="standing")):
        return
    topic = {t["_id"]: t["section"] for t in db.topics.find({}, {"section": 1})}
    links = {}
    for item in db.links.find({}, {"topic": 1, "url": 1, "section": 1}):
        links[item["_id"]] = item.get("section") or topic.get(item["topic"]) \
            or press.guess_section(item["url"]) or DEFAULT
    changes = [UpdateOne({"_id": i, "section": {"$exists": False}}, {"$set": {"section": s}})
               for i, s in links.items()]
    if changes:
        db.links.bulk_write(changes)
    changes = [UpdateOne({"_id": c["_id"]}, {"$set": {"section": (
        topic if c["kind"] == "topic" else links).get(c["target"], DEFAULT)}})
        for c in db.comments.find({"section": {"$exists": False}}, {"kind": 1, "target": 1})]
    if changes:
        db.comments.bulk_write(changes)
    pairs = {(d["account"], d["section"]) for name in ("comments", "links", "blogs")
             for d in db[name].find({"account": {"$ne": None}}, {"account": 1, "section": 1})}
    pairs |= {(d["account"], d["section"]) for d in db.standings.find({}, {"account": 1, "section": 1})}
    for account_id, section in pairs:
        refresh(db, account_id, section)
    db.meta.update_one({"_id": "standing"}, {"$set": done}, upsert=True)
