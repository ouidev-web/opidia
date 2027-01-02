"""L'API d'Opidia : reçoit une requête, rend une réponse.

Ce fichier ne sait pas s'il tourne sur un Mac (server/local.py) ou sur AWS
(server/aws.py) : les deux lui passent une Request et renvoient sa réponse.
"""
from __future__ import annotations

import json
import os
import re
import sys
import traceback
from http.cookies import CookieError, SimpleCookie
from urllib.parse import parse_qs, unquote

from pymongo.errors import PyMongoError

from . import accounts, admin, bref, communautes, fabrique, ia, medias, myia, partage, passkey, pile, posts, press, standing, suivis, themes, titres, topics, towns, wiki
from .version import CODE, VERSION
from .countries import COUNTRIES
from .db import ApiError, database, ensure_indexes

COOKIE = "opidia"
ADMIN_COOKIE = "opidia_admin"      # le suivi de l'équipe (server/admin.py) : une autre connexion, à part
MAX_BODY = 64 * 1024        # un texte long de 10 000 signes, dans n'importe quelle écriture

# Strict-Transport-Security : une fois reçu, le navigateur ne parle plus à ce site qu'en HTTPS, pendant un an.
# (Sur un Mac, en http://localhost, les navigateurs n'en tiennent pas compte.)
HEADERS = (("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store"),
           ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
           ("Strict-Transport-Security", "max-age=31536000"))


class Request:
    def __init__(self, method: str, path: str, query: str = "", headers=None, body: bytes = b"",
                 ip: str = ""):
        self.method, self.path, self.ip = method, path, ip or "?"
        self.query = parse_qs(query)
        self.headers = {k.lower(): v for k, v in (headers or {}).items()}
        self.raw = body
        self.cookie = None         # en-tête Set-Cookie à renvoyer
        self.db = self.account = None

    def param(self, name: str, default: str = "") -> str:
        return (self.query.get(name) or [default])[0]

    @property
    def lang(self) -> str:
        return "en" if self.param("lang") == "en" else "fr"

    @property
    def page(self) -> int:
        value = self.param("page", "0")
        return min(int(value), 100) if value.isdigit() else 0

    def _cookie(self, name: str):
        try:
            found = SimpleCookie(self.headers.get("cookie") or "").get(name)
        except CookieError:
            found = None
        return found.value if found else None

    def _keep(self, name: str, token, days: int, options: str) -> None:
        secure = "" if os.environ.get("OPIDIA_INSECURE_COOKIE") else "; Secure"
        self.cookie = "%s=%s; HttpOnly; Max-Age=%d; %s%s" % (
            name, token or "", days * 86400 if token else 0, options, secure)

    @property
    def token(self):
        return self._cookie(COOKIE)

    def set_token(self, token) -> None:
        self._keep(COOKIE, token, accounts.SESSION_DAYS, "Path=/; SameSite=Lax")

    @property
    def admin_token(self):
        return self._cookie(ADMIN_COOKIE)

    def set_admin_token(self, token) -> None:
        self._keep(ADMIN_COOKIE, token, admin.DAYS, "Path=/api/admin; SameSite=Strict")

    def json(self) -> dict:
        """Le corps doit être déclaré en JSON : un autre site ne peut pas l'envoyer
        au nom de la personne depuis un simple formulaire. On lit le type lui-même, avant le « ; » :
        « text/plain; application/json », qu'un formulaire peut envoyer, n'est pas du JSON."""
        kind = (self.headers.get("content-type") or "").split(";")[0].strip().lower()
        if kind != "application/json":
            raise ApiError(415, "request", "Le corps de la requête doit être en JSON.")
        if len(self.raw) > MAX_BODY:
            raise ApiError(413, "request", "Requête trop volumineuse.")
        try:
            data = json.loads(self.raw.decode("utf-8") or "{}")
        except ValueError:
            data = None
        if not isinstance(data, dict):
            raise ApiError(400, "request", "JSON invalide.")
        return data


# ---------------------------------------------------------------- adresses

def me(r):
    if r.account and accounts.pass_on(r.db):          # une place de pionnier a pu changer de main, peut-être la sienne
        r.account = r.db.accounts.find_one({"_id": r.account["_id"]})
    return {"account": accounts.private_view(r.account) if r.account else None,
            "balance": standing.balance(r.db, r.account) if r.account else None,
            "countries": list(COUNTRIES), "min_age": accounts.MIN_AGE,
            "phase": accounts.PHASE, "version": VERSION, **communities(r.account),
            "saved": suivis.keys(r.account) if r.account else [],                # « Mes enregistrements » : de quoi dessiner les signets
            "fabrique": fabrique.news(r.db, r.account) if r.account else 0,      # ce qui a bougé dans la Fabrique
            # « En bref » : à partir de combien de commentaires le bouton s'affiche ; 0 si l'IA n'est pas branchée
            "ai": posts.SUMMARY_MIN if ia.available() else 0}


def communities(account=None) -> dict:
    """Les groupes (communautes.py) et MyIA (myia.py). Fermés, rien n'en est dit. MyIA peut ne s'ouvrir d'abord qu'aux pionniers."""
    return {**({"communautes": True} if communautes.is_open() else {}), **({"myia": True} if myia.is_open(account) else {})}


def pioneers(r):
    """Pour la page d'accueil, sans compte : combien de places de pionnier il reste."""
    return {"places": accounts.PIONEERS, "left": accounts.places(r.db)}


def version(r):
    """Ce que tout le monde peut demander, sans compte : quelle version du code répond, à quelle étape
    du lancement, et où ce code est publié (rien tant qu'il ne l'est pas)."""
    return {"version": VERSION, "phase": accounts.PHASE, "code": CODE or None, **communities()}


def _with_key() -> None:
    if accounts.PHASE == "test":
        raise ApiError(404, "phase", "La clé d'accès arrive avec le pilote.")


def passkey_start(r, kind):
    """Avant de créer un compte ("new") ou d'entrer ("in") : le défi que l'appareil devra signer."""
    _with_key()
    return passkey.start_new(r.db, r.ip) if kind == "new" else passkey.start_in(r.db, r.ip)


def sign_up(r):
    data = r.json()
    if accounts.PHASE == "test":
        account = accounts.create(r.db, data.get("code"), r.ip)
    else:
        account = passkey.create(r.db, data.get("credential"), r.ip)
    r.set_token(accounts.open_session(r.db, account))
    return {"account": accounts.private_view(account)}


def log_in(r):
    data = r.json()
    if accounts.PHASE == "test":
        account = accounts.login(r.db, data.get("code"), r.ip)
    else:
        account = passkey.login(r.db, data.get("credential"), r.ip)
    r.set_token(accounts.open_session(r.db, account))
    return {"account": accounts.private_view(account)}


def log_out(r):
    accounts.close_session(r.db, r.token)
    r.set_token(None)
    return {"account": None}


def update_me(r):
    data = r.json()
    if "pseudo" in data:
        account = accounts.set_pseudo(r.db, r.account, data["pseudo"])
    elif "badge" in data:
        account = accounts.show_badge(r.db, r.account, data["badge"])
    elif "country" not in data and "town" in data:
        account = accounts.set_town(r.db, r.account, towns.choose(r.db, data["town"]))
    else:
        account = accounts.set_identity(r.db, r.account, data.get("country"), data.get("sex"),
                                        data.get("birth"), towns.choose(r.db, data.get("town")))
    return {"account": accounts.private_view(account)}


def find_towns(r):
    """Les communes d'un code postal. Il voyage dans le corps de la demande, pas dans l'adresse : les
    adresses demandées restent dans les journaux du serveur."""
    return {"towns": towns.search(r.db, r.account, r.json().get("zip"))}


def delete_me(r):
    posts.delete_account(r.db, r.account)
    r.set_token(None)
    return {"account": None}


def balance(r):
    return standing.balance(r.db, r.account)


def voice(r):
    data = r.json()
    standing.give(r.db, r.account, data.get("section"), data.get("to"))
    return standing.balance(r.db, r.account)


def rank(r):
    """person_country : le pays des personnalités classées, jamais celui des participants. « auto » : celui des cartes à noter de la
    personne (pile.land) ; « all », ou rien : tous. by=role : chaque catégorie donnée par rôles ou rubriques, là où l'on compare."""
    kind, group, role = r.param("kind") or "people", r.param("group") or "", r.param("role") or ""
    life, country, start = r.param("life") or "", r.param("person_country") or "", r.param("start") or "0"
    if kind not in topics.KINDS or group and group not in topics.GROUPS[kind] or life and life not in topics.LIVES \
            or country not in ("", "auto", pile.ALL) + COUNTRIES or not re.fullmatch(r"[0-9]{1,6}", start) \
            or role and role not in (topics.finer(kind, group) if group else ()):
        raise ApiError(400, "rank", "Ce classement n'existe pas.")
    if country == "auto":
        country = pile.land(r.db, r.account)[0] if kind == "people" else ""
    return topics.ranking(r.db, r.account, r.lang, kind, group, r.param("sort") or "median", role, life,
                          "" if country == pile.ALL else country, r.param("by") == "role", int(start))


def hot(r):
    return topics.hot(r.db, r.account, r.lang, r.param("kind", "people"), r.param("period", "week"), r.param("group"))


def deck(r):
    """En POST, le corps donne les cartes passées : elles ne s'écrivent ni dans l'adresse ni dans la base."""
    cards = pile.deck(r.db, r.account, r.lang, r.param("kind", "people"), r.param("group"), r.json() if r.method == "POST" else None)
    return dict(cards, shelf=accounts.shelf(r.account))          # l'écran vérifie que ces cartes sont bien pour le compte qu'il montre


def news(r):
    """Les résultats qui se sont ouverts sur des pages que la personne a notées ; en PUT, elle les a vus."""
    if r.method == "PUT":
        topics.seen(r.db, r.account, r.json().get("seen"))
    return topics.news(r.db, r.account, r.lang)


def pile_rules(r):
    """Le réglage de la pile : ses filtres, l'ordre des cartes et les centres d'intérêt. En POST : ce que donnerait un réglage, sans
    l'enregistrer."""
    if r.method == "POST":
        value = r.json()
        return pile.ahead(r.db, r.account, value, r.lang) if value.get("kind") == pile.BOTH else pile.counts(r.db, r.account, value)
    return pile.choose(r.db, r.account, r.json()) if r.method == "PUT" else pile.view(r.db, r.account)


def pile_fit(r):
    """« Ces suggestions vous correspondent-elles ? », une seule fois. La réponse s'ajoute à un total, sans le compte."""
    data = r.json()
    admin.fit(r.db, r.account, data.get("answer"), data.get("passed"))
    return {"account": accounts.private_view(dict(r.account, fit=True))}


def saved(r):
    """« Mes enregistrements » : les pages gardées pour y revenir (suivis.py). ?top=3 : les trois dernières, pour le profil."""
    if r.method == "PUT":
        data = r.json()
        return suivis.keep(r.db, r.account, data.get("kind"), data.get("id"), data.get("on"), data.get("back"))
    return suivis.mine(r.db, r.account, r.lang, 3 if r.param("top") == "3" else None)


def papers(r):
    """« Pour vous » : régler son fil de presse."""
    if r.method == "PUT":
        return posts.set_papers(r.db, r.account, r.json())
    return posts.papers(r.db, r.account)


def summary(r):
    """« En bref » : le résumé des commentaires d'un fil. La demande est dans le corps, pas dans l'adresse."""
    data = r.json()
    return posts.summary(r.db, r.account, data.get("kind"), data.get("target"), r.lang)


def welcome(r):
    """Sans `interests` : l'accueil d'après l'inscription est vu. Avec : la réponse à la question sur le projet, posée à la visite
    suivante ; les raisons cochées sont comptées sans le compte, et en retour vient ce que les autres ont coché (des totaux)."""
    kept = admin.welcome(r.db, r.account, r.json().get("interests"), r.lang)
    return {"account": accounts.private_view(kept), "others": admin.others(r.db)}


def open_topic(r):
    """Une page trouvée par la recherche : on rend (ou crée) le sujet correspondant."""
    data = r.json()
    topic = topics.ensure(r.db, data.get("lang"), data.get("title"))
    return topics.full_view(r.db, topics.complete(r.db, topic, r.lang), r.lang, r.account)


def topic(r, qid):
    found = topics.complete(r.db, topics.get(r.db, qid), r.lang)
    view = topics.full_view(r.db, found, r.lang, r.account)
    if view["rated"] and view["open"]:          # le résultat est sous ses yeux : plus besoin de l'annoncer
        topics.seen(r.db, r.account, [qid])
    return view


def rate(r, qid):
    value = r.json().get("value")
    topics.rate(r.db, r.account, qid, value)
    communautes.follow(r.db, r.account, qid, value if value in topics.VALUES else None)
    return topics.full_view(r.db, topics.get(r.db, qid), r.lang, r.account)


def unrate(r, qid):
    topics.unrate(r.db, r.account, qid)
    communautes.follow(r.db, r.account, qid, None)
    return topics.full_view(r.db, topics.get(r.db, qid), r.lang, r.account)


def topic_comments(r, qid):
    topics.opened(r.db, qid)
    return {"items": posts.thread(r.db, r.account, "topic", qid, r.param("sort", "top"))}


def topic_history(r, qid):
    return topics.history(r.db, topics.opened(r.db, qid), r.param("period", "week"), r.lang)


def link_comments(r, item_id):
    return {"items": posts.thread(r.db, r.account, "link", item_id, r.param("sort", "top"))}


def comment(r):
    data = r.json()
    item = posts.comment(r.db, r.account, data.get("kind"), data.get("target"), data.get("text"),
                         data.get("parent"))
    return {"id": item["_id"]}


def delete_comment(r, item_id):
    posts.delete_comment(r.db, r.account, item_id)
    return {}


def links(r):
    return posts.links(r.db, r.account, r.lang, r.param("topic"), r.param("sort", "top"), r.page, r.param("section"), r.param("at"), r.param("far") == "1")


def links_mine(r):
    """« Pour vous », avec ce que l'appareil de la personne retient : dans le corps de la demande, jamais dans l'adresse (pour_vous.py)."""
    return posts.links(r.db, r.account, r.lang, sort="mine", page=r.page, section=r.param("section"), at=r.param("at"), far=r.param("far") == "1", sent=r.json())


def link_brief(r, item_id):
    """« En bref » : le résumé d'un article."""
    return posts.brief(r.db, r.account, item_id, r.lang)


def links_tldr(r):
    """« En bref » : lit les articles dont on ne sait pas encore s'ils se laissent résumer (bref.py), quelques-uns à la fois. « more » : il en reste."""
    return bref.fill(r.db)


def links_themes(r):
    """Après un partage : l'IA lit les titres qu'elle n'a pas encore lus, pour leurs thèmes (themes.py) et pour les traduire (titres.py).
    « more » : il en reste, l'app redemande. Rien à dire à la personne."""
    themes.fill(r.db)
    return {"more": titres.fill(r.db, topics._ai_turn)}


def set_lang(r):
    return accounts.set_lang(r.db, r.account, r.json().get("lang"))


def links_hot(r):
    return posts.hot(r.db, r.account, r.lang)


def press_list(r):
    return {"items": medias.LIST}


def preview(r):
    return posts.preview(r.db, r.account, r.json().get("url"))


def share(r):
    data = r.json()
    item, new = posts.share(r.db, r.account, data.get("url"), data.get("title"), data.get("topic"),
                            data.get("section"))
    return {"id": item["_id"], "new": new}


def link_topic(r, item_id):
    posts.set_topic(r.db, r.account, item_id, r.json().get("topic"))
    return posts.link(r.db, r.account, item_id, r.lang)


def link(r, item_id):
    return posts.link(r.db, r.account, item_id, r.lang)


def shared_page(r, item):
    return partage.page(r.db, item, r.lang)


def link_photo(r, item_id):
    return posts.read_again(r.db, item_id, r.lang)


def delete_link(r, item_id):
    posts.delete_link(r.db, r.account, item_id)
    return {}


def blogs(r):
    return posts.blogs(r.db, r.account, r.param("sort", "recent"), r.page)


def write_blog(r):
    data = r.json()
    return {"id": posts.write(r.db, r.account, data.get("title"), data.get("text"),
                              data.get("section"))["_id"]}


def blog(r, item_id):
    return posts.blog(r.db, r.account, item_id)


def delete_blog(r, item_id):
    posts.delete_blog(r.db, r.account, item_id)
    return {}


def blog_comments(r, item_id):
    return {"items": posts.thread(r.db, r.account, "blog", item_id, r.param("sort", "top"))}


def push(r):
    data = r.json()
    return posts.push(r.db, r.account, data.get("kind"), data.get("id"), data.get("value"))


def report(r):
    data = r.json()
    posts.report(r.db, r.account, data.get("kind"), data.get("id"))
    return {}


def feed(r):
    return posts.feed(r.db, r.account, r.lang, r.param("sort", "recent"), r.page)


def search(r):
    return posts.search(r.db, r.account, r.lang, r.param("q"), r.param("in"))


def profile(r, pseudo):
    return posts.profile(r.db, r.account, unquote(pseudo), r.lang)


def feedback(r):
    """« Votre avis sur Opidia » : un mot à l'équipe. Un lecteur peut l'envoyer aussi."""
    data = r.json()
    admin.send(r.db, r.account, data.get("kind"), data.get("text"), r.lang)
    return {}


def workshop(r):
    return fabrique.page(r.db, r.account, r.lang)


def workshop_item(r, item_id):
    return fabrique.one(r.db, r.account, item_id, r.lang)


def workshop_write(r):
    data = r.json()
    if data.get("theme"):
        return {"id": fabrique.start(r.db, r.account, data["theme"], data.get("title"), data.get("text"))["_id"]}
    return {"id": fabrique.write(r.db, r.account, data.get("text"), data.get("of"), data.get("idea"), data.get("after"))["_id"]}


def workshop_note(r, item_id):
    fabrique.note(r.db, r.account, item_id, r.json().get("value"))
    return fabrique.one(r.db, r.account, item_id, r.lang)


def workshop_check(r, item_id):
    fabrique.check(r.db, r.account, item_id, r.json().get("ok"))
    return fabrique.one(r.db, r.account, item_id, r.lang)


def workshop_report(r, item_id):
    fabrique.report(r.db, r.account, item_id)
    return {}


def workshop_erase(r, item_id):
    fabrique.erase(r.db, r.account, item_id)
    return {}


def admin_in(r):
    r.set_admin_token(admin.enter(r.db, r.json().get("key"), r.ip))
    return {}


def admin_out(r):
    admin.leave(r.db, r.admin_token)
    r.set_admin_token(None)
    return {}


def admin_stats(r):
    return admin.stats(r.db, r.lang)


def admin_messages(r):
    return admin.messages(r.db, r.param("kind"), r.page)


def admin_mark(r, item_id):
    admin.mark(r.db, item_id, r.json().get("done"))
    return {}


def admin_workshop(r):
    return fabrique.board(r.db)


def admin_publish(r):
    data = r.json()
    return {"id": fabrique.publish(r.db, data.get("kind"), data.get("text"), data.get("en"), data.get("of"),
                                   data.get("theme"))["_id"]}


def admin_decide(r, item_id):
    """Une question : la mettre en avant, ou s'engager à suivre son résultat. Une proposition : lui répondre."""
    data = r.json()
    if data.get("front") is True:
        fabrique.lead(r.db, item_id)
    elif "binding" in data:
        fabrique.bind(r.db, item_id, data["binding"])
    else:
        fabrique.decide(r.db, item_id, data.get("state"), data.get("why"), data.get("en"), data.get("due"))
    return {}


def admin_remove(r, item_id):
    fabrique.remove(r.db, item_id)
    return {}


def admin_links(r):
    return posts.by_founder(r.db, r.page)


def admin_preview(r):
    return posts.preview(r.db, None, r.json().get("url"))


def admin_share(r):
    data = r.json()
    item, new = posts.share(r.db, None, data.get("url"), data.get("title"), section=data.get("section"))
    return {"id": item["_id"], "new": new}


def admin_unshare(r, item_id):
    posts.delete_link(r.db, None, item_id)
    return {}


def admin_communities(r):
    """Les signalements des groupes. Fermés, il n'y a rien à lire."""
    return {"open": communautes.is_open(), "items": communautes.reported(r.db) if communautes.is_open() else []}


def admin_community(r, item_id):
    communautes.settle(r.db, item_id, r.json().get("do"))
    return {}


# Qui peut appeler : tout le monde (0), une personne connectée (1), ou une personne qui a aussi indiqué
# nationalité, sexe et année de naissance (2). Lire demande seulement d'être connecté : c'est le mode lecteur
# (« Pour lire, une clé d'accès suffit »). Noter, écrire, pousser, signaler ou donner sa voix demande le niveau 2.
# TEAM : l'équipe, avec sa propre clé. Un compte, quel qu'il soit, n'y donne pas accès.
# Charte : « MyIA ne donnera jamais une note à votre place. » Une note n'entre que par PUT /api/topics/…/rating, avec la
# connexion d'une personne. Aucune ligne de ce serveur n'en donne une à sa place.
TEAM = "team"
QID, ID = r"(Q[0-9]{1,12})", r"([0-9a-f]{24})"
ROUTES = [(m, re.compile(p), who, f) for m, p, who, f in (
    ("GET", r"/api/me", 0, me),
    ("GET", r"/api/version", 0, version),
    ("GET", r"/api/pioneers", 0, pioneers),
    ("GET", r"/api/p/(Q[0-9]{1,12}|[0-9a-f]{24})", 0, shared_page),
    ("POST", r"/api/passkey/(new|in)", 0, passkey_start),
    ("POST", r"/api/account", 0, sign_up),
    ("POST", r"/api/session", 0, log_in),
    ("DELETE", r"/api/session", 0, log_out),
    ("PUT", r"/api/me", 1, update_me),
    ("PUT", r"/api/me/lang", 1, set_lang),
    ("DELETE", r"/api/me", 1, delete_me),
    ("POST", r"/api/towns", 1, find_towns),
    ("GET", r"/api/balance", 1, balance),
    ("PUT", r"/api/voice", 2, voice),
    ("GET", r"/api/rank", 1, rank),
    ("GET", r"/api/hot", 1, hot),
    ("GET", r"/api/deck", 1, deck),
    ("POST", r"/api/deck", 1, deck),
    ("GET", r"/api/news", 1, news),
    ("PUT", r"/api/news", 1, news),
    ("GET", r"/api/pile", 1, pile_rules),
    ("PUT", r"/api/pile", 1, pile_rules),
    ("POST", r"/api/pile", 1, pile_rules),
    ("POST", r"/api/pile/fit", 1, pile_fit),
    ("GET", r"/api/saved", 1, saved),
    ("PUT", r"/api/saved", 1, saved),
    ("GET", r"/api/papers", 1, papers),
    ("PUT", r"/api/papers", 1, papers),
    ("GET", r"/api/medias", 1, press_list),
    ("POST", r"/api/summary", 1, summary),
    ("POST", r"/api/welcome", 1, welcome),
    ("POST", r"/api/topics", 1, open_topic),
    ("GET", r"/api/topics/" + QID, 1, topic),
    ("PUT", r"/api/topics/" + QID + "/rating", 2, rate),
    ("DELETE", r"/api/topics/" + QID + "/rating", 2, unrate),
    ("GET", r"/api/topics/" + QID + "/comments", 1, topic_comments),
    ("GET", r"/api/topics/" + QID + "/history", 1, topic_history),
    ("GET", r"/api/links", 1, links),
    ("GET", r"/api/links/hot", 1, links_hot),
    ("POST", r"/api/links/" + ID + "/brief", 1, link_brief),
    ("POST", r"/api/links/themes", 1, links_themes),
    ("POST", r"/api/links/tldr", 1, links_tldr),
    ("POST", r"/api/links/mine", 1, links_mine),
    ("POST", r"/api/links", 2, share),
    ("POST", r"/api/preview", 2, preview),
    ("GET", r"/api/links/" + ID, 1, link),
    ("PUT", r"/api/links/" + ID, 2, link_topic),
    ("DELETE", r"/api/links/" + ID, 2, delete_link),
    ("POST", r"/api/links/" + ID + "/photo", 1, link_photo),
    ("GET", r"/api/links/" + ID + "/comments", 1, link_comments),
    ("GET", r"/api/blogs", 1, blogs),
    ("POST", r"/api/blogs", 2, write_blog),
    ("GET", r"/api/blogs/" + ID, 1, blog),
    ("DELETE", r"/api/blogs/" + ID, 2, delete_blog),
    ("GET", r"/api/blogs/" + ID + "/comments", 1, blog_comments),
    ("POST", r"/api/comments", 2, comment),
    ("DELETE", r"/api/comments/" + ID, 2, delete_comment),
    ("PUT", r"/api/push", 2, push),
    ("POST", r"/api/report", 2, report),
    ("GET", r"/api/feed", 1, feed),
    ("GET", r"/api/search", 1, search),
    ("GET", r"/api/people/([^/]{3,200})", 1, profile),
    ("POST", r"/api/feedback", 1, feedback),
    ("GET", r"/api/fabrique", 1, workshop),
    ("POST", r"/api/fabrique", 2, workshop_write),
    ("GET", r"/api/fabrique/" + ID, 1, workshop_item),
    ("DELETE", r"/api/fabrique/" + ID, 2, workshop_erase),
    ("PUT", r"/api/fabrique/" + ID + "/note", 2, workshop_note),
    ("PUT", r"/api/fabrique/" + ID + "/check", 2, workshop_check),
    ("POST", r"/api/fabrique/" + ID + "/report", 2, workshop_report),
    ("POST", r"/api/admin/session", 0, admin_in),
    ("DELETE", r"/api/admin/session", 0, admin_out),
    ("GET", r"/api/admin/stats", TEAM, admin_stats),
    ("GET", r"/api/admin/feedback", TEAM, admin_messages),
    ("PUT", r"/api/admin/feedback/" + ID, TEAM, admin_mark),
    ("GET", r"/api/admin/fabrique", TEAM, admin_workshop),
    ("POST", r"/api/admin/fabrique", TEAM, admin_publish),
    ("PUT", r"/api/admin/fabrique/" + ID, TEAM, admin_decide),
    ("DELETE", r"/api/admin/fabrique/" + ID, TEAM, admin_remove),
    ("GET", r"/api/admin/links", TEAM, admin_links),
    ("POST", r"/api/admin/links", TEAM, admin_share),
    ("POST", r"/api/admin/links/themes", TEAM, links_themes),
    ("POST", r"/api/admin/preview", TEAM, admin_preview),
    ("DELETE", r"/api/admin/links/" + ID, TEAM, admin_unshare),
    ("GET", r"/api/admin/communautes", TEAM, admin_communities),
    ("PUT", r"/api/admin/communautes/" + ID, TEAM, admin_community),
) + communautes.ROUTES + myia.ROUTES]

_ready = set()


def prepare(db) -> None:
    """Une fois par processus : les index, et les sujets de départ."""
    if db.name not in _ready:
        ensure_indexes(db)
        accounts.migrate(db)
        topics.migrate(db)
        posts.migrate(db)
        topics.load_seed(db)
        standing.migrate(db)
        fabrique.migrate(db)
        if communautes.is_open():
            communautes.prepare(db)
        if myia.is_on():
            myia.prepare(db)
        _ready.add(db.name)


def _run(r: Request):
    for method, pattern, who, function in ROUTES:
        match = pattern.fullmatch(r.path)
        if not match or method != r.method:
            continue
        r.db = r.db if r.db is not None else database()
        prepare(r.db)
        if who == TEAM:
            admin.check(r.db, r.admin_token)
            return 200, function(r, *match.groups())
        r.account = accounts.from_token(r.db, r.token)
        if who and r.account is None:
            raise ApiError(401, "sign_in", "Connectez-vous.")
        if who == 2 and not accounts.is_complete(r.account):
            raise ApiError(403, "incomplete", "Indiquez d'abord nationalité, sexe et année de naissance.")
        return 200, function(r, *match.groups())
    raise ApiError(404, "address", "Adresse inconnue.")


def _trace(r: Request) -> None:
    """Une panne, dans le journal du serveur : de quelle sorte, et où dans le code. Pour MyIA, sans le message de l'erreur : il pourrait citer un goût."""
    if r.path.startswith("/api/myia"):
        kind, _, where = sys.exc_info()
        print("".join(traceback.format_tb(where)) + kind.__name__, file=sys.stderr)
    else:
        traceback.print_exc(file=sys.stderr)


def handle(r: Request):
    """Renvoie (statut, [(en-tête, valeur)], corps)."""
    try:
        status, payload = _run(r)
    except ApiError as error:
        status, payload = error.status, {"error": error.code, "message": error.message}
    except wiki.WikiBusy as busy:
        status, payload = 429, {"error": "wiki_busy", "message": "Wikipédia demande de ralentir.",
                                "retry_after": busy.retry_after}
    except wiki.WikiUnavailable:
        status, payload = 502, {"error": "wiki_down", "message": "Wikipédia est injoignable."}
    except PyMongoError:
        _trace(r)
        status, payload = 503, {"error": "database", "message": "Base de données injoignable."}
    except Exception:
        _trace(r)
        status, payload = 500, {"error": "server", "message": "Erreur interne du serveur."}
    if isinstance(payload, press.Picture):          # une photo : le navigateur la garde un jour
        return status, [("Content-Type", payload.kind), ("Cache-Control", "private, max-age=86400")] + list(HEADERS[2:]), payload.data
    if isinstance(payload, partage.Page):          # un lien partagé : une page, pas des données. Les moteurs de recherche ne la gardent pas
        return status, [("Content-Type", "text/html; charset=utf-8"), ("Content-Security-Policy", partage.CSP), ("X-Robots-Tag", "noindex")] + list(HEADERS[1:]), payload.html.encode("utf-8")
    headers = list(HEADERS)
    if r.cookie:
        headers.append(("Set-Cookie", r.cookie))
    return status, headers, json.dumps(payload, ensure_ascii=False).encode("utf-8")
