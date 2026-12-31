"""« Pour vous » : le fil de presse d'une personne, à côté de la Une.

La Une est la même pour tout le monde (une.py) et rien de ce qui suit ne la change. Ici, la personne règle elle-même :
  - ses journaux et ses catégories : rien d'autre n'entre. Sans choix, tous les médias de la liste entrent ;
  - jusqu'à cinq thèmes, dans son ordre ;
  - la part de découvertes : 0, 1, 2 ou 3 articles sur dix, hors de ses thèmes ;
  - ses gestes (SIGNALS), chacun éteint tant qu'elle ne l'a pas allumé : ses ▲▼ sur les articles, les sujets qu'elle a notés ;
  - les journaux dont elle veut moins (less) : un article au plus par page.

Le calcul, dans l'ordre :
1. les articles du classement public, au même score que la Une, puis les autres articles partagés depuis DAYS jours, du plus récent au
   plus ancien (_lot). Les articles d'un même événement sont réunis (une.gather) ;
2. dans chaque thème, et sans thème dans la liste entière, un article peut gagner quelques places sur cet ordre : _places. Jamais plus de
   CLIMB. Un geste aide un article à se montrer, il ne lui donne pas la première place ;
3. sans thème, c'est cette liste qui s'affiche. Avec des thèmes, chacun donne un article dans l'ordre choisi, puis la place va au thème le plus
   en retard sur sa part (priorites.WEIGHTS) ; à égalité, au premier de la liste ;
4. les découvertes ont leurs places dans chaque dizaine (priorites.DISCOVERY). Une découverte a un thème connu, et aucun n'est choisi. Deux
   découvertes n'ont pas le même thème tant qu'un autre est disponible ; un journal encore absent de la liste passe devant ; et on tire au
   sort parmi les priorites.CLOSE premiers. S'il n'y en a pas, la place revient aux thèmes choisis. Quand eux sont vides, la liste s'arrête :
   elle ne s'élargit jamais toute seule ;
5. deux articles d'un même journal au plus sur NEXT places qui se suivent, s'il y a de quoi faire autrement.

Ce qui fait gagner des places (_places), PER_POINT par point, arrondi au-dessus :
  - un sujet noté +10, +3, −3 ou −10 : un point. On lit qu'il y a une note, jamais laquelle : +10 et −10 donnent la même liste. 0, « Pas
    d'avis » et « Passer » n'avancent rien ;
  - un sujet soutenu : un point pour un ▲ du jour, la moitié HALF jours plus tard. Les ▲ d'un même sujet s'ajoutent, jusqu'à FULL. Un ▼ sur un
    autre article du sujet se retranche, sans jamais descendre sous zéro : seuls, les ▼ ne changent rien ;
  - une page proche d'un sujet soutenu (clickstream.py) : la moitié de ses points ;
  - un sujet noté et un autre soutenu : un point de plus ;
  - un article partagé après le dernier ▲ donné à son sujet : une place. Un article de moins de FRESH heures, dans un thème : une place.
Un ▲ ou un ▼ retire l'article de cette liste : il est traité. Après un ▲, les autres journaux du même événement partent avec lui ; après un ▼,
l'un d'eux peut prendre sa place. Ni le journal ni le thème n'y perdent rien.
Un sujet sensible (_sensitive) n'avance rien.

Ce que l'appareil de la personne envoie avec la demande, et qui n'est écrit nulle part ici :
  - opened : ses OPENED derniers articles ouverts chez le journal ou résumés par « En bref », si elle a dit oui (_reads). Un article de politique
    ou de santé n'y compte pas. Dans un thème, le même sujet vaut la moitié d'un point. Sans thème, une place sur deux va aux thèmes d'au moins
    LEAN articles ouverts, ou au même sujet. On ne mesure pas le temps passé ;
  - away : les articles « Pas pour moi ». Ils sortent de cette liste avec leur événement. Aucun compte public ne change ;
  - calm : les sujets dont elle veut moins. Ses gestes n'avancent plus leurs articles, qui perdent DROP places.

Quand ASK gestes vont au même thème, qui n'est pas choisi, ou ASK ▼ au même journal sans aucun ▲, l'app pose la question. Rien n'est déduit :
c'est la réponse qui change le réglage.

Les gestes ne choisissent qu'entre des articles du même thème : ni le nombre de places d'un thème, ni les découvertes n'en dépendent.
Rien de ce calcul n'est gardé. Éteindre un réglage suffit pour que ces gestes ne soient plus lus. Ceux des communautés ne le sont jamais.

De quel thème est un article : themes.py. L'IA peut le dire d'après le titre ou le texte de l'article ; elle ne sait rien de la personne, ne choisit
aucun article, et n'est jamais appelée quand on ouvre cette liste.
"""
from __future__ import annotations

import datetime
import hashlib
import itertools
import math
import re
from collections import Counter

from . import clickstream, medias, priorites, themes, topics, une
from .db import ApiError, now

DAYS = 7                # jours de partages dans la liste ; « Remonter plus loin » lève cette limite
LATEST, MOST = 300, 3000        # articles rangés ; et ce qu'on lit au plus pour les trouver, ou quand on remonte plus loin
RATED = 12              # sujets notés qu'on regarde, le dernier d'abord
OPENED, LEAN = 30, 2    # articles ouverts qu'on regarde, le dernier d'abord ; et combien d'un même thème pour qu'il compte
START = 20              # la part de découvertes proposée avec le premier choix de thèmes
HALF, FULL = 4, 2       # un ▲ perd la moitié de ses points en quatre jours ; un sujet n'en a jamais plus de deux
PER_POINT, CLIMB, DROP = 2, 4, 2        # places gagnées par point, places gagnées au plus, places perdues par un sujet dont on veut moins
READ = 0.5              # points d'un sujet déjà ouvert : la moitié d'un ▲
FRESH = 24              # heures
NEXT, PAGE = 10, 30     # deux articles d'un journal sur dix places ; un seul sur trente quand on en veut moins
ASK = 3                 # gestes avant de poser une question
AWAY = 200              # articles « Pas pour moi » et sujets lus au plus dans une demande
SIGNALS = ("arrows", "rated")
QUIET = {"politique", "sante"}          # thèmes que ni un article ouvert, ni une question ne mettent en avant
FIELDS = ("papers", "news_sections", "news_themes", "news_discovery", "news_signals", "news_less")      # ce que le compte garde pour ce fil


# ---------------------------------------------------------------- le réglage

def own(account: dict) -> dict:
    themes = [t for t in account.get("news_themes") or [] if t in priorites.THEMES][:priorites.MOST]
    pct = account.get("news_discovery")
    return {"papers": list(account.get("papers") or []),
            "sections": [s for s in topics.SECTIONS if s in (account.get("news_sections") or [])],
            "themes": themes, "discovery": pct if themes and pct in priorites.DISCOVERY else 0,
            "signals": [s for s in SIGNALS if account.get("news_signals") is True or s in (account.get("news_signals") or ())],
            "less": list(account.get("news_less") or [])}


def view(account: dict) -> dict:
    """Le réglage, et les thèmes choisis pour les cartes à noter, que la personne peut reprendre ici d'un geste. Ensuite, les deux réglages
    vivent chacun de leur côté."""
    pile = account.get("pile") or {}
    kept = [t for t in pile.get("interest_order") or [] if t in priorites.THEMES]
    return dict(own(account), all_themes=list(priorites.THEMES), start=START,
                pile={"themes": kept, "discovery": pile.get("discovery_pct", 0) if kept else 0})


def _refuse():
    raise ApiError(400, "themes", "Choisissez jusqu'à cinq thèmes, et 0, 10, 20 ou 30 % de découvertes.")


def choose(account: dict, asked: dict) -> dict:
    """Change une partie du réglage sans toucher au reste. Rend le compte à jour. Un choix inconnu est refusé, jamais corrigé en silence."""
    kept = dict(account)
    if asked.get("themes") is not None:
        found = asked["themes"]
        if not isinstance(found, list) or len(found) > priorites.MOST or any(not isinstance(t, str) or t not in priorites.THEMES for t in found) \
                or len(set(found)) != len(found):
            _refuse()
        kept["news_themes"] = found
    if asked.get("discovery") is not None:
        if type(asked["discovery"]) is not int or asked["discovery"] not in priorites.DISCOVERY:
            _refuse()
        kept["news_discovery"] = asked["discovery"]
    if asked.get("signals") is not None:
        found = {True: list(SIGNALS), False: []}[asked["signals"]] if type(asked["signals"]) is bool else asked["signals"]
        if not isinstance(found, list) or any(s not in SIGNALS for s in found):
            _refuse()
        kept["news_signals"] = [s for s in SIGNALS if s in found]
    if asked.get("less") is not None:
        found = asked["less"]
        if not isinstance(found, list) or len(found) > 40 or any(not isinstance(p, str) or not medias.listed(p) for p in found):
            _refuse()
        kept["news_less"] = sorted(set(found))
    if kept.get("news_themes"):
        kept.setdefault("news_discovery", START)
    else:
        kept.pop("news_discovery", None)          # sans thème, il n'y a pas de découverte
    return kept


# ---------------------------------------------------------------- les gestes

_TENDER = {"chef_etat", "souverain", "responsable_politique", "militant", "parti", "mesure", "religion", "religieux", "communaute"}      # les rôles de roles.py


def _sensitive(page: dict) -> bool:
    """Politique, santé, religion, orientation : ces sujets n'avancent aucun article. Une personne qui en choisit le thème le voit quand même."""
    return page.get("section") in ("politics", "health") or page.get("category") == "p-spiritual" or bool(_TENDER & set(page.get("roles") or ()))


def _signals(db, account: dict, at, on) -> dict:
    """Ce que disent les gestes allumés. La valeur d'une note sert ici à écarter le 0 et « Pas d'avis » ; elle ne sort pas de la base."""
    noted, pushes = [], {}
    if "rated" in on:
        rows = db.ratings.find({"account": account["_id"], "value": {"$nin": [None, 0]}, "at": {"$lte": at}}, {"_id": 0, "topic": 1})
        noted = [r["topic"] for r in rows.sort([("at", -1), ("topic", 1)]).limit(10 * RATED)]
    if "arrows" in on:
        pushes = {p["item"]: p for p in db.pushes.find({"account": account["_id"], "at": {"$gte": at - datetime.timedelta(days=DAYS), "$lte": at}},
                                                       {"_id": 0, "item": 1, "value": 1, "at": 1})}
    # db.pushes sert aussi aux commentaires et aux textes : on ne garde que les articles de presse encore visibles.
    links = list(db.links.find({"_id": {"$in": list(pushes)}, "hidden": False}, {"topic": 1, "url": 1, "section": 1, "read": 1, "source": 1})) if pushes else []
    pages = themes.pages(db, noted + [x.get("topic") for x in links])
    fine = {qid for qid, page in pages.items() if not _sensitive(page)}
    points, last, liked, papers = Counter(), {}, {}, {}
    for x in links:
        said, qid = pushes[x["_id"]], x.get("topic")
        papers.setdefault(x["source"], []).append(said["value"])
        if qid in fine:
            points[qid] += said["value"] * 0.5 ** ((at - said["at"]).total_seconds() / 86400 / HALF)
        if said["value"] == 1:
            liked[x["_id"]] = [t for t, _ in themes.of(x, pages.get(qid))] if not qid or qid in fine else []
            if qid in fine:
                last[qid] = max(said["at"], last.get(qid, said["at"]))
    return {"rated": set([q for q in noted if q in fine][:RATED]), "backed": {q: min(n, FULL) for q, n in points.items() if n > 0.1}, "last": last, "liked": liked,
            "up": {i for i in pushes if pushes[i]["value"] == 1}, "down": {i for i in pushes if pushes[i]["value"] == -1},
            "tired": sorted(p for p, values in papers.items() if len(values) >= ASK and 1 not in values)}


def _reads(db, ids) -> tuple:
    """(les sujets des articles ouverts, leurs thèmes les plus fréquents, {article: ses thèmes}). ids : ce que l'appareil envoie, le dernier d'abord."""
    ids = _strings(ids, OPENED)
    found = {x["_id"]: x for x in db.links.find({"_id": {"$in": ids}, "hidden": False}, {"url": 1, "topic": 1, "section": 1, "read": 1})} if ids else {}
    pages = themes.pages(db, [x.get("topic") for x in found.values()])
    subjects, count, about = set(), Counter(), {}
    for x in (found[i] for i in dict.fromkeys(ids) if i in found):
        page = pages.get(x.get("topic"))
        about[x["_id"]] = [t for t, _ in themes.of(x, page)]
        if page and _sensitive(page) or QUIET & set(about[x["_id"]]):
            about[x["_id"]] = []
            continue
        count.update(about[x["_id"]])
        if page:
            subjects.add(x["topic"])
    return subjects, [t for t, n in count.most_common() if n >= LEAN], about


def _strings(found, most: int) -> list:
    """Ce qui vient de l'appareil : une liste de textes courts, ou rien."""
    return [i for i in found[:most] if isinstance(i, str) and re.fullmatch(r"\w{1,40}", i)] if isinstance(found, list) else []


def _near(backed: dict, last: dict) -> dict:
    """{page: points} : les pages proches des derniers sujets soutenus. Celles d'un sujet sensible ne servent à rien : aucune carte ne les porte."""
    out = {}
    for qid in sorted(backed, key=lambda q: last[q], reverse=True)[:clickstream.WINDOW]:
        for other, _ in clickstream.GRAPH.get(qid, ()):
            out[other] = max(out.get(other, 0), backed[qid] / 2)
    return out


# ---------------------------------------------------------------- la liste

NOTHING = {"rated": frozenset(), "backed": {}, "last": {}, "near": {}, "calm": frozenset(), "reads": (frozenset(), (), {})}


def _places(card: dict, said: dict, themed: bool) -> tuple:
    """(places gagnées sur l'ordre public, pourquoi). themed : dans la liste d'un thème."""
    why = dict.fromkeys(("rated", "backed", "near", "follow", "read"), False)
    if card["subjects"] & said["calm"]:
        return -DROP, why
    rated, backed = card["subjects"] & said["rated"], card["subjects"] & said["backed"].keys()
    best = max((said["backed"][q] for q in backed), default=0)
    near = max((said["near"].get(q, 0) for q in card["subjects"]), default=0)
    read = themed and card["id"] not in said["reads"][2] and bool(card["subjects"] & said["reads"][0])
    points = bool(rated) + max(best, near) + bool(rated and backed and len(rated | backed) > 1) + READ * read
    follow = any(card["at"] > said["last"][q] for q in backed)
    why.update(rated=bool(rated), backed=bool(backed), near=near > best, follow=follow, read=read)
    return min(CLIMB, math.ceil(PER_POINT * points) + follow + (themed and card["fresh"])), why


def _queue(cards: list, said: dict, themed: bool) -> list:
    """[(article, pourquoi)] : l'ordre public, où chacun avance de ses places et pas d'une de plus. À égalité, celui qui en gagne le plus."""
    gain = [_places(c, said, themed) for c in cards]
    order_ = sorted(range(len(cards)), key=lambda i: (i - gain[i][0], -gain[i][0], i))
    return [(cards[i], dict(gain[i][1], up=max(0, i - place))) for place, i in enumerate(order_)]


def order(cards: list, themes=(), pct: int = 0, said=NOTHING, limit: int = 30, seed: str = "", less=()) -> list:
    """[{"id", "why", "theme", "rated", "backed", "near", "follow", "read", "up"}], sans rien lire dans la base.

    cards : [{"id", "source", "themes", "subjects", "at", "fresh", "as"}], déjà filtrées et dans l'ordre public. "as" : pour un thème, lequel des
    articles de l'événement en parle. why : "start" (sans thème), "reads" (les articles ouverts), "theme" ou "discovery". seed : le tirage au sort
    des découvertes, le même d'une page à l'autre."""
    subjects, lean, opened = said["reads"]
    queues = {t: _queue([c for c in cards if t in c["themes"]], said, True) for t in themes} if themes else {None: _queue(cards, said, False)}
    close = [r for r in queues.get(None, ()) if r[0]["id"] not in opened and not r[0]["subjects"] & said["calm"] and (r[0]["subjects"] & subjects or set(lean) & set(r[0]["themes"]))]
    new = [(c, {}) for c in cards if c["themes"] and not set(themes) & set(c["themes"])]
    weights = dict(zip(themes, priorites.WEIGHTS[len(themes)])) if themes else {}
    given, met, used, sources, out = Counter(), set(), set(), [], []

    def shown(card, theme):
        return card["as"].get(theme) or (card["id"], card["source"])

    def free(rows, theme=None):
        """Ce qui peut prendre cette place, un par un. theme : pour lequel des thèmes ; sans lui, le premier de l'article (une découverte)."""
        once = set(less) & set(sources[-(PAGE - 1):])
        return (r for r in rows if r[0]["id"] not in used and shown(r[0], theme or (r[0]["themes"] or [None])[0])[1] not in once)

    def head(rows, theme=None):
        """Le premier dont le journal n'est pas déjà là deux fois ; à défaut, le premier."""
        lately, back = Counter(sources[-(NEXT - 1):]), None
        for r in free(rows, theme):
            if lately[shown(r[0], theme)[1]] < une.PER_PAPER:
                return r
            back = back or r
        return back

    while len(out) < limit:
        why, theme, row = "start", None, None
        if themes and len(out) % 10 + 1 in priorites.DISCOVERY[pct]:
            lately, pool = Counter(sources[-(NEXT - 1):]), list(free(new))
            pool = [r for r in pool if lately[shown(r[0], r[0]["themes"][0])[1]] < une.PER_PAPER] or pool
            if pool:
                if all(c["themes"][0] in met for c, _ in pool):
                    met.clear()
                pool = [r for r in pool if r[0]["themes"][0] not in met]
                pool = [r for r in pool if shown(r[0], r[0]["themes"][0])[1] not in sources] or pool
                row = min(pool[:priorites.CLOSE], key=lambda r: hashlib.sha256((seed + r[0]["id"]).encode()).digest())
                why, theme = "discovery", row[0]["themes"][0]
                met.add(theme)
        if themes and row is None:
            heads = {t: head(queues[t], t) for t in themes}
            active = [t for t in themes if heads[t]]
            if not active:
                break
            theme = next((t for t in active if not given[t]), None)
            if theme is None:                       # le plus en retard sur sa part
                total, whole = sum(given[t] for t in active) + 1, sum(weights[t] for t in active)
                theme = max(active, key=lambda t: weights[t] * total - given[t] * whole)
            why, row = "theme", heads[theme]
            given[theme] += 1
        if not themes:
            row = head(close) if len(out) % 2 else None
            if row:
                why, theme = "reads", next((t for t in lean if t in row[0]["themes"]), None)
            else:
                row = head(queues[None])
            if row is None:
                break
        card, reason = row
        item, source = shown(card, theme if themes else None)
        out.append(dict({"rated": False, "backed": False, "near": False, "follow": False, "read": False, "up": 0}, **dict(reason, id=item, why=why, theme=theme)))
        if why == "reads":
            out[-1]["read"] = bool(card["subjects"] & subjects)
        used.add(card["id"])
        sources.append(source)
    return out


def moment(asked: str):
    """L'instant de la première page, renvoyé par le navigateur : les pages suivantes se calculent comme si l'heure n'avait pas tourné, et la
    liste ne bouge pas pendant qu'on la lit. Mal fait, ou de plus d'un jour : maintenant."""
    present = now()
    present = present.replace(microsecond=present.microsecond // 1000 * 1000)          # le navigateur le renvoie en millièmes : le même, donc
    if asked.isascii() and asked.isdigit() and len(asked) < 15:
        at = datetime.datetime.fromtimestamp(int(asked) / 1000, datetime.timezone.utc)
        if datetime.timedelta() <= present - at <= datetime.timedelta(days=1):
            return at
    return present


def _lot(db, wanted: dict, only: dict, at, far: bool) -> tuple:
    """(les articles publics dans leur ordre, réunis par événement ; les autres du même événement ; ceux du classement ; s'il en reste de plus anciens).

    Un article que la Une écarte (assez de participants, pas plus de ▲ que de ▼) n'entre pas non plus ici. Les filtres de la personne valent aussi
    pour les découvertes. On lit les derniers partages jusqu'à LATEST articles de ses thèmes, ou la fin de la période : un thème rare n'est pas
    caché par les autres. Ce qu'on lit ne dépend pas de la page demandée : la liste reste la même d'une page à l'autre."""
    picked = [{"source": {"$in": [p for p in wanted["papers"] if medias.listed(p)]}}] if wanted["papers"] else []
    if wanted["sections"]:
        picked.append({"section": {"$in": wanted["sections"]}})
    query = {"$and": [une.listed(db), only] + ([{"$or": picked}] if picked else [])}
    ranked = une.admitted(db, dict(query, at={"$lte": at}), at)
    seen, start = {x["_id"] for x in ranked}, at - datetime.timedelta(days=DAYS)
    rest = dict(query, hidden=False, **{"$expr": {"$not": [une.REFUSED]}})
    latest = db.links.find(dict(rest, at={"$lte": at} if far else {"$lte": at, "$gte": start})).sort([("at", -1), ("_id", -1)]).limit(MOST)
    found, fit = [], 0
    while fit < (MOST if far else LATEST):
        lot = list(itertools.islice(latest, LATEST))
        pages = themes.pages(db, [x.get("topic") for x in lot]) if wanted["themes"] else {}
        fit += sum(1 for x in lot if not wanted["themes"] or {t for t, _ in themes.of(x, pages.get(x.get("topic")))} & set(wanted["themes"]))
        found += lot
        if len(lot) < LATEST:
            break
    items, also = une.gather(ranked + [x for x in found if x["_id"] not in seen])
    before = found[-1]["at"] if len(lot) == LATEST else start
    older = not far and db.links.find_one(dict(rest, at={"$lt": before}, _id={"$nin": list(seen)}), {"_id": 1}) is not None
    return items, also, seen, older


def _questions(wanted: dict, said: dict) -> dict:
    """Les questions que l'app peut poser : un thème où vont les gestes et qui n'est pas choisi, un journal qui ne reçoit que des ▼."""
    count = Counter(t for found in {**said["reads"][2], **said["liked"]}.values() for t in found)
    room = 0 < len(wanted["themes"]) < priorites.MOST
    return {"themes": [t for t, n in count.most_common() if n >= ASK and t not in wanted["themes"] and t not in QUIET] if room else [],
            "papers": [{"id": p, "paper": medias.name(p)} for p in said["tired"] if p not in wanted["less"]]}


def front(db, account: dict, only: dict, page: int, size: int, asked_at: str = "", far: bool = False, sent=None) -> dict:
    """Une page de la liste. `sent` : ce que l'appareil envoie (opened, away, calm). `pick` : pourquoi l'article est là, pour cette personne
    seulement. `older` : il y a des articles plus anciens. `zero` : les thèmes choisis qui n'ont aucun article. `ask` : _questions."""
    wanted, at, sent = own(account), moment(asked_at), sent if isinstance(sent, dict) else {}
    items, also, ranked, older = _lot(db, wanted, only, at, far)
    said = _signals(db, account, at, wanted["signals"])
    said.update(reads=_reads(db, sent.get("opened")), calm=set(_strings(sent.get("calm"), AWAY)))
    said["backed"] = {q: n for q, n in said["backed"].items() if q not in said["calm"]}
    said["near"] = _near(said["backed"], said["last"])
    done = said["up"] | set(_strings(sent.get("away"), AWAY))
    pages = themes.pages(db, [y.get("topic") for x in items for y in [x] + also.get(x["_id"], [])])
    cards, by_id, known, group = [], {}, {}, {}
    for x in items:
        same = [x] + also.get(x["_id"], [])
        if done & {y["_id"] for y in same}:
            continue
        same = [y for y in same if y["_id"] not in said["down"]]
        if not same:
            continue
        x, found = same[0], [themes.of(y, pages.get(y.get("topic"))) for y in same]
        subjects = {y["topic"] for y in same if y.get("topic") in pages and not _sensitive(pages[y["topic"]])}
        cards.append({"id": x["_id"], "source": x["source"], "themes": list(dict.fromkeys(t for pairs in found for t, _ in pairs)), "subjects": subjects, "at": x["at"],
                      "fresh": at - x["at"] < datetime.timedelta(hours=FRESH), "as": {t: (y["_id"], y["source"]) for y, pairs in reversed(list(zip(same, found))) for t, _ in pairs}})
        for y, pairs in zip(same, found):
            by_id[y["_id"]], known[y["_id"]], group[y["_id"]] = y, dict(pairs), same
    start = page * size
    rows = order(cards, wanted["themes"], wanted["discovery"], said, start + size + 1, str(int(round(at.timestamp() * 1000))), wanted["less"])[start:]
    more = {}
    for row in rows[:size]:
        x = by_id[row["id"]]
        pick = {k: v for k, v in row.items() if k != "id"}
        pick["how"] = known[x["_id"]].get(row["theme"], "")
        # Le sujet dont la personne peut demander moins : jamais un sujet sensible.
        pick["about"] = x["topic"] if x.get("topic") in pages and not _sensitive(pages[x["topic"]]) else None
        if row["why"] == "start":           # sans thème : ce que la personne a choisi, ou le classement public, ou l'heure
            pick["how"] = "paper" if x["source"] in wanted["papers"] else "chosen" if x.get("section") in wanted["sections"] else \
                "ranked" if x["_id"] in ranked else "latest"
        more[x["_id"]] = {"pick": pick, "also": [{"id": o["_id"], "source": o["source"], "paper": medias.name(o["source"])} for o in group[x["_id"]] if o is not x][:une.ALSO]}
    there = {t for c in cards for t in c["themes"]}
    return {"items": [by_id[r["id"]] for r in rows], "more": more,
            "out": dict(view(account), older=older, zero=[t for t in wanted["themes"] if t not in there], ask=_questions(wanted, said), at=int(round(at.timestamp() * 1000)))}
