"""MyIA : jusqu'à trois idées pour ce soir, une raison pour chacune, et une correction immédiate.

Cinq portes, un seul calcul : sortir à Paris (sorties.py), aller au cinéma (cinema.py), regarder chez soi (ecrans.py), lire (livres.py), écouter (ecoute.py).
Ce module fait le lien entre une personne connectée et des calculs qui ne la connaissent pas : ces catalogues, le lexique des goûts (reperes.py), les offres
d'une œuvre (offres.py) et le classement (conseil.py). Les associations entre goûts viennent d'affinites.py.

CE QUE MYIA LIT D'UNE PERSONNE. Rien, tant qu'elle ne l'a pas permis. Quatre accords séparés, tous éteints au départ (MAY) :
  notes    ses 12 dernières notes de culture et de loisirs, et ses centres d'intérêt. Jamais une note sur la politique, la société, la religion, la santé, un
           pays ou une ville (reperes.eligible) ;
  news     ses 12 derniers ▲ sur des articles de culture, pendant sept jours. Un ▼ ne dit rien d'un goût : il n'est pas lu ;
  memory   ce qu'elle demande de retenir : « déjà vu », et ce qu'elle a aimé après l'avoir essayé ;
  common   l'ajout de ses goûts de culture à des totaux communs (affinites.py). À l'essai : cela ne change encore aucun conseil.
Sans aucun accord, MyIA propose quand même des idées : le jour, le prix, le lieu et les envies du moment suffisent.

CE QUE MYIA N'ÉCRIT JAMAIS. Une note, un ▲, un commentaire. Rien de ce qui se passe ici ne change un résultat d'Opidia, la Une ou un classement.
Charte : « MyIA ne donnera jamais une note à votre place. »

OÙ VIT LA SÉANCE. Dans le navigateur. Il renvoie à chaque demande les gestes de la séance, et le serveur refait tout le calcul : il n'en garde rien. Deux fois
le même geste (un réseau lent) n'en font qu'un. « Annuler » retire le geste de la liste. Les premières cartes notées (depart.py) vivent aussi dans le navigateur :
elles y restent d'un jour à l'autre, jusqu'à « Tout effacer ».

CE QUE LA BASE GARDE
  myia_offers, myia_seances, myia_films, myia_photos, myia_histoires, myia_state, myia_edges, myia_vectors, myia_models   les catalogues, l'état des relectures, ce que l'IA a lu dans les
           fiches de l'agenda, les associations. Rien n'y parle de quelqu'un
  myia_memory   pour un membre qui a allumé un accord ou changé un réglage : ses accords et leur date, son réglage, les pages notées qu'il a voulu garder
           entières, et, s'il l'a demandé, ce que MyIA doit retenir. Ni les demandes, ni les idées reçues, ni les limites, ni l'âge d'un enfant. Tout éteindre efface la ligne
  myia_counts   des totaux par jour et par porte : combien de demandes, d'idées montrées, de liens ouverts, d'idées gardées, de « ça valait la peine », de
           « découvert grâce à MyIA ». Sans compte, sans titre
"""
from __future__ import annotations

import datetime
import os
import re
from collections import Counter

from . import affinites, cinema, conseil, depart, ecoute, ecrans, histoires, livres, myia_ia, oeuvres, offres, photos, rayons, reperes, sorties, themes, une
from .db import ApiError, hit, iso, now
from .priorites import THEMES

MAY = ("notes", "news", "memory", "common")
NOTES = NEWS = 12               # notes et ▲ lus au plus
KEPT = 200                      # ce qu'une mémoire peut retenir, au plus
REFS = 36                       # références notées dans MyIA que le navigateur peut renvoyer : trois séries de cartes, et celles de la séance
DOORS = ("sortir", "cinema", "maison", "lire", "ecouter")
FORMATS = {**sorties.FORMATS, **cinema.FORMATS, **ecrans.FORMATS, **livres.FORMATS, **ecoute.FORMATS}
KINDS = {"cinema": {k: (k,) for k in cinema.FORMATS}, "maison": ecrans.KINDS, "lire": livres.KINDS, "ecouter": ecoute.KINDS}          # ce que chaque porte propose de choisir
SHELVES = {"maison": ecrans, "lire": livres, "ecouter": ecoute}
DO = ("other", "seen", "tried", "less", "more")          # garder une idée ou ouvrir son lien ne dit pas un goût : ce ne sont pas des gestes de la séance (count)
SAID = ("yes", "mid", "no")
# Les thèmes d'un article dont un ▲ peut dire un goût. Les autres (politique, société, économie, santé, médias, éducation…) n'en disent pas.
CULTURE = {"cinema", "musique", "series", "arts", "livres", "sport", "foot", "cuisine", "jeux", "nature", "sciences", "tech", "voyage"}


def opened_to() -> str:
    """À qui MyIA répond : aux pionniers. Le réglage OPIDIA_MYIA l'ouvre à tout le monde (« oui ») ou la ferme (« non »)."""
    return os.environ.get("OPIDIA_MYIA", "pionniers")


def is_on(account=None) -> bool:
    """Ouverte à quelqu'un : chacun peut alors lire d'où viennent les idées et comment elles sont classées, même sans pouvoir l'essayer."""
    return opened_to() in ("oui", "pionniers")


def is_open(account=None) -> bool:
    """Pour les autres, l'écran MyIA est un exemple, et rien de ce module ne répond. Qui a été pionnier garde cet accès, pour pouvoir toujours revenir sur ses accords."""
    who = opened_to()
    return who == "oui" or who == "pionniers" and bool(account and (account.get("pioneer") or account.get("pioneer_lost")))


def _when(right, function):
    def run(r, *args):
        if not right(r.account):
            raise ApiError(404, "address", "Adresse inconnue.")
        return function(r, *args)
    return run


def prepare(db) -> None:
    db.myia_offers.create_index("src")
    db.myia_edges.create_index("until", expireAfterSeconds=0)
    db.myia_vectors.create_index("until", expireAfterSeconds=0)
    db.myia_models.create_index("until", expireAfterSeconds=0)
    db.myia_memory.create_index("may.common", sparse=True)


# ---------------------------------------------------------------- lire une demande

def _bad(what: str):
    raise ApiError(400, "myia_" + what, "Demande mal faite : %s." % what)


ID = re.compile(r"[\w:.-]{1,40}")
CARD = re.compile(r"[a-z]{3,10}:[\w.-]{1,90}")
QID = re.compile(r"Q\d{1,12}")


def _list(value, most: int, what: str) -> list:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > most:
        _bad(what)
    return value


def _texts(value, most: int, pattern, what: str) -> list:
    out = _list(value, most, what)
    if any(not isinstance(x, str) or not pattern.fullmatch(x) for x in out):
        _bad(what)
    return list(dict.fromkeys(out))


def is_aspect(x) -> bool:
    """Un goût (« photo »), un grand centre d'intérêt (« t:musique »), un format (« f:expo »), un lieu (« l:jeu de paume ») ou une page (« Q11633 »)."""
    return isinstance(x, str) and (x in reperes.TASTES or x[:2] == "t:" and x[2:] in THEMES or x[:2] == "f:" and x[2:] in FORMATS
                                   or x[:2] == "l:" and 2 < len(x) <= 92 or bool(QID.fullmatch(x)))


def _aspects(value, most: int, what: str) -> list:
    out = _list(value, most, what)
    if not all(is_aspect(x) for x in out):
        _bad(what)
    return list(dict.fromkeys(out))


def _act(a) -> dict:
    if not isinstance(a, dict) or a.get("do") not in DO or not isinstance(a.get("id"), str) or not ID.fullmatch(a["id"]):
        _bad("act")
    if not isinstance(a.get("card"), str) or not CARD.fullmatch(a["card"]) or a.get("on") is not None and not is_aspect(a["on"]) or a.get("v") is not None and a["v"] not in SAID:
        _bad("act")
    return {k: a[k] for k in ("id", "do", "card", "on", "v") if a.get(k) is not None}


def _ref(x) -> dict:
    if not isinstance(x, dict) or not isinstance(x.get("id"), str) or not QID.fullmatch(x["id"]) and x["id"] not in reperes.TASTES or type(x.get("v")) not in (int, str) or x["v"] not in (-10, -3, 0, 3, 10, "like"):
        _bad("ref")
    return {"id": x["id"], "v": x["v"]}


def session(data) -> dict:
    """La séance que renvoie le navigateur, vérifiée. Un geste répété (même numéro) ne compte qu'une fois."""
    data = data if isinstance(data, dict) else {}
    seed = data.get("seed")
    if not isinstance(seed, str) or not re.fullmatch(r"[a-z0-9]{8,40}", seed):
        _bad("seed")
    cards, sides = [], data.get("sides") or {}
    for c in _list(data.get("cards"), conseil.PLACES, "cards"):
        if c is not None and (not isinstance(c, dict) or not isinstance(c.get("id"), str) or not CARD.fullmatch(c["id"]) or c.get("role") not in ROLES):
            _bad("cards")
        cards.append((c["id"], c["role"]) if c else None)
    if not isinstance(sides, dict) or len(sides) > 12 or any(not QID.fullmatch(str(k)) or v not in ("oeuvre", "histoire", "deux") for k, v in sides.items()):
        _bad("sides")
    return {"seed": seed, "acts": list({a["id"]: a for a in map(_act, _list(data.get("acts"), 80, "acts"))}.values()), "wants": _aspects(data.get("wants"), 6, "wants"),
            "seeks": _aspects(data.get("seeks"), 5, "seeks"), "refs": [_ref(x) for x in _list(data.get("refs"), REFS, "refs")], "shown": _texts(data.get("shown"), 300, CARD, "shown"),
            "asked": _aspects(data.get("asked"), 20, "asked"), "gone": _texts(data.get("gone"), 200, re.compile(r"[0-9a-f]{12}|Q\d{1,12}"), "gone"), "off": _texts(data.get("off"), 40, re.compile(r"[a-z]{4,6}:[\w:' .-]{1,95}"), "off"), "cards": cards, "sides": sides}


ROLES = ("envie", "gout", "moment", "decouverte", "musique", "opidia")


def _number(value, low: float, high: float, what: str):
    if value is None:
        return None
    if type(value) not in (int, float) or not low <= value <= high:
        _bad(what)
    return value


def limits(data, moment: tuple, door: str = "sortir") -> dict:
    """Les limites de la demande. Tout est facultatif ; ce qui est dit est tenu, ou refusé s'il est mal fait."""
    data = data if isinstance(data, dict) else {}
    today = datetime.date.fromisoformat(moment[0])
    days = _texts(data.get("days"), 31, re.compile(r"\d{4}-\d\d-\d\d"), "days")
    try:
        if any(not 0 <= (datetime.date.fromisoformat(d) - today).days <= sorties.AHEAD for d in days):
            _bad("days")
    except ValueError:
        _bad("days")
    out = {"days": sorted(days), "cap": _number(data.get("cap"), 0, 1000, "cap"), "age": _number(data.get("age"), 0, 17, "age"), "near": _number(data.get("near"), 1, 20, "near"),
           "km": _number(data.get("km"), 0.5, 12, "km"), "from": _number(data.get("from"), 0, 1439, "from"), "before": _number(data.get("before"), 0, 1439, "before"),
           "done": _number(data.get("done"), 0, 1800, "done"), "minutes": _number(data.get("minutes"), 1, 1440, "minutes")}
    if out["near"] and out["km"] is None:
        out["km"] = 2
    for flag in ("nobook", "pmr", "lsf"):
        out[flag] = data.get(flag) is True
    if data.get("form") is not None:                    # « roman », « bd »… : un choix ouvre un ou plusieurs formats
        if data["form"] not in KINDS.get(door, {}):
            _bad("form")
        out["form"] = KINDS[door][data["form"]]
    for name, right in (("version", ("vo", "vf")), ("where", offres.FREE)):
        if data.get(name) is not None and data[name] not in right:
            _bad(name)
        out[name] = data.get(name)
    if data.get("words") is not None:                   # un sujet à comprendre, pour lire et écouter. Il sert à cette réponse et n'est pas gardé
        if not isinstance(data["words"], str) or len(data["words"]) > 60:
            _bad("words")
        out["words"] = " ".join(data["words"].split()) if door in ("lire", "ecouter") else None
    return {k: v for k, v in out.items() if v is not None and v is not False and v != [] and v != ""}         # zéro euro et zéro an sont de vraies réponses


# ---------------------------------------------------------------- les accords, la mémoire

def memory(db, account: dict) -> dict:
    return db.myia_memory.find_one({"_id": account["_id"]}) or {}


def _kept(mine: dict) -> bool:
    return bool(mine.get("may") or mine.get("model") or mine.get("tune") or mine.get("seen") or mine.get("lived"))


def preferences(r) -> dict:
    """Mes réglages. Les goûts repris s'y lisent par leur nom, jamais par leur note."""
    mine = memory(r.db, r.account)
    clues, labels = _own(r.db, r.account, mine, r.lang) if mine.get("may") else ([], {})
    return {"may": {m: bool((mine.get("may") or {}).get(m)) for m in MAY}, "model": mine.get("model") or "renforce", "tune": conseil.tuned(mine.get("tune")),
            "seen": [{"id": x["act"], "title": x["title"]} for x in reversed(mine.get("seen") or [])], "lived": [{"id": x["act"], "title": x["title"], "v": x["v"]} for x in reversed(mine.get("lived") or [])],
            "known": _known(clues, labels, mine.get("hold") or ()), "channels": {name: affinites.state(name) for name in affinites.STATE}}


def set_preferences(r) -> dict:
    data, mine, change, drop = r.json(), memory(r.db, r.account), {}, {}
    if "may" in data:
        if not isinstance(data["may"], dict) or not data["may"] or any(k not in MAY or type(v) is not bool for k, v in data["may"].items()):
            _bad("may")
        for k, on in data["may"].items():
            if on:
                change["may." + k] = now()
            else:
                drop["may." + k] = ""
        if data["may"].get("memory") is False:          # sans accord, plus de mémoire : ce qui était retenu est effacé
            drop.update(seen="", lived="")
        if data["may"].get("notes") is False:
            drop["hold"] = ""
        if data["may"].get("common") is False and (mine.get("may") or {}).get("common"):
            affinites.withdraw(r.db)
    if "model" in data:
        if data["model"] not in conseil.MODELS:
            _bad("model")
        change["model"] = data["model"]
    if "tune" in data:
        if not isinstance(data["tune"], dict) or set(data["tune"]) - set(conseil.TUNE):
            _bad("tune")
        change["tune"] = conseil.tuned({**(mine.get("tune") or {}), **data["tune"]})
    if "hold" in data:                                  # un goût gardé exprès : il ne s'efface pas avec le temps
        if not isinstance(data["hold"], dict) or not data["hold"] or any(not QID.fullmatch(str(k)) or type(v) is not bool for k, v in data["hold"].items()):
            _bad("hold")
        if not (mine.get("may") or {}).get("notes") or "hold" in drop:
            raise ApiError(403, "myia_notes", "Autorisez d'abord la lecture de vos notes.")
        change["hold"] = ([q for q in mine.get("hold") or [] if q not in data["hold"]] + [q for q, on in data["hold"].items() if on])[-NOTES:]
    if data.get("remove"):
        r.db.myia_memory.update_one({"_id": r.account["_id"]}, {"$pull": {"seen": {"act": str(data["remove"])}, "lived": {"act": str(data["remove"])}}})
    if change or drop:
        r.db.myia_memory.update_one({"_id": r.account["_id"]}, {**({"$set": change} if change else {}), **({"$unset": drop} if drop else {})}, upsert=bool(change))
    after = memory(r.db, r.account)
    if after and not _kept(after):
        r.db.myia_memory.delete_one({"_id": r.account["_id"]})
    return preferences(r)


def forget(db, account_id) -> None:
    """Tout effacer : les accords, la mémoire, et ce qui en a été tiré. Les notes d'Opidia ne sont pas touchées, elles se règlent ailleurs."""
    mine = db.myia_memory.find_one_and_delete({"_id": account_id})
    if mine and (mine.get("may") or {}).get("common"):
        affinites.withdraw(db)


def clear(r) -> dict:
    forget(r.db, r.account["_id"])
    return preferences(r)


# ---------------------------------------------------------------- de la personne aux indices

_FIELDS = {"titles.fr": 1, "titles.en": 1, "pages.fr.desc": 1, "pages.fr.extract": 1, "pages.en.desc": 1, "pages.en.extract": 1, "roles": 1, "section": 1, "category": 1, "closed": 1, "human": 1}


def _pages(db, ids) -> dict:
    ids = [i for i in dict.fromkeys(ids) if i]
    return {t["_id"]: t for t in db.topics.find({"_id": {"$in": ids}}, _FIELDS)} if ids else {}


def _topic(ref: str, page) -> list:
    """Ce qu'une référence dit : par sa page d'Opidia, ou par le lexique quand Opidia n'a pas encore cette page."""
    if ref in reperes.TASTES:
        return [(ref, "direct", ""), (ref, "theme", "")]
    return reperes.of_topic(page or {"_id": ref})


def _label(ref: str, page, lang: str) -> str:
    if ref in reperes.TASTES:
        return reperes.TASTES[ref]["en" if lang == "en" else "fr"]
    titles = (page or {}).get("titles") or {}
    title = titles.get(lang) or titles.get("fr") or titles.get("en") or (reperes.NAMES.get(ref) or {}).get("title") or next((t for v in reperes.TASTES.values() for t, q in v["pages"].items() if q == ref), "")
    return re.sub(r" \([^)]*\)$", "", title)


def _noted(db, account: dict, hold=()) -> list:
    """12 notes de culture au plus : celles qu'il a voulu garder, puis les dernières. [(page, note, jours)]. Le reste n'est pas seulement écarté du calcul :
    il n'est lu que pour savoir qu'il ne compte pas."""
    def rows(where, most):
        return list(db.ratings.find({"account": account["_id"], "value": {"$in": [-10, -3, 3, 10]}, **where}, {"_id": 0, "topic": 1, "value": 1, "at": 1}).sort([("at", -1), ("topic", 1)]).limit(most))
    found = (rows({"topic": {"$in": list(hold)}}, NOTES) if hold else []) + rows({"topic": {"$nin": list(hold)}} if hold else {}, 15 * NOTES)
    pages, t = _pages(db, [r["topic"] for r in found]), now()
    return [(pages[r["topic"]], r["value"], (t - r["at"]).days) for r in found if r["topic"] in pages and reperes.eligible(pages[r["topic"]])][:NOTES]


def _backed(db, account: dict) -> list:
    """Les 12 derniers ▲ sur des articles de culture, une fois par sujet : [(sujet, thèmes, jours, titre)]. Une dépêche reprise par cinq journaux est un seul sujet."""
    t = now()
    pushes = {p["item"]: p["at"] for p in db.pushes.find({"account": account["_id"], "value": 1, "at": {"$gte": t - datetime.timedelta(days=conseil.NEWS_DAYS)}}, {"_id": 0, "item": 1, "at": 1})}
    links = list(db.links.find({"_id": {"$in": list(pushes)}, "hidden": False}, {"title": 1, "topic": 1, "url": 1, "section": 1, "read": 1, "source": 1, "at": 1}).sort("at", -1)) if pushes else []
    pages = _pages(db, [x.get("topic") for x in links])
    kept, same = une.gather(links)
    out = {}
    for x in kept:
        page = pages.get(x.get("topic"))
        found = [to for to, how, _ in (reperes.of_topic(page) if page else []) if how in ("theme", "genre")]
        if not found and (not page or reperes.eligible(page)) and _cultural(x, page):
            found = [to for to in reperes.tastes_in(reperes.words(x["title"]), title=True)]
        if found:
            ref = page["_id"] if page else "a%s" % x["_id"]
            days = min((t - pushes[y["_id"]]).total_seconds() / 86400 for y in [x] + same.get(x["_id"], []))
            if ref not in out or days < out[ref][2]:
                out[ref] = (ref, found[:3], days, page)
    return sorted(out.values(), key=lambda v: v[2])[:NEWS]


def _cultural(link: dict, page) -> bool:
    """Un article de culture ou de sport, d'après ses thèmes ; sans thème, d'après sa rubrique. « Un photographe blessé dans un conflit » n'est pas un goût pour la photo."""
    about = {t for t, _ in themes.of(link, page)}
    return bool(about & CULTURE) if about else link.get("section") in ("culture", "sports")


def _own(db, account: dict, mine: dict, lang: str) -> tuple:
    """Les indices que ses accords permettent, et leurs noms. L'accord est relu dans la base à chaque demande : le retirer suffit pour que tout s'arrête."""
    may, out, labels = mine.get("may") or {}, [], {}
    if may.get("notes"):
        hold = mine.get("hold") or ()
        for page, value, days in _noted(db, account, hold):
            labels[page["_id"]] = _label(page["_id"], page, lang)
            out.append(conseil.liked(page["_id"], reperes.of_topic(page), value, days, "note", labels[page["_id"]], page["_id"] in hold))
        order = [t for t in (account.get("pile") or {}).get("interest_order") or [] if t in THEMES and any(v["theme"] == t for v in reperes.TASTES.values())]
        out += conseil.interests(["t:" + t for t in order], ordered=True)
    if may.get("news"):
        for ref, found, days, page in _backed(db, account):
            labels[ref] = _label(ref, page, lang) if page else ", ".join(_label(t, None, lang) for t in found)
            out.append(conseil.news(ref, found, days, labels[ref]))
    if may.get("memory"):
        done = set()
        for x in reversed(mine.get("lived") or []):         # deux expositions aimées pour leur peinture : un seul goût, sous le nom de la dernière
            if x["v"] == "yes" and x.get("to") and x["to"][0] not in done:
                done.add(x["to"][0])
                out.append(conseil.lived(x["to"][0], x["title"]))
    return [c for c in out if c], labels


def _known(clues: list, labels: dict, hold=()) -> list:
    """Les goûts repris, par leur nom. Un « je n'aime pas » n'y est pas montré : il écarte, sans se rappeler à la personne."""
    return [{"id": c["id"], "kind": c["kind"], "ref": c["ref"], "label": c["label"] or labels.get(c["ref"]), **({"kept": True} if c["kind"] == "note" and c["ref"] in hold else {})} for c in clues if "bad" not in c]


# ---------------------------------------------------------------- préparer le calcul

def _catalog(db, door: str, days=()) -> dict:
    if door == "cinema":
        cinema.ensure(db, days)                         # le jour demandé, s'il n'a pas encore été lu
        return cinema.load(db)
    return SHELVES[door].load(db) if door in SHELVES else sorties.load(db)


def _row_fits(door: str, ask: dict):
    """Ce qu'on peut vérifier d'une ligne d'un grand catalogue sans composer sa fiche : le format, la durée."""
    forms, most = ask.get("form"), ask.get("minutes")
    long = {"maison": lambda r: 0 < r[10] <= most, "ecouter": lambda r: ecoute.fits(r, most)}.get(door) if most else None
    return lambda r: (not forms or r[rayons.FORM] in forms) and (not long or long(r))


def _pool(catalog: dict, door: str, ask: dict, keys: set, names: list, must: list, seed: str) -> list:
    """Les fiches à classer. Les sorties et le cinéma : toutes. Les grands catalogues : celles que la demande concerne, et un tirage au sort (rayons.py)."""
    if door == "maison":
        return ecrans.gather(catalog, keys, names, must, _row_fits(door, ask), seed, only_online=ask.get("where") in offres.FREE)
    if door in SHELVES:
        return SHELVES[door].gather(catalog, keys, names, must, _row_fits(door, ask), seed, ask.get("words") or "")
    return oeuvres.attach(catalog["offers"], names) if door == "cinema" else catalog["offers"]


def _desk(r, data: dict, s: dict, mine: dict) -> dict:
    """Tout ce qu'il faut pour répondre : le calcul prêt, le catalogue, les fiches retenues pour cette demande, les indices de la personne, les noms, la piste collective."""
    db, lang, moment = r.db, r.lang, (sorties.today().isoformat(), sorties.minute())
    door = data.get("door") or "sortir"
    if door not in DOORS:
        _bad("door")
    ask = limits(data.get("ask"), moment, door)
    catalog = _catalog(db, door, ask.get("days") or ())
    own, labels = _own(db, r.account, mine, lang)
    own = [c for c in own if c["id"] not in s["off"]]
    pages = _pages(db, [x["id"] for x in s["refs"]] + [w for w in s["wants"] + s["seeks"] if w[0] == "Q"])
    mined = []
    for x in s["refs"]:
        labels[x["id"]] = _label(x["id"], pages.get(x["id"]), lang)
        page = pages.get(x["id"])
        if page and not reperes.eligible(page):         # une page de politique, de santé ou de religion ne dit pas un goût, même si on la donne soi-même
            continue
        mined.append(conseil.liked(x["id"], _topic(x["id"], page), x["v"], 0, "import" if x["v"] == "like" else "grid", labels[x["id"]]))
    clues = own + [c for c in mined if c and c["id"] not in s["off"]]
    clues = [conseil.facet(c, s["sides"][c["ref"]]) if c["ref"] in s["sides"] and "bad" not in c else c for c in clues]
    kin = {w: [to for to, how, _ in _topic(w, pages.get(w)) if how in ("theme", "genre")] for w in s["wants"] + s["seeks"] if w[0] == "Q"}
    for w in kin:
        labels[w] = _label(w, pages.get(w), lang)
    hours = (now() - catalog["at"]).total_seconds() / 3600 if catalog.get("at") else 999
    model = data.get("model") or mine.get("model") or "renforce"
    if model not in conseil.MODELS:
        _bad("model")
    hidden = s["gone"] + ([x[k] for x in mine.get("seen") or [] for k in ("key", "q") if x.get(k)] if (mine.get("may") or {}).get("memory") else [])
    keys = {to for c in clues for to in [c["ref"], *c.get("paths", ())]} | {*s["wants"], *s["seeks"]} | {t for ts in kin.values() for t in ts}
    must = [a["card"] for a in s["acts"]] + s["shown"] + [c[0] for c in s["cards"] if c]
    names, known = [], {}
    if door != "sortir":                                # les pages citées, reliées aux œuvres par leur nom : l'agenda, lui, a déjà ses liens
        quoted = [q for q in dict.fromkeys([c["ref"] for c in clues] + s["wants"] + s["seeks"]) if q[0] == "Q"]
        known = _pages(db, quoted)
        names = rayons.names_of([(q, _label(q, known.get(q), "fr"), (known.get(q) or {}).get("roles") or ()) for q in quoted])
        keys |= {to for sheet in _praised(catalog, door, s["acts"]) for to in sheet["near"]}
    pool = _pool(catalog, door, ask, keys, names, must, s["seed"])
    desk = conseil.Desk(pool, ask, clues, s["acts"], s["wants"], s["seeks"], s["seed"], model, data.get("tune") or mine.get("tune"), moment, hours, hidden, s["shown"], kin, list(KINDS.get(door, {}).values()) if door != "cinema" else ())
    return {"desk": desk, "door": door, "catalog": catalog, "pool": pool, "own": own, "labels": labels, "lead": _lead(db, desk, pages) if door in ("sortir", "ecouter") else None,
            "wide": lambda: _pool(catalog, door, {k: v for k, v in ask.items() if k == "words"}, keys, names, must, s["seed"]) if door in SHELVES else pool}


def _praised(catalog: dict, door: str, acts: list) -> list:
    """Les fiches dont la personne a dit « plus comme ça » ou « ça valait la peine » : leurs goûts ouvrent d'autres fiches."""
    cards = [a["card"] for a in acts if a["do"] in ("more", "tried")]
    return [o for o in (_sheet(catalog, card) for card in cards) if o]


def _sheet(catalog: dict, ref: str):
    """La fiche d'un numéro, ou None."""
    return next((o for o in catalog["offers"] if o["_id"] == ref), None) or (catalog["shelf"].one(ref) if "shelf" in catalog else None)


def _lead(db, desk, pages: dict):
    """La piste collective, d'après des goûts confirmés seulement : jamais un ▲, une envie du moment ou « à découvrir »."""
    liked = [c["ref"] for c in desk.clues if c["kind"] in ("note", "grid", "import", "lived") and "bad" not in c and ":" not in c["ref"]]
    if not liked:
        return None
    known = {to for c in desk.clues if "bad" not in c for to in c["paths"]}
    return affinites.first(affinites.leads(db, liked, known))


# ---------------------------------------------------------------- montrer une idée

def _aspect(offer: dict, what: str, lang: str) -> str:
    """Le nom d'un goût, d'un format ou du lieu de cette idée. Vide pour une page : son nom est déjà dit."""
    if what[:2] == "l:":
        return _spot(offer)
    if what[:2] == "f:":
        return FORMATS[what[2:]][1 if lang == "en" else 0]
    return _label(what, None, lang) if what in reperes.TASTES else ""


def _spot(offer: dict) -> str:
    """D'où vient une idée : le lieu d'une sortie, l'émission d'un épisode, l'auteur d'un livre ou d'un film. Le même choix que conseil.spot."""
    return (offer.get("place") or {}).get("name") or offer.get("show") or offer.get("author") or offer.get("by") or ""


def aspects(offer: dict, lang: str, first=()) -> list:
    """Ce qu'on peut dire aimer ou vouloir moins dans une idée : ses goûts les plus précis (d'abord ceux qui l'ont amenée), son format, son lieu ou son auteur."""
    tastes = [t for t in offer["near"] if t in reperes.TASTES and (offer.get("rare") or {}).get(t, 1)]          # « Cinéma » ne dit rien d'un film à l'affiche
    tastes.sort(key=lambda t: (t not in first, {"ville": 0, "titre": 0, "chapeau": 1}.get(offer["why"][t].get("by"), 2)))
    out = [{"id": t, "label": _label(t, None, lang)} for t in tastes[:3]]
    form = FORMATS.get(offer["form"])
    if form and reperes.key(form[0]) not in {reperes.key(x["label"]) for x in out}:
        out.append({"id": "f:" + offer["form"], "label": form[1 if lang == "en" else 0]})
    place = _spot(offer)
    if place:
        out.append({"id": "l:" + reperes.key(place)[:90], "label": place})
    return out


def _how(offer: dict, to: str) -> str:
    """Le lien entre une idée et ce qu'on a dit aimer : elle en est l'œuvre, elle est de lui, avec lui, sur lui, ou elle le cite."""
    return (offer.get("why") or {}).get(to, {}).get("role") or ""


def view(desk, card: dict, labels: dict, lang: str, told: dict, clips: dict) -> dict:
    """told : l'histoire des œuvres et ce que fait leur auteur (histoires.py) ; clips : l'image des bandes-annonces qu'on vient de demander. Les deux par fiche."""
    o, when = card["offer"], None
    if "offers" not in o:
        when = conseil.seance(o, desk.ask, desk.moment)
        when["more"] = max(0, len(o["days"]) - 1)
    by_ref = {c["id"]: c for c in desk.clues}
    out = {"id": o["_id"], "title": o["title"], "lead": o.get("lead") or "", "form": o["form"], "url": o["url"], "src": o["src"], "role": card["role"],
           "aspects": aspects(o, lang, [*desk.wants, *card["by"], *(desk.akin(o, w) for w in desk.wants)]),
           "because": [{"id": ref, "kind": by_ref[ref]["kind"], "label": by_ref[ref]["label"] or labels.get(by_ref[ref]["ref"]), "by": _aspect(o, by, lang), "how": _how(o, by),
                        **({"who": labels.get(by) or _label(by, None, lang)} if by_ref[ref]["kind"] == "more" and by[0] == "Q" else {})}
                       for ref, by in zip(card["used"], card["by"]) if ref in card.get("because", ())],
           "wants": [{"id": w, "by": _label(desk.akin(o, w), None, lang) if desk.akin(o, w) else "", "how": _how(o, desk.akin(o, w) or w)} for w in desk.wants + desk.seeks if desk.wanted(o, w)]}
    if when:
        spot = {k: v for k, v in o["place"].items() if k != "at"}
        out.update(when=when, place=dict(spot, ward=sorties.ward(o)), price=o["price"], book=o["book"], link=o.get("link") or "", ages=o["ages"], pmr=o.get("pmr"), lsf=bool(o.get("lsf")), part=o.get("part") or "")
        if desk.ask.get("near"):
            out["km"] = round(sorties.far(o, desk.ask["near"]) or 0, 1)
    else:
        out.update({k: o.get(k) or empty for k, empty in (("sub", ""), ("author", ""), ("show", ""), ("minutes", 0), ("year", 0), ("pages", 0), ("other", ""), ("whole", 0), ("episode", 0), ("episodes", 0), ("rating", 0), ("series", ""), ("lang", ""), ("q", ""))},
                   k=o["tkey"], **offres.view(o, desk.ask, desk.moment))
    out["photo"] = photos.of_outing(o) if when else clips.get(o["_id"]) or o.get("photo") or {}
    mine = told.get(o["_id"]) or {}
    if mine.get("text"):
        out.update(lead=mine["text"], told={"by": "Wikipédia", "page": mine["page"]})
    elif out["lead"] and not when:
        out["told"] = o.get("told") or {"by": sorties.SOURCES[o["src"]]["name"], "page": o["url"]}
    if mine.get("who"):
        out["who_is"] = mine["who"]
    if card.get("lead"):
        out["lead_by"] = {"from": [labels.get(x) or _label(x, None, lang) or x for x in card["lead"]["from"]], "to": labels.get(card["lead"]["to"]) or _label(card["lead"]["to"], None, lang)}
    return out


def advise(r, data: dict, s: dict, mine: dict) -> dict:
    it, lang = _desk(r, data, s, mine), r.lang
    desk, door, catalog, labels, lead = (it[k] for k in ("desk", "door", "catalog", "labels", "lead"))
    by_id = {o["_id"]: o for o in it["pool"]}
    out = {"door": door, "cards": [], "n": len({o["group"] for o in desk.offers}), "known": _known(it["own"], labels), "at": iso(catalog["at"]) if catalog.get("at") else None, "less": sorted(desk.less), "left": catalog.get("left") or 0,
           "v": {"calcul": conseil.VERSION, "goûts": reperes.VERSION, "model": desk.model}, "stock": {k: catalog[k] for k in ("n", "rooms", "seances", "online", "read") if catalog.get(k)}}
    absent = [w for w in s["wants"] if w[0] == "Q" and not any(conseil.touches(o, w) for o in it["pool"])] if door != "sortir" else []
    if absent and door in SHELVES:                      # présent, mais hors de ses limites : ce n'est pas « rien », c'est une limite à desserrer
        wide = it["wide"]()
        absent = [w for w in absent if not any(conseil.touches(o, w) for o in wide)]
    if absent:                                          # rien ici sur ce qu'elle cherche : on le dit, et on demande avant de proposer autre chose
        out["absent"] = [{"id": w, "label": labels.get(w) or w} for w in absent]
        if len(absent) == len(s["wants"]) and data.get("close") is not True:
            return {**out, "close": len({o["group"] for o in desk.offers if any(desk.akin(o, w) for w in absent)})}
    keep = {i: c for i, c in enumerate(s["cards"]) if c and c[0] in by_id and not any(conseil.touches(by_id[c[0]], a) for a in desk.less)}
    cards = conseil.choose(desk, keep, lead, data.get("surprise") is True)
    conseil.explain(desk, cards)
    led = {c["lead"]["to"] for c in cards if c.get("lead")} - set(reperes.NAMES) - set(reperes.TASTES)          # une page qui n'est ni un goût ni un nom du lexique
    labels.update({q: _label(q, page, lang) for q, page in _pages(r.db, sorted(led)).items()})
    told, clips = histoires.tell(r.db, [c["offer"] for c in cards], lang) if door != "sortir" else {}, cinema.complete(r.db, [c["offer"] for c in cards]) if door == "cinema" else {}
    out["cards"] = [view(desk, c, labels, lang, told, clips) for c in cards]
    if len(cards) < conseil.PLACES:
        out["relax"] = conseil.relax(desk.near_miss(it["wide"]()), desk.ask, desk.moment) or ({"what": "envies", "n": len({o["group"] for o in desk.offers})} if desk.picked and len(desk.offers) > len(cards) else None)
    if desk.ask.get("where") in ("abos", "location"):   # MyIA ne sait pas ce que contient un abonnement : elle le dit, et montre ce qu'elle a vérifié
        out["note"] = "service"
    wish = conseil.hint(desk, by_id)
    if wish:
        out["hint"] = {"id": wish, "label": _label(wish, None, lang) if wish in reperes.TASTES else FORMATS[wish[2:]][1 if lang == "en" else 0]}
    if cards and not s["asked"]:
        out["question"] = _question(r.db, desk, labels, lang)
    if data.get("grid") is True:
        out["grid"] = _grid(r.db, desk, lang)
    if data.get("forms") is True:
        out["forms"] = dict(Counter(o["form"] for o in conseil.Desk(it["pool"], desk.ask, [], moment=desk.moment).offers))
    return out


def _question(db, desk, labels: dict, lang: str):
    """Une question au plus, celle qui change le plus les idées."""
    people = {t["_id"] for t in db.topics.find({"_id": {"$in": [c["ref"] for c in desk.clues if c["ref"][0] == "Q"]}, "roles": {"$in": ["groupe", "chanteur", "rappeur", "musicien", "artiste_visuel", "ecrivain", "realisateur", "acteur"]}}, {"_id": 1})}
    two = conseil.meaning(desk, people | {q for q, w in reperes.NAMES.items() if w["kind"] in ("musicien", "compositeur", "peintre", "photographe", "auteur", "cineaste")})
    if two:
        return {"kind": "side", "id": two["about"], "label": labels.get(two["about"]) or two["label"]}
    one = conseil.question(desk)
    return {"kind": "taste", "id": one["on"], "label": _label(one["on"], None, lang), "n": one["n"]} if one else None


def _grid(db, desk, lang: str) -> list:
    found = conseil.grid(desk, _common(db))
    pages = _pages(db, [q for q in found if q[0] == "Q"])
    return [{"id": q, "label": _label(q, pages.get(q), lang)} for q in found if _label(q, pages.get(q), lang)]


def _common(db) -> list:
    """Les références les plus connues : les goûts de la liste, puis les noms, du plus noté au moins noté. On compte les notes, on ne lit pas ce qu'elles disent."""
    names = [t["_id"] for t in db.topics.find({"_id": {"$in": list(reperes.NAMES)}, "closed": None}, {"_id": 1}).sort([("stats.n", -1), ("seed", 1)]).limit(120)]
    return names + [q for q in reperes.NAMES if q not in names] + [t for t in reperes.TASTES if t not in sorties.FORMATS]          # « Théâtre » est déjà dans les envies du moment


# ---------------------------------------------------------------- compter, sans compte

def _tally(db, door: str, **what) -> None:
    """Des totaux par jour et par porte. Ni compte, ni idée, ni heure."""
    db.myia_counts.update_one({"_id": sorties.today().isoformat()}, {"$inc": {door + "." + k: v for k, v in what.items() if v}}, upsert=True)


def _calm(r, what: str, most: int, seconds: int) -> None:
    if not hit(r.db, "myia-%s|%s" % (what, r.account["_id"]), most, seconds):
        raise ApiError(429, "too_many", "Beaucoup de demandes. Réessayez dans un instant.")


# ---------------------------------------------------------------- les adresses

def about(r) -> dict:
    """Ce que tout le monde peut lire, sans compte : d'où viennent les idées, comment elles sont classées, et où en est chaque canal."""
    state = r.db.myia_state.find_one({"_id": "paris"}, {"checked": 1, "n": 1, "left": 1}) or {}
    side = 1 if r.lang == "en" else 0
    return {"at": iso(state["checked"]) if state.get("checked") else None, "n": state.get("n") or 0, "left": state.get("left") or 0, "ready": bool(state.get("n")) and not state.get("left"),
            "sources": [{"id": i, **{k: s[k] for k in ("name", "by", "url", "licence", "reviewed", "audio") if k in s}} for i, s in sorties.SOURCES.items()], "forms": {k: v[side] for k, v in FORMATS.items()},
            "tastes": {k: {"label": v["en" if side else "fr"], "theme": v["theme"]} for k, v in reperes.TASTES.items()}, "doors": list(DOORS), "kinds": {door: list(k) for door, k in KINDS.items()},
            "models": list(conseil.MODELS), "tune": conseil.TUNE, "channels": {name: affinites.state(name) for name in affinites.STATE},
            "v": {"calcul": conseil.VERSION, "goûts": reperes.VERSION}}


_KIND = {"film": "film", "serie": "serie", "livre": "livre", "bd": "livre", "ecrivain": "auteur", "chanteur": "artiste", "rappeur": "artiste", "musicien": "artiste", "groupe": "artiste", "musique": "musique",
         "acteur": "acteur", "realisateur": "cineaste", "humoriste": "humour", "artiste_visuel": "peintre", "art": "art", "danseur": "danse", "jeu_video": "jeu"}
_index = {"key": None, "rows": []}


def index(r) -> dict:
    """De quoi reconnaître une référence sans quitter l'appareil : le nom, le genre et quelques mots de chaque page qui dit un goût. Le navigateur cherche dedans ;
    ni le texte collé ni la recherche ne sont envoyés."""
    key = (r.db.name, r.lang, sorties.today().isoformat(), r.db.topics.estimated_document_count())
    if _index["key"] != key:
        rows, seen = [], set()
        for t in r.db.topics.find({"closed": None}, {"titles.fr": 1, "titles.en": 1, "pages.fr.desc": 1, "pages.en.desc": 1, "roles": 1, "section": 1, "category": 1, "closed": 1}):
            if reperes.eligible(t):
                pages, kinds = t.get("pages") or {}, [_KIND[k] for k in t.get("roles") or () if k in _KIND]
                both = [t["titles"].get("fr") or "", t["titles"].get("en") or ""]
                rows.append([t["_id"], both[0], both[1] if both[1] != both[0] else "", kinds[0] if kinds else "", ((pages.get(r.lang) or pages.get("fr") or pages.get("en") or {}).get("desc") or "")[:60]])
                seen.add(t["_id"])
        for qid, who in reperes.NAMES.items():
            if qid not in seen and QID.fullmatch(qid):
                rows.append([qid, who["title"], "", {"musicien": "artiste", "compositeur": "artiste", "oeuvre": "art", "cineaste": "cineaste"}.get(who["kind"], who["kind"]), ""])
                seen.add(qid)
        rows += [[t, v["fr"], v["en"], "gout", ""] for t, v in reperes.TASTES.items()]
        _index.update(key=key, rows=rows)
    return {"rows": _index["rows"]}


def cards(r) -> dict:
    """Les premières cartes à noter. Le navigateur dit celles qu'il a déjà montrées ; le serveur ne garde ni cette liste, ni les réponses."""
    _calm(r, "cards", 20, 60)
    data = r.json()
    if not isinstance(data.get("seed"), str) or not re.fullmatch(r"[a-z0-9]{8,40}", data["seed"]):
        _bad("seed")
    return {"cards": depart.cards(r.db, r.lang, data["seed"], _texts(data.get("seen"), 200, QID, "seen"))}


def recommend(r) -> dict:
    """Jusqu'à trois idées. Rien n'est écrit qui parle de la personne."""
    _calm(r, "ask", 60, 60)
    data = r.json()
    s, mine = session(data.get("s")), memory(r.db, r.account)
    out = advise(r, data, s, mine)
    fresh = sum(c["id"] not in s["shown"] for c in out["cards"])
    if not s["shown"] and not s["acts"]:
        _tally(r.db, out["door"], **{"first": 1, "with_notes": int(bool(out["known"])), "refs": int(bool(s["refs"])), "model_" + out["v"]["model"]: 1})
    _tally(r.db, out["door"], asked=1, empty=int(not out["cards"]), absent=int(bool(out.get("absent"))), shown=fresh, **{"role_" + c["role"]: 1 for c in out["cards"] if c["id"] not in s["shown"]})
    return out


def count(r) -> dict:
    """Un lien ouvert, une idée gardée : un total par porte, sans dire laquelle. Rien d'autre n'en est fait : ce n'est pas un goût, et le classement ne le lit pas."""
    _calm(r, "count", 60, 60)
    data = r.json()
    if data.get("what") not in ("opened", "tempt"):
        _bad("what")
    _tally(r.db, _door(data), **{data["what"]: 1})
    return {"ok": True}


def feedback(r) -> dict:
    """Un geste sur une idée : il rejoint la séance (dans le navigateur), et les idées reviennent refaites. Il ne laisse une trace que si la personne le demande."""
    _calm(r, "ask", 60, 60)
    data = r.json()
    s, mine = session(data.get("s")), memory(r.db, r.account)
    if data.get("undo") is not None:                # « Annuler » : le geste a quitté la liste ; s'il avait été retenu, il est oublié aussi
        if not isinstance(data["undo"], str) or not ID.fullmatch(data["undo"]):
            _bad("undo")
        r.db.myia_memory.update_one({"_id": r.account["_id"]}, {"$pull": {"seen": {"act": data["undo"]}, "lived": {"act": data["undo"]}}})
        if hit(r.db, "myia-undo|" + data["undo"], 1, 86400):
            _tally(r.db, _door(data), undo=1)
        return advise(r, data, s, memory(r.db, r.account))
    act = _act(data.get("act"))
    s["acts"] = [a for a in s["acts"] if a["id"] != act["id"]] + [act]
    if hit(r.db, "myia-act|" + act["id"], 1, 86400):            # un réseau lent peut envoyer deux fois le même geste : il ne compte qu'une fois
        _tally(r.db, _door(data), **{act["do"]: 1, **({"tried_" + act["v"]: 1} if act.get("v") else {}), **({"found" if data["found"] else "knew": 1} if type(data.get("found")) is bool else {})})
    if data.get("keep") is True:
        mine = _keep(r, data, act, mine)
    return advise(r, data, s, mine)


def _door(data: dict) -> str:
    door = data.get("door") or "sortir"
    if door not in DOORS:
        _bad("door")
    return door


def _keep(r, data: dict, act: dict, mine: dict) -> dict:
    """Retenir ce geste, à la demande de la personne et avec son accord."""
    if not (mine.get("may") or {}).get("memory"):
        raise ApiError(403, "myia_memory", "Allumez d'abord la mémoire de MyIA.")
    offer = _sheet(_catalog(r.db, _door(data)), act["card"])
    if not offer:
        return mine
    if act["do"] == "seen":
        field, row = "seen", {"act": act["id"], "key": offer["tkey"], **({"q": offer["q"]} if offer.get("q") else {}), "title": offer["title"][:120], "at": now()}
    elif act["do"] == "tried" and act.get("v"):
        liked = [act["on"]] if act.get("on") else []
        field, row = "lived", {"act": act["id"], "key": offer["tkey"], "title": offer["title"][:120], "v": act["v"], "to": liked, "at": now()}
    else:
        return mine
    r.db.myia_memory.update_one({"_id": r.account["_id"], field + ".act": {"$ne": act["id"]}}, {"$push": {field: {"$each": [row], "$slice": -KEPT}}})
    return memory(r.db, r.account)


def refresh(r) -> dict:
    """Relire un catalogue s'il est temps. L'écran l'appelle après avoir montré ses idées : personne n'attend. Rien sur la personne n'y entre.
    Une petite lecture par appel : l'agenda, un jour de cinéma, ou une page d'ARTE."""
    door = _door(r.json())
    if door in ("maison", "lire", "ecouter"):
        return ecrans.refresh(r.db)
    done = sorties.refresh(r.db, 4.0) if door == "sortir" else {"left": 0, "read": 0}
    if door == "sortir" and not done["left"]:
        myia_ia.fill(r.db)
        affinites.batch(r.db)
    if door == "cinema":
        done = cinema.refresh(r.db, 4.0)
    return {"left": done["left"], "read": done.get("read") or 0}


ROUTES = tuple((method, pattern, who, _when(is_on if function is about else is_open, function)) for method, pattern, who, function in (
    ("GET", r"/api/myia", 0, about),
    ("GET", r"/api/myia/index", 1, index),
    ("GET", r"/api/myia/preferences", 1, preferences),
    ("PUT", r"/api/myia/preferences", 1, set_preferences),
    ("DELETE", r"/api/myia/preferences", 1, clear),
    ("POST", r"/api/myia/cards", 1, cards),
    ("POST", r"/api/myia/recommend", 1, recommend),
    ("POST", r"/api/myia/feedback", 1, feedback),
    ("POST", r"/api/myia/count", 1, count),
    ("POST", r"/api/myia/refresh", 1, refresh),
))
