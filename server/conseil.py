"""Le calcul de MyIA : d'un catalogue et de quelques goûts à trois idées. Ni base de données, ni réseau, ni compte : les mêmes entrées donnent toujours
le même résultat, et chacun peut le refaire.

Le barème, publié ici et versionné (VERSION) :

  force  = poids du geste × proximité du lien × confiance du lien × décroissance
  G      = le meilleur gain parmi 0, un indice seul (0,30 × A) et une paire d'indices (0,30 × A + 0,20 × B, avec A ≥ B)
  score  = 0,60 × C + 0,40 × Q + G − 0,35 × N − 0,18 × R + correction de séance

  C  part des envies du moment satisfaites. Sans envie dite, la même valeur pour tout le monde
  Q  qualité de la fiche : confirmée quand, complète ou non, prouvée comment, accessible ce soir ou à vérifier. Jamais un paiement, un clic, une popularité
  N  ce que la personne a dit ne pas aimer, pour ce qui en est tout proche. Ni le genre, ni le créateur
  R  ressemblance avec une idée déjà retenue

Une limite (le jour, le prix, l'âge, la distance, la durée, la version) n'entre pas dans le score : elle écarte. Elle vaut pour toutes les idées, d'où qu'elles
viennent. Une œuvre à regarder, à lire ou à écouter peut avoir plusieurs offres (offres.py) : elle est possible dès que l'une d'elles convient, et ne compte
qu'une fois, quel que soit leur nombre.

Garder une idée, ouvrir son lien : cela ne dit pas un goût, et ne change rien au classement. « Plus comme ça » en dit un, pour la séance ; avoir aimé après
avoir essayé en dit un plus fort (MORE).

Deux façons de choisir, avec le même barème (MODELS) :
  temoin    le barème seul, place après place. C'est la référence : tout ce qu'on ajoute se mesure contre lui, et on y revient si un ajout échoue
  renforce  le même score, et douze règles de plus. Un goût déjà servi compte moins pour la place suivante : chacun de ses goûts a sa chance.
            Une idée qui sert un goût dit passe devant une idée qui n'en sert aucun ; la troisième d'un même goût, seulement si elle apporte autre
            chose que les deux premières. « Moins de X » est tenu : aucune idée de X tant qu'il en reste une autre. Pas deux idées au même endroit,
            et des formats variés. Une envie va d'abord à ce qui en parle vraiment, et de deux envies, celle qui n'a rien eu passe devant. Sans goût dit,
            ce qui s'adresse à tout le monde passe devant un cours ou un atelier, et ce qui porte un nom connu du lexique passe un peu devant : on juge
            mieux ce qu'on reconnaît. Voir n'est pas faire : aimer un peintre ne dit pas qu'on veut peindre, un atelier passe donc après une exposition,
            sauf si on demande un atelier. Un goût évoqué au détour d'une phrase compte moins que le sujet de la sortie, et aimer un musicien mène
            d'abord à un concert. Des idées presque à égalité (SWAY) sont départagées au hasard de la séance : tout le monde ne reçoit pas les trois
            mêmes. Et les trois ne viennent pas du même éditeur ou du même diffuseur, quand un autre convient.
Les pistes collectives (affinites.py) n'ajoutent rien au score : elles peuvent proposer la troisième place, jamais plus (choose).
"""
from __future__ import annotations

import hashlib
import heapq
import math
from collections import Counter, defaultdict

from . import offres, reperes, sorties
from .priorites import DISCOVERY

VERSION = "1.1"
PLACES = 3
C, Q, ONE, TWO, N, R = 0.60, 0.40, 0.30, 0.20, 0.35, 0.18
STEP = 0.18                     # la correction de séance : 0,18 × (P − M) / (1 + P + M)
CHOSEN = (0.85, 0.75, 0.65, 0.55, 0.45)         # des centres d'intérêt rangés dans l'ordre ; sans ordre, 0,85 chacun
LIKED = {10: 1.0, 3: 0.65}                      # une note de goût, ou un « j'aime » confirmé (0,65)
HATED = {-10: 0.70, -3: 0.35}                   # sur ce qui en est tout proche seulement
MORE = {"more": 0.65, "tried": 1.0}             # dans la séance : « plus comme ça », et une idée essayée qui en valait la peine
COMMON = 0.5                                    # un goût, un format ou un lieu présent dans plus de la moitié des idées possibles ne distingue rien : ni question, ni « moins de »
VAGUE = 0.5                                     # la rareté sous laquelle un genre ne sert plus l'envie d'un nom, et ne se propose plus en « moins de »
NEWS = 0.20                                     # un ▲ sur un article culturel : ce total, partagé entre ses thèmes
HALF = {"note": 180, "news": 4}                 # demi-vie, en jours ; un ▲ disparaît après NEWS_DAYS
NEWS_DAYS = 7
SERVED, TWICE, SAID, ELSE = 0.6, 2, 0.2, 0.5     # façon « renforce » : ce que vaut encore un goût déjà servi par une idée retenue ; combien d'idées un goût fait
                                                # passer devant le reste, sans condition ; la force qu'il faut pour cela ; et la ressemblance qu'une troisième ne dépasse pas
AKIN = 0.15                                     # façon « renforce » : l'envie d'un nom sans fiche, servie par son genre. Autant qu'un « j'aime », pas plus
FAINT = 0.12                                    # un lien plus lâche entre un goût et une œuvre ne vaut pas une raison
LIKE = 0.35                                     # « plus comme ça », pour une œuvre : ce que vaut le même genre de lecture, d'écoute ou de programme (Desk, kinds)
CITED = 0.7                                     # l'envie d'un nom, servie par une œuvre qui ne fait que le citer
FAMILIAR, CROWD = 0.03, 30                      # façon « renforce », sans goût ni envie : un nom du lexique dans la fiche, pour la première idée seulement, et s'il y en a
                                                # au moins CROWD à se partager cette place : sinon, tout le monde recevrait les mêmes
ALONE = 0.08                                    # façon « renforce » : une troisième œuvre du même éditeur ou du même diffuseur passe après celle d'un autre, si elle convient aussi
SWAY = 0.06                                     # façon « renforce » : la part du hasard de la séance. Deux idées plus proches que cela se valent
PASSING = 0.7                                   # façon « renforce » : ce que vaut un goût qu'une fiche évoque seulement (fit)
DOING = 0.5                                     # façon « renforce » : ce que vaut, pour un atelier, le goût de ce qu'on regarde ou qu'on écoute (WORKS)
BROAD = 0.25                                    # un grand centre d'intérêt (« musique ») rejoint une fiche par un de ses genres
TRUST = {"ia": 0.9, "texte": 0.8}               # la confiance d'un lien : lu par l'IA, preuve vérifiée ; répété dans le texte seulement. 1 s'il est écrit par la
                                                # source, dans le titre ou dans le chapeau
MODELS = ("temoin", "renforce")
# Les goûts où l'on aime d'abord ce que d'autres ont fait : un tableau, un film, un concert, un roman. La cuisine, le sport ou l'écriture se pratiquent.
WORKS = {t for t, v in reperes.TASTES.items() if v["theme"] in ("arts", "cinema", "series", "musique", "livres")} - {"artisanat", "ecriture", "latines", "karaoke"}

# Là où un goût se vit d'abord : on écoute un musicien en concert avant d'aller à une conférence sur lui.
HOME = {"musique": {"concert", "musical", "fete", "festival"}, "cinema": {"projection", "festival"}}

# Ce que chacun peut régler, et entre quelles bornes. La valeur du milieu est celle du barème.
TUNE = {"decouverte": (0, 20, 30), "variete": (0, 1, 2), "gouts": (0, 1, 2)}


def tuned(given) -> dict:
    """Les réglages, ramenés dans leurs bornes."""
    given = given if isinstance(given, dict) else {}
    out = {}
    for name, (low, usual, high) in TUNE.items():
        value = given.get(name, usual)
        out[name] = value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else usual
    out["decouverte"] = min(DISCOVERY, key=lambda d: abs(d - out["decouverte"]))
    return out


# ---------------------------------------------------------------- les indices

def fade(days: float, half) -> float:
    return 2 ** (-max(0.0, days) / half) if half else 1.0


def clue(kind: str, ref: str, weight: float, paths: dict, label: str = "", days: float = 0.0, own: bool = True, how: str = "") -> dict:
    """Un geste, et par où il rejoint une fiche. paths : {goût ou numéro: proximité au plus} ; None : celle que dit la fiche.
    own : un goût dit explicitement. Un ▲ n'en est pas un."""
    return {"id": kind + ":" + ref, "kind": kind, "ref": ref, "weight": weight, "paths": paths, "label": label, "own": own, "how": how,
            "fade": fade(days, HALF.get(kind))}


def liked(ref: str, topic, note, days: float = 0.0, kind: str = "note", label: str = "", kept: bool = False):
    """Un goût dit sur une page d'Opidia ou sur un repère. note : −10 à +10, ou « like » pour un « j'aime » confirmé, sans note.
    topic : ce que la page dit (reperes.of_topic). kept : gardé exprès dans les réglages, il ne s'efface pas avec le temps."""
    if note in HATED:
        return {"id": kind + ":" + ref, "kind": kind, "ref": ref, "bad": HATED[note], "label": label, "themes": [t for t, how, _ in topic if how == "theme"]}
    weight = LIKED.get(note, LIKED[3] if note == "like" else 0)
    if not weight or not topic:
        return None
    paths = {}
    for to, how, _ in topic:
        most = {"direct": None, "createur": 0.60, "theme": reperes.THEME, "genre": reperes.GENRE}[how]
        if to not in paths or most is None or paths[to] is not None and most > paths[to]:
            paths[to] = most
    return clue(kind, ref, weight, paths, label, 0.0 if kept else days)


def news(ref: str, themes: list, days: float, label: str = ""):
    """Un ▲ sur un article : un petit signe, partagé entre ses thèmes, et vite oublié. Il ne veut pas dire « j'aime »."""
    if days > NEWS_DAYS or not themes:
        return None
    return clue("news", ref, NEWS / len(themes), {t: reperes.THEME for t in themes}, label, days, own=False)


def lived(what: str, label: str = "") -> dict:
    """Ce qui a plu dans une idée suivie, dit par la personne. Un goût ou un nom rejoint une fiche comme une note de +10 ; un lieu, comme un sujet traité ;
    un format, comme un genre."""
    return clue("lived", what, 1.0, {what: {"l:": reperes.THEME, "f:": reperes.GENRE}.get(what[:2])}, label)


def interests(ids: list, ordered: bool) -> list:
    """Des centres d'intérêt choisis : grands (« t:musique ») ou précis (« jazz »)."""
    out = []
    for rank, taste in enumerate(ids[:12]):
        weight = (CHOSEN[rank] if rank < len(CHOSEN) else 0) if ordered else CHOSEN[0]
        if weight:
            out.append(clue("choice", taste, weight, {taste: reperes.THEME if taste in reperes.TASTES else BROAD}, taste))
    return out


def one_voice(clues: list) -> list:
    """Un même sujet ne parle qu'une fois. Ce qu'on dit après l'avoir vécu passe devant une note, une note devant un « j'aime » importé ; et une dépêche reprise
    cinq fois est une dépêche."""
    order, best = {"lived": 0, "more": 0, "note": 1, "grid": 2, "import": 3, "choice": 4, "news": 5}, {}
    for c in clues:
        if c and (c["ref"] not in best or order[c["kind"]] < order[best[c["ref"]]["kind"]]):
            best[c["ref"]] = c
    return list(best.values())


# ---------------------------------------------------------------- ce qu'une fiche a de proche

def spot(offer: dict) -> str:
    """D'où vient une idée, sous la forme qui se compare : le lieu d'une sortie, l'émission d'un épisode, le réalisateur d'un film. La chaîne qui diffuse un programme
    n'en dit rien. Écrit une fois sur la fiche : le classement le demande des milliers de fois."""
    if "_spot" not in offer:
        offer["_spot"] = reperes.key((offer.get("place") or {}).get("name") or offer.get("show") or offer.get("author") or ("" if "offers" in offer else offer.get("by")))
    return offer["_spot"]


def links(offer: dict) -> dict:
    """{goût ou numéro: proximité × confiance}, avec les grands centres d'intérêt. Dans un catalogue d'œuvres, × ce que ce goût y a de rare (oeuvres.rarity)."""
    if "_near" not in offer:
        rare = offer.get("rare") or {}
        near = {to: p * TRUST.get(offer.get("why", {}).get(to, {}).get("by"), 1) * rare.get(to, 1) for to, p in offer["near"].items()}
        for to in list(near):
            if to in reperes.TASTES:
                near["t:" + reperes.TASTES[to]["theme"]] = BROAD
        offer["_near"] = near
        offer["_set"] = frozenset(offer["near"]) | {"f:" + offer["form"], "l:" + spot(offer)[:90]}
        # Ce qui fait ressembler une idée à une autre : ni l'œuvre elle-même, ni qui y joue.
        offer["_core"] = frozenset(to for to in offer["near"] if "offers" not in offer or offer["why"][to]["role"] not in ("oeuvre", "joue")) or frozenset(offer["near"])
    return offer["_near"]


def reach(offer: dict, c: dict) -> tuple:
    """(proximité, par quoi) : le chemin le plus direct d'un indice à une fiche. Pour « plus comme ça », tous les chemins comptent : deux fiches qui se
    ressemblent par l'auteur et par le genre sont plus proches que par l'auteur seul."""
    near, best, apart = links(offer), (0.0, ""), 1.0
    for to, most in c["paths"].items():
        if to in near:
            p = near[to] if most is None else min(near[to], most)
        else:
            p = most if to[:2] in ("l:", "f:") and to in offer["_set"] else 0
        apart *= 1 - p
        if p > best[0]:
            best = (p, to)
    if c["kind"] == "more":
        best = (0.0 if c["ref"] == offer["_id"] else 1 - apart, best[1])          # une fiche n'est pas sa propre raison
    return best if best[0] >= FAINT or "offers" not in offer else (0.0, "")


def force(offer: dict, c: dict) -> tuple:
    p, by = reach(offer, c)
    return c["weight"] * p * c["fade"], by


def forces(offer: dict, clues: list) -> list:
    """[(force, par quoi, indice)] pour tous les goûts qui rejoignent cette fiche."""
    out = []
    for c in clues:
        if "bad" not in c:
            f, by = force(offer, c)
            if f > 0:
                out.append((f, by, c))
    return out


def _apart(a: str, b: str) -> bool:
    """Deux choses différentes ? « Arts » et « photo » n'en font qu'une : la photo est déjà dans les arts."""
    inside = lambda broad, taste: broad[:2] == "t:" and reperes.TASTES.get(taste, {}).get("theme") == broad[2:]
    return a != b and not inside(a, b) and not inside(b, a)


def gain(found: list, served: Counter = None) -> tuple:
    """(G, [indices qui comptent], [par quoi]). Une paire demande deux gestes sur deux choses différentes, dont au moins un goût dit : deux ▲ ne suffisent jamais.
    served : les goûts déjà servis par une idée retenue ; chacun compte alors moins (façon « renforce »)."""
    if not found:
        return 0.0, [], []
    if served:
        found = [(f * SERVED ** served[by], by, c) for f, by, c in found]
    found = sorted(found, key=lambda x: (-x[0], x[2]["id"]))[:8]
    best, used = ONE * found[0][0], [found[0]]
    for i, a in enumerate(found):
        for b in found[i + 1:]:
            if a[2]["ref"] != b[2]["ref"] and (a[2]["own"] or b[2]["own"]) and ONE * a[0] + TWO * b[0] > best + 1e-12 and _apart(a[1], b[1]):
                best, used = ONE * a[0] + TWO * b[0], [a, b]
    return best, [x[2] for x in used], [x[1] for x in used]


def against(offer: dict, clues: list) -> float:
    """N : le plus fort « je n'aime pas » qui touche cette fiche de tout près. Ni le genre, ni le créateur d'une œuvre n'aimée."""
    near = offer["near"]
    return max([c["bad"] for c in clues if "bad" in c and (near.get(c["ref"], 0) >= 0.40 or any(t in near for t in c["themes"]))] or [0.0])


def hated(offer: dict, clues: list) -> bool:
    """La chose elle-même, notée −3 ou −10 : elle n'est pas proposée."""
    return any("bad" in c and offer["near"].get(c["ref"], 0) >= 1 for c in clues)


# ---------------------------------------------------------------- la qualité d'une fiche

# Ce qu'une fiche complète dit, selon son format. Publié : personne ne peut acheter une meilleure place.
USEFUL = {"any": ("prix", "debut", "lieu", "acces", "lien"), "expo": ("prix", "fin", "lieu", "acces", "lien")}


def _says(offer: dict, what: str) -> bool:
    price = offer.get("price") or {}
    slots = next(iter(offer.get("days", {}).values()), [(None, None)])
    return {"prix": lambda: price.get("free") or "full" in price, "debut": lambda: slots[0][0] is not None, "fin": lambda: slots[0][1] is not None,
            "lieu": lambda: bool(offer["place"].get("name") and offer["place"].get("zip")), "acces": lambda: bool(offer.get("book")), "lien": lambda: bool(offer.get("url"))}[what]()


def quality(offer: dict, hours: float = 0.0) -> float:
    """Q : la moyenne de trois choses, de quatre pour une œuvre qui a des offres. hours : depuis quand la source l'a confirmée."""
    if "_proof" not in offer:
        proof = {"ville": 1.0, "titre": 1.0, "chapeau": 0.9, "texte": 0.8, "ia": 0.8, "source": 1.0}
        offer["_proof"] = max([proof.get(x.get("by"), 0.8) for x in offer.get("why", {}).values()] or [0.7])
    fresh = 1.0 if hours <= 24 else 0.9 if hours <= 72 else 0.6
    if "offers" in offer:
        return offres.quality(offer, fresh, offer["_proof"])
    if "_full" not in offer:
        useful = USEFUL["expo" if offer["form"] == "expo" else "any"]
        offer["_full"] = sum(_says(offer, u) for u in useful) / len(useful)
    return (fresh + offer["_full"] + offer["_proof"]) / 3


# ---------------------------------------------------------------- les limites

LEFT_MIN = 60           # minutes à passer au moins dans une exposition avant qu'elle ferme
SOON = 30               # aujourd'hui, il faut le temps d'y aller : en minutes, avant qu'une séance commence comme avant d'entrer dans une exposition


def seance(offer: dict, ask: dict, moment: tuple):
    """La première séance qui convient : {"day", "start", "end"}. None si aucune. moment : (jour, minutes) à Paris, maintenant."""
    today, now = moment
    lasting = offer["form"] in sorties.LASTING
    first, before, done = ask.get("from"), ask.get("before"), ask.get("done")
    for day in ask.get("days") or sorted(offer["days"]):
        if day < today:
            continue
        for start, end in offer["days"].get(day, ()):
            if start is None:                       # le jour est sûr, l'heure non : trop peu pour aujourd'hui, ou pour qui a demandé une heure
                if day == today or first is not None or before is not None or done is not None:
                    continue
                return {"day": day, "start": None, "end": None}
            open_from = max(start, now + SOON if day == today else 0, first or 0) if lasting else start
            if lasting and end is not None:
                if end - open_from < LEFT_MIN or before is not None and open_from > before:
                    continue
            elif day == today and start < now + SOON or first is not None and start < first or before is not None and start > before:
                continue
            if (ask.get("age") or 99) < 12 and start > LATE and for_kids(offer) < 1:
                continue
            if done is not None and (end is None and not lasting or end is None or (open_from + LEFT_MIN if lasting else end) > done):
                continue
            return {"day": day, "start": start, "end": end}
    if not ask.get("days") and not offer["days"] and offer.get("till", "") >= today and first is None and before is None and done is None:
        return {"day": max(today, offer.get("since") or today), "start": None, "end": None, "till": offer["till"]}
    return None


LATE = 20 * 60 + 30      # avec un enfant : rien qui commence après, sauf ce qui est fait pour les enfants


def for_kids(offer: dict) -> float:
    """Avec un enfant, ce qui est pensé pour les enfants passe devant ce qui les accepte."""
    who = set((offer.get("ages") or {}).get("who") or ())
    return 1.0 if "Enfants" in offer.get("tags", ()) or who and not who & {"jeunes", "adultes"} else 0.5


def old_enough(offer: dict, age) -> bool:
    """age : celui du plus jeune, s'il y a un enfant. Sans enfant : ce qui n'est fait que pour les enfants n'est pas proposé."""
    ages = offer.get("ages") or {}
    who, low, high = set(ages.get("who") or ()), ages.get("min", 0), ages.get("max", 200)
    if age is None:
        return (not who or "adultes" in who) and high >= 18
    if age < 12 and for_kids(offer) < 1 and offer["form"] == "fete":
        return False
    group = "tout-petits" if age < 3 else "enfants" if age < 12 else "jeunes" if age < 18 else "adultes"
    return bool(who) and low <= age <= high and (group in who or group == "tout-petits" and "enfants" in who and low <= age)


def refusals(offer: dict, ask: dict, moment: tuple) -> set:
    """Les limites que cette fiche ne tient pas, ou qu'on ne peut pas vérifier. Vide : elle est possible."""
    out = set()
    if offer.get("off"):
        return {"off"}
    if "offers" in offer:
        return offres.refusals(offer, ask, moment)
    cap, price = ask.get("cap"), offer.get("price") or {}
    if cap is not None and not price.get("free") and not (cap > 0 and "full" in price and price["full"] <= cap and not price.get("note")):
        out.add("prix")
    if not old_enough(offer, ask.get("age")):
        out.add("age")
    if ask.get("near") and ask.get("km") is not None:
        km = sorties.far(offer, ask["near"])
        if km is None or km > ask["km"]:
            out.add("loin")
    if ask.get("nobook") and offer.get("book") != "no":
        out.add("reservation")
    if ask.get("pmr") and offer.get("pmr") != 1 or ask.get("lsf") and not offer.get("lsf"):
        out.add("acces")
    if ask.get("form") and offer["form"] not in ask["form"]:
        out.add("format")
    if not seance(offer, ask, moment):
        hours = any(ask.get(k) is not None for k in ("from", "before", "done"))
        out.add("heure" if hours and seance(offer, {**ask, "from": None, "before": None, "done": None}, moment) else "jour")
    return out


STEPS = {"prix": (5, 10, 15, 20, 30, 40, 60, 100, 1000), "loin": tuple(range(1, 13)), "duree": (5, 15, 30, 45, 60, 90, 120, 180, 240, 300, 360, 420, 480, 600, 720, 1440)}


def relax(offers: list, ask: dict, moment: tuple):
    """Quand il manque des idées : la seule limite à desserrer, celle qui en ouvre le plus. {"what", "n", "to"} ou None. « to » : la nouvelle limite, juste assez
    large pour trois idées ; « n » : ce qu'elle ouvre vraiment."""
    alone = defaultdict(dict)               # {limite: {série: ce qu'elle demande}}
    for o in offers:
        bad = refusals(o, ask, moment)
        if len(bad) == 1:
            (what,) = bad
            need = offres.need(o, what, ask, moment) if "offers" in o else {"prix": lambda: (o.get("price") or {}).get("full"), "loin": lambda: sorties.far(o, ask["near"])}.get(what, lambda: 0)()
            if need is not None:
                alone[what][o["group"]] = min(need, alone[what].get(o["group"], need))
    for never in ("off", "age", "acces", "sujet"):  # l'âge d'un enfant, un accès en fauteuil, un sujet sensible ne sont pas des limites qu'on desserre
        alone.pop(never, None)
    if not alone:
        return None
    # Changer de jour en dernier : quelqu'un qui cherche pour samedi cherche pour samedi.
    what, needs = max(alone.items(), key=lambda x: (x[0] != "jour" and len(x[1]) >= PLACES, len(x[1]), x[0]))
    if what not in STEPS:
        return {"what": what, "n": len(needs)}
    enough = sorted(needs.values())[min(PLACES, len(needs)) - 1]
    to = next((x for x in STEPS[what] if x >= enough), math.ceil(enough))
    return {"what": what, "n": sum(v <= to for v in needs.values()), "to": to}


# ---------------------------------------------------------------- les gestes de la séance

# La carte s'en va pour la séance. « Autre idée » : toute sa série avec elle, sinon la suivante lui ressemblerait ; d'un auteur ou d'une émission, seulement ce
# livre ou cet épisode (leave). « Déjà vue », « J'ai essayé » : cette œuvre seulement, ses voisines restent.
LEAVE = {"other": "group", "seen": "work", "tried": "work"}
MOTIVES = {"more": 1, "less": -1}


def corrections(acts: list) -> list:
    """[(aspect, correction, rang du dernier geste)] : une réponse par carte et par aspect, la dernière fait foi."""
    last = {}
    for rank, act in enumerate(acts):
        if act.get("on") and act["do"] in MOTIVES:
            last[(act.get("card") or "", act["on"])] = (MOTIVES[act["do"]], rank)
    by = defaultdict(list)
    for (_, aspect), (way, rank) in last.items():
        by[aspect].append((way, rank))
    out = []
    for aspect, ways in by.items():
        p, m = sum(w > 0 for w, _ in ways), sum(w < 0 for w, _ in ways)
        out.append((aspect, STEP * (p - m) / (1 + p + m), max(r for _, r in ways)))
    return out


def praised(acts: list, by_id: dict, common, kinds=()) -> list:
    """« Plus comme ça », et une idée essayée qui en valait la peine : la fiche entière devient un goût de la séance, par tout ce qu'elle a de particulier.
    common : ce que presque tout le catalogue partage. kinds : les formats qui vont ensemble, pour une œuvre ; un roman appelle un roman plutôt qu'un
    traité. Garder une idée ou l'ouvrir n'y entre pas."""
    out = {}
    for act in acts:
        good = act["do"] == "more" and not act.get("on") or act["do"] == "tried" and act.get("v") == "yes"
        offer = by_id.get(act.get("card") or "")
        if good and offer:
            paths = {to: near for to, near in offer["near"].items() if to not in common and offer.get("why", {}).get(to, {}).get("role") != "oeuvre"}
            if kinds:
                for who in [to for to in paths if offer["why"][to]["role"] == "createur"]:          # ce qu'on sait de son auteur : Sartre, la philosophie
                    paths.update({t: max(reperes.GENRE, paths.get(t, 0)) for t in reperes.NAMES.get(who, {}).get("tastes", ()) if t not in common})
                paths.update({"f:" + f: LIKE for kind in kinds if offer["form"] in kind for f in kind if "f:" + f not in common})
            if act.get("on"):                           # elle a dit ce qui lui a plu : cela seulement
                paths = lived(act["on"])["paths"]
            if paths:
                out[offer["_id"]] = clue("more", offer["_id"], max(MORE[act["do"]], out.get(offer["_id"], {}).get("weight", 0)), paths, offer["title"])
    return list(out.values())


def corrected(offer: dict, fixes: list) -> float:
    """La correction qui s'applique : la plus forte, puis la plus récente."""
    mine = [(abs(v), rank, v) for aspect, v, rank in fixes if touches(offer, aspect)]
    return max(mine)[2] if mine else 0.0


def vague(offer: dict, taste: str) -> bool:
    """Un genre que trop d'œuvres du même catalogue partagent : tout roman est de la littérature. Un essai dont c'est le sujet n'est pas dans ce cas."""
    return (offer.get("rare") or {}).get(taste, 1) < VAGUE and offer["why"][taste].get("why") == "genre"


def touches(offer: dict, aspect: str) -> bool:
    """aspect : un goût, un nom, un format (« f:concert »), un grand centre d'intérêt (« t:musique »), un lieu (« l:le centquatre »)."""
    return aspect in links(offer) or aspect in offer["_set"]


def central(offer: dict, taste: str) -> float:
    """À quel point une fiche parle de ce goût : 1 s'il est dans le titre ou s'il est seul, moins quand il est cité parmi beaucoup d'autres."""
    by = offer.get("why", {}).get(taste, {}).get("by")
    if by == "titre":
        return 1.0
    if "offers" in offer:                           # le genre d'une œuvre est dit par son catalogue : un policier qui est aussi un drame reste un policier
        rare = offer.get("rare") or {}
        return TRUST.get(by, 1) / max(1, sum(to in reperes.TASTES and rare.get(to, 1) >= VAGUE for to in offer["near"])) ** 0.25
    return TRUST.get(by, 1) / max(1, sum(to in reperes.TASTES for to in offer["near"])) ** 0.5


def fit(offer: dict, tastes) -> int:
    """Ce que vaut une fiche pour un goût : 2, il en est le sujet, et c'est le bon format ; 1, il en est l'un des sujets ; 0, il est évoqué en passant."""
    best = 0.0
    for t in tastes:
        if t in reperes.TASTES:
            home = None if "offers" in offer else HOME.get(reperes.TASTES[t]["theme"])
            told = 1.0 if offer.get("why", {}).get(t, {}).get("by") == "ville" else central(offer, t)          # une étiquette de l'agenda dit le sujet
            best = max(best, told * (1 if not home or offer["form"] in home else 0.5))
        else:
            best = 1.0                              # l'artiste ou l'œuvre même
    return (best >= 0.45) + (best >= 0.9)


# ---------------------------------------------------------------- noter toutes les idées possibles

def _shuffle(seed: str, ref: str) -> int:
    """Un ordre au hasard, stable pendant la séance, sans rien savoir de la personne."""
    return int.from_bytes(hashlib.blake2b((seed + "|" + ref).encode(), digest_size=6).digest(), "big")


# Sans goût dit, ce qui suppose déjà un goût précis passe un peu après : un cours de badminton ne convient pas à tout le monde, une exposition presque.
FOR_SOME = {"sport", "atelier", "jeu", "lecture", "conference", "loisir"}


class Desk:
    """Une demande : le catalogue possible, les goûts, les gestes. Tout ce qui suit s'en sert.

    wants : les envies du moment (goût, nom, format). seeks : ce que la personne voudrait découvrir, sans l'aimer déjà.
    kin : {nom: ses goûts}, pour une envie qui n'a pas de sortie à elle. hidden : les œuvres déjà vues, si elle a demandé qu'on s'en souvienne.
    shown : les idées déjà montrées dans la séance. hours : depuis quand le catalogue est confirmé. kinds : [(formats qui vont ensemble)], pour des œuvres."""

    def __init__(self, offers, ask, clues, acts=(), wants=(), seeks=(), seed="", model="renforce", tune=None, moment=None, hours=0.0, hidden=(), shown=(), kin=None, kinds=()):
        self.ask, self.acts, self.seed, self.model = ask, list(acts), seed, model if model in MODELS else "renforce"
        self.wants, self.seeks, self.tune, self.kin = list(wants), list(seeks), tuned(tune), kin or {}
        self.moment, self.hours, self.shown, self._luck = moment, hours, set(shown), {}
        self.clues = one_voice(clues)
        self.fixes = corrections(self.acts)
        by_id, hidden = {o["_id"]: o for o in offers}, set(hidden)
        leaves = lambda o, what: o.get("leave") or o["group"] if what == "group" else o["work"]
        self.gone = {leaves(by_id[a["card"]], LEAVE[a["do"]]) for a in self.acts if a["do"] in LEAVE and a.get("card") in by_id} | {o["work"] for o in offers if o["tkey"] in hidden or o.get("q") and o["q"] in hidden}
        self.rated = {c["ref"] for c in self.clues if c["kind"] in ("note", "grid", "import")} - set(self.wants)
        self.offers = [o for o in offers if self._open(o) and not refusals(o, ask, moment)]
        count = Counter(to for o in self.offers for to in o["near"])
        count.update("f:" + o["form"] for o in self.offers)
        count.update("l:" + spot(o)[:90] for o in self.offers)
        self.works = "offers" in next(iter(offers), {})                    # des œuvres, et non des sorties
        self.common = {to for to, n in count.items() if n > COMMON * len(self.offers)} if self.works else set()
        self.clues += praised(self.acts, by_id, self.common, kinds)
        self.patterns = {a["card"] for a in self.acts if a["do"] == "more" and not a.get("on") and a.get("card")}          # « plus comme ça » : des modèles
        self._settle()

    def _open(self, o: dict) -> bool:
        """Ni écartée dans la séance, ni déjà vue, ni notée −3 ou −10 elle-même. Un film ou un livre déjà noté est connu : il n'est pas proposé non plus, sauf si on le demande."""
        known = "offers" in o and any(o["near"].get(q, 0) >= 1 and o["why"][q]["role"] == "oeuvre" for q in self.rated)
        return o.get("leave") not in self.gone and o["group"] not in self.gone and o["work"] not in self.gone and not known and not hated(o, self.clues)

    def near_miss(self, offers) -> list:
        """Ce qui répond à ses envies, limites mises à part : de quoi dire quelle limite desserrer."""
        return [o for o in offers if self._open(o) and self.themed(o)]

    def _settle(self) -> None:
        """Des envies choisies bornent les idées ; les goûts lus dans des notes les classent, sans borner. Des centres d'intérêt bornent les sorties ; pour une
        œuvre, ils classent : aimer le sport et la musique ne veut pas dire ne lire que des livres de sport et de musique. Ce qu'on vient de demander « moins » ne borne plus rien."""
        self.less = {a for a, v, _ in self.fixes if v < 0}
        self.chosen = [c for c in self.clues if c["kind"] == "choice" and c["ref"] not in self.less and not self.works]
        self.picked = bool(self.chosen or [w for w in self.wants if w not in self.less])
        self.new = not (self.clues or self.wants or self.seeks)
        self.named = self.new and len({o["group"] for o in self.offers if _named(o) and quality(o, self.hours) >= 0.64}) >= CROWD
        self.said = frozenset(self.wants + self.seeks) | {to for c in self.clues if "bad" not in c for to in c["paths"]} | self.common if self.works else frozenset()
        self._base, self._found, self._alone, self._order = {}, {}, {}, {}

    def but(self, **changes) -> "Desk":
        """La même demande avec une chose de changée, sans refaire le tri du catalogue."""
        other = Desk.__new__(Desk)
        other.__dict__.update({**self.__dict__, **changes})
        other._settle()
        return other

    def luck(self, o: dict) -> int:
        """Ce qui départage deux idées à égalité : le hasard de la séance, le même du début à la fin. Un cours de vingt leçons a une chance, pas vingt,
        et on y entre par la première."""
        if o["_id"] not in self._luck:
            self._luck[o["_id"]] = (_shuffle(self.seed, o["group"]), o.get("first") or 0, _shuffle(self.seed, o["_id"])) if self.works else _shuffle(self.seed, o["_id"])
        return self._luck[o["_id"]]

    def wanted(self, o: dict, want: str) -> float:
        """Une envie est-elle satisfaite ? Un nom sans sortie à lui l'est à moitié par une sortie de son genre.
        Façon « renforce » : une fiche qui parle surtout de cette envie passe avant une fiche qui l'a parmi dix autres sujets."""
        if touches(o, want):
            if self.works and o["near"].get(want, 1) < reperes.NEAR["sujet"] and want not in reperes.TASTES:
                return CITED                        # sa présentation le cite, elle n'en parle pas vraiment
            return 1.0 if self.model == "temoin" or want not in reperes.TASTES else 0.5 + 0.5 * central(o, want) * self.watch(o, want)
        return (0.5 if self.model == "temoin" else AKIN) if self.akin(o, want) else 0.0

    def akin(self, o: dict, want: str) -> str:
        """Le genre par lequel une fiche répond à l'envie d'un nom qu'elle ne porte pas."""
        return "" if touches(o, want) else next((t for t in self.kin.get(want) or reperes.NAMES.get(want, {}).get("tastes") or () if t in o["near"] and not vague(o, t)), "")

    def watch(self, o: dict, taste: str) -> float:
        """Voir n'est pas faire : DOING pour un atelier, quand le goût dit est celui d'œuvres et que personne n'a parlé d'atelier."""
        plain = self.model == "temoin" or o["form"] != "atelier" or taste not in WORKS or "f:atelier" in self.wants or any(c["ref"] == "f:atelier" for c in self.clues)
        return 1.0 if plain else DOING

    def base(self, o: dict) -> float:
        """La part du score qui ne dépend pas des autres idées, sans G."""
        if o["_id"] not in self._base:
            soft = [self.wanted(o, w) for w in self.wants + self.seeks] + ([for_kids(o)] if (self.ask.get("age") or 99) < 13 and "offers" not in o else [])
            soft += [1.0 if o["match"] == "titre" else 0.7] if o.get("match") else []          # un sujet cherché : le titre en parle, ou seulement le sous-titre
            context = sum(soft) / len(soft) if soft else 1.0
            self._base[o["_id"]] = C * context + Q * quality(o, self.hours) - N * against(o, self.clues) + corrected(o, self.fixes) + (SWAY * _shuffle(self.seed + "~", o["group"]) / 2 ** 48 if self.model == "renforce" else 0)
        return self._base[o["_id"]]

    def found(self, o: dict) -> list:
        if o["_id"] not in self._found:
            self._found[o["_id"]] = [(f * self.watch(o, by) * (1.0 if self.model == "temoin" or fit(o, [by]) else PASSING), by, c) for f, by, c in forces(o, self.clues)]
        return self._found[o["_id"]]

    def alone(self, o: dict) -> float:
        """Le score d'une fiche sans regarder les autres."""
        if o["_id"] not in self._alone:
            self._alone[o["_id"]] = self.base(o) + gain(self.found(o))[0]
        return self._alone[o["_id"]]

    def themed(self, o: dict) -> bool:
        """Dans ce que la personne a choisi ?"""
        return not self.picked or any(self.wanted(o, w) for w in self.wants if w not in self.less) or any(reach(o, c)[0] for c in self.chosen)


def _named(o: dict) -> bool:
    """Cette fiche porte-t-elle un nom que beaucoup reconnaissent ? D'une œuvre, un nom du lexique ; d'une sortie, n'importe quelle page."""
    return any(to[0] == "Q" and ("offers" not in o or to in reperes.NAMES) for to in o["near"])


def _same(a: dict, b: dict, said=frozenset()) -> float:
    """R : ce que deux fiches ont en commun, sur tout ce qu'elles ont. Zéro si l'une ne dit rien. said : pour des œuvres, ce que la personne a demandé et ce que tout
    le catalogue partage. Deux romans policiers ne font pas double emploi pour qui veut un policier ; deux romans policiers japonais, si."""
    links(a), links(b)
    x, y = a["_core"] - said, b["_core"] - said
    return len(x & y) / len(x | y) if x and y else 0.0


def rank(desk: Desk, kept: list, among: list = None) -> list:
    """[(score, fiche, G, indices, chemins)] du meilleur au moins bon, compte tenu des idées déjà retenues. among : seulement parmi celles-ci."""
    key = tuple(o["_id"] for o in kept)
    if among is not None:
        return _rank(desk, kept, among)
    if key not in desk._order:                      # dire pourquoi redemande le même classement que choisir
        desk._order[key] = _rank(desk, kept, desk.offers)
    return desk._order[key]


def _rank(desk: Desk, kept: list, among: list) -> list:
    strong = desk.model == "renforce"
    taste, variety = (desk.tune["gouts"], desk.tune["variete"]) if strong else (1, 1)
    wishes = [(w, sum(desk.wanted(k, w) > 0 for k in kept)) for w in desk.wants + desk.seeks] if strong else []
    # Une idée dont on a demandé « plus comme ça » est un modèle : lui ressembler n'est pas un défaut. Du même auteur, une seule de plus.
    works, kept = {o["work"] for o in kept} | {o["group"] for o in kept if not desk.works}, [o for o in kept if o["_id"] not in desk.patterns]
    groups, forms, served = {o["group"] for o in kept}, Counter(o["form"] for o in kept), Counter()
    places, sources = {spot(o) for o in kept} - {""}, Counter(o["src"] for o in kept) if desk.works else {}
    if strong:
        for o in kept:
            served.update(set(gain(desk.found(o))[2]))
    out, named = [], desk.named and not kept
    for o in among:
        if o["group"] in groups and o["_id"] not in desk.patterns or o["work"] in works or o["group"] in works:
            continue
        g, used, by = gain(desk.found(o), served)
        score = desk.base(o) + g * taste
        alike = max([_same(o, k, desk.said if strong else frozenset()) for k in kept] or [0.0])
        score -= R * variety * alike
        if strong:
            score -= variety * (0.02 * forms[o["form"]] + (0.05 if places and spot(o) in places else 0))
            score -= 0.03 * (o["form"] in FOR_SOME and not g and not desk.wants) + ALONE * (sources.get(o["src"], 0) >= 2)
            score += FAMILIAR * (named and _named(o))
            score -= C * sum(desk.wanted(o, w) * (1 - SERVED ** n) for w, n in wishes if n) / max(1, len(wishes))
            said = any(f >= SAID and c["own"] and (served[b] < TWICE or alike <= ELSE) for f, b, c in desk.found(o)) or any(desk.wanted(o, w) for w in desk.wants + desk.seeks)
            order = (any(touches(o, a) for a in desk.less), not said, -round(score, 2), o["_id"] in desk.shown, -fit(o, by), desk.luck(o))
        else:
            order = (False, -round(score, 9), -quality(o, desk.hours), desk.luck(o))       # C, Q, G… puis Q, puis un ordre stable
        out.append((order, score, o, g, used, by))
    out.sort(key=lambda x: x[0])
    return [x[1:] for x in out]


# ---------------------------------------------------------------- les trois places

def _card(desk: Desk, row, role: str, kept: list, chance: float = 0.0) -> dict:
    """role : ce qui l'a amenée. « envie » du moment, « gout », « moment » (ni l'un ni l'autre : le jour, le lieu, la qualité), « decouverte », ou une piste collective."""
    score, offer, g, used, by = row
    if role == "gout":
        role = "envie" if any(desk.wanted(offer, w) for w in desk.wants + desk.seeks) else "gout" if g > 0 else "moment"
    return {"offer": offer, "score": round(score, 4), "g": round(g, 4), "used": [c["id"] for c in used], "by": by, "role": role, "kept": list(kept), **({"chance": chance} if chance else {})}


def choose(desk: Desk, keep: dict = None, lead=None, surprise: bool = False, places: int = PLACES) -> list:
    """Trois idées au plus. keep : {place: (fiche, ce qui l'avait amenée)} déjà à l'écran, gardées si elles restent possibles.
    lead : une piste collective, {"label", "find": fonction(desk, kept) -> (fiche, pourquoi) dans l'ordre} ; elle ne peut prendre que la dernière place libre,
    et une seule place à l'écran.

    Une découverte tombe à des rangs fixes d'une série de dix idées montrées (priorites.DISCOVERY). Elle passe devant l'essai collectif. Façon « renforce »,
    elle prend la dernière des places à remplir : la première idée répond toujours à ce qui est demandé.
    Sans idée sûre hors des thèmes, on revient aux thèmes choisis. Trois places ne sont jamais remplies de force."""
    possible = {o["_id"]: o for o in desk.offers}
    out, count = {}, len(desk.shown)
    for place, (ref, role) in sorted((keep or {}).items()):
        kept = [x["offer"] for x in out.values()]
        if ref in possible and rank(desk, kept, [possible[ref]]):
            out[place] = _again(desk, possible[ref], role, kept, lead)
    free = [p for p in range(places) if p not in out]
    new = [p for i, p in enumerate(free) if desk.picked and (count + i) % 10 + 1 in DISCOVERY[desk.tune["decouverte"]]]
    if new and desk.model == "renforce":
        new = free[-len(new):]
    for place in free:
        kept = [out[p]["offer"] for p in sorted(out)]
        card = _discover(desk, kept) if place in new or surprise and place == free[-1] else None
        rows = [] if card else [r for r in rank(desk, kept) if desk.themed(r[1])]
        if not card and lead and place == free[-1] and len(kept) >= 2 and not any("lead" in x for x in out.values()):
            card = _led(desk, kept, lead, rows)
        if not card and rows:
            card = _card(desk, rows[0], "gout", kept)
        if card:
            out[place] = card
    return [out[p] for p in sorted(out)]


def _again(desk: Desk, offer: dict, role: str, kept: list, lead) -> dict:
    """Une idée déjà à l'écran garde sa raison d'être là, si elle tient toujours."""
    row = rank(desk, kept, [offer])[0]
    if role == "decouverte" and not desk.found(offer) and not (desk.picked and desk.themed(offer)):
        return _card(desk, row, role, kept)
    if lead and role == lead["label"]:
        why = next((w for o, w in lead["find"](desk, kept) if o["_id"] == offer["_id"]), None)
        if why:
            return dict(_card(desk, row, role, kept), lead=why)
    return _card(desk, row, "gout", kept)


def _discover(desk: Desk, kept: list):
    """Hors de ses thèmes et de ses goûts, parmi les cinq meilleures fiches : au hasard, une chance sur cinq chacune."""
    rows = [r for r in rank(desk, kept) if not (desk.picked and desk.themed(r[1])) and not desk.found(r[1]) and not any(touches(r[1], a) for a in desk.less)][:5]
    return _card(desk, min(rows, key=lambda r: _shuffle(desk.seed + "?", r[1]["_id"])), "decouverte", kept, round(1 / len(rows), 2)) if rows else None


def _led(desk: Desk, kept: list, lead: dict, rows: list):
    """La première fiche de la piste collective qui convient : possible, différente des deux autres, dans les thèmes choisis. Sinon, le calcul habituel."""
    fine = {r[1]["_id"]: r for r in rows}
    for offer, why in lead["find"](desk, kept):
        if offer["_id"] in fine and not any(touches(offer, a) for a in desk.less):
            return dict(_card(desk, fine[offer["_id"]], lead["label"], kept), lead=why)
    return None


# ---------------------------------------------------------------- dire pourquoi

def _place(desk: Desk, card: dict) -> int:
    return next((i for i, r in enumerate(rank(desk, card["kept"])) if r[1]["_id"] == card["offer"]["_id"]), 10 ** 6)


def explain(desk: Desk, cards: list) -> None:
    """Rejoue le classement sans chaque goût invoqué, sur le même catalogue et avec le même départage. Si l'idée ne descend pas, ce goût ne l'a pas fait
    remonter : il n'est pas donné comme raison."""
    without = {}
    for card in cards:
        card["because"] = []
        if card["role"] not in ("gout", "envie"):
            continue
        now = _place(desk, card)
        for ref in card["used"]:
            if ref not in without:
                without[ref] = desk.but(clues=[c for c in desk.clues if c["id"] != ref])
            if _place(without[ref], card) > now:
                card["because"].append(ref)
        if card["role"] == "gout" and not card["because"]:
            card["role"] = "moment"


# ---------------------------------------------------------------- ce que des « Autre idée » répétés veulent dire

def hint(desk: Desk, by_id: dict) -> str:
    """Deux « Autre idée » de suite sur des fiches qui ont la même chose en commun : MyIA ne décide rien, elle propose « moins de … aujourd'hui »."""
    said = {a for a, _, _ in desk.fixes}
    last = [by_id[a["card"]] for a in desk.acts if a["do"] == "other" and a.get("card") in by_id][-3:]
    if len(last) < 2:
        return ""
    common = Counter(to for o in last for to in [t for t in o["near"] if t in reperes.TASTES] + ["f:" + o["form"]])
    # Ce que presque tout le catalogue partage ne dit rien : « moins de littérature » n'a pas de sens parmi des livres.
    dull = lambda to: to in desk.common or to in reperes.TASTES and all(vague(o, to) for o in last)
    best = [(n, to in reperes.TASTES, to) for to, n in common.items() if n == len(last) and to not in said and to not in desk.wants and not dull(to)]
    return max(best)[2] if best else ""


# ---------------------------------------------------------------- une question, une seule

def _quick(desk: Desk, plus: str = "", minus: str = "") -> set:
    """Les trois premières idées, vite : sans la ressemblance entre elles. Sert à comparer deux réponses, pas à choisir."""
    soft, rows = len(desk.wants) + len(desk.seeks), []
    for o in desk.offers:
        score = desk.alone(o)
        if plus:
            score += C * (float(touches(o, plus)) - (0 if soft else 1)) / (soft + 1)
        if minus and touches(o, minus):
            score -= 1
        rows.append((-round(score, 2), desk.luck(o), o["group"]))
    for many in (12 * PLACES, len(rows)):           # les premières suffisent presque toujours : on ne range tout que si une même série les occupe
        out = list(dict.fromkeys(group for _, _, group in heapq.nsmallest(many, rows)))[:PLACES]
        if len(out) == PLACES:
            break
    return set(out)


def question(desk: Desk, asked=()) -> dict:
    """La question dont la réponse change le plus les idées : on simule un oui et un non pour chacune, et on garde celle qui les sépare le plus.
    {"on": goût, "n": fiches concernées}, ou {} si aucune ne vaut la peine d'être posée."""
    total = len(desk.offers)
    if total < 6:
        return {}
    known = {to for c in desk.clues if "bad" not in c for to in c["paths"]} | set(desk.wants) | {a for a, _, _ in desk.fixes} | set(asked) | desk.common
    count = Counter(to for o in desk.offers for to in o["near"] if to in reperes.TASTES and to not in known and (not desk.works or links(o)[to] >= FAINT))
    best = (0, "", 0)
    for to, n in sorted(count.items(), key=lambda x: (-min(x[1], total - x[1]), x[0]))[:10]:        # d'abord celles qui partagent les fiches en deux moitiés
        if n < 3 or n > 0.8 * total:
            continue
        apart = len(_quick(desk, plus=to) - _quick(desk, minus=to)) + min(n, total - n) / total
        if apart > best[0]:
            best = (apart, to, n)
    return {"on": best[1], "n": best[2]} if best[0] >= 2 else {}


STORY = {"documentaire": reperes.GENRE, "humains": reperes.GENRE}


def facet(c: dict, side: str) -> dict:
    """Une page aimée ou soutenue peut l'être pour deux raisons : ce que la personne crée (« oeuvre »), ou son histoire (« histoire »)."""
    if side == "histoire":
        return {**c, "paths": {c["ref"]: None, **STORY}}
    return {**c, "paths": {**c["paths"], **STORY}} if side == "deux" else c


def meaning(desk: Desk, stories, asked=()) -> dict:
    """« Sa musique, son histoire, ou les deux ? » : à demander seulement si les deux réponses mènent à des idées différentes.
    stories : les pages qui ont une histoire à raconter, des personnes et des groupes."""
    for c in desk.clues:
        if "bad" in c or c["ref"] in asked or c["ref"] not in stories:
            continue
        others = [x for x in desk.clues if x is not c]
        a, b = (_quick(desk.but(clues=others + [facet(c, side)])) for side in ("oeuvre", "histoire"))
        if len(a - b) >= 2:
            return {"about": c["ref"], "label": c["label"]}
    return {}


# ---------------------------------------------------------------- douze références pour commencer

def grid(desk: Desk, common: list, size: int = 12) -> list:
    """Des repères tous reliés à une fiche présente : huit connus du plus grand nombre, deux proches de ce que la personne a permis de lire, deux du moment.
    Chacun est choisi parce qu'il ouvre des fiches que les précédents n'ouvrent pas : trois clics disent alors le plus de choses possible."""
    opens = defaultdict(set)
    for o in desk.offers:
        for to, near in o["near"].items():
            if near >= 0.40 and (o.get("rare") or {}).get(to, 1) >= VAGUE:          # « Littérature » n'apprend rien parmi des livres
                opens[to].add(o["group"])
    known = {to for c in desk.clues if "bad" not in c for to in c["paths"]} | {c["ref"] for c in desk.clues}
    covered, out = Counter(), []

    def take(pool, many):
        pool = [p for p in dict.fromkeys(pool) if p in opens and p not in out and p not in known]
        for _ in range(min(many, size - len(out))):
            names = sum(p[0] == "Q" for p in out)
            left = [p for p in pool if p not in out and (p[0] == "Q" or len(out) - names < 7)]       # des noms et des genres mêlés : un nom parle plus qu'un genre
            if not left:
                return
            best = max(left, key=lambda p: (sum(0.5 ** covered[g] for g in opens[p]) ** 0.5 * (2 if p[0] == "Q" else 1), -_shuffle(desk.seed, p)))
            out.append(best)
            covered.update(opens[best])

    rare = sorted((p for p in opens if len(opens[p]) <= 6), key=lambda p: _shuffle(desk.seed, p))
    take(common, 8)
    take([to for o in desk.offers if desk.found(o) for to in o["near"]], 2)
    take([p for p in rare if p[0] == "Q"], 2)
    take(rare + list(opens), size)
    return sorted(out, key=lambda p: _shuffle(desk.seed, p))
