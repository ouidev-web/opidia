"""Écouter : des épisodes d'émissions, d'entretiens et de conférences, et des livres audio en français (ecoute.json, fabriqué par tools/ecoute.py).

Des émissions, MyIA garde le titre, l'émission, qui parle, la durée, l'année, le lien, l'adresse de l'image du flux et le début de sa présentation, montré avec le nom de
l'éditeur ; les mots de ce texte n'entrent pas dans le classement. Le son reste chez son éditeur : le bouton « Écouter »
ouvre sa page, ou son fichier quand il n'a pas de page. Les livres audio viennent de LibriVox et sont dans le domaine public.

Le serveur ne demande rien aux éditeurs. Celui qui héberge une image reçoit la demande du navigateur quand elle s'affiche, sans le compte ni la page (photos.py).

LES ÉDITEURS. Des institutions publiques (Collège de France, BnF, Centre Pompidou, Muséum, CNRS, Paris Musées, Philharmonie, Cinémathèque, Bpi) et ARTE Radio : leur
flux est ouvert à toute application de podcast, et leurs épisodes sont gratuits. Ceux qui réservent la reprise de leur catalogue à un accord n'y sont pas.
La politique, la religion, la santé et la sexualité ne sont jamais proposées d'elles-mêmes : elles s'ouvrent à qui cherche un sujet.
"""
from __future__ import annotations

import datetime

from . import oeuvres, photos, rayons, sorties

FORMATS = {"podcast": ("Podcast", "Podcast"), "entretien": ("Entretien", "Interview"), "cours": ("Conférence", "Lecture"), "fiction": ("Fiction et lecture", "Fiction and reading"), "audio": ("Livre audio", "Audiobook")}
KINDS = {k: (k,) for k in FORMATS}
_kept = {}


def shelf() -> rayons.Shelf:
    if "shelf" not in _kept:
        _kept["shelf"] = rayons.Shelf("ecoute.json", _episode, "audio", allowed=lambda r: sorties.allowed(r[12], "reuse"))
    return _kept["shelf"]


def _episode(r: list, links: dict) -> dict:
    """Une ligne d'ecoute.json (tools/ecoute.py)."""
    ref, title, sub, who, form, _, quiet, number, show, year, minutes, url, src, group, chapter, there, lead, pic = r
    offers = [{"type": "episode_audio", "minutes": minutes, "url": url, "part": ""}] + ([{"type": "episode_audio", "minutes": chapter, "url": there, "part": "chapitre"}] if chapter else [])
    more = {"group": group} if "|" in group or group[:2] == "a:" else {}
    return oeuvres.sheet("audio:" + ref, src, form, title, url, links, offers, sub=sub, author=who, show=show or sorties.SOURCES[src]["name"], by=sorties.SOURCES[src]["name"], year=year, minutes=minutes, lead=lead if src == "librivox" or sorties.allowed(src, "text") else "", lang="fr", first=number, photo=_photo(src, who, pic),
                         names={oeuvres.flat(n): "createur" for n in who.replace(" & ", ", ").split(", ") if n}, quiet=bool(quiet), tkey=oeuvres.identity("livre" if form == "audio" else "audio", title, who), **more)


def _photo(src: str, who: str, pic: int) -> dict:
    """L'image du flux ; pour un livre audio, le portrait de son auteur."""
    if "images" not in _kept:
        _kept["images"] = rayons.read("ecoute.json").get("images") or []
    images = _kept["images"]
    return photos.of_source(src, images[pic - 1]) if 0 < pic <= len(images) else photos.portrait(photos.names(who)[:1])


def load(db=None) -> dict:
    """Une liste d'épisodes ne se périme pas comme un agenda : elle est réputée fraîche tant que le fichier est là, et sa date est montrée."""
    there = shelf()
    return {"offers": [], "shelf": there, "at": datetime.datetime.now(datetime.timezone.utc), "read": there.date, "n": len(there.rows), "left": 0}


def gather(catalog: dict, keys, names, must, keep, seed: str, words: str = "") -> list:
    return catalog["shelf"].search(words, keep, seed) if words else catalog["shelf"].pick(keys, names, must, keep, seed)


def fits(row: list, most: int) -> bool:
    """L'épisode, le livre ou son premier chapitre tient-il dans ce temps ?"""
    return row[10] <= most or 0 < row[14] <= most
