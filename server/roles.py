"""Les rôles : ce pour quoi le public connaît une personnalité. C'est le niveau où l'on compare.

Une grande catégorie (« Art et culture ») sert à entrer ; un rôle (« Acteurs et actrices ») dit avec qui une
personnalité est classée. Une personnalité a une seule fiche et une seule série de notes ; elle peut avoir deux
rôles, et paraît alors dans deux classements, avec les mêmes notes.

Qui décide du rôle, dans l'ordre :
1. la liste À LA MAIN ci-dessous (BY_HAND) : elle a toujours le dernier mot ;
2. sinon une IA, qui lit la fiche Wikipédia de la page (server/ia.py) : elle doit recopier les mots de la fiche qui
   justifient chaque rôle, et le programme vérifie qu'ils y sont ;
3. sinon rien : la page garde sa grande catégorie (server/categories.py) et n'a pas de rôle.
Les faits, eux, viennent de Wikidata et jamais de l'IA : est-ce une personne, est-elle décédée.

Changer cette liste ? Augmenter VERSION : les pages rangées par l'IA le seront de nouveau à leur prochaine ouverture.
"""
from __future__ import annotations

VERSION = 1

# Un classement par rôle ne se propose que s'il y a au moins ce nombre de pages notées dedans.
MIN_PAGES = 3

GROUP = "groupe"            # un groupe de musique : rangé par règle (Wikidata), jamais par l'IA
NONE = "autre_personne"     # la réponse de l'IA quand aucun rôle ne convient : la page n'a alors pas de rôle

# (identifiant, grande catégorie, ce que l'IA lit pour choisir). L'ordre est celui de l'affichage.
_ROLES = (
    ("acteur", "p-art", "acteurs, actrices, comédiens (cinéma, télévision, théâtre)"),
    ("realisateur", "p-art", "réalisateurs, cinéastes, metteurs en scène, scénaristes, producteurs"),
    ("humoriste", "p-art", "humoristes, imitateurs"),
    ("ecrivain", "p-art", "romanciers, poètes, dramaturges, auteurs de bande dessinée"),
    ("artiste_visuel", "p-art", "peintres, sculpteurs, photographes, dessinateurs, architectes, designers"),
    ("danseur", "p-art", "danseurs, chorégraphes"),
    ("cuisinier", "p-art", "chefs cuisiniers, pâtissiers"),
    ("chanteur", "p-music", "chanteurs, chanteuses, auteurs-compositeurs-interprètes"),
    ("rappeur", "p-music", "rappeurs, rappeuses"),
    ("musicien", "p-music", "compositeurs, instrumentistes, DJ, chefs d'orchestre"),
    (GROUP, "p-music", None),
    ("footballeur", "p-sport", "joueurs et joueuses de football"),
    ("tennis", "p-sport", "joueurs et joueuses de tennis"),
    ("rugby", "p-sport", "joueurs et joueuses de rugby"),
    ("basket", "p-sport", "joueurs et joueuses de basket-ball"),
    ("cyclisme", "p-sport", "coureurs cyclistes"),
    ("athletisme", "p-sport", "athlètes : course, saut, lancer"),
    ("sport_mecanique", "p-sport", "pilotes de course, auto ou moto"),
    ("sport_combat", "p-sport", "boxe, judo, arts martiaux"),
    ("autre_sportif", "p-sport", "tout autre sport"),
    ("entraineur", "p-sport", "entraîneurs, sélectionneurs, dirigeants sportifs"),
    ("chef_etat", "p-politics", "présidents, chefs de gouvernement, premiers ministres, en fonction ou anciens"),
    ("souverain", "p-politics", "rois, reines, empereurs, princes et membres d'une famille royale"),
    ("responsable_politique", "p-politics",
     "ministres, parlementaires, maires, chefs de parti, candidats, conseillers politiques"),
    ("militant", "p-politics", "militants, syndicalistes, résistants, figures de la société civile"),
    ("juriste", "p-politics", "avocats, magistrats"),
    ("militaire", "p-politics", "militaires, généraux, chefs de guerre"),
    ("journaliste", "p-media", "journalistes, reporters, rédacteurs en chef"),
    ("commentateur", "p-media", "chroniqueurs, éditorialistes, polémistes, consultants qui commentent l'actualité"),
    ("animateur", "p-media", "animateurs et présentateurs de télévision ou de radio"),
    ("createur_web", "p-media", "vidéastes, streamers, influenceurs"),
    ("celebrite", "p-media",
     "personnes connues par leur vie publique ou leur entourage : miss, téléréalité, conjoints, proches"),
    ("dirigeant", "p-business", "chefs d'entreprise, entrepreneurs, investisseurs, banquiers"),
    ("scientifique", "p-science", "chercheurs, médecins, ingénieurs, mathématiciens, astronautes, inventeurs"),
    ("intellectuel", "p-science", "philosophes, historiens, sociologues, économistes, essayistes"),
    ("religieux", "p-spiritual", "papes, prêtres, imams, rabbins, saints, prophètes, fondateurs de religion"),
    ("mode", "p-fashion", "mannequins, créateurs de mode, stylistes"),
    ("fait_divers", "p-other",
     "personnes connues par une affaire judiciaire ou un fait divers : auteurs, victimes, témoins"),
)

ROLES = tuple({"id": r, "category": c} for r, c, _ in _ROLES)
IDS = tuple(r for r, _, _ in _ROLES)
CATEGORY = {r: c for r, c, _ in _ROLES}
FOR_AI = tuple((r, text) for r, _, text in _ROLES if text) + ((NONE, "aucun des rôles ci-dessus"),)


def of_category(category: str) -> list:
    """Les rôles d'une grande catégorie, dans l'ordre d'affichage."""
    return [r for r in IDS if CATEGORY[r] == category]


def clean(found) -> list:
    """Au plus deux rôles connus, sans doublon."""
    out = []
    for role in found or ():
        if role in CATEGORY and role not in out:
            out.append(role)
    return out[:2]


# ------------------------------------------------------------ à la main
#
# Le dernier mot. Une ligne par page : son identifiant Wikidata, un ou deux rôles (aucun : la page n'a pas de rôle).
# Le nom est là pour se relire. La grande catégorie de la page devient celle du premier rôle.

BY_HAND = {
    "Q775989": ("commentateur", "intellectuel"),            # Raphaël Enthoven : demandé par le fondateur, 23 décembre 2026
    # Relecture du catalogue de départ, 23 décembre 2026 : ce que l'IA avait mal rangé
    "Q1835": ("footballeur", "entraineur"),        # Zinédine Zidane : connu d'abord comme joueur
    "Q3367569": ("animateur", "commentateur"),     # Pascal Praud
    "Q737676": ("humoriste", "acteur"),            # Michaël Youn
    "Q3590946": ("humoriste", "animateur"),        # Éric Antoine (magicien)
    "Q207578": ("mode", "acteur"),                 # Laetitia Casta
    "Q853781": ("souverain",),                     # Charlotte Casiraghi : famille princière de Monaco
    "Q232465": ("celebrite",),                     # Pippa Middleton
    "Q32055": ("dirigeant",),                      # Bernard Arnault
    "Q2861214": ("dirigeant",),                    # Ariane de Rothschild
    "Q6109517": ("religieux",),                    # Léon XIV : un pape n'est pas classé avec les chefs d'État
    "Q450675": ("religieux",),                     # François (pape)
    "Q64281962": ("responsable_politique",),       # Emmanuel Grégoire : maire, pas chef d'État
    "Q63766719": ("responsable_politique",),       # Benoît Payan : maire
    "Q28034971": ("responsable_politique",),       # Zohran Mamdani : maire
    "Q28935729": ("responsable_politique",),       # J. D. Vance : vice-président
    "Q60772": ("responsable_politique",),          # Ursula von der Leyen : présidente de la Commission européenne
    "Q12920": ("animateur",),                      # Igor et Grichka Bogdanoff : deux personnes sur une page : l'IA ne la lit pas
    "Q18711110": ("humoriste", "acteur"),          # Alison Wheeler : la preuve donnée par l'IA n'était pas mot pour mot dans la fiche
    "Q7322": (),                                   # Christophe Colomb : navigateur : aucun rôle ne convient
    "Q340260": (),                                 # Achille Zavatta : clown : aucun rôle ne convient
    "Q2834400": (),                                # Alexia Laroche-Joubert : productrice de télévision
    "Q124138": (),                                 # Gianni Infantino : dirigeant du football
    "Q5052882": (),                                # Catherine Pollard : diplomate
}

# ------------------------------------------------- pages sans classement
#
# Les figures fondatrices des religions, et les pages qui nomment Dieu. On peut chercher ces pages, les noter et
# lire leur résultat, comme toute page. Mais elles n'entrent dans aucun classement, ni dans les points chauds, ni
# dans la pile de cartes : Opidia ne met pas ces figures en compétition, et ne les met pas sous les yeux de qui ne
# les cherche pas. La même règle pour toutes les traditions. Liste tenue à la main ; décision du 23 décembre 2026.

QUIET = frozenset((
    "Q51666",       # Jésus de Nazareth
    "Q302",         # Jésus-Christ (Wikipédia en français a les deux pages)
    "Q9458",        # Mahomet
    "Q9441",        # Siddhartha Gautama (le Bouddha)
    "Q9077",        # Moïse
    "Q9181",        # Abraham
    "Q190",         # Dieu
    "Q234801",      # Allah
    "Q105173",      # YHWH
))
