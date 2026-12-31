"""Les médias dont on peut partager un article.

Transparence : « Un article vient toujours d'un média de la liste, que chacun peut consulter dans l'application. »

La liste est dans medias.txt : une ligne par média, avec son pays, son nom et ses adresses. L'app la montre à toute personne inscrite. tools/medias.py la fabrique à partir d'un tableau.

La liste dit seulement d'où un article peut venir. Elle ne donne d'avance à personne : l'ordre de la Une est dans une.py.
"""
from __future__ import annotations

import os
import re
from urllib.parse import unquote, urlsplit

PERSONAL = {"blog", "blogs"}        # blogs.exemple.fr : des textes personnels, hébergés par un journal
TITLE_WORDS = 4                     # mots qu'il faut dans l'adresse pour y lire un titre
CODE = r"(?=\w{5})\w*(\d[a-z]+\d|[a-z]\d+[a-z])"          # un code court, lettres et chiffres mêlés : « bk2wuc7smx », mais pas « covid19 »


def _read() -> tuple:
    rows, sites = [], {}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "medias.txt"), encoding="utf-8") as lines:
        for line in lines:
            if line.strip() and not line.startswith("#"):
                country, name, where = (part.strip() for part in line.split("|"))
                rows.append([country, name, where.split()[0]])
                sites.update(dict.fromkeys(where.split(), name))
    return rows, sites


LIST, SITES = _read()               # LIST : [pays, nom, adresse], pour l'app ; SITES : toutes les adresses acceptées, avec le nom du média


def listed(host: str) -> bool:
    """Ce site est-il dans la liste ? « sport.exemple.fr » va avec « exemple.fr ». L'inverse est faux : si la liste ne donne que
    « fr.exemple.com », l'édition française, les autres éditions n'y sont pas."""
    parts = host.lower().split(".")
    return not PERSONAL & set(parts) and any(".".join(parts[i:]) in SITES for i in range(len(parts) - 1))


def name(host: str) -> str:
    """Le nom du média, tel que la liste l'écrit : « liberation.fr » est Libération. Vide si le site n'y est pas : l'écran montre alors son adresse."""
    parts = host.lower().split(".")
    return next((SITES[h] for h in (".".join(parts[i:]) for i in range(len(parts) - 1)) if h in SITES), "") if listed(host) else ""


def article(url: str) -> bool:
    """L'adresse est-elle celle d'un article, plutôt qu'un accueil ou une rubrique (/politique/) ? On cherche ce que les journaux mettent dans
    l'adresse d'un article : les mots du titre, un numéro, une date ou un code. Dans le doute, on accepte."""
    parts = urlsplit(url)
    return bool(re.search(r"\d{3}", parts.query)) or any(
        re.search(r"\d{3}|^\w{20,}$", part) or re.match(CODE, part, re.I) or len([w for w in re.split(r"[-_ .+]+", part) if w]) >= TITLE_WORDS
        for part in map(unquote, parts.path.split("/")))
