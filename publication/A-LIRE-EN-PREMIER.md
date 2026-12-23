# Mettre en ligne Opidia : version 2026.12.23

**Version 2026.12.23.** Elle remplace la version 2026.12.22, en ligne depuis le 22 décembre 2026. Elle est faite pour ouvrir le pilote. Tant que la variable `OPIDIA_PHASE` n'est pas réglée, le site reste la version de test.

Deux moments :

1. **La mise à jour**, dès maintenant : le site reste la version de test. C'est la partie « Mise à jour ».
2. **L'ouverture du pilote**, le jour où Badr le dit (prévue le 25 décembre 2026) : la partie « Ouvrir le pilote ».

Le reste de la notice décrit la première installation et sert de référence.

| Dans ce zip | À quoi ça sert |
|---|---|
| `site/` | Les pages, à mettre sur S3 |
| `opidia-api.zip` | L'API, à envoyer **tel quel** à Lambda (ne pas le décompresser) |
| `code/` | Le code complet, avec les tests. À ne pas mettre sur S3. C'est lui qui va sur GitHub (voir « Rendre le code vérifiable ») |

## Mise à jour

### Quoi faire, dans l'ordre

Aucune variable à ajouter. Rien à transformer dans la base.

1. **Copie de la base** (conseillé) : un `mongodump`, avant de commencer.
2. **Lambda, le code** : remplacer le code de la fonction par `opidia-api.zip`, envoyé tel quel. Le gestionnaire, la mémoire (512 Mo), le délai (30 secondes) et les variables ne changent pas. Vérifier que `https://opidia.org/api/version` répond `"version": "2026.12.23"` et `"phase": "test"`.
3. **S3** : envoyer tout le contenu de `site/` à la racine du bucket, avec le dossier `app/`. Dix fichiers changent : `index.html`, `manifeste.html`, `preuves.html`, `cgu.html`, `confidentialite.html`, `admin.html`, `app/app.js`, `app/app.css`, `code.txt` et `_headers` (AWS ne lit pas ce dernier : les en-têtes viennent de CloudFront, étape 4). Aucun fichier nouveau, aucun à retirer.
4. **CloudFront, la connexion sécurisée** : dans la politique d'en-têtes de réponse du site (celle qui porte déjà `Content-Security-Policy`), activer `Strict-Transport-Security`, durée `31536000` secondes (un an), sans « includeSubDomains » ni « preload ». Le navigateur ne parle plus alors à opidia.org qu'en HTTPS. L'API envoie déjà cet en-tête elle-même ; ce réglage le donne aussi aux pages.
5. **CloudFront, le cache** : le vider (invalidation `/*`).
6. Faire les vérifications de la partie « Vérifier », plus bas.

**L'API d'abord, les pages ensuite**, à la suite. La nouvelle API répond à tout ce que les anciennes pages demandent.

### Ce qu'il y a de nouveau

- **Le verrou de l'API devient obligatoire au pilote.** Avec `OPIDIA_PHASE=pilote` et sans `OPIDIA_ORIGIN`, l'API ne répond à rien et dit quel réglage manque (`{"error": "setup", …}`, statut 503). En version de test, rien ne change. L'API ne lit plus l'en-tête `CloudFront-Viewer-Address`, qu'un visiteur pouvait écrire lui-même : l'adresse du visiteur est la dernière que CloudFront ajoute à `X-Forwarded-For`.
- **Les totaux restent justes quand deux personnes agissent au même instant** (deux notes sur le même sujet, deux ▲ sur le même article). Avant, un compte déjà dépassé pouvait s'écrire par-dessus le bon, jusqu'à la note suivante sur le même sujet. Maintenant, le compte le plus récent reste.
- **Les titres d'articles.** Quand le journal ne donne pas son titre, la personne l'écrit, et l'article le dit sous le titre : « Titre écrit par la personne qui partage, pas par le journal. » Quand le journal répond que la page n'existe pas (404 ou 410), l'article est refusé : on ne peut plus inventer une adresse chez un vrai journal pour lui prêter un titre.
- **Un compte supprimé** reprend ses ▲ et ses ▼ : le statut (Voice) des personnes qu'il avait poussées est recalculé tout de suite.
- **Trois protections de plus** : un envoi doit se déclarer exactement en `application/json` ; la recherche dans les opinions est limitée à 600 demandes par compte et par dix minutes ; l'API envoie `Strict-Transport-Security`.
- **Trois écrans retouchés** à la demande du fondateur, sans rien changer au serveur. **Chercher** a un choix de plus, « Wikipédia » : les sujets à noter seulement. Dans **Opinion › Posts**, chaque carte commence par son auteur, et le sujet dont il parle est à côté (dessous sur un téléphone). Sur la **page d'un sujet**, le résumé de Wikipédia tient en deux lignes avec « Voir plus » ; quand on a déjà noté, les résultats viennent tout de suite et la note se résume à une ligne en dessous.
- **Un filtre sur les résultats d'un sujet**, à la demande du fondateur. Sur la carte « Ce que les gens en pensent », un bouton « Tout le monde » ouvre une fenêtre : on y choisit un sexe, un âge, une nationalité, seuls ou combinés, et « Valider » met la carte à jour. Il remplace le tableau replié « Voir par sexe, âge et nationalité ». Le serveur change avec lui (`server/topics.py`) : la page d'un sujet reçoit en plus les croisements qu'on peut montrer (`cross`). Un groupe ou un croisement n'est donné que si aucune addition ni soustraction de ce qui est publié ne rend les notes de moins de 5 personnes ; un test le cherche par force brute. Rien de nouveau dans la base.
- **« Un jour sur Opidia »**, au bas de « Autre », dans la web app et dans le simulateur du site : deux idées du fondateur annoncées sans date, Débat différé et Affinité. On ne voit que leurs noms ; un clic sur un nom ouvre un dessin au trait et quelques phrases. Rien n'est construit.
- **Le manifeste** : la nouvelle version du fondateur (22 décembre au soir), installée telle quelle. La mise en page et le script sont les mêmes ; le texte change : une section « La souveraineté cognitive » dans chacune des trois lectures, la délégation de sa voix racontée avec ses règles, le financement. Un paragraphe reste retiré à la demande du fondateur (« Voilà pourquoi nous voulons que chacun puisse se prononcer avant de voir la répartition des avis. »). Une note du manifeste renvoie à des lignes du code (`server/standing.py`, `server/posts.py`) : l'outil d'installation y met les numéros du code de ce zip, et un test vérifie qu'ils sont justes.
- **Prêt depuis le 22 décembre, et pas encore en ligne** : le pilote annoncé du 25 décembre 2026 à fin février 2027 ; la page « Tous les sujets » du site retirée ; les conditions et la confidentialité avec les mentions de NFGO SAS. Le portail de l'équipe (`admin.html`), corrigé pour Safari et remis seul le 22, est dans ce zip.

### Ce qui se passe tout seul

Rien à transformer cette fois. Deux champs s'ajoutent d'eux-mêmes, au fil des notes et des partages : `turn` (le numéro de passage des comptages, sur les sujets, les articles, les commentaires, les textes longs et les lignes de `standings`) et `typed` (sur un nouvel article : son titre vient-il de la personne). Les articles partagés avant cette version n'ont pas cette marque.

### Ce qui a été contrôlé

Sur un Mac, le 22 décembre 2026.

- **Le code** : ses 144 tests automatiques passent (`python3 -m unittest discover tests`, dans `code/`).
- **Deux actions au même instant** : 1 000 rafales de 7 notes et de 6 ▲ ou ▼ envoyés ensemble. Avant la correction : 2 totaux de notes et 5 scores faux à la fin d'une rafale. Après : aucun.
- **L'ouverture du pilote**, répétée : la version de test, `tools/ouvrir_pilote.py`, puis le pilote derrière le verrou, par l'entrée AWS, avec deux clés d'accès. 19 contrôles, tous bons.
- **La mise à jour** : une base remplie par la version en ligne (2026.12.22), puis ouverte par cette version, qui relit tout et agit dessus (note changée, ▲ changé en ▼, commentaire, article partagé, compte supprimé) : 21 contrôles, tous bons. Même essai à partir d'une base de la version du 20 décembre : 116 contrôles, tous bons.
- **Les pages** : la web app en pilote (partager un article, la une, la recherche, un sujet, le filtre des résultats), le manifeste et la page des preuves, à la taille d'un téléphone et à celle d'un ordinateur.
- **Le paquet de l'API**, tel qu'il est dans ce zip : déballé, puis appelé comme le fera Lambda, avec son propre pymongo.
- **Pas essayé** : votre compte AWS, la base en ligne, et une vraie clé d'accès sur un vrai téléphone (les essais imitent l'appareil).

### Pour revenir en arrière

Remettre l'ancien paquet de l'API et les anciennes pages. La base n'a pas à être restaurée : l'ancienne version ne lit pas les deux champs nouveaux. Ce retour n'a pas été essayé.

## Rendre le code vérifiable

Le manifeste promet que chacun pourra vérifier ce que fait Opidia, même sans être informaticien. Pour cela, le code doit être publié, et le site doit dire quelle version tourne. À faire une fois, puis à chaque livraison.

**La première fois**

1. Sur GitHub, créer un dépôt **public** (par exemple `opidia/opidia`) et y mettre tout le contenu du dossier `code/` de ce zip. Il ne contient ni secret, ni base, ni outil installé : le fichier `.gitignore` écarte `data/`, `outils/` et `archive/` s'ils apparaissent un jour. Ne jamais y mettre de variable de la Lambda.
2. Licence : dans GitHub, « Add file », « Create new file », nommer le fichier `LICENSE`, puis « Choose a license template » et **GNU Affero General Public License v3.0** (conseillée : quiconque fait tourner une copie modifiée d'Opidia doit publier ses changements).
3. Poser une étiquette égale au numéro de version : « Releases », « Create a new release », étiquette `2026.12.23`.
4. Sur la Lambda, ajouter la variable `OPIDIA_CODE` avec l'adresse du dépôt (par exemple `https://github.com/opidia/opidia`). Le site et `opidia.org/api/version` donnent alors ce lien.

**À chaque livraison** : remplacer le contenu du dépôt par le nouveau dossier `code/`, puis poser l'étiquette du nouveau numéro (il est écrit en haut de cette notice, et en bas du site).

**Ce que chacun peut alors vérifier, sans être informaticien**

- En bas du site, le numéro de version. `opidia.org/api/version` annonce le même, avec le lien du code. Sur GitHub, l'étiquette du même numéro.
- `opidia.org/code.txt` montre le code du serveur, avec le même numéro en haut.
- Le bouton « Demandez à votre IA » ouvre une IA avec les questions déjà écrites : elle lit le code publié et dit s'il tient les promesses.
- La page `opidia.org/preuves.html`, « Vérifier vous-même » : des contrôles de quelques minutes, sans rien installer (compter les questions de l'inscription, voir le nombre de notes monter de 1, demander à un proche s'il voit vos notes, compter les cookies…).

## Ouvrir le pilote

Le jour où Badr le dit (prévu le 25 décembre 2026). Dans cet ordre :

1. **Une copie de la base** (`mongodump`), comme pour une mise à jour.
2. **Le verrou de l'API, d'abord.** Il marche aussi en version de test : on peut le poser dès la mise à jour. Tirer une valeur au hasard (`openssl rand -hex 32`). La mettre d'abord dans CloudFront, sur l'origine de l'API (« Origins » → l'URL de la fonction → « Add custom header »), comme en-tête `x-opidia-origin`. Attendre que la distribution soit déployée. Puis la mettre dans la variable `OPIDIA_ORIGIN` de la Lambda (dans l'autre ordre, l'API refuserait tout le temps que CloudFront se mette à jour). Vérifier : l'URL de la fonction appelée directement répond `{"error": "origin", …}`, et `https://opidia.org/api/version` répond toujours.
   **Ne pas suivre la notice du 22 décembre sur ce point** : elle conseillait de passer l'URL de la fonction en `AWS_IAM`, avec un contrôle d'accès d'origine. Chaque navigateur devrait alors signer ce qu'il envoie, et plus rien ne s'enverrait. L'URL de la fonction reste en `NONE`.
3. **Vider la base des données de test**, depuis un ordinateur qui peut joindre Atlas (son adresse autorisée dans « Network Access ») : dans `code/`, `pip install -r requirements.txt`, puis `MONGODB_URI="…" OPIDIA_DB_NAME="…" python3 tools/ouvrir_pilote.py` (mêmes valeurs que sur la Lambda). Sans option, l'outil montre ce qu'il effacerait ; avec `--effacer`, il efface après avoir demandé de taper le nom de la base. Les sujets restent, à zéro note.
4. **Sur la Lambda** : `OPIDIA_PHASE=pilote` et `OPIDIA_SITE=https://opidia.org` (une clé d'accès ne vaut que pour cette adresse). Vérifier : `https://opidia.org/api/version` répond `"phase": "pilote"`. S'il répond `{"error": "setup", …}`, c'est que `OPIDIA_ORIGIN` manque : au pilote, l'API ne s'ouvre pas sans son verrou.
5. Vider le cache CloudFront (`/*`). Badr crée son compte avec son téléphone et vérifie, avant d'annoncer l'ouverture.

**Conseillé avant l'ouverture : fermer la base aux adresses d'internet.** Aujourd'hui Atlas accepte toutes les adresses (`0.0.0.0/0`) : seul le mot de passe protège la base, et elle garde la note de chaque compte. Deux moyens : donner une adresse fixe à la Lambda (un VPC et une passerelle NAT) et n'autoriser qu'elle dans Atlas ; ou relier le VPC à Atlas (appairage ou point d'accès privé, selon l'offre Atlas). À défaut : un mot de passe long, qui ne sert qu'à cette base et que seule la Lambda connaît.

## Première installation (déjà faite)

En plus des pages, la web app de test demande **une base MongoDB** et **une fonction AWS Lambda**.

```
navigateur ──> CloudFront (opidia.org) ──> S3            les pages
                         └── /api/* ─────> Lambda ──> MongoDB Atlas
```

**Faire les étapes dans l'ordre.** Les pages passent en dernier : sans l'API, l'inscription affiche « Le serveur de test ne répond pas ».

### 1. La base : MongoDB Atlas

1. Créer un cluster sur MongoDB Atlas, hébergé chez AWS, dans la même région que la future fonction Lambda (par exemple Paris, `eu-west-3`). Le plus petit suffit pour les tests.
2. Créer un utilisateur de base, avec un long mot de passe, et le seul droit `readWrite` sur la base `opidia`.
3. Accès réseau : une fonction Lambda n'a pas d'adresse fixe. Le plus simple est d'autoriser `0.0.0.0/0`, et c'est alors le mot de passe qui protège la base. Avant l'ouverture du pilote, la fermer aux adresses d'internet (voir « Ouvrir le pilote »).
4. Copier l'adresse de connexion (`mongodb+srv://…`).

Les collections, les index et les sujets de départ se créent tout seuls au premier appel.

### 2. L'API : AWS Lambda

1. Créer une fonction : **Python 3.12** ou plus récent, x86_64 ou arm64.
2. Envoyer `opidia-api.zip` comme code.
3. Gestionnaire (« Handler ») : `server.aws.handler`
4. Configuration générale : mémoire **512 Mo**, délai **30 secondes**.
5. Variables d'environnement :

| Nom | Valeur |
|---|---|
| `MONGODB_URI` | L'adresse de connexion Atlas |
| `OPIDIA_SECRET` | 64 caractères au hasard, par exemple le résultat de `openssl rand -hex 32` |
| `OPIDIA_CONTACT` | `https://opidia.org` (demandé par Wikimedia pour reconnaître le service) |
| `OPIDIA_ADMIN` | Au moins 24 caractères au hasard : la clé du portail de l'équipe, pour Badr seulement |
| `OPIDIA_MIN_NOTES` | Facultatif. Nombre de notes à partir duquel un résultat est publié. Sans réglage : `2` dans la version de test, `5` au pilote |
| `OPIDIA_CODE` | Facultatif. L'adresse du code publié sur GitHub (voir « Rendre le code vérifiable ») |
| `OPIDIA_ORIGIN` | **Obligatoire au pilote**, facultatif en version de test. Une valeur au hasard, la même que l'en-tête `x-opidia-origin` ajouté par CloudFront : l'API ne répond plus qu'à CloudFront |

`OPIDIA_SECRET` sert à brouiller les codes. **Le garder en lieu sûr et ne plus jamais le changer** : sinon plus personne ne pourra se connecter.

6. Créer une **URL de fonction**, type d'authentification `NONE` (le verrou de l'API est `OPIDIA_ORIGIN`, voir plus haut).
7. Conseillé : limiter la concurrence réservée (10, par exemple), pour éviter une mauvaise surprise sur la facture.

Pour vérifier, ouvrir `https://…lambda-url….on.aws/api/me` : la réponse commence par `{"account": null`. Un message `Forbidden` veut dire que la fonction n'autorise pas les appels publics : sa politique doit permettre `lambda:InvokeFunctionUrl` et `lambda:InvokeFunction`.

### 3. Relier les deux : CloudFront

1. **Nouvelle origine** : le nom de domaine de l'URL de fonction (sans `https://` ni `/`), en HTTPS seulement.
2. **Nouveau comportement**, placé avant celui par défaut :

| Réglage | Valeur |
|---|---|
| Chemin | `/api/*` |
| Origine | la fonction Lambda |
| Protocole | rediriger HTTP vers HTTPS |
| Méthodes | GET, HEAD, OPTIONS, PUT, POST, PATCH, DELETE |
| Cache | `CachingDisabled` |
| Requête vers l'origine | `AllViewerExceptHostHeader` (il transmet les cookies, celui du portail de l'équipe compris) |

N'y attacher aucune fonction CloudFront : le site redirige aujourd'hui `/adresse` vers `/adresse/`, et l'API ne doit pas l'être.

3. **En-tête de sécurité**, dans la politique d'en-têtes du site : les recherches du site et de la web app (21 langues) interrogent Wikipédia depuis le navigateur, et les photos des articles viennent des journaux. `Content-Security-Policy` doit être :

```
__CSP__
```

Dans la même politique, activer `Strict-Transport-Security` (durée `31536000` secondes, sans « includeSubDomains » ni « preload »).

Vérifier que `https://opidia.org/api/me` répond la même chose qu'à l'étape 2.

### 4. Les pages : S3

1. Envoyer tout le contenu de `site/` à la racine du bucket, **avec le dossier `app/`**.
2. Vider le cache de CloudFront (invalidation `/*`).

Ne pas toucher au domaine, aux enregistrements MX et TXT ni aux serveurs DNS : les e-mails en @opidia.org en dépendent.

## Vérifier

Ces contrôles sont écrits pour la version de test. Au pilote, on entre avec la clé d'accès de son téléphone à la place du code, et un résultat s'ouvre à partir de 5 notes.

- [ ] En bas de l'accueil, « Version 2026.12.23 ». `https://opidia.org/api/version` annonce le même numéro, et `https://opidia.org/code.txt` aussi, en haut.
- [ ] Sur opidia.org, taper « Marie Curie » dans la recherche : la liste propose des pages de Wikipédia. En ouvrir une : la photo, la mention « chiffres tirés au hasard », et trois filtres (sexe, âge, pays).
- [ ] `https://opidia.org/manifeste.html` s'ouvre : en haut, trois durées de lecture (6, 15 et 45 minutes) ; « Comment vérifier nos promesses ? » mène au bon passage ; le logo ramène à l'accueil.
- [ ] `https://opidia.org/cgu.html` et `https://opidia.org/confidentialite.html` s'ouvrent, et se citent l'une l'autre. Sur l'accueil, les parties « Conditions d'utilisation » et « Confidentialité » (liens en bas de page) y mènent.
- [ ] `https://opidia.org/preuves.html` s'ouvre, avec « Vérifier vous-même, sans être informaticien ». Sur l'accueil, « Demandez à votre IA » ouvre une IA avec les questions écrites.
- [ ] « S'inscrire », « Créer un compte » : choisir un code, puis nationalité, sexe (« Femme » ou « Homme »), année de naissance, et un code postal facultatif (par exemple `69001` : « Lyon » est proposé).
- [ ] Sur la page d'un sujet dont le résultat est affiché, le bouton « Tout le monde » ouvre la fenêtre « Filtrer les notes » (un groupe de moins de 5 notes y est en pointillé).
- [ ] « Chercher » propose cinq choix : Opidia, Wikipédia, Presse, Posts, Blogue. Sur la page d'un sujet déjà noté, les résultats sont juste sous le résumé (deux lignes et « Voir plus »).
- [ ] La web app a cinq onglets en bas (Popularité, La une, Chercher, Opinion, MyIA) et une icône « Autre » en haut. Au bas de « Autre » : « Un jour sur Opidia », deux lignes fermées (Débat différé, Affinité) ; un clic sur une ligne ouvre son dessin et son explication. Un compte créé avant la mise à jour entre toujours, sans se reconnecter, et son âge reste juste.
- [ ] Popularité › Noter, sur un vrai téléphone : toucher un visage, la carte montre l'avis général, puis la suivante arrive. Dans « Autre », « Réglages », garder une seule catégorie : les cartes viennent toutes de là.
- [ ] Chercher « Pont du Gard », l'ouvrir, le noter, écrire un commentaire. Avec un deuxième compte, noter le même sujet : le résultat s'ouvre.
- [ ] Popularité › Points chauds : la carte se dessine (ou « Aucune note ici depuis 7 jours. »).
- [ ] La une : partager un article (le titre arrive quand on colle le lien). Avec le lien d'un journal qui refuse les robots (Le Monde, par exemple), le titre est demandé, et l'article affiche ensuite « Titre écrit par la personne qui partage, pas par le journal. ». Avec une adresse inventée chez un vrai site, le partage est refusé : « Le journal répond que cette page n'existe pas. »
- [ ] Opinion : écrire un post, écrire un texte dans Blogue. Avec un deuxième compte, pousser ▲ et commenter.
- [ ] Signaler un commentaire depuis trois comptes : il reste visible.
- [ ] « Autre », « Votre avis sur Opidia » : envoyer un message. Puis `https://opidia.org/admin.html`, entrer la clé `OPIDIA_ADMIN` : les chiffres s'affichent, et le message est dans la liste.
- [ ] Se déconnecter, puis revenir avec le même code.
- [ ] La console du navigateur ne montre pas d'erreur « Content Security Policy ».
- [ ] `curl -s -D - -o /dev/null https://opidia.org/ | grep -i strict` et `curl -s -D - -o /dev/null https://opidia.org/api/version | grep -i strict` montrent tous deux `strict-transport-security: max-age=31536000`.
- [ ] `https://opidia.org/manifeste.html` : chercher dans la page « avant de voir la répartition » ne trouve rien.

## Ce qu'il faut savoir

- **Tant que le pilote n'est pas ouvert, c'est une version de test.** Un code à 6 chiffres se devine. Après 10 erreurs en 10 minutes, une adresse est bloquée ; après 60 erreurs, tout le monde attend. N'y mettre aucune donnée sensible.
- **Des données personnelles sont enregistrées** : nationalité, sexe, année de naissance, commune si la personne la donne, et des avis qui peuvent être politiques. Le RGPD les protège plus fortement que les autres. Les conditions générales et la politique de confidentialité sont des projets, à faire relire par un juriste avant d'inviter au-delà d'un petit groupe.
- **Mentions légales** : les conditions donnent la société (NFGO SAS), le directeur de la publication et l'hébergeur. Restent à renseigner : une adresse électronique et un numéro de téléphone de contact (les conditions le disent), et le pays des serveurs (la politique de confidentialité le dit).
- **Le site montre des chiffres inventés sur de vraies personnes**, dans le simulateur et sur les pages de sujet ; la recherche ouvre n'importe quelle page de Wikipédia avec des chiffres tirés au hasard. Chaque page le dit (« À titre indicatif »). La web app, elle, ne montre que de vraies notes.
- **Titre et photo des articles** : la fonction Lambda ouvre la page du journal et lit les balises prévues pour les réseaux sociaux. La photo n'est pas copiée, elle reste chez le journal. Certains journaux refusent les robots : la personne écrit alors le titre, et l'article dit que ce titre vient d'elle, pas du journal.
- **Le manifeste, les conditions et la confidentialité** sont les textes du fondateur, mis en place par `tools/manifeste.py` et `tools/conditions.py` (dans `code/`, les sources des deux derniers dans `code/textes/`). Ne pas les corriger à la main dans `site/` : une nouvelle version se réinstalle avec ces outils.
- **Modération** : un signalement ne masque rien pour le moment ; les signalements sont gardés dans la collection `reports`. La règle viendra plus tard. Il n'y a pas encore d'écran pour modérer.
- **Copies de sécurité** : le plus petit cluster Atlas n'en fait pas. `mongodump` suffit pendant les tests.
