"""La pile de cartes à noter : quelles pages on propose, et dans quel ordre.

Chacun la règle lui-même, depuis l'écran « Noter » ou dans « Autre », puis « Réglages » : c'est le même réglage. On choisit :
  - ses catégories (aucune choisie : toutes), et dedans des rôles ou des rubriques (« Commentateurs », « Films ») ;
  - pour les personnalités : un pays, et en vie, disparues ou les deux ;
  - l'ordre des cartes : Suggestions, Les plus notées, Bientôt un résultat, Les plus connues, Au hasard ;
  - « Mes centres d'intérêt » : de un à cinq thèmes, dans son ordre, et la part de cartes venues d'autres thèmes.

Le pays de départ. Tant que la personne n'a rien choisi, on lui propose d'abord les personnalités du pays dont elle a déclaré
la nationalité. L'écran le montre, et elle en change d'un geste. « Tous les pays » est un choix, gardé comme tel. Ce réglage ne
change ni sa nationalité, ni les résultats, ni qui les donne.

L'ordre de départ, « Suggestions », quatre cartes à la fois : une page proche de celles que la personne a notées (clickstream.py),
deux parmi celles qui ont reçu le plus de notes, et une à qui il manque peu de notes pour montrer un résultat. On compte les notes, on ne regarde jamais ce qu'elles disent : une personnalité très mal
notée passe comme une autre, et l'ordre des cartes n'apprend rien sur l'avis général. L'âge, le sexe et la ville n'y jouent aucun
rôle. Chaque carte dit pourquoi elle est là.

Avec des centres d'intérêt, les Suggestions suivent les thèmes choisis (priorites.py). L'écran « Noter » ajoute une vue, « Pour vous »,
qui réunit personnalités et sujets. Une catégorie ou un rôle choisi dans les filtres passe avant les thèmes, et l'écran le dit.

Passer une carte n'est pas un avis. Le navigateur se souvient des cartes passées et les envoie avec sa demande ; le serveur les
écarte de sa réponse et n'en garde rien.

L'équipe choisit la liste de départ et son ordre (seed.json, tools/pile_*.txt). Un pays peut avoir la sienne (tools/pile_pays_ma.txt
pour le Maroc) : dans les cartes de ce pays, elle passe devant, dans son ordre. La recherche ouvre toutes les autres pages de
Wikipédia.
"""
from __future__ import annotations

import hashlib
import re
import secrets
from collections import deque

from . import clickstream, priorites, roles, topics
from .countries import COUNTRIES
from .db import ApiError, now

DECK = 20               # cartes envoyées en une fois
AHEAD = 3               # cartes montrées pendant qu'on choisit ses centres d'intérêt
REACH = 60              # « les plus connues » : mélangées par tranches de 60, dans l'ordre de leur rang
HOME = 10 ** 6          # assez pour passer devant tous les rangs de seed.json
SPREAD = 12             # la sélection de départ : tirée et variée par tranches de 12, donc à rang comparable
# Jamais proposées dans les cartes, même au hasard et même si quelqu'un a ouvert leur page. Ce ne sont pas des pages fermées
# (categories.py) : on les trouve par la recherche, on les note et on les commente comme les autres.
NEVER = ("Q130240908", "Q2313220", "Q112175271",
         "Q2847186", "Q3079785", "Q16195662", "Q117824774", "Q2821147")
SKIP_MAX = 500          # cartes passées qu'on accepte d'écarter en une demande ; au-delà, la pile se lit par lots (deck, scan)
BOTH = "both"           # personnalités et sujets réunis : l'aperçu de « Mes centres d'intérêt »
ALL = "all"             # « Tous les pays », choisi par la personne. Rien (""), c'est qu'elle n'a pas encore choisi

# suggest : trois pages parmi les plus notées, puis une à qui il manque peu de notes pour un résultat ; la première des trois laisse sa
#           place à une page proche de celles qu'on a notées, quand il y en a une (clickstream.promote).
# most    : les plus notées, du début à la fin.
# mix     : une, deux ou trois des règles ci-dessous.
ORDERS = ("suggest", "most", "mix")
# known : ce qui a fait parler en 2026 (presse, web, Wikipédia), puis les autres pages les plus lues de Wikipédia ; les pays, en dernier. Leur
#         rang est dans seed.json (tools/pile_premiers.txt et tools/pile_sujets.txt, puis tools/pile_topics.py).
# near  : les pages à qui il manque quelques notes pour montrer un premier résultat.
# any   : n'importe quelle page, même peu connue.
RULES = ("known", "near", "any")
# Sur 10 cartes, combien pour chaque règle, selon celles qu'on a choisies.
SHARES = {
    ("known", "near", "any"): (6, 3, 1),
    ("known", "near"): (7, 3),
    ("known", "any"): (8, 2),
    ("near", "any"): (7, 3),
    ("known",): (10,), ("near",): (10,), ("any",): (10,),
}


# ---------------------------------------------------------------- le réglage

def _own(account: dict) -> dict:
    """Le réglage de la personne, complet. Un réglage d'avant l'ordre « Suggestions » ne dit pas son ordre : une combinaison de
    règles choisie alors est gardée ; les trois règles ensemble étaient le point de départ, pas un choix."""
    kept = account.get("pile") or {}
    rules = tuple(r for r in RULES if r in (kept.get("rules") or RULES)) or RULES
    order = kept.get("order") if kept.get("order") in ORDERS else "mix" if len(rules) < len(RULES) else "suggest"
    life, country = kept.get("life"), kept.get("country")
    interests = [t for t in kept.get("interest_order") or [] if t in priorites.THEMES]
    return {"groups": kept.get("groups") or [], "roles": [r for r in kept.get("roles") or [] if r in roles.CATEGORY],
            "order": order, "rules": rules, "life": life if life in topics.LIVES else "",
            "country": country if country in COUNTRIES + (ALL,) else "", "interest_order": interests,
            "discovery_pct": kept.get("discovery_pct", 0) if interests else 0}


def land(db, account: dict) -> tuple:
    """(pays, d'où il vient) : le pays dont on montre les personnalités d'abord ; "" : tous.

    choice : la personne l'a choisi, « Tous les pays » compris ; profile : c'est sa nationalité, tant qu'elle n'a rien choisi ;
    ask : on ne connaît pas sa nationalité, l'écran lui demande ; empty : aucune personnalité de son pays pour l'instant."""
    chosen, home = _own(account)["country"], account.get("country")
    if chosen:
        return "" if chosen == ALL else chosen, "choice"
    if home not in COUNTRIES:
        return "", "ask"
    if db.topics.find_one(topics.narrow("people", country=home, offered=True), {"_id": 1}):
        return home, "profile"
    return "", "empty"


def countries_there(db) -> list:
    """Les pays qu'on peut choisir : ceux d'au moins une personnalité, les plus fournis d'abord."""
    return _tally(db.topics.aggregate([{"$match": topics.narrow("people")}] + _BY_COUNTRY))


# Les pays d'une page : ceux que dit Wikipédia, et ceux où une liste la propose.
_BY_COUNTRY = [{"$project": {"lands": {"$setUnion": [{"$ifNull": ["$countries", []]}, {"$map": {
    "input": {"$objectToArray": {"$ifNull": ["$home", {}]}}, "in": "$$this.k"}}]}}},
    {"$unwind": "$lands"}, {"$group": {"_id": "$lands", "n": {"$sum": 1}}}]


def _tally(found) -> list:
    return [{"id": c["_id"], "n": c["n"]} for c in sorted(found, key=lambda c: (-c["n"], c["_id"])) if c["_id"] in COUNTRIES]


def view(db, account: dict) -> dict:
    own = _own(account)
    country, origin = land(db, account)
    return {"groups": own["groups"], "roles": own["roles"], "order": own["order"], "rules": list(own["rules"]),
            "shares": dict(zip(own["rules"], SHARES[own["rules"]])), "life": own["life"],
            "country": country, "from": origin, "countries": countries_there(db),
            "interest_order": own["interest_order"], "discovery_pct": own["discovery_pct"], "themes": list(priorites.THEMES),
            "known": {kind: list(ids) for kind, ids in topics.GROUPS.items()}, "all_rules": list(RULES)}


def _asked(value: dict, before: dict) -> dict:
    """Un réglage envoyé par le navigateur, vérifié. Un choix inconnu est refusé : il ne doit jamais élargir la sélection en silence.
    before : le réglage déjà gardé. Une page ouverte depuis une version plus ancienne n'envoie ni l'ordre, ni les rôles, ni les centres
    d'intérêt : ils restent. Une liste de centres d'intérêt vide, elle, les retire."""
    def refuse():
        raise ApiError(400, "pile", "Choisissez dans les listes, et au moins une règle.")
    groups, rules = value.get("groups"), value.get("rules", list(RULES))
    life, country, wanted = value.get("life") or "", value.get("country") or "", value.get("roles", before["roles"])
    interests, discovery = (value.get(k, before[k]) for k in ("interest_order", "discovery_pct"))
    every = [g for ids in topics.GROUPS.values() for g in ids]
    if not isinstance(groups, list) or not isinstance(rules, list) or not isinstance(wanted, list) or not rules \
            or any(g not in every for g in groups) or any(r not in RULES for r in rules) \
            or any(not isinstance(r, str) or r not in roles.CATEGORY for r in wanted) \
            or life not in ("",) + tuple(topics.LIVES) or country not in ("", ALL) + COUNTRIES \
            or not isinstance(interests, list) or len(interests) > priorites.MOST \
            or any(not isinstance(t, str) or t not in priorites.THEMES for t in interests) or len(set(interests)) != len(interests) \
            or type(discovery) is not int or discovery not in priorites.DISCOVERY:
        refuse()
    rules = [r for r in RULES if r in rules]
    if "order" in value:
        order = value["order"]
        if order not in ORDERS:
            refuse()
    else:           # une page de l'ancienne version : « Tous les pays » y était une ligne vide, toujours choisie par la personne
        order = before["order"] if tuple(rules) == before["rules"] else "mix" if len(rules) < len(RULES) else "suggest"
        country = country or ALL
    kept = []
    for ids in topics.GROUPS.values():          # toutes les catégories d'une famille : c'est comme aucune
        mine = [g for g in ids if g in groups]
        kept += mine if len(mine) < len(ids) else []
    fine = []                                   # un rôle qui n'est dans aucune des catégories choisies n'a plus de sens : il part
    for kind, ids in topics.GROUPS.items():
        mine = [g for g in ids if g in kept] or ids
        there = [r for g in mine for r in topics.finer(kind, g)]
        fine += [r for r in there if r in wanted]
    return {"groups": kept, "roles": fine, "order": order, "rules": rules, "life": life, "country": country,
            "interest_order": interests, "discovery_pct": discovery if interests else 0}


def choose(db, account: dict, value: dict) -> dict:
    pile = _asked(value, _own(account))
    start = pile == {"groups": [], "roles": [], "order": "suggest", "rules": list(RULES), "life": "", "country": "",
                     "interest_order": [], "discovery_pct": 0}
    db.accounts.update_one({"_id": account["_id"]}, {"$unset": {"pile": ""}} if start else {"$set": {"pile": pile}})
    kept = {k: v for k, v in account.items() if k != "pile"}
    return view(db, kept if start else dict(kept, pile=pile))


def _qids(found) -> list:
    return [q for q in (found if isinstance(found, list) else [])
            if isinstance(q, str) and re.fullmatch(r"Q[1-9][0-9]{0,11}", q)][:SKIP_MAX]


def _rated(db, account: dict) -> list:
    return [r["topic"] for r in db.ratings.find({"account": account["_id"]}, {"topic": 1})]


def ahead(db, account: dict, value: dict, lang: str) -> dict:
    """« Mes centres d'intérêt », avant d'enregistrer : combien de cartes il reste dans chaque thème, avec ce pays et ce statut, et les
    premières cartes que donnerait ce choix. Ce sont celles qui viendront : le même calcul, sur les mêmes pages. Rien n'est gardé."""
    want = _asked(value, _own(account))
    country, out = _effective(db, account, want["country"]), set(_rated(db, account)) | set(_qids(value.get("skip")))
    found = [t for t in _there(db, BOTH, (), (), want["life"], country) if t["_id"] not in out]
    there = [priorites.themes_of(t) for t in found]
    cards = priorites.propose(found, want["interest_order"], 0, 0, AHEAD, near=_near(_noted(db, account))) if want["interest_order"] else []
    return {"kind": BOTH, "country": country, "themes": {theme: sum(theme in t for t in there) for theme in priorites.THEMES},
            "cards": _cards(db, [dict(c, state=None) for c in cards], lang)}


def _noted(db, account: dict) -> list:
    return clickstream.recent(db, account["_id"], NEVER)


def _near(noted: list):
    """Pour priorites.propose : parmi des pages, celles proches des dernières qu'on a notées."""
    return (lambda among: clickstream.near(noted, among)) if noted else None


def counts(db, account: dict, value: dict) -> dict:
    """Ce que donnerait un réglage avant de l'enregistrer : combien de cartes en tout, et derrière chaque choix encore possible.
    Chaque liste est comptée avec les autres filtres déjà posés. Les cartes déjà notées, passées, fermées ou jamais proposées
    ne comptent pas. Rien n'est gardé."""
    kind = _kind(value.get("kind"))
    want = _asked(value, _own(account))
    country = _effective(db, account, want["country"]) if kind == "people" else ""
    groups, fine, life = [g for g in want["groups"] if g in topics.GROUPS[kind]], _fine(kind, want["roles"]), want["life"]
    there = [r for g in groups or topics.GROUPS[kind] for r in topics.finer(kind, g)]
    out = _rated(db, account) + _qids(value.get("skip")) + list(NEVER)

    def part(groups=(), found=(), life="", country=""):
        return {"$match": topics.narrow(kind, groups, found, life, country, offered=True)}
    total = {"$count": "n"}
    pipes = {"n": [part(groups, fine, life, country), total],
             "groups": [part((), (), life, country), {"$group": {"_id": "$category" if kind == "people" else "$section", "n": {"$sum": 1}}}],
             "roles": [part((), there, life, country), {"$unwind": "$roles"}, {"$group": {"_id": "$roles", "n": {"$sum": 1}}}]}
    if kind == "people":
        pipes["countries"] = [part(groups, fine, life)] + _BY_COUNTRY
        pipes["everywhere"] = [part(groups, fine, life), total]
        for state in ("",) + tuple(topics.LIVES):
            pipes["life_" + state] = [part(groups, fine, state, country), total]
    found = next(db.topics.aggregate([{"$match": dict(topics.scope(kind), _id={"$nin": out})}, {"$facet": pipes}]))

    def one(name):
        return found[name][0]["n"] if found.get(name) else 0
    by_group, by_role = ({r["_id"]: r["n"] for r in found[name]} for name in ("groups", "roles"))
    return {"kind": kind, "n": one("n"), "country": country, "roles_kept": fine,
            "groups": [{"id": g, "n": by_group.get(g, 0)} for g in topics.GROUPS[kind] if by_group.get(g) or g in groups],
            "roles": [{"id": r, "n": by_role.get(r, 0)} for r in there if by_role.get(r) or r in fine],
            "countries": _tally(found.get("countries") or []), "everywhere": one("everywhere"),
            "life": {state: one("life_" + state) for state in ("",) + tuple(topics.LIVES)} if kind == "people" else {}}


def _kind(kind) -> str:
    if kind not in topics.KINDS:
        raise ApiError(400, "pile", "Personnalités ou sujets.")
    return kind


def _fine(kind: str, found) -> list:
    every = [r for g in topics.GROUPS[kind] for r in topics.finer(kind, g)]
    return [r for r in found if r in every]


def _effective(db, account: dict, country: str) -> str:
    """Le pays qui trie vraiment les cartes, pour ce choix."""
    return "" if country == ALL else country or land(db, dict(account, pile={}))[0]


# ------------------------------------------------------------------ l'ordre

def _n(page: dict) -> int:
    """Le nombre de notes. Une page sans statistique vaut zéro."""
    return (page.get("stats") or {}).get("n") or 0


def _rank(page: dict) -> tuple:
    """À égalité : le rang de départ, puis l'identifiant. Une page venue de la recherche n'a pas de rang : après les autres."""
    seed = page.get("seed")
    return (seed is None, seed or 0, int(page["_id"][1:]))


def _draw(found: list, rule: str, salt: str) -> list:
    """Les pages qu'une règle propose, dans l'ordre où elle les propose. Le hasard est tiré une fois par jour et par compte :
    l'ordre ne bouge pas pendant la visite."""
    def chance(page):
        return hashlib.blake2b((salt + rule + page["_id"]).encode(), digest_size=8).digest()

    def by_slices(listed, size):
        return [t for i in range(0, len(listed), size) for t in sorted(listed[i:i + size], key=chance)]
    if rule == "known":
        return by_slices(sorted((t for t in found if t.get("seed") is not None), key=_rank), REACH)
    if rule == "start":         # les pages sans aucune note, de rang voisin : personne ne passe en premier pour tout le monde
        return by_slices(sorted((t for t in found if not _n(t)), key=_rank), SPREAD)
    if rule == "near":          # celles à qui il manque le moins de notes d'abord ; à égalité, au hasard
        return sorted((t for t in found if 0 < _n(t) < topics.MIN_NOTES), key=lambda t: (-_n(t), chance(t)))
    return sorted(found, key=chance)


def _mix(found: list, rules: tuple, salt: str) -> list:
    """[(page, règle)] : les règles choisies, chacune selon sa part, bien réparties. Une règle qui n'a plus rien laisse sa place aux
    autres choisies. Quand elles n'ont plus rien, la pile s'arrête là : c'est à la personne de changer d'ordre."""
    parts, piles = dict(zip(rules, SHARES[rules])), {rule: deque(_draw(found, rule, salt)) for rule in rules}
    given, seen, out = dict.fromkeys(parts, 0), set(), []
    while True:
        ready = [rule for rule in rules if piles[rule]]
        if not ready:
            return out
        # La règle la plus en retard sur sa part donne la carte suivante.
        rule = max(ready, key=lambda r: parts[r] * (len(out) + 1) - 10 * given[r])
        page = piles[rule].popleft()
        if page["_id"] not in seen:
            seen.add(page["_id"])
            given[rule] += 1
            out.append((page, rule))


def _vary(pages: list) -> list:
    """La sélection de départ, sans deux cartes du même genre à la suite quand c'est possible : on prend la première d'un autre genre
    parmi les SPREAD suivantes, donc à rang comparable."""
    left, out, last = list(pages), [], []
    while left:
        kinds = [(t.get("roles") or [topics.group_of(t)])[0] for t in left[:SPREAD]]
        i = next((i for i, k in enumerate(kinds) if k not in last), next((i for i, k in enumerate(kinds) if k not in last[-1:]), 0))
        last = last[-1:] + [kinds[i]]
        out.append(left.pop(i))
    return out


def _suggest(found: list, salt: str) -> list:
    """Les « Suggestions » : trois pages parmi les plus notées, puis une à qui il manque le moins de notes, et on recommence.
    Quand il n'y a plus de page notée, la sélection de départ prend la suite, dans le même périmètre. Ses pages de rang voisin
    sont tirées au sort pour chaque compte : les premières cartes reçoivent le plus de notes, donc un ordre fixe ferait
    passer les mêmes personnes en tête pour tout le monde, puis pour longtemps."""
    most = deque(sorted((t for t in found if _n(t)), key=lambda t: (-_n(t),) + _rank(t)))
    near = deque(t for t in most if _n(t) < topics.MIN_NOTES)
    seen, out = set(), []

    def take(pile, how_many):
        while pile and how_many:
            page = pile.popleft()
            if page["_id"] not in seen:
                seen.add(page["_id"])
                out.append(page)
                how_many -= 1
    while most or near:
        take(most, 3)
        take(near, 1)
    return out + _vary(_draw(found, "start", salt))


def _queue(found: list, own: dict, salt: str) -> list:
    """[(page, pourquoi elle est là)], toute la sélection, dans l'ordre choisi. n : beaucoup d'avis ; near : bientôt un résultat ;
    start : la sélection de départ ; known, any : les règles du même nom."""
    def why(page):
        return "start" if not _n(page) else "n" if _n(page) >= topics.MIN_NOTES else "near"
    if own["order"] == "mix":
        return _mix(found, own["rules"], salt)
    if own["order"] == "most":
        return [(t, why(t)) for t in sorted(found, key=lambda t: (-_n(t),) + _rank(t))]
    return [(t, why(t)) for t in _suggest(found, salt)]


# ------------------------------------------------------------------ la pile

_LIGHT = {"stats.n": 1, "seed": 1, "home": 1, "category": 1, "section": 1, "roles": 1}      # de quoi ranger les pages, sans les lire en entier
_BEFORE = {"n": "known", "start": "known"}          # `why`, pour une page ouverte depuis une version plus ancienne


def _there(db, kind: str, groups, fine, life: str, country: str) -> list:
    """Toutes les pages d'une sélection, juste de quoi les ranger. La liste de ce pays, si la page y est : devant les autres, dans son
    ordre. Pour BOTH, les deux familles, chacune avec sa propre recherche."""
    found = [t for k in (topics.KINDS if kind == BOTH else (kind,))
             for t in db.topics.find(topics.narrow(k, groups, fine, life, country, offered=True), _LIGHT) if t["_id"] not in NEVER]
    for t in found:
        if country in (t.get("home") or {}):
            t["seed"] = t["home"][country] - HOME
    return found


def _cards(db, queue: list, lang: str) -> list:
    """Les cartes à montrer, relues en base. queue : ce que chacune a de plus que sa page."""
    pages = {t["_id"]: t for t in db.topics.find({"_id": {"$in": [c["id"] for c in queue]}, "closed": None}, topics.NO_EXTRACT)}
    return [dict(topics.row_view(pages[c["id"]], lang), **c) for c in queue if c["id"] in pages]


def deck(db, account: dict, lang: str, kind: str = "people", group: str = "", asked=None) -> dict:
    """Des sujets que la personne n'a pas encore notés, à noter un par un.

    group : une catégorie demandée sur le moment ; sinon, celles de son réglage.
    asked, le corps de la demande :
      skip    : les cartes passées à écarter (SKIP_MAX au plus). Rien n'en est gardé : c'est le navigateur qui s'en souvient.
      only    : seulement ces pages, si elles sont dans la sélection : « Revoir les cartes passées ».
      country : le pays, le temps de cette demande (« Élargir à tous les pays »). Le réglage ne change pas.
      scan    : quand il y a plus de SKIP_MAX cartes passées. La réponse donne alors des identifiants, SKIP_MAX à la fois et dans
                l'ordre de la pile, à partir de ce rang ; le navigateur y retire celles qu'il a passées, puis demande les autres (only).
      review  : on revoit ses cartes passées, celles des thèmes choisis comme les autres.
      draw    : un entier tiré par le navigateur, qui ne dit rien de la personne : il sert à tirer les découvertes au sort.
      state   : où en était la suite des thèmes après la dernière carte notée ou passée (priorites.py). Rien n'en est gardé non plus.

    total : les cartes de la sélection, notées ou non. left : celles qui restent. order : l'ordre demandé peut n'avoir plus rien
    à proposer alors qu'il reste des cartes (« Bientôt un résultat ») ; `cards` est alors vide et `left` ne l'est pas.
    flow : les cartes suivent les centres d'intérêt ; total et left ne comptent alors que leurs thèmes. Quand les thèmes n'ont plus de
    carte dans cette famille, les autres suggestions prennent la suite, dans le même pays. held : elles les suivraient,
    mais une catégorie ou un rôle choisi dans les filtres passe avant. again : après combien de notes redemander des cartes, pour
    qu'elles suivent les dernières pages notées ; 0 : l'ordre demandé ne les regarde pas."""
    asked, own = asked or {}, _own(account)
    kind = kind if kind in topics.KINDS or kind == BOTH and own["interest_order"] else "people"
    mixed = kind == BOTH
    if group and (mixed or group not in topics.GROUPS[kind]):
        raise ApiError(400, "pile", "Catégorie inconnue.")
    mine, fine = ([], []) if mixed else ([g for g in own["groups"] if g in topics.GROUPS[kind]], _fine(kind, own["roles"]))
    follow = bool(own["interest_order"]) and (mixed or own["order"] == "suggest" and not group)
    held = follow and bool(mine or fine)
    flow = follow and not held and not asked.get("review")
    life, country, origin = "", "", ""
    if kind != "things":
        life, (country, origin) = own["life"], land(db, account)
        visit = asked.get("country")
        if visit:
            if visit not in COUNTRIES + (ALL,):
                raise ApiError(400, "pile", "Pays inconnu.")
            country, origin = "" if visit == ALL else visit, "visit"
    skip, only, scan = set(_qids(asked.get("skip"))), asked.get("only"), asked.get("scan")
    if scan is not None and (type(scan) is not int or scan < 0):
        raise ApiError(400, "pile", "Rang inconnu.")
    rated = _rated(db, account)
    found = there = _there(db, kind, [group] if group else mine, [] if group else fine, life, country)
    wanted = {t["_id"] for t in found if not flow or not set(own["interest_order"]).isdisjoint(priorites.themes_of(t))}
    total, done = len(wanted), set(rated)
    found = [t for t in found if t["_id"] not in done]
    passed = sum(1 for t in found if t["_id"] in skip)
    if only is not None:
        only = set(_qids(only))
        found = [t for t in found if t["_id"] in only]
    found = [t for t in found if t["_id"] not in skip]
    left = sum(1 for t in found if t["_id"] in wanted)
    if flow and not mixed and not left:
        flow, total, left = False, len(there), len(found)
    lively = not asked.get("review") and (flow or own["order"] == "suggest")
    noted = _noted(db, account) if lively else []
    if flow:
        queue = _follow(found, own, asked, "|".join((kind, country, life)), DECK if scan is None else len(found), _near(noted))
    else:
        line = _queue(found, dict(own, order="suggest") if mixed else own, "%s|%s|" % (account["_id"], now().date()))
        ids = {t["_id"] for t, _ in line}
        points = clickstream.near(noted, ids) if noted else clickstream.central(ids) if lively and (group or mine or fine) else {}
        queue = [dict({"id": t["_id"], "why": _BEFORE.get(why, why), "say": why}, **({"related": "linked" if noted else "central"} if up else {}))
                 for t, why, up in clickstream.promote(line, points)]
    out = {"kind": kind, "group": group, "skipped": passed, "mine": mine, "roles": fine, "rated": len(rated),
           "life": life, "country": country, "from": origin, "order": own["order"], "rules": list(own["rules"]),
           "known": [] if mixed else topics.groups_there(db, kind), "total": total, "left": left, "flow": flow, "held": held,
           "again": 0 if not lively else clickstream.STEP if noted else 1}
    if scan is not None:
        return dict(out, cards=[], ids=[c["id"] for c in queue[scan:scan + SKIP_MAX]],
                    next=scan + SKIP_MAX if scan + SKIP_MAX < len(queue) else None)
    return dict(out, cards=_cards(db, queue[:DECK], lang))


def _follow(found: list, own: dict, asked: dict, scope: str, limit: int, near=None) -> list:
    """Les cartes d'après les centres d'intérêt. Un état mal fait, ou d'un autre réglage, ne vaut rien : la suite repart du premier thème."""
    draw = asked.get("draw", secrets.randbelow(2 ** 31))
    if type(draw) is not int or not 0 <= draw < 2 ** 31:
        raise ApiError(400, "pile", "Tirage inconnu.")

    def cards(state):
        return priorites.propose(found, own["interest_order"], own["discovery_pct"], draw, limit, scope, state, near)
    try:
        queue = cards(asked.get("state"))
    except ValueError:
        queue = cards(None)
    return [dict(c, why="known", say="start") for c in queue]       # why, say : pour une page ouverte depuis une version plus ancienne
