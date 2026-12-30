"""Compare les façons de choisir de MyIA, sur le vrai agenda et des personnes inventées. Aucune donnée de membre.

    python3 tools/myia_mesure.py              lit le catalogue de la base locale (OPIDIA_DB_NAME)
    python3 tools/myia_mesure.py FICHIER      lit des fiches gardées dans un fichier

Les personnes inventées. Chacune a trois à cinq goûts parmi ceux du lexique, tirés d'un petit nombre de profils (« musique et danse », « arts », « famille »…),
dont une partie ne se dit pas : elle n'en a noté que deux ou trois. Une sortie lui « conviendrait » si elle touche un de ses vrais goûts, dit ou non.

Ce que cela mesure : si la bonne réponse existe dans le catalogue, laquelle des façons de choisir la montre, à combien de goûts différents elle donne une chance,
si elle trouve un goût que la personne n'avait pas dit, et si les mêmes sorties reviennent chez tout le monde. Ce que cela ne mesure pas : le plaisir d'une vraie personne. Seul le pilote peut le dire.
"""
import datetime
import functools
import json
import math
import os
import random
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import affinites, conseil, reperes, sorties  # noqa: E402

PROFILES = (                      # des goûts qui vont souvent ensemble : c'est ce que les associations doivent retrouver
    ("jazz", "blues", "soul", "monde", "danse"), ("classique", "opera", "piano", "choeur", "danse"), ("photo", "contemporain", "peinture", "architecture", "design"),
    ("theatre", "humour", "impro", "litterature", "cabaret"), ("rock", "chanson", "electro", "rap", "concert"), ("cinema", "documentaire", "animation", "bandes", "imaginaire"),
    ("histoire", "architecture", "litterature", "philosophie", "sciences"), ("nature", "jardin", "animaux", "cuisine", "artisanat"))


# ---------------------------------------------------------------- d'autres façons de réunir des goûts, pour comparer avec celle d'affinites.common

def pairs(profiles: list) -> dict:
    """gain(Z | X,Y) = n / (n + 20) × [fréquence(Z | X,Y) − fréquence(Z)], n : combien aiment X et Y. Au moins 20 personnes, dont 5 aiment Z et 5 non.
    Rend {"pairs": {"X|Y": [[Z, gain]]}, "ones": {"X": [[Z, gain]]}} : ones, la même chose à partir d'un seul goût."""
    profiles, few, side = [set(p) for p in profiles if len(p) > 1], affinites.TOGETHER, affinites.SIDE
    everyone, one = len(profiles), Counter(x for p in profiles for x in p)
    often = {x for x, n in one.items() if n >= few}
    two = Counter((x, y) for p in profiles for x in p & often for y in p & often if x < y)
    with_one, with_two = defaultdict(Counter), defaultdict(Counter)
    for p in profiles:
        mine = sorted(p & often)
        for i, x in enumerate(mine):
            with_one[x].update(p)
            for y in mine[i + 1:]:
                if two[x, y] >= few:
                    with_two[x, y].update(p)

    def best(n: int, seen: Counter, known: tuple) -> list:
        gains = [(n / (n + 20) * (m / n - one[z] / everyone), z) for z, m in seen.items() if z not in known and m >= side and n - m >= side]
        return [[z, round(g, 4)] for g, z in sorted(gains, key=lambda v: (-v[0], v[1]))[:20] if g > 0]
    return {"pairs": {"%s|%s" % xy: best(two[xy], seen, xy) for xy, seen in with_two.items()}, "ones": {x: best(one[x], seen, (x,)) for x, seen in with_one.items()}}


def look(model: dict, liked: list) -> list:
    """[(Z, gain, [X, Y])] : d'abord à partir de deux goûts, puis d'un seul s'il n'y a pas de paire."""
    liked, out = list(dict.fromkeys(liked)), {}
    for i, x in enumerate(liked):
        for y in liked[i + 1:]:
            for z, g in model["pairs"].get("%s|%s" % (min(x, y), max(x, y)), ()):
                if z not in liked and g > out.get(z, (0,))[0]:
                    out[z] = (g, [x, y])
    if not out:
        for x in liked:
            for z, g in model["ones"].get(x, ()):
                if z not in liked and g > out.get(z, (0,))[0]:
                    out[z] = (g, [x])
    return [(z, g, why) for z, (g, why) in sorted(out.items(), key=lambda v: (-v[1][0], v[0]))]


def between(profiles: list, liked: set, most: int = None) -> list:
    """Chaque personne qui partage au moins deux goûts pèse son cosinus × m / (m + 2), m : les goûts communs. most : seulement les plus proches."""
    near, out = [], Counter()
    for i, p in enumerate(profiles):
        m = len(p & liked)
        if m >= min(2, len(liked)):
            near.append((m / math.sqrt(len(p) * len(liked)) * m / (m + 2), i))
    for weight, i in sorted(near, key=lambda v: (-v[0], v[1]))[:most]:
        for z in profiles[i] - liked:
            out[z] += weight
    return [(z, s, sorted(liked)[:2]) for z, s in sorted(out.items(), key=lambda v: (-v[1], v[0]))]


# ---------------------------------------------------------------- les personnes inventées

def someone(rng) -> tuple:
    """(ses vrais goûts, ce qu'elle a noté)."""
    pool = [t for t in rng.choice(PROFILES) if t in reperes.TASTES]
    mine = set(rng.sample(pool, min(len(pool), rng.randint(3, 4))))
    if rng.random() < 0.5:
        mine.add(rng.choice(list(reperes.TASTES)))                       # et un goût à elle
    return mine, set(rng.sample(sorted(mine), min(len(mine), rng.randint(2, 3))))


@functools.lru_cache(1)
def catalog() -> list:
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as file:
            offers = json.load(file)
        for o in offers:
            sorties._prepare(o, None)
        sorties.families(offers)
        return offers
    from server import db
    return sorties.load(db.database())["offers"]


def clues(noted) -> list:
    return [conseil.liked(t, [(t, "direct", ""), (t, "theme", "")], 10 if i % 2 else 3) for i, t in enumerate(sorted(noted))]


def run(name: str, people: list, offers: list, days: list, moment: tuple, model: str, lead_of=None) -> str:
    good = served = third = shown = led = unsaid = 0
    seen, places, began = Counter(), Counter(), time.perf_counter()
    for n, (true, noted) in enumerate(people):
        lead = lead_of(noted) if lead_of else None
        cards = conseil.choose(conseil.Desk(offers, {"days": days}, clues(noted), seed="p%d" % n, model=model, moment=moment), lead=lead)
        fits = [bool(true & c["offer"]["near"].keys()) for c in cards]
        good += any(fits)
        third += len(fits) > 2 and fits[2]
        served += len(noted & {t for c in cards for t in c["offer"]["near"]}) / len(noted)
        unsaid += bool((true - noted) & {t for c in cards for t in c["offer"]["near"]})
        led += any("lead" in c for c in cards)
        shown += len(cards)
        seen.update(c["offer"]["group"] for c in cards)
        places.update(reperes.key(c["offer"].get("place", {}).get("name")) for c in cards)
    n = len(people)
    top = sum(v for _, v in seen.most_common(max(1, len(seen) // 10))) / max(1, shown)
    return ("%-34s une idée convient %5.1f %% | la troisième %5.1f %% | goûts dits servis %5.1f %% | un goût jamais dit trouvé %5.1f %% | sorties %4d | lieux %4d | les 10 %% les plus montrées %4.1f %% | piste %5.1f %% | %.0f ms"
          % (name, 100 * good / n, 100 * third / n, 100 * served / n, 100 * unsaid / n, len(seen), len(places), 100 * top, 100 * led / n, 1000 * (time.perf_counter() - began) / n))


def crowd(size: int) -> list:
    """Les goûts réunis de size personnes inventées. Une sur quatre aime beaucoup de choses en plus, prises au hasard."""
    rng, out = random.Random(size), []
    for _ in range(size):
        mine = someone(rng)[0]
        out.append(mine | set(rng.sample(list(reperes.TASTES), rng.randint(8, 16))) if rng.random() < 0.25 else mine)
    return out


# (son nom, la façon de choisir, combien de personnes ont réuni leurs goûts, et comment on s'en sert)
TRIALS = tuple((model, model, 0, "") for model in conseil.MODELS) + tuple(("renforce, goûts réunis de %d" % n, "renforce", n, "common") for n in (60, 150, 500, 2000)) + (
    ("500, par paires", "renforce", 500, "pairs"), ("500, tous les voisins", "renforce", 500, "between"), ("500, les 30 plus proches", "renforce", 500, "between 30"))


def trial(name: str, model: str, size: int, how: str) -> str:
    """Une façon de choisir, essayée sur les mêmes personnes. Chacune tourne dans son propre processus."""
    offers, rng = catalog(), random.Random(20270102)
    first = datetime.date.fromisoformat(max(sorties.today().isoformat(), min((d for o in offers for d in o["days"]), default=sorties.today().isoformat())))
    days, moment = [(first + datetime.timedelta(days=i)).isoformat() for i in range(7)], (first.isoformat(), 600)
    people, lead_of = [someone(rng) for _ in range(300)], None
    if size:
        others = crowd(size)
        near = affinites.common(others) if how == "common" else pairs(others) if how == "pairs" else None

        def lead_of(noted):
            mine = sorted(noted)
            ranked = affinites.ask(near, mine) if how == "common" else look(near, mine) if how == "pairs" else between(others, set(noted), 30 if "30" in how else None)[:20]
            return affinites.lead("opidia", ranked, {}, lambda z: [z], set(noted)) if ranked else None
    return run(name, people, offers, days, moment, model, lead_of)


def main() -> None:
    print("300 personnes inventées, les sorties des 7 jours qui viennent. Une minute environ.", flush=True)
    with ProcessPoolExecutor(min(4, max(1, (os.cpu_count() or 2) // 2))) as pool:
        for line in pool.map(trial, *zip(*TRIALS)):
            print(line, flush=True)


if __name__ == "__main__":
    main()
