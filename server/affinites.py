"""Ce que d'autres ont aimé : si des personnes qui aiment X et Y aiment aussi Z, Z mérite sa chance, même s'il ne ressemble à rien de connu.

Deux canaux, jamais additionnés, chacun avec son état (« absent », « essai » : calculé sans effet, « actif » : il peut proposer la troisième place) :

  musique   Des goûts musicaux publics, sans lien avec Opidia (musique.json, fait par tools/musique.py). Il ne connaît que des artistes, et ne reçoit que des
            artistes dont on a dit qu'on les aime.
  opidia    Les goûts de culture des membres qui l'ont accepté, et eux seuls, réunis en totaux (common). Ce canal est à l'essai. Il ne change aucun conseil.

La même construction pour les deux. Deux calculs disent, chacun à sa façon, ce qui va avec un goût :

  EASE      P = inverse(XᵀX + λI)      B[i,j] = − P[i,j] / P[j,j], et 0 sur la diagonale      XᵀX : combien de personnes aiment à la fois i et j
            Il voit ce qu'un goût apporte en plus des autres : le meilleur des deux quand on en connaît plusieurs.
  cosinus   Les personnes communes, rapportées à la notoriété de l'un et de l'autre, et réduites par n / (n + 20) quand elles sont rares.
            Le meilleur des deux quand on ne connaît qu'un goût.

Leurs nombres ne se comparent pas : seuls leurs rangs sont réunis (merge). Il reste, pour chaque goût, une liste du plus proche au moins proche, sans aucun nombre : ni
coefficient, ni combien de personnes. Ensuite, chaque goût de quelqu'un donne 10 / (10 + rang) à ses proches, et on additionne (ask).

Dans le canal des membres, un goût compte à partir de 20 personnes. Un lien de X à Z demande que 5 au moins de ceux qui aiment X aiment Z, que 5 au moins ne l'aient pas dit,
et que Z soit plus fréquent chez eux que chez les autres. Trop peu de personnes : aucun lien.

D'un artiste à une sortie (lead) : d'abord une sortie dont l'un des dix plus proches est vraiment le cœur : il y joue, on y joue ses œuvres, ou elle lui rend hommage. Une
citation dans un texte ne suffit pas (heart). Il y en a rarement une. Sinon, ce que les artistes trouvés ont en commun : si la moitié d'entre eux font du jazz alors qu'un
dixième de tous les proches en fait, le jazz mérite sa chance.

Ce que personne ne reçoit : les goûts d'un autre membre, un nom, le nombre de personnes derrière une association.

Le retrait. Un membre qui retire son accord n'est plus lu au calcul suivant, et le calcul auquel il avait contribué est effacé tout de suite (withdraw) :
MyIA revient à ce qu'elle ferait sans lui. Un calcul par semaine, effacé au bout de trois.
"""
from __future__ import annotations

import datetime
import json
import math
import os
from collections import Counter, defaultdict

from . import conseil, reperes
from .db import now

STATES = ("absent", "essai", "actif")

# Où en est chaque canal. Il ne passe à « actif » qu'après une comparaison avec le calcul sans lui (tools/myia_mesure.py) et une relecture de ce qu'il expose.
STATE = {"musique": "actif", "opidia": "essai"}

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "musique.json"), encoding="utf-8") as _file:
    MUSIC = json.load(_file)            # {"genres": {artiste: [goûts]}, "model": None ou {"near": {artiste: [ses proches]}, "usual": {goût: part}}, et d'où cela vient}
reperes.GENRES.update(MUSIC["genres"])


def state(name: str) -> str:
    """Un canal sans modèle est « absent », quoi que dise STATE."""
    return STATE[name] if name != "musique" or MUSIC.get("model") else "absent"


# ---------------------------------------------------------------- ce qui va avec un goût

RANK, MOST = 10, 40                     # le poids d'un proche : 10 / (10 + rang) ; combien on en garde


def _inverse(m: list) -> list:
    """L'inverse d'une matrice symétrique définie positive (Gauss-Jordan, sans échange de lignes)."""
    m = [list(line) for line in m]
    for k in range(len(m)):
        pivot = 1.0 / m[k][k]
        row = m[k] = [x * pivot for x in m[k]]
        row[k] = pivot
        for i, line in enumerate(m):
            f = line[k]
            if i != k and f:
                line[k] = 0.0
                m[i] = [a - f * b for a, b in zip(line, row)]
    return m


def ease(rows: list, size: int, lam: float = 100.0) -> list:
    """rows : pour chaque personne, les numéros (de 0 à size − 1) de ce qu'elle aime, une fois chacun. Rend la matrice B."""
    gram = [[0.0] * size for _ in range(size)]
    for liked in rows:
        for i in set(liked):
            line = gram[i]
            for j in set(liked):
                line[j] += 1.0
    for i in range(size):
        gram[i][i] += lam
    p = _inverse(gram)
    return [[0.0 if i == j else -p[i][j] / p[j][j] for j in range(size)] for i in range(size)]


def neighbours(rows: list, size: int, shrink: int = 20) -> list:
    """Le cosinus des favoris communs, réduit par n / (n + 20) quand ils sont rares."""
    alone, both = Counter(), Counter()
    for liked in rows:
        liked = sorted(set(liked))
        alone.update(liked)
        both.update((i, j) for a, i in enumerate(liked) for j in liked[a + 1:])
    out = [[0.0] * size for _ in range(size)]
    for (i, j), n in both.items():
        out[i][j] = out[j][i] = n / math.sqrt(alone[i] * alone[j]) * n / (n + shrink)
    return out


def merge(lists: list, most: int = MOST) -> list:
    """Plusieurs listes rangées n'en font qu'une : chacune donne 10 / (10 + rang) à ce qu'elle cite."""
    total = Counter()
    for one in lists:
        for i, z in enumerate(one[:most]):
            total[z] += RANK / (RANK + i)
    return [z for z, _ in sorted(total.items(), key=lambda v: (-v[1], v[0]))[:most]]


def ask(near: dict, liked: list) -> list:
    """[(Z, score, [les goûts qui y mènent])], du plus fort au plus faible. Ce qu'on aime déjà n'y est pas."""
    total, parts, liked = Counter(), defaultdict(list), list(dict.fromkeys(liked))
    for x in liked:
        for i, z in enumerate(near.get(x) or ()):
            total[z] += RANK / (RANK + i)
            parts[z].append((i, x))
    return [(z, s, [x for _, x in sorted(parts[z])][:2]) for z, s in sorted(total.items(), key=lambda v: (-v[1], v[0])) if z not in liked]


# ---------------------------------------------------------------- les goûts réunis des membres

CAP, SINCE = 40, 365                    # par personne : ses 40 derniers goûts au plus, donnés depuis un an
TOGETHER, SIDE = 20, 5                  # voir en haut : combien de personnes pour un goût, et pour un lien
SIZE = 150                              # les goûts les plus partagés d'abord : au-delà, le calcul serait trop long pour le serveur
WEEK, LAST = 7, 21                      # jours : un calcul par semaine, gardé trois semaines au plus


def common(profiles: list) -> dict:
    """profiles : pour chaque personne, l'ensemble de ce qu'elle aime. Rend {X: [Z, …]}, du plus proche au moins proche.
    Toutes les fréquences portent sur les mêmes personnes : celles qui ont dit au moins deux goûts."""
    profiles = [set(p) for p in profiles if len(p) > 1]
    everyone, one = len(profiles), Counter(x for p in profiles for x in p)
    keep = sorted(sorted((x for x, n in one.items() if n >= TOGETHER), key=lambda x: (-one[x], x))[:SIZE])
    if len(keep) < 2:
        return {}
    at = {x: i for i, x in enumerate(keep)}
    rows = [[at[x] for x in p if x in at] for p in profiles]
    both, ways, out = Counter((i, j) for r in rows for i in r for j in r if i != j), (ease(rows, len(keep)), neighbours(rows, len(keep))), {}
    for i, x in enumerate(keep):
        fine = [j for j, z in enumerate(keep) if SIDE <= both[i, j] <= one[x] - SIDE and both[i, j] / one[x] > one[z] / everyone]
        near = merge([[keep[j] for j in sorted(fine, key=lambda j: (-way[i][j], j)) if way[i][j] > 0] for way in ways])
        if near:
            out[x] = near
    return out


# ---------------------------------------------------------------- le calcul de la semaine

def gather(db) -> list:
    """Les goûts des membres qui l'ont accepté, chacun une seule fois, sans rien écrire qui les relie : cette liste ne quitte pas la mémoire du serveur."""
    since, people = now() - datetime.timedelta(days=SINCE), list(db.myia_memory.find({"may.common": {"$exists": True}}, {"lived": 1}))
    rows = {p["_id"]: [r["topic"] for r in db.ratings.find({"account": p["_id"], "value": {"$in": [3, 10]}, "at": {"$gte": since}}, {"topic": 1}).sort("at", -1).limit(4 * CAP)] for p in people}
    fine = {t["_id"] for t in db.topics.find({"_id": {"$in": list({q for ids in rows.values() for q in ids})}}, {"roles": 1, "section": 1, "category": 1, "closed": 1}) if reperes.eligible(t)}
    lived = {p["_id"]: [to for x in p.get("lived") or () if x.get("v") == "yes" for to in x.get("to") or ()] for p in people}
    return [set((lived[who] + [q for q in ids if q in fine])[:CAP]) for who, ids in rows.items()]


def due(db) -> bool:
    state_ = db.myia_state.find_one({"_id": "opidia"}, {"at": 1}) or {}
    return not state_.get("at") or (now() - state_["at"]).days >= WEEK


def batch(db) -> bool:
    """Le calcul de la semaine. Sans assez de personnes, rien n'est gardé."""
    if not due(db):
        return False
    t = now()
    taken = db.myia_state.update_one({"_id": "opidia", "at": {"$not": {"$gt": t - datetime.timedelta(days=WEEK)}}}, {"$set": {"at": t}})
    if not taken.matched_count:
        if db.myia_state.find_one({"_id": "opidia"}, {"_id": 1}):
            return False
        db.myia_state.insert_one({"_id": "opidia", "at": t})
    turn = (db.myia_state.find_one({"_id": "opidia"}, {"out": 1}) or {}).get("out", 0)
    profiles = gather(db)
    near = common(profiles)
    # Un accord retiré pendant ce calcul : on ne garde rien, le suivant se fera sans cette personne.
    if (db.myia_state.find_one({"_id": "opidia"}, {"out": 1}) or {}).get("out", 0) != turn or not near:
        db.myia_models.delete_one({"_id": "opidia"})
        return False
    db.myia_models.replace_one({"_id": "opidia"}, {"at": t, "until": t + datetime.timedelta(days=LAST), "v": conseil.VERSION, "near": near, "usual": usual(near, reperes.tastes_of)}, upsert=True)
    return True


def withdraw(db) -> None:
    """Quelqu'un retire son accord : le calcul en cours disparaît tout de suite, et le prochain se fera sans ses goûts."""
    db.myia_models.delete_one({"_id": "opidia"})
    db.myia_state.update_one({"_id": "opidia"}, {"$inc": {"out": 1}, "$unset": {"at": ""}}, upsert=True)


# ---------------------------------------------------------------- d'un Z à une sortie

CLOSE, FIRST, AHEAD = 10, 30, 0.04      # une sortie pour l'un des dix premiers Z ; un goût, chez les trente premiers, plus présent d'au moins quatre points


def usual(near: dict, tastes_of) -> dict:
    """La part de chaque goût chez tous les proches de toutes les listes : ce que donnerait une liste prise au hasard."""
    every = [z for one in near.values() for z in one]
    return {t: round(n / len(every), 4) for t, n in sorted(Counter(t for z in every for t in tastes_of(z)).items())}


def bridges(ranked: list, often: dict, tastes_of) -> list:
    """[(goût, avance, [Z…], [X…])] : les goûts plus présents chez les Z trouvés que dans une liste prise au hasard. ranked : ce que rend ask ; often : ce que rend usual."""
    whole, share, zs, xs = sum(s for _, s, _ in ranked), Counter(), defaultdict(list), defaultdict(Counter)
    for z, s, why in ranked:
        for t in tastes_of(z):
            share[t] += s / whole
            zs[t].append(z)
            for x in why:
                xs[t][x] += s
    ahead = [(share[t] - often.get(t, 0), t) for t in share if len(zs[t]) >= 2]
    return [(t, round(a, 4), zs[t][:3], [x for x, _ in xs[t].most_common(2)]) for a, t in sorted(ahead, key=lambda v: (-v[0], v[1])) if a >= AHEAD]


def heart(offer: dict, z: str) -> int:
    """Z est-il le cœur de cette sortie ? 2 : son nom est dans le titre. 1 : il est à l'affiche, on y joue ses œuvres, ou le résumé le dit. 0 : il est seulement cité.
    Pour un goût, il suffit qu'elle en parle."""
    link = offer["why"].get(z) or {}
    if offer["near"].get(z, 0) < 0.40 or z in reperes.TASTES:
        return int(offer["near"].get(z, 0) >= 0.40)
    if link.get("by") == "titre":
        return 2
    return int(link.get("role") in ("affiche", "oeuvre") or link.get("by") == "chapeau" and link.get("role") in ("createur", "hommage"))


def lead(label: str, ranked: list, often: dict, tastes_of, known: set) -> dict:
    """Une piste prête pour conseil.choose : les sorties à essayer, dans l'ordre, et pourquoi. known : les goûts que le calcul habituel sert déjà."""
    def find(desk, kept):
        place = {row[1]["_id"]: i for i, row in enumerate(conseil.rank(desk, kept))}
        ready = sorted((o for o in desk.offers if o["_id"] in place), key=lambda o: (label == "musique" and o["form"] not in conseil.HOME["musique"], place[o["_id"]]))      # puis le score habituel
        for z, _, why in ranked[:CLOSE]:
            for o in sorted((o for o in ready if heart(o, z)), key=lambda o: -heart(o, z)):
                yield o, {"to": z, "from": why}
        for taste, _, zs, why in bridges(ranked, often, tastes_of):
            if taste not in known:
                for o in ready:
                    if taste in o["near"]:
                        yield o, {"to": taste, "through": zs, "from": why}
    return {"label": label, "find": find}


def leads(db, liked: list, known: set) -> dict:
    """{canal: piste} pour des goûts confirmés. L'état du canal n'est pas regardé ici : c'est first, et la mesure, qui s'en servent."""
    ours = db.myia_models.find_one({"_id": "opidia", "until": {"$gt": now()}}) if db is not None else None
    out = {}
    for name, model in (("musique", MUSIC.get("model")), ("opidia", ours)):
        ranked = ask(model["near"], liked)[:FIRST] if model else ()
        if ranked:
            out[name] = lead(name, ranked, model["usual"], reperes.tastes_of, known)
    return out


def first(found: dict):
    """La piste qui peut proposer la troisième place : une seule, et seulement si son canal est « actif »."""
    return next((found[name] for name in ("opidia", "musique") if name in found and state(name) == "actif"), None)
