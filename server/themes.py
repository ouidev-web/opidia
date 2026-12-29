"""De quels thèmes parle un article de presse. Les thèmes sont ceux des centres d'intérêt (themes.json).

D'où on le sait, dans l'ordre (of) :
1. la page reliée à l'article (« topic »), s'il y en a une ; sinon la rubrique que le journal écrit dans l'adresse (« press ») : /football/, /cinema/ ;
2. l'IA (« ai »), qui a lu le titre, ou le texte quand quelqu'un a demandé « En bref » ;
3. si rien de cela ne dit rien : sa catégorie, quand elle ne peut désigner qu'un thème (« section »).
Un article a deux thèmes au plus. Ce que disent la page reliée ou le journal passe toujours devant ce que dit l'IA : elle complète. Dans le doute,
aucun thème : l'article reste à la Une et dans « Derniers arrivés ».

À quoi cela sert : à ranger « Pour vous » (pour_vous.py) et la carte « Points chauds » (posts.hot). Ni la Une, ni le classement, ni les
communautés ne lisent ces thèmes. Ce sont les thèmes de l'article, les mêmes pour tout le monde : rien n'y dit qui l'a lu, partagé ou soutenu.

Quand l'IA lit les titres (fill) : après un partage, jamais quand quelqu'un ouvre une liste. Elle lit d'un coup les LOT derniers articles qu'elle
n'a pas encore lus ; ceux d'une panne passent donc avec les suivants. Un titre écrit par la personne qui partage, parce que le journal n'a
pas donné le sien, ne lui est pas envoyé. Chaque demande compte dans le plafond du jour (topics.AI_PER_DAY).
"""
from __future__ import annotations

import datetime
import re
from urllib.parse import urlsplit

from . import ia, press, priorites, topics
from .db import hit, now

VERSION = 1             # à augmenter quand la liste des thèmes ou la consigne change : les titres des derniers jours sont relus
DAYS = 7                # jours de partages que l'IA lit
LOT = 20                # titres envoyés en une fois
PER_MINUTE = 6          # demandes à l'IA en une minute, au plus, pour tout le site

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


def _rubric(word: str) -> list:
    """Une rubrique double, « tech-medias », compte si chacun de ses mots est connu : « espace-abonnes » n'est pas l'espace."""
    parts = [word] if word in _THEME_OF else word.split("-")
    return [_THEME_OF[p] for p in parts] if all(p in _THEME_OF for p in parts) else []


def _path(url: str) -> list:
    """Les mots de rubrique d'une adresse : ce qu'il y a entre le nom du site et le titre."""
    return urlsplit(url.lower()).path.split("/")[1:-1]


def of(link: dict, page) -> list:
    """[(thème, d'où on le sait)], deux au plus, le principal d'abord. page : la page reliée à l'article, ou None."""
    found = priorites.themes_of(page) if page else {}
    if found:
        sure = [(t, "topic") for t in sorted(found, key=lambda t: found[t])]
    else:
        words = [(urlsplit(link["url"].lower()).hostname or "").split(".")[0]] + _path(link["url"])
        sure = [(t, "press") for w in words for t in _rubric(w)]
    read = [(t, "ai") for t in (link.get("read") or {}).get("themes") or [] if t in priorites.THEMES]
    out = {}
    for theme, how in sure[:1] + read + sure[1:]:
        out.setdefault(theme, how)
    if out:
        return list(out.items())[:2]
    section = link.get("section")
    if section in _BY_SECTION:
        return [(_BY_SECTION[section], "section")]
    # « Politique » réunit aussi les pages « monde » des journaux : on ne garde que la catégorie choisie par la personne qui partage.
    return [("politique", "section")] if section == "politics" and not page and not press.guess_section(link["url"]) else []


def pages(db, ids) -> dict:
    """Les pages reliées à des articles, avec de quoi dire leur thème. Une page fermée n'en donne pas."""
    ids = [i for i in set(ids) if i]
    return {t["_id"]: t for t in db.topics.find({"_id": {"$in": ids}, "closed": None}, {"roles": 1, "section": 1, "category": 1})} if ids else {}


# ---------------------------------------------------------------- ce que l'IA a lu
#
# Un article garde dans « read » : ses thèmes, d'après quoi (« title » ou « text »), et la version de la liste.

def _keep(db, link_id: str, found: list, by: str) -> None:
    """Le texte dit mieux que le titre : une lecture du titre ne remplace pas une lecture du texte."""
    db.links.update_one({"_id": link_id, "$or": [{"read.v": {"$ne": VERSION}}] + ([{"read.by": {"$ne": "text"}}] if by == "text" else [])},
                        {"$set": {"read": {"themes": found, "by": by, "v": VERSION}}})


def from_text(db, link_id: str, found: list) -> None:
    """Les thèmes trouvés en écrivant « En bref ». Sans thème, on garde ce que disait le titre."""
    if found:
        _keep(db, link_id, found, "text")


def fill(db) -> int:
    """Fait lire à l'IA les derniers titres qu'elle n'a pas lus. Rend leur nombre ; 0 s'il n'y a rien à lire, ou si elle ne répond pas."""
    if not ia.available():
        return 0
    todo = list(db.links.find({"hidden": False, "typed": {"$ne": True}, "at": {"$gte": now() - datetime.timedelta(days=DAYS)}, "read.v": {"$ne": VERSION}},
                              {"title": 1, "url": 1}).sort("at", -1).limit(LOT))
    if not todo or not hit(db, "themes", PER_MINUTE, 60) or not topics._ai_turn(db):
        return 0
    found = ia.themes([{"titre": x["title"], "rubrique": " / ".join(p for p in _path(x["url"]) if re.fullmatch(r"[a-z][a-z_-]{2,30}", p))[:80]} for x in todo])
    if found is None:
        return 0
    for link, names in zip(todo, found):
        _keep(db, link["_id"], names, "title")
    return len(todo)
