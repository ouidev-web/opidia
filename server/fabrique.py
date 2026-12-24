"""La Fabrique d'Opidia, le forum des pionniers : décider ensemble de ce qu'Opidia doit devenir.
Manifeste : « J'invite nos cent premiers membres à ouvrir le débat sur le futur forum d'Opidia. »

Cinq axes (THEMES) : l'expérience Opidia, le droit de compter, la qualité du débat, MyIA, l'indépendance d'Opidia. À eux cinq, ils couvrent
les sept piliers d'Opidia (app.js, THEMES). Dans chacun, l'équipe pose des questions.
Les réponses sont des propositions : tout le monde les note, et la mieux jugée passe devant (jugement majoritaire, topics.py).
Un pionnier peut aussi ouvrir une discussion à part dans un axe, sans attendre une question. On y parle, et une idée mûre y
devient une proposition, notée comme les autres.

Qui décide, et à quelles conditions :
- lire et noter : toute personne inscrite. Une note par compte, et toutes comptent pareil ;
- proposer, discuter et ouvrir une discussion : les pionniers, c'est-à-dire les cent premiers comptes à avoir donné leur avis (accounts.py, _pioneer).
  Une place où rien ne se passe pendant deux semaines va à la personne suivante (accounts.py, pass_on) ;
- changer sa note : jusqu'à la réponse de l'équipe ;
- pas de résultat tant qu'il manque des notes (topics.MIN_NOTES) ;
- répondre : l'équipe, avec sa clé (admin.html). Elle dit ce qu'elle fait de l'avis collectif, et pourquoi. La page montre si elle
  le suit (_follows). Elle ne note pas d'ici : pour donner son avis, chacun de ses membres se sert de son propre compte.
Manifeste : « Ma voix compte autant que la vôtre dans ce qui nous est commun. »
Manifeste : « Ce que vous en ferez, ce que vous laisserez de côté et ce que vous nous direz guideront la suite. »
Sur une question, l'équipe peut aussi s'engager d'avance à suivre la meilleure mention (bind). Dès qu'il y a une note, cet
engagement ne se retire plus : on doit pouvoir le retrouver.

Le chemin d'une proposition : proposée, notée, réponse de l'équipe (`state`), en place, vérifiée par ceux qui s'en servent (check).

Une collection, `fabrique`, avec cinq genres de lignes (`kind`) :
  question   une question de l'équipe, dans un thème (`theme`). `binding` : l'équipe s'est engagée à suivre le résultat.
             `source` et `more` : pour une question du manifeste, d'où elle vient et ce que la charte en dit (CHARTER)
  talk       une discussion ouverte par un pionnier, dans un thème (`theme`)
  idea       une proposition, sous une question ou une discussion (`of`). `state`, `why` (la raison), `dues` (les dates annoncées, toutes gardées),
             `after` (la proposition dont elle est la version corrigée)
  word       un message, sous une proposition ou une discussion (`of`)
  log        une nouvelle de l'équipe, pour les coulisses
Les notes sont dans `fabrique_notes`, les vérifications dans `fabrique_checks`.
"""
from __future__ import annotations

import datetime
import functools
import secrets

from pymongo.errors import DuplicateKeyError

from . import accounts, topics
from .db import ApiError, clean_text, hit, iso, now, recount

THEMES = ("experience", "count", "debate", "ai", "independence")
STATES = ("open", "kept", "later", "dropped", "done")
GONE = "gone"           # l'état d'une proposition supprimée par son auteur, quand d'autres avaient répondu : leurs messages restent
MAX_TITLE, MAX_IDEA, MAX_WORD, MAX_TEAM = 150, 300, 1000, 1000
PER_DAY = {"talk": 3, "idea": 5, "word": 40}      # par personne
SHOWN = 500             # lignes lues à la fois, par genre
WEEK = datetime.timedelta(days=7)

# Les questions de départ, posées une seule fois. Chacune est mise en avant une semaine, dans cet ordre (front).
# La deuxième, la troisième et la quatrième sont les trois questions que le manifeste confie aux cent premiers membres,
# mot pour mot (CHARTER).
QUESTIONS = (
    ("experience", "Quelle fonctionnalité vous donnerait envie de revenir demain sur Opidia ?",
     "Which feature would make you want to come back to Opidia tomorrow?"),
    ("count", "Jusqu'où soumettre les choses au jugement collectif ?",
     "How far should things be put to collective judgment?"),
    ("independence", "À qui vendre des études d'opinion ?",
     "Who should opinion studies be sold to?"),
    ("independence", "Qui défendra l'indépendance d'Opidia, y compris face à ses dirigeants ?",
     "Who will defend the independence of Opidia, including against its own leaders?"),
    ("count", "Comment restituer fidèlement l'opinion collective et ses nuances ?",
     "How can collective opinion and its nuances be shown faithfully?"),
    ("debate", "Quelles règles de modération, de publication et de délégation adopter ?",
     "Which rules should we adopt for moderation, posting and delegation?"),
    ("ai", "Qui doit choisir les paramètres de l'IA de ceux qui ne les modifieront jamais ?",
     "Who should choose the settings of the AI for those who will never change them?"),
    ("independence", "Comment financer le projet tout en restant fidèles aux engagements du manifeste ?",
     "How can the project be funded while staying true to the commitments of the manifesto?"),
    ("experience", "Quelle fonctionnalité supprimeriez-vous dès aujourd'hui ?",
     "Which feature would you remove today?"),
    ("ai", "Quels modèles proposer ?",
     "Which models should be offered?"),
    ("debate", "Que doit-on pouvoir cacher aux autres sur son profil ?",
     "What should people be able to hide from others on their profile?"),
    ("ai", "Quels paramètres laisser à chacun ?",
     "Which settings should be left to each person?"),
    ("independence", "Qu'aimeriez-vous pouvoir vérifier vous-même ?",
     "What would you like to be able to check yourself?"),
    ("ai", "Comment définir collectivement les intervalles des réglages initiaux ?",
     "How should the ranges of the initial settings be defined together?"),
    ("debate", "Comment rendre la vérification d'identité simple et rassurante ?",
     "How can the identity check be made simple and reassuring?"),
    ("ai", "Comment préserver notre souveraineté cognitive ?",
     "How can we preserve our cognitive sovereignty?"),
    ("experience", "Quelles fonctionnalités garder, améliorer, supprimer ou inventer ?",
     "Which features should we keep, improve, remove or invent?"),
)
# Sous chacune des trois questions du manifeste, ce que la charte fondatrice en dit, mot pour mot, puis en anglais. La page
# de la question l'affiche et mène aux deux textes. Un essai vérifie que ces mots sont bien ceux des deux pages.
# Charte : « Ce seront les premiers débats du forum d'Opidia. »
CHARTER = {
    "Jusqu'où soumettre les choses au jugement collectif ?": (
        "Nous voulons aussi décider avec vous où passe la frontière entre la critique d'une idée et l'attaque d'une personne. "
        "Qui pourra demander le réexamen d'une page ouverte ou fermée aux notes ?",
        "We also want to decide with you where the line runs between criticising an idea and attacking a person. "
        "Who will be able to ask for a page open or closed to ratings to be reviewed?"),
    "À qui vendre des études d'opinion ?": (
        "Quelles études refuser, même anonymes ? Accepterions-nous la même commande d'une université, d'une entreprise, "
        "d'un parti politique ou d'un État ?",
        "Which studies should we refuse, even anonymous ones? Would we accept the same order from a university, a company, "
        "a political party or a state?"),
    "Qui défendra l'indépendance d'Opidia, y compris face à ses dirigeants ?": (
        "Un fondateur peut changer d'avis. Une entreprise peut changer de mains. Qui pourra contester nos décisions, "
        "obtenir une correction et la rendre publique ?",
        "A founder can change their mind. A company can change hands. Who will be able to contest our decisions, "
        "obtain a correction and make it public?"),
}
# La première nouvelle des coulisses
FIRST = ("La Fabrique est ouverte. Chaque semaine, une question est mise en avant dans le débat.",
         "The Workshop is open. Every week, one question is put forward in the debate.")


def founding(text: str) -> dict:
    """Ce qu'une question du manifeste porte en plus : d'où elle vient (`source`), et ce que la charte en dit (`more`)."""
    if text not in CHARTER:
        return {}
    return {"source": "manifeste", "more": CHARTER[text][0], "more_en": CHARTER[text][1]}


def migrate(db) -> None:
    start = now()
    try:
        db.meta.insert_one({"_id": "fabrique", "at": start})
    except DuplicateKeyError:
        return
    for i, (theme, fr, en) in enumerate(QUESTIONS):        # une milliseconde d'écart : elles restent dans cet ordre
        _put(db, "question", fr, text_en=en, theme=theme, binding=False, at=start + datetime.timedelta(milliseconds=i),
             **founding(fr))
    _put(db, "log", FIRST[0], text_en=FIRST[1])


# ------------------------------------------------------------------ lire

def _get(db, item_id, kinds=("question", "talk", "idea")) -> dict:
    item = db.fabrique.find_one({"_id": item_id if isinstance(item_id, str) else "", "kind": {"$in": list(kinds)}})
    if item is None:
        raise ApiError(404, "item", "Cet élément n'existe plus.")
    return item


def _some(db, order: str = "at", **query) -> list:
    return list(db.fabrique.find(query).sort([(order, -1), ("_id", 1)]).limit(SHOWN))


def _said(item: dict, field: str, lang: str) -> str:
    return lang == "en" and item.get(field + "_en") or item.get(field, "")


def _follows(item: dict):
    """L'équipe suit-elle l'avis collectif ? None quand on ne peut pas le dire : trop peu de notes, note du milieu à zéro, ou
    proposition reportée."""
    result = topics.shown(item["stats"]["dist"])
    if not result["open"] or not result["median"] or item["state"] not in ("kept", "done", "dropped"):
        return None
    return (result["median"] > 0) == (item["state"] != "dropped")


def _checked(db, ids) -> dict:
    """Pour les propositions en place : combien de personnes ont répondu, et le détail à partir de MIN_NOTES réponses."""
    counts = {i: [0, 0] for i in ids}
    for row in db.fabrique_checks.aggregate([{"$match": {"item": {"$in": list(ids)}}},
                                             {"$group": {"_id": {"i": "$item", "ok": "$ok"}, "n": {"$sum": 1}}}]):
        counts[row["_id"]["i"]][0 if row["_id"]["ok"] else 1] = row["n"]
    return {i: {"n": yes + no, "need": max(0, topics.MIN_NOTES - yes - no),
                "yes": yes if yes + no >= topics.MIN_NOTES else None,
                "good": yes > no if yes + no >= topics.MIN_NOTES else None} for i, (yes, no) in counts.items()}


def _views(db, account, items, lang: str) -> list:
    """Ce que l'écran reçoit. `rated` dit si la personne a noté, jamais quelle note, même à elle."""
    ids = [i["_id"] for i in items]
    authors = {a["_id"]: accounts.author_view(a) for a in db.accounts.find(
        {"_id": {"$in": [i["account"] for i in items if i["account"]]}})}
    words = {w["_id"]: w["n"] for w in db.fabrique.aggregate([
        {"$match": {"kind": "word", "of": {"$in": ids}}}, {"$group": {"_id": "$of", "n": {"$sum": 1}}}])}
    above = {q["_id"]: q for q in db.fabrique.find({"_id": {"$in": [i["of"] for i in items if i["kind"] == "idea"]}})}
    mine = {"account": account["_id"], "item": {"$in": ids}} if account else None
    rated = {n["item"] for n in db.fabrique_notes.find(mine, {"item": 1})} if mine else set()
    checks = _checked(db, [i["_id"] for i in items if i.get("state") == "done"])
    checked = {n["item"] for n in db.fabrique_checks.find(mine, {"item": 1})} if mine and checks else set()
    out = []
    for i in items:
        view = {"id": i["_id"], "kind": i["kind"], "of": i["of"], "text": _said(i, "text", lang), "at": iso(i["at"]),
                "team": i["team"], "mine": bool(account) and i["account"] == account["_id"],
                "author": authors.get(i["account"]) or {"pseudo": None}}
        if i["kind"] == "question":
            view.update(theme=i["theme"], binding=i["binding"], source=i.get("source"), more=_said(i, "more", lang))
        elif i["kind"] == "talk":
            view.update(theme=i["theme"], binding=False, words=words.get(i["_id"], 0), last=iso(i["last_at"]))
        elif i["kind"] == "idea":
            asked = above.get(i["of"]) or {"theme": THEMES[0], "binding": False}
            view.update(topics.shown(i["stats"]["dist"]), rated=i["_id"] in rated, state=i["state"], words=words.get(i["_id"], 0),
                        why=_said(i, "why", lang), dues=i["dues"], follows=_follows(i), check=checks.get(i["_id"]),
                        checked=i["_id"] in checked, ready=iso(i["ready_at"]) if i["ready_at"] else None,
                        decided=iso(i["decided_at"]) if i["decided_at"] else None,
                        theme=asked["theme"], binding=asked.get("binding", False), question=_said(asked, "text", lang))
        out.append(view)
    return out


def ranked(ideas: list) -> list:
    """Les propositions d'une question : d'abord celles qui ont un résultat, la mieux jugée devant, départagées comme un
    classement de sujets (topics.compare) ; puis celles qui attendent des notes, la moins notée devant, pour que chacune ait sa
    chance. L'auteur, l'heure et le nombre de messages n'y font rien."""
    def best(a, b) -> int:
        return topics.compare(b["dist"], a["dist"]) or b["n"] - a["n"]
    return sorted([i for i in ideas if i["open"]], key=functools.cmp_to_key(best)) + \
        sorted([i for i in ideas if not i["open"]], key=lambda i: (i["n"], i["at"]))


def front(db) -> tuple:
    """La question de la semaine et sa date de fin. Chacune a sa semaine, dans l'ordre où elles ont été posées ; après la dernière,
    elle reste en attendant la suivante. L'équipe peut en avancer une (lead) : elle passe devant pendant sept jours."""
    asked = _some(db, kind="question")[::-1]
    if not asked:
        return None, None
    chosen = db.meta.find_one({"_id": "fabrique_front"})
    if chosen and now() < chosen["at"] + WEEK:
        found = [q for q in asked if q["_id"] == chosen["item"]]
        if found:
            return found[0], chosen["at"] + WEEK
    opened = (db.meta.find_one({"_id": "fabrique"}) or {"at": now()})["at"]
    week = (now() - opened) // WEEK
    return asked[min(week, len(asked) - 1)], opened + (week + 1) * WEEK


def page(db, account: dict, lang: str) -> dict:
    """Toute la Fabrique. L'ouvrir la marque comme vue (news)."""
    ideas = _views(db, account, _some(db, kind="idea"), lang)
    questions = _views(db, account, _some(db, kind="question")[::-1], lang)
    talks = _views(db, account, _some(db, "last_at", kind="talk"), lang)          # la plus vivante d'abord
    for q in questions + talks:
        under = ranked([i for i in ideas if i["of"] == q["id"]])
        q.update(ideas=len(under), notes=sum(i["n"] for i in under),
                 todo=sum(i["state"] == "open" and not i["rated"] for i in under),
                 top=under[0]["text"] if under and under[0]["open"] and under[0]["median"] > 0 else "")
    lead_question, until = front(db)
    kept = accounts.kept_until(db, account)
    decided = sorted([i for i in ideas if i["state"] in STATES[1:]], key=lambda i: i["decided"], reverse=True)
    told = [i["follows"] for i in decided if i["follows"] is not None]
    out = {"themes": [{"id": theme, "questions": [q for q in questions if q["theme"] == theme],
                       "talks": [q for q in talks if q["theme"] == theme]} for theme in THEMES],
           "front": lead_question and {"id": lead_question["_id"], "until": iso(until)},
           "waiting": sorted([i for i in ideas[::-1] if i["state"] == "open" and i["open"]], key=lambda i: i["ready"] or ""),
           "decisions": decided, "follows": {"yes": sum(told), "n": len(told)},
           "until": kept and iso(kept), "lost": bool(account.get("pioneer_lost")),
           "log": _views(db, account, _some(db, kind="log"), lang),
           "places": accounts.PIONEERS, "left": accounts.places(db), "min": topics.MIN_NOTES}
    db.accounts.update_one({"_id": account["_id"]}, {"$set": {"fabrique_at": now()}})
    return out


def one(db, account: dict, item_id: str, lang: str) -> dict:
    """Une question ou une discussion avec ses propositions ; ou une proposition, avec ses autres versions. Et les messages."""
    item = _get(db, item_id)
    view = dict(_views(db, account, [item], lang)[0], min=topics.MIN_NOTES)
    words = list(db.fabrique.find({"kind": "word", "of": item["_id"]}).sort([("at", 1), ("_id", 1)]).limit(1000))
    if item["kind"] != "idea":
        return dict(view, ideas=ranked(_views(db, account, _some(db, kind="idea", of=item["_id"]), lang)),
                    thread=_views(db, account, words, lang))
    near = ranked(_views(db, account, _some(db, kind="idea", of=item["of"]), lang))
    results = [i["id"] for i in near if i["open"]]
    others = {i["_id"]: i.get("after") for i in _some(db, kind="idea", of=item["of"])}
    return dict(view, thread=_views(db, account, words, lang),
                rank=results.index(item["_id"]) + 1 if item["_id"] in results else None, ranked=len(results),
                before=[{"id": i["id"], "text": i["text"]} for i in near if i["id"] == item.get("after")],
                next=[{"id": i["id"], "text": i["text"]} for i in near if others.get(i["id"]) == item["_id"]])


def news(db, account: dict) -> int:
    """Combien de choses ont bougé depuis la dernière visite : ce que l'équipe a écrit ou décidé, la nouvelle question de la
    semaine, et les réponses des autres là où la personne a pris la parole."""
    since = account.get("fabrique_at") or account["created_at"]
    mine = list(db.fabrique.find({"account": account["_id"]}, {"of": 1, "kind": 1}))
    threads = list({i["of"] if i["kind"] == "word" else i["_id"] for i in mine})
    team = db.fabrique.count_documents({"team": True, "kind": {"$in": ["question", "log"]}, "at": {"$gt": since}})
    decided = db.fabrique.count_documents({"kind": "idea", "state": {"$ne": "open"}, "decided_at": {"$gt": since}})
    answers = db.fabrique.count_documents({"kind": {"$in": ["word", "idea"]}, "of": {"$in": threads}, "account": {"$ne": account["_id"]},
                                           "at": {"$gt": since}}) if threads else 0
    asked, until = front(db)
    turned = asked is not None and asked["at"] <= since < until - WEEK
    return team + decided + answers + turned


# ---------------------------------------------------------------- écrire

def _put(db, kind: str, text: str, account=None, of=None, **more) -> dict:
    item = dict({"_id": secrets.token_hex(12), "kind": kind, "of": of, "text": text, "account": account and account["_id"],
                 "team": account is None, "at": now()}, **more)
    if kind == "idea":
        item.update(state="open", why="", dues=[], ready_at=None, decided_at=None, stats={"dist": [0] * len(topics.VALUES)})
    if kind == "word":          # deux messages au même instant : le second vient après, à la milliseconde près
        last = db.fabrique.find_one({"kind": "word", "of": of}, {"at": 1}, sort=[("at", -1)])
        item["at"] = max(item["at"], last["at"] + datetime.timedelta(milliseconds=1)) if last else item["at"]
    db.fabrique.insert_one(item)
    if of:
        db.fabrique.update_one({"_id": of, "kind": "talk"}, {"$set": {"last_at": item["at"]}})
    return item


def _after(db, question: dict, item_id):
    """La proposition dont on écrit une version corrigée. Ses notes ne suivent pas : la nouvelle version repart de zéro."""
    if not item_id:
        return None
    old = _get(db, item_id, ("idea",))
    if old["of"] != question["_id"]:
        raise ApiError(400, "request", "Cette proposition répond à une autre question.")
    return old["_id"]


def _allowed(db, account: dict, kind: str) -> None:
    if not account.get("pioneer"):
        raise ApiError(403, "pioneers", "Seuls les pionniers écrivent dans la Fabrique.")
    if not hit(db, "%s|%s" % (kind, account["_id"]), PER_DAY[kind], 86400):
        raise ApiError(429, "too_many", "Vous publiez beaucoup. Réessayez plus tard.")


def write(db, account: dict, text, of, idea=False, after=None) -> dict:
    """Un message, ou une proposition (`idea`). Sous une question, on ne fait que proposer ; sous une proposition, que parler ; dans
    une discussion, les deux."""
    above = _get(db, of)
    idea = above["kind"] == "question" or above["kind"] == "talk" and bool(idea)
    text = clean_text(text, MAX_IDEA if idea else MAX_WORD, "text")
    after = _after(db, above, after) if idea else None
    _allowed(db, account, "idea" if idea else "word")
    return _put(db, "idea", text, account, above["_id"], after=after) if idea else _put(db, "word", text, account, above["_id"])


def start(db, account: dict, theme, title, text) -> dict:
    """Ouvre une discussion dans un thème : un titre, et un premier message."""
    if theme not in THEMES:
        raise ApiError(400, "theme", "Thème inconnu.")
    title = clean_text(title, MAX_TITLE, "heading").replace("\n", " ")
    text = clean_text(text, MAX_WORD, "text")
    _allowed(db, account, "talk")
    talk = _put(db, "talk", title, account, theme=theme, last_at=now())
    _put(db, "word", text, account, talk["_id"])
    return talk


def report(db, account: dict, item_id: str) -> None:
    """Un signalement, une fois par personne et par texte. Il ne masque rien (posts.py, report)."""
    item = _get(db, item_id, ("talk", "idea", "word"))
    try:
        db.reports.insert_one({"account": account["_id"], "item": item["_id"], "kind": "fabrique", "at": now()})
    except DuplicateKeyError:
        return


def _keep(collection, account: dict, item: dict, change: dict) -> None:
    """Une ligne par compte et par proposition ; la nouvelle remplace l'ancienne."""
    query, change = {"account": account["_id"], "item": item["_id"]}, {"$set": dict(change, at=now())}
    try:
        collection.update_one(query, change, upsert=True)
    except DuplicateKeyError:           # deux envois au même instant : le second remplace
        collection.update_one(query, change)


def note(db, account: dict, item_id: str, value) -> None:
    """Une note par compte et par proposition ; None la retire. Être pionnier n'y change rien : ce statut n'est pas lu ici."""
    item = _get(db, item_id, ("idea",))
    if item["state"] != "open":
        raise ApiError(409, "idea_closed", "L'équipe a déjà répondu à cette proposition.")
    if value is None:
        db.fabrique_notes.delete_one({"account": account["_id"], "item": item["_id"]})
    elif isinstance(value, bool) or not isinstance(value, int) or value not in topics.VALUES:
        raise ApiError(400, "value", "Les notes possibles sont -10, -3, 0, +3 et +10.")
    else:
        _keep(db.fabrique_notes, account, item, {"value": value})
    _refresh(db, item["_id"])


def _refresh(db, item_id: str) -> None:
    def stats() -> dict:
        counts = {r["_id"]: r["n"] for r in db.fabrique_notes.aggregate([
            {"$match": {"item": item_id}}, {"$group": {"_id": "$value", "n": {"$sum": 1}}}])}
        return {"stats": {"dist": [counts.get(v, 0) for v in topics.VALUES]}}
    recount(db.fabrique, {"_id": item_id}, "stats", stats)
    item = db.fabrique.find_one({"_id": item_id}, {"stats": 1})      # le jour où le résultat s'ouvre : depuis quand l'équipe doit répondre
    if item and sum(item["stats"]["dist"]) >= topics.MIN_NOTES:
        db.fabrique.update_one({"_id": item_id, "ready_at": None}, {"$set": {"ready_at": now()}})


def check(db, account: dict, item_id: str, ok) -> None:
    """« Le bus est-il passé ? » Une fois la proposition en place, chacun peut dire si c'est bien ce qui avait été décidé."""
    item = _get(db, item_id, ("idea",))
    if item["state"] != "done":
        raise ApiError(409, "not_done", "Cette proposition n'est pas encore en place.")
    if not isinstance(ok, bool):
        raise ApiError(400, "request", "« ok » vaut vrai ou faux.")
    _keep(db.fabrique_checks, account, item, {"ok": ok})


def _erase(db, item: dict) -> None:
    """Une discussion ou une proposition à laquelle d'autres ont répondu garde leurs textes. Partent le sien, son nom et, dans
    une discussion, tous ses messages."""
    under = list(db.fabrique.find({"of": item["_id"]}))
    if any(u["account"] != item["account"] for u in under):
        gone = {"text": "", "text_en": "", "account": None, "team": False}
        if item["kind"] == "idea":
            gone.update(state=GONE, decided_at=None, stats={"dist": [0] * len(topics.VALUES)})
        elif item["kind"] == "talk":
            db.fabrique.delete_many({"kind": "word", "of": item["_id"], "account": item["account"]})
        db.fabrique.update_one({"_id": item["_id"]}, {"$set": gone})
    else:
        for u in under:
            _erase(db, u)
        db.fabrique.delete_one({"_id": item["_id"]})
    for name in ("fabrique_notes", "fabrique_checks", "reports"):
        db[name].delete_many({"item": item["_id"]})


def erase(db, account: dict, item_id: str) -> None:
    item = _get(db, item_id, ("talk", "idea", "word"))
    if item["account"] != account["_id"]:
        raise ApiError(403, "not_yours", "Ce texte n'est pas à vous.")
    if item["kind"] == "idea" and item["state"] != "open":
        raise ApiError(409, "idea_closed", "L'équipe a déjà répondu à cette proposition.")
    _erase(db, item)


def forget(db, account_id: str) -> None:
    """Le compte est supprimé : ses notes, ses vérifications, ses discussions, ses propositions et ses messages partent avec lui. Une proposition
    déjà décidée garde la réponse de l'équipe, sans son texte ni son auteur."""
    noted = [n["item"] for n in db.fabrique_notes.find({"account": account_id}, {"item": 1})]
    db.fabrique_notes.delete_many({"account": account_id})
    db.fabrique_checks.delete_many({"account": account_id})
    for item_id in noted:
        _refresh(db, item_id)
    db.fabrique.delete_many({"account": account_id, "kind": "word"})
    db.fabrique.update_many({"account": account_id, "kind": "idea", "state": {"$ne": "open"}}, {"$set": {"text": "", "account": None}})
    for item in list(db.fabrique.find({"account": account_id})):
        _erase(db, item)


# --------------------------------------------------------------- l'équipe

def _maybe(text) -> str:
    return clean_text(text, MAX_TEAM, "text") if isinstance(text, str) and text.strip() else ""


def publish(db, kind, text, text_en="", of=None, theme=None) -> dict:
    """Une question dans un thème, ou une nouvelle ; avec `of`, une proposition sous une question ou un message sous une
    proposition."""
    text, more = clean_text(text, MAX_TEAM, "text"), {"text_en": _maybe(text_en)}
    if of:
        above = _get(db, of)
        return _put(db, "idea" if above["kind"] == "question" else "word", text, of=above["_id"], **more)
    if kind == "question":
        if theme not in THEMES:
            raise ApiError(400, "theme", "Thème inconnu.")
        more.update(theme=theme, binding=False)
    elif kind != "log":
        raise ApiError(400, "kind", "Genre inconnu.")
    return _put(db, kind, text, **more)


def _day(value):
    """Une date écrite « 2027-01-20 », ou rien."""
    if not value:
        return None
    try:
        return datetime.date.fromisoformat(value).isoformat()
    except (TypeError, ValueError):
        raise ApiError(400, "due", "La date n'est pas valable.") from None


def decide(db, item_id: str, state, why="", why_en="", due=None) -> None:
    """La réponse de l'équipe. Retenue, reportée ou écartée : la raison est obligatoire. « done » : une proposition retenue est en
    place. « open » rouvre la proposition.
    Une date annoncée se remplace, elle ne s'efface pas : la page montre la première et la dernière.
    Charte : « Vous pourrez nous demander des comptes. »"""
    item = _get(db, item_id, ("idea",))
    if state not in STATES:
        raise ApiError(400, "state", "État inconnu.")
    if item["state"] == GONE:
        raise ApiError(409, "gone", "Cette proposition a été supprimée par son auteur.")
    if state == "done" and item["state"] not in ("kept", "done"):
        raise ApiError(409, "not_kept", "Seule une proposition retenue peut être mise en place.")
    change = {"state": state, "decided_at": now() if state != "open" else None}
    if state == "open":
        change.update(why="", why_en="")
    elif state != "done" or _maybe(why):
        change.update(why=clean_text(why, MAX_TEAM, "why"), why_en=_maybe(why_en))
    due = _day(due) if state in ("kept", "later") else None
    if due and due not in item["dues"][-1:]:
        change["dues"] = item["dues"] + [due]
    db.fabrique.update_one({"_id": item["_id"]}, {"$set": change})


def bind(db, item_id: str, on) -> None:
    """L'équipe s'engage à suivre la meilleure mention d'une question. Dès qu'une proposition est notée, elle ne peut plus s'en
    défaire."""
    item = _get(db, item_id, ("question",))
    if not isinstance(on, bool):
        raise ApiError(400, "request", "« binding » vaut vrai ou faux.")
    if not on and item["binding"] and any(sum(i["stats"]["dist"]) for i in _some(db, kind="idea", of=item["_id"])):
        raise ApiError(409, "bound", "Des gens ont noté en comptant sur cet engagement : il ne se retire plus.")
    db.fabrique.update_one({"_id": item["_id"]}, {"$set": {"binding": on}})


def lead(db, item_id: str) -> None:
    """Cette question passe devant pendant sept jours."""
    item = _get(db, item_id, ("question",))
    db.meta.update_one({"_id": "fabrique_front"}, {"$set": {"item": item["_id"], "at": now()}}, upsert=True)


def remove(db, item_id: str) -> None:
    """L'équipe retire ce qu'elle a écrit elle-même, rien d'autre. Une question à laquelle on a répondu reste."""
    item = _get(db, item_id, ("question", "idea", "word", "log"))
    if not item["team"]:
        raise ApiError(403, "not_yours", "Ce texte n'a pas été écrit par l'équipe.")
    if item["kind"] == "question" and _some(db, kind="idea", of=item["_id"]):
        raise ApiError(409, "answered", "Des gens ont déjà répondu à cette question : elle reste.")
    _erase(db, item)


def board(db) -> dict:
    """Pour la page de suivi : ce qui attend une réponse d'abord, puis le reste, avec les discussions."""
    items = _views(db, None, _some(db, kind={"$ne": "word"}), "fr")
    words = _views(db, None, list(db.fabrique.find({"kind": "word"}).sort([("at", 1), ("_id", 1)]).limit(5000)), "fr")
    for item in items:
        item["thread"] = [w for w in words if w["of"] == item["id"]]
    asked, until = front(db)
    ideas = [i for i in items if i["kind"] == "idea"]
    return {"waiting": sorted([i for i in ideas if i["state"] == "open"], key=lambda i: (not i["open"], i["ready"] or i["at"])),
            "decided": [i for i in ideas if i["state"] in STATES[1:]], "talks": [i for i in items if i["kind"] == "talk"],
            "questions": [i for i in items if i["kind"] == "question"][::-1], "log": [i for i in items if i["kind"] == "log"],
            "front": asked and {"id": asked["_id"], "until": iso(until)}, "themes": list(THEMES),
            "places": accounts.PIONEERS, "left": accounts.places(db)}
