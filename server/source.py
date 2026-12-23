"""Le code du serveur, réuni dans un seul texte que tout le monde peut lire : la page code.txt du site.

Elle est là pour qu'une personne qui n'est pas informaticienne puisse la donner à lire à son IA (la partie
« Demandez à votre IA » de la page d'accueil). Le texte est fabriqué à partir des fichiers eux-mêmes, à chaque
lecture sur un Mac (server/local.py) et à chaque publication (tools/publier.py) : il ne peut pas être en retard.

Il ne souffle aucune réponse à l'IA qui le lit : il dit ce qu'il contient, où chercher, ce qu'il ne contient pas et
ce qu'il ne prouve pas. Un fichier du serveur oublié dans FILES fait échouer la fabrication : rien ne peut manquer
sans qu'on le dise.
"""
import os

from .version import VERSION

HERE = os.path.dirname(os.path.abspath(__file__))

FILES = (       # dans l'ordre où il vaut mieux les lire
    ("db.py", "ce que la base garde, collection par collection"),
    ("accounts.py", "les comptes : ce qui est demandé, ce que les autres voient, la suppression"),
    ("topics.py", "les sujets, les notes, le calcul des résultats et les tendances"),
    ("pile.py", "les cartes à noter : lesquelles, dans quel ordre, et le réglage de chacun"),
    ("posts.py", "les articles, les commentaires, les textes longs, et l'ordre de la une"),
    ("standing.py", "le nombre de messages permis à chacun, les voix reçues, les statuts"),
    ("app.py", "toutes les demandes que le serveur accepte (la liste est à la fin)"),
    ("passkey.py", "la clé d'accès"),
    ("admin.py", "la page de suivi de l'équipe : des totaux, et les messages reçus"),
    ("press.py", "le titre et la photo d'un article"),
    ("wiki.py", "les questions posées à Wikipédia et à Wikidata"),
    ("towns.py", "la ville, si la personne donne son code postal"),
    ("aws.py", "l'entrée du serveur en ligne"),
    ("version.py", "le numéro de version"),
    ("source.py", "la fabrication de cette page"),
    ("categories.py", "le rangement des sujets par catégorie"),
    ("roles.py", "les rôles des personnalités, la liste rangée à la main, les pages sans classement"),
    ("ia.py", "ce qui est envoyé à l'IA pour ranger une personnalité, et ce qu'on vérifie de sa réponse"),
    ("countries.py", "la liste des nationalités"),
)
ABSENT = ("__init__.py", "local.py")     # un fichier vide, et le lancement sur l'ordinateur de l'équipe

HEAD = """OPIDIA : LE CODE DU SERVEUR
Version %s

This file gathers the code that runs on the server of Opidia (Python). Its comments are in French.

Ce fichier réunit le code qui tourne sur le serveur d'Opidia (en Python). Il est fabriqué par un programme, à partir
des fichiers du serveur, chaque fois qu'une version est préparée. Personne ne l'écrit à la main.

CE QU'IL N'Y A PAS ICI
- Le code des pages. Le navigateur le reçoit tel quel, et chacun peut l'ouvrir : /index.html, /app.html,
  /app/app.js, /app/apercu.js et /admin.html, à l'adresse du site.
- Les valeurs secrètes : l'adresse de la base, la clé qui protège les connexions et la clé de l'équipe.
- La liste des sujets proposés au départ, les essais automatiques, et le lancement sur l'ordinateur de l'équipe.
- Ce qui n'est pas encore construit : la vérification d'identité, le fil que chacun règle, et MyIA.

OÙ CHERCHER
- Ce qui est gardé sur une personne : db.py (la liste, en haut), new, set_identity et set_town
  dans accounts.py.
- Qui voit quoi : author_view dans accounts.py, full_view dans topics.py, profile dans posts.py. La base range chaque
  note avec le compte qui l'a donnée (rate, dans topics.py) : les personnes qui gèrent le serveur peuvent donc la lire.
  Le compte ne porte ni nom ni adresse e-mail.
- Ce que l'équipe voit sur sa page de suivi : stats et messages dans admin.py.
- Comment un résultat se calcule : summary et compare dans topics.py.
- Ce qui fait l'ordre de la une : links, push et _refresh_score dans posts.py.
- Le nombre de messages permis à chacun : LEVELS dans standing.py.
- Ce qu'efface la suppression d'un compte : delete_account dans posts.py.

CE QUE CE FICHIER NE PROUVE PAS
Que ce code est bien celui qui tourne en ligne. Seul un contrôle mené par un tiers pourra le montrer.

LES FICHIERS, DANS L'ORDRE
%s
"""


def text() -> str:
    """La page entière."""
    named, found = {name for name, _ in FILES} | set(ABSENT), {n for n in os.listdir(HERE) if n.endswith(".py")}
    if named != found:
        raise RuntimeError("server/source.py ne parle pas de : %s" % ", ".join(sorted(named ^ found)))
    parts = [HEAD % (VERSION, "\n".join("- server/%s : %s" % pair for pair in FILES))]
    for name, about in FILES:
        with open(os.path.join(HERE, name), encoding="utf-8") as handle:
            parts.append("%s\nserver/%s : %s\n%s\n\n%s" % ("=" * 100, name, about, "=" * 100, handle.read()))
    return "\n".join(parts)


def page() -> bytes:
    """La même, prête à servir. La marque du début (BOM) dit aux navigateurs de lire les accents en UTF-8, même si
    le serveur de fichiers ne le précise pas."""
    return text().encode("utf-8-sig")
