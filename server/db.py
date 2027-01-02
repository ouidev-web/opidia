"""Connexion à MongoDB, index, et petits outils communs.

Collections :
  accounts   un compte : ce qui permet d'y entrer (le code brouillé de la version de test, ou la clé
             publique de la clé d'accès), pseudo, nationalité, sexe, année de naissance ; et la ville avec son
             code postal, si la personne les a donnés ; le réglage de ses cartes, ses centres d'intérêt, et ses
             choix pour la presse (pour_vous.FIELDS), si elle les a faits ; et le fait qu'elle a vu l'accueil d'après l'inscription, et qu'on lui a posé
             nos deux questions, sans ses réponses ; la langue de l'app, si elle l'a choisie ; pour un pionnier, sa place
             (de 1 à 100), le jour où il l'a eue, et s'il cache son badge ; pour qui l'a perdue, le jour où elle est passée au
             suivant ; et sa dernière visite à la Fabrique
  challenges les défis tirés pour les clés d'accès : cinq minutes, un seul usage
  sessions   une connexion ouverte (le jeton du cookie n'est gardé que sous forme d'empreinte) ; et celles de l'équipe au
             suivi (server/admin.py)
  topics     un sujet = une page Wikipédia, rangée sous son identifiant Wikidata (« Q90 ») ; `photo_at` : la dernière fois
             qu'on a cherché la photo d'une page qui n'en a pas (topics._photo)
  ratings    la note d'un compte sur un sujet : une seule par compte et par sujet, avec l'identifiant du compte, la
             date et l'heure, et la nationalité, le sexe et la tranche d'âge de ce moment-là ; `wait` : la
             personne attend encore de voir le résultat (topics.news)
  events     une note de plus ou de moins sur un sujet, et quand : de quoi compter les nouvelles notes
             de la semaine. Ni le compte, ni la note
  history    l'évolution des avis : le résultat d'un sujet à la fin de chaque jour, et de chaque heure pendant huit
             jours. Le nombre de notes de chaque valeur, rien d'autre : ni compte, ni pseudonyme (topics._remember)
  links      les articles de presse partagés (`founder` : partagé par le fondateur, sans compte ; `typed` : le titre vient de la personne qui partage, pas du journal ; `read` : les thèmes que
             l'IA y a trouvés, d'après le titre ou le texte ; `titles` : son titre en français et en anglais, titres.py ; `tldr` : le
             journal laisse-t-il lire l'article ? sinon, pas de bouton « En bref », bref.py)
  blogs      les textes longs (le blogue) : un titre, un texte, une catégorie
  previews   le titre et la photo lus chez un journal, gardés un jour
  towns      les communes d'un code postal, lues dans un annuaire public, gardées un mois. Pas qui les demande
  comments   les commentaires, sur un sujet, un article ou un texte long, et leurs réponses
  pushes     les ▲ et ▼ : un seul par personne et par commentaire, article ou texte long
  reports    les signalements
  voices     « Donner ma voix » : qui soutient qui, une seule personne par catégorie
  standings  le comptage : une ligne par personne et par catégorie, avec son statut (member, voice,
             big_voice), ses voix reçues, et ce qu'elle a publié cette semaine et en tout
  classes    ce que Wikidata dit de ses propres classes (mémoire du classement)
  feedback   les messages de « Votre avis sur Opidia » : le texte, son genre, sa date. Pas qui l'a écrit
  interests  les réponses à « Qu'est-ce qui vous intéresse dans le projet ? », posée après l'inscription : les
             raisons cochées, la langue, le jour. Pas qui a répondu
  fits       « Ces suggestions vous correspondent-elles ? » : trois totaux, un par réponse. Pas qui a répondu
  summaries  « En bref » : le résumé des commentaires d'un fil écrit par l'IA, gardé tant que le fil ne change
             pas, effacé dès qu'un de ses commentaires est supprimé ; et le résumé d'un article, rangé sous
             son adresse, effacé après quelques jours (server/bref.py). Pas qui l'a demandé
  fabrique   la Fabrique d'Opidia : les questions et les nouvelles de l'équipe, les discussions, les propositions, et ce
             que l'équipe a décidé (server/fabrique.py)
  fabrique_notes  la note d'un compte sur une proposition : une seule, avec l'identifiant du compte, la date et l'heure
  fabrique_checks  pour une proposition mise en place, la réponse d'un compte : est-ce bien ce qui avait été décidé ?
  groupes, groupes_…  les groupes, s'ils sont ouverts. Un membre y a un code par groupe, jamais son compte ; un avis y est illisible
             (server/communautes.py)
  myia_memory  pour un membre qui a donné un accord à MyIA ou changé un réglage : ses accords et leur date, son réglage, et, s'il l'a
             demandé, ce que MyIA doit retenir (ce qu'il a déjà vu, ce qu'il a aimé). Tout éteindre efface la ligne (server/myia.py)
  myia_offers, myia_edges, myia_vectors, myia_state  les fiches publiques de l'agenda de Paris et les programmes d'ARTE, ce que l'IA a lu
             dans l'agenda, et l'état des relectures. Personne n'y figure
  myia_seances, myia_films, myia_photos, myia_histoires  les séances de cinéma à Paris, jour par jour, ce que Wikidata dit des
             films, leur bande-annonce, le nom de leurs photos libres, et deux phrases de Wikipédia sur leur histoire. Aucun membre n'y figure
  myia_models  « ceux qui aiment X aiment aussi Z » : une liste par goût, tirée des goûts réunis des membres qui l'ont accepté. Ni compte,
             ni pseudonyme, ni combien de personnes
  myia_counts  combien de demandes, d'idées montrées, de liens ouverts et de retours par jour, en tout, pour chacune des cinq portes. Ni qui, ni
             quelle idée
  limits     compteurs contre les abus, effacés tout seuls

Le champ `turn`, sur un sujet, un article, un commentaire, un texte long ou une ligne de standings : le numéro
de passage du dernier comptage (voir recount, plus bas). Il ne dit rien de personne.
"""
from __future__ import annotations

import datetime
import os
import re

from pymongo import ASCENDING, DESCENDING, IndexModel, MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError, OperationFailure

DEFAULT_URI = "mongodb://127.0.0.1:27099"
DB_NAME = os.environ.get("OPIDIA_DB_NAME") or "opidia"

_client = None


class ApiError(Exception):
    """Une règle n'est pas respectée. `code` permet à la page d'afficher le texte
    dans la bonne langue ; `message` sert aux journaux et aux tests."""

    def __init__(self, status: int, code: str, message: str = ""):
        super().__init__(message or code)
        self.status, self.code, self.message = status, code, message or code


def client() -> MongoClient:
    """Une seule connexion par processus (et par conteneur Lambda)."""
    global _client
    if _client is None:
        _client = MongoClient(os.environ.get("MONGODB_URI") or DEFAULT_URI,
                              tz_aware=True, serverSelectionTimeoutMS=5000,
                              maxPoolSize=10, appname="opidia-mvp")
    return _client


def database(name: str = ""):
    return client()[name or DB_NAME]


def now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def iso(value) -> str:
    return value.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_indexes(db) -> None:
    """Sans effet si les index existent déjà."""
    _one_each(db.accounts, "code")           # version de test : le code à 6 chiffres, brouillé
    _one_each(db.accounts, "pioneer")        # une place de pionnier : une seule personne
    _one_each(db.accounts, "key.id")         # pilote : l'identifiant de la clé d'accès
    db.challenges.create_index("expires_at", expireAfterSeconds=0)      # les défis des clés d'accès
    db.accounts.create_index("pseudo_key", unique=True)
    db.sessions.create_index("expires_at", expireAfterSeconds=0)
    db.sessions.create_index("account")
    db.topics.create_index([("section", ASCENDING), ("stats.n", DESCENDING)])
    db.topics.create_index([("stats.n", DESCENDING)])
    db.ratings.create_index([("account", ASCENDING), ("topic", ASCENDING)], unique=True)
    db.ratings.create_index("topic")
    db.ratings.create_index([("account", ASCENDING), ("at", DESCENDING)])         # les derniers sujets notés d'une personne
    db.ratings.create_index([("at", DESCENDING)])       # les points chauds : les notes d'une période
    db.events.create_index([("at", DESCENDING)])
    db.history.create_indexes([IndexModel([("topic", ASCENDING), ("at", DESCENDING)]),
                               IndexModel("expires_at", expireAfterSeconds=0)])      # les heures ; les jours, eux, n'ont pas de fin
    db.links.create_index("key", unique=True)
    db.links.create_index([("score", DESCENDING), ("at", DESCENDING)])
    db.links.create_index([("at", DESCENDING)])
    db.links.create_index("topic")
    db.links.create_index("source")          # la Une : les seuls médias de la liste (medias.py)
    db.blogs.create_index([("score", DESCENDING), ("at", DESCENDING)])
    db.blogs.create_index([("at", DESCENDING)])
    db.blogs.create_index("account")
    db.previews.create_index("expires_at", expireAfterSeconds=0)
    db.towns.create_index("expires_at", expireAfterSeconds=0)
    db.comments.create_index([("kind", ASCENDING), ("target", ASCENDING), ("at", DESCENDING)])
    db.comments.create_index("account")
    db.pushes.create_index([("account", ASCENDING), ("item", ASCENDING)], unique=True)
    db.pushes.create_index("item")
    db.pushes.create_index([("account", ASCENDING), ("at", DESCENDING)])          # ses derniers ▲ et ▼
    db.pushes.create_index([("at", DESCENDING)])       # la Une : les ▲ et les ▼ des derniers jours
    db.reports.create_index([("account", ASCENDING), ("item", ASCENDING)], unique=True)
    db.voices.create_index([("account", ASCENDING), ("section", ASCENDING)], unique=True)
    db.voices.create_index([("to", ASCENDING), ("section", ASCENDING)])
    db.standings.create_index([("account", ASCENDING), ("section", ASCENDING)], unique=True)
    db.feedback.create_index([("done", ASCENDING), ("at", DESCENDING)])
    db.fabrique.create_index([("kind", ASCENDING), ("at", DESCENDING)])
    db.fabrique.create_index([("of", ASCENDING), ("at", ASCENDING)])
    db.fabrique.create_index("account")
    db.fabrique_notes.create_index([("account", ASCENDING), ("item", ASCENDING)], unique=True)
    db.fabrique_notes.create_index("item")
    db.fabrique_checks.create_index([("account", ASCENDING), ("item", ASCENDING)], unique=True)
    db.fabrique_checks.create_index("item")
    db.limits.create_index("expires_at", expireAfterSeconds=0)


def _one_each(collection, field: str) -> None:
    """Un index « unique », mais seulement pour les documents qui ont ce champ : un compte entre avec un
    code ou avec une clé d'accès, jamais les deux. L'index d'avant, sans cette condition, est remplacé."""
    options = {"unique": True, "partialFilterExpression": {field: {"$exists": True}}}
    try:
        collection.create_index(field, **options)
    except OperationFailure:
        collection.drop_index(field + "_1")
        collection.create_index(field, **options)


def hit(db, name: str, maximum: int, seconds: int) -> bool:
    """Compte un essai. Renvoie False quand il y en a eu plus de `maximum`
    pendant la période en cours (une période dure `seconds`)."""
    period = int(now().timestamp()) // seconds
    doc = db.limits.find_one_and_update(
        {"_id": "%s|%d" % (name, period)},
        {"$inc": {"n": 1},
         "$setOnInsert": {"expires_at": datetime.datetime.fromtimestamp((period + 2) * seconds, datetime.timezone.utc)}},       # sans l'heure exacte d'un geste
        upsert=True, return_document=ReturnDocument.AFTER)
    return doc["n"] <= maximum


def count(db, name: str, seconds: int) -> int:
    """Nombre d'essais déjà comptés pendant la période en cours."""
    doc = db.limits.find_one({"_id": "%s|%d" % (name, int(now().timestamp()) // seconds)})
    return doc["n"] if doc else 0


def clean_text(value, maximum: int, code: str) -> str:
    """Un texte écrit par quelqu'un, sans blancs inutiles. Vide ou trop long, il est refusé."""
    value = value.strip() if isinstance(value, str) else ""
    value = re.sub(r"\n{3,}", "\n\n", re.sub(r"[^\S\n]+", " ", value))
    if not value:
        raise ApiError(400, code + "_empty", "Le texte est vide.")
    if len(value) > maximum:
        raise ApiError(400, code + "_long", "Le texte est trop long (%d signes)." % maximum)
    return value


def recount(collection, query: dict, what: str, compute, new: dict | None = None) -> dict:
    """Recalcule un total à partir de ce qui est en base, et l'écrit dans le document que `query` désigne.

    Deux demandes peuvent arriver au même instant (deux notes sur le même sujet), et la plus lente écrirait
    un total déjà dépassé. Chacune prend donc un numéro de passage avant de compter, et n'écrit que si
    personne n'en a pris un depuis. La dernière arrivée a compté après toutes les autres : c'est son total
    qui reste. `what` nomme le total (« stats », « score »…) : chacun a ses numéros.

    `new` : avec quoi créer le document s'il n'existe pas encore. Sans `new`, un document absent le reste.
    Rend ce qui a été compté."""
    field = "turn." + what
    take = {"$inc": {field: 1}}
    options = {"projection": {field: 1}, "return_document": ReturnDocument.AFTER}
    try:
        doc = collection.find_one_and_update(query, {**take, "$setOnInsert": new} if new else take,
                                             upsert=bool(new), **options)
    except DuplicateKeyError:          # deux créations au même instant : le document existe, maintenant
        doc = collection.find_one_and_update(query, take, **options)
    values = compute()
    if doc:
        collection.update_one({**query, field: doc["turn"][what]}, {"$set": values})
    return values
