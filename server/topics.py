"""Les sujets (pages Wikipédia), les notes, les résultats et les tendances.

Piliers : « Votre note pèse autant que celle d'un influenceur. » Voir rate.
Manifeste : « Celle du milieu, la médiane, donne la mention majoritaire. » Voir summary, puis compare pour les ex æquo.
"""
from __future__ import annotations

import datetime
import functools
import json
import os
import re

from pymongo import DESCENDING, ReturnDocument, UpdateOne
from pymongo.errors import DuplicateKeyError, OperationFailure

from . import accounts, categories, countries, ia, roles, wiki
from .db import ApiError, iso, now, recount

VALUES = (-10, -3, 0, 3, 10)

# En dessous de ce nombre de notes, le détail d'un groupe (sexe, âge, nationalité)
# n'est pas montré : il permettrait de deviner la note de quelqu'un.
# Transparence : « Le résultat public ne signe pas votre note. »
MIN_GROUP = 5
# Avant MIN_NOTES notes, on dit combien il y en a, jamais ce qu'elles disent : une seule note n'est pas
# un « avis général », et la publier reviendrait à montrer la note de quelqu'un. C'est 2 dans la version de
# test, entre quelques testeurs, et 5 dès le pilote, comme pour un groupe.
# Transparence : « Par défaut, le pilote affiche le résultat à partir de cinq avis. » OPIDIA_MIN_NOTES permet de régler autrement.
MIN_NOTES = max(1, int(os.environ.get("OPIDIA_MIN_NOTES") or (2 if accounts.PHASE == "test" else 5)))
# Transparence : « Le seuil de 40 % est un choix d'affichage d'Opidia. » Dès 40 % de notes négatives et 40 % de positives, l'écran
# écrit « Avis divisés » à la place du mot de la note du milieu. Cette note reste calculée : la page du sujet la dit juste en dessous.
SPLIT = 0.4             # « avis divisés » : au moins 4 notes sur 10 négatives et au moins 4 sur 10 positives

WEEK = 7                # jours : ce qu'on appelle « tendance »
PERIODS = {"day": 1, "week": WEEK, "month": 30}     # les périodes des points chauds, en jours
HOT_GROUPS, HOT_EACH = 6, 3                         # sur la carte : catégories, et sujets par catégorie
HOT_MORE = 12                                       # sujets sur la carte d'une seule catégorie
SORTS = ("median", "low", "new", "score", "n")
TOP, LIST = 3, 50               # premiers d'une catégorie, lignes d'un classement
NO_EXTRACT = {"pages.%s.extract" % lang: 0 for lang in wiki.LANGS}      # une liste n'affiche pas les résumés : inutile de les lire
HERE = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(HERE, "seed.json")

# Les rubriques affichées, et les catégories de categories.py qui vont dans chacune.
SECTIONS = {
    "politics": "politics p-politics",
    "sports": "sport p-sport",
    "culture": "apps-games games books movies music tv-shows arts food culture-other p-art p-music p-fashion",
    "society": "ideas history media other p-media p-spiritual p-other",
    "economy": "economy p-business",
    "environment": "nature",
    "science": "science p-science",
    "health": "health",
    "places": "travels",
}
_SECTION_OF = {c: name for name, ids in SECTIONS.items() for c in ids.split()}

# Transparence : « S'abstenir n'ajoute aucune note. »
NO_OPINION = "none"    # « Pas d'avis » : une réponse à part, qui n'est pas une note (en base : value = None)
EMPTY = {"n": 0, "sum": 0, "dist": [0, 0, 0, 0, 0], "none": 0}

# Personnalités et sujets ne se mélangent pas. Une personnalité est rangée par son métier
# (categories.py, d'après Wikidata) ; un sujet, par sa rubrique.
KINDS = ("people", "things")
PEOPLE = tuple(c["id"] for c in categories.CATEGORIES if c["family"] == "people")
GROUPS = {"people": PEOPLE, "things": tuple(SECTIONS)}


def kind_of(topic: dict) -> str:
    return "people" if topic.get("category") in PEOPLE else "things"


def group_of(topic: dict) -> str:
    return topic["category"] if topic.get("category") in PEOPLE else topic["section"]


def scope(kind: str, group="") -> dict:
    """Le filtre d'une famille (personnalités ou sujets) et, si on en demande, d'une ou de plusieurs catégories."""
    wanted = [g for g in ([group] if isinstance(group, str) else group) if g in GROUPS[kind]]
    if kind == "people":
        return {"category": {"$in": wanted or list(PEOPLE)}, "closed": None}
    query = {"category": {"$nin": list(PEOPLE)}, "closed": None}        # closed : une page fermée n'est jamais proposée
    if wanted:
        query["section"] = {"$in": wanted}
    return query


# « En vie » : une personne dont la fiche a été lue sur Wikidata, et qui n'y a pas de date de décès. « Disparues » : une date, même
# sans année connue (0). Une page dont on ne sait rien (le champ manque), ou un groupe de musique, n'est ni dans l'une ni dans l'autre.
LIVES = {"alive": {"human": True, "died": {"$type": "null"}}, "dead": {"died": {"$type": "number"}}}
OLDEST = 120            # personne n'a dépassé cet âge : une fiche sans date de décès, mais née avant, est celle d'une personne disparue


def finer(kind: str, group: str) -> list:
    """Les rôles (personnalités) ou les rubriques (sujets) d'une catégorie."""
    return roles.of_category(group) if kind == "people" else roles.of_categories(SECTIONS[group].split())


def narrow(kind: str, groups=(), found=(), life: str = "", country: str = "", offered: bool = False) -> dict:
    """La recherche en base d'une sélection. C'est la seule règle de filtrage : les cartes à noter, les choix encore possibles (pile.py)
    et les classements (ranking) passent tous par ici.

    groups : des catégories, réunies. found : des rôles ou des rubriques, réunis ; ils remplacent alors la catégorie, parce qu'une
    personnalité garde sa place dans son deuxième rôle même si sa grande catégorie est une autre.
    life, country : pour les personnalités seulement. Une page sans pays connu ne sort pas quand on en choisit un.
    offered : pour les cartes à noter, la liste proposée dans ce pays (`home`, tools/pile_pays.py) s'ajoute aux personnes dont la
    page Wikipédia donne ce pays. Un classement ne la prend pas : il ne dit d'une personne que ce que sa page en dit."""
    query = scope(kind) if found else scope(kind, groups)
    if found:
        query["roles"] = {"$in": list(found)}
    if kind == "people":
        query.update(LIVES.get(life) or {})
        if country and offered:
            query["$or"] = [{"countries": country}, {"home." + country: {"$exists": True}}]
        elif country:
            query["countries"] = country
    return query


def groups_there(db, kind: str) -> list:
    """Les catégories où il y a quelque chose, dans l'ordre d'affichage."""
    field = "category" if kind == "people" else "section"
    there = set(db.topics.distinct(field, scope(kind)))
    return [g for g in GROUPS[kind] if g in there]


# ----------------------------------------------------------------- sujets

_classes = None


def _known_classes() -> dict:
    """Arbre des classes les plus courantes, livré avec le serveur."""
    global _classes
    if _classes is None:
        with open(os.path.join(HERE, "wd_classes.json"), encoding="utf-8") as handle:
            _classes = json.load(handle)
    return _classes


def _parents(db, starts) -> dict:
    """Remonte l'arbre des classes de Wikidata ; ne demande que ce qu'on ignore encore."""
    parents, frontier, seen = {}, set(starts), set(starts)
    shipped = _known_classes()
    for _ in range(categories.MAX_DEPTH):
        if not frontier:
            break
        known = {q: shipped[q] for q in frontier if q in shipped}
        rest = [q for q in frontier if q not in known]
        if rest:
            known.update({d["_id"]: d["parents"] for d in db.classes.find({"_id": {"$in": rest}})})
        missing = sorted(q for q in rest if q not in known)
        for start in range(0, len(missing), wiki.BATCH):
            fetched = wiki.class_parents(missing[start:start + wiki.BATCH])
            if fetched:
                db.classes.bulk_write([UpdateOne({"_id": q}, {"$set": {"parents": p}}, upsert=True)
                                       for q, p in fetched.items()])
            known.update(fetched)
        parents.update(known)
        frontier = {p for q in frontier for p in known.get(q, ())} - seen
        seen |= frontier
    return parents


BAND = "Q215380"            # « groupe de musique » dans Wikidata : rangé avec les personnalités de la musique
RETRY = datetime.timedelta(hours=1)     # l'IA n'a pas répondu : on ne lui redemande pas avant
AI_PER_DAY = max(0, int(os.environ.get("OPIDIA_AI_PER_DAY") or 2000))      # pages lues par l'IA en un jour, au plus


def classify(db, qid: str, facts: dict, description: str) -> dict:
    """La grande catégorie d'une page, et les faits qui viennent de Wikidata : est-ce une personne (human),
    l'année de son décès (died : None s'il n'y en a pas, 0 si l'année n'est pas connue). Un groupe de musique
    reçoit ici son rôle, par règle. closed : le motif qui ferme la page à la note, ou None (categories.closed)."""
    parents = _parents(db, categories.start_classes(qid, facts))
    result = categories.classify(qid, facts, parents, description)
    human = bool(result.get("human"))
    died = facts.get("died") if human else None
    if human and died is None and (facts.get("dead") or (facts.get("born") or now().year) < now().year - OLDEST):
        died = 0
    shut = roles.CLOSED_BY_HAND[qid] if qid in roles.CLOSED_BY_HAND else categories.closed(qid, facts, parents)
    out = {"category": result["category"], "section": _SECTION_OF[result["category"]],
           "class_version": categories.VERSION, "human": human, "died": died, "closed": shut}
    if result.get("via") == BAND and result["category"] in PEOPLE:
        out.update(roles=[roles.GROUP], why=[], role_by="regle", role_version=roles.VERSION)
    return out


def _ai_page(topic: dict) -> dict:
    """La fiche qu'on fait lire à l'IA : la page en français si on l'a, sinon celle qu'on a."""
    pages = topic.get("pages") or {}
    return pages.get("fr") or pages.get("en") or next(iter(pages.values()), {})


def _ai_turn(db) -> bool:
    """Compte une page de plus lue par l'IA aujourd'hui ; faux sans clé, ou une fois le plafond du jour atteint.
    La dépense a ainsi une limite, même si quelqu'un ouvre des pages à la chaîne."""
    if not ia.available():
        return False
    day = now().strftime("%Y-%m-%d")
    seen = db.meta.find_one_and_update({"_id": "ia", "day": day}, {"$inc": {"n": 1}},
                                       return_document=ReturnDocument.AFTER)
    if seen is None:                            # premier appel du jour
        db.meta.update_one({"_id": "ia"}, {"$set": {"day": day, "n": 1}}, upsert=True)
        return AI_PER_DAY >= 1
    return seen["n"] <= AI_PER_DAY


def role_fields(db, qid: str, found: dict, page: dict) -> dict:
    """Le ou les rôles d'une personnalité, ou la rubrique d'un sujet (server/roles.py), prêts à être écrits en base.

    found : ce que classify vient de rendre, ou le sujet tel qu'il est en base. Dans l'ordre : la liste à la main,
    la règle (un groupe de musique), puis l'IA. La grande catégorie suit le premier rôle, ou la rubrique. Deux
    rubriques ferment la page (roles.CLOSED_RUBRICS : les religions, les groupes de personnes).
    L'IA n'a pas répondu, ou il n'y a pas de clé : rien n'est décidé, on note l'heure de l'essai (role_try) et la
    page garde sa catégorie. Jamais bloquant : ia.ask ne lève pas d'erreur."""
    done = {"why": [], "role_version": roles.VERSION}
    if found.get("closed"):                     # une page fermée n'est pas classée : rien à demander
        return dict(done, roles=[], role_by=None)
    if qid in roles.BY_HAND:
        done.update(roles=roles.clean(roles.BY_HAND[qid]), role_by="main",
                    countries=list(roles.COUNTRIES_BY_HAND.get(qid, ())), where="")
    elif found.get("role_by") == "regle":
        return {"role_version": roles.VERSION}
    elif not found.get("human") and found.get("category") in PEOPLE:
        return dict(done, roles=[], role_by=None)       # un duo, une famille : ni une personne, ni un sujet
    elif not found.get("human"):
        answer = ia.ask_topic(page) if _ai_turn(db) else None
        if answer is None:
            return {"role_try": now()}
        done.update(roles=roles.clean(answer["roles"]), why=answer["why"], role_by="ia")
    else:
        answer = ia.ask(page) if _ai_turn(db) else None
        if answer is None:
            return {"role_try": now()}
        done.update(roles=roles.clean(answer["roles"]), why=answer["why"], role_by="ia",
                    countries=answer["countries"], where=answer["where"])
        if qid in roles.COUNTRIES_BY_HAND:
            done.update(countries=list(roles.COUNTRIES_BY_HAND[qid]), where="")
    if done["roles"]:
        done["category"] = roles.CATEGORY[done["roles"][0]]
        done["section"] = _SECTION_OF[done["category"]]
        if qid not in roles.CLOSED_BY_HAND:
            done["closed"] = roles.CLOSED_RUBRICS.get(done["roles"][0])
    return done


def _role_due(topic: dict) -> bool:
    """Faut-il (re)demander le rôle ou la rubrique de cette page ? Oui si elle n'est pas à jour et qu'on peut y
    répondre : par la liste à la main, sans rien demander, ou parce que l'IA est branchée et n'a pas été essayée
    depuis peu."""
    if topic.get("role_version") == roles.VERSION:
        return False
    if topic["_id"] in roles.BY_HAND or topic.get("closed") \
            or not topic.get("human") and topic.get("category") in PEOPLE:
        return True
    tried = topic.get("role_try")
    return ia.available() and (tried is None or now() - tried > RETRY)


def _land(page: dict, lands) -> dict:
    """Le pays d'une personnalité quand ni l'IA ni la liste à la main n'en donnent : la nationalité de sa fiche Wikidata
    (countries.of_wikidata). Sans pays, une page ne sort que dans « Tous les pays » (narrow).

    page : la page telle qu'elle va être écrite. lands est gardé avec elle : il dit que la fiche a été lue pour cela, et il reste
    le pays de la page si l'IA, redemandée plus tard, n'en trouve pas. Un pays donné par l'IA ou à la main passe toujours devant."""
    lands = list(lands or ())
    out = {} if page.get("lands") == lands else {"lands": lands}
    if lands and page.get("human") and not page.get("closed") and not page.get("countries"):
        out.update(countries=lands, where="")
    return out


def _land_due(page: dict) -> bool:
    """Faut-il lire la nationalité dans Wikidata ? Oui pour une personne ouverte à la note, sans pays, hors de la liste de départ
    (son pays est décidé avec le catalogue), et dont la fiche n'a pas encore été lue pour cela."""
    return bool(page.get("human")) and page.get("seed") is None and not page.get("closed") \
        and not page.get("countries") and "lands" not in page


def ensure(db, lang: str, title) -> dict:
    """Le sujet de cette page Wikipédia ; créé s'il n'existe pas encore.

    La page est relue chez Wikipédia : on ne croit pas le navigateur sur parole.
    """
    title = " ".join(title.split()) if isinstance(title, str) else ""
    if lang not in wiki.LANGS or not 0 < len(title) <= 255 or re.search(r"[|#<>\[\]{}]", title):
        raise ApiError(400, "topic", "Page inconnue.")
    known = db.topics.find_one({"titles.%s" % lang: title})
    if known:
        return known
    page = wiki.page(lang, title)
    if page is None:
        raise ApiError(404, "topic", "Cette page n'existe pas sur Wikipédia.")
    qid = page.pop("qid")
    topic = {"_id": qid, "titles": {lang: page["title"]}, "pages": {lang: page},
             "category": "other", "section": "society", "class_version": 0,
             "stats": dict(EMPTY), "at": now()}
    try:
        entity = wiki.entities([qid])[qid]
        topic["titles"] = dict(entity["titles"], **{lang: page["title"]})
        found = classify(db, qid, entity["facts"], page["desc"] if lang == "fr" else "")
        topic.update(found)
        topic.update(role_fields(db, qid, found, page))
        if topic.get("human"):
            topic.update(_land(topic, countries.of_wikidata(entity["facts"].get("citizenships"))))
    except wiki.WikiUnavailable:
        pass                 # le sujet existe quand même ; il sera rangé plus tard
    try:
        db.topics.insert_one(topic)
    except DuplicateKeyError:    # déjà connu sous un autre titre ou dans une autre langue
        db.topics.update_one({"_id": qid}, {"$set": {"titles.%s" % lang: page["title"],
                                                     "pages.%s" % lang: page}})
    return db.topics.find_one({"_id": qid})


def get(db, qid) -> dict:
    topic = db.topics.find_one({"_id": qid}) if wiki.is_qid(qid) else None
    if topic is None:
        raise ApiError(404, "topic", "Sujet inconnu.")
    return topic


def opened(db, qid) -> dict:
    """Un sujet sur lequel on peut donner son avis : une page fermée se lit, mais ne se note ni ne se commente."""
    topic = get(db, qid)
    if not topic.get("closed") and topic.get("class_version") != categories.VERSION:
        topic = complete(db, topic, "fr")           # rangée par une version d'avant : on relit la règle, une seule fois
    if topic.get("closed"):
        raise ApiError(403, "closed", "Cette page n'est pas ouverte sur Opidia.")
    return topic


def complete(db, topic: dict, lang: str) -> dict:
    """À l'ouverture d'un sujet : va chercher sa page dans la langue de l'interface
    si on ne l'a pas encore, et le range s'il ne l'est pas. Jamais bloquant."""
    changes, lands = {}, None
    try:
        if topic.get("class_version") != categories.VERSION:
            entity = wiki.entities([topic["_id"]])[topic["_id"]]
            found = classify(db, topic["_id"], entity["facts"],
                             (topic["pages"].get("fr") or {}).get("desc", ""))
            changes.update(found)
            changes.update(role_fields(db, topic["_id"], found, _ai_page(topic)))
            lands = countries.of_wikidata(entity["facts"].get("citizenships"))
            titles = dict(entity["titles"], **topic["titles"])
            changes["titles"] = topic["titles"] = titles
        elif _role_due(topic):
            changes.update(role_fields(db, topic["_id"], topic, _ai_page(topic)))
        page = dict(topic, **changes)
        if lands is None and _land_due(page):       # une page ouverte avant que la nationalité soit lue, ou sans réponse de l'IA
            lands = countries.of_wikidata(wiki.entities([topic["_id"]])[topic["_id"]]["facts"].get("citizenships"))
        if page.get("human") and (lands is not None or "lands" in page):
            changes.update(_land(page, page["lands"] if lands is None else lands))
        if lang in topic["titles"] and lang not in topic["pages"]:
            page = wiki.page(lang, topic["titles"][lang])
            if page and page.pop("qid") == topic["_id"]:
                changes["pages.%s" % lang] = page
    except wiki.WikiUnavailable:
        pass
    if not changes:
        return topic
    db.topics.update_one({"_id": topic["_id"]}, {"$set": changes})
    return db.topics.find_one({"_id": topic["_id"]})


SEED_KEEPS = ("category", "section", "class_version", "human", "died", "closed", "roles", "why", "role_by",
              "role_version", "countries", "where", "name", "about", "home")


def _close_known(db) -> None:
    """Quand les règles changent : les pages déjà en base, hors de la liste de départ, sont revues sans attendre qu'on
    y revienne, pour qu'une page à fermer sorte tout de suite des classements. Quatre demandes à Wikidata au plus, sans
    remonter les classes : ce qui échappe ici est revu à l'ouverture (complete) ou avant la prochaine note (opened)."""
    stale = [t["_id"] for t in db.topics.find({"class_version": {"$ne": categories.VERSION}}, {"_id": 1}).limit(200)]
    for qid in roles.CLOSED_BY_HAND.keys() & set(stale):
        db.topics.update_one({"_id": qid}, {"$set": {"closed": roles.CLOSED_BY_HAND[qid]}})
    try:
        for start in range(0, len(stale), wiki.BATCH):
            for qid, entity in wiki.entities(stale[start:start + wiki.BATCH]).items():
                shut = categories.closed(qid, entity["facts"], _known_classes())
                if shut and qid not in roles.CLOSED_BY_HAND:
                    db.topics.update_one({"_id": qid}, {"$set": {"closed": shut}})
    except wiki.WikiUnavailable:
        pass


def load_seed(db) -> int:
    """Les sujets de départ (seed.json, des plus lus aux moins lus sur Wikipédia), pour que l'application
    ne s'ouvre pas vide.
    Aucune note n'est inventée : ils attendent d'être notés."""
    with open(SEED, encoding="utf-8") as handle:
        version = int(re.search(r'"version": (\d+)', handle.read(40)).group(1))     # la liste est longue : son
        if db.meta.find_one({"_id": "seed", "version": version}):                    # numéro suffit d'habitude
            return 0
        handle.seek(0)
        seed = json.load(handle)
    moment = now()
    db.topics.bulk_write([UpdateOne({"_id": t["_id"]}, {"$setOnInsert": dict(
        {k: v for k, v in t.items() if k != "_id"}, seed=i, stats=dict(EMPTY), at=moment)},
        upsert=True) for i, t in enumerate(seed["topics"])])
    # Leur rang (seed) dit lesquels sont les plus connus : il suit la liste, même pour ceux déjà en base.
    db.topics.bulk_write([UpdateOne({"_id": t["_id"]}, {"$set": {"seed": i}})
                          for i, t in enumerate(seed["topics"])])
    db.topics.update_many({"seed": {"$exists": True}, "_id": {"$nin": [t["_id"] for t in seed["topics"]]}},
                          {"$unset": {"seed": ""}})          # sortis de la liste : ils restent, sans rang
    # Le rangement des sujets de départ a été relu à la main : pour eux, la liste fait foi, même déjà en base.
    db.topics.bulk_write([UpdateOne({"_id": t["_id"]}, {"$set": {k: t[k] for k in SEED_KEEPS if k in t}})
                          for t in seed["topics"]])
    db.topics.update_many({"home": {"$exists": True}, "_id": {"$nin": [t["_id"] for t in seed["topics"] if t.get("home")]}},
                          {"$unset": {"home": ""}})          # sortis de la liste d'un pays
    _close_known(db)
    db.meta.update_one({"_id": "seed"}, {"$set": {"version": seed["version"]}}, upsert=True)
    return len(seed["topics"])


# ------------------------------------------------------------------ notes

def _refresh(db, qid: str) -> dict:
    """Recompte les notes d'un sujet à partir de la collection ratings, et rend le nouveau compte.
    « Pas d'avis » est compté à part : il ne change ni la médiane ni le score.
    Deux notes au même instant : le décompte le plus récent est retenu (recount, dans db.py)."""
    def stats() -> dict:
        dist, none = [0, 0, 0, 0, 0], 0
        for row in db.ratings.aggregate([{"$match": {"topic": qid}},
                                         {"$group": {"_id": "$value", "n": {"$sum": 1}}}]):
            if row["_id"] is None:
                none = row["n"]
            else:
                dist[VALUES.index(row["_id"])] = row["n"]
        return {"stats": {"n": sum(dist), "sum": sum(v * n for v, n in zip(VALUES, dist)), "dist": dist,
                          "none": none}}
    found = recount(db.topics, {"_id": qid}, "stats", stats)["stats"]
    _remember(db, qid, found)
    return found


def rate(db, account: dict, qid: str, value) -> None:
    """Un compte, un avis par sujet : le nouveau remplace l'ancien.
    La réponse est une note, ou « Pas d'avis » (NO_OPINION), qui n'en est pas une.

    Charte : « Vous pourrez changer d'avis sans compter deux fois. » L'index unique (compte, sujet)
    de la collection ratings (db.py) le garantit, même pour deux envois au même instant.
    Le statut de la personne n'entre pas dans le calcul : une note de Big Voice compte pour une.
    Ici « une personne » veut dire « un compte ». Tant que les comptes ne sont pas vérifiés (accounts.py), rien n'empêche
    quelqu'un d'en ouvrir plusieurs.
    La note est rangée avec le compte qui l'a donnée. Aucune adresse de l'API ne la rend, à personne ; ceux qui gèrent la
    base, eux, pourraient la lire."""
    if value == NO_OPINION and isinstance(value, str):
        value = None
    elif isinstance(value, bool) or not isinstance(value, int) or value not in VALUES:
        raise ApiError(400, "value", "Les notes possibles sont -10, -3, 0, +3 et +10.")
    opened(db, qid)
    moment = now()
    query = {"account": account["_id"], "topic": qid}
    change = {"$set": {"value": value, "at": moment, "sex": account["sex"],
                       "country": account["country"], "age": accounts.age_range(account["birth_year"])}}
    try:
        old = db.ratings.find_one_and_update(query, change, upsert=True)
    except DuplicateKeyError:      # deux envois au même instant : le second remplace
        old = db.ratings.find_one_and_update(query, change)
    before = old["value"] if old else None
    _note(db, qid, (value is not None) - (before is not None), moment)
    waits = _refresh(db, qid)["n"] < MIN_NOTES and value is not None
    db.ratings.update_one({"account": account["_id"], "topic": qid},
                          {"$set": {"wait": True}} if waits else {"$unset": {"wait": ""}})


# Les résultats qui s'ouvrent. Une note donnée avant que le sujet en ait assez porte la marque « wait » : la personne
# n'a encore rien pu voir. Quand il y en a assez, l'écran « Noter » le lui dit, et la marque part dès qu'elle l'a vu.
# La marque n'est lue que pour la personne elle-même, et la réponse ne dit pas quelle note elle avait donnée.
NEWS = 30               # résultats montrés à la fois ; les suivants viennent à la visite d'après


def news(db, account: dict, lang: str) -> dict:
    """Les résultats ouverts depuis que la personne a noté, et qu'elle n'a pas encore vus."""
    mine = [r["topic"] for r in db.ratings.find({"account": account["_id"], "wait": True}, {"topic": 1})
            .sort("at", DESCENDING)]
    found = {t["_id"]: t for t in db.topics.find({"_id": {"$in": mine}, "closed": None,
                                                  "stats.n": {"$gte": MIN_NOTES}})} if mine else {}
    rows = [found[qid] for qid in mine if qid in found]
    return {"n": len(rows), "items": [row_view(topic, lang, True) for topic in rows[:NEWS]]}


def seen(db, account: dict, ids) -> None:
    """Ces résultats sont vus : on n'en parle plus."""
    if not isinstance(ids, list) or not all(isinstance(q, str) for q in ids):
        raise ApiError(400, "topic", "Sujets inconnus.")
    db.ratings.update_many({"account": account["_id"], "topic": {"$in": ids[:NEWS]}, "wait": True},
                           {"$unset": {"wait": ""}})


def unrate(db, account: dict, qid: str) -> None:
    old = db.ratings.find_one_and_delete({"account": account["_id"], "topic": qid})
    if old:
        _note(db, qid, -1 if old["value"] is not None else 0)
        _refresh(db, qid)


def _note(db, qid: str, new: int, moment=None) -> None:
    """Le journal des notes : « une note de plus (ou de moins) sur ce sujet, à ce moment ». Rien d'autre.
    Il sert à compter les nouvelles notes de la semaine (_moved). Il ne dit ni qui a noté, ni quelle note :
    la note de chacun est dans ratings, la dernière seulement. Une note changée, ou un « Pas d'avis »,
    ne s'y inscrit pas : le nombre de notes n'a pas bougé."""
    if new:
        db.events.insert_one({"topic": qid, "at": moment or now(), "new": new})


def forget(db, account: dict) -> list:
    """Efface toutes les notes d'un compte. Le journal le compte comme autant de notes retirées,
    pour que les nouvelles notes de la semaine restent justes. Rend les sujets à recompter.

    Les résultats du moment sont recomptés sans elles. Les points passés de la courbe (history) restent : des totaux, sans aucun
    compte. Transparence : « Les historiques de résultats agrégés ne désignent pas les comptes. »"""
    mine = list(db.ratings.find({"account": account["_id"]}, {"topic": 1, "value": 1}))
    db.ratings.delete_many({"account": account["_id"]})
    moment = now()
    gone = [{"topic": r["topic"], "at": moment, "new": -1} for r in mine if r["value"] is not None]
    if gone:
        db.events.insert_many(gone)
    return [r["topic"] for r in mine]


def migrate(db) -> None:
    _mark_waiting(db)
    _clean_journal(db)


def _mark_waiting(db) -> None:
    """Les notes données avant la marque « wait » (voir news) : on la pose sur celles dont le sujet n'a pas encore
    de résultat. Une seule fois."""
    if db.meta.find_one({"_id": "wait"}):
        return
    short = [t["_id"] for t in db.topics.find({"stats.n": {"$gt": 0, "$lt": MIN_NOTES}}, {"_id": 1})]
    if short:
        db.ratings.update_many({"topic": {"$in": short}, "value": {"$ne": None}}, {"$set": {"wait": True}})
    db.meta.replace_one({"_id": "wait"}, {"_id": "wait", "version": 1}, upsert=True)


def _clean_journal(db) -> None:
    """Le journal d'avant gardait aussi le compte et l'écart entre l'ancienne note et la nouvelle :
    on les retire, et on efface les lignes qui ne comptaient rien (une note changée). Une seule fois :
    c'est noté dans meta, pour ne pas relire tout le journal à chaque démarrage."""
    done = {"_id": "journal", "version": 1}
    if db.meta.find_one(done):
        return
    db.events.update_many({"$or": [{"account": {"$exists": True}}, {"delta": {"$exists": True}}]},
                          {"$unset": {"account": "", "delta": ""}})
    db.events.delete_many({"new": 0})
    try:
        if "account_1" in db.events.index_information():
            db.events.drop_index("account_1")
    except OperationFailure:        # sans le droit de retirer un index : il reste, vide et sans effet
        pass
    db.meta.replace_one({"_id": "journal"}, done, upsert=True)


# -------------------------------------------------------------- évolution
# Le résultat d'un sujet sur un jour, une semaine, un mois ou une année : ce qu'on en pensait avant un événement, le
# lendemain, un mois plus tard.
# La courbe commence le jour où le serveur a gardé son premier point, pas avant.

SPANS = {"day": 1, "week": 7, "month": 31, "year": 366}         # les périodes de la courbe, en jours
HOURS = datetime.timedelta(days=8)                              # combien de temps on garde le détail des heures


def _remember(db, qid: str, stats: dict) -> None:
    """Garde le résultat de l'heure et celui du jour ; le dernier de l'heure, et du jour, est celui qui reste.

    Deux résultats qui se suivent se soustraient : si une seule personne a noté entre les deux, leur écart est sa
    note. Un point ne s'ajoute donc que si au moins MIN_NOTES personnes ont donné ou changé leur note depuis le
    point de l'heure d'avant (la même règle que _clear). Sinon rien n'est gardé, même en attente : ces notes
    entreront dans le point suivant."""
    if stats["n"] < MIN_NOTES:
        return
    moment = now()
    hour = moment.replace(minute=0, second=0, microsecond=0)
    last = db.history.find_one({"topic": qid, "at": {"$lt": hour}}, {"at": 1}, sort=[("at", DESCENDING)])
    if last and db.ratings.count_documents({"topic": qid, "value": {"$ne": None}, "at": {"$gt": last["at"]}},
                                           limit=MIN_NOTES) < MIN_NOTES:
        return
    point = {"topic": qid, "at": moment, "dist": stats["dist"]}
    for name, more in ((hour.strftime("%Y-%m-%d"), {"span": "day"}),
                       (hour.strftime("%Y-%m-%dT%H"), {"span": "hour", "expires_at": moment + HOURS})):
        try:
            db.history.replace_one({"_id": "%s|%s" % (qid, name)}, dict(point, **more), upsert=True)
        except DuplicateKeyError:       # deux notes au même instant : l'autre vient d'écrire ce point
            pass


def history(db, topic: dict, period: str = "week") -> dict:
    """L'évolution d'un sujet : le mot du jugement majoritaire et la part des notes positives et négatives, à chaque
    point gardé. Les parts sont arrondies et le nombre de notes n'est pas donné. Un jour, une semaine : heure par heure.
    Un mois, une année : jour par jour. Le premier point peut dater d'avant la période : c'est l'avis qu'on avait
    quand elle a commencé. `first` : le tout premier point du sujet. Le résultat du moment est dans full_view.
    `press` : ce qui s'est passé, dit par la presse et non par nous : pour chaque jour, l'article sur ce sujet partagé
    ce jour-là, le plus poussé d'abord. L'écran le montre à côté de la courbe, sans dire que l'un explique l'autre."""
    period = period if period in SPANS else "week"
    since = now() - datetime.timedelta(days=SPANS[period])
    out = {"period": period, "since": iso(since), "min_notes": MIN_NOTES, "points": [], "first": None,
           "press": []}
    if topic.get("closed") or topic["stats"]["n"] < MIN_NOTES:
        return out
    mine = {"topic": topic["_id"]}
    first = db.history.find_one(mine, {"at": 1}, sort=[("at", 1)])
    if not first:
        return out
    found = list(db.history.find(dict(mine, at={"$gte": since}, span="hour" if SPANS[period] <= 7 else "day"))
                 .sort("at", 1))
    before = db.history.find_one(dict(mine, at={"$lt": since}), sort=[("at", DESCENDING)])

    def seen(doc):
        dist = doc["dist"]
        n = sum(dist)
        return {"at": iso(doc["at"]), "median": summary(dist)["median"], "split": _split(dist), "half": _half(dist),
                "pos": round(100 * sum(dist[3:]) / n), "neg": round(100 * sum(dist[:2]) / n)}
    press = {}
    for item in db.links.find({"topic": topic["_id"], "hidden": False, "at": {"$gte": since}},
                              {"title": 1, "source": 1, "at": 1}).sort([("score", DESCENDING), ("at", 1)]).limit(200):
        press.setdefault(item["at"].date(), {"id": item["_id"], "title": item["title"], "source": item["source"], "at": iso(item["at"])})
    return dict(out, first=iso(first["at"]), points=[seen(d) for d in ([before] if before else []) + found],
                press=[press[day] for day in sorted(press)])


# -------------------------------------------------------------- résultats

def summary(dist) -> dict:
    """Médiane (jugement majoritaire), moyenne et score pop d'une répartition.

    Transparence : « Pour un nombre pair de notes, nous prenons la plus basse des deux notes centrales. »"""
    n = sum(dist)
    if not n:
        return {"n": 0, "dist": list(dist), "score": 0, "avg": None, "median": None}
    total, half, median = 0, (n + 1) // 2, None
    for value, number in zip(VALUES, dist):
        total += number
        if median is None and total >= half:
            median = value
    score = sum(v * k for v, k in zip(VALUES, dist))
    return {"n": n, "dist": list(dist), "score": score, "avg": round(score / n, 2),
            "median": median}


def shown(dist) -> dict:
    """Ce qu'on publie d'une répartition : rien d'autre que le nombre de notes tant qu'il en manque."""
    s = summary(dist)
    if s["n"] < MIN_NOTES:
        return {"n": s["n"], "open": False, "need": MIN_NOTES - s["n"], "dist": None,
                "score": None if s["n"] else 0, "avg": None, "median": None, "split": False, "half": False}
    return dict(s, open=True, need=0, split=_split(dist), half=_half(dist))


def majority_runs(dist):
    """Les médianes successives d'une série : sa médiane, puis celle de la série privée de cette note, et
    ainsi de suite jusqu'à la dernière note. C'est ainsi que la méthode du site départage deux sujets (Balinski
    et Laraki). Rendues par paquets (note, nombre de fois de suite) : on ne compte pas une à une des
    milliers de notes. Avec b notes en dessous de la médiane, m à la médiane et a au-dessus, la médiane
    reste la même tant qu'on en a retiré moins que m, que m + a - b et que m + b - a + 1."""
    left = list(dist)
    n = sum(left)
    while n:
        half, below = (n + 1) // 2, 0
        for i, number in enumerate(left):
            if below + number >= half:
                break
            below += number
        above = n - below - left[i]
        run = min(left[i], left[i] + above - below, left[i] + below - above + 1)
        yield VALUES[i], run
        left[i] -= run
        n -= run


def compare(a, b) -> int:
    """Classe deux séries de notes selon le jugement majoritaire, comme l'explique la méthode du site : la médiane
    la plus haute passe devant ; à égalité, on retire de chaque série une note égale à sa médiane et on
    compare de nouveau, autant de fois qu'il le faut. Rend 1 si a passe devant, -1 si c'est b, 0 si
    elles restent ex æquo (deux séries identiques, ou l'une épuisée avant d'avoir été séparée de l'autre).

    La règle est écrite en clair dans la méthode de calcul du site. Si l'une des séries s'épuise avant d'être séparée de l'autre, le classement privilégie
    le sujet qui a reçu le plus de notes (best, dans rank)."""
    if list(a) == list(b):
        return 0
    runs_a, runs_b = majority_runs(a), majority_runs(b)
    left_a = left_b = 0
    while True:
        if not left_a:
            value_a, left_a = next(runs_a, (None, 0))
        if not left_b:
            value_b, left_b = next(runs_b, (None, 0))
        if not left_a or not left_b:
            return 0
        if value_a != value_b:
            return 1 if value_a > value_b else -1
        step = min(left_a, left_b)
        left_a, left_b = left_a - step, left_b - step


FIELDS = ("sex", "age", "country")       # les trois critères d'un filtre
REST = "*"                               # les valeurs masquées d'un critère, comptées ensemble


def _split(dist) -> bool:
    """« Avis divisés » : au moins SPLIT des notes sont négatives et au moins SPLIT sont positives."""
    n = sum(dist)
    return bool(n) and sum(dist[:2]) / n >= SPLIT and sum(dist[3:]) / n >= SPLIT


def _half(dist) -> bool:
    """La moitié exacte des notes est négative, l'autre moitié positive : des avis divisés (_split) où les deux notes du
    milieu ne sont pas du même côté. L'écran le dit en une phrase, et donne la plus basse des deux dans « Voir le calcul »."""
    n = sum(dist)
    return bool(n) and 2 * sum(dist[:2]) == n == 2 * sum(dist[3:])


def _view(dist) -> dict:
    return dict(summary(dist), split=_split(dist), half=_half(dist))


def _atoms(db, qid: str) -> dict:
    """Les notes d'un sujet, comptées par sexe, âge et nationalité à la fois :
    {(sexe, âge, nationalité): répartition}. Aucun compte, aucune date."""
    found = {}
    for row in db.ratings.aggregate([
            {"$match": {"topic": qid, "value": {"$ne": None}}},
            {"$group": {"_id": {"sex": "$sex", "age": "$age", "country": "$country", "v": "$value"},
                        "n": {"$sum": 1}}}]):
        key = tuple(row["_id"].get(field) for field in FIELDS)
        found.setdefault(key, [0, 0, 0, 0, 0])[VALUES.index(row["_id"]["v"])] += row["n"]
    return found


def _fold(atoms: dict, fields, visible=None) -> dict:
    """Les mêmes notes, regroupées selon quelques critères seulement : {(valeurs): répartition}.
    Avec visible, les valeurs masquées d'un critère sont comptées ensemble, sous REST."""
    out = {}
    for key, dist in atoms.items():
        short = tuple(key[FIELDS.index(f)] if not visible or key[FIELDS.index(f)] in visible[f] else REST
                      for f in fields)
        have = out.setdefault(short, [0, 0, 0, 0, 0])
        for i, number in enumerate(dist):
            have[i] += number
    return out


def _grid(cells: dict) -> tuple:
    """Croisement de deux critères : les lignes et les colonnes dont les cases communes restent masquées.

    Une case de moins de MIN_GROUP notes est masquée. Cela ne suffit pas : le total de sa ligne et celui de sa
    colonne sont publics, et une soustraction la retrouverait. On masque donc un rectangle entier : toutes les
    cases communes à certaines lignes et à certaines colonnes. De ce rectangle, on ne peut alors connaître que
    la somme de chaque ligne et celle de chaque colonne. Il est élargi (par la plus petite ligne, ou la plus
    petite colonne) tant qu'une de ces sommes compte moins de MIN_GROUP notes, ou qu'il n'a qu'une ligne ou
    qu'une colonne (une case seule dans sa colonne se retrouverait par soustraction).

    Exemple : 3 femmes et 6 hommes de 18-24 ans, 2 femmes et 7 hommes de 25-34 ans, 6 femmes et 6 hommes de
    35-49 ans. Les deux petites cases font masquer les femmes et les hommes de 18-24 et de 25-34 ans : on sait
    seulement ce que pensent ces 5 femmes ensemble et ces 13 hommes ensemble. Les 35-49 ans se croisent."""
    n = {key: sum(dist) for key, dist in cells.items()}

    def line(axis, key, among):          # dans une ligne (ou une colonne), les notes des cases du rectangle
        return sum(number for cell, number in n.items() if cell[axis] == key and cell[1 - axis] in among)
    every = [sorted({cell[axis] for cell in n}, key=lambda k: (line(axis, k, {c[1 - axis] for c in n}), k))
             for axis in (0, 1)]
    held = [{cell[axis] for cell, number in n.items() if number < MIN_GROUP} for axis in (0, 1)]
    while held[0]:
        for axis in (0, 1):              # 0 : il faut une ligne de plus ; 1 : une colonne de plus
            thin = len(held[axis]) < 2 or any(0 < line(1 - axis, k, held[axis]) < MIN_GROUP for k in held[1 - axis])
            more = [k for k in every[axis] if k not in held[axis]]
            if thin and more:
                held[axis].add(more[0])
                break
            if thin:                     # plus rien à ajouter : tout le croisement est masqué
                return set(every[0]), set(every[1])
        else:
            break
    return held[0], held[1]


def breakdown(db, qid: str) -> tuple:
    """Les résultats par sexe, âge et nationalité, puis les croisements de ces critères (le filtre de l'écran).

    Un seul critère : un groupe de moins de MIN_GROUP notes ne donne que son effectif ; si l'on pouvait
    encore le déduire par soustraction, le plus petit groupe visible est masqué avec lui.
    Deux critères (femmes de 25-34 ans) : voir _grid. Trois critères : le croisement n'est donné que si
    aucun de ses groupes n'a moins de MIN_GROUP notes. Dans les deux cas, les valeurs déjà masquées d'un
    critère comptent ensemble, comme un seul groupe.
    L'âge et la nationalité ne se croisent, eux, que si le croisement des trois critères est donné. Sinon,
    trois tableaux à deux critères se combineraient. Avec deux âges et deux nationalités : les femmes de
    18-24 ans, moins les Marocaines, plus les Marocains de 25-34 ans (hommes et femmes), il reste les
    Françaises de 18-24 ans et les Marocains hommes de 25-34 ans, peut-être trois personnes. Deux tableaux
    qui partagent un critère (ici le sexe) ne le permettent pas.
    Ainsi rien de ce qui est publié, même combiné, ne donne les notes d'un groupe de moins de MIN_GROUP
    personnes : un test le cherche par force brute (test_a_filter_never_gives_a_small_group).
    Rend (groupes, croisements) ; un croisement se lit à la clé « sexe|âge|nationalité », vide pour « tous »."""
    return _published(_atoms(db, qid))


def _published(atoms: dict) -> tuple:
    out, visible, cross = {}, {}, {}
    for field in FIELDS:
        found = {key[0]: dist for key, dist in _fold(atoms, (field,)).items()}
        hidden = {k for k, d in found.items() if sum(d) < MIN_GROUP}
        seen = sorted((k for k in found if k not in hidden), key=lambda k: (sum(found[k]), k))
        while hidden and seen and sum(sum(found[k]) for k in hidden) < MIN_GROUP:
            hidden.add(seen.pop(0))
        order = {"sex": accounts.SEXES_KNOWN, "age": [label for _, label in accounts.AGES]}.get(field)
        keys = [k for k in order if k in found] if order \
            else sorted(found, key=lambda k: (-sum(found[k]), k))
        out[field] = [{"key": k, "n": sum(found[k])} if k in hidden
                      else dict(_view(found[k]), key=k) for k in keys]
        visible[field] = set(seen)

    def give(fields, cells, masked=lambda cell: False):
        for cell, dist in cells.items():
            if REST not in cell and not masked(cell):
                chosen = dict(zip(fields, cell))
                cross["|".join(chosen.get(f, "") for f in FIELDS)] = _view(dist)
    whole = all(visible.values()) and _fold(atoms, FIELDS, visible)
    clean = bool(whole) and all(sum(dist) >= MIN_GROUP for dist in whole.values())
    if clean:
        give(FIELDS, whole)
    for i, first in enumerate(FIELDS):
        for second in FIELDS[i + 1:]:
            if visible[first] and visible[second] and (clean or first == FIELDS[0]):
                cells = _fold(atoms, (first, second), visible)
                rows, columns = _grid(cells)
                give((first, second), cells, lambda cell: cell[0] in rows and cell[1] in columns)
    return out, cross


def page_lang(topic: dict, lang: str) -> str:
    """La langue de la page Wikipédia montrée : celle de l'interface si on l'a, sinon le français, puis l'anglais."""
    pages = topic["pages"]
    return next((code for code in (lang, "fr", "en") if pages.get(code)), None) or next(iter(pages))


def row_view(topic: dict, lang: str, rated=False) -> dict:
    """Une ligne de liste. name, about : le nom en lettres latines et quelques mots en français, écrits dans la liste de départ pour
    une page qui n'existe pas en français (tools/pile_pays_*.txt)."""
    pages = topic["pages"]
    page = pages[page_lang(topic, lang)]
    s = shown([0] * len(VALUES) if topic.get("closed") else topic["stats"]["dist"])     # fermée : aucun chiffre
    return {"id": topic["_id"], "closed": topic.get("closed"), "title": topic["titles"].get(lang) or topic.get("name") or page["title"],
            "desc": page["desc"] if pages.get(lang) else topic.get("about", "") if lang == "fr" else "", "image": page["image"],
            "section": topic["section"], "kind": kind_of(topic), "group": group_of(topic),
            "roles": roles.clean(topic.get("roles")),
            "n": s["n"], "score": s["score"], "avg": s["avg"], "median": s["median"],
            "open": s["open"], "need": s["need"], "split": s["split"], "half": s["half"], "rated": rated}


def full_view(db, topic: dict, lang: str, account: dict) -> dict:
    """La page d'un sujet. Elle dit si la personne a donné son avis, jamais lequel, même à elle.

    Les notes de tous (dist) sont des effectifs. `open` : faux tant qu'il manque des notes (MIN_NOTES)."""
    shown_lang = page_lang(topic, lang)
    page = topic["pages"][shown_lang]
    shut = bool(topic.get("closed"))
    rated = not shut and db.ratings.count_documents({"account": account["_id"], "topic": topic["_id"]}, limit=1)
    row, none = row_view(topic, lang, bool(rated)), 0 if shut else topic["stats"].get("none", 0)
    groups, cross = breakdown(db, topic["_id"]) if row["open"] else (None, None)
    return dict(row, desc=row["desc"] or page["desc"], extract=page["extract"],
                url=page["url"], file=page["file"], page_lang=shown_lang,
                category=topic["category"], why=topic.get("why") or [], role_by=topic.get("role_by"),
                countries=topic.get("countries") or [], where=topic.get("where") or "",
                dist=topic["stats"]["dist"] if row["open"] else None,
                none=none if row["open"] or none >= MIN_NOTES else 0,
                groups=groups, cross=cross, min_group=MIN_GROUP,
                comments=0 if shut else db.comments.count_documents(
                    {"kind": "topic", "target": topic["_id"], "deleted": False, "hidden": False}),
                links=0 if shut else db.links.count_documents({"topic": topic["_id"], "hidden": False}))


def rated_ids(db, account: dict, ids) -> set:
    return {r["topic"] for r in db.ratings.find(
        {"account": account["_id"], "topic": {"$in": list(ids)}}, {"topic": 1})}


def _moved(db) -> dict:
    """Ce qui a bougé pendant la semaine : le nombre de nouvelles notes, par sujet.
    Le score gagné ou perdu dans la semaine n'est pas donné : avec une seule nouvelle note, ce serait
    la note de quelqu'un. Ce que disent les notes d'une période se lit dans hot(), sous la règle de _clear."""
    since = now() - datetime.timedelta(days=WEEK)
    return {row["_id"]: row["new"] for row in db.events.aggregate([
        {"$match": {"at": {"$gte": since}}},
        {"$group": {"_id": "$topic", "new": {"$sum": "$new"}}}])}


def chips(db, kind: str, group: str) -> list:
    """Les classements plus fins proposés dans une catégorie : pour les personnalités, les rôles de cette
    catégorie ; pour les sujets, les rubriques de la catégorie (« Films », « Desserts »…). Voir server/roles.py.
    Un classement n'est proposé que s'il compte au moins roles.MIN_PAGES pages notées, et s'il y en a deux."""
    order = finer(kind, group)
    rows = db.topics.aggregate([{"$match": dict(narrow(kind, found=order), **{"stats.n": {"$gt": 0}})}, {"$unwind": "$roles"},
                                {"$match": {"roles": {"$in": order}}},
                                {"$group": {"_id": "$roles", "n": {"$sum": 1}}}])
    counts = {row["_id"]: row["n"] for row in rows}
    found = [{"id": r, "n": counts[r]} for r in order if counts.get(r, 0) >= roles.MIN_PAGES]
    return found if len(found) > 1 else []


def _order(found: list, sort: str, moved: dict) -> list:
    """Les pages notées, dans l'ordre d'un classement : celles qui ont un résultat, puis celles qui attendent encore des notes, sans rang."""
    def best(x, y, way=1):        # la série qui passe devant, puis le sujet le plus noté
        return way * compare(x["stats"]["dist"], y["stats"]["dist"]) \
            or (x["stats"]["n"] > y["stats"]["n"]) - (x["stats"]["n"] < y["stats"]["n"])

    keys = {
        "median": functools.cmp_to_key(best),
        "low": functools.cmp_to_key(lambda x, y: best(x, y, -1)),
        "new": lambda t: (moved.get(t["_id"], 0), t["stats"]["n"]),
        "score": lambda t: (t["stats"]["sum"], t["stats"]["n"]),
        "n": lambda t: (t["stats"]["n"], t["stats"]["sum"]),
    }
    waiting = sorted((t for t in found if t["stats"]["n"] < MIN_NOTES), key=lambda t: (-t["stats"]["n"], t["_id"]))
    return sorted((t for t in found if t["stats"]["n"] >= MIN_NOTES), key=keys[sort], reverse=True) + waiting


def ranking(db, account: dict, lang: str, kind: str = "people", group: str = "", sort: str = "median", role: str = "", life: str = "",
            country: str = "", sets: bool = False, start: int = 0) -> dict:
    """Le classement des sujets notés, personnalités et sujets à part.

    Un classement répond à une question : « Quels commentateurs français en vie sont les mieux jugés par les participants ? » On compare
    donc dans un rôle ou une rubrique (« Commentateurs », « Films ») ; les grandes catégories servent à y entrer.
    role : ce classement-là. Une personnalité qui a deux rôles paraît dans les deux, avec les mêmes notes : elles portent sur la
    personne entière, pas sur l'un de ses métiers. Elle y paraît même si sa grande catégorie est une autre.
    life, country : pour les personnalités seulement (« alive » ou « dead » ; le pays de la personnalité, pas celui des participants).
    sets : les grandes catégories sont données par rôles ou rubriques, avec les trois premiers de chacun. Sans lui (une page ouverte
    depuis une version plus ancienne), une catégorie donne une seule liste.
    start : le rang de la première ligne, pour lire la suite.

    Tris : médiane (jugement majoritaire, ex æquo départagés par compare) dans un sens ou dans l'autre, nouvelles notes de
    la semaine, score pop, nombre de notes. Toutes les pages de la sélection sont comparées avant d'en montrer une partie. Celles qui
    n'ont pas encore MIN_NOTES notes ne sont pas classées : elles viennent après, sans rang, celles qui en sont le plus près d'abord.
    """
    kind = kind if kind in KINDS else "people"
    sort = sort if sort in SORTS else "median"
    group = group if group in GROUPS[kind] else ""
    role = role if group and role in finer(kind, group) else ""
    life, country = (life if life in LIVES else "", country) if kind == "people" else ("", "")
    moved = _moved(db)
    noted = {"stats.n": {"$gt": 0}}
    light = {"stats": 1, "roles": 1, "category": 1, "section": 1}      # de quoi classer ; les lignes montrées sont lues ensuite
    found = _order(list(db.topics.find(dict(narrow(kind, [group] if group else (), [role] if role else (), life, country), **noted), light)), sort, moved)
    out = {"kind": kind, "sort": sort, "known": groups_there(db, kind), "min_notes": MIN_NOTES, "life": life, "country": country}
    if kind == "people":
        out["countries"] = sorted(({"id": c["_id"], "n": c["n"]} for c in db.topics.aggregate(
            [{"$match": dict(narrow(kind, [group] if group else (), [role] if role else (), life), **noted)}, {"$unwind": "$countries"},
             {"$group": {"_id": "$countries", "n": {"$sum": 1}}}])), key=lambda c: (-c["n"], c["id"]))

    def views(lists):          # les lignes montrées, lues en une fois
        ids = {t["_id"] for rows in lists for t in rows}
        pages = {t["_id"]: t for t in db.topics.find({"_id": {"$in": list(ids)}}, NO_EXTRACT)}
        done = rated_ids(db, account, ids)
        return [[dict(row_view(pages[t["_id"]], lang, t["_id"] in done), new=max(0, moved.get(t["_id"], 0)))
                 for t in rows if t["_id"] in pages] for rows in lists]

    def size(rows):          # combien ont un résultat, sur combien de notées
        return {"total": len(rows), "results": sum(1 for t in rows if t["stats"]["n"] >= MIN_NOTES)}
    if group and (role or not sets):
        rows = views([found[start:start + LIST]])[0]
        return dict(out, group=group, role=role, chips=[] if sets else chips(db, kind, group), rows=rows, start=start,
                    **size(found))
    if not sets:
        by = {}
        for topic in found:
            by.setdefault(group_of(topic), []).append(topic)
        tops = views([by[g][:TOP] for g in GROUPS[kind] if g in by])
        return dict(out, groups=[{"group": g, "total": len(by[g]), "rows": rows} for g, rows in zip([g for g in GROUPS[kind] if g in by], tops)])
    # Une grande catégorie, ou toutes : ses rôles ou ses rubriques, chacun avec son propre classement. Un rôle secondaire compte :
    # on relit donc la sélection sans la catégorie. Les pages qui n'ont pas de rôle viennent à la fin, sans classement.
    wide = found if not group else _order(list(db.topics.find(dict(narrow(kind, (), finer(kind, group), life, country), **noted), light)), sort, moved)
    parts = []
    for g in [group] if group else GROUPS[kind]:
        here = finer(kind, g)
        for r in here:
            rows = [t for t in wide if r in (t.get("roles") or ())]
            if rows:
                parts.append((g, r, rows))
        rest = [t for t in found if group_of(t) == g and not set(t.get("roles") or ()) & set(here)]
        if rest:
            parts.append((g, "", rest))
    tops = views([rows[:TOP] for _, _, rows in parts])
    blocks = {}
    for (g, r, rows), top in zip(parts, tops):
        blocks.setdefault(g, []).append(dict(size(rows), id=r, rows=top))
    return dict(out, group=group, role="", sets=[{"group": g, "sets": blocks[g]} for g in GROUPS[kind] if g in blocks])


def _clear(n: int, counts: dict) -> set:
    """Les périodes dont on peut donner la moyenne sans donner la note de quelqu'un.

    counts : le nombre de notes du sujet données depuis un jour, une semaine, un mois ; n : toutes ses notes.
    Ces ensembles sont emboîtés : les notes du jour sont dans celles de la semaine, celles de la semaine
    dans celles du mois, et toutes dans le total, dont la somme est déjà publiée. Deux résultats publiés
    se soustraient : si leur écart tient en moins de MIN_NOTES notes, on vient de publier ces notes-là.
    Une période n'est donc donnée que si elle compte au moins MIN_NOTES notes, et si son écart avec
    chaque résultat déjà donné est nul ou d'au moins MIN_NOTES notes. La semaine passe d'abord : c'est
    la période affichée à l'ouverture. La règle ne dépend pas de la période demandée."""
    if n < MIN_NOTES:
        return set()
    known, out = [n], set()
    for period in ("week", "day", "month"):
        k = counts[period]
        if k >= MIN_NOTES and all(k == q or abs(k - q) >= MIN_NOTES for q in known):
            known.append(k)
            out.add(period)
    return out


# Une petite case de la carte n'a pas toujours la place d'un nom entier : le prénom y passe en initiales, « J.-L. Mélenchon ». Seulement dans les
# catégories où l'on est connu sous un prénom et un nom : en musique ou au cinéma, beaucoup de noms sont des noms de scène.
BRIEF = ("p-politics", "p-sport", "p-media", "p-business", "p-science")
FAMILY_FIRST = {"CN", "TW", "HK", "MO", "KP", "KR", "VN", "KH"}          # le nom de famille s'écrit d'abord : l'abréger ne laisserait que le prénom
_GIVEN = re.compile(r"[A-ZÀ-Þ][a-zà-ÿœ]{2,}(?:-[A-ZÀ-Þa-zà-ÿ][a-zà-ÿœ]+)*$")
_NOT_GIVEN = re.compile(r"(?:Abbé|Cheikh|Commandant|Docteur|Don|Général|Imam|Lady|Les?|Lord|Maître|Maréchal|Mère|Miss|Mister|Père|Prince(?:sse)?|Reine|Roi|Saint|Sainte|Sir|Sœur|Sultan|The)$")
_ORDINAL = re.compile(r"(?:[IVXL]+|I(?:er|re)|[0-9]+)$")


def brief_name(title: str, group: str, lands=()) -> str:
    """« Jean-Luc Mélenchon » → « J.-L. Mélenchon » ; la précision entre parenthèses d'un titre de Wikipédia n'y est pas. Vide si le nom ne s'abrège pas : un seul mot, un titre, un souverain, un nom de famille écrit d'abord."""
    words = re.sub(r"\s*\([^()]*\)$", "", title).split()
    if group not in BRIEF or len(words) < 2 or FAMILY_FIRST & set(lands) or not _GIVEN.match(words[0]) or _NOT_GIVEN.match(words[0]) or _ORDINAL.match(words[-1]):
        return ""
    return " ".join(["-".join(part[0].upper() + "." for part in words[0].split("-"))] + words[1:])


def hot(db, account: dict, lang: str, kind: str = "people", period: str = "week", group: str = "") -> dict:
    """Les points chauds : où sont allées les notes de la période, et ce qu'elles disent.

    Par catégorie, les HOT_EACH sujets qui ont reçu le plus de notes depuis un jour, une semaine ou un
    mois, avec leur nombre (« new »), leur nom court (« brief »), leur médiane (« verdict » : l'avis général de la période, une des
    cinq notes, c'est elle qui donne la couleur) et leur moyenne (« mean », de -10 à +10). Une note
    changée pendant la période compte comme une note de la période, avec sa nouvelle valeur ; « Aucun
    intérêt » n'est pas une note. Médiane et moyenne valent None tant que _clear ne permet pas de les donner.
    Personnalités et sujets à part ; au plus HOT_GROUPS catégories, les plus notées d'abord. Avec group :
    cette catégorie seule, et ses HOT_MORE sujets les plus notés, sous les mêmes règles."""
    kind = kind if kind in KINDS else "people"
    period = period if period in PERIODS else "week"
    moment = now()
    since = {p: moment - datetime.timedelta(days=days) for p, days in PERIODS.items()}

    def within(p, value):
        return {"$sum": {"$cond": [{"$gte": ["$at", since[p]]}, value, 0]}}

    def said(value):        # les notes de la période qui ont cette valeur
        return {"$sum": {"$cond": [{"$and": [{"$gte": ["$at", since[period]]}, {"$eq": ["$value", value]}]}, 1, 0]}}

    counted = {"_id": "$topic", "day": within("day", 1), "week": within("week", 1), "month": {"$sum": 1}}
    counted.update(("v%d" % i, said(value)) for i, value in enumerate(VALUES))
    moved = {row["_id"]: row for row in db.ratings.aggregate([
        {"$match": {"at": {"$gte": since["month"]}, "value": {"$ne": None}}}, {"$group": counted}])}
    moved = {qid: row for qid, row in moved.items() if row[period]}
    done = rated_ids(db, account, moved)
    by = {}
    for topic in db.topics.find(dict(scope(kind), _id={"$in": list(moved)})):
        row, move = row_view(topic, lang, topic["_id"] in done), moved[topic["_id"]]
        said_now = summary([move["v%d" % i] for i in range(len(VALUES))])
        told = period in _clear(topic["stats"]["n"], move)
        row["new"], row["brief"] = move[period], brief_name(row["title"], row["group"], topic.get("countries") or ())
        row["verdict"] = said_now["median"] if told else None
        row["mean"] = round(said_now["score"] / said_now["n"], 1) if told else None
        by.setdefault(row["group"], []).append(row)
    order = {name: i for i, name in enumerate(GROUPS[kind])}
    if group in order:
        by = {group: by[group]} if group in by else {}
    each = HOT_MORE if group in order else HOT_EACH
    groups = sorted(({"group": name, "new": sum(r["new"] for r in rows), "total": len(rows),
                      "rows": sorted(rows, key=lambda r: (-r["new"], -r["n"], r["title"]))[:each]}
                     for name, rows in by.items()),
                    key=lambda g: (-g["new"], order.get(g["group"], len(order))))
    return {"kind": kind, "period": period, "days": PERIODS[period], "min_notes": MIN_NOTES,
            "new": sum(g["new"] for g in groups), "groups": groups[:HOT_GROUPS]}
