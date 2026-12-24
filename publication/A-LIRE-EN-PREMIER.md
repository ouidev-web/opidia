# Mettre à jour Opidia : version 2026.12.27

**Version 2026.12.27.** Elle remplace la version 2026.12.25, en ligne depuis le 23 décembre 2026. La version 2026.12.26, remise le 23 au soir, n'a pas été installée : **ne plus l'installer**, celle-ci contient tout ce qu'elle apportait.

**Le pilote est déjà ouvert : ne pas vider la base, ne pas lancer `tools/ouvrir_pilote.py`.** Les comptes, les notes et les commentaires restent. C'est une mise à jour simple : le code, les pages, GitHub.

Installer directement sur opidia.org. Rien n'est encore annoncé.

| Dans ce zip | À quoi ça sert |
|---|---|
| `site/` | Les pages, à pousser dans le dépôt qu'Amplify publie |
| `opidia-api.zip` | L'API, à envoyer **tel quel** à Lambda (ne pas le décompresser) |
| `code/` | Le code complet, avec les tests. C'est lui qui va sur GitHub |

## Quoi faire, dans l'ordre

1. **Une copie de la base** `opidia` (`mongodump`).
2. **Lambda, le code** : remplacer le code de la fonction `opidia-api` par `opidia-api.zip`, envoyé tel quel. Aucune variable à ajouter, à changer ou à retirer. Le gestionnaire, la mémoire (512 Mo) et le délai (30 secondes) ne changent pas. Vérifier : `https://opidia.org/api/version` répond `"version": "2026.12.27"` et `"phase": "pilote"`. Au premier appel, les sujets de départ passent de 1 404 à 2 944 dans la base (une seule fois ; moins d'une seconde sur un Mac, un peu plus vers Atlas).
3. **Les pages**, tout de suite après : pousser tout le contenu de `site/` dans le dépôt qu'Amplify publie, avec le dossier `app/`. Onze fichiers changent, aucun n'est nouveau : `index.html`, `app.html`, `admin.html`, `preuves.html`, `manifeste.html`, `cgu.html`, `confidentialite.html`, `code.txt`, `app/app.js`, `app/app.css` et `app/apercu.js`. Rien à changer dans `customHttp.yml`.
4. **GitHub** : remplacer le contenu du dépôt `ouidev-web/opidia` par le dossier `code/` de ce zip, **en gardant le fichier `LICENSE`** (il n'est pas dans `code/`), puis poser l'étiquette `2026.12.27`. Le fichier `SITE-HANDOFF.md` n'est plus dans `code/` : **le supprimer du dépôt** (c'est un carnet de travail interne). Remplacer veut dire effacer l'ancien contenu, puis copier le nouveau.
5. Faire les vérifications de la partie « Vérifier », puis prévenir l'équipe.

L'API avant les pages : les nouvelles pages appellent des adresses que l'ancienne API ne connaît pas.

Pour mettre aussi test.opidia.org à jour (facultatif, quand vous voulez) : les mêmes étapes, sur la Lambda `opidia-api-test`, avec `OPIDIA_SITE=https://test.opidia.org`.

### Ce qu'il y a de nouveau

- **Les résultats s'annoncent.** Une personne note une page qui n'a pas encore assez de notes : le jour où le résultat s'ouvre, l'écran « Noter » le lui dit. Si c'est sa note qui l'ouvre, la carte le dit tout de suite.
- **L'évolution des avis**, sur la page d'un sujet : un jour, une semaine, un mois, une année, avec l'article partagé ce jour-là.
- **Des pages fermées à la note** : religions, prophètes, papes, groupes de personnes, familles royales. On les lit, on ne les note pas et on ne les commente pas. Un message en dit la raison.
- **Le catalogue de départ** : 2 944 pages, personnalités et sujets rangés.
- **Un accueil après l'inscription** : merci, la clé d'accès en trois phrases, « Qu'est-ce qui vous intéresse dans le projet ? », puis « Et les autres, pourquoi sont-ils là ? ». Les comptes déjà créés le voient une fois. Les réponses sont gardées sans le compte ; leurs totaux sont dans le portail de l'équipe (`admin.html`).
- **L'en-tête sur une ligne**, et des **réglages** en cadres avec un « i » : « Mes journaux », les cartes par pays et « En vie / Disparues ». « Revoir mes notes » est retiré.
- **La une** : la photo d'un article est celle du journal, ou rien. La page d'un article est refaite, avec « En bref », le résumé des commentaires écrit par l'IA.
- **Le manifeste**, les sept piliers, les conditions et la confidentialité sont à jour, avec les trois phases du lancement. Sur le site : le simulateur suit l'app, et une page d'exemple a un bouton « Voir les vraies statistiques ».
- **La base** : trois collections de plus, créées toutes seules. `interests` (les réponses de l'accueil, sans le compte), `summaries` (les résumés) et `history` (le résultat d'un sujet jour après jour, sans aucun compte). Les notes reçoivent une marque, `wait`, tant que la personne n'a pas vu le résultat.

### Ce qui part chez OpenAI, si `OPIDIA_AI_KEY` est posée

La clé reste facultative : sans elle, tout marche, et le bouton « En bref » n'apparaît pas.

- **La page d'une personnalité ou d'un sujet** : quand quelqu'un ouvre pour la première fois une page hors de la liste de départ, le titre, la description et le début de sa page Wikipédia (500 caractères). L'IA la range et, pour une personne, donne son pays, avec les mots de la page qui le prouvent. Le programme refuse la réponse si ces mots n'y sont pas. Les sujets sont nouveaux : la version en ligne n'envoie que les personnalités.
- **« En bref »** : quand quelqu'un demande un résumé (à partir de 6 commentaires), le titre de la page et **le texte des commentaires, sans les pseudonymes**. Rien ne part tant que personne ne le demande. Le résumé est gardé tant que le fil ne change pas ; il est effacé si un de ses commentaires est supprimé.
- Jamais un compte, une note, une recherche ou une adresse. C'est la Lambda qui appelle, pas le navigateur : la `Content-Security-Policy` ne change pas. Elle doit pouvoir joindre `api.openai.com`.
- **La clé** se crée sur le compte OpenAI d'Opidia, pour ce serveur seulement, avec un plafond de dépense. Elle ne doit jamais être dans le code ni sur GitHub. Ne pas reprendre une clé qui a circulé par messagerie.
- **Le coût** : environ 0,6 centime de dollar par page lue avec `gpt-4.1`. Pages et résumés comptent dans le même plafond : 2 000 appels par jour (`OPIDIA_AI_PER_DAY`).

### Ce qui a été contrôlé

Sur un Mac, le 24 décembre 2026.

- **Le code** : ses 192 tests automatiques passent (`python3 -m unittest discover tests`, dans `code/`).
- **Cette mise à jour, répétée sur une base d'essai** : le code en ligne (2026.12.25) au pilote, derrière le verrou, avec six comptes à clé d'accès, des notes, des commentaires et un article ; puis cette version sur la même base. Les personnes restent connectées, reviennent avec la même clé et retrouvent leurs notes ; les nouveautés répondent. 25 contrôles, tous bons.
- **Le retour en arrière**, à la suite : la version 2026.12.25 reprend la base laissée par celle-ci. 7 contrôles, tous bons.
- **Le même passage en version de test** (`OPIDIA_PHASE=test`) : 21 contrôles, tous bons.
- **Le paquet de l'API**, tel qu'il est dans ce zip : déballé, puis appelé comme le fera Lambda, avec son propre pymongo et rien d'autre. 18 contrôles, tous bons.
- **Pas essayé** : votre compte AWS, la base en ligne, l'appel à OpenAI depuis la Lambda, une vraie clé d'accès sur un vrai téléphone, et la lecture des journaux depuis AWS (certains refusent les robots : l'article s'affiche alors sans photo).

### Pour revenir en arrière

Remettre le paquet et les pages de la version 2026.12.25. **Ne pas restaurer la copie de la base** : elle effacerait ce que les comptes ont fait depuis. Une chose à savoir : l'ancienne version ne connaît pas les pages fermées, elles se noteraient de nouveau.

## Rendre le code vérifiable

Le manifeste promet que chacun pourra vérifier ce que fait Opidia, même sans être informaticien. Le code est publié depuis le 23 décembre 2026 sur `https://github.com/ouidev-web/opidia` (public, licence AGPL v3), et la variable `OPIDIA_CODE` donne cette adresse au site.

**À chaque livraison** : remplacer le contenu du dépôt par le nouveau dossier `code/`, en gardant `LICENSE`, puis poser l'étiquette du nouveau numéro (il est écrit en haut de cette notice, et en bas du site). Le dossier `code/` ne contient ni secret, ni base, ni outil installé. Ne jamais y mettre de variable de la Lambda.

**Ce que chacun peut alors vérifier, sans être informaticien**

- En bas du site, le numéro de version. `opidia.org/api/version` annonce le même, avec le lien du code. Sur GitHub, l'étiquette du même numéro.
- `opidia.org/code.txt` montre le code du serveur, avec le même numéro en haut.
- Le bouton « Demandez à votre IA » ouvre une IA avec les questions déjà écrites : elle lit le code publié et dit s'il tient les promesses.
- La page `opidia.org/preuves.html`, « Vérifier vous-même » : des contrôles de quelques minutes, sans rien installer (compter les questions de l'inscription, voir le nombre de notes monter de 1, demander à un proche s'il voit vos notes, compter les cookies…).

## L'installation, telle qu'elle est

Cette partie sert de référence. Elle reprend ce que l'associé a décrit le 23 décembre 2026 : elle n'a pas été relue sur le compte AWS.

```
navigateur ──> CloudFront (opidia.org) ──> Amplify       les pages
                         └── /api/* ─────> Lambda opidia-api ──> MongoDB Atlas, base opidia

               CloudFront (test.opidia.org) : la même chose, avec la Lambda opidia-api-test et la base opidia_test
```

### Les pages : Amplify

- `site/` est poussé dans un dépôt git, et Amplify le publie tout seul. Il n'y a pas de bucket S3.
- Les en-têtes de sécurité sont dans le fichier `customHttp.yml` d'Amplify. Le fichier `site/_headers` de ce zip n'est pas envoyé : il liste les mêmes en-têtes, pour mémoire.
- Aucun cache à vider : notre CloudFront ne garde rien, et Amplify renouvelle le sien à chaque publication.
- Les adresses directes d'Amplify (`….amplifyapp.com`) servent encore les pages. L'API y est refusée, faute d'en-tête secret, et une clé d'accès n'y marcherait pas.

`Content-Security-Policy` doit être :

```
__CSP__
```

Avec elle : `Strict-Transport-Security: max-age=31536000` (sans « includeSubDomains » ni « preload »), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`.

### CloudFront

Écrit dans un modèle CloudFormation. Pour l'API, un comportement placé avant celui par défaut :

| Réglage | Valeur |
|---|---|
| Chemin | `/api/*` |
| Origine | l'URL de fonction de la Lambda, en HTTPS seulement |
| En-tête ajouté à l'origine | `x-opidia-origin`, la même valeur que la variable `OPIDIA_ORIGIN` |
| Méthodes | GET, HEAD, OPTIONS, PUT, POST, PATCH, DELETE |
| Cache | `CachingDisabled` |
| Requête vers l'origine | `AllViewerExceptHostHeader` (il transmet les cookies, celui du portail de l'équipe compris) |

Aucune fonction CloudFront sur `/api/*`. Une fonction existe sur les pages seulement : elle renvoie `www.opidia.org` vers `opidia.org`.

Pour changer la valeur du verrou : la mettre d'abord dans CloudFront, attendre que la distribution soit déployée, puis la mettre dans `OPIDIA_ORIGIN`. Dans l'autre ordre, l'API refuserait tout le temps que CloudFront se mette à jour.

### L'API : AWS Lambda

**Python 3.12** ou plus récent. Gestionnaire : `server.aws.handler`. Mémoire **512 Mo**, délai **30 secondes**. URL de fonction, type d'authentification `NONE` : le verrou de l'API est `OPIDIA_ORIGIN`. Conseillé : limiter la concurrence réservée, pour éviter une mauvaise surprise sur la facture.

| Variable | Valeur |
|---|---|
| `MONGODB_URI` | L'adresse de connexion Atlas |
| `OPIDIA_DB_NAME` | Facultatif. Le nom de la base : `opidia` sans réglage, `opidia_test` sur l'environnement de test |
| `OPIDIA_SECRET` | 64 caractères au hasard. **Ne plus jamais le changer** |
| `OPIDIA_SITE` | **Obligatoire au pilote.** L'adresse du site : `https://opidia.org`, ou `https://test.opidia.org` sur l'environnement de test. Une clé d'accès est liée à ce nom |
| `OPIDIA_ORIGIN` | **Obligatoire au pilote.** La même valeur que l'en-tête `x-opidia-origin` ajouté par CloudFront : l'API ne répond qu'à CloudFront |
| `OPIDIA_CONTACT` | `https://opidia.org` (demandé par Wikimedia pour reconnaître le service) |
| `OPIDIA_ADMIN` | Au moins 24 caractères au hasard : la clé du portail de l'équipe, à une seule personne |
| `OPIDIA_CODE` | L'adresse du code publié : `https://github.com/ouidev-web/opidia` |
| `OPIDIA_PHASE` | Facultatif. Sans réglage : le pilote. `test` : la version de test, avec le code à 6 chiffres |
| `OPIDIA_MIN_NOTES` | Facultatif. Nombre de notes à partir duquel un résultat est publié. Sans réglage : `5` au pilote, `2` en version de test |
| `OPIDIA_AI_KEY` | Facultatif. La clé OpenAI de ce serveur : rangement des nouvelles pages (personnalités et sujets), et « En bref ». Sans elle : rien n'est envoyé, tout marche |
| `OPIDIA_AI_MODEL` | Facultatif. Le modèle. Sans réglage : `gpt-4.1` |
| `OPIDIA_AI_PER_DAY` | Facultatif. Appels à l'IA en un jour, au plus (pages et résumés). Sans réglage : `2000` |

### La base : MongoDB Atlas

La même base `opidia` depuis le 20 décembre 2026. Les collections, les index et les sujets de départ se créent tout seuls au premier appel.

**Conseillé avant d'annoncer l'ouverture : fermer la base aux adresses d'internet.** Si Atlas accepte toutes les adresses (`0.0.0.0/0`), seul le mot de passe protège la base, et elle garde la note de chaque compte. Deux moyens : donner une adresse fixe à la Lambda (un VPC et une passerelle NAT) et n'autoriser qu'elle dans Atlas ; ou relier le VPC à Atlas (appairage ou point d'accès privé, selon l'offre Atlas). À défaut : un mot de passe long, qui ne sert qu'à cette base et que seule la Lambda connaît.

Ne pas toucher au domaine, aux enregistrements MX et TXT ni aux serveurs DNS : les e-mails en @opidia.org en dépendent.

## Vérifier

Au pilote, un résultat ne s'ouvre qu'à partir de 5 notes : avec un ou deux comptes, la page d'un sujet dit qu'il en manque. C'est normal. Pour en voir pendant un essai : `OPIDIA_MIN_NOTES=1` sur la Lambda, **à retirer avant l'annonce**.

- [ ] En bas de l'accueil, « Version 2026.12.27 ». `https://opidia.org/api/version` annonce le même numéro avec `"phase": "pilote"`, et `https://opidia.org/code.txt` aussi, en haut.
- [ ] L'URL de fonction appelée directement répond `{"error": "origin", …}`.
- [ ] Un compte déjà créé entre toujours avec sa clé d'accès, et retrouve ses notes.
- [ ] À sa première visite, l'accueil s'affiche : « Merci ! », la clé d'accès, la question, puis « Et les autres, pourquoi sont-ils là ? » (ou « vous êtes parmi les premiers », avant 5 réponses). Il ne revient pas ensuite.
- [ ] Sur un téléphone, l'en-tête tient sur une ligne. Toucher le « O » ramène à « Noter », pas au site. Toucher l'initiale ouvre « Autre ».
- [ ] « Autre », « Réglages » : un « i » par réglage. Choisir « Maroc » et « En vie » : dans « Noter », une ligne le rappelle et les cartes suivent.
- [ ] Chercher « Pape François » : la page s'ouvre, avec un message à la place de la note.
- [ ] Sur la page d'un sujet qui a un résultat : « L'évolution des avis », avec Jour, Semaine, Mois et Année.
- [ ] Noter une page qui n'a pas encore de résultat, puis la faire noter jusqu'à 5 : l'écran « Noter » de la première personne annonce que le résultat s'est ouvert.
- [ ] Le dépôt GitHub ne contient plus `SITE-HANDOFF.md`.
- [ ] La une : partager un article de France 24 ou du Guardian. Le titre arrive quand on colle le lien, et la photo est celle du journal. S'il n'y a pas de photo, l'article s'affiche en texte : le journal a refusé le robot.
- [ ] Si `OPIDIA_AI_KEY` est posée : sur un article qui a 6 commentaires, « En bref » donne un résumé. Sans la clé, le bouton n'est pas là.
- [ ] `https://opidia.org/admin.html`, avec la clé `OPIDIA_ADMIN` : le bloc « Ce qui les intéresse » est là.
- [ ] Sur l'accueil du site, ouvrir « La corrida » : le bouton vert « Voir les vraies statistiques », en haut à droite, mène à l'inscription.
- [ ] `https://opidia.org/manifeste.html`, `https://opidia.org/cgu.html`, `https://opidia.org/confidentialite.html` et `https://opidia.org/preuves.html` s'ouvrent.
- [ ] La console du navigateur ne montre pas d'erreur « Content Security Policy ».

## Ce qu'il faut savoir

- **Le pilote est ouvert à tous.** Une clé d'accès suffit pour créer un compte. Les comptes ne sont pas vérifiés, et chaque résultat le dit. La suite n'est pas encore construite : le téléphone (mars et avril 2027), puis la pièce d'identité (de mai à août 2027).
- **Une clé d'accès ne se devine pas.** Après 10 entrées ratées en 10 minutes, une adresse est bloquée ; les autres entrent toujours. Une adresse crée au plus 30 comptes par heure.
- **Des données personnelles sont enregistrées** : nationalité, sexe, année de naissance, commune si la personne la donne, et des avis qui peuvent être politiques. Le RGPD les protège plus fortement que les autres. Les conditions générales et la politique de confidentialité sont des projets, à faire relire par un juriste avant d'inviter au-delà d'un petit groupe.
- **Mentions légales** : les conditions donnent la société (NFGO SAS), le directeur de la publication et l'hébergeur. Restent à renseigner : une adresse électronique et un numéro de téléphone de contact (les conditions le disent), et le pays des serveurs (la politique de confidentialité le dit).
- **Le site montre des chiffres inventés sur de vraies personnes**, dans le simulateur et sur les pages de sujet ; la recherche ouvre n'importe quelle page de Wikipédia avec des chiffres tirés au hasard. Chaque page le dit (« À titre indicatif »). La web app, elle, ne montre que de vraies notes.
- **Titre et photo des articles** : la fonction Lambda ouvre la page du journal et lit les balises prévues pour les réseaux sociaux. La photo n'est pas copiée, elle reste chez le journal. Certains journaux refusent les robots : la personne écrit alors le titre, et l'article dit que ce titre vient d'elle, pas du journal.
- **Le manifeste, les conditions et la confidentialité** sont mis en place par `tools/manifeste.py` et `tools/conditions.py` (dans `code/`, les sources des deux derniers dans `code/textes/`). Ne pas les corriger à la main dans `site/` : une nouvelle version se réinstalle avec ces outils.
- **Modération** : un signalement ne masque rien pour le moment ; les signalements sont gardés dans la collection `reports`. La règle viendra plus tard. Il n'y a pas encore d'écran pour modérer.
- **Copies de sécurité** : le plus petit cluster Atlas n'en fait pas. Prévoir un `mongodump` régulier dès que le pilote est ouvert.
