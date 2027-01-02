"""Ce que les gens écrivent et partagent : commentaires, articles de presse, textes longs, ▲ et ▼.

Transparence : « Ce classement est distinct de la note d'un sujet. » Un ▲ sur un article (push) le fait monter ; une note (topics.py)
dit ce qu'on pense du sujet. L'ordre de la Une est dans une.py.
"""
from __future__ import annotations

import datetime
import re
import secrets
import unicodedata

from pymongo.errors import DuplicateKeyError

from . import accounts, bref, communautes, fabrique, ia, medias, myia, pour_vous, press, priorites, standing, themes, titres, topics, une
from .db import ApiError, clean_text, hit, iso, now, recount

MAX_TEXT = 1000
MAX_BLOG = 10000        # un texte long : dix fois la place d'un commentaire
MAX_BLOG_TITLE = 120
START = 280             # dans la liste, on ne montre que le début d'un texte long
PAGE = 30

MAX_POSTS_PER_HOUR = 60
LOOKS = 2               # relectures, au plus, d'un article resté sans photo
MAX_PAPERS = 40         # « Mes journaux » : autant qu'on en choisit raisonnablement
PAPERS_SHOWN = 60       # journaux proposés : ceux dont on a partagé le plus d'articles
SUMMARY_MIN = 6         # « En bref » : le résumé d'une discussion de plus de cinq commentaires
MAX_SUMMARIES_PER_HOUR = 30


def _not_too_many(db, account: dict) -> None:
    if not hit(db, "post|" + account["_id"], MAX_POSTS_PER_HOUR, 3600):
        raise ApiError(429, "too_many", "Vous publiez beaucoup. Réessayez plus tard.")


def _shelf(db, kind):
    """Où sont rangés les commentaires, les articles de presse et les textes longs."""
    if not isinstance(kind, str) or kind not in ("comment", "link", "blog"):
        raise ApiError(400, "item", "Élément inconnu.")
    return {"comment": db.comments, "link": db.links, "blog": db.blogs}[kind]


def _visible(db, kind: str, item_id) -> dict:
    shelf = _shelf(db, kind)
    query = {"_id": item_id if isinstance(item_id, str) else "", "hidden": False}
    if kind != "link":
        query["deleted"] = False
    item = shelf.find_one(query)
    if item is None:
        raise ApiError(404, "item", "Cet élément n'existe plus.")
    return item


# ------------------------------------------------------------ commentaires

def comment(db, account: dict, kind, target, text, parent=None) -> dict:
    """Commente un sujet, un article ou un texte long, ou répond à un commentaire."""
    text = clean_text(text, MAX_TEXT, "text")
    if kind == "topic":
        section = topics.opened(db, target)["section"]
    elif kind in ("link", "blog"):
        section = _visible(db, kind, target)["section"]
    else:
        raise ApiError(400, "item", "Élément inconnu.")
    if parent is not None:
        above = _visible(db, "comment", parent)
        if (above["kind"], above["target"]) != (kind, target):
            raise ApiError(400, "item", "Élément inconnu.")
        parent = above["parent"] or above["_id"]      # un seul niveau de réponses
    standing.check(db, account, "replies" if parent else "comments", section)
    _not_too_many(db, account)
    item = {"_id": secrets.token_hex(12), "kind": kind, "target": target, "parent": parent,
            "section": section, "account": account["_id"], "text": text, "at": now(), "up": 0, "down": 0, "score": 0,
            "deleted": False, "hidden": False}
    db.comments.insert_one(item)
    _recount(db, item)
    standing.refresh(db, account["_id"], section)
    return item


def _recount(db, item: dict) -> None:
    if item["kind"] in ("link", "blog"):
        recount(_shelf(db, item["kind"]), {"_id": item["target"]}, "comments", lambda: {
            "comments": db.comments.count_documents({"kind": item["kind"], "target": item["target"],
                                                     "deleted": False, "hidden": False})})


def thread(db, account: dict, kind: str, target: str, sort: str = "top") -> list:
    """Les commentaires d'un sujet, d'un article ou d'un texte long, chacun avec ses réponses."""
    if kind == "link":
        _visible(db, kind, target)
    found = list(db.comments.find({"kind": kind, "target": target, "hidden": False})
                 .sort("at", -1).limit(1000))
    views = _comment_views(db, account, found)
    replies = {}
    for item, view in zip(found, views):
        if item["parent"] and not item["deleted"]:
            replies.setdefault(item["parent"], []).insert(0, view)
    out = []
    for item, view in zip(found, views):
        if item["parent"]:
            continue
        view["replies"] = replies.get(item["_id"], [])
        if not item["deleted"] or view["replies"]:
            out.append(view)
    if sort != "recent":
        out.sort(key=lambda v: -v["score"])           # à égalité, le plus récent d'abord
    return out


def _authors(db, items) -> dict:
    ids = {i["account"] for i in items if i.get("account")}
    return {a["_id"]: accounts.author_view(a) for a in db.accounts.find({"_id": {"$in": list(ids)}})}


def _my_pushes(db, account: dict, items) -> dict:
    return {p["item"]: p["value"] for p in db.pushes.find(
        {"account": account["_id"], "item": {"$in": [i["_id"] for i in items]}})}


def _common(item: dict, account: dict, authors: dict, pushes: dict, levels: dict) -> dict:
    return {"section": item["section"], "level": levels.get((item.get("account"), item["section"])),
            "id": item["_id"], "at": iso(item["at"]), "score": item["score"],
            "my": pushes.get(item["_id"], 0), "mine": item.get("account") == account["_id"],
            "author": authors.get(item.get("account")) or dict({"pseudo": None}, **({"founder": True} if item.get("founder") else {}))}


def _comment_views(db, account: dict, items) -> list:
    authors, pushes = _authors(db, items), _my_pushes(db, account, items)
    levels = standing.levels(db, authors)
    out = []
    for item in items:
        view = dict(_common(item, account, authors, pushes, levels), type="comment", text=item["text"],
                    parent=item["parent"], deleted=item["deleted"])
        out.append(view)
    return out


def delete_comment(db, account: dict, item_id: str) -> None:
    item = _visible(db, "comment", item_id)
    if item["account"] != account["_id"]:
        raise ApiError(403, "not_yours", "Ce commentaire n'est pas à vous.")
    _erase(db, item)


def _erase(db, item: dict) -> None:
    db.comments.update_one({"_id": item["_id"]},
                           {"$set": {"deleted": True, "text": "", "account": None}})
    db.summaries.delete_many({"kind": item["kind"], "target": item["target"]})      # le résumé le citait peut-être
    _recount(db, item)
    standing.refresh(db, item["account"], item["section"])


# ---------------------------------------------- « En bref » : le résumé d'un fil

def summary(db, account: dict, kind, target, lang: str) -> dict:
    """Le résumé des commentaires d'un article, d'un sujet ou d'un texte long, écrit par l'IA (server/ia.py) quand
    quelqu'un le demande.

    Seuls le titre et le texte des commentaires partent chez le fournisseur. Le programme n'y ajoute aucun pseudonyme ;
    ce que quelqu'un a écrit dans un commentaire, un nom par exemple, part avec lui. Le résumé est
    gardé tant que le fil ne change pas : une seule demande à l'IA par état du fil et par langue."""
    if kind == "topic":
        topic = topics.opened(db, target)
        title = topic["titles"].get(lang) or topic.get("name") or next(iter(topic["titles"].values()), "")
    elif kind in ("link", "blog"):
        title = _visible(db, kind, target)["title"]
    else:
        raise ApiError(400, "item", "Élément inconnu.")
    found = list(db.comments.find({"kind": kind, "target": target, "hidden": False, "deleted": False},
                                  {"text": 1, "at": 1}).sort("at", 1).limit(300))
    if len(found) < SUMMARY_MIN:
        raise ApiError(409, "summary_few", "Pas encore assez de commentaires à résumer.")
    state = {"n": len(found), "last": iso(found[-1]["at"])}
    key = "%s|%s|%s" % (kind, target, lang)
    kept = db.summaries.find_one({"_id": key})
    if not kept or {"n": kept["n"], "last": kept["last"]} != state:
        if not hit(db, "summary|" + account["_id"], MAX_SUMMARIES_PER_HOUR, 3600):
            raise ApiError(429, "too_many", "Vous demandez beaucoup de résumés. Réessayez plus tard.")
        text = ia.summarize(title, [c["text"] for c in found], lang) if topics._ai_turn(db) else None
        if not text:
            raise ApiError(503, "summary_off", "Le résumé n'est pas disponible pour le moment.")
        kept = dict(state, _id=key, kind=kind, target=target, text=text, at=now())
        db.summaries.replace_one({"_id": key}, kept, upsert=True)
    return {"text": kept["text"], "n": kept["n"], "at": iso(kept["at"])}


def brief(db, account: dict, link_id, lang: str) -> dict:
    """« En bref » sur un article : son résumé, écrit par l'IA quand quelqu'un le demande, puis gardé quelques jours (bref.py). Elle dit aussi de quels
    thèmes il parle : l'article les garde (themes.py)."""
    link = _visible(db, "link", link_id)

    def turn():
        if not hit(db, "summary|" + account["_id"], MAX_SUMMARIES_PER_HOUR, 3600):
            raise ApiError(429, "too_many", "Vous demandez beaucoup de résumés. Réessayez plus tard.")
    found = bref.of(db, link["url"], link["title"], link["source"], lang, turn)
    bref.learn(db.links, link, found)
    themes.from_text(db, link["_id"], found["themes"])
    return found


# -------------------------------------------------------- articles de presse
#
# Pas encore construit : le rectificatif. Un article partagé ne suit pas les corrections du journal.

def _kept(db, url: str):
    return db.previews.find_one({"_id": press.key(url), "expires_at": {"$gt": now()}})


def _previewed(db, url: str) -> dict:
    """Le titre et la photo de l'article, lus une fois puis gardés un jour ; une demi-heure s'il manque la photo.

    Une page que le journal dit absente (404, 410) est refusée : sinon, il suffirait d'inventer une adresse
    chez un vrai journal pour lui faire dire n'importe quoi. Cette réponse-là n'est gardée que dix minutes :
    un article tout juste publié peut ne pas être encore servi."""
    found = _kept(db, url)
    if not found:
        found = press.look(url)
        if found is None:
            return {"title": "", "image": "", "silent": True}
        keep = datetime.timedelta(minutes=10 if found.get("missing") else 30 if found.get("silent") else 24 * 60)
        db.previews.replace_one({"_id": press.key(url)}, dict(found, expires_at=now() + keep), upsert=True)
    if found.get("missing"):
        raise ApiError(400, "link_missing", "Le journal répond que cette page n'existe pas.")
    return found


def _from_press(url) -> str:
    """L'adresse, si elle mène à un article d'un média de la liste (medias.py)."""
    url = press.clean_url(url)
    if not medias.listed(press.source(url)):
        raise ApiError(400, "not_listed", "Ce site n'est pas dans la liste des médias d'Opidia.")
    if not medias.article(url):
        raise ApiError(400, "not_article", "Cette adresse mène à un accueil ou à une rubrique, pas à un article.")
    return url


def preview(db, account, url) -> dict:
    """Ce qu'on montre dès que l'adresse est collée, avant de publier. Sans compte : le fondateur (share)."""
    url = _from_press(url)
    known = db.links.find_one({"key": press.key(url), "hidden": False}, {"_id": 1})
    if known:
        return {"known": known["_id"]}
    if account and not hit(db, "preview|" + account["_id"], MAX_POSTS_PER_HOUR, 3600):
        raise ApiError(429, "too_many", "Vous publiez beaucoup. Réessayez plus tard.")
    found = _previewed(db, url)
    return {"known": None, "title": found["title"], "image": found["image"],
            "source": press.source(url), "guess": "" if found["title"] else press.guess_title(url),
            "section": press.guess_section(url) or standing.DEFAULT}


def share(db, account, url, title, topic=None, section=None) -> tuple:
    """Ajoute un article. Renvoie (article, nouveau ?) : déjà partagé, on rend le premier.

    Le titre du journal passe avant celui de la personne. `title` ne sert que si le journal ne donne pas
    le sien (il refuse les robots, ou il est en panne) : l'article garde alors la marque `typed`, et l'écran
    dit que ce titre vient de la personne qui partage, pas du journal.
    La catégorie est celle du sujet, sinon celle que la personne a choisie.
    Sans compte, c'est le fondateur, depuis la page de l'équipe : ni solde ni nombre par heure, le temps du pilote (standing.founder).
    L'article le dit, et suit pour le reste les mêmes règles. S'il l'avait supprimé (delete_link), le partager de nouveau le remet."""
    if not account and not standing.founder():
        raise ApiError(403, "founder_shut", "Le pilote est terminé : le fondateur partage comme les autres, avec son compte.")
    url = _from_press(url)
    known = db.links.find_one({"key": press.key(url)})
    if known:
        if known["hidden"]:
            if account or not known.get("founder"):
                raise ApiError(409, "link_hidden", "Cet article a été retiré.")
            db.links.update_one({"_id": known["_id"]}, {"$set": {"hidden": False}})
            return known, True
        return known, False
    if topic:
        section = topics.opened(db, topic)["section"]
    elif section:
        standing.check_section(section)
    else:
        section = press.guess_section(url) or standing.DEFAULT
    if account:
        standing.check(db, account, "articles", section)
        _not_too_many(db, account)
    found = _previewed(db, url)
    title = found["title"] or clean_text(title, press.MAX_TITLE, "title").replace("\n", " ")
    item = {"_id": secrets.token_hex(12), "key": press.key(url), "url": url, "title": title,
            "typed": not found["title"],
            "image": found["image"], "silent": bool(found.get("silent")), "looks": 0, "tldr": found.get("tldr"),
            "source": press.source(url), "topic": topic or None, "section": section,
            "account": account["_id"] if account else None, "at": now(), "up": 0, "down": 0, "score": 0, "comments": 0,
            "hidden": False, **({} if account else {"founder": True})}
    try:
        db.links.insert_one(item)
    except DuplicateKeyError:
        return db.links.find_one({"key": item["key"]}), False
    standing.refresh(db, item["account"], section)
    return item, True


def by_founder(db, page: int = 0) -> dict:
    """Les articles que le fondateur a partagés sans compte, pour la page de l'équipe : le nombre en tout, et les derniers d'abord."""
    mine = {"founder": True, "hidden": False}
    found = list(db.links.find(mine).sort("at", -1).skip(page * PAGE).limit(PAGE + 1))
    return {"open": standing.founder(), "sections": list(topics.SECTIONS), "total": db.links.count_documents(mine), "more": len(found) > PAGE,
            "items": [{"id": i["_id"], "title": i["title"], "paper": medias.name(i["source"]), "section": i["section"], "at": iso(i["at"]),
                       "up": i["up"], "down": i["down"], "comments": i["comments"]} for i in found[:PAGE]]}


def _silent(item: dict) -> bool:
    """Sans photo, et le journal n'a pas dit non : il ne répondait pas, ou sa page n'en donnait pas encore. LOOKS relectures au plus. (Un article
    sans « looks » a été partagé avant cette règle : on redemande une fois.)"""
    return not item.get("image") and ("looks" not in item or bool(item.get("silent")) and item["looks"] < LOOKS)


def read_again(db, item_id: str, lang: str) -> dict:
    """Relit la page d'un article resté sans photo. L'application le demande quand elle le montre ; une fois par heure au plus, LOOKS fois en
    tout. Si le journal refuse, on ne redemande plus. Comme au partage, le titre du journal passe avant celui de la personne ; un titre
    déjà donné par le journal ne change pas."""
    item = _visible(db, "link", item_id)
    if _silent(item) and not _kept(db, item["url"]) and hit(db, "relire|" + item["_id"], 1, 3600):          # une lecture encore gardée n'apprendrait rien
        try:
            found = _previewed(db, item["url"])
        except ApiError:          # la page n'existe plus
            found = {"title": "", "image": ""}
        change = {"image": found["image"], "silent": bool(found.get("silent")), "looks": item.get("looks", 0) + 1}
        if found.get("tldr") is not None:
            change["tldr"] = found["tldr"]
        if found["title"] and item.get("typed", True):
            change.update(title=found["title"], typed=False, titles=None)          # la traduction était celle du titre d'avant
        db.links.update_one({"_id": item["_id"]}, {"$set": change})
        item.update(change)
    title, original = titres.shown(item, lang)
    return {"image": item.get("image", ""), "title": title, "original": original, "typed": bool(item.get("typed")), "tldr": item.get("tldr")}


def link_views(db, account: dict, items, lang: str) -> list:
    authors, pushes = _authors(db, items), _my_pushes(db, account, items)
    titles = _topic_titles(db, [i["topic"] for i in items], lang)
    levels, recent = standing.levels(db, authors), une.recent(db, [i["_id"] for i in items])
    return [dict(_common(i, account, authors, pushes, levels), type="link", url=i["url"], **dict(zip(("title", "original"), titres.shown(i, lang))),
                 typed=bool(i.get("typed")),       # le titre vient de la personne qui partage, pas du journal
                 image=i.get("image", ""), silent=_silent(i), source=i["source"], paper=medias.name(i["source"]), section=i.get("section") or standing.DEFAULT,
                 tldr=i.get("tldr"),               # « En bref » : l'article se laisse-t-il lire ? None : on ne le sait pas encore (bref.py)
                 comments=i["comments"], topic=titles.get(i["topic"]),
                 up=i.get("up", 0), down=i.get("down", 0), une=une.place(*recent.get(i["_id"], (0, 0))))
            for i in items]


HOT_EACH = 6            # articles montrés par thème dans les points chauds
HOT_THEMES = 8          # thèmes sur la carte, au plus : ceux qui ont reçu le plus de ▲ et de ▼
_SAME_NAME = {"politics": "politique", "society": "societe"}       # une catégorie qui porte le nom d'un thème va dans le même bloc


def hot(db, account: dict, lang: str) -> dict:
    """Les points chauds de l'actualité : où sont allés les ▲ et les ▼ donnés depuis une.HOURS heures.

    Par thème (le premier de l'article, themes.py ; sa catégorie s'il n'en a pas), les HOT_EACH articles qui en ont reçu le plus, pour les
    HOT_THEMES premiers thèmes. Avec chacun, son nombre de participants (« new »), ceux des dernières 24 heures (« day » : ce qui monte) et la part de ▲ parmi eux (« share », en pour cent ; None en dessous de une.ENOUGH
    participants, comme pour entrer au classement). Ce sont les mêmes ▲ et ▼ que ceux de la Une, regardés autrement : rien d'autre
    n'est compté, et la carte est la même pour tout le monde."""
    seen = une.recent(db)
    today = {g["_id"]: g["n"] for g in db.pushes.aggregate([
        {"$match": {"at": {"$gte": now() - datetime.timedelta(hours=24)}, "item": {"$in": list(seen)}}}, {"$group": {"_id": "$item", "n": {"$sum": 1}}}])}
    found = db.links.find(dict(une.listed(db), _id={"$in": list(seen)}, hidden=False)).sort("at", -1)
    found, by = list(found), {}
    pages = themes.pages(db, [x.get("topic") for x in found])
    theme = {x["_id"]: next((t for t, _ in themes.of(x, pages.get(x.get("topic")))), _SAME_NAME.get(x.get("section"))) for x in found}
    for row in link_views(db, account, found, lang):
        up, down = seen[row["id"]]
        row.update(new=up + down, day=today.get(row["id"], 0), share=round(100 * up / (up + down)) if up + down >= une.ENOUGH else None)
        by.setdefault("th-" + theme[row["id"]] if theme[row["id"]] else row["section"], []).append(row)
    order = {name: i for i, name in enumerate(["th-" + t for t in priorites.THEMES] + list(topics.SECTIONS))}
    groups = sorted(({"group": name, "new": sum(r["new"] for r in rows), "total": len(rows),
                      "rows": sorted(rows, key=lambda r: -r["new"])[:HOT_EACH]} for name, rows in by.items()),
                    key=lambda g: (-g["new"], order.get(g["group"], len(order))))
    return {"days": une.HOURS // 24, "enough": une.ENOUGH, "new": sum(g["new"] for g in groups), "groups": groups[:HOT_THEMES]}


def _topic_titles(db, ids, lang: str) -> dict:
    out = {}
    for topic in db.topics.find({"_id": {"$in": [i for i in set(ids) if i]}}):
        row = topics.row_view(topic, lang)
        out[topic["_id"]] = {"id": row["id"], "title": row["title"], "image": row["image"]}
    return out


def papers(db, account: dict) -> dict:
    """Ce que la personne a choisi pour « Pour vous » (pour_vous.py), et les journaux qu'elle peut choisir : ceux dont quelqu'un a partagé un
    article, les plus partagés d'abord. On ne propose que des médias de la liste (medias.py)."""
    own = pour_vous.view(account)
    mine = own.pop("papers")
    found = db.links.aggregate([{"$match": dict(une.listed(db), hidden=False)}, {"$group": {"_id": "$source", "n": {"$sum": 1}}},
                                {"$sort": {"n": -1, "_id": 1}}, {"$limit": PAPERS_SHOWN}])
    known = [{"id": p["_id"], "n": p["n"]} for p in found]
    there = {p["id"] for p in known}
    return dict(own, mine=mine, known=known + [{"id": p, "n": 0} for p in mine if p not in there])


def set_papers(db, account: dict, asked: dict) -> dict:
    """Règle « Pour vous » : des journaux, des catégories d'articles, des thèmes, la part de découvertes, l'usage des gestes. Une demande change
    ce qu'elle nomme sans toucher au reste. Personne d'autre ne le voit."""
    value, sections = asked.get("papers"), asked.get("sections")
    if all(asked.get(k) is None for k in ("papers", "sections", "themes", "discovery", "signals", "less")):
        raise ApiError(400, "papers", "Choisissez des journaux de la liste.")
    kept = pour_vous.choose(account, asked)
    if value is not None:
        if not isinstance(value, list) or len(value) > MAX_PAPERS or any(
                not isinstance(p, str) or not re.fullmatch(r"([a-z0-9-]+\.)+[a-z][a-z0-9-]+", p) for p in value):
            raise ApiError(400, "papers", "Choisissez des journaux de la liste.")
        kept["papers"] = sorted(set(value))
    if sections is not None:
        if not isinstance(sections, list) or any(not isinstance(s, str) or s not in topics.SECTIONS for s in sections):
            raise ApiError(400, "section", "Catégorie inconnue.")
        kept["news_sections"] = [s for s in topics.SECTIONS if s in sections]
    change = {k: kept[k] for k in pour_vous.FIELDS if kept.get(k) or k == "news_discovery" and k in kept}      # 0 % est un choix : il se garde
    gone = {k: "" for k in pour_vous.FIELDS if k not in change}
    db.accounts.update_one({"_id": account["_id"]}, dict({"$set": change} if change else {}, **({"$unset": gone} if gone else {})))
    return papers(db, {k: v for k, v in kept.items() if k not in gone})


def links(db, account: dict, lang: str, topic: str = "", sort: str = "top", page: int = 0, section: str = "", at: str = "", far: bool = False, sent=None) -> dict:
    """La Une, ou les articles d'un sujet.

    Manifeste : « Ensemble, vous choisissez aussi les articles qui méritent la Une. » C'est sort="top", rangée par une.py. Aucun réglage de la
    personne n'y entre : la Une est la même pour tous. « Pour vous » est une autre liste, sort="mine", que la personne règle elle-même
    (pour_vous.py). Et sort="recent" donne les articles dans leur ordre d'arrivée : aucun soutien n'y compte.
    `section` : une seule catégorie, dans la liste demandée. La Une d'une catégorie est la même pour tous, elle aussi.
    Ces trois listes ne montrent que des médias de la liste (medias.py).
    `ranked` : le nombre d'articles au classement. Tant qu'il est petit, l'app dit que la Une se construit.
    `at`, `far` : pour « Pour vous » seulement, l'instant de la première page, et remonter plus loin.
    `sent` : pour « Pour vous » encore, ce que l'appareil de la personne envoie. Lu ici, jamais gardé."""
    more, out = {}, {}
    only = {"section": section} if section in topics.SECTIONS else {}
    if topic:
        found = une.of_topic(db, topic, page, PAGE)
    elif sort == "recent":
        found = list(db.links.find(dict(une.listed(db), hidden=False, **only)).sort("at", -1).skip(page * PAGE).limit(PAGE + 1))
    elif sort == "mine":
        front = pour_vous.front(db, account, only, page, PAGE, at, far, sent)
        found, more, out = front["items"], front["more"], front["out"]
    else:
        front = une.front(db, page, PAGE, only)
        found, more, out = front["items"], front["more"], {"ranked": front["ranked"]}
    own = pour_vous.own(account)
    items = [dict(x, **more.get(x["id"], {})) for x in link_views(db, account, found[:PAGE], lang)]
    return dict({"papers": own["papers"], "sections": own["sections"]}, **out, items=items, more=len(found) > PAGE)


def link(db, account: dict, item_id: str, lang: str) -> dict:
    return link_views(db, account, [_visible(db, "link", item_id)], lang)[0]


def set_topic(db, account: dict, item_id: str, topic) -> None:
    """Donne un sujet à un article partagé sans sujet. Seulement par la personne qui l'a partagé, et une seule
    fois : un article déjà poussé ne change pas de sujet. Sa catégorie reste celle du partage (le solde en dépend)."""
    item = _visible(db, "link", item_id)
    if item["account"] != account["_id"]:
        raise ApiError(403, "not_yours", "Cet article n'est pas à vous.")
    db.links.update_one({"_id": item["_id"], "topic": None}, {"$set": {"topic": topics.opened(db, topic)["_id"]}})


def delete_link(db, account, item_id: str) -> None:
    """Retire un article qu'on a partagé, tant que personne ne l'a commenté. Sans compte : le fondateur, et seulement les siens. Il peut aussi
    supprimer un article commenté : l'article disparaît de partout, et ce que les autres ont écrit dessous n'est pas effacé."""
    item = _visible(db, "link", item_id)
    if item["account"] != account["_id"] if account else not item.get("founder"):
        raise ApiError(403, "not_yours", "Cet article n'est pas à vous.")
    if item["comments"]:
        if account:
            raise ApiError(409, "link_commented", "D'autres personnes l'ont commenté.")
        db.links.update_one({"_id": item["_id"]}, {"$set": {"hidden": True}})
        return
    db.links.delete_one({"_id": item["_id"]})
    standing.refresh(db, item["account"], item["section"])
    db.pushes.delete_many({"item": item["_id"]})


# ------------------------------------------------------------ textes longs

def write(db, account: dict, title, text, section) -> dict:
    """Publie un texte long : un titre, une catégorie, et la place de développer une idée."""
    title = clean_text(title, MAX_BLOG_TITLE, "heading").replace("\n", " ")
    text = clean_text(text, MAX_BLOG, "text")
    section = standing.check_section(section)
    standing.check(db, account, "blogs", section)
    _not_too_many(db, account)
    item = {"_id": secrets.token_hex(12), "title": title, "text": text, "section": section,
            "account": account["_id"], "at": now(), "up": 0, "down": 0, "score": 0, "comments": 0,
            "deleted": False, "hidden": False}
    db.blogs.insert_one(item)
    standing.refresh(db, account["_id"], section)
    return item


def _start(text: str) -> str:
    """Le début d'un texte long, coupé entre deux mots."""
    flat = " ".join(text.split())
    return flat if len(flat) <= START else flat[:START].rsplit(" ", 1)[0] + "…"


def blog_views(db, account: dict, items, whole: bool = False) -> list:
    """Dans une liste, seulement le début du texte. `minutes` : le temps de lecture, à
    1 200 signes par minute (200 mots)."""
    authors, pushes = _authors(db, items), _my_pushes(db, account, items)
    levels = standing.levels(db, authors)
    return [dict(_common(i, account, authors, pushes, levels), type="blog", title=i["title"],
                 text=i["text"] if whole else _start(i["text"]), deleted=i["deleted"],
                 minutes=max(1, round(len(i["text"]) / 1200)), comments=i["comments"])
            for i in items]


def blogs(db, account: dict, sort: str = "recent", page: int = 0) -> dict:
    order = [("score", -1), ("at", -1)] if sort == "top" else [("at", -1)]
    found = list(db.blogs.find({"deleted": False, "hidden": False}).sort(order)
                 .skip(page * PAGE).limit(PAGE + 1))
    return {"items": blog_views(db, account, found[:PAGE]), "more": len(found) > PAGE}


def blog(db, account: dict, item_id: str) -> dict:
    """Le texte entier. Supprimé mais commenté, il reste une page vide avec ses commentaires."""
    item = db.blogs.find_one({"_id": item_id, "hidden": False})
    if item is None:
        raise ApiError(404, "item", "Cet élément n'existe plus.")
    return blog_views(db, account, [item], True)[0]


def delete_blog(db, account: dict, item_id: str) -> None:
    item = _visible(db, "blog", item_id)
    if item["account"] != account["_id"]:
        raise ApiError(403, "not_yours", "Ce texte n'est pas à vous.")
    _erase_blog(db, item)


def _erase_blog(db, item: dict) -> None:
    """Le texte disparaît. S'il a été commenté, ce que les autres ont écrit dessous reste lisible."""
    if db.comments.count_documents({"kind": "blog", "target": item["_id"], "deleted": False}, limit=1):
        db.blogs.update_one({"_id": item["_id"]}, {"$set": {
            "deleted": True, "title": "", "text": "", "account": None, "up": 0, "down": 0, "score": 0}})
    else:
        db.blogs.delete_one({"_id": item["_id"]})
    db.pushes.delete_many({"item": item["_id"]})
    standing.refresh(db, item["account"], item["section"])


# -------------------------------------------------------- ▲, ▼ et signaler

def push(db, account: dict, kind, item_id, value) -> dict:
    """▲ (1), ▼ (-1), ou rien (0). Un seul par personne."""
    if isinstance(value, bool) or value not in (1, 0, -1):
        raise ApiError(400, "value", "Valeur inconnue.")
    item = _visible(db, kind, item_id)
    if item.get("account") == account["_id"]:
        raise ApiError(403, "own_item", "On ne pousse pas ce qu'on a publié soi-même.")
    query = {"account": account["_id"], "item": item["_id"]}
    if value:
        try:
            db.pushes.update_one(query, {"$set": {"value": value, "at": now()}}, upsert=True)
        except DuplicateKeyError:
            db.pushes.update_one(query, {"$set": {"value": value, "at": now()}})
    else:
        db.pushes.delete_one(query)
    counts = _refresh_score(db, kind, item["_id"])
    if kind != "link":                 # les ▲ et les ▼ comptent pour devenir Voice
        standing.refresh(db, item.get("account"), item["section"])
    if kind == "link":                 # la fenêtre du solde dit aussi où en est l'article pour la Une
        counts = dict(counts, une=une.place(*une.recent(db, [item["_id"]]).get(item["_id"], (0, 0))))
    return dict(counts, my=value)


def _refresh_score(db, kind: str, item_id: str) -> dict:
    """Recompte les ▲ et les ▼ d'un élément. Deux ▲ au même instant : le décompte le plus récent est retenu.
    Transparence : « Dans le code examiné, le calcul du score d'un article compte chaque soutien une fois. » Un ▲ vaut un point, le
    statut n'est pas lu ici. C'est le seul décompte qui existe : si les soutiens des porte-parole comptent un jour davantage,
    celui-ci devra rester à côté.
    Ce nombre est celui qu'on lit entre les deux flèches. La Une se range autrement, avec les ▲ et les ▼ récents (une.py)."""
    def score() -> dict:
        up = db.pushes.count_documents({"item": item_id, "value": 1})
        down = db.pushes.count_documents({"item": item_id, "value": -1})
        return {"up": up, "down": down, "score": up - down}
    return recount(_shelf(db, kind), {"_id": item_id}, "score", score)


def report(db, account: dict, kind, item_id) -> None:
    """Un signalement est enregistré, une fois par personne et par élément. Il ne masque rien :
    la règle qui dira quand masquer un élément reste à définir, et l'équipe lit les signalements en
    attendant. Le champ `hidden` sert à l'article que le fondateur supprime (delete_link), et servira à la règle qui viendra."""
    item = _visible(db, kind, item_id)
    try:
        db.reports.insert_one({"account": account["_id"], "item": item["_id"], "kind": kind,
                               "at": now()})
    except DuplicateKeyError:
        return


def migrate(db) -> None:
    """Avant le 22 décembre 2026, trois signalements masquaient un commentaire, un article ou un texte long.
    Seuls les signalements masquaient : ce qui l'a été réapparaît, puisqu'un signalement ne masque plus rien.
    Une seule fois (c'est noté dans meta) : la règle qui viendra pourra de nouveau masquer."""
    done = {"_id": "reports", "version": 1}
    if db.meta.find_one(done):
        return
    shown = list(db.comments.find({"hidden": True}))
    for kind in ("comment", "link", "blog"):
        for item in _shelf(db, kind).find({"hidden": True}, {"account": 1, "section": 1}):
            _shelf(db, kind).update_one({"_id": item["_id"]}, {"$set": {"hidden": False}})
            standing.refresh(db, item.get("account"), item.get("section"))
    for item in shown:
        _recount(db, item)
    db.meta.replace_one({"_id": "reports"}, done, upsert=True)


# ------------------------------------------------------------ recherche

SEARCH_EACH = 8         # réponses par rayon quand on cherche partout : personnes, articles, posts, textes longs
SEARCH_ONE = 30         # réponses quand on ne cherche que dans un rayon
SEARCH_WORDS = 6        # mots pris en compte dans une demande
MAX_SEARCHES = 600      # par compte et par dix minutes : une par seconde en moyenne, bien plus qu'en tapant
_SAME = {"a": "aàâäáãå", "c": "cç", "e": "eéèêë", "i": "iîïíì", "n": "nñ", "o": "oôöóòõ", "u": "uùûüú",
         "y": "yÿý"}


def _wanted(q) -> list:
    """Les mots demandés, chacun en une expression qui ne tient compte ni des majuscules ni des accents.
    Elle n'est faite que de lettres protégées : rien de ce que la personne tape n'est lu comme une commande."""
    if not isinstance(q, str):
        return []
    flat = "".join(c for c in unicodedata.normalize("NFD", q.lower()) if not unicodedata.combining(c))
    return ["".join("[%s%s]" % (_SAME[c], _SAME[c].upper()) if c in _SAME else re.escape(c) for c in word)
            for word in flat.split() if len(word) > 1][:SEARCH_WORDS]


def search(db, account: dict, lang: str, q, only=None) -> dict:
    """Une recherche classique dans les opinions, comme sur les autres réseaux sociaux :
    les personnes (pseudonyme), les articles de presse (titre, journal), les posts
    (texte) et les textes longs (titre, texte). Tous les mots demandés doivent s'y trouver. Un post ou un
    article répond aussi quand c'est le nom de son sujet qui est demandé. Les plus récents d'abord.

    `only` ne garde qu'un rayon : la presse (links), les posts (posts) ou le blogue (blogs). Il rend alors plus
    de réponses, et les autres rayons restent vides sans être lus.

    Chaque rayon est lu en entier : cela convient à une version de test. Avec beaucoup de textes, il faudra
    un index de recherche (Atlas Search, par exemple) ; ce qui est rendu ne changera pas."""
    words = _wanted(q)
    out = {"people": [], "links": [], "posts": [], "blogs": []}
    only = only if only in ("links", "posts", "blogs") else None
    most = SEARCH_ONE if only else SEARCH_EACH
    if not words:
        return out
    # Chaque recherche lit plusieurs rayons en entier : sans limite, un seul compte pourrait ralentir la base.
    if not hit(db, "search|" + account["_id"], MAX_SEARCHES, 600):
        raise ApiError(429, "search_busy", "Trop de recherches à la suite. Réessayez dans quelques minutes.")

    def has(*fields):
        return [{"$or": [{f: {"$regex": w, "$options": "i"}} for f in fields]} for w in words]

    def newest(shelf, query):
        return list(shelf.find(query).sort("at", -1).limit(most))

    about = [t["_id"] for t in db.topics.find({"$and": has("titles." + lang)}, {"_id": 1}).limit(50)]
    if not only:
        people = [a for a in db.accounts.find({"$and": has("pseudo")}).sort("pseudo_key", 1).limit(4 * most)
                  if accounts.is_complete(a)][:most]
        out["people"] = [accounts.author_view(a) for a in people]
    if only in (None, "links"):
        out["links"] = link_views(db, account, newest(db.links, {
            "hidden": False, "$or": [{"$and": has("title", "source", *("titles." + x for x in titres.LANGS))}, {"topic": {"$in": about}}]}), lang)
    if only in (None, "posts"):
        out["posts"] = _mixed(db, account, newest(db.comments, {
            "kind": "topic", "parent": None, "deleted": False, "hidden": False,
            "$or": [{"$and": has("text")}, {"target": {"$in": about}}]}), lang)
    if only in (None, "blogs"):
        out["blogs"] = blog_views(db, account, newest(db.blogs, {
            "deleted": False, "hidden": False, "$and": has("title", "text")}))
    return out


# ------------------------------------------------------------ fil et profil

def feed(db, account: dict, lang: str, sort: str = "recent", page: int = 0) -> dict:
    """Les posts : ce que les gens écrivent en quelques lignes sur un sujet. Aucun réglage.
    Les articles de presse ont leur écran (la une), les textes longs aussi (le blogue).

    Pas encore construit : le fil que chacun règle. Ici, le plus récent d'abord ou le plus poussé d'abord, pareil pour tous.
    Manifeste : « Vous déciderez quelle place accorder aux avis contraires dans votre fil. »"""
    order = [("score", -1), ("at", -1)] if sort == "top" else [("at", -1)]
    found = list(db.comments.find({"kind": "topic", "parent": None, "deleted": False,
                                   "hidden": False}).sort(order).skip(page * PAGE).limit(PAGE + 1))
    return {"items": _mixed(db, account, found[:PAGE], lang), "more": len(found) > PAGE}


def _mixed(db, account: dict, items, lang: str) -> list:
    """Commentaires (ils ont un `kind`), articles de presse (une `url`) et textes longs.
    Ce qui a été écrit sur une page avant qu'elle soit fermée (topics.opened) n'est plus montré."""
    shut = set(db.topics.distinct("_id", {"_id": {"$in": [i["target"] for i in items if i.get("kind") == "topic"]},
                                          "closed": {"$ne": None}}))
    items = [i for i in items if i.get("kind") != "topic" or i["target"] not in shut]
    written = [i for i in items if "kind" in i]
    titles = _topic_titles(db, [i["target"] for i in written if i["kind"] == "topic"], lang)
    views = {v["id"]: v for v in _comment_views(db, account, written)}
    for item in written:
        view = views[item["_id"]]
        view["topic"] = titles.get(item["target"])
        view["link"] = item["target"] if item["kind"] == "link" else None
        view["blog"] = item["target"] if item["kind"] == "blog" else None
        view["comments"] = db.comments.count_documents(
            {"parent": item["_id"], "deleted": False, "hidden": False})
    views.update({v["id"]: v for v in
                  link_views(db, account, [i for i in items if "url" in i], lang)})
    views.update({v["id"]: v for v in blog_views(
        db, account, [i for i in items if "kind" not in i and "url" not in i])})
    return [views[i["_id"]] for i in items]


MIN_PUBLIC = 20         # la moyenne des notes d'une personne est publique à partir de 20 notes


def profile(db, account: dict, pseudo: str, lang: str) -> dict:
    """Le profil public : jamais une note, seulement la moyenne à partir de 20.
    Transparence : « Le résultat public ne signe pas votre note. »"""
    person = db.accounts.find_one({"pseudo_key": pseudo.lower()})
    if not accounts.is_complete(person):
        raise ApiError(404, "profile", "Profil introuvable.")
    row = next(db.ratings.aggregate([
        {"$match": {"account": person["_id"], "value": {"$ne": None}}},      # « Pas d'avis » n'est pas une note
        {"$group": {"_id": None, "n": {"$sum": 1}, "avg": {"$avg": "$value"}}}]), {"n": 0})
    written = list(db.comments.find({"account": person["_id"], "deleted": False, "hidden": False})
                   .sort("at", -1).limit(PAGE))
    shared = list(db.links.find({"account": person["_id"], "hidden": False})
                  .sort("at", -1).limit(PAGE))
    long = list(db.blogs.find({"account": person["_id"], "hidden": False})
                .sort("at", -1).limit(PAGE))
    items = sorted(written + shared + long, key=lambda i: i["at"], reverse=True)[:PAGE]
    return dict(accounts.author_view(person), me=person["_id"] == account["_id"],
                since=iso(person["created_at"]), ratings=row["n"], min_public=MIN_PUBLIC,
                avg=round(row["avg"], 1) if row["n"] >= MIN_PUBLIC else None,
                pushed=sum(_total_score(c, person) for c in (db.comments, db.links, db.blogs)),
                standing=standing.public(db, person["_id"]), items=_mixed(db, account, items, lang))


def _total_score(collection, person: dict) -> int:
    row = next(collection.aggregate([
        {"$match": {"account": person["_id"], "hidden": False}},
        {"$group": {"_id": None, "total": {"$sum": "$score"}}}]), {"total": 0})
    return row["total"]


def delete_account(db, account: dict) -> None:
    """Efface le compte, ses notes, ses réactions, ses signalements, ses voix, ses connexions et ce qu'il a écrit dans la
    Fabrique ; oublie ce que MyIA retenait de lui (myia.py) ; et le fait sortir de ses communautés, comme un départ (communautes.py). Le texte de ses commentaires et de ses textes longs est vidé. Un article de presse partagé reste, sans auteur.

    Charte : « Vous pourrez quitter Opidia, supprimer votre compte et demander l'effacement de vos données. » Il n'y a ni
    délai ni demande à écrire : l'effacement se fait pendant l'appel. Restent ce qui n'a jamais porté le compte (les
    messages à l'équipe, les raisons cochées à l'accueil, les points de la courbe) et les compteurs contre les abus
    (limits), qui s'effacent seuls. Les sauvegardes de la base ne se règlent pas dans ce code."""
    me = {"account": account["_id"]}
    for qid in topics.forget(db, account):
        topics._refresh(db, qid)
    pushed = [p["item"] for p in db.pushes.find(me, {"item": 1})]
    db.pushes.delete_many(me)
    for item_id in pushed:
        # Ses ▲ et ses ▼ partent avec lui. Sur un commentaire ou un texte long, ils comptaient pour le statut
        # de la personne qui l'a écrit : on le recalcule aussi, sinon un badge resterait sans raison.
        for kind in ("comment", "blog", "link"):
            item = _shelf(db, kind).find_one({"_id": item_id}, {"account": 1, "section": 1})
            if item:
                _refresh_score(db, kind, item_id)
                if kind != "link":
                    standing.refresh(db, item.get("account"), item["section"])
                break
    for item in list(db.comments.find(me)):
        _erase(db, item)
    for item in list(db.blogs.find(me)):
        _erase_blog(db, item)
    db.links.update_many(me, {"$set": {"account": None}})
    db.reports.delete_many(me)
    fabrique.forget(db, account["_id"])
    communautes.forget(db, account)
    myia.forget(db, account["_id"])
    standing.forget(db, account["_id"])
    db.sessions.delete_many(me)
    db.accounts.delete_one({"_id": account["_id"]})
