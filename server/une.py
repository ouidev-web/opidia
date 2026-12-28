"""La Une : quels articles, et dans quel ordre.

Manifeste : « Ensemble, vous choisissez aussi les articles qui méritent la Une. » Un ▲ dit qu'un article mérite d'être plus vu, un ▼ qu'il
mérite de l'être moins. Ce n'est pas un avis sur ce qu'il raconte : on peut être en désaccord avec un article et le mettre à la Une.

Un article vient toujours d'un média de la liste (medias.py). Ensuite, le calcul, dans l'ordre :
1. on compte les ▲ et les ▼ donnés depuis HOURS heures, une fois par personne (recent) ;
2. un article entre au classement avec au moins ENOUGH participants et plus de ▲ que de ▼ (admitted) ;
3. son score est (▲ − ▼) / (▲ + ▼ + WEIGHT). C'est la part de soutiens, retenue quand il y a peu de participants : 45 ▲ et 5 ▼ (67 %)
   passent devant 500 ▲ et 400 ▼ (11 %). Transparence : « À score égal, le plus récent passe devant. » ;
4. les articles de plusieurs journaux qui portent le même titre sont réunis sous le premier (gather) ;
5. deux articles du même journal au plus parmi les FIRST premiers (spread) ;
6. un emplacement sur ONE_IN va à un article récent que peu de gens ont jugé, tiré au sort (compose). Sans cela, un article que personne
   n'a vu ne serait jamais vu ;
7. tant que le classement est court, les derniers arrivés le complètent, sans numéro.

Rien d'autre n'entre dans le calcul : ni les clics, ni le temps de lecture, ni le nombre de commentaires, ni le statut de la personne qui
partage, ni les notes et les réglages de la personne qui lit. Deux personnes qui l'ouvrent au même moment voient donc la même Une.
"""
from __future__ import annotations

import datetime
import hashlib
import re
import unicodedata

from . import medias
from .db import now

HOURS = 72              # les ▲ et les ▼ comptent pendant trois jours
ENOUGH = 5              # participants pour entrer au classement, pendant le pilote
WEIGHT = 10             # le poids du doute : plus il est grand, plus il faut de participants pour un bon score. À régler avec l'expérience
FIRST = 5               # les premières places, où un journal ne peut pas prendre toute la place
PER_PAPER = 2           # articles d'un même journal parmi elles
ONE_IN = 5              # un emplacement sur cinq pour la découverte (20 %)
LATEST = 200            # les derniers arrivés qu'on range avec le classement ; les plus anciens suivent, par date
SAME_WORDS = 4          # mots importants qu'il faut dans un titre pour le comparer à un autre
ALSO = 6                # autres journaux montrés sous un article

_SMALL = frozenset("""a au aux avec ce ces cet cette comme dans de des du elle elles en entre est et eux il ils je la le les leur leurs lui ma mais
me mes moi mon ne nos notre nous on ont ou par pour qu que qui sa se ses son sont sur ta te tes toi ton tu un une vers vos votre vous y ete etre fait
plus apres avant direct video afp the an and are as at be by for from has have in is it its of on or that this to was were will with his her their
after before live""".split())
_NO = frozenset("pas non sans jamais aucun aucune not no never without".split())      # « démissionne » et « ne démissionne pas » ne se confondent pas


def since() -> datetime.datetime:
    return now() - datetime.timedelta(hours=HOURS)


def listed(db) -> dict:
    """Ce qu'on demande à la base pour ne garder que les médias de la liste. Un lien partagé avant qu'elle existe reste sur la page de son
    sujet et chez la personne qui l'a partagé ; il n'entre pas à la Une."""
    return {"source": {"$in": [s for s in db.links.distinct("source") if medias.listed(s)]}}


def recent(db, ids=None) -> dict:
    """Les ▲ et les ▼ donnés depuis HOURS heures : {article: (▲, ▼)}. Changer d'avis remplace le précédent (posts.push), l'annuler l'efface."""
    match = {"at": {"$gte": since()}}
    if ids is not None:
        match["item"] = {"$in": list(ids)}
    return {g["_id"]: (g["up"], g["down"]) for g in db.pushes.aggregate([{"$match": match}, {"$group": {
        "_id": "$item", "up": {"$sum": {"$cond": [{"$eq": ["$value", 1]}, 1, 0]}},
        "down": {"$sum": {"$cond": [{"$eq": ["$value", -1]}, 1, 0]}}}}])}


def score(up: int, down: int) -> float:
    return (up - down) / (up + down + WEIGHT)


def place(up: int, down: int) -> dict:
    """Ce que l'app montre sous « Pourquoi ce classement ? »."""
    return {"up": up, "down": down, "score": round(100 * score(up, down)), "in": up + down >= ENOUGH and up > down}


def admitted(db, query: dict) -> list:
    """Le classement : les articles qui ont assez de participants et plus de ▲ que de ▼, du meilleur score au moins bon."""
    seen = {item: score(up, down) for item, (up, down) in recent(db).items() if up + down >= ENOUGH and up > down}
    found = list(db.links.find(dict(query, _id={"$in": list(seen)}, hidden=False)))
    return sorted(found, key=lambda x: (-seen[x["_id"]], -x["at"].timestamp()))


# Jugé par assez de gens, sans plus de ▲ que de ▼ : l'article ne complète pas la Une. Il reste dans « Derniers arrivés » et sur la page de son sujet.
_REFUSED = {"$and": [{"$gte": [{"$add": ["$up", "$down"]}, ENOUGH]}, {"$lte": ["$score", 0]}]}


def _words(title: str) -> frozenset:
    flat = "".join(c for c in unicodedata.normalize("NFD", title.lower()) if not unicodedata.combining(c))
    return frozenset(w for w in re.findall(r"[a-z0-9]+", flat) if w not in _SMALL and (len(w) > 1 or w.isdigit()))


def _near(a: dict, b: dict) -> bool:
    """Deux journaux différents, à moins de HOURS heures d'écart."""
    return a["source"] != b["source"] and abs((a["at"] - b["at"]).total_seconds()) <= HOURS * 3600


def gather(items: list) -> tuple:
    """Réunit les articles d'un même événement sous le premier de la liste. Rend les articles gardés, et pour chacun ceux qu'il réunit.

    On ne réunit deux articles que si c'est sûr : deux journaux différents, partagés à moins de HOURS heures d'écart, et tous les mots
    importants d'un titre se retrouvent dans l'autre (une dépêche reprise, un titre complété). Dans le doute, ils restent séparés.
    Chaque titre n'est lu qu'une fois : on compte les mots qu'il a en commun avec les articles déjà gardés."""
    kept, words, also, by_word = [], [], {}, {}          # by_word : pour chaque mot, la place des articles gardés dont le titre le contient
    for x in items:
        mine, common = _words(x["title"]), {}
        for w in mine if len(mine) >= SAME_WORDS else ():
            for i in by_word.get(w, ()):
                common[i] = common.get(i, 0) + 1
        same = [i for i, n in common.items() if n >= SAME_WORDS and n == min(len(mine), len(words[i]))
                and mine & _NO == words[i] & _NO and _near(kept[i], x)]
        if same:
            also.setdefault(kept[min(same)]["_id"], []).append(x)
            continue
        for w in mine:
            by_word.setdefault(w, []).append(len(kept))
        kept.append(x)
        words.append(mine)
    return kept, also


def spread(items: list) -> list:
    """Au plus PER_PAPER articles d'un même journal parmi les FIRST premiers. Les suivants descendent juste après, dans leur ordre."""
    head, later, papers = [], [], {}
    for x in items:
        if len(head) < FIRST and papers.get(x["source"], 0) < PER_PAPER:
            head.append(x)
            papers[x["source"]] = papers.get(x["source"], 0) + 1
        else:
            later.append(x)
    return head + later


def draw(items: list) -> list:
    """Les articles à découvrir : partagés depuis moins de HOURS heures, et jugés par moins de ENOUGH personnes. On les tire au sort, pour que
    chacun ait sa chance. Le tirage change toutes les heures, et c'est le même pour tout le monde."""
    hour = now().strftime("%Y-%m-%d %H")
    fresh = [x for x in items if x["at"] >= since() and x["up"] + x["down"] < ENOUGH]
    return sorted(fresh, key=lambda x: hashlib.sha256((hour + x["_id"]).encode()).digest())


def compose(items: list, drawn: list) -> tuple:
    """La liste finale : un emplacement sur ONE_IN pour un article tiré au sort. Rend la liste et les articles placés ainsi."""
    out, used, found, papers = [], set(), set(), {}

    def add(x):
        out.append(x)
        used.add(x["_id"])
        papers[x["source"]] = papers.get(x["source"], 0) + 1
    for x in items:
        if (len(out) + 1) % ONE_IN == 0:
            lucky = next((d for d in drawn if d["_id"] not in used
                          and (len(out) >= FIRST or papers.get(d["source"], 0) < PER_PAPER)), None)
            if lucky:
                add(lucky)
                found.add(lucky["_id"])
        if x["_id"] not in used:
            add(x)
    return out, found


def front(db, page: int, size: int, only=None) -> dict:
    """Une page de la Une. `rank` : la place au classement ; `found` : « À découvrir » ; `also` : les autres journaux, même événement.
    `only` : une seule catégorie ({"section": …}). Le calcul est le même, parmi ses articles."""
    press = dict(listed(db), **(only or {}))
    ranked = admitted(db, press)
    there = {x["_id"] for x in ranked}
    rest = dict(press, hidden=False, **{"$expr": {"$not": [_REFUSED]}})
    latest = [x for x in db.links.find(rest).sort("at", -1).limit(LATEST) if x["_id"] not in there]
    kept, also = gather(ranked + latest)
    order, found = compose(spread(kept), draw([x for x in kept if x["_id"] not in there]))
    ranks = {x["_id"]: i + 1 for i, x in enumerate([x for x in order if x["_id"] in there])}
    start = page * size
    items = order[start:start + size + 1]
    if len(items) <= size:          # après les derniers arrivés : les plus anciens, par date
        shown = [x["_id"] for x in ranked + latest]
        items += list(db.links.find(dict(rest, _id={"$nin": shown})).sort("at", -1)
                      .skip(max(0, start - len(order))).limit(size + 1 - len(items)))
    more = {x["_id"]: {"rank": ranks.get(x["_id"]), "found": x["_id"] in found,
                       "also": [{"id": o["_id"], "source": o["source"]} for o in also.get(x["_id"], [])[:ALSO]]} for x in items}
    return {"items": items, "more": more, "ranked": len(ranks)}


def among(db, query: dict, page: int, size: int) -> list:
    """« Pour vous » : le même classement parmi les journaux et les catégories choisis, puis leurs autres articles, du plus récent au plus
    ancien. La personne les a choisis elle-même : pas de tirage au sort, pas de limite par journal, et rien n'est réuni."""
    ranked = admitted(db, query)
    start = page * size
    items = ranked[start:start + size + 1]
    if len(items) <= size:
        items += list(db.links.find(dict(query, _id={"$nin": [x["_id"] for x in ranked]}, hidden=False)).sort("at", -1)
                      .skip(max(0, start - len(ranked))).limit(size + 1 - len(items)))
    return items


def of_topic(db, topic: str, page: int, size: int) -> list:
    """Les articles d'un sujet : le même score, sur tous les ▲ et les ▼ reçus. Un sujet a peu d'articles : ni durée, ni minimum."""
    up, down = {"$ifNull": ["$up", 0]}, {"$ifNull": ["$down", 0]}
    return list(db.links.aggregate([
        {"$match": {"hidden": False, "topic": topic}},
        {"$addFields": {"value": {"$divide": [{"$subtract": [up, down]}, {"$add": [up, down, WEIGHT]}]}}},
        {"$sort": {"value": -1, "at": -1}}, {"$skip": page * size}, {"$limit": size + 1}]))
