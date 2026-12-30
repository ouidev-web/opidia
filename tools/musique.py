"""Fabrique server/musique.json : ce que MyIA sait de la musique. Des données libres (CC0) seulement, et aucune donnée de membre.

    python3 tools/musique.py DOSSIER ARCHIVE             relit ce qui manque et réécrit le fichier
    python3 tools/musique.py DOSSIER ARCHIVE --mesure    compare les façons de faire, sans rien écrire

DOSSIER garde les réponses des sites déjà lues. ARCHIVE est l'échantillon de ListenBrainz (environ 250 Mo), à prendre d'abord et à effacer ensuite, avec l'outil zstd pour l'ouvrir :
https://data.metabrainz.org/pub/musicbrainz/listenbrainz/sample/

1. Le genre des artistes, d'après Wikidata (P136). Deux goûts par artiste au plus, les plus cités. « Musiques du monde » ne sert que s'il n'y a rien d'autre : ce
   genre est trop large.
2. Les favoris de l'échantillon : 4 613 personnes et cent artistes. Un favori, c'est au moins un morceau aimé, d'un seul artiste. Quand la même personne a aimé un morceau
   et pas un autre, cet artiste ne compte pas pour elle. Les numéros des personnes servent à réunir leurs morceaux, puis disparaissent.
3. Cent artistes, c'est peu. Pour les autres : ceux qu'on écoute souvent dans la même séance, que ListenBrainz publie pour chaque artiste, rapportés à leur notoriété.
4. Pour chaque artiste, les deux listes n'en font qu'une (server/affinites.py, merge). Seul l'ordre est écrit.

À relancer quand la liste des artistes change (server/seed.json, server/reperes.txt).
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import subprocess
import sys
import tarfile
import time
import urllib.request
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
OUT = os.path.join(ROOT, "server", "musique.json")
if not os.path.exists(OUT):
    with open(OUT, "w", encoding="utf-8") as file:
        json.dump({"genres": {}, "model": None}, file)
from server import affinites, reperes, wiki  # noqa: E402
from tools import myia_mesure  # noqa: E402
from tools.parquet import Parquet  # noqa: E402

ROLES, KINDS, PAUSE = {"chanteur", "rappeur", "musicien", "groupe"}, {"musicien", "compositeur"}, 7
SIMILAR = ("https://labs.api.listenbrainz.org/similar-artists/json?algorithm=session_based_days_7500_session_300_contribution_5_threshold_10_limit_100_filter_True_skip_30"
           "&artist_mbids=")
USERS = "https://api.listenbrainz.org/1/popularity/artist"
TOGETHER, LEAST = 20, 5         # un lien demande vingt séances communes, et une liste cinq proches : en dessous, c'est du bruit


# ---------------------------------------------------------------- lire, une seule fois

class Box:
    """Le dossier des réponses déjà lues : un fichier par sorte de réponse, {demande: réponse}."""

    def __init__(self, folder: str):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)

    def read(self, name: str, wanted, fetch, by: int, pause: float) -> dict:
        """Les réponses à ce qui est demandé. fetch lit ce qui manque, by demandes à la fois. Un refus arrête tout : ce qui est lu reste gardé."""
        path = os.path.join(self.folder, name + ".json")
        have = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        missing = sorted(set(wanted) - have.keys())
        for i in range(0, len(missing), by):
            some = missing[i:i + by]
            have.update(dict.fromkeys(some), **fetch(some))
            with open(path, "w", encoding="utf-8") as out:
                json.dump(have, out, ensure_ascii=False)
            print("%s : %d sur %d" % (name, min(i + by, len(missing)), len(missing)), flush=True)
            time.sleep(pause)
        return {k: have[k] for k in wanted if have.get(k)}


def _wikidata(ids: list, props: str) -> dict:
    return wiki.get_json("https://www.wikidata.org/w/api.php", {"action": "wbgetentities", "ids": "|".join(ids), "props": props, "languages": "en", "format": "json"})["entities"]


def _claims(ids: list) -> dict:
    def told(entity, prop):
        return [c["mainsnak"]["datavalue"]["value"] for c in entity.get("claims", {}).get(prop, []) if c["mainsnak"].get("datavalue") and c.get("rank") != "deprecated"]
    return {q: {"mbid": told(e, "P434"), "genres": [g["id"] for g in told(e, "P136")]} for q, e in _wikidata(ids, "claims").items()}


def _names(ids: list) -> dict:
    return {g: (e.get("labels", {}).get("en") or {}).get("value", "") for g, e in _wikidata(ids, "labels").items()}


def _listenbrainz(url: str, body=None) -> list:
    data = json.dumps(body).encode() if body else None
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers={"User-Agent": wiki.user_agent(), "Content-Type": "application/json"}), timeout=30) as answer:
        out, left, wait = json.loads(answer.read()), answer.headers.get("X-RateLimit-Remaining"), answer.headers.get("X-RateLimit-Reset-In")
    if left and int(left) <= 2:
        time.sleep(float(wait or 5) + 1)
    return out


def sample(path: str) -> tuple:
    """(pour chaque personne, les artistes qu'elle aime et ceux qu'elle n'aime pas ; la page Wikidata de chaque artiste). Rien ne dit qui est qui."""
    head = re.compile(rb'"artist_mbid":"([0-9a-f-]{36})"'), re.compile(rb'"wikidata":"https?://www\.wikidata\.org/(?:wiki|entity)/(Q\d+)"')
    page, files = {}, {}
    with subprocess.Popen(["zstd", "-dcq", path], stdout=subprocess.PIPE) as opened, tarfile.open(fileobj=opened.stdout, mode="r|") as archive:
        for one in archive:
            name = one.name.rsplit("/", 1)[-1]
            if name == "artists_cache.jsonl":
                for line in archive.extractfile(one):
                    found = [p.search(line.split(b'"release_group_data"', 1)[0]) for p in head]
                    if all(found):
                        page[found[0][1].decode()] = found[1][1].decode()
            elif name in ("recording_feedback.parquet", "recording_artist.parquet"):
                files[name] = Parquet(archive.extractfile(one).read())
    says, by = files["recording_feedback.parquet"], files["recording_artist.parquet"]
    tracks, opinions = says.column("recording_mbid"), defaultdict(lambda: defaultdict(set))
    wanted = set(tracks)
    artist = {t: a[0].decode() for t, a in zip(by.column("recording_mbid"), by.lists("artist_mbids.list.element")) if len(a) == 1 and t in wanted}
    for who, track, said in zip(says.column("user_id"), tracks, says.column("feedback")):
        if track in artist and said:
            opinions[who][page.get(artist[track], artist[track])].add(said > 0)
    people = [({a for a, x in one.items() if x == {True}}, {a for a, x in one.items() if x == {False}}) for one in opinions.values()]
    return sorted((p for p in people if p[0]), key=lambda p: (sorted(p[0]), sorted(p[1]))), page


# ---------------------------------------------------------------- calculer

def tastes(genres: list, names: dict) -> list:
    found = Counter(t for g in genres for t in reperes.tastes_in(reperes.words(names.get(g) or "")) if t in reperes._MUSIC)
    if len(found) > 1:
        found.pop("monde", None)
    return [t for t, _ in found.most_common(2)]


def together(heard: dict, users: dict, page: dict, known) -> dict:
    """{artiste: [ses proches, du plus proche au moins proche]} : combien de séances les réunissent, divisé par (l'un × l'autre) puissance 1/4.
    Sans cette division, les plus célèbres seraient proches de tout le monde."""
    score = defaultdict(dict)
    for a, row in heard.items():
        for b, times in row:
            x, z = page.get(a), page.get(b)
            if times >= TOGETHER and x and z and x != z and users.get(a) and users.get(b):
                for one, other in ((x, z), (z, x)):
                    score[one][other] = max(score[one].get(other, 0), times / (users[a] * users[b]) ** 0.25)
    return {x: [z for z in sorted(row, key=lambda z: (-row[z], z)) if known(z)] for x, row in score.items()}


def by_ease(likes: list, known=lambda z: True) -> dict:
    """{artiste: [ses proches]} d'après les favoris, le coefficient le plus fort d'abord."""
    items = sorted({a for p in likes for a in p})
    at = {a: i for i, a in enumerate(items)}
    b = affinites.ease([[at[a] for a in p] for p in likes], len(items))
    return {x: [items[j] for j in sorted(range(len(items)), key=lambda j: (-b[i][j], j)) if b[i][j] > 0 and known(items[j])] for i, x in enumerate(items)}


def table(*ways) -> dict:
    out = {x: affinites.merge([way[x] for way in ways if way.get(x)]) for x in sorted(set().union(*ways))}
    return {x: near for x, near in out.items() if len(near) >= LEAST}


# ---------------------------------------------------------------- mesurer

def measure(people: list, heard: dict) -> None:
    """Sur les personnes de l'échantillon : on en cache une sur cinq, on ne révèle que quelques-uns de ses favoris, et on regarde si les trois premiers artistes proposés
    en contiennent un autre. heard ne vient pas de ces personnes en particulier, mais ListenBrainz les compte parmi toutes les siennes."""
    likes, dice = [sorted(p) for p, _ in people], random.Random(20261230)
    order = list(range(len(likes)))
    dice.shuffle(order)
    hundred, hits, wrong, shown, fresh, rest = {a for p in likes for a in p}, defaultdict(list), Counter(), defaultdict(Counter), defaultdict(list), []
    near = {x: [z for z in row if z in hundred] for x, row in heard.items() if x in hundred}
    for fold in range(5):
        train, test = [likes[u] for i, u in enumerate(order) if i % 5 != fold], [u for i, u in enumerate(order) if i % 5 == fold and len(likes[u]) >= 6]
        often, ease, members = [z for z, _ in Counter(z for p in train for z in p).most_common()], by_ease(train), dice.sample(train, 500)
        pairs = myia_mesure.pairs(members)
        tables = {"EASE": table(ease), "les mêmes séances": table(near), "les deux, par rangs": table(ease, near), "500 membres, EASE et cosinus": affinites.common(members)}
        share = {name: affinites.usual(one, reperes.tastes_of) for name, one in tables.items()}
        ways = {"les plus aimés": lambda given: [(z, 1, []) for z in often if z not in given], "500 membres, par paires": lambda given: myia_mesure.look(pairs, given),
                **{name: lambda given, one=one: affinites.ask(one, given) for name, one in tables.items()}}
        for u in test:
            mine = random.Random(u).sample(likes[u], len(likes[u]))
            hidden = set(mine[5:])
            rest.append({t for z in hidden for t in reperes.tastes_of(z)})
            for told in (1, 3, 5):
                given = mine[:told]
                said = {t for z in given for t in reperes.tastes_of(z)}
                for name, way in ways.items():
                    ranked = way(given)
                    best = [z for z, *_ in ranked[:3]]
                    hits[told, name].append(any(z in hidden for z in best))
                    wrong[told, name] += sum(z in people[u][1] for z in best)
                    shown[told, name].update(best)
                    new = [t for t, *_ in affinites.bridges(ranked[:affinites.FIRST], share[name], reperes.tastes_of) if t not in said][:1] if name in share else []
                    fresh[told, name] += [(t, t in rest[-1]) for t in new]
    base = Counter(t for one in rest for t in one)                      # la part des mêmes personnes chez qui ce genre était caché
    for told in (1, 3, 5):
        print("\n%d favori(s) connu(s), %d personnes : un autre favori dans les trois premiers" % (told, len(rest)))
        for name in ("les plus aimés", "EASE", "les mêmes séances", "les deux, par rangs", "500 membres, par paires", "500 membres, EASE et cosinus"):
            good, all_, new = sum(hits[told, name]), len(rest), fresh[told, name]
            line = "  %-30s %5.1f %% (± %.1f) | les 10 plus proposés %3.0f %% | dit ne pas aimer %.1f %%" % (
                name, 100 * good / all_, 196 * math.sqrt(good * (all_ - good) / all_ ** 3), 100 * sum(n for _, n in shown[told, name].most_common(10)) / sum(shown[told, name].values()),
                100 * wrong[told, name] / all_)
            if new:
                line += " | un genre pas encore dit : juste %.0f %%, au hasard %.0f %%, dans %.0f %% des cas" % (
                    100 * sum(x for _, x in new) / len(new), 100 * sum(base[t] for t, _ in new) / all_ / len(new), 100 * len(new) / all_)
            print(line)


# ---------------------------------------------------------------- tout faire

def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    box = Box(sys.argv[1])
    with open(os.path.join(ROOT, "server", "seed.json"), encoding="utf-8") as file:
        ours = [t["_id"] for t in json.load(file)["topics"] if ROLES & set(t.get("roles") or ())]
    ours = list(dict.fromkeys(ours + [q for q, v in reperes.NAMES.items() if v["kind"] in KINDS]))
    people, page = sample(sys.argv[2])
    of = {q: m for m, q in page.items()}
    ids = box.read("artistes", ours, _claims, 50, PAUSE)
    page.update({m: q for q, v in ids.items() for m in v["mbid"]})
    of.update({q: v["mbid"][0] for q, v in ids.items() if v["mbid"]})
    wanted = {of[q] for q in ids.keys() | {a for p, _ in people for a in p} if q in of}
    heard = box.read("seances", wanted, lambda some: {some[0]: [[x["artist_mbid"], x["score"]] for x in _listenbrainz(SIMILAR + some[0]) if x["artist_mbid"] != some[0]]}, 1, 0.5)
    users = box.read("auditeurs", wanted | {b for row in heard.values() for b, _ in row}, lambda some: {x["artist_mbid"]: x.get("total_user_count") or 0 for x in _listenbrainz(USERS, {"artist_mbids": some})}, 100, 0.5)
    artists = ids.keys() | {page[b] for row in heard.values() for b, _ in row if b in page} | {a for p, _ in people for a in p}
    ids = box.read("artistes", artists, _claims, 50, PAUSE)
    names = box.read("genres", {g for v in ids.values() for g in v["genres"]}, _names, 50, PAUSE)
    genres = {q: tastes(v["genres"], names) for q, v in sorted(ids.items())}
    genres = {q: v for q, v in genres.items() if v}
    reperes.GENRES.clear()
    reperes.GENRES.update(genres)
    links = together(heard, users, page, reperes.tastes_of)
    if "--mesure" in sys.argv:
        return measure(people, links)
    near = table(by_ease([p for p, _ in people], reperes.tastes_of), links)
    today = time.strftime("%Y-%m-%d")
    with open(OUT, "w", encoding="utf-8") as file:
        json.dump({"genres": genres, "genres_from": {"source": "Wikidata, P136", "licence": "CC0", "read": today},
                   "model": {"near": near, "usual": affinites.usual(near, reperes.tastes_of)},
                   "model_from": {"source": "ListenBrainz, " + os.path.basename(sys.argv[2]) + " et similar-artists", "licence": "CC0", "read": today,
                                  "people": len(people), "loved": len({a for p, _ in people for a in p})}}, file, ensure_ascii=False, separators=(",", ":"))
    print("%d artistes avec un genre, %d avec leurs proches, dont %d d'Opidia ; %d Ko" % (len(genres), len(near), len(near.keys() & set(ours)), os.path.getsize(OUT) // 1024))


if __name__ == "__main__":
    main()
