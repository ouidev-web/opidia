"""Les rôles et les rubriques : le niveau où l'on compare.

Un rôle dit ce pour quoi le public connaît une personnalité ; une rubrique dit ce qu'est un sujet (« Villes »,
« Clubs », « Desserts »). Un sujet n'en a qu'une. Les deux listes suivent les mêmes règles, écrites ici.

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

VERSION = 4      # 2 : l'IA donne aussi le pays de la personne ; 3 : les sujets ont une rubrique (23 décembre 2026) ;
                 # 4 : le deuxième rôle est donné moins souvent, « dirigeant » veut dire connu pour une entreprise (28 décembre 2026)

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
    ("dirigeant", "p-business", "chefs d'entreprise, entrepreneurs, investisseurs, banquiers, connus pour leur entreprise"),
    ("scientifique", "p-science", "chercheurs, médecins, ingénieurs, mathématiciens, astronautes, inventeurs"),
    ("intellectuel", "p-science", "philosophes, historiens, sociologues, économistes, essayistes"),
    ("religieux", "p-spiritual", "papes, prêtres, imams, rabbins, saints, prophètes, fondateurs de religion"),
    ("mode", "p-fashion", "mannequins, créateurs de mode, stylistes"),
    ("fait_divers", "p-other",
     "personnes connues par une affaire judiciaire ou un fait divers : auteurs, victimes, témoins"),
)

# Les rubriques des sujets : tout ce qui n'est pas une personne. Une seule par page. On range ce que la chose EST, pas ce
# dont elle parle : un film sur le football va avec les films. La catégorie donne la grande rubrique (topics.SECTIONS).
NO_RUBRIC = "autre_sujet"   # la réponse de l'IA quand rien ne convient : la page garde sa grande catégorie
_RUBRICS = (
    ("film", "movies", "films, séries de films"),
    ("serie", "tv-shows", "séries télévisées, feuilletons"),
    ("emission", "tv-shows", "émissions de télévision ou de radio, jeux télévisés, téléréalité"),
    ("livre", "books", "romans, contes, récits, essais, sagas littéraires"),
    ("bd", "books", "bandes dessinées et mangas, le genre comme les titres"),
    ("univers", "culture-other", "personnages de fiction, et univers déclinés en films, jeux, livres ou séries à la fois"),
    ("musique", "music", "genres musicaux, chansons, albums, danses, pratiques musicales"),
    ("art", "arts", "œuvres d'art, formes d'art, mode vestimentaire, spectacle vivant, troupes et compagnies"),
    ("evenement_culturel", "arts", "festivals, cérémonies, prix et concours culturels"),
    ("jeu_video", "games", "jeux vidéo, séries de jeux vidéo"),
    ("jeu", "games", "jeux de société, de cartes, de lettres, de hasard ou d'argent"),
    ("reseau_social", "apps-games", "réseaux sociaux, plateformes de vidéos, toutes les messageries, applications de rencontre"),
    ("assistant_ia", "apps-games", "assistants et modèles d'intelligence artificielle"),
    ("appli", "apps-games", "autres logiciels, applications, sites, services en ligne, systèmes d'exploitation"),
    ("plat", "food", "plats et recettes salés"),
    ("dessert", "food", "desserts, pâtisseries, viennoiseries, confiseries"),
    ("boisson", "food", "boissons, avec ou sans alcool"),
    ("aliment", "food", "aliments et produits : fromages, fruits, viandes, volailles et fruits de mer, pain, condiments, pâtes à tartiner"),
    ("cuisine", "food", "cuisines d'un pays, régimes et façons de se nourrir : végétarisme, véganisme, restauration rapide"),
    ("discipline", "sport", "sports, disciplines et pratiques sportives ou physiques"),
    ("club", "sport", "clubs et équipes de club"),
    ("equipe", "sport", "équipes nationales"),
    ("competition", "sport", "compétitions, championnats, tournois, récompenses sportives"),
    ("ville", "travels", "villes et communes"),
    ("pays", "travels", "pays et États"),
    ("region", "travels", "régions, provinces, territoires, toutes les îles"),
    ("monument", "travels", "monuments, musées, quartiers, sites construits et parcs à visiter"),
    ("site_naturel", "travels", "une montagne, un désert, une forêt, une mer, un site naturel précis (pas une île)"),
    ("voyage", "travels", "façons de voyager, de se loger ou de passer ses vacances"),
    ("entreprise", "economy", "entreprises, marques, enseignes"),
    ("argent", "economy", "monnaies, impôts, épargne, bourse, finance, notions d'économie comme la croissance"),
    ("travail", "economy", "travail, salaires, retraites, organisation du travail"),
    ("parti", "politics", "partis, mouvements politiques ou de protestation, associations militantes"),
    ("institution", "politics", "institutions, assemblées, fonctions et organisations publiques, distinctions officielles"),
    ("courant", "politics", "idéologies, doctrines, courants d'idées, grands principes"),
    ("election", "politics", "élections, primaires et référendums précis, passés ou à venir"),
    ("mesure", "politics", "lois, règles, droits, interdictions et mesures publiques pour ou contre lesquels on peut être"),
    ("media", "media", "journaux, chaînes, radios, groupes audiovisuels, agences de presse"),
    ("fete", "other", "fêtes, célébrations, jours fériés"),
    ("ecole", "ideas", "école, études, examens, méthodes d'éducation"),
    ("societe", "other", "phénomènes de société, générations, modes de vie, loisirs, traditions comme la chasse et la corrida, croyances populaires"),
    ("histoire", "history", "événements historiques, guerres, catastrophes, naufrages, grandes affaires"),
    ("religion", "ideas", "religions, Églises, divinités, livres sacrés, pratiques et fêtes propres à une religion"),
    ("communaute", "other",
     "peuples, communautés et groupes de personnes définis par l'origine, la religion, l'orientation sexuelle, l'identité de genre ou le handicap ; et ces orientations, ces identités et ces handicaps eux-mêmes : homosexualité, surdité, autisme, trisomie"),
    ("animal", "nature", "animaux, espèces et races"),
    ("nature", "nature", "météo, saisons, plantes, types de milieux naturels, phénomènes naturels"),
    ("ecologie", "nature", "pratiques, objets et problèmes liés à l'environnement : climat, déchets, pollution, pesticides, agriculture"),
    ("transport", "science", "véhicules et moyens de transport, électriques ou non, sauf les armes"),
    ("technologie", "science", "technologies, objets, appareils, armes, inventions"),
    ("energie", "science", "sources, production et transport d'énergie, fusion et fission comprises"),
    ("espace", "science", "espace, astronomie, fusées et vaisseaux spatiaux, missions spatiales"),
    ("savoir", "science", "sciences, disciplines, théories, notions savantes"),
    ("sante", "health", "maladies, soins, médecines, thérapies, établissements de santé, corps, sommeil, jeûne"),
    ("substance", "health", "tabac, drogues, alcool comme substance, médicaments, vapotage"),
)
RUBRICS = tuple(r for r, _, _ in _RUBRICS)
FOR_AI_TOPICS = tuple((r, text) for r, _, text in _RUBRICS) + ((NO_RUBRIC, "aucune des rubriques ci-dessus"),)

# Les thèmes d'un article de presse (server/themes.py), tels que l'IA les lit. Ce sont ceux de themes.json, dans le même ordre.
FOR_AI_THEMES = (
    ("foot", "football : clubs, joueurs, matchs, transferts, fédérations"),
    ("cinema", "cinéma : films, acteurs, réalisateurs, festivals de cinéma"),
    ("ia", "intelligence artificielle : modèles, assistants, robots conversationnels, entreprises d'IA"),
    ("societe", "vie en société, lois et mesures débattues, famille, logement, justice, faits divers, discriminations"),
    ("musique", "musique : chanteurs, groupes, albums, concerts"),
    ("medias", "médias : journaux, chaînes, émissions, journalistes, animateurs, créateurs de vidéos"),
    ("voyage", "voyages, tourisme, villes et pays à visiter"),
    ("economie", "économie : entreprises, emploi, salaires, impôts, prix, consommation, bourse"),
    ("politique", "politique : gouvernement, élus, partis, élections, diplomatie, guerres"),
    ("series", "séries télévisées"),
    ("sport", "sport, sauf le football : tennis, rugby, basket, cyclisme, athlétisme, ski, natation, combat, auto"),
    ("cuisine", "cuisine, restaurants, recettes, aliments, boissons"),
    ("livres", "livres, écrivains, bandes dessinées"),
    ("tech", "technologie : téléphones, applications, réseaux sociaux, internet, sécurité informatique"),
    ("nature", "nature, animaux, climat, écologie, énergie, météo"),
    ("sciences", "sciences, recherche, espace"),
    ("jeux", "jeux vidéo et jeux de société"),
    ("sante", "santé : maladies, médecine, hôpitaux, bien-être"),
    ("histoire", "histoire, archéologie, anniversaires d'événements passés"),
    ("education", "école, université, élèves, enseignants, examens"),
    ("arts", "arts, expositions, musées, théâtre, danse, humour, patrimoine"),
)

# Deux rubriques qui ferment la page : elle se lit, mais ne se note pas (voir « les pages fermées », server/categories.py).
CLOSED_RUBRICS = {"religion": "foi", "communaute": "groupe"}

ROLES = tuple({"id": r, "category": c} for r, c, _ in _ROLES)
IDS = tuple(r for r, _, _ in _ROLES)
CATEGORY = {r: c for r, c, _ in _ROLES + _RUBRICS}
FOR_AI = tuple((r, text) for r, _, text in _ROLES if text) + ((NONE, "aucun des rôles ci-dessus"),)


def of_category(category: str) -> list:
    """Les rôles d'une grande catégorie, dans l'ordre d'affichage."""
    return [r for r in IDS if CATEGORY[r] == category]


def of_categories(categories) -> list:
    """Les rubriques de ces catégories (une grande rubrique de sujets), dans l'ordre d'affichage."""
    return [r for r in RUBRICS if CATEGORY[r] in categories and r not in CLOSED_RUBRICS]


def clean(found) -> list:
    """Au plus deux rôles connus, sans doublon."""
    out = []
    for role in found or ():
        if role in CATEGORY and role not in out:
            out.append(role)
    return out[:2]


# ------------------------------------------------------------ à la main
#
# Un choix de l'équipe, qui passe avant la règle et avant l'IA. Il change le classement où la page apparaît, jamais une
# note ni un résultat. Une ligne par page : son identifiant Wikidata, un ou deux rôles (aucun : la page n'a pas de rôle).
# Le nom est là pour se relire. La grande catégorie de la page devient celle du premier rôle.

BY_HAND = {
    "Q775989": ("commentateur", "intellectuel"),            # Raphaël Enthoven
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
    # La liste des 1 000 personnalités (tools/pile_premiers.txt), relue le même jour
    "Q353514": ("sport_combat",),  # Teddy Riner : judoka
    "Q2673": ("acteur", "sport_combat"),  # Chuck Norris
    "Q3258883": ("cyclisme", "commentateur"),  # Marion Rousse : championne de France, puis consultante
    "Q3189071": ("cyclisme",),  # Julian Alaphilippe
    "Q64503941": ("athletisme",),  # Blandine L'Hirondel : course de trail
    "Q19867079": ("basket",),  # Gabby Williams
    "Q110416306": ("danseur",),  # Elsa Bois
    "Q75983293": ("createur_web", "autre_sportif"),  # Wass Freestyle
    "Q45094361": ("celebrite", "dirigeant"),  # Fayza Lamari : connue comme mère et conseillère de Kylian Mbappé
    "Q7172014": ("responsable_politique", "commentateur"),  # Pete Hegseth : ministre américain
    "Q48923541": ("ecrivain",),  # Sophie Brocas : préfète, pas chef d'État
    "Q20020731": ("chef_etat", "responsable_politique"),  # Élisabeth Borne
    "Q6182718": ("dirigeant",),  # Jerome Powell : président de la banque centrale américaine
    "Q380443": ("commentateur", "intellectuel"),  # Alain Finkielkraut : deux rôles, comme Raphaël Enthoven
    "Q2617157": ("commentateur", "militant"),  # Alain Soral : deux rôles
    "Q15811211": ("intellectuel",),  # Gabriel Zucman : les économistes vont ensemble
    "Q376364": ("intellectuel",),  # Philippe Aghion : économiste
    "Q3350998": ("intellectuel",),  # Olivier Duhamel : politologue
    "Q2851241": ("intellectuel",),  # Anne Pingeot : historienne de l'art
    "Q32341814": ("dirigeant",),  # Stéphane Sitbon : France Télévisions
    "Q18735049": ("createur_web",),  # Mia Khalifa
    # La liste des 1 000 sujets (tools/pile_sujets.txt), relue le même jour
    "Q1129306": ("election",),  # Élection présidentielle française de 2002
    "Q141779845": ("election",),  # Élections générales québécoises de 2026
    "Q895188": ("histoire",),  # Maison de Bourbon-Siciles
    "Q834364": ("histoire",),  # Clan Hōjō
    "Q200686": ("institution",),  # Cinquième République (France)
    "Q30503094": ("parti",),  # Groupe La France insoumise
    "Q1281799": ("nature",),  # Éclipse solaire du 11 août 1999
    "Q42937": ("univers",),  # Guerre de Troie
    "Q50193": ("univers",),  # Cheval de Troie
    "Q48961": ("univers",),  # Calypso
    "Q136163131": ("societe",),  # Six-seven
    "Q27970888": ("societe",),  # Théorie conspirationniste du Pizzagate
    "Q926348": ("societe",),  # Nouvel ordre mondial (théorie du complot)
    "Q1191221": ("societe",),  # Blue Monday (jour)
    "Q260858": ("competition",),  # Championnat d'Europe de football
    "Q1148179": ("competition",),  # Structure des championnats de football en France
    "Q1420750": ("competition",),  # Étoile (football)
    "Q129344299": ("film",),  # Marsupilami (film)
    "Q65979945": ("film",),  # Trois Jours et une vie (film)
    "Q141866576": ("film",),  # Box-office France 2026
    "Q597286": ("evenement_culturel",),  # France au Concours Eurovision de la chanson
    "Q8719053": ("art",),  # Salle de concert
    "Q35657": ("region",),  # États des États-Unis
    "Q184851": ("region",),  # Diego Garcia
    "Q223": ("region",),  # Groenland
    "Q1183": ("region",),  # Porto Rico
    "Q405": ("espace",),  # Lune
    "Q55129708": ("createur_web", "humoriste"),  # Mcfly et Carlito : un duo, avec les personnalités
    # Ce dont on parle le plus sur X (tools/pile_premiers_x.txt et pile_sujets_x.txt), relu le même jour
    "Q287607": ("realisateur", "acteur"),  # Rob Reiner
    "Q156916": ("militaire", "responsable_politique"),  # François Darlan
    "Q3021823": ("dirigeant",),  # Delphine Ernotte
    "Q2833474": ("dirigeant",),  # Alexandre Bompard
    "Q2904131": ("fait_divers",),  # Jeffrey Epstein
    "Q5556756": ("fait_divers",),  # Ghislaine Maxwell
    "Q74631975": ("fait_divers",),  # Jean-Luc Brunel
    "Q2732465": ("entraineur", "footballeur"),  # Jean-Louis Gasset
    "Q3289951": ("argent",),  # Marché immobilier français
    "Q1341368": ("argent",),  # Prix de l'énergie
    "Q7980959": ("argent",),  # Fraude sociale
    "Q191731": ("institution",),  # Drapeau de la Palestine
    "Q8463": ("histoire",),  # Esclavage
    "Q2972114": ("travail",),  # Chômage en France
    # Relecture du 24 décembre 2026
    "Q458260": ("dirigeant", "intellectuel"),  # Alain Minc : essayiste, sans mandat
    "Q3362697": ("responsable_politique", "intellectuel"),  # Pap Ndiaye : historien
    "Q273396": ("responsable_politique",),  # Catherine Colonna : diplomate, pas militante
    "Q16628758": ("journaliste",),  # Didier François
    "Q3086104": ("journaliste",),  # François d'Orcival
    "Q3416142": ("journaliste",),  # Rachid Arhab
    "Q2966418": ("journaliste", "ecrivain"),  # Christophe Ono-dit-Biot
    "Q237": ("pays",),  # Vatican : un État, ouvert à la note comme les autres pays
    "Q42133786": ("societe",),  # Mouvement MeToo
    "Q1172523": ("societe",),  # Démographie de la France
    "Q93615909": ("societe",),  # Prostitution des mineurs en France
    "Q85851607": ("ecole",),  # Parcoursup
    "Q114258161": ("entreprise",),  # Temu (marché)
    "Q25862": ("mesure",),  # Procréation médicalement assistée
    "Q3702971": ("technologie",),  # Donnée personnelle
    # Les sujets, relus un par un le même jour
    "Q58805164": ("parti",),                # Mouvement des Gilets jaunes
    "Q79817": ("substance",),               # Cannabis : Wikipédia décrit la plante
    "Q3428239": ("travail",),               # Retraite en France
    "Q20892": ("monument",),                # Le Mont-Saint-Michel : avec les monuments, pas avec les communes
    "Q1817834": ("nature",),                # Mangrove
    "Q41630": ("sante",),                   # Psychanalyse
    "Q2066172": ("transport",),             # Vélo à assistance électrique
    "Q498439": ("ecologie",),               # Sac plastique
    "Q2020": ("bd",),                       # Dragon Ball : avec Naruto et One Piece
    "Q3149092": ("mesure",),                 # Immigration en France : avec les mesures et les débats publics
    "Q345321": ("mesure",),                  # Abstention : avec le vote obligatoire
    "Q203324": ("sante",),                  # Sieste : avec le sommeil
    "Q239975": ("athletisme",),  # Hasna Benhassi
    "Q311364": ("athletisme",),  # Saïd Aouita
    "Q239993": ("athletisme", "responsable_politique",),  # Nawal El Moutawakel
    "Q108405582": ("athletisme",),  # Ayoub Sadni
    "Q126741129": ("athletisme",),  # Fatima Ezzahra El Idrissi
    "Q6959927": ("athletisme",),  # Najat El Garaa
    "Q2875148": ("entraineur",),  # Aziz Daouda
    "Q368711": ("sport_combat",),  # Badr Hari
    "Q64744015": ("sport_combat",),  # Ilias Ennahachi
    "Q55511599": ("sport_combat",),  # Oumaima El Bouchti
    "Q135616172": ("footballeur",),  # Samir El Mourabet
    "Q47500608": ("footballeur",),  # Yahya Jabrane
    "Q462779": ("footballeur", "entraineur",),  # Medhi Benatia
    "Q21074944": ("entraineur", "responsable_politique",),  # Mohamed Boudrika
    "Q19365724": ("responsable_politique", "entraineur",),  # Fouzi Lekjaa
    "Q2827642": ("responsable_politique", "dirigeant",),  # Ahmed Rahhou
    "Q2821147": ("responsable_politique",),  # Abdellatif Hammouchi
    "Q2735733": ("responsable_politique",),  # Karim Ghellab
    "Q307921": ("chef_etat", "responsable_politique",),  # Abdelilah Benkirane
    "Q16195662": ("dirigeant",),  # Mounir Majidi
    "Q41796280": ("dirigeant",),  # Myriam L'Aouffir
    "Q23021430": ("dirigeant", "animateur",),  # Danièle Henkel
    "Q110183106": ("createur_web", "dirigeant",),  # Simo Life
    "Q542225": ("animateur", "cuisinier",),  # Choumicha
    "Q12216919": ("journaliste", "responsable_politique",),  # Samira Sitaïl
    "Q3533951": ("militant",),  # Touria Chaoui
    "Q3282080": ("militant", "ecrivain",),  # Malika El Fassi
    "Q15754733": ("militant", "intellectuel",),  # Maâti Monjib
    "Q132195596": ("militant", "responsable_politique",),  # Rania Kissi
    "Q379960": ("ecrivain",),  # Driss Chraïbi
    "Q19947657": ("scientifique",),  # Rajaâ Cherkaoui El Moursli
    "Q3571949": ("humoriste", "animateur",),  # Yassine Belattar
    "Q131675555": ("humoriste",),  # Meryem Benoua
    # Relecture du 28 décembre 2026
    "Q190608": ("footballeur",),  # Rui Costa
    "Q28741861": ("responsable_politique",),  # John McEntee
}

# ------------------------------------------------- le pays, corrigé à la main
#
# Le pays d'une personnalité vient de sa fiche, lue par l'IA et vérifié (server/ia.py, check_country). Cette liste
# passe avant : pour une page rangée à la main (l'IA ne la lit pas en ligne), pour un groupe ou un duo (Wikidata ne les donne pas
# pour des personnes, l'IA ne les lit donc pas) ou pour corriger une erreur. Le pays est celui que donne la page Wikipédia. Sans pays
# évident (un pays d'aujourd'hui ne convient pas à Cléopâtre), on n'en met pas : la page paraît dans « Tous les pays ».

COUNTRIES_BY_HAND = {
    "Q775989": ("FR",),         # Raphaël Enthoven
    "Q33729164": ("ES",),  # Georgina Rodríguez
    "Q10283057": ("BR",),  # Flávio Bolsonaro
    "Q463933": ("BA",),  # Vahid Halilhodžić
    "Q164111": ("IR",),  # Farah Pahlavi
    "Q7244714": ("IT",),  # Maria Carolina de Bourbon des Deux-Siciles
    "Q1850305": ("IT",),  # Charles de Bourbon des Deux-Siciles
    "Q853781": ("MC",),  # Charlotte Casiraghi
    "Q334871": ("IR",),  # Reza Pahlavi
    "Q28614": ("RU",),  # Garry Kasparov
    "Q167828": ("RU",),  # Lev Yachine
    "Q516921": ("GH", "FR",),  # André Ayew
    "Q367861": ("GH", "FR",),  # Jordan Ayew
    "Q20666368": ("FR",),  # Bigflo et Oli
    "Q1122583": ("FR",),  # Indochine
    "Q329178": ("FR",),  # Justice
    "Q502328": ("FR",),  # L5
    "Q3577106": ("FR",),  # Ärsenik
    "Q171262": ("FR",),  # Les Enfoirés
    "Q584735": ("FR",),  # Les Rita Mitsouko
    "Q55129708": ("FR",),  # Mcfly et Carlito
    "Q12920": ("FR",),  # Igor et Grichka Bogdanoff
    "Q21426156": ("FR",),  # Feu! Chatterton
    "Q43267": ("US",),  # The Jackson Five
    "Q45165": ("US",),  # System of a Down
    "Q136591": ("US",),  # ZZ Top
    "Q261": ("US",),  # Linkin Park
    "Q42482": ("GB",),  # Iron Maiden
    "Q484427": ("GB",),  # The Cure
    "Q1299": ("GB",),  # The Beatles
    "Q13580495": ("KR",),  # BTS
    "Q138112351": ("CA",),  # Angine de Poitrine
    "Q391974": ("FR", "MA",),  # Roschdy Zem
    "Q27182": ("FR", "MA",),  # Rachida Dati
    "Q3453614": ("FR", "MA",),  # Ruth Elkrief
    "Q23874818": ("FR", "MA",),  # Sakina Karchaoui
    "Q28105164": ("FR", "MA",),  # Mounir Mahjoubi
    "Q1165426": ("MA", "US",),  # Laila Lalami
    "Q609626": ("MA", "FR",),  # Larbi Ben Barek
}

# ------------------------------------------------- pages fermées, à la main
#
# Ce que ces pages ont de particulier, et la règle, sont expliqués dans server/categories.py (« les pages fermées »).
# Cette liste passe avant Wikidata et avant l'IA. Pour rouvrir une page fermée par erreur : son identifiant, et None.

CLOSED_BY_HAND = {
    "Q51666": "foi",        # Jésus de Nazareth
    "Q302": "foi",          # Jésus-Christ (Wikipédia en français a les deux pages)
    "Q9458": "foi",         # Mahomet
    "Q9441": "foi",         # Siddhartha Gautama (le Bouddha)
    "Q9077": "foi",         # Moïse
    "Q9181": "foi",         # Abraham
    "Q190": "foi",          # Dieu
    "Q234801": "foi",       # Allah
    "Q105173": "foi",       # YHWH
    "Q4730963": "foi",      # Aïcha, épouse de Mahomet
    "Q101054": "foi",       # Baháʼu'lláh
    "Q41662": "foi",        # Ramadan
    "Q132994": "foi",       # Yom Kippour
    "Q12131": "groupe",     # Handicap
    "Q12133": "groupe",     # Surdité
    "Q10874": "groupe",     # Cécité
    "Q1049655": "groupe",   # Paraplégie
    "Q194101": "groupe",    # Nanisme
    "Q132971": "groupe",    # Dyslexie
    "Q1771029": "groupe",   # Transidentité
    "Q467": "groupe",       # Femme
    "Q8441": "groupe",      # Homme
    "Q111050069": None,     # Sylvain Durif : Wikidata le dit « prophète », ce qui fermait la page ; rouverte à la main
    # Des courants et des fêtes d'une religion : fermés au même titre. Noël, Mardi gras et la Chandeleur restent ouverts.
    "Q9585": "foi",  # Chiisme
    "Q868160": "foi",  # Fraternité sacerdotale Saint-Pie-X
    "Q21196": "foi",  # Pâques
    "Q209663": "foi",  # Lundi de Pâques
    "Q39864": "foi",  # Pentecôte
    "Q132001": "foi",  # Épiphanie
    "Q51638": "foi",  # Ascension (fête)
    "Q123542": "foi",  # Mercredi des Cendres
    "Q152395": "foi",  # Fête-Dieu
    "Q514400": "foi",  # Aïd al-Adha
    "Q464458": "foi",  # Aïd el-Fitr
    "Q367660": "foi",  # Aïd Moubarak
    # Trois vêtements religieux : fermés au même titre. Les pages de débat, « Affaires du voile islamique en France » et
    # « Laïcité en France », restent ouvertes.
    "Q172317": "foi",  # Hidjab
    "Q305718": "foi",  # Abaya
    "Q936034": "foi",  # Burkini
}
