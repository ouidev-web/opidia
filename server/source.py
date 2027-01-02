"""Le code du serveur, réuni dans un seul texte que tout le monde peut lire : la page code.txt du site.

Elle est là pour qu'une personne qui n'est pas informaticienne puisse la donner à lire à son IA (la partie
« Demandez à votre IA » de la page d'accueil). Le texte est fabriqué à partir des fichiers eux-mêmes, à chaque
lecture sur un Mac (server/local.py) et à chaque publication (tools/publier.py) : il ne peut pas être en retard.

Il ne souffle aucune réponse à l'IA qui le lit : il dit ce qu'il contient, où chercher, ce qu'il ne contient pas et
ce qu'il ne prouve pas. Un fichier du serveur oublié dans FILES fait échouer la fabrication : rien ne peut manquer
sans qu'on le dise.

Transparence : « Le code d'Opidia est ouvert. La version en service doit être auditable à tout moment. »
"""
import os

from .version import VERSION

HERE = os.path.dirname(os.path.abspath(__file__))

FILES = (       # dans l'ordre où il vaut mieux les lire
    ("db.py", "ce que la base garde, collection par collection"),
    ("accounts.py", "les comptes : ce qui est demandé, ce que les autres voient, la suppression"),
    ("topics.py", "les sujets, les notes, le calcul des résultats et les tendances"),
    ("pile.py", "les cartes à noter : lesquelles, dans quel ordre, et le réglage de chacun"),
    ("priorites.py", "les suggestions d'après les centres d'intérêt : quel thème, puis quelle page"),
    ("clickstream.py", "les pages proches de celles qu'on a notées, d'après les lectures de Wikipédia"),
    ("posts.py", "les articles, les commentaires, les textes longs"),
    ("une.py", "la Une : quels articles, et dans quel ordre"),
    ("pour_vous.py", "« Pour vous » : le fil de presse que chacun règle pour soi, à côté de la Une"),
    ("themes.py", "de quels thèmes parle un article : la page reliée, la rubrique du journal, puis l'IA"),
    ("suivis.py", "les pages qu'une personne garde pour y revenir, visibles d'elle seule"),
    ("titres.py", "les titres de presse en français et en anglais : ce que l'IA traduit, ce qu'on vérifie, et le titre du journal toujours à portée"),
    ("bref.py", "« En bref » : le résumé d'un article par l'IA, ce qui part chez elle et ce qui est gardé"),
    ("medias.py", "les médias dont on peut partager un article"),
    ("partage.py", "le lien d'un sujet ou d'un article envoyé dans une messagerie : ce qui s'y lit sans compte"),
    ("communautes.py", "les groupes : ce qui est gardé, l'avis rangé illisible, et ce qui ne relie pas un compte à un groupe"),
    ("fabrique.py", "la Fabrique : les questions par thème, les propositions, leurs notes, et les réponses de l'équipe"),
    ("myia.py", "MyIA : ce qu'elle lit d'une personne avec son accord, ses réponses, et ce qu'elle garde"),
    ("conseil.py", "le calcul de MyIA : les limites, le score, les trois places, et la raison de chacune"),
    ("reperes.py", "ce qui relie un goût à une sortie ou à une œuvre, et les pages où une note n'est pas un goût"),
    ("oeuvres.py", "ce qu'est une œuvre pour MyIA : ses goûts, ses auteurs, et ce qui n'est pas proposé de soi-même"),
    ("depart.py", "les premières cartes à noter de MyIA"),
    ("histoires.py", "de quoi parle un film : deux phrases de sa page Wikipédia"),
    ("photos.py", "l'image d'une idée : son adresse, ce qu'elle montre, d'où elle vient"),
    ("offres.py", "les façons d'accéder à une œuvre ce soir, et les limites vérifiées sur chacune"),
    ("sorties.py", "l'agenda de la Ville de Paris : ce qui en est lu, vérifié et gardé ; et la liste des sources de MyIA"),
    ("cinema.py", "les films à l'affiche à Paris et leurs séances"),
    ("ecrans.py", "ce qu'on peut regarder chez soi : ARTE, et les films des bibliothèques"),
    ("livres.py", "les livres des bibliothèques de Paris"),
    ("ecoute.py", "les épisodes et les livres audio à écouter"),
    ("rayons.py", "comment un grand catalogue est tiré au sort avant d'être classé"),
    ("affinites.py", "« ceux qui aiment X aiment aussi Z » : des goûts réunis, jamais une personne"),
    ("myia_ia.py", "ce que l'IA lit dans une fiche publique de l'agenda, ce qu'on vérifie de sa réponse, et son budget"),
    ("standing.py", "le nombre de messages permis à chacun, les voix reçues, les statuts"),
    ("app.py", "toutes les demandes que le serveur accepte (la liste est à la fin)"),
    ("passkey.py", "la clé d'accès"),
    ("admin.py", "la page de suivi de l'équipe : des totaux, et les messages reçus"),
    ("press.py", "la lecture d'un article chez le journal : son titre, sa photo, son texte pour un résumé"),
    ("vignettes.py", "le titre et les photos annoncés dans l'en-tête d'un article"),
    ("wiki.py", "les questions posées à Wikipédia et à Wikidata"),
    ("towns.py", "la ville, si la personne donne son code postal"),
    ("aws.py", "l'entrée du serveur en ligne"),
    ("version.py", "le numéro de version"),
    ("source.py", "la fabrication de cette page"),
    ("categories.py", "le rangement des sujets par catégorie"),
    ("roles.py", "les rôles des personnalités, la liste rangée à la main, les pages sans classement"),
    ("ia.py", "ce qui est envoyé à l'IA pour ranger une page ou un article et pour résumer, et ce qu'on vérifie de sa réponse"),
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
  /app/app.js, /app/apercu.js, /app/myia.js, /communautes.html, /app/communautes.js et /admin.html, à l'adresse du site.
- Les valeurs secrètes : l'adresse de la base, la clé qui protège les connexions et la clé de l'équipe.
- La liste des sujets proposés au départ, celle des thèmes (themes.json), celle des médias (l'app la montre), les
  liens entre pages Wikipédia (clickstream.json), les fiches Wikidata des pays (wd_countries.json), les repères et les catalogues de MyIA
  (reperes.txt, musique.json, livres.json, films.json, ecoute.json, arte.json, photos.json et histoires.json), les essais automatiques, et le lancement sur l'ordinateur de l'équipe.
- Ce qui n'est pas encore construit : la vérification d'identité, et le réglage de l'onglet « Opinions ». MyIA est à l'essai : elle ne répond
  qu'aux pionniers (is_open, dans myia.py), et ses sorties ne couvrent que Paris.

OÙ CHERCHER
- Ce qui est gardé sur une personne : db.py (la liste, en haut), new, set_identity et set_town
  dans accounts.py.
- Qui voit quoi : author_view dans accounts.py, full_view dans topics.py, profile dans posts.py. La base range chaque
  note avec le compte qui l'a donnée (rate, dans topics.py) : les personnes qui gèrent le serveur peuvent donc la lire.
  Le compte ne porte ni nom ni adresse e-mail.
- Ce que l'équipe voit sur sa page de suivi : stats et messages dans admin.py.
- Comment un résultat se calcule : summary et compare dans topics.py.
- D'où peut venir un article : listed et article dans medias.py.
- Ce qui choisit les cartes à noter : deck dans pile.py, propose dans priorites.py pour les centres d'intérêt, et near dans clickstream.py.
- Ce qui fait l'ordre de la Une : front et score dans une.py, puis links, push et _refresh_score dans posts.py.
- Ce qui choisit les articles de « Pour vous », et ce qu'il lit de vos gestes si vous l'avez permis : order, _signals et _reads dans pour_vous.py.
- Ce que MyIA lit de vous, si vous l'avez permis, et rien d'autre : _own dans myia.py. Ce qu'elle garde : _keep dans myia.py. Comment elle
  choisit : le début de conseil.py, puis rank, choose et explain. D'où viennent ses idées : SOURCES dans sorties.py. Ce qu'elle ne propose
  pas d'elle-même : tender dans oeuvres.py.
- Ce que gardent les groupes, et pourquoi la base ne dit pas quel compte est dans quel groupe : le début de communautes.py, puis
  code dans communautes.py.
- Le nombre de messages permis à chacun : LEVELS dans standing.py.
- Ce que change le badge de pionnier, et comment une place passe au suivant : _pioneer et pass_on dans accounts.py, write et note dans fabrique.py.
- Ce qu'efface la suppression d'un compte : delete_account dans posts.py.

LES SEPT PILIERS, ET OÙ LES LIRE
1. Le droit de compter : rate et opened dans topics.py. Les pages fermées à la note : CLOSED_BY_HAND dans roles.py, et la fin
   de categories.py.
2. Le jugement majoritaire : summary, _split, _half et compare dans topics.py. Le mot affiché est choisi par la page
   (/app/app.js, wordOf).
3. Une personne, une voix : rate dans topics.py et ensure_indexes dans db.py : une note par compte et par sujet. Rien ici ne
   vérifie encore qu'un compte est une personne distincte.
4. Le droit à l'anonymat : accounts.py et passkey.py. Le contrôle d'identité et sa séparation des avis ne sont pas construits.
5. La souveraineté cognitive : front dans une.py, links et _refresh_score dans posts.py, LEVELS dans standing.py. Le fil de
   presse que chacun règle : pour_vous.py. Le même réglage pour l'onglet « Opinions » n'est pas construit.
6. Une intelligence à soi : myia.py et conseil.py, pour regarder, lire, écouter et sortir à Paris. L'IA d'un fournisseur, appelée par ia.py et
   myia_ia.py, lit des textes publics : elle ne reçoit ni vos goûts, ni vos demandes à MyIA.
7. Le droit de vérifier : ce fichier, version.py, et version dans app.py.

LE LIEN AVEC LES TEXTES FONDATEURS
Quatre pages : le manifeste (/manifeste.html), les sept piliers (/piliers.html), la charte fondatrice (/charte.html) et
« Transparence et vérification » (/transparence.html). Un commentaire « Manifeste : », « Piliers : », « Charte : » ou
« Transparence : » recopie, mot pour mot, une phrase de la page nommée à l'endroit où le code est censé l'appliquer, et dit où
le code s'arrête. Il ne prouve rien : c'est au code qui le suit de le montrer. Une promesse
que rien ne cite ici n'est pas forcément tenue ailleurs.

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
