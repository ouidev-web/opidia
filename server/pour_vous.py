"""« Pour vous » : le fil de presse d'une personne, à côté de la Une.

La Une est la même pour tout le monde (une.py) et rien de ce qui suit ne la change. Ici, la personne règle elle-même :
  - ses journaux et ses catégories : rien d'autre n'entre. Sans choix, tous les médias de la liste entrent ;
  - jusqu'à cinq thèmes, dans son ordre ;
  - la part de découvertes : 0, 1, 2 ou 3 articles sur dix, hors de ses thèmes ;
  - l'usage de ses gestes (signals) : les sujets qu'elle a notés et ses ▲▼ sur les articles. Éteint tant qu'elle ne l'a pas allumé.

Le calcul, dans l'ordre :
1. les articles du classement public, au même score que la Une, puis les autres articles partagés depuis DAYS jours, du plus récent au
   plus ancien (_lot). Les articles d'un même événement sont réunis (une.gather) ;
2. sans thème, c'est cet ordre qui s'affiche. Avec des thèmes, chacun donne un article dans l'ordre choisi, puis la place va au thème le plus
   en retard sur sa part (priorites.WEIGHTS) ; à égalité, au premier de la liste ;
3. les découvertes ont leurs places dans chaque dizaine (priorites.DISCOVERY). Une découverte a un thème connu, et aucun n'est choisi. S'il
   n'y en a pas, la place revient aux thèmes choisis. Quand eux sont vides, la liste s'arrête : elle ne s'élargit jamais toute seule ;
4. deux articles d'un même journal au plus parmi les cinq premiers, s'il y a de quoi faire autrement.

Les gestes, quand la personne les a allumés :
  - un sujet noté +10, +3, −3 ou −10 avance d'un point les articles reliés à ce sujet. On lit qu'il y a une note, jamais laquelle : +10 et −10
    donnent la même liste. 0, « Pas d'avis » et « Passer » n'avancent rien ;
  - un ▲ sur un article avance d'un point les autres articles du même sujet ;
  - un ▲ ou un ▼ retire l'article de cette liste : il est traité. Ni son journal ni son thème n'y perdent rien ;
  - un sujet sensible (_sensitive) n'avance rien.
Ils ne choisissent qu'entre des articles du même thème : ni le nombre de places d'un thème, ni les découvertes n'en dépendent.
Rien de ce calcul n'est gardé. Éteindre le réglage suffit pour que ces gestes ne soient plus lus. Ceux des communautés ne le sont jamais.

De quel thème est un article (themes_of) : celui de la page reliée, s'il y en a une ; sinon la rubrique que le journal écrit dans l'adresse
(/football/, /cinema/) ; sinon sa catégorie, quand elle ne peut désigner qu'un thème. Dans le doute, aucun : l'article reste à la Une
et dans « Derniers arrivés ». Aucune IA n'intervient.
"""
from __future__ import annotations

import datetime
from collections import Counter
from urllib.parse import urlsplit

from . import medias, press, priorites, topics, une
from .db import ApiError, now

DAYS = 7                # jours de partages dans la liste ; « Remonter plus loin » lève cette limite
LATEST = 300            # articles rangés en une fois
RATED = 12              # sujets notés qu'on regarde, le dernier d'abord
START = 20              # la part de découvertes proposée avec le premier choix de thèmes
FIELDS = ("papers", "news_sections", "news_themes", "news_discovery", "news_signals")       # ce que le compte garde pour ce fil

# La rubrique écrite par le journal dans l'adresse. « sport » et « culture » seuls ne disent pas lequel : ils n'y sont pas.
_RUBRICS = {
    "foot": "football foot soccer ligue-1 ligue1 mercato",
    "cinema": "cinema film films movies",
    "ia": "ia intelligence-artificielle artificial-intelligence ai-artificial-intelligence artificialintelligenceai",
    "societe": "societe society",
    "musique": "musique musiques music",
    "medias": "medias media",
    "voyage": "voyage voyages travel tourisme",
    "economie": "economie economy eco business entreprise entreprises emploi travail bourse finance finances marches markets argent money immobilier conso",
    "politique": "politique politics elections presidentielle",
    "series": "series",
    "sport": "rugby tennis basket cyclisme athletisme formule-1 formule1 f1 handball natation ski voile judo golf",
    "cuisine": "cuisine gastronomie food recettes",
    "livres": "livres books bd bandes-dessinees",
    "tech": "tech technology technologie technologies high-tech pixels numerique",
    "nature": "environnement environment planete climat climate climate-crisis climate-environment ecologie nature animaux biodiversite energie",
    "sciences": "science sciences espace space",
    "jeux": "jeux-video jeux-videos gaming games",
    "sante": "sante health medecine",
    "histoire": "histoire history",
    "education": "education ecole campus etudiant etudiants enseignement",
    "arts": "arts art theatre danse exposition expositions spectacles",
}
_THEME_OF = {word: theme for theme, words in _RUBRICS.items() for word in words.split()}
_BY_SECTION = {"economy": "economie", "environment": "nature", "health": "sante", "places": "voyage"}


# ---------------------------------------------------------------- le réglage

def own(account: dict) -> dict:
    themes = [t for t in account.get("news_themes") or [] if t in priorites.THEMES][:priorites.MOST]
    pct = account.get("news_discovery")
    return {"papers": list(account.get("papers") or []),
            "sections": [s for s in topics.SECTIONS if s in (account.get("news_sections") or [])],
            "themes": themes, "discovery": pct if themes and pct in priorites.DISCOVERY else 0,
            "signals": account.get("news_signals") is True}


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
        if type(asked["signals"]) is not bool:
            _refuse()
        kept["news_signals"] = asked["signals"]
    if kept.get("news_themes"):
        kept.setdefault("news_discovery", START)
    else:
        kept.pop("news_discovery", None)          # sans thème, il n'y a pas de découverte
    return kept


# ---------------------------------------------------------------- les thèmes et les sujets d'un article

def _rubric(word: str) -> list:
    """Une rubrique double, « tech-medias », compte si chacun de ses mots est connu : « espace-abonnes » n'est pas l'espace."""
    parts = [word] if word in _THEME_OF else word.split("-")
    return [_THEME_OF[p] for p in parts] if all(p in _THEME_OF for p in parts) else []


def themes_of(link: dict, page) -> tuple:
    """Deux thèmes au plus, et d'où on le sait : (["economie"], "topic", "press" ou "section"). page : la page reliée à l'article, ou None."""
    found = priorites.themes_of(page) if page else {}
    if found:
        return sorted(found, key=lambda t: found[t])[:2], "topic"
    parts = urlsplit(link["url"].lower())
    words = [(parts.hostname or "").split(".")[0]] + parts.path.split("/")[1:-1]
    found = list(dict.fromkeys(t for w in words for t in _rubric(w)))
    if found:
        return found[:2], "press"
    section = link.get("section")
    if section in _BY_SECTION:
        return [_BY_SECTION[section]], "section"
    # « Politique » réunit aussi les pages « monde » des journaux : on ne garde que la catégorie choisie par la personne qui partage.
    return (["politique"], "section") if section == "politics" and not page and not press.guess_section(link["url"]) else ([], "")


_TENDER = {"chef_etat", "souverain", "responsable_politique", "militant", "parti", "mesure", "religion", "religieux", "communaute"}      # les rôles de roles.py


def _sensitive(page: dict) -> bool:
    """Politique, santé, religion, orientation : ces sujets n'avancent aucun article. Une personne qui en choisit le thème le voit quand même."""
    return page.get("section") in ("politics", "health") or page.get("category") == "p-spiritual" or bool(_TENDER & set(page.get("roles") or ()))


_PAGE = {"roles": 1, "section": 1, "category": 1}


def _pages(db, ids) -> dict:
    ids = [i for i in set(ids) if i]
    return {t["_id"]: t for t in db.topics.find({"_id": {"$in": ids}, "closed": None}, _PAGE)} if ids else {}


def _signals(db, account: dict, at) -> tuple:
    """(les derniers sujets notés, les sujets des articles soutenus, les articles déjà traités). La valeur d'une note sert ici à écarter le 0 et
    « Pas d'avis » ; elle ne sort pas de la base."""
    rows = db.ratings.find({"account": account["_id"], "value": {"$nin": [None, 0]}, "at": {"$lte": at}}, {"_id": 0, "topic": 1}) \
        .sort([("at", -1), ("topic", 1)]).limit(10 * RATED)
    noted = [r["topic"] for r in rows]
    pushes = {p["item"]: p["value"] for p in db.pushes.find(
        {"account": account["_id"], "at": {"$gte": at - datetime.timedelta(days=DAYS), "$lte": at}}, {"_id": 0, "item": 1, "value": 1})}
    # db.pushes sert aussi aux commentaires et aux textes : on ne garde que les articles de presse encore visibles.
    links = {x["_id"]: x.get("topic") for x in db.links.find({"_id": {"$in": list(pushes)}, "hidden": False}, {"topic": 1})} if pushes else {}
    pages = _pages(db, noted + list(links.values()))
    fine = {qid for qid, page in pages.items() if not _sensitive(page)}
    return set([q for q in noted if q in fine][:RATED]), {q for i, q in links.items() if pushes[i] == 1 and q in fine}, set(links)


# ---------------------------------------------------------------- la liste

def order(cards: list, themes=(), pct: int = 0, rated=frozenset(), backed=frozenset(), limit: int = 30) -> list:
    """[{"id", "why", "theme", "rated", "backed"}], sans rien lire dans la base. cards : [{"id", "source", "themes", "subjects"}], déjà filtrées
    et dans l'ordre public. why : "start" (sans thème), "theme" ou "discovery"."""
    left = []
    for c in cards:
        noted, liked = c["subjects"] & rated, c["subjects"] & backed
        # Deux sujets différents, l'un noté et l'autre soutenu : un point de plus que la somme.
        left.append((c, bool(noted), bool(liked), bool(noted) + bool(liked) + bool(noted and liked and len(noted | liked) > 1)))
    weights = dict(zip(themes, priorites.WEIGHTS[len(themes)])) if themes else {}
    given, papers, out = Counter(), Counter(), []
    while left and len(out) < limit:
        why, theme, pool = "start", None, left
        if themes:
            pool = [r for r in left if r[0]["themes"] and not weights.keys() & set(r[0]["themes"])] if len(out) % 10 + 1 in priorites.DISCOVERY[pct] else []
            why = "discovery"
            if not pool:
                there = {t for r in left for t in r[0]["themes"]}
                active = [t for t in themes if t in there]
                if not active:
                    break
                theme = next((t for t in active if not given[t]), None)
                if theme is None:                       # le plus en retard sur sa part
                    total, whole = sum(given[t] for t in active) + 1, sum(weights[t] for t in active)
                    theme = max(active, key=lambda t: weights[t] * total - given[t] * whole)
                why, pool = "theme", [r for r in left if theme in r[0]["themes"]]
                given[theme] += 1
        if len(out) < une.FIRST:
            pool = [r for r in pool if papers[r[0]["source"]] < une.PER_PAPER] or pool
        card, noted, liked, _ = pool[0] if why == "discovery" else max(pool, key=lambda r: r[3])       # à égalité, l'ordre public
        out.append({"id": card["id"], "why": why, "theme": theme or (card["themes"][0] if why == "discovery" else None),
                    "rated": why != "discovery" and noted, "backed": why != "discovery" and liked})
        papers[card["source"]] += 1
        left = [r for r in left if r[0] is not card]
    return out


def moment(asked: str):
    """L'instant de la première page, renvoyé par le navigateur : les pages suivantes se calculent comme si l'heure n'avait pas tourné, et la
    liste ne bouge pas pendant qu'on la lit. Mal fait, ou de plus d'un jour : maintenant."""
    present = now()
    if asked.isascii() and asked.isdigit() and len(asked) < 15:
        at = datetime.datetime.fromtimestamp(int(asked) / 1000, datetime.timezone.utc)
        if datetime.timedelta() <= present - at <= datetime.timedelta(days=1):
            return at
    return present


def _lot(db, wanted: dict, only: dict, at, far: bool) -> tuple:
    """Les articles publics dans leur ordre, réunis par événement, et s'il y en a de plus anciens. Un article que la Une écarte (assez de
    participants, pas plus de ▲ que de ▼) n'entre pas non plus ici. Les filtres de la personne valent aussi pour les découvertes."""
    picked = [{"source": {"$in": [p for p in wanted["papers"] if medias.listed(p)]}}] if wanted["papers"] else []
    if wanted["sections"]:
        picked.append({"section": {"$in": wanted["sections"]}})
    query = {"$and": [une.listed(db), only] + ([{"$or": picked}] if picked else [])}
    ranked = une.admitted(db, dict(query, at={"$lte": at}), at)
    seen, start = {x["_id"] for x in ranked}, at - datetime.timedelta(days=DAYS)
    rest = dict(query, hidden=False, **{"$expr": {"$not": [une.REFUSED]}})
    latest = db.links.find(dict(rest, at={"$lte": at} if far else {"$lte": at, "$gte": start})).sort("at", -1).limit(LATEST)
    items, also = une.gather(ranked + [x for x in latest if x["_id"] not in seen])
    older = not far and db.links.find_one(dict(rest, at={"$lt": start}, _id={"$nin": list(seen)}), {"_id": 1}) is not None
    return items, also, seen, older


def front(db, account: dict, only: dict, page: int, size: int, asked_at: str = "", far: bool = False) -> dict:
    """Une page de la liste. `pick` : pourquoi l'article est là, pour cette personne seulement. `older` : il y a des articles plus anciens. `zero` : les
    thèmes choisis qui n'ont aucun article."""
    wanted, at = own(account), moment(asked_at)
    items, also, ranked, older = _lot(db, wanted, only, at, far)
    rated, backed, done = _signals(db, account, at) if wanted["signals"] else (frozenset(), frozenset(), frozenset())
    pages = _pages(db, [y.get("topic") for x in items for y in [x] + also.get(x["_id"], [])])
    cards, by_id, known = [], {}, {}
    for x in items:
        same = [x] + also.get(x["_id"], [])
        if done & {y["_id"] for y in same}:
            continue
        found = [themes_of(y, pages.get(y.get("topic"))) for y in same]
        subjects = {y["topic"] for y in same if y.get("topic") in pages and not _sensitive(pages[y["topic"]])}
        cards.append({"id": x["_id"], "source": x["source"], "themes": list(dict.fromkeys(t for ts, _ in found for t in ts)), "subjects": subjects})
        by_id[x["_id"]], known[x["_id"]] = x, {t: how for ts, how in reversed(found) for t in ts}
    start = page * size
    rows = order(cards, wanted["themes"], wanted["discovery"], rated, backed, start + size + 1)[start:]
    more = {}
    for row in rows[:size]:
        x = by_id[row["id"]]
        pick = {k: row[k] for k in ("why", "theme", "rated", "backed")}
        pick["how"] = known[x["_id"]].get(row["theme"], "")
        if row["why"] == "start":           # sans thème : ce que la personne a choisi, ou le classement public, ou l'heure
            pick["how"] = "paper" if x["source"] in wanted["papers"] else "chosen" if x.get("section") in wanted["sections"] else \
                "ranked" if x["_id"] in ranked else "latest"
        more[x["_id"]] = {"pick": pick, "also": [{"id": o["_id"], "source": o["source"]} for o in also.get(x["_id"], [])[:une.ALSO]]}
    there = {t for c in cards for t in c["themes"]}
    return {"items": [by_id[r["id"]] for r in rows], "more": more,
            "out": dict(view(account), older=older, zero=[t for t in wanted["themes"] if t not in there], at=int(at.timestamp() * 1000))}
