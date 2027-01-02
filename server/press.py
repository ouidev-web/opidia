"""Lire le titre et la photo d'un article à partir de son adresse.

Les journaux les écrivent dans l'en-tête de leurs pages, pour les réseaux sociaux
(server/vignettes.py). On se présente sous notre vrai nom, et un
refus est un refus : certains journaux (Le Monde, par exemple) n'ouvrent leurs pages
qu'à des lecteurs. Dans ce cas, on propose un titre tiré de l'adresse, à corriger : ce
titre-là vient de la personne, et l'article le dit à ceux qui le lisent (server/posts.py).
Si le journal répond que la page n'existe pas, l'article est refusé.

L'adresse est donnée par une personne : le serveur ne doit ouvrir que des pages
publiques, jamais une machine de notre réseau. Chaque étape est donc vérifiée, y
compris les redirections, et la connexion se fait à l'adresse IP qui a été vérifiée.
"""
from __future__ import annotations

import html
import http.client
import ipaddress
import json
import re
import socket
import ssl
import time
import zlib
from typing import NamedTuple
from urllib.parse import parse_qsl, unquote, urlencode, urljoin, urlsplit, urlunsplit

from . import vignettes
from .db import ApiError
from .wiki import user_agent

TIMEOUT = 5                     # secondes, pour chaque échange
TOTAL = 9                       # secondes, pour tout lire
MAX_PAGE = 2 * 1024 * 1024      # l'en-tête de certains journaux dépasse 700 Ko
MAX_REDIRECTS = 4
PAGE = "text/html"
PICTURES = ("image/jpeg", "image/png", "image/webp", "image/gif", "image/avif")
MAX_PICTURE = 3 * 1024 * 1024   # une réponse d'AWS Lambda ne dépasse pas 6 Mo, et une photo y prend un tiers de place en plus
TRIES = 3                       # photos essayées, quand un journal en annonce plusieurs
PATIENCE = 3                    # secondes : après, plus de nouvel essai
MAX_TITLE = 200
MAX_TEXT = 6000                 # caractères du texte d'un article lus pour son résumé
MIN_TEXT = 400                  # en dessous, la page ne donne pas l'article (une vidéo, par exemple) : pas de résumé
REST = 3                        # secondes, pour lire la suite d'une page dont on a déjà l'en-tête


class Picture(NamedTuple):
    kind: str           # « image/jpeg »
    data: bytes


class Unreadable(Exception):
    """La page ne s'est pas ouverte. `final` : inutile de réessayer (refus du journal,
    adresse interdite) ; sinon, c'est peut-être une panne. `missing` : le journal répond
    que cette page n'existe pas (404) ou n'existe plus (410)."""

    def __init__(self, why: str, final: bool = False, missing: bool = False):
        super().__init__(why)
        self.final, self.missing = final, missing


# ---------------------------------------------------------------- adresses

def _public(url: str):
    """Les morceaux d'une adresse web publique, ou None."""
    try:
        parts = urlsplit(url)
        host, port = (parts.hostname or "").lower(), parts.port
    except ValueError:
        return None
    if len(url) > 2000 or parts.scheme not in ("http", "https") or port or parts.username \
            or re.search(r"[\s<>\"\\]", url) \
            or not re.fullmatch(r"([a-z0-9-]+\.)+[a-z][a-z0-9-]+", host):
        return None
    return parts


def clean_url(value) -> str:
    """Une adresse web publique, sans les mouchards (utm_…) ni l'ancre."""
    value = value.strip() if isinstance(value, str) else ""
    if value and "://" not in value:
        value = "https://" + value
    parts = _public(value)
    if parts is None:
        raise ApiError(400, "url", "Cette adresse ne semble pas être un article.")
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not re.match(r"(utm_|fbclid|gclid|mc_|xtor|at_|igshid)", k, re.IGNORECASE)]
    return urlunsplit((parts.scheme, parts.hostname.lower(), parts.path or "/", urlencode(query), ""))


def source(url: str) -> str:
    """Le nom court du journal : « lemonde.fr »."""
    return re.sub(r"^(www|m|amp)\.", "", urlsplit(url).hostname)


def key(url: str) -> str:
    """Deux écritures de la même adresse ne font qu'un article."""
    parts = urlsplit(url)
    return source(url) + (parts.path.rstrip("/") or "/") + ("?" + parts.query if parts.query else "")


def guess_title(url: str) -> str:
    """Une ébauche de titre, d'après les mots de l'adresse. Les accents manquent."""
    parts = [re.sub(r"\.\w{2,5}$", "", unquote(p)) for p in urlsplit(url).path.split("/")]
    words = re.sub(r"[-_]+", " ", max(parts, key=lambda p: len(re.findall(r"[-_]", p))))
    words = re.sub(r" \d{4} \d\d? \d\d?$", "", words)
    words = re.sub(r"^(\d[\w.]* )+|( \d{5,})+$|( \d{5,} \d+)+$|( [a-z]?\d{4,}\w*)+$", "", words).strip()
    if len(words.split()) < 3:
        return ""
    words = re.sub(r"\b(l|d|j|n|c|qu) (?=[aeiouyhéèêà])", r"\1'", words)
    return (words[0].upper() + words[1:])[:MAX_TITLE]


# Beaucoup de journaux écrivent leur rubrique dans l'adresse : /sport/, /politique/…
_RUBRICS = {
    "politics": "politique politics elections international monde world afrique africa europe "
                "asie asia moyen-orient middle-east proche-orient ameriques us-news uk-news diplomatie",
    "sports": "sport sports football foot rugby tennis basket cyclisme athletisme formule-1",
    "culture": "culture culturebox arts art cinema film films musique music livres books theatre "
               "series television tv-and-radio tv-radio medias",
    "economy": "economie economy eco business argent money entreprises entreprise bourse finance "
               "finances marches markets emploi conso immobilier",
    "environment": "environnement environment planete climat climate climate-crisis ecologie nature "
                   "meteo animaux",
    "science": "sciences science tech technology technologie technologies high-tech pixels numerique "
               "espace",
    "health": "sante health medecine",
    "places": "voyage voyages travel tourisme",
    "society": "societe society faits-divers faits_divers justice education",
}
_SECTION_OF = {word: name for name, words in _RUBRICS.items() for word in words.split()}


def guess_section(url: str) -> str:
    """La catégorie devinée dans l'adresse de l'article, ou rien."""
    parts = urlsplit(url).path.lower().split("/")[1:-1]
    return next((_SECTION_OF[p] for p in parts if p in _SECTION_OF), "")


# ------------------------------------------------------------- lire la page

def _address(host: str, port: int) -> str:
    """Une adresse IP publique de ce site. Refuse tout nom qui mène à un réseau privé."""
    try:
        found = {info[4][0] for info in socket.getaddrinfo(host, port, socket.AF_INET,
                                                           socket.SOCK_STREAM)}
    except (OSError, UnicodeError):
        raise Unreadable("nom inconnu")
    for ip in map(ipaddress.ip_address, found):
        if not ip.is_global or ip.is_multicast:
            raise Unreadable("adresse privée", final=True)
    return sorted(found)[0]


def _connect(parts):
    port = 443 if parts.scheme == "https" else 80
    sock = socket.create_connection((_address(parts.hostname, port), port), timeout=TIMEOUT)
    if parts.scheme == "https":
        try:
            sock = ssl.create_default_context().wrap_socket(sock, server_hostname=parts.hostname)
        except (OSError, ValueError):
            sock.close()
            raise
    kind = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
    connection = kind(parts.hostname, port, timeout=TIMEOUT)
    connection.sock = sock
    return connection


def _ask(url: str, accept: str) -> tuple:
    """(adresse finale, connexion, réponse), une fois les redirections suivies. La connexion est à fermer après usage."""
    for _ in range(MAX_REDIRECTS + 1):
        parts = _public(url)
        if parts is None:
            raise Unreadable("adresse interdite", final=True)
        connection = None
        try:
            connection = _connect(parts)
            path = (parts.path or "/") + ("?" + parts.query if parts.query else "")
            connection.request("GET", re.sub(r"[^\x21-\x7e]", lambda m: urlencode({"": m[0]})[1:], path),
                               headers={"User-Agent": user_agent(), "Accept": accept,
                                        "Accept-Language": "fr,en;q=0.8,*;q=0.5",
                                        "Accept-Encoding": "gzip" if accept == PAGE else "identity", "Connection": "close"})
            response = connection.getresponse()
            if response.status not in (301, 302, 303, 307, 308):
                return url, connection, response
            url = urljoin(url, response.getheader("Location") or "").split("#")[0]
        except (OSError, http.client.HTTPException, ValueError) as error:
            if connection:
                connection.close()
            raise Unreadable(str(error))
        connection.close()
    raise Unreadable("trop de redirections", final=True)


def fetch(url: str) -> tuple:
    """(adresse finale, page, est-elle entière ?)."""
    end = time.monotonic() + TOTAL
    url, connection, response = _ask(url, PAGE)
    try:
        kind = response.getheader("Content-Type") or ""
        if response.status != 200 or "html" not in kind.lower():
            # 429 : « trop de demandes ». Ce n'est pas un refus, on pourra réessayer.
            raise Unreadable("réponse %d" % response.status, final=response.status < 500 and response.status != 429,
                             missing=response.status in (404, 410))
        page, whole = _body(response, end, REST)
        return url, _text(page, kind), whole
    except (OSError, http.client.HTTPException, zlib.error, ValueError) as error:
        raise Unreadable(str(error))
    finally:
        connection.close()


def _body(response, end: float, rest: float = TOTAL) -> tuple:
    """(la page, jusqu'à MAX_PAGE ; est-elle entière ?). `rest` : secondes accordées à la suite, une fois l'en-tête lu. L'en-tête donne déjà le
    titre et la photo : si la suite manque, on garde ce qu'on a."""
    gzipped = (response.getheader("Content-Encoding") or "").lower() == "gzip"
    unzip = zlib.decompressobj(31) if gzipped else None
    page, seen, head = bytearray(), 0, False
    try:
        while len(page) < MAX_PAGE:
            if time.monotonic() >= end:
                return bytes(page), False
            chunk = response.read1(65536)
            if not chunk:
                break
            page += unzip.decompress(chunk, MAX_PAGE) if unzip else chunk
            if not head and page.find(b"</head", seen) > -1:
                head, end = True, min(end, time.monotonic() + rest)
            seen = max(0, len(page) - 8)
    except (OSError, http.client.HTTPException, zlib.error):
        if not head:
            raise
        return bytes(page), False
    return bytes(page[:MAX_PAGE]), True


# Une balise jamais fermée s'arrête à la suivante : chaque morceau de la page n'est lu qu'une fois, même si elle est mal écrite.
_PARAGRAPH = re.compile(r"<p\b[^>]*>(.*?)(?=</p>|<p\b|</article>|</body>|\Z)", re.IGNORECASE | re.DOTALL)
_ARTICLE = re.compile(r"<article\b.*?(?:</article>|(?=<article\b)|\Z)", re.IGNORECASE | re.DOTALL)
_FREE = re.compile(r'isAccessibleForFree\\?["\']\s*(?::|content=)\s*\\?["\']?(?:https?://schema\.org/)?(\w+)', re.IGNORECASE)
_SHEET_TEXT = re.compile(r'"articleBody"\s*:\s*("(?:[^"\\]|\\.)*")')
_NOT_TEXT = re.compile(r"<(script|style|figure|figcaption|aside|nav|form|button)\b", re.IGNORECASE)


def _plain(inside: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^<>]*>", " ", inside)).split())


def _only_text(part: str) -> str:
    """Ce morceau de page sans ses menus, ses légendes ni son code. Une balise qui n'est jamais fermée n'enlève rien."""
    kept, at, open_ended = [], 0, set()
    for tag in _NOT_TEXT.finditer(part):
        name = tag[1].lower()
        if tag.start() < at or name in open_ended:
            continue
        end = re.compile("</%s>" % name, re.IGNORECASE).search(part, tag.end())
        if end is None:
            open_ended.add(name)
            continue
        kept.append(part[at:tag.start()])
        at = end.end()
    return " ".join(kept + [part[at:]])


def _lines(part: str) -> str:
    """Les paragraphes d'un morceau de page, sans les menus ni les légendes, jusqu'à MAX_TEXT."""
    lines, room = [], MAX_TEXT
    for inside in _PARAGRAPH.findall(_only_text(part)):
        line = _plain(inside)
        if len(line) >= 60 and room > 0:          # une vraie phrase, pas un bouton ni une signature
            lines.append(line[:room])
            room -= len(line)
    return "\n".join(lines)


def read_text(page: str) -> str:
    """Le texte de l'article dans cette page : ses paragraphes, ou celui de sa fiche (« articleBody ») s'il est plus long. Vide si la page se dit réservée aux abonnés (« isAccessibleForFree »), même quand elle en montre le début, ou s'il n'y en a pas assez
    pour un résumé."""
    free = {word.lower() for word in _FREE.findall(page)}
    if free == {"false"}:
        return ""
    text, sheets = _lines(max(_ARTICLE.findall(page), key=len, default=page)), _SHEET_TEXT.findall(page)
    if len(text) < MIN_TEXT:          # chez certains journaux, <article> n'entoure que les autres titres de la page
        rest = _lines(_ARTICLE.sub(" ", page))
        text = rest if len(rest) >= 2 * MIN_TEXT else text          # deux fois plus : hors de l'article, il y a aussi des messages de service
    if len(sheets) == 1:          # plusieurs : un direct, ou une liste d'articles
        try:
            text = max(text, _plain(json.loads(sheets[0], strict=False))[:MAX_TEXT], key=len)
        except ValueError:
            pass
    return text if len(text) >= MIN_TEXT else ""


def article(url: str):
    """Le texte de l'article, lu chez le journal sous notre vrai nom, comme son titre. Vide si le journal ne le donne pas (il refuse, ou
    read_text n'y trouve rien) ; None si la page ne répond pas maintenant. Rien n'en est gardé ici."""
    end = time.monotonic() + TOTAL
    try:
        _, connection, response = _ask(url, PAGE)
    except Unreadable as error:
        return "" if error.final else None
    try:
        kind = response.getheader("Content-Type") or ""
        if response.status != 200 or "html" not in kind.lower():
            return None if response.status >= 500 or response.status == 429 else ""
        page, whole = _body(response, end)
        return read_text(_text(page, kind)) or ("" if whole else None)
    except (OSError, http.client.HTTPException, zlib.error, ValueError):
        return None
    finally:
        connection.close()


def picture(url: str) -> Picture:
    """La photo d'un article, lue chez le journal par ce serveur : le journal ne voit pas qui l'affiche. Rien n'en est gardé."""
    end = time.monotonic() + TOTAL
    _, connection, response = _ask(url, "image/webp,image/jpeg,image/png")
    try:
        kind = (response.getheader("Content-Type") or "").split(";")[0].strip().lower()
        if response.status != 200 or kind not in PICTURES:
            raise Unreadable("pas une photo")
        data = bytearray()
        while time.monotonic() < end:
            chunk = response.read1(65536)
            if not chunk:
                return Picture(kind, bytes(data))
            data += chunk
            if len(data) > MAX_PICTURE:
                break
        raise Unreadable("photo trop lourde, ou trop lente")
    except (OSError, http.client.HTTPException, ValueError) as error:
        raise Unreadable(str(error))
    finally:
        connection.close()


def _text(page: bytes, kind: str) -> str:
    found = re.search(r"charset=[\"']?([\w-]+)", kind) \
        or re.search(r"charset=[\"']?([\w-]+)", page[:4096].decode("ascii", "replace"))
    try:
        return page.decode(found.group(1) if found else "utf-8", "replace")
    except LookupError:
        return page.decode("utf-8", "replace")


def read_tags(url: str, page: str) -> dict:
    """Le titre et la photo annoncés par la page (vignettes.py)."""
    title, photos = vignettes.announced(url, page, _public)
    return {"title": title[:MAX_TITLE], "image": photos[0] if photos else ""}


def _seen(url: str):
    """Ce que le site du journal répond pour cette photo : « ok », « heavy » (trop lourde pour une carte), « no » (elle n'existe plus, ou ce
    n'est pas une photo). None : il ne répond pas à ce serveur. Seuls les premiers octets sont lus ; rien n'en est gardé."""
    try:
        _, connection, response = _ask(url, "image/webp,image/jpeg,image/png")
    except Unreadable:
        return None
    try:
        if response.status != 200:
            return "no" if response.status in (404, 410) else None
        if not vignettes.is_photo(response.read(64)):
            return "no"
        return "heavy" if int(response.getheader("Content-Length") or 0) > MAX_PICTURE else "ok"
    except (OSError, http.client.HTTPException, ValueError):
        return None
    finally:
        connection.close()


def _choose(photos: list) -> str:
    """La première photo qui existe encore, en TRIES essais. Si le site ne répond pas à ce serveur, on n'insiste pas : on garde l'adresse que le
    journal annonce, et c'est l'appareil de la personne qui lit qui la demandera."""
    end, heavy = time.monotonic() + PATIENCE, ""
    for photo in photos[:TRIES]:
        seen = _seen(photo) if time.monotonic() < end else None
        if seen in ("ok", None):
            return photo
        if seen == "heavy":
            heavy = heavy or photo
    return heavy


def look(url: str):
    """{'title', 'image', 'tldr'} ; les deux premiers sont vides si le journal ne les donne pas. None si la page ne
    répond pas : on pourra réessayer plus tard. Avec 'missing' si le journal répond
    que la page n'existe pas ; avec 'silent' si la page s'ouvre sans donner de photo :
    un article tout juste publié peut recevoir la sienne un peu après.
    'tldr' : son texte se laisse-t-il lire, pour un résumé ? None si on ne le sait pas encore. Le texte, lui, n'est pas gardé."""
    try:
        url, page, whole = fetch(url)
    except Unreadable as error:
        if error.missing:
            return {"title": "", "image": "", "missing": True}
        return {"title": "", "image": "", "tldr": False} if error.final else None
    title, photos = vignettes.announced(url, page.partition("</head")[0], _public)
    image = _choose(photos)
    return {"title": title[:MAX_TITLE], "image": image, "silent": not image, "tldr": bool(read_text(page)) or (False if whole else None)}
