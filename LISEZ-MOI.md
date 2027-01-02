# Opidia : le site et la web app de test

- **Le site** (http://localhost:8787) : la présentation du projet et le simulateur. Tout y est
  donnée d'exemple.
- **La web app de test** (http://localhost:8787/app.html) : de vrais comptes, de vraies notes,
  de vrais commentaires. On y entre par le bouton « S'inscrire » du site.

## Lancer sur ce Mac

Double-cliquer sur **Lancer Opidia.command**. Le navigateur s'ouvre tout seul. Fermer la
fenêtre Terminal arrête tout. En ligne de commande : `python3 run.py`

Il faut Python 3 (déjà présent) et internet, pour Wikipédia. La base MongoDB est dans
`outils/`, rien n'est installé ailleurs sur le Mac.

## Test ou pilote : un seul réglage

Le serveur est à l'une des deux étapes du lancement, selon la variable `OPIDIA_PHASE` :

- `pilote` (la valeur par défaut depuis la version 2026.12.24, en ligne comme sur ce Mac) : on entre
  avec une clé d'accès (passkey), on lit tout, et les trois questions viennent au moment de noter ou d'écrire.
- `test` (à régler exprès, sur un serveur d'essai) : on entre avec un code à 6 chiffres, puis nationalité,
  sexe et année de naissance.

Le site, la web app et la page des preuves demandent l'étape au serveur (`/api/version`) et montrent
les textes qui vont avec ; sans réponse du serveur, les pages montrent le pilote. Pour revoir la version
de test sur ce Mac : `OPIDIA_PHASE=test python3 run.py`

Essayer le pilote : ouvrir http://localhost:8787/#sign-up dans Chrome ou Safari, « Créer ma clé
d'accès ». L'ordinateur demande l'empreinte ou le mot de passe de la session. Les comptes créés avec un
code à 6 chiffres ne s'ouvrent pas en mode pilote ; ils ne sont pas effacés pour autant.

## Essayer

1. « S'inscrire », puis « Créer un compte » : un code à 6 chiffres, par exemple le début de
   votre numéro de téléphone.
2. Nationalité, sexe (femme ou homme), année de naissance (adultes seulement). Seule l'année est demandée et gardée.
   Le code postal est facultatif : il donne la ville, à titre indicatif. Elle se change ou s'efface dans
   « Autre › Ma commune ». Les autres ne la voient pas, et les résultats ne l'utilisent pas.
3. **Popularité › Noter** : une carte à la fois, avec la photo entière, aux proportions de
   Wikipédia. Cinq visages de la même taille pour noter (−10, −3, 0, +3, +10) et, dessous,
   « Pas d'avis » et « Passer » (passer ne donne aucune note : la carte ne revient que si
   on demande à la revoir). On peut aussi glisser la carte : un peu pour 0, plus loin pour ±3
   ou ±10, à droite positif, à gauche négatif, vers le haut « Pas d'avis ».
   Après le choix, la carte montre votre visage, puis l'avis général des gens, et la
   suivante arrive toute seule au bout d'une seconde (toucher la carte pour aller plus
   vite). La bulle en haut à droite de la carte ouvre une fenêtre pour écrire un commentaire
   sans quitter la page ; touchée pendant que le résultat s'affiche, elle retient la carte
   le temps d'écrire. La flèche ↩ revient à la carte d'avant. Sur un téléphone, tout
   tient sur un écran. En haut, on choisit Personnalités ou Sujets (jamais mélangés), un pays,
   « en vie » ou « disparues », l'ordre des cartes et, dans « Filtres », des catégories et
   des sous-catégories. C'est le même réglage que « Mes cartes à noter » dans « Autre ».
   **Popularité › Classement** : on compare ce qui se compare, un rôle (« Commentateurs ») ou
   une rubrique (« Films »), pour un pays et un statut. Le titre dit lesquels. Glisser une
   ligne la note, avec les mêmes distances que la carte. Les pages qui n'ont pas encore assez
   de notes sont listées à part, « En attente de résultat », sans rang. À moins de trois
   résultats, il n'y a pas de rang.
   **Popularité › Points chauds** : une carte des sujets les plus notés sur 24 h, 7 jours ou
   30 jours, rangés par catégorie. Plus une case est grande, plus le sujet a reçu de notes ;
   sa couleur et son mot donnent l'avis général de ces notes (la médiane). La moyenne est sur la page du sujet.
   Chaque case a un portrait rond en bas à droite, ou des initiales si l'image manque. Sans
   couleur : moins de 5 notes sur la période. Toucher une case ouvre le sujet.
4. Dans un sujet : noter, voir les résultats, commenter, ajouter un article de presse. Le
   résumé de Wikipédia tient en deux lignes ; « Voir plus » montre la suite. Tant qu'on n'a pas
   noté, la carte pour noter vient d'abord, les résultats juste après. Une fois la note donnée,
   les résultats viennent tout de suite, et il reste une ligne en dessous : « Vous avez noté ce
   sujet. », « Changer ma note », « Retirer ma note ». Les
   résultats commencent par une phrase simple (« 8 notes sur 9 sont positives. ») ; la
   médiane, le score pop et la moyenne sont rangés derrière « Voir le calcul ».
   Sous le titre de la carte, le bouton **Tout le monde** ouvre le filtre : on choisit un sexe,
   un âge, une nationalité, seuls ou combinés, et « Valider » met la carte à jour. Un trait sur
   chaque barre rappelle alors l'avis de tout le monde. Un groupe se montre à partir de
   5 notes.
   **Pour voir un résultat, il faut au moins 2 notes sur le sujet** : en local, créez un
   deuxième compte de test (un autre code) et notez le même sujet.
5. **Infos** : la Une, c'est-à-dire les articles de presse rangés par les ▲ et les ▼ des lecteurs (`server/une.py`), et « Pour vous ».
   **Chercher**, la loupe en haut de tous les écrans : un seul champ. « Opidia », le choix de départ, cherche
   partout : les sujets à noter (sur Wikipédia), puis les personnes, les articles de presse, les
   posts et les textes longs. On peut ne garder que **Wikipédia** (les sujets à noter, et rien
   d'autre), **Presse**, **Posts** ou **Blogue**.
   **Opinions** a deux onglets. **Posts** : les avis courts, écrits sur un sujet (1 000 caractères
   au plus). Chaque carte commence par son auteur ; le sujet dont il parle est à côté (dessous,
   sur un téléphone). **Blogue** : les textes longs, avec un titre (10 000 caractères au plus) ; on les
   écrit dans l'onglet, et on les commente sur leur page.
6. **Donner ma voix** : sur le profil de quelqu'un, ou dans le menu « ⋯ » d'un commentaire. Un
   message explique, puis on confirme ou on annule.
7. **MyIA** : à l'essai chez les pionniers, elle propose jusqu'à trois vraies idées pour regarder, lire, écouter ou
   sortir à Paris : voir « MyIA », plus bas. Pour les autres, l'écran est un aperçu avec des exemples de sorties.
8. **Autre**, l'icône « ⋯ » en haut à droite : votre **profil** (votre compte et votre solde),
   la **langue**, et trois aperçus : **Sondages** (une entreprise ou une institution demande un
   avis), **Ma commune** (une commune décide avec ses habitants) et **Réglages**. Tout ce qu'on
   touche dans un aperçu répond que la fonction viendra avec les vrais comptes. À côté de
   l'icône, le nombre de commentaires qu'il vous reste cette semaine ouvre aussi le profil.
   Tout en bas, **Un jour sur Opidia** : deux idées annoncées sans date, **Débat différé** et
   **Affinité**. On ne voit que leurs noms ; un clic sur un nom ouvre un dessin au trait et
   quelques phrases. Rien n'est construit. La même annonce est dans le simulateur du site.

Pour jouer une deuxième personne : ouvrir une fenêtre de navigation privée et créer un autre
compte. On ne peut pas pousser ▲ ce qu'on a publié soi-même.

**Repartir de zéro** : arrêter Opidia, supprimer le dossier `data/`, relancer.

## Ce que fait la version de test, et ce qu'elle ne fait pas

| Oui | Pas encore |
|---|---|
| Compte par code à 6 chiffres (version de test) ou par clé d'accès (pilote) | Vérification d'identité |
| Noter de −10 à +10 presque toute page Wikipédia, en 21 langues (voir « Les pages fermées ») | MyIA ouverte à tous (à l'essai chez les pionniers) |
| Résultats : l'avis général en un mot (la médiane), le détail des notes, score pop, moyenne, par sexe, âge et nationalité | Réglages (aperçu seulement) |
| Commentaires, réponses, ▲ et ▼, signalements | Suivre quelqu'un |
| Solde de commentaires, d'articles et de textes longs, « Donner ma voix », statuts Membre, Voice et Big Voice | Les autres règles de `PROPOSITION-REGLES.md` |
| Articles de presse : on colle le lien, le titre et la photo arrivent | Écran de modération |
| Profil, changement de pseudo, suppression du compte | |
| Points chauds : la carte des sujets les plus notés sur 24 h, 7 jours ou 30 jours | La constellation (les sujets reliés par ceux qui les notent pareil) : laissée de côté |

Les règles appliquées :

- une personne, une note par sujet ; la nouvelle remplace l'ancienne ;
- aucun résultat n'est publié avant 2 notes (réglage `OPIDIA_MIN_NOTES`, à relever pour le
  lancement public) : avant, le serveur ne donne que le nombre de notes. Avec une seule note,
  on verrait ce que la personne a répondu ;
- « avis divisés » : quand au moins 4 notes sur 10 sont négatives et au moins 4 sur 10
  positives, ces mots prennent la place du mot de la médiane, comme dans les textes fondateurs. La page
  du sujet dit la médiane juste en dessous ;
- personne ne voit la note de quelqu'un d'autre : le serveur ne la donne jamais, même à son
  auteur (il dit seulement s'il a noté) ;
- points chauds : une case dit l'avis général de la période dès que celle-ci compte `OPIDIA_MIN_NOTES` notes
  (2 dans la version de test, 5 au pilote), quels que soient les chiffres des autres périodes. En dessous, elle
  n'a pas de couleur et donne seulement son nombre de notes (`hot` dans `server/topics.py`) ;
- le classement ne donne plus les points gagnés dans la semaine (`delta`) : aucun écran ne les
  affichait, et avec une seule note nouvelle dans la semaine, ce chiffre était cette note ;
- « Passer » n'enregistre rien sur le serveur. Le navigateur garde la liste des pages passées, pour ce compte
  (`localStorage`, clé `opidia-passees-…`, dont la fin est tirée du compte par `accounts.shelf` sans le désigner). Il l'envoie dans
  le corps de `POST /api/deck`, 500 numéros au plus par demande ; au-delà, l'app lit la pile par lots (`scan`, puis `only`).
  La liste s'efface à la déconnexion, à la suppression du compte, ou avec « Effacer les cartes passées » ;
- un geste a les mêmes distances partout (`SW` et `level`, dans `web/app/app.js` et dans le simulateur) : moins de 16 px, rien ;
  de 16 à 55 px, 0 ; de 56 à 111 px, ±3 ; à partir de 112 px, ±10. Un geste interrompu ou ramené au centre n'envoie rien ;
- « Pas d'avis » est une réponse, mais pas une note : il est enregistré à part, affiché sous les
  résultats, et ne change ni l'avis général (la médiane), ni le score pop, ni la moyenne. Le
  sujet ne revient plus dans les cartes à noter ;
- les cartes à noter (`server/pile.py`) : chacun choisit ses catégories, ses rôles ou rubriques, un pays, un statut et un
  ordre. L'ordre de départ, « Suggestions » : une page proche de celles qu'on a notées (sans note, ou si rien n'est proche : une page de plus parmi les
  plus notées), deux pages parmi celles qui ont reçu le plus de notes, puis une à qui il en manque peu pour un premier résultat. Les pages sans aucune note viennent ensuite, tirées pour chaque compte entre pages de rang voisin : personne n'est en
  tête pour tout le monde. « Les plus notées » suit strictement le nombre de notes. On ne lit jamais ce que disent les notes pour
  choisir une carte. Les trois autres (« Bientôt un résultat », « Les plus connues », « Au hasard ») se combinent. Quand une sélection
  est finie, l'écran le dit et propose d'élargir : rien ne la complète en silence.
  Limite connue : une page déjà très notée passe plus souvent, donc reçoit plus de notes. Une carte sur quatre va à une page
  qui en a peu, et les autres ordres restent à un geste ;
- les centres d'intérêt (`server/priorites.py`, `server/themes.json`) : juste après l'inscription, chacun choisit jusqu'à cinq thèmes sur
  vingt et un, dans l'ordre, et la part de découvertes (0, 10, 20 ou 30 %). Rien n'est coché d'avance, et « Choisir plus tard » suffit. Le premier thème ouvre
  la pile, une carte par thème passe avant toute répétition, puis les places se partagent selon l'ordre (50, 30 et 20 sur 100 pour
  trois thèmes). Une découverte vient d'un thème tiré au sort hors des choix. La carte dit toujours de quel thème elle vient. Ce qu'on
  a noté, et comment, ne change jamais les thèmes. Dans « Personnalités » comme dans « Sujets », « Suggestions » commence par les cartes de
  ces thèmes ; quand ils n'en ont plus, les autres suggestions prennent la suite, dans le même pays. Un filtre de catégorie ou de rôle
  passe avant les thèmes ; un autre ordre que « Suggestions » ne les regarde pas. Le serveur garde le choix, pas la suite : l'état tient dans le navigateur (`opidia-suite-…`) et revient avec chaque
  demande. Changer les thèmes ou leur ordre recommence la suite. Après dix cartes, une question, une seule fois : « Ces suggestions
  vous correspondent-elles ? » ; trois totaux dans le suivi, sans le compte (`server/admin.py`, `fit`) ;
- les pages proches (`server/clickstream.py`, `server/clickstream.json`) : celles que les lecteurs de Wikipédia ouvrent l'une après l'autre, d'après les
  totaux que Wikimedia publie chaque mois (Clickstream, CC0). Le serveur regarde les douze dernières pages notées, jamais la note : −10, 0 et +10
  donnent les mêmes cartes. « Pas d'avis » et « Passer » n'amènent rien. Une carte sur quatre au plus, dans « Suggestions » et dans les centres
  d'intérêt ; elle dit « Proche d'une page notée ». Dans un thème, elle ne passe pas devant un rôle plus important, et ni l'ordre des thèmes ni les
  découvertes ne bougent. Sans aucune note, mais avec un filtre : les pages vers lesquelles les lecteurs vont le plus (« Souvent lue sur
  Wikipédia »). Aucune page n'est ajoutée à la sélection. Les liens gardés sont décrits en haut de `tools/pile_clickstream.py` : entre deux
  personnalités, seulement dans le sport et avec une page en commun (un club, une équipe, une compétition) ; vers un pays, aucun. Le navigateur redemande des cartes après la première note, puis toutes les quatre ;
- le pays de départ des cartes est celui de la nationalité déclarée, tant que la personne n'en a pas choisi un ; le classement
  part du même pays. « Tous les pays » est un choix, gardé comme tel. L'âge, le sexe et la ville n'y jouent aucun rôle ;
- « Les plus connues » :
  d'abord les personnalités de `tools/pile_premiers.txt` et les sujets de `tools/pile_sujets.txt`, dans l'ordre de ces
  deux listes (du 23 décembre 2026 : presse, web et réseaux, puis lectures de Wikipédia en
  2026), mêlées une page sur deux à leurs jumelles `pile_premiers_x.txt` et `pile_sujets_x.txt` (ce dont on parlait le
  plus sur X en français cette semaine-là, compté les 23 et 24 décembre), puis les autres pages les plus lues de
  Wikipédia, mêlées une page sur deux à `tools/pile_foot.txt` (des footballeurs). Les pays viennent en dernier : ouverts à la note et au commentaire, jamais mis en avant. Quelques pages ne sont jamais proposées
  dans les cartes (`NEVER`) ; elles se trouvent par la recherche, se notent et se commentent comme les autres. Cet ordre sert à choisir les cartes ; il n'est jamais montré comme un classement ;
- un pays peut avoir sa propre liste : `tools/pile_pays_ma.txt` pour le Maroc (495 personnalités, diaspora comprise). Elle passe devant
  dans les cartes de ce pays, et seulement là. Y être ne dit rien de la nationalité de quelqu'un : le pays affiché, et le classement
  d'un pays, s'en tiennent à la page Wikipédia. Une page qui n'existe pas en français garde un nom en lettres latines et quelques mots en français ;
- chez les personnalités, on peut aussi ne garder que celles qui sont en vie, ou disparues (un fait de Wikidata), et
  celles d'un pays (lu par l'IA sur la page Wikipédia, mots à l'appui ; à défaut, la nationalité de sa fiche Wikidata). Une page sans pays connu ne sort pas quand
  on en choisit un. « Revoir mes notes » a été retiré le 23 décembre 2026 ;
- personnalités et sujets ne sont jamais mélangés. Wikidata dit si une page parle d'une personne
  et donne son métier : les personnalités sont rangées par métier (sport, politique, musique…),
  les sujets par rubrique ;
- un article partagé vient toujours d'un média de la liste (`server/medias.txt` : 1 544 sites, 196 pays et territoires). Le lien doit mener à un
  article, pas à un accueil ni à une rubrique. L'app montre la liste sous le champ de partage, et on peut y chercher. Un lien
  partagé avant la liste n'entre plus à la Une, mais reste sur la page de son sujet et chez la personne qui l'a partagé ;
- la Une (`server/une.py`) : seuls comptent les ▲ et les ▼ des 72 dernières heures. Un article entre au classement avec
  5 participants et plus de ▲ que de ▼. Son score est (▲ − ▼) / (▲ + ▼ + 10) ; à score égal, le plus récent passe devant.
  Deux articles du même journal au plus parmi les cinq premiers. Un emplacement sur cinq va à un article récent que peu de
  gens ont jugé, tiré au sort chaque heure, le même pour tous (« À découvrir »). Des articles de journaux différents sont
  réunis quand tous les mots importants d'un titre sont dans l'autre. Tant qu'aucun article n'est classé, l'app
  les montre tous à égalité, sous « Articles proposés ». Les réglages sont en haut du fichier, et l'app les affiche tels quels ;
- un ▲ sur un article dit « à voir davantage », un ▼ « à voir moins ». Le nombre entre les flèches est le solde de tous les ▲ et ▼
  reçus : on le touche pour voir le détail et la raison du classement ;
- une note n'est jamais montrée, même à son auteur : seulement « Noté » ;
- le résultat d'un groupe apparaît à partir de 5 notes, la moyenne d'un profil à partir de 20 ;
- un signalement est enregistré (une fois par personne), mais ne masque rien pour le moment : la règle est à
  définir ;
- un texte long a son propre solde (1 par semaine et par catégorie, comme l'article de presse :
  2 pour un Voice, 5 pour un Big Voice). Il est entré dans `PROPOSITION-REGLES.md` le 19 décembre 2026
  (règle 4 et tableau des statuts) : une proposition, à discuter comme le reste.
  Pendant qu'on l'écrit, le brouillon reste dans le navigateur (`opidia-draft`), jusqu'à la
  publication. Son auteur peut le supprimer : s'il a été commenté, le texte disparaît mais ce
  que les autres ont écrit dessous reste lisible ;
- chaque semaine, 3 commentaires et 1 article par catégorie ; le compteur repart le lundi à
  0 h, heure universelle. 10 réponses par jour. Supprimer ce qu'on a écrit dans la semaine le
  rend au solde ;
- pendant le pilote, le fondateur partage des articles sans limite de nombre, depuis `/admin.html`. C'est écrit sur chacun et dans les
  règles de l'app et du site ; le calcul de la Une est le même pour eux. `standing.FOUNDER_PHASES` dit dans quelles phases c'est ouvert ;
- un commentaire compte dans la catégorie de son sujet ou de son article. Pour un article, la
  catégorie est devinée dans l'adresse, et la personne peut la changer ;
- donner sa voix : une seule personne par catégorie, qui y a déjà publié quelque chose. Ça
  coûte 1 commentaire par semaine dans cette catégorie. On voit combien de voix une personne
  a reçues, jamais de qui ;
- statut, par catégorie : Membre, puis Voice à 5 voix (10 commentaires et 2 articles), puis
  Big Voice à 50 000 voix (25 et 5), avec plus de ▲ que de ▼ sur ses commentaires et ses textes longs. La règle
  proposée dit 500 voix pour Voice : 5, c'est seulement pour le test. Tous ces nombres sont en
  haut de `server/standing.py` ; après un changement, les statuts sont refaits au démarrage ;
- le titre donné par le journal ne se modifie pas. Certains journaux (Le Monde, Courrier
  international, le New York Times) refusent les robots : l'application propose alors un titre
  tiré du lien, à corriger, et il n'y a pas de photo. On ne contourne pas ce refus. Ce titre vient
  donc de la personne : l'article garde la marque `typed`, et l'écran dit sous le titre « Titre écrit
  par la personne qui partage, pas par le journal. » Si le journal répond que la page n'existe pas
  (404 ou 410), le partage est refusé (`link_missing`) : inventer une adresse chez un vrai journal
  ne suffit pas à lui prêter un titre ;
- quand on partage un article, on peut choisir son sujet sur Wikipédia (facultatif). L'article
  apparaît alors aussi sur la page du sujet et prend sa catégorie. La photo d'un article est
  celle du journal, et rien d'autre : si le journal n'en donne pas (Le Monde refuse les robots),
  l'article s'affiche sans image. L'image du sujet sur Wikipédia ne la remplace plus : on la
  prenait pour celle de l'article. Quand un journal annonce plusieurs photos, trois au plus sont essayées, et
  la première qui existe encore est gardée ; si le site des photos ne répond pas à notre serveur, l'adresse
  annoncée est gardée telle quelle (`_choose`, dans `server/press.py`). Si la page ne répondait pas au moment
  du partage, ou ne donnait pas encore de photo, l'application la redemande quand elle montre l'article, une
  fois par heure et deux fois en tout au plus ; un refus, lui, n'est pas redemandé (`read_again`, dans
  `server/posts.py`). Pour un article
  déjà partagé sans sujet, la personne qui l'a partagé peut l'ajouter depuis la page de
  l'article, une seule fois ;
- « Mes journaux » (Réglages) : les articles des journaux choisis ont leur liste, à côté de la
  Une (`sort=mine`), rangée avec le même score. Personne d'autre ne voit ce choix, et la Une reste la même pour tous ;
- « En bref » : au-dessus des commentaires d'un article, d'un sujet ou d'un texte long, un bouton
  demande à l'IA un résumé court. Il ne paraît que si l'IA est branchée et si la discussion compte plus de
  cinq commentaires (`SUMMARY_MIN`). Seuls le titre et le texte des commentaires partent, sans les pseudonymes. Le
  résumé est gardé tant que le fil ne change pas (`server/posts.py`, `summary`) ;
- « En bref » sur un article (`server/bref.py`) : le bouton ne paraît que si le journal laisse lire l'article. Le serveur le voit au partage, en lisant
  le titre : une page qui se dit réservée aux abonnés (`isAccessibleForFree`), un refus, une vidéo seule ou quelques lignes, et il n'y a pas de bouton.
  Seul oui ou non est gardé (`tldr`), jamais le texte. Pour les articles plus anciens, ou partagés pendant une panne du journal, l'app demande au
  serveur d'essayer (`POST /api/links/tldr`, douze articles au plus à la fois, trois essais) ;
- la photo d'un sujet qui n'en avait pas (`server/topics.py`, `_photo`) : quand quelqu'un ouvre sa page, le serveur retourne voir sur Wikipédia, toutes les
  six heures au plus. Il ne prend que la photo ;
- un lien d'Opidia envoyé ailleurs (`server/partage.py`) : `/api/p/<sujet ou article>` donne à une messagerie le titre, quelques mots et l'image, puis ouvre
  l'app sur la page. Il se lit sans compte et ne montre ni note, ni résultat, ni qui partage. C'est l'adresse qu'envoie l'icône « Partager » d'un sujet,
  celle que copie « Copier le lien de la discussion » et, sur ces deux pages, celle du partage du navigateur (`canonical` dans `web/app/app.js`) ;
- les thèmes d'un article (`server/themes.py`) : la page reliée, la rubrique écrite dans l'adresse du journal, puis l'IA. Après un partage, elle lit le
  titre publié par le journal et la rubrique (`POST /api/links/themes`, vingt titres au plus à la fois) ; avec « En bref » sur un article, elle les donne
  d'après le texte. Ils servent à « Pour vous » et aux « Points chauds » de la presse, jamais à la Une ni aux communautés ;
- les titres de presse dans la langue de la personne (`server/titres.py`) : après un partage, l'IA traduit en français et en anglais les titres des sept derniers
  jours qui ne le sont pas encore, huit à la fois, une seule fois par article. L'app affiche « Traduit » à côté du journal, et le toucher montre le titre
  d'origine. Une traduction qui change un nombre est jetée. La Une, le partage hors d'Opidia et les communautés gardent le titre du journal ;
- la langue de l'app : le français, sauf choix contraire. Un choix est gardé dans le compte (`PUT /api/me/lang`) et se retrouve sur un autre appareil ;
- l'accueil d'après l'inscription : un merci, avec le pseudonyme tiré au sort, qu'on garde ou qu'on change tout de suite, la clé d'accès en trois phrases, puis le choix des centres d'intérêt, avec ses trois
  premières cartes en aperçu. « Qu'est-ce qui vous intéresse dans le projet ? » (dix réponses, plusieurs choix) vient à une visite
  suivante, huit heures au moins après l'inscription (`accounts.VISIT`), une seule fois. Les réponses sont gardées
  sans le compte ; leurs totaux sont dans le suivi (`server/admin.py`, `welcome`). Juste après sa
  réponse, la personne voit « Et les autres, pourquoi sont-ils là ? » : une barre par raison, les
  siennes en vert. Des totaux seulement, et pas avant 5 réponses au pilote (`admin.others`, le même
  seuil que tout résultat) : avant, un message dit qu'elle est parmi les premiers.

## Mettre en ligne

`python3 tools/publier.py` écrit `publication/opidia-org.zip`, à envoyer tel quel. La marche à
suivre est dans la notice, en tête de ce zip.

## Les groupes

L'onglet du milieu. Une personne crée un groupe, un nom suffit, et envoie une invitation. « Notre Une » : chacun propose des articles et
les range avec ▲ et ▼. « Nos avis » : chacun propose un sujet et donne son avis, et le groupe voit ce qu'il en pense. **Ouverts par défaut.** Avec `OPIDIA_COMMUNAUTES=non`, rien ne s'affiche dans l'app et l'API répond
« Adresse inconnue ».

Les essayer sur un Mac : `python3 run.py`, puis « Groupes ».

- Le serveur : `server/communautes.py`, dans la même API et la même base, sous `/api/groupes`. La page : `web/communautes.html`.
- La base ne dit pas quel compte est dans quel groupe. Un membre y est rangé sous un code, calculé à partir du compte et du groupe avec
  `OPIDIA_SECRET`, qui n'est pas dans la base. Une copie de la base seule ne permet pas de refaire ce lien ; la base et le secret ensemble, si.
  Changer `OPIDIA_SECRET` fait perdre à tout le monde l'accès à ses groupes.
- Un avis donné dans un groupe est la note de la personne sur Opidia. Il compte aussi dans les groupes où elle a choisi de noter ce sujet, et dans
  aucun autre : une note donnée sur Opidia n'entre pas seule dans un groupe. Dans un groupe, il est rangé sous un code par sujet, et sa valeur est
  illisible sans `OPIDIA_SECRET`. Un résultat s'ouvre dès deux avis (`TOGETHER`). Un avis
  changé ou retiré, ou un nouvel avis après les cinq premiers, s'y voit au prochain quart d'heure. L'écran ne redit
  jamais une note, même à la personne qui l'a donnée.
- On lit une invitation sans compte. Pour participer, il faut un compte ; il compte une fois par groupe, sur tous ses appareils.
- Les photos des articles passent par le serveur, qui ne les garde pas : le journal ne voit pas qui lit.
- Ce qui est gardé, combien de temps, et les autres limites : en tête de `server/communautes.py`.
- Supprimer son compte fait sortir de tous ses groupes.
- L'équipe : `admin.html` montre les signalements, retire un article, ferme un groupe. `python3 tools/communautes.py` fait la même chose.

## La Fabrique et les pionniers

L'écran « La Fabrique d'Opidia » est dans « Autre » (`app.html#fabrique`). Le code : `server/fabrique.py`.

- **Pionnier** : les cent premiers comptes à donner leur avis (`accounts.PIONEERS`, `accounts._pioneer`). Un badge s'affiche à
  côté du pseudonyme ; on peut le cacher dans son profil. Le numéro n'est montré qu'à la personne. Le badge n'entre dans
  aucun calcul.
- **La place se garde en participant** : après deux semaines sans rien apporter (avis, commentaire, ▲ ou ▼, article, texte long,
  voix donnée, Fabrique), elle passe à la personne suivante (`accounts.SILENCE`, `accounts.pass_on`, une vérification par heure
  au plus). Tant que personne n'attend, elle reste à qui l'a. La place d'un compte supprimé est de nouveau libre.
- **Cinq axes** : l'expérience Opidia, le droit de compter, la qualité du débat, MyIA, l'indépendance d'Opidia. À eux cinq, ils
  couvrent les sept piliers d'Opidia. Dans chacun, des questions de l'équipe et des discussions ouvertes par les pionniers.
  Une question est mise en avant chaque semaine, à tour de rôle ; l'équipe peut en choisir une autre pour sept jours.
- **Les trois questions du manifeste** (« À vous de juger ») sont posées avec ses mots, juste après la première question.
  La page de chacune affiche ce que la charte fondatrice en dit et mène aux deux textes (`fabrique.CHARTER`). Si le manifeste
  ou la charte changent, ces mots se changent là ; un test les compare aux deux pages. Dans une base où la Fabrique est déjà
  ouverte, les questions de départ ne sont pas reposées : une question de plus se pose depuis `/admin.html`.
- **Qui fait quoi** : toute personne inscrite lit et note ; les pionniers proposent, discutent et ouvrent des discussions ;
  l'équipe pose des questions, écrit dans les coulisses et décide, depuis `/admin.html`.
- **La décision** : la proposition la mieux jugée passe devant (jugement majoritaire), à partir de 5 notes. Une version
  corrigée se note à nouveau, depuis zéro. La réponse de l'équipe demande une raison ; la page dit si elle suit l'avis
  collectif et garde toutes les dates annoncées. L'équipe peut s'engager d'avance à suivre le résultat d'une question.
  Une fois la proposition en place, chacun dit si c'est bien ce qui avait été décidé.
- Un point vert sur la pastille « Autre » et une ligne au-dessus des cartes disent ce qui a bougé depuis la dernière visite.
- Sur le site, la page de la Fabrique (`#pioneers`) dit combien de places de pionnier il reste.

## MyIA

Jusqu'à trois idées pour ce soir, une raison pour chacune, et une correction immédiate. Quatre entrées : **Regarder** (au cinéma ou chez moi),
**Lire**, **Écouter**, **Sortir à Paris**. Deux questions facultatives au plus, et une réponse dès la première visite, sans rien savoir de la personne.

**Ouverte aux pionniers.** `OPIDIA_MYIA=oui` l'ouvre à tout le monde, `OPIDIA_MYIA=non` la ferme. Pour les autres, l'écran montre
des exemples et l'API répond « Adresse inconnue », sauf `GET /api/myia` : d'où viennent les idées, et où en est la lecture des sources.

L'essayer sur un Mac : `OPIDIA_MYIA=oui python3 run.py`, puis « MyIA ». La première demande lit l'agenda de Paris : une quinzaine de secondes.

- **D'où viennent les idées.** Les droits de chaque source sont écrits dans `sorties.SOURCES`, et le code les lit : un droit absent coupe l'usage.
  On garde des faits (titre, durée, dates, lien), jamais un texte de présentation, sauf ceux de l'agenda de Paris et de LibriVox.

  | Entrée | Source | Ce qu'on en sait | Ce qu'on n'en sait pas |
  |---|---|---|---|
  | Au cinéma | MesSeances (API ouverte, à citer) : une semaine d'avance, relue toutes les deux à douze heures | la salle, l'heure, la version, la page de réservation | le prix, les places qui restent |
  | Chez moi | ARTE, une page toutes les 45 secondes au plus ; 7 734 films, séries et documentaires des bibliothèques de Paris (ODbL) | sur ARTE : la durée, la date de fin, l'heure de diffusion | sur quel abonnement un film se trouve : « Vérifier où le voir » |
  | Lire | 10 545 livres des bibliothèques de prêt de Paris (ODbL) | l'éditeur, les pages, le nombre de bibliothèques | si un exemplaire est en rayon ce soir |
  | Écouter | 2 190 épisodes et livres audio, de onze éditeurs | la durée, celle du premier chapitre d'un livre | |
  | Sortir | « Que faire à Paris ? » (Ville de Paris, ODbL), relu toutes les six heures | le jour, le prix, le lieu, l'accès | |

- **Les images** (`server/photos.py`). Aucune n'est copiée : on garde son adresse, et l'écran la montre avec son origine et un lien. Une sortie a la photo de sa fiche,
  un épisode celle de son flux, un programme d'ARTE celle de sa page, un livre sa couverture chez Open Library ou le portrait de l'auteur, un film une photo
  libre ou le portrait d'une personne du générique, avec son nom. Un film à l'affiche a l'image de sa bande-annonce, avec un bouton qui l'ouvre sur YouTube. Les
  affiches de cinéma n'y sont pas : elles demandent un accord. Sans image, un fond uni ; pour un livre, une couverture dessinée avec son titre.
  `tools/photos.py` fabrique `server/photos.json` ; les photos des films à l'affiche se demandent à Wikidata au fil des relectures.
- **De quoi ça parle** (`server/histoires.py`). Deux phrases au plus, reprises d'une source et jamais écrites par une IA : la fiche de la sortie, le flux du podcast,
  la page d'ARTE, Open Library pour un livre, Wikipédia pour un film ou un roman. « Pourquoi ? » montre le texte entier et sa source. Sans texte, la carte garde
  l'auteur, le genre et le lien ; pour un film, « Lire le résumé » mène à sa page. `tools/histoires.py` fabrique `server/histoires.json` ; ce qui
  manque se demande à Wikipédia quand la fiche va être montrée, puis se range dans `myia_histoires`.
- **Une fiche claire.** Avoir sa propre image et un texte compte pour un cinquième de la qualité d'une fiche (`offres.quality`), avec le prix, l'heure, le lieu et le lien.
- **Les premières cartes** (`server/depart.py`). À la première ouverture, dix pages de culture à noter, avec la carte et le geste de « Noter ». Le tirage
  change d'une personne à l'autre. Un film ou une série y est si sa fiche dit son genre (`reperes.of_film`). Les réponses restent dans le navigateur, qui les
  envoie avec chaque demande, comme les références d'« Affiner ». Elles n'entrent dans aucun résultat d'Opidia. On peut s'arrêter quand
  on veut, et en noter d'autres depuis les réglages de MyIA.
- **Choisir un éditeur à écouter.** Son flux est ouvert à toute application, ses épisodes sont gratuits et entiers, leur durée est écrite, et rien dans
  ses conditions n'interdit de les citer. Aujourd'hui : Collège de France, BnF, Cinémathèque française, LibriVox, ARTE Radio, Centre Pompidou, Muséum,
  Philharmonie de Paris, CNRS, Bpi et Paris Musées. Le son reste chez lui : MyIA donne le lien.
- **Une œuvre, plusieurs offres** (`server/oeuvres.py`, `server/offres.py`). Un film a une fiche, qu'il soit projeté deux cents fois ou en ligne chez ARTE. Chaque
  limite se vérifie sur chaque offre : refuser une heure ne retire que cette séance, un replay qui expire disparaît seul. « Déjà vu » porte sur
  l'œuvre : le film s'en va du cinéma et de la maison, le roman reste.
- **Ce qui n'est pas proposé de soi-même.** La politique, la religion, la santé, la sexualité et la violence (`oeuvres.tender`). Un livre ou un épisode qui en
  parle s'ouvre à qui cherche ce sujet ; tous sont alors classés de la même façon, sans tri selon leur thèse.
- **Ce que MyIA lit d'une personne.** Rien sans son accord. Quatre accords séparés, éteints au départ : ses notes de culture, ses ▲ sur des
  articles de culture, ses retours, l'ajout de ses goûts à des totaux communs. Jamais la politique, la société, la religion ni la santé.
- **Ce que MyIA n'écrit jamais.** Une note, un ▲, un commentaire. Rien ici ne change un résultat d'Opidia ni la Une.
- **Comment elle choisit.** Dans un grand catalogue, on tire d'abord au sort des fiches de chaque goût, puis d'autres au hasard (`server/rayons.py`). Le barème
  est en tête de `server/conseil.py`, avec sa version. Les limites (jour, durée, prix, âge, distance) écartent ; les goûts et les envies classent. Un goût
  que tout le catalogue partage ne compte pas : « littérature » ne dit rien d'un roman. Ni le nombre de séances, ni celui des exemplaires, ni un clic n'y
  entrent. Garder une idée ou ouvrir son lien n'est pas l'aimer ; « Plus comme ça » agit sur les idées suivantes. Deux façons de choisir, au choix de chacun : « Simple » (le barème seul) et « Renforcé » (douze règles de plus).
  Une raison n'est donnée que si, sans elle, l'idée n'aurait pas été là : le calcul est refait sans elle.
- **Ce que d'autres ont aimé** (`server/affinites.py`). Deux canaux, jamais additionnés, qui ne peuvent proposer que la troisième idée :
  - la musique, pour qui aime un artiste : « Souvent écoutés par les mêmes personnes : Miles Davis et Bill Evans ». Elle vient d'écoutes publiques,
    ListenBrainz (licence CC0). `server/musique.json` ne garde que des listes d'artistes, dans l'ordre : aucun nombre, rien sur un auditeur ;
  - les goûts réunis des membres qui l'ont accepté, à l'essai : ils sont calculés, ils ne changent aucune idée.
- **L'IA** (`server/myia_ia.py`) ne lit que des fiches publiques de sorties, avec un plafond de 1 dollar par mois réservé avant chaque envoi.
  Coupée, MyIA continue. Aucun goût, aucune demande ne sort des serveurs d'Opidia.
- **La séance vit dans le navigateur.** Il renvoie à chaque demande les gestes de la séance ; le serveur refait le calcul et n'en garde rien. Rien de
  personnel dans une adresse. Le journal d'une panne dit où, jamais avec quoi (`app._trace`).
- **Mesurer** : `python3 tools/myia_mesure.py` compare les façons de choisir sur le vrai agenda et 300 personnes inventées. Cela dit si une idée
  convenait et si les goûts sont servis, pas si quelqu'un en a été content. Pour cela, `myia_counts` garde des totaux par jour, sans compte.
  Pour la musique, `tools/musique.py --mesure` compare sur 1 709 vrais auditeurs, dont on cache une partie des favoris : à partir de trois artistes
  aimés, un autre de leurs favoris est dans les trois premiers proposés 58 fois sur 100, contre 47 en proposant les plus aimés de tous.

## Le suivi (portail admin)

L'adresse : `/admin.html` (sur ton Mac : http://localhost:8787/admin.html). On y entre avec la clé de l'équipe :

- sur ton Mac, elle est tirée au hasard au premier lancement et rangée dans `data/cle-admin.txt` ;
- en ligne, c'est la variable `OPIDIA_ADMIN` du serveur (24 caractères au moins, par exemple le résultat de
  `openssl rand -hex 32`). Sans elle, le portail est fermé. La changer déconnecte tout le monde.

On y voit : les comptes, ceux qui ont été actifs en 7 jours, les notes, les nationalités, les tranches d'âge, le sexe,
ce que les gens font, les sujets les plus notés, et les messages reçus depuis « Autre › Votre avis sur Opidia ».
On n'y voit ni la liste des comptes, ni les notes d'une personne, ni le nombre de visiteurs : le site promet de ne pas
mesurer son audience. Les messages sont gardés sans le compte de leur auteur (10 par jour et par compte au plus).

On y partage aussi des articles, le temps du pilote : coller des liens, « Lire ces articles », corriger une catégorie ou un titre manquant,
puis publier. Ils portent « Partagé par le fondateur d'Opidia », ne sont liés à aucun compte, et viennent des mêmes médias que les autres.
« Supprimer » enlève un article partagé ici, et seulement ceux-là. S'il a été commenté, il disparaît de partout sans que les commentaires soient
effacés ; partager de nouveau le même lien le remet.

## Pour un développeur

Python 3.9 ou plus, MongoDB, et du JavaScript sans bibliothèque ni étape de build. Une seule
dépendance : `pymongo` (`requirements.txt`). Sur une autre machine : `pip install -r
requirements.txt`, puis `MONGODB_URI=mongodb://… python3 run.py`.

| Fichier | Contenu |
|---|---|
| `server/app.py` | L'API : la liste des adresses (`ROUTES`), les réponses, les erreurs |
| `server/accounts.py` | Comptes, sessions, limites contre ceux qui devinent les codes. `PHASE` : l'étape du lancement |
| `server/passkey.py` | La clé d'accès (WebAuthn), contrôlée sans bibliothèque : le défi tiré, la clé publique lue, la signature vérifiée (ES256 et RS256) |
| `server/version.py` | Le numéro de version, le même sur les pages et à `/api/version`, et l'adresse du code publié |
| `server/source.py` | La page `/code.txt` : tout le code du serveur dans un seul texte, à donner à lire à une IA. Fabriquée à partir des fichiers ; un fichier ajouté dans `server/` doit être nommé dans `FILES`. Un commentaire « Manifeste : », « Piliers : », « Charte : » ou « Transparence : » y recopie mot pour mot la phrase que le code applique, ou n'applique pas encore ; un essai vérifie que la phrase est toujours dans la page nommée |
| `server/topics.py` | Sujets, notes, résultats, classement, points chauds, rubriques |
| `server/pile.py` | Les cartes à noter : les règles et leurs parts, le réglage de chacun (`GET` et `PUT /api/pile`), la pile (`/api/deck`) |
| `server/priorites.py`, `server/themes.json` | Les centres d'intérêt : quelles pages vont dans chaque thème, et dans quel ordre les thèmes se suivent. Les mots affichés sont dans `web/app/app.js` (`th-…`) |
| `server/clickstream.py`, `server/clickstream.json` | Les pages proches de celles qu'on a notées. Le fichier est fabriqué par `tools/pile_clickstream.py` |
| `server/posts.py` | Commentaires, articles, textes longs, ▲ et ▼, signalements, posts, profil |
| `server/une.py` | La Une : quels articles, et dans quel ordre |
| `server/themes.py` | De quels thèmes parle un article, et quand l'IA lit les titres |
| `server/titres.py` | Les titres de presse traduits en français et en anglais |
| `server/partage.py` | Un lien envoyé dans une messagerie (`/api/p/…`) : le titre, quelques mots et l'image, puis l'app s'ouvre sur la page |
| `server/communautes.py`, `web/communautes.html`, `web/app/communautes.js` | Les groupes : le serveur et sa page. `tools/communautes.py` : les signalements, pour l'équipe |
| `server/medias.py`, `server/medias.txt` | Les médias dont on peut partager un article, et ce qui distingue un article d'un accueil. La liste est fabriquée par `tools/medias.py` à partir d'un tableau `.xlsx` et de `tools/medias_ajouts.txt` |
| `server/standing.py` | Le solde, les voix données et reçues, le statut de chaque personne par catégorie. Les nombres des règles sont en haut du fichier |
| `server/myia.py`, `web/app/myia.js`, `web/app/myia.css` | MyIA : les accords, les adresses `/api/myia…`, ce qui est gardé ; et l'écran |
| `server/conseil.py` | Le calcul de MyIA : d'un catalogue et de quelques goûts à trois idées. Ni base, ni réseau, ni compte |
| `server/sorties.py`, `server/cinema.py`, `server/ecrans.py`, `server/livres.py`, `server/ecoute.py` | Ses cinq catalogues : l'agenda de Paris et la liste des sources, le cinéma, la maison, les livres, l'écoute |
| `server/oeuvres.py`, `server/offres.py`, `server/rayons.py` | Une œuvre et ses goûts ; ses offres et leurs limites ; le tirage dans un grand catalogue |
| `server/livres.json`, `server/films.json`, `server/ecoute.json`, `server/arte.json` | Fabriqués par `tools/bibliotheques.py` (et `tools/genres.py` pour ce que Wikidata dit des films), `tools/ecoute.py` et `tools/arte.py`. À refaire quand le lexique change : un test le vérifie |
| `server/photos.py`, `server/photos.json`, `tools/photos.py` | L'image d'une idée : son adresse, ce qu'elle montre, d'où elle vient |
| `server/histoires.py`, `server/histoires.json`, `tools/histoires.py` | De quoi parle un film ou un livre : deux phrases de Wikipédia, avec le lien |
| `server/depart.py` | Les premières cartes à noter de MyIA |
| `server/reperes.py`, `server/reperes.txt` | Le lexique des goûts : par quels mots, quels noms et quelles pages une sortie touche un goût. `tools/reperes.py` écrit les numéros Wikidata |
| `server/affinites.py`, `server/musique.json` | Les associations entre goûts : EASE et la ressemblance, réunis par leurs rangs, et le retrait |
| `tools/musique.py`, `tools/parquet.py` | Fabrique `server/musique.json` : le genre des artistes et leurs proches. Le second lit le format des fichiers de ListenBrainz |
| `server/myia_ia.py` | Ce que l'IA lit dans les fiches publiques, la preuve exigée, le budget |
| `tools/myia_mesure.py` | Compare les façons de choisir de MyIA |
| `server/fabrique.py` | La Fabrique : les cinq axes, les questions, les discussions, les propositions et leurs notes, les décisions et les coulisses |
| `server/admin.py` | Le suivi de l'équipe (`/admin.html`) : la clé, les totaux, les messages de « Votre avis sur Opidia » |
| `server/press.py`, `server/vignettes.py` | Titre et photo d'un article, lus chez le journal, sans jamais ouvrir une machine du réseau privé ; `vignettes.py` : toutes les façons dont un journal les annonce (`og:`, `twitter:`, `image_src`, JSON-LD) |
| `server/db.py` | Connexion MongoDB, index ; la liste des collections est en tête du fichier (`history` : le résultat de chaque jour, sans compte) |
| `server/towns.py` | La ville, à partir du code postal : `POST /api/towns`, lu chez l'IGN (`data.geopf.fr`, sans clé), gardé un mois dans `towns` |
| `server/wiki.py` | Wikipédia et Wikidata. Un sujet = un identifiant Wikidata, commun à toutes les langues |
| `server/categories.py` | La grande catégorie d'un sujet, d'après Wikidata (personnalité ou sujet, et laquelle), et les pages fermées (`closed`) |
| `server/roles.py` | Les 38 rôles des personnalités (acteur, chef d'État, footballeur…), les 54 rubriques des sujets (films, desserts, villes, clubs…), la liste rangée à la main (`BY_HAND`), les pages fermées à la main (`CLOSED_BY_HAND`) et les deux rubriques qui ferment une page (`CLOSED_RUBRICS` : religions, groupes de personnes) |
| `server/ia.py` | L'IA qui lit la fiche Wikipédia d'une page : un ou deux rôles pour une personnalité, une rubrique pour un sujet. On ne lui envoie que le titre, la description et le début de la page ; chaque réponse doit s'appuyer sur des mots de la fiche, et le programme vérifie qu'ils y sont. Sans clé ou sans réponse, la page garde sa grande catégorie et se note quand même |
| `server/local.py`, `server/aws.py` | Les deux façons de lancer l'API : sur un Mac, et sur Lambda |
| `server/seed.json` | Les pages proposées dans la pile, sans aucune note, de la plus lue à la moins lue. Fait par `tools/pile_topics.py` |
| `tools/pile_premiers.py` | Met les personnalités de `pile_premiers.txt`, puis les sujets de `pile_sujets.txt`, chacun mêlé à sa liste venue de X (`…_x.txt`), en tête de cette liste, puis répartit les footballeurs de `pile_foot.txt` dans la suite : `lire DOSSIER`, puis `ecrire DOSSIER`. À relancer après `pile_topics.py`, puis `roles_topics.py` |
| `tools/pile_clickstream.py` | Refait les liens entre pages à partir des fichiers mensuels de Wikimedia, à relancer quand le catalogue change |
| `tools/pile_pays.py` | Ajoute la liste d'un pays (`pile_pays_ma.txt` : le Maroc) : `lire DOSSIER`, puis `ecrire DOSSIER`, puis `tools/roles_topics.py`. Un autre pays : le même fichier, avec son code à deux lettres |
| `tools/pile_topics.py` | Refait cette liste, à relancer tous les quelques mois : `lire DOSSIER` (une vingtaine de minutes), puis `ecrire DOSSIER`. Trois listes relues à la main, à côté : `pile_ajouts.txt` (sujets du quotidien), `pile_exclus.txt` (pages qu'on ne propose pas, mais qu'on peut chercher et noter), `pile_rangement.txt` (catégories corrigées) |
| `tools/roles_topics.py` | Donne leurs rôles et leurs rubriques aux pages de `server/seed.json`, à relancer après `pile_topics.py` : `lire DOSSIER` (les faits de Wikidata, puis l'IA, une réponse gardée par page), puis `ecrire DOSSIER`. La clé de l'IA se lit dans `OPIDIA_AI_KEY` ou dans `data/cle-openai.txt`, jamais dans le code |
| `tools/seed_topics.py` | Refait les 106 sujets du simulateur, la « base » de cette liste |
| `web/index.html` | Le site et l'inscription, en un seul fichier. Les commentaires du fichier disent comment chaque partie marche |
| `web/fondateur.jpg` | La photo affichée à côté du nom du fondateur (accueil et « Architecture et preuves »). Elle n'est pas couverte par la licence du code |
| `web/manifeste.html`, `web/piliers.html`, `web/charte.html`, `web/transparence.html` | Les quatre textes fondateurs, quatre pages à part qui mènent l'une à l'autre : le manifeste, les sept piliers, la charte fondatrice, « Transparence et vérification » (le calcul à cinq notes, les fonctions du code à lire, les questions à poser à son IA, les sources). Leurs sources sont dans `textes/fondateurs/`. Ne pas corriger les pages à la main : `python3 tools/manifeste.py textes/fondateurs` les réinstalle toutes les quatre après les avoir contrôlées (rien de chargé d'ailleurs, un script qui ne fait qu'animer la page, aucun lien dans le vide, y compris d'une page à l'autre). « Transparence et vérification » nomme la version du code qu'elle a examinée et mène à son étiquette : à redemander quand la version change |
| `web/cgu.html`, `web/confidentialite.html` | Les conditions générales d'utilisation et la politique de confidentialité, en projet pour relecture. Leurs sources sont dans `textes/`. Ne pas corriger les pages à la main : modifier `textes/`, puis `python3 tools/conditions.py textes/Opidia_CGU.html textes/Opidia_Confidentialite.html` |
| `tools/manifeste_ppt.py`, `tools/manifeste_word.py` | Sortent le manifeste installé en fichiers modifiables, dans `manifeste-modifiable/` : PowerPoint (texte court, puis texte long), Word et texte brut. Des copies : les modifier ne change pas le site. Ils lisent la forme de la version du 20 décembre (20 passages) : sur le document d'aujourd'hui ils s'arrêtent sans rien écrire, à adapter |
| `web/preuves.html` | « Architecture et preuves » : où en est Opidia, pilier par pilier (la phrase de chaque pilier est celle de `piliers.html`, un essai le vérifie). Une page simple, en français, écrite à la main pour être lue par tous, IA comprises. À tenir à jour à chaque étape, avec la date sous le titre |
| `web/admin.html` | Le portail de suivi. Aucun lien n'y mène : on tape l'adresse. Sans la clé, il est vide |
| `web/app.html`, `web/app/` | La web app. `carte.js` : la carte des « Points chauds » (tailles, noms, portraits), commune à l'app et au simulateur du site. `fil.css` : les onglets de la Une et la carte d'un article, communs à l'app et à la page des groupes. `apercu.js` : les aperçus, MyIA tant qu'elle est fermée et une partie d'Autre (Sondages, Ma commune, Réglages), sans aucune donnée réelle |
| `web/app/installer.json`, `web/app/icone-*.png` | Opidia sur l'écran d'accueil : le nom, les icônes et l'écran d'ouverture que lit le téléphone. L'app le propose dans « Autre », dans les réglages et à la fin de l'accueil (`install`, dans `app.js`) : Android et Chrome ouvrent leur propre fenêtre, l'iPhone demande trois gestes que l'app montre. Une fois ajoutée, elle n'en parle plus. Rien ne marche hors connexion |
| `tools/sim_photos.py`, `tools/site_schemas.py` | Photos du simulateur, schémas des pages de pilier |
| `tools/ouvrir_pilote.py` | Le jour où le pilote ouvre : montre, puis efface sur confirmation, tout ce que la version de test a laissé. Les sujets restent, à zéro note |
| `tests/` | `python3 -m unittest discover tests` : une vraie base MongoDB, un faux Wikipédia |
| `archive/` | L'ancien prototype (SQLite), gardé pour mémoire. `livraisons/` : la version en ligne, le dernier zip remis et l'essai de mise à jour à refaire avant chaque livraison |

Points chauds : `GET /api/hot?kind=people|things&period=day|week|month` (`topics.hot`). La base
gagne un index, `ratings.at`, créé tout seul au démarrage (`ensure_indexes` dans `server/db.py`).
Chaque case porte `verdict`, la médiane des notes de la période : c'est elle qui donne la couleur.

Recherche dans les opinions : `GET /api/search?q=…` (`posts.search`) rend les personnes, les articles
de presse, les posts et les textes longs, 8 au plus par rayon. `&in=links`, `posts` ou `blogs` ne cherche
que dans la presse, les posts ou le blogue, et rend alors jusqu'à 30 réponses. Chaque rayon est lu en entier : c'est assez pour une version
de test. Avec beaucoup de textes, prévoir un index de recherche (Atlas Search, par exemple). En attendant,
une limite : 600 recherches par compte et par dix minutes (`MAX_SEARCHES`), puis 429 `search_busy`.

Deux protections de l'API (`server/app.py`) : un envoi doit se déclarer exactement en `application/json`
(le type avant le « ; », pas un texte qui contient le mot), et chaque réponse porte
`Strict-Transport-Security`, pour que le navigateur ne parle plus au site qu'en HTTPS.

Le journal des notes (`events`) ne garde que le sujet, la date et « une note de plus ou de moins » :
ni le compte, ni la note. Au premier démarrage, `topics.migrate` nettoie les anciennes lignes et retire
l'index `events.account` ; c'est noté dans `meta` (`journal`) pour ne le faire qu'une fois.

Les totaux se recalculent à partir de ce qui est en base, par `db.recount` : les notes d'un sujet
(`topics._refresh`), les ▲ et ▼ et le nombre de commentaires d'un article, d'un commentaire ou d'un texte
long (`posts._refresh_score`, `posts._recount`), la ligne d'une personne dans `standings`
(`standing.refresh`). Deux demandes au même instant ne se marchent pas dessus : chacune prend un numéro
de passage avant de compter (champ `turn` du document) et n'écrit que si personne n'en a pris un depuis.
Le décompte le plus récent est retenu.

Les ex æquo du classement sont départagés comme l'explique la page « Méthode de calcul » du site
(`topics.compare`) : on retire à chaque série une note égale à sa médiane, et on compare de nouveau.
Si l'une des deux séries s'épuise avant, le sujet le plus noté passe devant. La règle est écrite dans la méthode du site.

La version 2026.12.26 (faite le 23 décembre 2026 au soir) : l'en-tête
sur une ligne (le logo ne ramène plus au site), les réglages en cadres avec un « i », « Mes journaux », le tri
des cartes par pays et « en vie ou disparues », la photo d'un article qui n'est plus jamais celle de Wikipédia,
la nouvelle page d'un article, « En bref », l'accueil d'après l'inscription, le retrait de « Revoir mes notes »,
et sur le site le bouton « Voir les vraies statistiques ». Deux collections de plus (`interests`, `summaries`),
aucune variable de plus ; avec `OPIDIA_AI_KEY`, le texte des commentaires part aussi chez OpenAI quand
quelqu'un demande un résumé (jamais les pseudonymes) ; le catalogue de départ est en version 6 (un pays par
personnalité), il se complète tout seul au premier démarrage. C'est une mise à jour du pilote déjà ouvert : la
base ne se vide plus.

La version 2026.12.27 reprend tout ce que contient la 2026.12.26, et ajoute : le catalogue en version 16 (2 944 pages,
personnalités et sujets rangés), les pages fermées à la note, l'évolution des avis (collection `history`), le manifeste,
les conditions et la confidentialité à jour, et les résultats qui s'annoncent.

La version 2026.12.28 (24 décembre 2026) est celle de l'ouverture au public. Elle ajoute les quatre textes fondateurs
(`textes/fondateurs/`), les pionniers et la Fabrique (trois collections de plus : `fabrique`, `fabrique_notes`,
`fabrique_checks`), « Avis divisés » à la place du mot de la médiane, « Mes journaux » en liste à part, et le catalogue en
version 19 (3 386 pages, les pays en dernier dans les cartes). Aucune variable de plus.

La version 2026.12.29 (25 décembre 2026) change la façon de noter et la Une : les distances du geste, « Passer » gardé par
le navigateur, les filtres et l'ordre des cartes, les classements par rôle ou par rubrique avec un pays et un statut, la
Une rangée par `server/une.py`, le bouton « ⋯ » en haut à droite. Le catalogue est en version 23 (3 852 pages, avec une
première liste par pays, celle du Maroc). Aucune variable et aucune collection de plus ; un index de plus, `pushes.at`.

La version 2026.12.30 (27 décembre 2026) ajoute les centres d'intérêt, les pages proches, la liste des médias acceptés, les photos dans
« Points chauds », « Pas d'avis » à la place de « Aucun intérêt » et le choix du pseudonyme à l'inscription. Le catalogue est en version 28
(4 458 pages). Une collection de plus, `fits`, et un index de plus, `links.source`. Elle contient aussi la Une des communautés, fermée sans réglage.

La version 2027.01.09 change l'accueil du site (`web/index.html`) et rien d'autre : à droite du logo, derrière un trait fin, « THE OPINION MEDIA »,
qui reste en anglais dans les deux langues ; sous le logo, la signature « Votre avis compte. Même sans un mot. » ; en titre de la section du
simulateur, « Pour que l'humain garde le dernier mot, même sans en dire un. ». Le serveur ne change que de numéro.

La version 2027.01.10 (29 décembre 2026) revoit l'accueil du site et les textes de l'inscription : la devise « Des voix égales. Des esprits
libres. », un bloc « La Une de votre groupe » juste après la recherche (montré quand les communautés sont ouvertes), les cinq questions
réécrites, le simulateur placé avant les pionniers et ouvert sur La Une. Sur le site, la fiche d'un sujet ne montre plus de chiffres d'exemple :
elle mène à la même page dans l'app (`app.html#wiki/<langue>/<titre>`, une route de plus dans `web/app/app.js`). Le manifeste se lit en anglais
quand l'anglais est la langue choisie : la traduction est dans `textes/traductions/manifeste.en.txt`, posée par `tools/manifeste.py` ; le texte
français n'est pas touché. Le serveur ne change que de numéro.

La version 2027.01.11 (29 décembre 2026) change deux passages de l'accueil du site (`web/index.html`) : l'entrée « Deux ans » de « Notre histoire »,
et une introduction en tête de « Pourquoi maintenant ». Le serveur ne change que de numéro.

La version 2027.01.12 (29 décembre 2026) raccourcit l'entrée « 2021 » de « Notre histoire » (`web/index.html`) : deux phrases que l'entrée
« Deux ans » dit déjà sont retirées. Le serveur ne change que de numéro.

La version 2027.01.13 (29 décembre 2026) règle les tailles et les espaces du haut de l'accueil (`web/index.html`) : le logo un peu plus petit, la
phrase sous la devise en petit et sur une seule ligne sur un écran large, des espaces réguliers jusqu'à la recherche. Le serveur ne change que de numéro.

La version 2027.01.20 (30 décembre 2026) allège l'accueil du site (`web/index.html`) : le haut, les cinq questions, et le pied de page en quatre colonnes. « La Une de
votre groupe », le simulateur, la Fabrique, le pilote et « Qui peut voir votre note ? » ont chacun leur page. Dans les classements (`web/app/app.js`), chaque ligne notée
ferme elle-même son bandeau après une seconde (`rowRate`, `BAND`), et seule cette ligne change : la liste ne se recharge plus, elle est reclassée à sa prochaine ouverture.
« Ma note » n'est gardée que par l'écran ouvert, le serveur ne la rend pas. Si l'enregistrement échoue, la ligne dit « Pas enregistré ». Sur un téléphone, aucun champ
n'est écrit en moins de 16 pixels, et aucun écran ne dépasse en largeur : `tests/test_api.py` le vérifie dans les styles. Le serveur ne change que de numéro.

La version 2027.02.05 (2 janvier 2027) ajoute les opinions dans les groupes (`server/communautes.py`, `web/app/communautes.js`), met « Groupes » au milieu de la
barre du bas et « Chercher » derrière une loupe. Dans la base : deux collections, `groupes_sujets` et `groupes_avis`.

La version 2027.02.04 (2 janvier 2027) retourne chercher la photo d'un sujet qui n'en avait pas (`server/topics.py`, `_photo`). Dans la base : un champ `photo_at`
dans ces sujets, la date de la dernière recherche.

La version 2027.02.03 (2 janvier 2027) ajoute un lien par sujet et par article (`/api/p/…`, `server/partage.py`) : une messagerie y lit le titre, quelques mots et
l'image, puis l'app s'ouvre sur la page. En haut d'un sujet, « Enregistrer » et « Partager » sont deux icônes. Rien ne change dans la base.

La version 2027.02.02 (2 janvier 2027) ne montre « En bref » que sur les articles que le journal laisse lire (`server/press.py`, `read_text` ;
`server/bref.py`, `fill`), à la Une, dans « Pour vous » et dans les communautés. La lecture d'une page reconnaît aussi le texte rangé dans sa fiche ou à côté
de la balise `<article>`. Dans la base : un champ `tldr`, oui ou non, dans les articles. Ni collection, ni index, ni variable de plus.

La version 2027.02.01 (1er janvier 2027) permet d'ajouter Opidia à l'écran d'accueil (`web/app/installer.json`, et `canInstall` dans `web/app/app.js`). Ouverte
depuis cette icône, l'app occupe tout l'écran, et la page d'inscription commence par « Se connecter ». Après une heure sans servir, elle se recharge, sauf si un texte
est commencé. Le serveur ne change que de numéro.

La version 2027.01.31 (1er janvier 2027) ne change que les pages. Deux onglets changent de nom, dans l'app, dans les communautés et dans le simulateur du site :
« Infos » (l'ancien « La Une ») et « Opinions ». La Une reste la première liste d'« Infos ». Dans « Noter », la ligne des choix tient en entier sur un téléphone. L'accueil de
MyIA montre quatre œuvres du domaine public, prises sur Wikimedia Commons (`ART` dans `web/app/myia.js`) ; leur auteur et leur page sont dans le « i ».

La version 2027.01.30 (31 décembre 2026) dit de quoi parle chaque idée de MyIA (`server/histoires.py`, `server/histoires.json`, `tools/histoires.py`) : deux phrases au
plus, avec leur source. Un film à l'affiche a l'image de sa bande-annonce et un bouton qui l'ouvre (`cinema.trailers`). Les cinq entrées ont la même carte : l'image, le
titre, l'auteur, le genre, le texte. À goût égal, une fiche qui a son image et un texte passe devant (`offres.quality`). La base gagne une collection, `myia_histoires`,
qui ne parle d'aucun membre. Sur l'accueil (`web/index.html`), une page ouverte dans le navigateur d'une autre application propose de l'ouvrir dans Safari ou Chrome avant de
créer un compte.

La version 2027.01.29 (31 décembre 2026) met une image sur les idées de MyIA (`server/photos.py`, `server/photos.json`, `tools/photos.py`) : on garde son
adresse, jamais une copie, et le classement ne sait pas si une fiche en a une. À la première ouverture, dix cartes à noter (`server/depart.py`,
`POST /api/myia/cards`) disent d'où partir ; les réponses restent dans le navigateur et n'entrent dans aucun résultat. MyIA lit le genre d'un film dans sa fiche
(`reperes.of_film`). La base gagne une collection, `myia_photos`, qui ne parle d'aucun membre.

La version 2027.01.28 (31 décembre 2026) montre les titres de presse dans la langue de la personne (`server/titres.py`). Après un partage à la Une, l'IA
traduit en français et en anglais les titres des sept derniers jours qui ne le sont pas encore (`POST /api/links/themes`, qui répond `more` tant qu'il en
reste). Le mot « Traduit » montre le titre du journal quand on le touche. Une traduction qui change un nombre est jetée (`titres.check`). La Une, le partage
hors d'Opidia et les communautés gardent le titre du journal. La langue choisie est gardée dans le compte (`lang`) ; sans choix, l'app est en français.

La version 2027.01.27 (31 décembre 2026) enrichit « Pour vous ». Il peut suivre les articles qu'on ouvre, ou qu'on résume avec « En bref », si on dit oui à
une question posée une seule fois. Les trente
derniers restent dans le navigateur (`opened` dans `web/app/app.js`) et partent avec la demande (`POST /api/links/mine`) ; le serveur s'en sert et ne les
garde pas (`_reads` dans `server/pour_vous.py`). La politique et la santé n'y comptent pas.

Le calcul de « Pour vous » est refait (`server/pour_vous.py`, dont l'en-tête donne toutes les règles). Un ▲ perd la moitié de son poids en quatre jours,
un ▼ sur le même sujet le tempère, et il aide aussi les pages proches (`server/clickstream.py`). Un geste fait gagner quatre places au plus, jamais la
première place d'office, et ne change ni les parts des thèmes, ni les découvertes. Les découvertes changent de thème et de journal. Un journal occupe au
plus deux places sur dix qui se suivent. Un thème rare n'est plus caché derrière les 300 derniers partages. Chaque geste s'autorise à part
(`news_signals`), et une personne peut voir moins un journal (`news_less`), un sujet ou un article ; ces deux derniers restent dans le navigateur sept
jours (`lessGet` dans `web/app/app.js`). Deux index s'ajoutent à l'ouverture (`server/db.py`) ; aucune donnée ne change.

La version 2027.01.26 (31 décembre 2026) garde une seule règle pour montrer un résultat : 5 notes. Elle vaut pour une case des « Points chauds »
(`server/topics.py`, `hot`), pour un groupe du filtre (`breakdown`) et pour la courbe d'un sujet (`_remember`). La base ne change pas.

La version 2027.01.25 (31 décembre 2026) porte la liste des médias à 1 544 sites (`server/medias.txt`, `tools/medias.py`), reconnaît les liens courts
(`server/medias.py`, `CODE`) et laisse le fondateur supprimer les articles qu'il a partagés depuis `/admin.html`, même commentés (`server/posts.py`,
`delete_link`). La base ne change pas.

La version 2027.01.24 (31 décembre 2026) permet au fondateur, pendant le pilote, de partager des articles sans limite de nombre depuis `/admin.html`
(`server/standing.py`, `founder` ; `server/posts.py`, `share` et `by_founder`). C'est écrit sur chacun et dans les règles. Un champ `founder` de plus dans
`links` ; aucune collection, aucune variable.

La version 2027.01.23 (31 décembre 2026) ajoute une troisième partie, toute petite, au bas de l'accueil (`web/index.html`, `.proof`) : « Le droit de vérifier », le septième
pilier, en une phrase et trois liens (le code public, le calcul à refaire, les questions à poser à son IA). Le serveur ne change que de numéro.

La version 2027.01.22 (30 décembre 2026) réunit quatre choses.
- **MyIA** a quatre entrées : regarder (au cinéma, chez soi), lire, écouter, sortir à Paris (voir « MyIA »). Nouveaux fichiers : `server/oeuvres.py`, `offres.py`, `cinema.py`,
  `ecrans.py`, `rayons.py`, `livres.py`, et les catalogues `films.json`, `livres.json`, `arte.json`. Depuis un article, « Approfondir ce sujet » ouvre Lire sur ce sujet.
- **Points chauds** (`web/app/carte.js`, nouveau) : un portrait ou des initiales dans chaque case, un cadenas quand le résultat est masqué, aucun nom coupé. La règle de confidentialité ne change pas.
- **« Mes enregistrements »** (`server/suivis.py`) remplace « Mes suivis » : un signet sur les cartes à noter et les articles, les trois derniers dans son profil, la liste et ses filtres. Visible de
  soi seul, sans effet sur les notes. Le champ `saved` du compte ne change pas.
- **Partager un article** depuis le fil : le titre et le lien du journal, rien d'autre. « Copier le lien de la discussion » mène à l'article sur Opidia. Une confirmation avant de proposer à une communauté.

La version 2027.01.21 (30 décembre 2026) ouvre MyIA aux pionniers : sortir à Paris et écouter un livre (voir « MyIA » ; `server/myia.py`, `conseil.py`, `sorties.py`,
`ecoute.py`, `reperes.py`, `affinites.py`, `myia_ia.py`, `web/app/myia.js` et `myia.css`). Elle ne lit rien sans accord, n'écrit dans aucun résultat, et dit la raison de
chaque idée. La base gagne six collections `myia_…`, décrites en haut de `server/db.py` ; aucune autre ne change. L'accueil, les preuves, les conditions et la
confidentialité disent où elle en est. Dans Safari, les boutons perdent la marge de 2 pixels qui les décalait du texte (`web/app/app.css`).

La version 2027.01.19 (30 décembre 2026) raccourcit l'inscription (`web/index.html`) et rien d'autre : une ligne par phase, « Créer un compte », « Se connecter »
et le bouton de la clé sans défiler sur un téléphone courant. Deux « En savoir plus » ouvrent chacun une petite fenêtre (`<dialog class="mini-w">`) : les trois
phases en entier, et ce qu'est une clé d'accès. Les boutons du site disent « Rejoindre » (« Join »). La photo du fondateur, `web/fondateur.jpg`, est à côté de son
nom. Le serveur ne change que de numéro.

La version 2027.01.18 (30 décembre 2026) allège « Noter » et ouvre les catégories de la carte. Les réglages des cartes tiennent sur une ligne ; le pays, et
« en vie ou disparues », sont dans la fenêtre « Filtres ». « Suggestions » commence par les cartes des centres d'intérêt, puis continue avec les autres
(`server/pile.py`, `deck`). Les résultats nouveaux sont annoncés en bas de « Classement ». Dans « Points chauds », une flèche à côté du titre d'une
catégorie la montre seule, avec douze cases au plus (`GET /api/hot?group=…`, `server/topics.py`, `hot`), puis mène à son classement. Le bouton du site dit « Entrer ».

La version 2027.01.17 (29 décembre 2026) raccourcit les textes de l'app : une ligne courte, puis un « i » qui ouvre l'explication entière (`tip` et `note`,
dans `web/app/app.js` et `web/app/communautes.js`). La fenêtre se ferme par une croix ou en touchant à côté ; dans une fenêtre déjà ouverte, le texte se
déplie sous sa ligne. Dans « Points chauds », les listes sous la carte ont des lignes de même hauteur, l'avis toujours à droite. Le serveur ne change pas.

La version 2027.01.16 (29 décembre 2026) donne le même dessin à tous les fils de presse (`web/app/fil.css`) : trois onglets (La Une, Pour vous, Communautés),
« Proposer » dans l'en-tête, avec la destination écrite, et une seule carte d'article, dans l'app comme dans `communautes.html`. « En bref » s'ouvre sous
son article. Sur la Une, aucun article n'est mis en avant tant que rien n'est classé. Le nom de la liste ouvre les autres vues : « Points chauds », une
liste d'abord (la carte, à partir de six articles dont trois colorés), et « Derniers partages ». Les photos : toutes celles que le journal annonce sont
lues (`server/vignettes.py`), et une page sans photo est relue deux fois au plus. Le classement ne change pas. Aucune variable de plus. Dans la base : un
champ `looks` dans les articles.

La version 2027.01.15 (29 décembre 2026) fait trouver les thèmes d'un article par l'IA (`server/themes.py`) : d'après son titre et la rubrique de son
adresse après un partage, d'après son texte avec « En bref ». Ils complètent la page reliée et la rubrique du journal dans « Pour vous », et rangent la
carte « Points chauds » de la presse, huit thèmes au plus. La Une et les communautés ne les lisent pas. Le modèle par défaut devient `gpt-6-luna` :
`gpt-4.1` s'arrête le 14 janvier 2027. Aucune variable de plus. Dans la base : un champ `read` dans les articles, et un champ `themes` dans leurs résumés.

La version 2027.01.14 (29 décembre 2026) refait « Pour vous », le fil de presse que chacun règle pour soi, à côté de la Une (`server/pour_vous.py`).
Sans réglage, il montre les derniers articles partagés. Avec « Mes choix » : jusqu'à cinq thèmes dans l'ordre, la part de découvertes (0, 1, 2 ou 3 articles
sur dix), les catégories et les journaux, et une case, vide au départ, pour utiliser aussi ses sujets notés et ses ▲▼. Chaque article dit pourquoi il est
là. Les thèmes viennent de la page reliée ou de la rubrique écrite dans l'adresse du journal : aucun appel à une IA. La Une, son classement et les
communautés ne changent pas. Le logo est redessiné, et le même partout (`tools/logotype.py`). Aucune variable de plus. Dans la base : trois champs dans
les comptes qui s'en servent, `news_themes`, `news_discovery` et `news_signals`.

La version 2027.01.08 donne un pays à une personnalité ouverte par la recherche quand l'IA n'en donne pas : la nationalité de sa fiche Wikidata, si
c'est un pays d'aujourd'hui (`topics._land`, `server/wd_countries.json`). Sans pays, une telle page ne sortait que dans « Tous les pays ». Une page
ouverte plus tôt le reçoit quand quelqu'un la rouvre. Aucune variable de plus ; dans la base, un champ de plus sur ces pages, `lands`.

La version 2027.01.07 ajoute un plan du site (`web/sitemap.xml` : l'accueil, le manifeste, les piliers, la charte, « Transparence et vérification »
et « Architecture et preuves »), des consignes aux robots (`web/robots.txt` : tout le site leur est ouvert, sauf `/api/`) et le nom du site en données
structurées dans `web/index.html`. Rien ne change dans le serveur, sauf son numéro : aucune variable de plus, rien de neuf dans la base.

La version 2027.01.06 réunit les fils de la Une sur une seule ligne, dans l'en-tête : La Une, Pour vous, Communautés, Points chauds, Derniers arrivés
(`subnav` dans `web/app/app.js`, et la même ligne dans `web/app/communautes.js`). Sur un téléphone, cette ligne défile de côté, et glisser le doigt de côté sur
l'écran ouvre le fil voisin. « Communautés » mène droit à la Une de qui n'a qu'une communauté (`communautes.html#une`). Un titre long agrandit la grande carte
de la Une au lieu de sortir de la photo. Rien ne change dans le serveur, sauf son numéro : aucune variable de plus, rien de neuf dans la base.

La version 2027.01.05 resserre le deuxième rôle d'une personnalité : il n'est donné que si le public la connaît presque autant pour lui que
pour le premier (`server/ia.py`). « Dirigeants » réunit les personnes connues pour une entreprise. Le catalogue est en version 29 : les fiches
à deux rôles ont été relues, 734 deuxièmes rôles sont retirés, aucun premier rôle ne change. `roles.VERSION` passe à 4 : une page hors catalogue
est relue par l'IA à sa prochaine ouverture. Les liens entre pages (`server/clickstream.json`) sont recalculés. Aucune variable de plus, aucune
collection de plus.

La version 2027.01.04 met la Une en premier : c'est le premier onglet et l'écran d'arrivée, avec ses communautés et ses points chauds. Chaque
article montre sa catégorie, et la liste se filtre par catégorie. « Pour vous » réunit les journaux et les catégories qu'on a choisis soi-même.
« En bref » résume un article quand quelqu'un le demande (`server/bref.py`), à la Une comme dans une communauté. « Suivre » garde un sujet,
une personnalité ou un article pour y revenir (`server/suivis.py`). Aucune variable de plus. Dans la base : un champ `saved` et un champ
`news_sections` dans les comptes qui s'en servent, et les résumés d'articles dans `summaries`.

La version 2027.01.03 corrige l'affichage sur un petit téléphone : le menu « … », le lien vers les communautés et les cartes d'Opinion. Aucune variable de plus, rien de
neuf dans la base.

La version 2027.01.02 ouvre la Une des communautés à tout le monde, et la page Confidentialité dit ce qu'elle garde. Aucune variable de plus. Dans la
base, des collections de plus, `groupes…`.

La version 2027.01.01 ouvre la Une des communautés sur le serveur de test, et montre ses signalements à l'équipe dans `admin.html`. Aucune variable
de plus, rien de plus dans la base.

La version 2026.12.31 (27 décembre 2026) redemande la photo d'un article quand le journal ne répondait pas au moment du partage, et range derrière
un « i » qui a noté les pages d'un classement. La Une des communautés passe dans la même API et la même base qu'Opidia ; elle reste fermée sans
réglage. Aucune variable de plus, et rien de plus dans la base tant que les communautés sont fermées, sauf `silent` sur un article (le journal ne
répondait pas).

Les résultats qui s'annoncent (`topics.news`, `GET` et `PUT /api/news`). Une note donnée quand le sujet n'a pas encore
assez de notes porte la marque `wait`, dans `ratings`. Quand le résultat s'ouvre, l'écran « Noter » le dit à cette
personne, et à elle seule, sur une ligne au-dessus des cartes. La marque part quand la liste ou la page du sujet est
ouverte. La réponse ne dit jamais quelle note elle avait donnée. « Pas d'avis » n'attend rien. Si c'est la note de la
personne qui ouvre le résultat, la carte le lui dit tout de suite. Au premier démarrage, la marque est posée une fois
sur les notes déjà données (`topics._mark_waiting`).

Le pays d'une personnalité (`countries`, un ou deux codes, et `where`, les mots de sa page qui le prouvent)
est lu par l'IA en même temps que le rôle (`roles.VERSION` 2), et refusé si ses mots ne sont pas dans la
page ; `roles.COUNTRIES_BY_HAND` passe avant. Il sert à trier les cartes à noter (`server/pile.py`).
Quand ni l'un ni l'autre ne donnent de pays à une page ouverte par la recherche, elle prend la nationalité de sa fiche Wikidata (P27), si
c'est un pays d'aujourd'hui : `topics._land`, `countries.of_wikidata` et la table `server/wd_countries.json`, écrite par
`tools/pays_wikidata.py`. `lands` garde ce qui a été lu. Une page ouverte plus tôt la reçoit quand quelqu'un la rouvre. La liste de
départ n'est pas concernée : son pays est décidé avec le catalogue.

Le rangement par rôle (version 2026.12.25). Une personnalité a un ou deux rôles ; le premier donne sa grande
catégorie. Dans l'ordre : la liste à la main (`roles.BY_HAND`), une règle (un groupe de musique, d'après
Wikidata), puis l'IA (`server/ia.py`), sinon aucun rôle. Ce qui est un fait vient de Wikidata, jamais de l'IA :
est-ce une personne, et l'année de son décès (`died`). Une page, une note : elle peut paraître dans deux
classements (`GET /api/rank?group=…&role=…`), et le choix « en vie ou non » (`life=alive` ou `dead`) se fait
sur l'écran d'une catégorie de personnalités. Pour les sujets, `role` est une catégorie de la rubrique
(« Films », « Jeux »…). Un choix ne s'affiche que s'il compte au moins 3 pages notées (`roles.MIN_PAGES`).
La page d'un sujet dit « Pourquoi ici ? » : les mots de Wikipédia retenus, ou « rangée à la main ».

Les pages fermées : ni note ni commentaire, par respect des autres, et un message en dit la raison. On les trouve et on les lit, mais le serveur refuse la
note, le commentaire et l'article rattaché (`topics.opened`, erreur 403 `closed`), et elles ne sont dans aucun classement,
aucune carte, aucun fil. Le champ `closed` du sujet dit pourquoi : `foi` (religions, livres saints, divinités, prophètes,
papes, fêtes propres à une religion comme Pâques ou l'Aïd ; Noël et Mardi gras restent ouverts…), `groupe` (origine, religion, orientation sexuelle, genre, handicap), `royaute` (les familles régnantes de la
liste `_ROYAL_FAMILIES`, `server/categories.py`). Qui décide, dans l'ordre : la liste à la main
(`roles.CLOSED_BY_HAND`, où `None` rouvre une page fermée par erreur), Wikidata (`categories.closed`), puis l'IA quand
elle lit « religion » ou « communauté ». Les notes données avant la fermeture restent en base, sans être montrées ni
comptées. Quand la règle change, monter `categories.VERSION` : les pages déjà en base sont relues.

| Variable | Rôle |
|---|---|
| `OPIDIA_AI_KEY` | Facultatif. La clé de l'IA (OpenAI), pour ranger les nouvelles pages (personnalités et sujets) pour « En bref » et pour les thèmes des articles. Sans elle, rien n'est envoyé et le bouton « En bref » ne paraît pas : les pages du catalogue de départ sont déjà rangées (`server/seed.json`), les nouvelles gardent leur grande catégorie. Sur ce Mac : le fichier `data/cle-openai.txt` |
| `OPIDIA_MYIA` | Facultatif. `oui` ouvre MyIA à tout le monde, `non` la ferme. Sans réglage, elle répond aux pionniers |
| `OPIDIA_AI_MODEL` | Facultatif. Le modèle : `gpt-6-luna` sans réglage |
| `OPIDIA_AI_PER_DAY` | Facultatif. Le nombre de demandes à l'IA en un jour, au plus (pages, résumés, titres) : `2000` sans réglage. Au-delà, les nouvelles pages sont rangées sans elle jusqu'au lendemain |

Le pilote. Quatre variables :

| Variable | Rôle |
|---|---|
| `OPIDIA_PHASE` | `pilote` (par défaut) ou `test` |
| `OPIDIA_ORIGIN` | Le verrou de l'API en ligne (`server/aws.py`) : la valeur que CloudFront ajoute à chaque appel (en-tête `x-opidia-origin`). **Obligatoire au pilote** : sans elle, l'entrée AWS répond 503 `setup` à tout. Sur un Mac (`server/local.py`), elle ne sert pas |
| `OPIDIA_SITE` | L'adresse du site, par exemple `https://opidia.org`. Une clé d'accès est liée à ce nom : elle ne marche qu'à cette adresse (avec ou sans `www.`) |
| `OPIDIA_CODE` | L'adresse du code avec ses essais et son historique, par exemple `https://github.com/…`. Vide : les pages n'en parlent pas. Le code du serveur, lui, se lit toujours sur le site, à `/code.txt` |

- La clé d'accès : `POST /api/passkey/new` ou `/api/passkey/in` rend un défi (cinq minutes, un seul
  usage, collection `challenges`) ; le navigateur le fait signer par l'appareil ; `POST /api/account`
  ou `/api/session` reçoit la réponse dans `credential`. Le compte garde la clé publique (`key`),
  jamais rien de secret. Pas d'e-mail : une clé perdue, c'est un compte perdu, et la page le dit.
- Le mode lecteur : un compte sans nationalité, sexe ni année de naissance lit tout (niveau 1 dans
  `ROUTES`). Noter, écrire, pousser, signaler, donner sa voix demandent le niveau 2 et répondent 403
  `incomplete` ; la web app envoie alors aux trois questions, puis ramène à l'écran d'où l'on vient.
- Un résultat se montre à partir de 5 notes en mode pilote, 2 en version de test (`OPIDIA_MIN_NOTES`
  garde la main).
- Les comptes avec un code et les comptes avec une clé vivent dans la même collection : les deux index
  uniques (`code`, `key.id`) sont partiels. L'ancien index `code` est remplacé tout seul au démarrage.
- `GET /api/version`, sans compte : `{"version", "phase", "code"}`. Le numéro est dans
  `server/version.py` ; `tools/publier.py` refuse de fabriquer le zip si `web/index.html`,
  `web/preuves.html` ou `web/transparence.html` en affichent un autre. À chaque livraison : changer le numéro
  dans le serveur et dans les deux premières pages ; pour la troisième, dans `textes/fondateurs/transparence.html`
  (le numéro et les liens vers GitHub), puis `python3 tools/manifeste.py textes/fondateurs` ; et poser la même
  étiquette sur le code publié, avant de publier les pages.
- Les pages : un passage marqué `data-only="test"` ou `data-only="pilote"` ne s'affiche qu'à son
  étape ; `data-if="code"` seulement si `OPIDIA_CODE` est donnée. Dans la web app, une
  clé de texte « …_p » remplace la clé du même nom dès qu'on n'est plus en version de test.
- Le jour de l'ouverture : `python3 tools/ouvrir_pilote.py` (il montre), puis `--effacer` (il demande
  de taper le nom de la base), puis `OPIDIA_SITE` sur le serveur, où `OPIDIA_PHASE` ne doit pas valoir `test`.

Wikimedia n'accorde que 10 requêtes par minute aux outils qui ne s'identifient pas. La variable
`OPIDIA_CONTACT` (une adresse de site suffit) lève cette limite ; elle est prévue en ligne.
