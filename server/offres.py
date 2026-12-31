"""Une œuvre, et les façons d'y accéder ce soir. Les limites de la demande se vérifient sur chaque offre ; le classement (conseil.py) compare ensuite les œuvres.

    seance         une séance de cinéma : un jour, une heure, une salle, une version
    replay         à voir en ligne maintenant, jusqu'à une date
    diffusion_tv   à la télévision, à une heure dite
    pret           un livre ou un film présent dans des bibliothèques. Cela ne dit ni qu'il est en rayon ce soir, ni qu'on peut le voir en ligne
    episode_audio  un épisode, un livre audio ou son premier chapitre
    edition        un livre, tel que la bibliothèque le décrit

Une œuvre est possible dès qu'une de ses offres convient. Refuser une séance ne retire que cette séance ; une offre qui expire disparaît seule.
Les sorties dans Paris ont leurs propres règles (conseil.seance) : elles sont à la fois l'œuvre et l'offre.
"""
from __future__ import annotations

import datetime
import math

from . import sorties

SOON = 30                       # minutes pour arriver au cinéma
LATE = 5                        # minutes : une émission qui vient de commencer se prend encore en route
NIGHT = 29 * 60                 # « ce soir » finit à cinq heures du matin
FREE = ("gratuit", "abos", "location")          # où l'on veut regarder : dans ces trois cas, seulement ce que MyIA a vérifié. Sinon, tout
ORDER = ("replay", "diffusion_tv", "seance", "episode_audio", "edition", "pret")
ACCESS = {"replay": 1.0, "diffusion_tv": 1.0, "seance": 1.0, "episode_audio": 1.0, "edition": 0.8, "pret": 0.3}          # ce que vaut la preuve qu'on y accède ce soir
MOST = 12                       # séances montrées au plus


def apart(a: int, b: int):
    """La distance entre deux arrondissements, d'un centre à l'autre, en kilomètres. None si l'un n'est pas connu."""
    if a not in sorties.CENTRES or b not in sorties.CENTRES:
        return None
    (x, y), (u, v) = sorties.CENTRES[a], sorties.CENTRES[b]
    return 0.0 if a == b else math.hypot((x - u) * 111.2, (y - v) * 73.2)


def in_language(version: str, spoken: str, want: str) -> bool:
    """« vo » : dans la langue d'origine. Un film français l'est toujours ; un film étranger, si la séance le dit."""
    if want == "vo":
        return version in ("vo", "vost") or spoken == "fr"
    return version in ("vf", "vfst", "sme") or spoken == "fr"


def _after(when, moment: tuple) -> int:
    """Combien de minutes entre maintenant et ce moment-là, à Paris."""
    days = (datetime.date.fromisoformat(when[0]) - datetime.date.fromisoformat(moment[0])).days
    return days * 1440 + when[1] - moment[1]


def showings(x: dict, ask: dict, moment: tuple) -> list:
    """[(ce qui ne va pas, jour, séance, km)] de toutes les séances à venir."""
    (today, minute), out = moment, []
    first, before, done, near, want = ask.get("from"), ask.get("before"), ask.get("done"), ask.get("near"), ask.get("version")
    for day in ask.get("days") or sorted(x["shows"]):
        for s in x["shows"].get(day, ()):
            if day < today or day == today and s[0] < minute + SOON:
                continue
            bad, km = set(), apart(near, s[3][1]) if near else None
            if first is not None and s[0] < first or before is not None and s[0] > before or done is not None and abs(s[1]) > done:
                bad.add("heure")
            if near and (km is None or km > ask.get("km", 2)):
                bad.add("loin")
            if want and not in_language(s[2], x.get("lang") or "", want):
                bad.add("version")
            out.append((bad, day, s, km))
    return out


def refused(x: dict, ask: dict, moment: tuple) -> tuple:
    """(ce que cette offre ne tient pas, sa séance ou None)."""
    kind, minutes, most = x["type"], x.get("minutes") or 0, ask.get("minutes")
    if kind == "seance":
        fine = showings(x, ask, moment)
        if not fine:
            return {"jour"}, None
        best = min(fine, key=lambda f: (len(f[0]), f[1], round(f[3] or 0), f[2][0]) if ask.get("near") else (len(f[0]), f[1], f[2][0], f[2][3][0]))
        return best[0], best
    out = set()
    if kind == "replay":
        if x.get("since") and _after(x["since"], moment) > 0 or _after(x["until"], moment) < minutes:          # pas encore en ligne, ou retiré avant la fin
            out.add("jour")
    elif kind == "diffusion_tv":
        if not -LATE <= _after(x["at"], moment) <= NIGHT - moment[1]:                                          # commencé depuis longtemps, ou pas ce soir
            out.add("jour")
    elif kind == "pret" and ask.get("where") in FREE:
        out.add("service")
    if most and kind in ("replay", "diffusion_tv", "pret", "episode_audio") and not 0 < minutes <= most:          # une durée inconnue ne convient pas à qui a un temps compté
        out.add("duree")
    return out, None


def refusals(o: dict, ask: dict, moment: tuple) -> set:
    """Ce qui empêche cette œuvre : ses propres limites, et celles de l'offre qui en est la plus proche."""
    out = set()
    if ask.get("form") and o["form"] not in ask["form"]:
        out.add("format")
    if o.get("quiet") and not ask.get("words"):
        out.add("sujet")
    if ask.get("family") and not o.get("family"):
        out.add("age")
    return out | min((refused(x, ask, moment)[0] for x in o["offers"]), key=len, default={"jour"})


def need(o: dict, what: str, ask: dict, moment: tuple):
    """Jusqu'où desserrer cette limite pour que cette œuvre passe."""
    if what == "duree":
        return min((x["minutes"] for x in o["offers"] if x.get("minutes") and refused(x, ask, moment)[0] == {"duree"}), default=None)
    if what == "loin":
        return min((f[3] for x in o["offers"] if x["type"] == "seance" for f in showings(x, ask, moment) if f[0] == {"loin"} and f[3] is not None), default=None)
    return 0


def fine(o: dict, ask: dict, moment: tuple) -> list:
    """[(offre, sa séance ou None)] : celles qui conviennent, la plus directe d'abord. D'un livre audio, le livre entier s'il tient dans le temps, sinon le chapitre."""
    out = [(x, best) for x in o["offers"] for bad, best in (refused(x, ask, moment),) if not bad]
    return sorted(out, key=lambda f: (ORDER.index(f[0]["type"]), -(f[0].get("minutes") or 0) if f[0]["type"] == "episode_audio" else 0))


def quality(o: dict, fresh: float, proof: float) -> float:
    """Q pour une œuvre : fraîche, complète, prouvée, accessible, et facile à reconnaître : elle a son image et de quoi dire de quoi elle parle. Ni un paiement, ni un clic,
    ni un nombre de séances ou d'exemplaires."""
    if "_full" not in o:
        kinds = {x["type"] for x in o["offers"]}
        says = [bool(o.get("title")), bool(o.get("minutes") or o.get("pages")), any(x.get("url") for x in o["offers"])]          # ce qu'il faut pour choisir. Un auteur absent de la source ne fait pas reculer
        o["_full"], o["_access"] = sum(says) / len(says), max((ACCESS[k] for k in kinds), default=0)
        pic = o.get("photo") or {}
        o["_clear"] = (bool(pic.get("url") and not pic.get("shows")) + bool(o.get("lead") or o.get("q"))) / 2          # shows : un portrait, pas l'œuvre
    return (fresh + o["_full"] + proof + o["_access"] + o["_clear"]) / 5


# ---------------------------------------------------------------- montrer

def _moment(when) -> dict:
    return {"day": when[0], "minute": when[1]}


def _showing(day: str, s: tuple, km, spoken: str = "") -> dict:
    name, ward, street, _ = s[3]
    version = "fr" if spoken == "fr" and s[2] in ("vf", "vo", "vost") else s[2]          # un film français : sa version française est l'originale
    return {"day": day, "start": s[0], "end": abs(s[1]) if s[1] else None, "about": bool(s[1] and s[1] < 0), "version": version, "room": name, "ward": ward, "street": street, "url": s[4], "format": s[5], **({"km": round(km, 1)} if km is not None else {})}


def view(o: dict, ask: dict, moment: tuple) -> dict:
    """L'offre à montrer d'abord, et les autres : {"offer", "others", "count"}."""
    found = fine(o, ask, moment)
    if not found:
        return {}
    x, best = found[0]
    if x["type"] == "seance":
        rows = [f for f in showings(x, ask, moment) if not f[0] and f is not best and (f[1], f[2]) != (best[1], best[2])]
        rows.sort(key=lambda f: (f[1], round(f[3] or 0), f[2][0]) if ask.get("near") else (f[1], f[2][0]))
        spoken = x.get("lang") or ""
        return {"offer": {"type": "seance", **_showing(best[1], best[2], best[3], spoken)}, "others": [_showing(f[1], f[2], f[3], spoken) for f in rows[:MOST]], "count": len(rows)}
    shown = [{k: _moment(v) if k in ("until", "at") else v for k, v in y.items() if k in ("type", "by", "access", "minutes", "until", "at", "url", "n", "year", "pages", "part")} for y, _ in found]
    return {"offer": shown[0], "others": shown[1:4], "count": len(shown) - 1}
