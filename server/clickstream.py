"""Des pages que les lecteurs de Wikipédia ouvrent l'une après l'autre : « Proche d'une page notée ».

Wikimedia publie chaque mois le nombre de passages d'une page à l'autre (Clickstream, CC0) : des totaux, jamais une personne.
tools/pile_clickstream.py en tire clickstream.json, une fois pour toutes, avant la publication. Ici, on ne fait que lire ce
fichier : le serveur ne demande rien à Wikimedia, et ne lui envoie rien.

Ce qu'on regarde d'une personne : les WINDOW dernières pages qu'elle a notées. Jamais la note : −10, 0 et +10 donnent les mêmes
cartes. « Pas d'avis » et « Passer » n'amènent rien. Rien de plus n'est gardé.

Ce que cela change : une carte sur STEP au plus, dans l'ordre « Suggestions » et dans les centres d'intérêt. Une page proche ne
fait que remonter. Elle est déjà dans la sélection : les filtres, le pays, les pages fermées et les cartes passées sont vus avant.
"""
from __future__ import annotations

import json
import os
from collections import Counter, deque

WINDOW = 12             # pages notées qu'on regarde, la dernière d'abord
STEP = 4                # une carte sur quatre, au plus

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "clickstream.json"), encoding="utf-8") as _file:
    GRAPH = json.load(_file)["graph"]           # {page: [[page ouverte ensuite, score de 100 à 1000]]}


def recent(db, account_id, never) -> list:
    """Les dernières pages notées, sans lire la note. Une page fermée depuis ne compte plus."""
    rows = db.ratings.find({"account": account_id, "value": {"$ne": None}}, {"_id": 0, "topic": 1})
    ids = [r["topic"] for r in rows.sort([("at", -1), ("topic", 1)]).limit(WINDOW) if r["topic"] not in never]
    there = {t["_id"] for t in db.topics.find({"_id": {"$in": ids}, "closed": None}, {"_id": 1})} if ids else ()
    return [q for q in ids if q in there]


def near(noted: list, allowed) -> Counter:
    """{page: points}, parmi `allowed` : les pages proches de celles qu'on a notées. La dernière note compte le plus, et les points
    s'ajoutent quand plusieurs pages notées mènent à la même."""
    out = Counter()
    for i, page in enumerate(noted[:WINDOW]):
        for other, score in GRAPH.get(page, ()):
            if other in allowed:
                out[other] += score * STEP / (STEP + i)
    return out


def central(allowed) -> Counter:
    """{page: points} : dans une sélection, les pages vers lesquelles les lecteurs vont le plus depuis les autres."""
    out = Counter()
    for page in allowed:
        for other, score in GRAPH.get(page, ()):
            if other in allowed:
                out[other] += score
    return out


def promote(queue: list, points) -> list:
    """[(page, pourquoi elle est là, remontée ou non)]. La première place de chaque groupe de STEP va à la page qui a le plus de
    points ; la dernière reste à celle qui attend un résultat (« near »). Les autres gardent leur ordre."""
    held = {i for i in range(STEP - 1, len(queue), STEP) if queue[i][1] == "near"}
    free = [(i, page["_id"]) for i, (page, _) in enumerate(queue) if i not in held]
    first = deque(sorted((i for i, q in free if points.get(q)), key=lambda i: (-points[queue[i][0]["_id"]], i)))
    rest, done, out = deque(i for i, _ in free), set(), []
    for place, pair in enumerate(queue):
        if place in held:
            out.append(pair + (False,))
            continue
        up = place % STEP == 0
        while up and first and first[0] in done:
            first.popleft()
        up = up and bool(first)
        while not up and rest[0] in done:
            rest.popleft()
        i = (first if up else rest).popleft()
        done.add(i)
        out.append(queue[i] + (up,))
    return out
