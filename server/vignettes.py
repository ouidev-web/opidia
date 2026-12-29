"""Le titre et les photos qu'un journal annonce dans l'en-tête de son article, d'après la page déjà lue (press.py). Rien n'est demandé au réseau ici.

Les journaux les écrivent de plusieurs façons : les balises « og: » et « twitter: », le lien « image_src », et la fiche de l'article
(JSON-LD, type NewsArticle). Toutes sont gardées, dans cet ordre : si la première photo a disparu, press.py essaie la suivante."""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from urllib.parse import urljoin

PHOTOS = ("og:image:secure_url", "og:image", "og:image:url", "twitter:image", "twitter:image:src", "image_src", "schema:image")
TITLES = ("og:title", "twitter:title", "schema:headline")
ARTICLES = {"article", "newsarticle", "analysisnewsarticle", "reportagenewsarticle", "opinionnewsarticle", "backgroundnewsarticle",
            "reviewnewsarticle", "liveblogposting", "sportsarticle", "techarticle"}
MOST = 12                    # photos gardées
MAX_SHEET = 256 * 1024       # caractères d'une fiche JSON-LD


def _text(value) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""


def _sheets(root):
    """Les fiches d'un bloc JSON-LD : une seule, une liste, ou un « @graph »."""
    for node in (root if isinstance(root, list) else [root])[:64]:
        if isinstance(node, dict):
            yield node
            graph = node.get("@graph")
            if isinstance(graph, list):
                yield from (part for part in graph[:128] if isinstance(part, dict))


def _is_article(sheet: dict) -> bool:
    kinds = sheet.get("@type", [])
    return any(_text(kind).rstrip("/").rsplit("/", 1)[-1].lower() in ARTICLES for kind in (kinds if isinstance(kinds, list) else [kinds]))


class _Head(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self.article, self.sheet, self.sheets, self.ended = {}, False, False, 0, False

    def add(self, name: str, value) -> None:
        value = _text(value)
        if value and len(value) <= 3000 and len(self.tags.setdefault(name, [])) < 16:
            self.tags[name].append(value)

    def handle_starttag(self, tag, attrs):
        if self.ended or tag == "body":
            self.ended = True
            return
        found = dict(attrs)
        if tag == "meta":
            name = _text(found.get("property") or found.get("name")).lower()
            if name in PHOTOS or name in TITLES or name == "og:type":
                self.add(name, found.get("content"))
        elif tag == "link" and "image_src" in _text(found.get("rel")).lower().split():
            self.add("image_src", found.get("href"))
        elif tag == "script":
            self.sheet = _text(found.get("type")).lower().split(";")[0].strip() == "application/ld+json"

    def handle_endtag(self, tag):
        self.ended = self.ended or tag == "head"
        if tag == "script":
            self.sheet = False

    def handle_data(self, data):
        if not self.sheet or self.ended or self.article or self.sheets >= 12 or len(data) > MAX_SHEET:
            return
        self.sheets += 1
        try:
            found = [sheet for sheet in _sheets(json.loads(data)) if _is_article(sheet)]
        except (ValueError, RecursionError):
            return
        if len(found) != 1:          # aucune : la fiche du journal, de l'auteur… ; plusieurs : une liste d'articles, on ne sait pas lequel est le bon
            return
        self.article = True
        self.add("schema:headline", found[0].get("headline"))
        photos = found[0].get("image", [])
        for photo in (photos if isinstance(photos, list) else [photos])[:16]:
            for value in ((photo.get("contentUrl"), photo.get("url")) if isinstance(photo, dict) else (photo,)):
                self.add("schema:image", value)


def announced(url: str, page: str, public) -> tuple:
    """(titre, photos) annoncés par la page. Le <title> seul ne compte pas : les pages de contrôle (« Êtes-vous un robot ? ») en ont un aussi.
    Sans titre annoncé, les photos ne comptent que si la page dit être un article. `public` : l'adresse est-elle publique (press._public) ?"""
    head = _Head()
    try:
        head.feed(page)
        head.close()
    except (ValueError, AssertionError, RecursionError):          # une page mal écrite : on garde ce qui est déjà lu
        pass
    title = next((head.tags[name][0] for name in TITLES if name in head.tags), "")
    if not title and not head.article and "article" not in (kind.lower() for kind in head.tags.get("og:type", [])):
        return "", []
    photos = []
    for value in (value for name in PHOTOS for value in head.tags.get(name, [])):
        try:
            photo = re.sub(r"^http:", "https:", urljoin(url, value.split("#")[0]), flags=re.IGNORECASE)
            if photo not in photos and photo.startswith("https://") and public(photo):
                photos.append(photo)
        except ValueError:
            continue
    return title, photos[:MOST]


def is_photo(start: bytes) -> bool:
    """Les premiers octets d'un fichier : une photo, ou autre chose (une page d'erreur, par exemple) ?"""
    return start.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a")) or start[:4] == b"RIFF" and start[8:12] == b"WEBP" \
        or start[4:8] == b"ftyp" and (b"avif" in start[8:64] or b"avis" in start[8:64])
