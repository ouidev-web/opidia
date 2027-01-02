"""Un lien d'Opidia envoyé dans une messagerie ou sur un réseau : /api/p/<page>.

Dans l'adresse de l'app, ce qui suit « # » ne quitte pas le navigateur : une messagerie ne peut pas savoir de quelle page il s'agit.
Cette adresse-ci lui donne un titre, quelques mots et une image, puis ouvre l'app sur la page.

Elle se lit sans compte. Elle ne montre donc que ce que Wikipédia ou le journal montrent déjà à tout le monde : ni note, ni résultat, ni commentaire,
ni qui a proposé l'article. Le lien est le même pour tous : rien n'y dit qui l'a envoyé.
"""
from __future__ import annotations

import base64
import hashlib
from html import escape as _escape
from typing import NamedTuple

from . import medias, passkey, posts, titres, topics
from .db import ApiError

MAX_WORDS = 180          # les messageries coupent la description bien avant
WORDS = {"fr": {"none": "Votre avis compte, même si vous ne publiez jamais une ligne.", "link": "Un article de %s, à lire et à discuter sur Opidia.", "open": "Ouvrir dans Opidia"},
         "en": {"none": "Your opinion counts, even if you never publish a line.", "link": "An article from %s, to read and discuss on Opidia.", "open": "Open in Opidia"}}
LOGO = "/apple-touch-icon.png"          # une page sans photo montre le logo

# La page ouvre l'app tout de suite. Un renvoi du serveur (302) mènerait aussi la messagerie vers l'app, où elle ne trouverait plus le titre.
_GO = "location.replace(document.querySelector('a').href)"
CSP = ("default-src 'none'; script-src 'sha256-%s'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
       % base64.b64encode(hashlib.sha256(_GO.encode()).digest()).decode())


class Page(NamedTuple):
    html: str


def escape(text: str) -> str:
    """Pour une valeur entre guillemets doubles. L'apostrophe reste telle quelle : des messageries montreraient son code."""
    return _escape(text).replace("&#x27;", "'")


def _short(text: str) -> str:
    text = " ".join((text or "").split())
    text = text[:1].upper() + text[1:]
    return text if len(text) <= MAX_WORDS else text[:MAX_WORDS].rsplit(" ", 1)[0].rstrip(" ,;:.") + "…"


def _topic(db, qid: str, lang: str) -> tuple:
    topic = topics.get(db, qid)
    row, page = topics.row_view(topic, lang), topic["pages"][topics.page_lang(topic, lang)]
    return "topic", row["title"], row["desc"] or page["desc"] or page["extract"], "" if topic.get("closed") else row["image"]


def _link(db, item_id: str, lang: str) -> tuple:
    link = posts._visible(db, "link", item_id)
    return "link", titres.shown(link, lang)[0], WORDS[lang]["link"] % (medias.name(link["source"]) or link["source"]), link.get("image", "")


def page(db, item: str, lang: str) -> Page:
    """Une page inconnue, ou un article retiré depuis, s'ouvre quand même : l'aperçu est alors celui d'Opidia, et l'app dit ce qu'il en est."""
    kind = "topic" if item.startswith("Q") else "link"
    try:
        kind, title, words, image = (_topic if kind == "topic" else _link)(db, item, lang)
    except ApiError:
        title, words, image = "Opidia", WORDS[lang]["none"], ""
    site = passkey.site()
    tags = (("og:type", "website"), ("og:site_name", "Opidia"), ("og:url", "%s/api/p/%s%s" % (site, item, "?lang=en" if lang == "en" else "")), ("og:title", title),
            ("og:description", _short(words)), ("og:image", image if image.startswith("https://") else site + LOGO), ("og:locale", "en_GB" if lang == "en" else "fr_FR"))
    return Page("""<!DOCTYPE html>
<html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark">
<title>%s</title><meta name="description" content="%s">
%s
</head><body><p><a href="/app.html#%s/%s">%s</a></p><script>%s</script></body></html>
""" % (lang, escape(title if title == "Opidia" else title + " · Opidia"), escape(_short(words)),
       "\n".join('<meta property="%s" content="%s">' % (name, escape(value)) for name, value in tags), kind, item, WORDS[lang]["open"], _GO))
