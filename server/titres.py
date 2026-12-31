"""Les titres de presse, dans la langue de la personne qui lit.

L'app existe en deux langues (LANGS). Un titre écrit dans une autre s'affiche traduit, avec le mot « Traduit » à côté du journal ; le toucher montre
le titre du journal, tel quel. L'article, lui, s'ouvre chez le journal, dans sa langue.

La traduction est faite une fois par article, la même pour tout le monde, et gardée avec lui dans « titles » : la langue du titre (« lang »), le titre
dans chacune des deux langues, vide quand il n'y a rien à montrer, et la version de la consigne. Le titre du journal reste dans « title » : c'est lui
que lisent la Une (une.py), les thèmes, « En bref » et le partage hors d'Opidia. Aucun calcul ne regarde une traduction.

Quand l'IA traduit (fill) : après un partage, jamais quand quelqu'un ouvre une liste. Elle reçoit les LOT derniers titres pas encore traduits, et rien
d'autre : ni le journal, ni l'adresse, ni qui l'a partagé ou lu. Un titre écrit par un membre, parce que le journal n'a pas donné le sien, ne lui est
pas envoyé ; un titre recopié par le fondateur, si. Les communautés n'en dépendent pas : leurs titres restent ceux des journaux.

On ne croit pas l'IA sur parole (check) : si un nombre a changé, si la longueur est folle ou si le texte ressemble à une adresse, la traduction est
jetée et le titre du journal s'affiche.
"""
from __future__ import annotations

import datetime
import re

from . import ia
from .db import hit, now

LANGS = ("fr", "en")
VERSION = 1             # à augmenter quand la consigne change : les titres des derniers jours sont traduits de nouveau
DAYS = 7                # jours de partages que l'IA traduit
LOT = 8                 # titres envoyés en une fois
PER_MINUTE = 12         # demandes en une minute, au plus, pour tout le site
LONGEST = 300           # signes

_NUMBER = re.compile(r"\d+(?:[.,’' \u00a0\u202f٫٬]\d+)*")


def _numbers(text: str) -> set:
    """Les nombres d'un titre, écrits d'une seule façon : « 1,234 », « 1 234 » et « ١٢٣٤ » sont le même, « 3,5 » et « 3.5 » aussi."""
    out = set()
    for found in _NUMBER.findall(text):
        parts = [str(int(p)) if len(p) < 3 else "".join(str(int(c)) for c in p) for p in re.split(r"\D", found)]
        whole = parts[0]
        for before, part in zip(re.findall(r"\D", found), parts[1:]):
            if len(part) == 3:
                whole += part
            elif before in ".,٫":
                whole += "." + part
            else:                       # « en 2026 12 morts » : deux nombres qui se suivent
                out.add(whole)
                whole = part
        out.add(whole)
    return out


def check(title: str, said) -> str:
    """La traduction si elle tient, sinon rien. Un nombre de deux chiffres ou plus qui apparaît, disparaît ou change la fait jeter. (Un
    seul chiffre peut s'écrire en lettres : « six » et « 6 ».)"""
    text = " ".join(said.split()) if isinstance(said, str) else ""
    if not text or len(text) > min(LONGEST, max(80, 5 * len(title))) or 4 * len(text) < len(title) or re.search(r"https?:|www\.|[<>]", text):
        return ""
    if any(len(n) > 1 for n in _numbers(title) ^ _numbers(text)):
        return ""
    if text.casefold() == title.casefold():
        return ""
    return re.sub(r" (?=[;:!?»])|(?<=«) |(?<=\d) (?=\d{3}\b)", "\u00a0", text)          # en français, ces espaces ne passent pas à la ligne


def shown(link: dict, lang: str) -> tuple:
    """(le titre à montrer, celui du journal s'il est différent, sinon rien)."""
    kept = link.get("titles") or {}
    text = kept.get(lang) if kept.get("lang") != lang else ""
    return (text, link["title"]) if text else (link["title"], "")


def fill(db, turn) -> bool:
    """Fait traduire les derniers titres qui ne le sont pas. Vrai s'il en reste : l'app redemande. turn(db) : la demande entre dans le plafond du jour."""
    if not ia.available():
        return False
    todo = list(db.links.find({"hidden": False, "$or": [{"typed": {"$ne": True}}, {"founder": True}], "titles.v": {"$ne": VERSION},
                               "at": {"$gte": now() - datetime.timedelta(days=DAYS)}}, {"title": 1}).sort("at", -1).limit(LOT + 1))
    if not todo or not hit(db, "titles", PER_MINUTE, 60) or not turn(db):
        return False
    found = ia.titles([x["title"] for x in todo[:LOT]])
    if found is None:
        return False
    for link, said in zip(todo, found):
        kept = {"lang": said["langue"], "v": VERSION}
        kept.update({lang: "" if said["langue"] == lang else check(link["title"], said[lang]) for lang in LANGS})
        db.links.update_one({"_id": link["_id"], "title": link["title"]}, {"$set": {"titles": kept}})
    return len(todo) > LOT
