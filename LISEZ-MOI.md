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
   « Aucun intérêt » et « Passer » (passer n'enregistre rien : la carte reviendra). On peut
   aussi glisser la carte : à droite positif, à gauche négatif, vers le haut aucun intérêt.
   Après le choix, la carte montre votre visage, puis l'avis général des gens, et la
   suivante arrive toute seule au bout d'une seconde (toucher la carte pour aller plus
   vite). La bulle en haut à droite de la carte ouvre une fenêtre pour écrire un commentaire
   sans quitter la page ; touchée pendant que le résultat s'affiche, elle retient la carte
   le temps d'écrire. La flèche ↩ revient à la carte d'avant. Sur un téléphone, tout
   tient sur un écran. En haut, on choisit Personnalités ou Sujets (jamais mélangés), puis
   une catégorie.
   **Popularité › Classement** : rangé par catégorie, avec un seul tri. Glisser franchement
   une ligne pour la noter (un petit geste ne note rien).
   Les sujets qui n'ont pas encore assez de notes sont listés à part, sans rang.
   **Popularité › Points chauds** : une carte des sujets les plus notés sur 24 h, 7 jours ou
   30 jours, rangés par catégorie. Plus une case est grande, plus le sujet a reçu de notes ;
   sa couleur et son chiffre donnent la moyenne de ces notes, de −10 (rouge) à +10 (vert).
   Une case sans couleur n'a pas assez de notes : donner leur moyenne laisserait deviner la
   note de quelqu'un. Toucher une case ouvre le sujet.
4. Dans un sujet : noter, voir les résultats, commenter, ajouter un article de presse. Le
   résumé de Wikipédia tient en deux lignes ; « Voir plus » montre la suite. Tant qu'on n'a pas
   noté, la carte pour noter vient d'abord, les résultats juste après. Une fois la note donnée,
   les résultats viennent tout de suite, et il reste une ligne en dessous : « Vous avez noté ce
   sujet. », « Changer ma note », « Retirer ma note ». Les
   résultats commencent par une phrase simple (« 8 notes sur 9 sont positives. ») ; la
   médiane, le score pop et la moyenne sont rangés derrière « Voir le calcul ».
   Sous le titre de la carte, le bouton **Tout le monde** ouvre le filtre : on choisit un sexe,
   un âge, une nationalité, seuls ou combinés, et « Valider » met la carte à jour. Un trait sur
   chaque barre rappelle alors l'avis de tout le monde. Un groupe de moins de 5 notes n'est
   jamais montré, et on ne peut pas le retrouver par soustraction.
   **Pour voir un résultat, il faut au moins 2 notes sur le sujet** : en local, créez un
   deuxième compte de test (un autre code) et notez le même sujet.
5. **La une** : les articles de presse ; le plus poussé ▲ de la semaine passe en premier.
   **Chercher**, au milieu de la barre : un seul champ. « Opidia », le choix de départ, cherche
   partout : les sujets à noter (sur Wikipédia), puis les personnes, les articles de presse, les
   posts et les textes longs. On peut ne garder que **Wikipédia** (les sujets à noter, et rien
   d'autre), **Presse**, **Posts** ou **Blogue**.
   **Opinion** a deux onglets. **Posts** : les avis courts, écrits sur un sujet (1 000 caractères
   au plus). Chaque carte commence par son auteur ; le sujet dont il parle est à côté (dessous,
   sur un téléphone). **Blogue** : les textes longs, avec un titre (10 000 caractères au plus) ; on les
   écrit dans l'onglet, et on les commente sur leur page.
6. **Donner ma voix** : sur le profil de quelqu'un, ou dans le menu « ⋯ » d'un commentaire. Un
   message explique, puis on confirme ou on annule.
7. **MyIA** : un aperçu, avec des exemples de sorties (« Réserver » quand la sortie se
   réserve, « Proposer » à ses amis).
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
| Noter de −10 à +10 toute page Wikipédia, en 21 langues | IA personnelle et recommandations (aperçu seulement) |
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
  positives, on le dit au lieu d'afficher un seul mot ;
- personne ne voit la note de quelqu'un d'autre : le serveur ne la donne jamais, même à son
  auteur (il dit seulement s'il a noté) ;
- points chauds : la moyenne des notes d'une période n'est donnée que si la période compte au
  moins 2 notes (`OPIDIA_MIN_NOTES`) et si aucune soustraction entre deux chiffres publiés (le
  total du sujet, la semaine, les 24 heures, le mois) ne peut isoler une seule note (`_clear`
  dans `server/topics.py`). Sinon la case reste sans couleur, avec son nombre de notes. Limite
  acceptée pour le test : quelqu'un qui relève les chiffres jour après jour peut encore déduire
  une note quand elle sort de la période, comme avec le score du classement. À revoir avant le
  lancement public ;
- le classement ne donne plus les points gagnés dans la semaine (`delta`) : aucun écran ne les
  affichait, et avec une seule note nouvelle dans la semaine, ce chiffre était cette note ;
- « Passer » n'enregistre rien : seul le navigateur s'en souvient, le temps de la visite ;
- « Aucun intérêt » est un avis, mais pas une note : il est enregistré à part, affiché sous les
  résultats, et ne change ni l'avis général (la médiane), ni le score pop, ni la moyenne. Le
  sujet ne revient plus dans les cartes à noter ;
- les cartes à noter (`server/pile.py`) : chacun choisit ses catégories et une à trois règles. Sur 10 cartes, avec
  les trois : 6 parmi les pages les plus lues de Wikipédia, 3 à qui il manque quelques notes pour un premier
  résultat, 1 au hasard. L'ordre est tiré au hasard et ne dépend d'aucune donnée de la personne. Une règle qui n'a
  plus de cartes laisse la place aux autres : la pile ne s'arrête que quand tout est noté ;
- « Revoir mes notes » repasse les sujets déjà notés, ceux qu'on n'a pas revus depuis le plus longtemps d'abord. On
  garde sa note ou on la change ; l'ancienne n'est pas montrée ;
- personnalités et sujets ne sont jamais mélangés. Wikidata dit si une page parle d'une personne
  et donne son métier : les personnalités sont rangées par métier (sport, politique, musique…),
  les sujets par rubrique ;
- la une : les articles de la semaine, du plus poussé ▲ au moins poussé, puis les plus anciens ;
- une note n'est jamais montrée, même à son auteur : seulement « Noté » ;
- le résultat d'un groupe apparaît à partir de 5 notes, la moyenne d'un profil à partir de 20 ;
- un signalement est enregistré (une fois par personne), mais ne masque rien pour le moment : la règle est à
  définir (décision du fondateur, 22 décembre 2026) ;
- un texte long a son propre solde (1 par semaine et par catégorie, comme l'article de presse :
  2 pour un Voice, 5 pour un Big Voice). Il est entré dans `PROPOSITION-REGLES.md` le 19 décembre 2026
  (règle 4 et tableau des statuts) : une proposition, à discuter comme le reste.
  Pendant qu'on l'écrit, le brouillon reste dans le navigateur (`opidia-draft`), jusqu'à la
  publication. Son auteur peut le supprimer : s'il a été commenté, le texte disparaît mais ce
  que les autres ont écrit dessous reste lisible ;
- chaque semaine, 3 commentaires et 1 article par catégorie ; le compteur repart le lundi à
  0 h, heure universelle. 10 réponses par jour. Supprimer ce qu'on a écrit dans la semaine le
  rend au solde ;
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
  apparaît alors aussi sur la page du sujet et prend sa catégorie. Si le journal ne donne pas de
  photo, on montre l'image du sujet, toujours avec la mention « Image : Wikipédia » et un lien
  vers son auteur et sa licence. Pour un article déjà partagé sans sujet, la personne qui l'a
  partagé peut l'ajouter depuis la page de l'article, une seule fois.

## Mettre en ligne

`python3 tools/publier.py` écrit `publication/opidia-org.zip`, à envoyer tel quel. La marche à
suivre (MongoDB Atlas, Lambda, CloudFront, S3) est dans `publication/A-LIRE-EN-PREMIER.md`.

## Le suivi (portail admin)

L'adresse : `/admin.html` (sur ton Mac : http://localhost:8787/admin.html). On y entre avec la clé de l'équipe :

- sur ton Mac, elle est tirée au hasard au premier lancement et rangée dans `data/cle-admin.txt` ;
- en ligne, c'est la variable `OPIDIA_ADMIN` du serveur (24 caractères au moins, par exemple le résultat de
  `openssl rand -hex 32`). Sans elle, le portail est fermé. La changer déconnecte tout le monde.

On y voit : les comptes, ceux qui ont été actifs en 7 jours, les notes, les nationalités, les tranches d'âge, le sexe,
ce que les gens font, les sujets les plus notés, et les messages reçus depuis « Autre › Votre avis sur Opidia ».
On n'y voit ni la liste des comptes, ni les notes d'une personne, ni le nombre de visiteurs : le site promet de ne pas
mesurer son audience. Les messages sont gardés sans le compte de leur auteur (10 par jour et par compte au plus).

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
| `server/source.py` | La page `/code.txt` : tout le code du serveur dans un seul texte, à donner à lire à une IA. Fabriquée à partir des fichiers ; un fichier ajouté dans `server/` doit être nommé dans `FILES` |
| `server/topics.py` | Sujets, notes, résultats, classement, points chauds, rubriques |
| `server/pile.py` | Les cartes à noter : les règles et leurs parts, le réglage de chacun (`GET` et `PUT /api/pile`), la pile (`/api/deck`), « Revoir mes notes » (`GET /api/review`, `POST /api/topics/Q…/keep`) |
| `server/posts.py` | Commentaires, articles, textes longs, ▲ et ▼, signalements, posts, profil |
| `server/standing.py` | Le solde, les voix données et reçues, le statut de chaque personne par catégorie. Les nombres des règles sont en haut du fichier |
| `server/admin.py` | Le suivi de l'équipe (`/admin.html`) : la clé, les totaux, les messages de « Votre avis sur Opidia » |
| `server/press.py` | Titre et photo d'un article, lus chez le journal (`og:title`, `og:image`), sans jamais ouvrir une machine du réseau privé |
| `server/db.py` | Connexion MongoDB, index ; la liste des collections est en tête du fichier |
| `server/towns.py` | La ville, à partir du code postal : `POST /api/towns`, lu chez l'IGN (`data.geopf.fr`, sans clé), gardé un mois dans `towns` |
| `server/wiki.py` | Wikipédia et Wikidata. Un sujet = un identifiant Wikidata, commun à toutes les langues |
| `server/categories.py` | La grande catégorie d'un sujet, d'après Wikidata (personnalité ou sujet, et laquelle) |
| `server/roles.py` | Les 38 rôles des personnalités (acteur, chef d'État, footballeur…), la liste rangée à la main (`BY_HAND`), les pages qui se notent sans entrer dans un classement (`QUIET`) |
| `server/ia.py` | L'IA qui lit la fiche Wikipédia d'une personnalité pour lui donner un ou deux rôles. On ne lui envoie que le titre, la description et le début de la page ; chaque rôle doit s'appuyer sur des mots de la fiche, et le programme vérifie qu'ils y sont. Sans clé ou sans réponse, la page garde sa grande catégorie et se note quand même |
| `server/local.py`, `server/aws.py` | Les deux façons de lancer l'API : sur un Mac, et sur Lambda |
| `server/seed.json` | Les pages proposées dans la pile, sans aucune note, de la plus lue à la moins lue. Fait par `tools/pile_topics.py` |
| `tools/pile_topics.py` | Refait cette liste, à relancer tous les quelques mois : `lire DOSSIER` (une vingtaine de minutes), puis `ecrire DOSSIER`. Trois listes relues à la main, à côté : `pile_ajouts.txt` (sujets du quotidien), `pile_exclus.txt` (pages qu'on ne propose pas, mais qu'on peut chercher et noter), `pile_rangement.txt` (catégories corrigées) |
| `tools/roles_topics.py` | Donne leurs rôles aux pages de `server/seed.json`, à relancer après `pile_topics.py` : `lire DOSSIER` (les faits de Wikidata, puis l'IA, une réponse gardée par page), puis `ecrire DOSSIER`. La clé de l'IA se lit dans `OPIDIA_AI_KEY` ou dans `data/cle-openai.txt`, jamais dans le code |
| `tools/seed_topics.py` | Refait les 103 sujets du simulateur, la « base » de cette liste |
| `web/index.html` | Le site et l'inscription, en un seul fichier. Voir `SITE-HANDOFF.md` |
| `web/manifeste.html` | Le manifeste, une page à part (version du 22 décembre 2026 : trois lectures, 6, 15 et 45 minutes). Ne pas la corriger à la main : `python3 tools/manifeste.py <le document du fondateur>` la réinstalle après l'avoir contrôlée |
| `web/cgu.html`, `web/confidentialite.html` | Les conditions générales d'utilisation et la politique de confidentialité du fondateur, en projet pour relecture. Leurs sources sont dans `textes/` (corrigées à sa demande le 22 décembre 2026). Ne pas corriger les pages à la main : modifier `textes/`, puis `python3 tools/conditions.py textes/Opidia_CGU.html textes/Opidia_Confidentialite.html` |
| `tools/manifeste_ppt.py`, `tools/manifeste_word.py` | Sortent le manifeste installé en fichiers modifiables, dans `manifeste-modifiable/` : PowerPoint (texte court, puis texte long), Word et texte brut. Des copies : les modifier ne change pas le site. Ils lisent la forme de la version du 20 décembre (20 passages) : à adapter pour les trois lectures |
| `web/preuves.html` | « Architecture et preuves » : où en est Opidia, engagement par engagement. Une page simple, en français, écrite à la main pour être lue par tous, IA comprises. À tenir à jour à chaque étape, avec la date sous le titre |
| `web/admin.html` | Le portail de suivi. Aucun lien n'y mène : on tape l'adresse. Sans la clé, il est vide |
| `web/app.html`, `web/app/` | La web app. `apercu.js` : les aperçus, MyIA et une partie d'Autre (Sondages, Ma commune, Réglages), sans aucune donnée réelle |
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
Le compte le plus récent reste.

Les ex æquo du classement sont départagés comme l'explique la page « Méthode de calcul » du site
(`topics.compare`) : on retire à chaque série une note égale à sa médiane, et on compare de nouveau.
Le manifeste du 22 décembre 2026 résume cette règle autrement (les parts d'avis au-dessus et au-dessous
de la mention) et renvoie à la méthode : les deux façons de faire ne donnent pas toujours le même ordre
entre deux sujets qui n'ont pas le même nombre de notes. C'est au fondateur de dire laquelle garder.

Le rangement par rôle (version 2026.12.25). Une personnalité a un ou deux rôles ; le premier donne sa grande
catégorie. Dans l'ordre : la liste à la main (`roles.BY_HAND`), une règle (un groupe de musique, d'après
Wikidata), puis l'IA (`server/ia.py`), sinon aucun rôle. Ce qui est un fait vient de Wikidata, jamais de l'IA :
est-ce une personne, et l'année de son décès (`died`). Une page, une note : elle peut paraître dans deux
classements (`GET /api/rank?group=…&role=…`), et le choix « en vie ou non » (`life=alive` ou `dead`) se fait
sur l'écran d'une catégorie de personnalités. Pour les sujets, `role` est une catégorie de la rubrique
(« Films », « Jeux »…). Un choix ne s'affiche que s'il compte au moins 3 pages notées (`roles.MIN_PAGES`).
La page d'un sujet dit « Pourquoi ici ? » : les mots de Wikipédia retenus, ou « rangée à la main ».
Les pages de `roles.QUIET` (fondateurs de religions, noms de Dieu) se notent et se cherchent, mais
n'entrent ni dans les classements, ni dans les points chauds, ni dans la pile.

| Variable | Rôle |
|---|---|
| `OPIDIA_AI_KEY` | Facultatif. La clé de l'IA (OpenAI). Sans elle, rien n'est envoyé : les pages du catalogue de départ sont déjà rangées (`server/seed.json`), les nouvelles gardent leur grande catégorie. Sur ce Mac : le fichier `data/cle-openai.txt` |
| `OPIDIA_AI_MODEL` | Facultatif. Le modèle : `gpt-4.1` sans réglage |
| `OPIDIA_AI_PER_DAY` | Facultatif. Le nombre de pages que l'IA lit en un jour, au plus : `2000` sans réglage. Au-delà, les nouvelles pages sont rangées sans elle jusqu'au lendemain |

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
  `server/version.py` ; `tools/publier.py` refuse de fabriquer le zip si `web/index.html` ou
  `web/preuves.html` en affichent un autre. À chaque livraison : changer le numéro aux trois endroits,
  et poser la même étiquette sur le code publié.
- Les pages : un passage marqué `data-only="test"` ou `data-only="pilote"` ne s'affiche qu'à son
  étape ; `data-if="code"` seulement si `OPIDIA_CODE` est donnée. Dans la web app, une
  clé de texte « …_p » remplace la clé du même nom dès qu'on n'est plus en version de test.
- Le jour de l'ouverture : `python3 tools/ouvrir_pilote.py` (il montre), puis `--effacer` (il demande
  de taper le nom de la base), puis `OPIDIA_SITE` sur le serveur, où `OPIDIA_PHASE` ne doit pas valoir `test`.

Wikimedia n'accorde que 10 requêtes par minute aux outils qui ne s'identifient pas. La variable
`OPIDIA_CONTACT` (une adresse de site suffit) lève cette limite ; elle est prévue en ligne.
