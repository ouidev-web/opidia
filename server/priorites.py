"""Les suggestions d'après les centres d'intérêt : quel thème donne la carte suivante, et quelle page dans ce thème.

La personne choisit de un à cinq thèmes, dans son ordre (« Mes centres d'intérêt »), et combien de cartes sur dix viennent d'autres
thèmes : 0, 1, 2 ou 3.

Quel thème :
  - le premier thème choisi ouvre la pile ; chaque thème donne une carte, dans l'ordre choisi, avant qu'un seul se répète ;
  - ensuite, la place va au thème le plus en retard sur sa part (WEIGHTS) ; à égalité, au premier de la liste ;
  - les découvertes ont leurs places dans chaque dizaine (DISCOVERY) : un autre thème, tiré au sort ;
  - un thème qui n'a plus rien laisse sa place aux autres thèmes choisis. Quand ils sont tous vides, la pile s'arrête :
    elle ne s'élargit jamais toute seule.

Quelle page, dans un thème :
  - d'abord celles dont c'est le rôle principal, ou que themes.json nomme ; ensuite, celles dont c'est un rôle secondaire ;
  - parmi elles, les plus notées, puis le rang de départ. On compte les notes, on ne regarde jamais ce qu'elles disent ;
  - une personnalité et un sujet en alternance quand il y a les deux, et une autre sous-rubrique que la fois d'avant si les
    VARY suivantes en ont une ;
  - avant tout cela, une fois sur clickstream.STEP au plus et à rôle égal : une page proche de celles que la personne a notées,
    s'il y en a une dans le thème dont c'est le tour (clickstream.py). La note elle-même n'est jamais lue ;
  - une découverte : une page au hasard parmi les CLOSE premières de son thème. Jamais une page d'un thème choisi.

Ce module ne lit ni compte ni base : pile.py lui donne les pages déjà filtrées. Avec chaque carte part un état, qui dit où en est
la suite après elle. Le navigateur le garde et le renvoie ; le serveur ne le garde pas. Il ne donne accès à rien : une page qui
n'est pas dans celles que pile.py a filtrées ne peut pas sortir.
"""
from __future__ import annotations

import json
import os
import random
from collections import defaultdict, deque

from . import clickstream, topics

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "themes.json"), encoding="utf-8") as _file:
    # roles : les rôles et les rubriques du thème (roles.py). first : parmi les pages sans note, ces rubriques d'abord.
    # pages : des pages qui en sont sans que leur rubrique le dise : un club peut être de football, de rugby ou de basket.
    THEMES = json.load(_file)
MOST = 5                    # thèmes qu'une personne peut choisir
WEIGHTS = {1: (1,), 2: (6, 4), 3: (5, 3, 2), 4: (4, 3, 2, 1), 5: (6, 5, 4, 3, 2)}
DISCOVERY = {0: (), 10: (10,), 20: (5, 10), 30: (4, 7, 10)}         # part de découvertes : leurs places dans chaque dizaine
VARY, CLOSE = 6, 5
FAMILIES = topics.KINDS     # "people", "things"

_BY_ROLE, _BY_PAGE = defaultdict(list), defaultdict(list)
for _theme, _spec in THEMES.items():
    for _role in _spec["roles"]:
        _BY_ROLE[_role].append(_theme)
    for _page in _spec.get("pages", ()):
        _BY_PAGE[_page].append(_theme)


def themes_of(page: dict) -> dict:
    """{thème: 0 ou 1}. 0 : son rôle principal, ou une page nommée dans themes.json ; 1 : un rôle secondaire."""
    found = {theme: 0 for theme in _BY_PAGE.get(page["_id"], ())}
    for i, role in enumerate(page.get("roles") or ()):
        for theme in _BY_ROLE.get(role, ()):
            found.setdefault(theme, int(i != 0))
    return found


def _rank(page: dict, theme: str) -> tuple:
    n, first = (page.get("stats") or {}).get("n") or 0, THEMES[theme].get("first")
    aside = bool(first and not n and not any(r in first for r in page.get("roles") or ()))
    return (-n, aside, page.get("seed") is None, page.get("seed") or 0, page["_id"])


def _clean(line, served: set):
    """La file, sans les pages déjà données par un autre thème en tête."""
    while line and line[0][1] in served:
        line.popleft()
    return line


def _any(shelf: dict, served: set) -> bool:
    return any(_clean(line, served) for line in shelf.values())


def _next(shelf: dict, served: set, last_family, last_sub: dict, sub_of: dict) -> tuple:
    """La page suivante d'un thème choisi, qui en a encore une, et sa famille."""
    for degree in (0, 1):
        ready = [(family == last_family, line[0][0], family, line) for family in FAMILIES
                 for line in [_clean(shelf.get((degree, family)), served)] if line]
        if ready:
            break
    _, _, family, line = min(ready, key=lambda r: r[:3])
    near = []
    while line and len(near) < VARY:
        card = line.popleft()
        if card[1] not in served:
            near.append(card)
    page = near.pop(next((i for i, (_, p) in enumerate(near) if sub_of[p] != last_sub.get(family)), 0))[1]
    line.extendleft(reversed(near))
    return page, family


def _close(shelf: dict, near) -> deque:
    """Les pages d'un thème proches de celles qu'on a notées, la plus proche d'abord : [(degré, points, rang, page, famille)]."""
    points = near({qid for line in shelf.values() for _, qid in line})
    return deque(sorted((degree, -points[qid], rank, qid, family)
                        for (degree, family), line in shelf.items() for rank, qid in line if points.get(qid)))


def _state(state, config: list, size: int) -> tuple:
    """L'état renvoyé par le navigateur, vérifié. S'il est mal fait, ou d'un autre réglage : ValueError, et la suite repart du début."""
    if state is None:
        return 0, [0] * size, {}, None, {}, 0
    if not isinstance(state, dict) or state.get("config") != config:
        raise ValueError("un autre réglage")
    pos, served, last, prev, sub, wait = (state.get(k) for k in ("pos", "served", "last", "prev", "sub", "wait"))
    if type(pos) is not int or not 0 <= pos <= 10 ** 8 or not isinstance(served, list) or len(served) != size \
            or any(type(n) is not int or n < 0 for n in served) or sum(served) > pos \
            or type(wait) is not int or not 0 <= wait < clickstream.STEP \
            or not isinstance(last, dict) or any(k not in THEMES or v not in FAMILIES for k, v in last.items()) \
            or not (prev is None or isinstance(prev, str) and prev in THEMES) or not isinstance(sub, dict) \
            or any(k not in THEMES or not isinstance(d, dict) or any(f not in FAMILIES or not isinstance(v, str) or len(v) > 80
                                                                     for f, v in d.items()) for k, d in sub.items()):
        raise ValueError("un état mal fait")
    return pos, list(served), dict(last), prev, {k: dict(v) for k, v in sub.items()}, wait


def propose(pages, interests: list, discovery: int, seed: int, limit: int, scope: str = "", state=None, near=None) -> list:
    """Les `limit` cartes suivantes : [{"id", "theme", "reason": "priority" ou "discovery", "state"}], et "related" pour une page proche.

    interests, discovery : le réglage, déjà vérifié par pile.py. seed : un entier tiré par le navigateur, pour les découvertes.
    scope : ce qui a servi à filtrer (famille, pays, statut) ; un état d'un autre filtre ne vaut plus.
    state : celui de la dernière carte notée ou passée, pas de la dernière reçue. wait : les cartes à donner avant une autre page proche.
    near : des pages, on lui en donne, il rend les points de celles qui sont proches des pages notées. Sans lui, l'ordre ne change pas."""
    config, weights = [list(interests), discovery, scope, seed], WEIGHTS[len(interests)]
    pos, given, last, prev, sub, wait = _state(state, config, len(interests))
    mine, others = ({theme: defaultdict(list) for theme in THEMES} for _ in range(2))
    sub_of = {}
    for page in pages:
        found, qid, family = themes_of(page), page["_id"], topics.kind_of(page)
        inside = [theme for theme in interests if theme in found]
        sub_of[qid] = (page.get("roles") or [page.get("category") or ""])[0]
        for theme in inside or (t for t, degree in found.items() if discovery and not degree):
            (mine if inside else others)[theme][found[theme], family].append((_rank(page, theme), qid))
    for shelf in list(mine.values()) + list(others.values()):
        for key, line in shelf.items():
            shelf[key] = deque(sorted(line))
    close_by = {theme: _close(mine[theme], near) for theme in interests} if near else {}

    cards, served = [], set()
    while len(cards) < limit:
        related = False
        active = [i for i, theme in enumerate(interests) if _any(mine[theme], served)]
        if not active:
            break
        open_to = sorted(t for t in others if _any(others[t], served)) if pos % 10 + 1 in DISCOVERY[discovery] else []
        if open_to:
            chance = random.Random("%d/%d" % (seed, pos))
            theme = prev = chance.choice([t for t in open_to if t != prev] or open_to)
            close = sorted((rank, qid, family) for (_, family), line in others[theme].items()
                           for rank, qid in [card for card in line if card[1] not in served][:CLOSE])[:CLOSE]
            _, qid, family = chance.choice(close)
        else:
            turn = next((i for i in active if not given[i]), None)
            if turn is None:                                        # le plus en retard sur sa part
                total, whole = sum(given[i] for i in active) + 1, sum(weights[i] for i in active)
                turn = max(active, key=lambda i: weights[i] * total - given[i] * whole)
            theme = interests[turn]
            best = close_by.get(theme)
            while best and best[0][3] in served:
                best.popleft()
            related = bool(best and not wait and best[0][0] == min(degree for (degree, _), line in mine[theme].items() if _clean(line, served)))
            qid, family = best[0][3:] if related else _next(mine[theme], served, last.get(theme), sub.get(theme, {}), sub_of)
            wait = clickstream.STEP - 1 if related else max(0, wait - 1)
            sub.setdefault(theme, {})[family] = sub_of[qid]
            given[turn] += 1
        served.add(qid)
        last[theme] = family
        pos += 1
        cards.append({"id": qid, "theme": theme, "reason": "discovery" if open_to else "priority",
                      "state": {"config": config, "pos": pos, "served": list(given), "last": dict(last), "prev": prev, "wait": wait,
                                "sub": {k: dict(v) for k, v in sub.items()}}})
        if related:
            cards[-1]["related"] = "linked"
    return cards
