"""Lire : des livres présents dans les bibliothèques de prêt de la Ville de Paris (livres.json, licence ODbL).

Un livre est proposé pour ce que son titre, son sous-titre, son auteur et son rayon disent. Sa présentation, quand Open Library (photos.py) ou Wikipédia (histoires.py)
en a une, est montrée avec le nom de la source ; elle n'est pas lue pour choisir.

Le lien mène à la notice de la bibliothèque. Elle ne prouve pas qu'un exemplaire est en rayon ce soir, ni qu'on peut lire le livre en ligne : MyIA écrit dans
combien de bibliothèques il est présent, à la date de la liste, et rien de plus. Ce nombre n'entre pas dans le classement.

Les rayons de la politique, de la société, de l'économie, de la santé, de la psychologie et de la religion ne sont jamais proposés d'eux-mêmes. Ils s'ouvrent à
qui cherche « un sujet à comprendre » : les livres qui en parlent sont alors tirés au sort et classés comme les autres, sans tri selon leur thèse.
"""
from __future__ import annotations

import datetime

from . import oeuvres, photos, rayons

FORMATS = {"roman": ("Roman", "Novel"), "lettres": ("Littérature", "Literature"), "essai": ("Essai et documents", "Non-fiction"), "album": ("Bande dessinée", "Comic book"), "manga": ("Manga", "Manga"),
           "nouvelles": ("Nouvelles", "Short stories"), "poemes": ("Poésie", "Poetry"), "piece": ("Théâtre à lire", "Plays")}
# Ce que la première question propose, et les formats que chaque réponse ouvre.
KINDS = {"roman": ("roman", "lettres"), "essai": ("essai",), "bd": ("album", "manga"), "autre": ("nouvelles", "poemes", "piece")}
NOTICE = "https://bibliotheques.paris.fr/Default/doc/SYRACUSE/%d"
_kept = {}


def shelf() -> rayons.Shelf:
    if "shelf" not in _kept:
        _kept["shelf"] = rayons.Shelf("livres.json", _book, "livre")
    return _kept["shelf"]


def _book(r: list, links: dict) -> dict:
    """Une ligne de livres.json (tools/bibliotheques.py)."""
    ref, title, sub, authors, form, _, quiet, count, maker, year, pages, lang, series = r
    url, author = NOTICE % ref, ", ".join(authors.split(";"))
    offers = [{"type": "edition", "by": maker, "year": year, "pages": pages, "url": url}, {"type": "pret", "by": "Bibliothèques de Paris", "access": "gratuit", "n": count, "url": url}]
    return oeuvres.sheet("livre:%d" % ref, "bibliotheques", form, title, url, links, offers, sub=sub, author=author, pages=pages, lang=lang, series=series if series != "=" else "", first=bool(series), photo=photos.of_book(str(ref), authors),
                         names={oeuvres.flat(a): "createur" for a in authors.split(";") if a}, quiet=bool(quiet), tkey=oeuvres.identity("livre", title, authors.split(";")[0]), group="a:" + oeuvres.flat(authors.split(";")[0]), **photos.about_book(str(ref)))


def load(db=None) -> dict:
    """Un catalogue de livres ne se périme pas en un jour : il est réputé frais, et sa date est montrée."""
    books = shelf()
    return {"offers": [], "shelf": books, "at": datetime.datetime.now(datetime.timezone.utc), "read": books.date, "n": len(books.rows), "left": 0}


def gather(catalog: dict, keys, names, must, keep, seed: str, words: str = "") -> list:
    return catalog["shelf"].search(words, keep, seed) if words else catalog["shelf"].pick(keys, names, must, keep, seed)
