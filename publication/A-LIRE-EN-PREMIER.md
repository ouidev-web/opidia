# Mettre en ligne Opidia : version 2026.12.25, celle qui ouvre le pilote

**Version 2026.12.25.** Elle remplace la version 2026.12.23, en ligne depuis le 23 décembre 2026 (version de test).

**Elle remplace aussi le zip 2026.12.24**, remis le 23 décembre et pas encore installé : ne pas l'installer, prendre celui-ci. Il contient tout ce que contenait le 2026.12.24, plus le rangement des personnalités par rôle (voir « Ce qu'il y a de nouveau »).

**Cette version ouvre le pilote dès qu'elle est installée.** Il n'y a plus de réglage à poser pour y être : sans la variable `OPIDIA_PHASE`, le serveur est au pilote. On entre avec une clé d'accès, le code à 6 chiffres ne sert plus.

Badr veut l'essayer seul avant d'annoncer l'ouverture (prévue le 25 décembre 2026). Donc : installer, lui dire que c'est fait, et ne rien annoncer.

| Dans ce zip | À quoi ça sert |
|---|---|
| `site/` | Les pages, à pousser dans le dépôt qu'Amplify publie |
| `opidia-api.zip` | L'API, à envoyer **tel quel** à Lambda (ne pas le décompresser) |
| `code/` | Le code complet, avec les tests et l'outil qui vide la base. C'est lui qui va sur GitHub |

## Ouvrir le pilote : quoi faire, dans l'ordre

**La base d'abord, le code ensuite.** Dans l'autre ordre, les comptes de test resteraient dans le pilote ; et dès qu'une personne a créé un compte avec sa clé d'accès, l'outil refuse de vider la base.

### Directement sur opidia.org

Décision de Badr, le 23 décembre 2026 : installer tout de suite sur opidia.org, sans passer par test.opidia.org. Il est le seul à essayer et rien n'est annoncé : un souci à ce stade ne gêne personne.

Personne n'a encore essayé une vraie clé d'accès sur un vrai téléphone (les essais imitent l'appareil). C'est Badr qui le fera, sur opidia.org, à l'étape 7.

Seul, Badr ne verra aucun résultat : au pilote, un résultat ne s'ouvre qu'à partir de 5 notes. S'il demande à en voir pendant son essai : poser `OPIDIA_MIN_NOTES=1` sur la Lambda, et **la retirer avant l'annonce**.

Pour mettre aussi test.opidia.org à jour (facultatif, quand vous voulez) : les mêmes étapes 2 à 5, avec `OPIDIA_SITE=https://test.opidia.org` sur la Lambda `opidia-api-test` et la base `opidia_test`.

### Sur opidia.org

1. **Une copie de la base** `opidia` (`mongodump`).
2. **Les variables de la Lambda `opidia-api`.** Ajouter `OPIDIA_SITE=https://opidia.org`. Si `OPIDIA_PHASE` existe, la supprimer. Facultatif : `OPIDIA_AI_KEY`, la clé de l'IA qui range les nouvelles pages (voir « L'IA qui range les personnalités ») ; sans elle, tout marche. Ne rien changer d'autre : `OPIDIA_ORIGIN` est déjà en place, et `OPIDIA_SECRET` ne doit jamais changer. Tant que le code n'est pas remplacé, le site reste la version de test.
3. **Vider la base des données de test**, depuis un ordinateur qui peut joindre Atlas : dans `code/`, `pip install -r requirements.txt`, puis `MONGODB_URI="…" OPIDIA_DB_NAME="opidia" python3 tools/ouvrir_pilote.py` (mêmes valeurs que sur la Lambda). Sans option, l'outil montre ce qu'il effacerait ; avec `--effacer`, il efface après avoir demandé de taper le nom de la base. Les sujets restent, à zéro note. Les messages reçus par « Votre avis sur Opidia » restent aussi.
4. **Lambda, le code**, tout de suite après : remplacer le code de la fonction par `opidia-api.zip`, envoyé tel quel. Le gestionnaire, la mémoire (512 Mo) et le délai (30 secondes) ne changent pas. Vérifier : `https://opidia.org/api/version` répond `"version": "2026.12.25"` et `"phase": "pilote"`. Au premier appel, les 1 404 sujets de départ reçoivent leurs rôles dans la base (quelques secondes, une seule fois).
   - S'il répond `"phase": "test"` : `OPIDIA_PHASE` vaut encore `test`, la supprimer.
   - S'il répond `{"error": "setup", …}` : `OPIDIA_ORIGIN` manque. Au pilote, l'API ne s'ouvre pas sans son verrou.
5. **Les pages** : pousser tout le contenu de `site/` dans le dépôt qu'Amplify publie, avec le dossier `app/`. Cinq fichiers changent depuis la version en ligne : `index.html`, `preuves.html`, `code.txt`, `app/app.js` et `app/app.css`. Rien à changer dans `customHttp.yml` : les en-têtes sont les mêmes que pour la version 2026.12.23 (la valeur de `Content-Security-Policy` est rappelée plus bas).
6. **GitHub** : remplacer le contenu du dépôt `ouidev-web/opidia` par le dossier `code/` de ce zip, **en gardant le fichier `LICENSE`** (il n'est pas dans `code/`), puis poser l'étiquette `2026.12.25`.
7. Faire les vérifications de la partie « Vérifier », puis prévenir Badr : il crée son compte avec son téléphone.

Entre l'étape 3 et l'étape 4, la version de test accepte encore une inscription par code. Si quelqu'un s'inscrit dans l'intervalle, relancer l'outil avant l'étape 4 : sans option, il montre ce qui reste.

**Dès l'étape 4, n'importe quel visiteur d'opidia.org peut créer un compte**, même si rien n'est annoncé.

### Ce qu'il y a de nouveau

- **Les personnalités sont rangées par rôle** (nouveau dans ce zip). Jusqu'ici, Wikidata donnait une grande catégorie (« Art et culture », « Politique »…), et tout y était mélangé. Maintenant, une personnalité a un ou deux rôles parmi 38 (acteur, chef d'État, footballeur, commentateur…). Les classements se resserrent par rôle, avec un choix « en vie ou non » ; les sujets se resserrent par catégorie (« Films », « Jeux »…). La page d'un sujet dit « Pourquoi ici ? ». Les 1 404 sujets de départ sont déjà rangés dans le paquet : rien à lancer, et rien à régler pour que cela marche.
- **Une IA lit les nouvelles pages, si on lui donne une clé** (`OPIDIA_AI_KEY`, facultatif). Détail plus bas, « L'IA qui range les personnalités ».
- **Les jeux ont leur catégorie** (« Jeux »), à part de « Applis et sites ».
- **Le pilote sans réglage.** `OPIDIA_PHASE` n'est plus nécessaire : sans elle, le serveur est au pilote. `OPIDIA_PHASE=test` rend la version de test, pour un serveur d'essai. Au pilote, deux variables sont obligatoires : `OPIDIA_ORIGIN` (déjà posée) et `OPIDIA_SITE` (à ajouter, étape 2). Un résultat s'ouvre à partir de 5 notes.
- **Les pages montrent le pilote tout de suite.** Avant, elles affichaient les textes de la version de test en attendant la réponse du serveur. Maintenant, elles affichent ceux du pilote, et ne passent aux textes de test que si le serveur dit `"phase": "test"`.
- **La limite par adresse ne se contourne plus** (première remarque du 23 décembre, voir ci-dessous).
- La base ne change pas de forme : les sujets reçoivent des champs en plus (`roles`, `why`, `role_by`, `human`, `died`, `quiet`), et la collection `meta` un compteur (`ia`). Les textes, le manifeste et les en-têtes ne changent pas.

### L'IA qui range les personnalités

- **Quand.** Quand une personne ouvre pour la première fois la page Wikipédia d'une personnalité qui n'est pas dans la liste de départ. Une fois par page : la réponse est gardée dans la base.
- **Ce qui part.** Le titre, la description et le début de la page Wikipédia (500 caractères), vers `api.openai.com`. Rien d'autre : ni compte, ni note, ni recherche, ni adresse. C'est la Lambda qui appelle, pas le navigateur : la `Content-Security-Policy` ne change pas.
- **Ce qui revient.** Un ou deux rôles, chacun avec les mots de la page qui le justifient. Le programme vérifie que ces mots sont bien dans la page ; sinon il refuse la réponse. Ce qui est un fait (est-ce une personne, l'année du décès) vient de Wikidata, jamais de l'IA.
- **Sans clé, ou si OpenAI ne répond pas en 5 secondes** : la page garde sa grande catégorie, elle se note quand même, et le serveur redemandera à la prochaine ouverture, une heure plus tard au plus tôt.
- **La clé.** À créer par vous sur le compte OpenAI d'Opidia, pour ce serveur seulement, avec un plafond de dépense, puis à poser dans les variables de la Lambda comme `OPIDIA_SECRET`. Elle ne doit jamais être dans le code ni sur GitHub. Ne pas reprendre une clé qui a circulé par messagerie.
- **Le coût.** Environ 0,6 centime de dollar par page lue avec `gpt-4.1`. Le serveur s'arrête à 2 000 pages par jour (`OPIDIA_AI_PER_DAY`), soit une douzaine de dollars au pire.
- **La Lambda doit pouvoir joindre `api.openai.com`**, comme elle joint déjà Wikipédia.

### Les deux remarques du 23 décembre

**1. La limite par adresse se contournait : corrigé.** La remarque était juste. `_visitor_ip` écartait de `X-Forwarded-For` l'adresse de la connexion, en la prenant pour celle de CloudFront. Or derrière CloudFront, `requestContext.http.sourceIp` est déjà l'adresse du visiteur : le code écartait donc la vraie, et gardait celle d'avant, que le visiteur écrit comme il veut. Maintenant (`server/aws.py`) : quand l'appel est passé par CloudFront (le verrou le prouve), l'adresse du visiteur est **la dernière** de `X-Forwarded-For`, toujours ; sans le verrou, c'est l'adresse de la connexion. Ce que le visiteur écrit devant ne compte plus. Un test rejoue l'essai fait en ligne : dix erreurs, chacune avec un `X-Forwarded-For` inventé, et la onzième est refusée. À refaire en ligne après l'installation : le résultat attendu est `{"error": "too_many", …}` à la onzième. La même correction protège la clé du portail de l'équipe et la limite de 30 comptes créés par heure et par adresse.

**2. L'âge décalé d'une tranche : c'est voulu.** Le compte ne garde que l'année de naissance (décision du fondateur, 21 décembre 2026). Sans le jour ni le mois, l'âge est celui que la personne atteint dans l'année : née en 2001, elle a « 25 ans » dès le 1er janvier 2026, donc la tranche « 25-34 ». Tout le monde change de tranche le 1er janvier. Le minimum de 18 ans se compte de la même façon. Rien n'est changé.

### Ce qui a été contrôlé

Sur un Mac, le 23 décembre 2026.

- **Le code** : ses 163 tests automatiques passent (`python3 -m unittest discover tests`, dans `code/`). Dix-sept sont nouveaux, sur le rangement par rôle : ce qui part vers l'IA et rien d'autre, la preuve refusée si ses mots ne sont pas dans la page, la panne et l'absence de clé qui ne bloquent rien, le plafond du jour, la liste à la main, les classements par rôle, « en vie ou non », les pages sans classement, et les 1 404 sujets de départ relus un par un.
- **Le rangement des 1 404 sujets de départ** : fait le 23 décembre 2026 avec `gpt-4.1` (820 personnalités lues), puis relu nom par nom. 23 pages corrigées à la main (`server/roles.py`, `BY_HAND`). Sur une liste de contrôle de 109 personnalités connues, le premier rôle est le bon 109 fois.
- **L'appel en ligne à l'IA** : essayé sur un Mac avec une vraie clé, sur une page hors de la liste (un astronaute : rangé avec les scientifiques, mots de sa page à l'appui). Un groupe de musique, un jeu vidéo et une page sans classement ont été ouverts aussi : rien n'est parti vers l'IA, comme prévu.
- **L'ouverture du pilote**, répétée de bout en bout : le code en ligne (2026.12.23) remplit une base de test ; `tools/ouvrir_pilote.py` la vide ; cette version prend la place, sans `OPIDIA_PHASE`, derrière le verrou, par l'entrée AWS ; deux clés d'accès (un téléphone, un ordinateur) créent un compte, lisent, notent, commentent, reviennent. 21 contrôles, tous bons.
- **Le paquet de l'API**, tel qu'il est dans ce zip : déballé, puis appelé comme le fera Lambda, avec son propre pymongo et rien d'autre. Sans réglage de l'étape, il dit « pilote », refuse les appels directs, crée un compte avec une clé d'accès et la contrôle. 18 contrôles, tous bons.
- **Un serveur gardé en version de test** (`OPIDIA_PHASE=test`) : une base remplie par le code en ligne, puis ouverte par cette version, qui relit tout et agit dessus. 21 contrôles, tous bons.
- **Les pages** : l'accueil, l'inscription et la page des preuves au pilote ; les classements par rôle, « en vie ou non » et « Pourquoi ici ? » dans la web app ; à la taille d'un téléphone et à celle d'un ordinateur.
- **Pas essayé** : votre compte AWS, la base en ligne, l'appel à OpenAI depuis la Lambda, et une vraie clé d'accès sur un vrai téléphone. Badr l'essaie lui-même sur opidia.org, avant toute annonce.

### Pour revenir en arrière

- **Tant qu'aucun compte n'a été créé au pilote** : remettre `OPIDIA_PHASE=test` sur la Lambda (cette version redevient la version de test), ou remettre l'ancien paquet et les anciennes pages. Pour retrouver les comptes de test, restaurer la copie de l'étape 1.
- **Dès qu'un compte existe au pilote** : ne plus restaurer la copie, elle effacerait ces comptes. Corriger en avant.

Ce retour n'a pas été essayé.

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
| `OPIDIA_ADMIN` | Au moins 24 caractères au hasard : la clé du portail de l'équipe, pour Badr seulement |
| `OPIDIA_CODE` | L'adresse du code publié : `https://github.com/ouidev-web/opidia` |
| `OPIDIA_PHASE` | Facultatif. Sans réglage : le pilote. `test` : la version de test, avec le code à 6 chiffres |
| `OPIDIA_MIN_NOTES` | Facultatif. Nombre de notes à partir duquel un résultat est publié. Sans réglage : `5` au pilote, `2` en version de test |
| `OPIDIA_AI_KEY` | Facultatif. La clé OpenAI de ce serveur, pour ranger par rôle les nouvelles pages de personnalités. Sans elle : rien n'est envoyé, tout marche |
| `OPIDIA_AI_MODEL` | Facultatif. Le modèle. Sans réglage : `gpt-4.1` |
| `OPIDIA_AI_PER_DAY` | Facultatif. Pages lues par l'IA en un jour, au plus. Sans réglage : `2000` |

### La base : MongoDB Atlas

La même base `opidia` depuis le 20 décembre 2026. Les collections, les index et les sujets de départ se créent tout seuls au premier appel.

**Conseillé avant d'annoncer l'ouverture : fermer la base aux adresses d'internet.** Si Atlas accepte toutes les adresses (`0.0.0.0/0`), seul le mot de passe protège la base, et elle garde la note de chaque compte. Deux moyens : donner une adresse fixe à la Lambda (un VPC et une passerelle NAT) et n'autoriser qu'elle dans Atlas ; ou relier le VPC à Atlas (appairage ou point d'accès privé, selon l'offre Atlas). À défaut : un mot de passe long, qui ne sert qu'à cette base et que seule la Lambda connaît.

Ne pas toucher au domaine, aux enregistrements MX et TXT ni aux serveurs DNS : les e-mails en @opidia.org en dépendent.

## Vérifier

Au pilote, un résultat ne s'ouvre qu'à partir de 5 notes : avec un ou deux comptes, la page d'un sujet dit qu'il en manque. C'est normal.

- [ ] En bas de l'accueil, « Version 2026.12.25 ». `https://opidia.org/api/version` annonce le même numéro avec `"phase": "pilote"`, et `https://opidia.org/code.txt` aussi, en haut.
- [ ] L'URL de fonction appelée directement répond `{"error": "origin", …}`.
- [ ] « S'inscrire », « Créer un compte », **sur un vrai téléphone** : la page propose une clé d'accès, pas de code à 6 chiffres. Le téléphone demande l'empreinte, le visage ou son code, et le compte est créé. Rien d'autre n'est demandé.
- [ ] Avec ce compte, tout se lit : Popularité, La une, Chercher, Opinion.
- [ ] Noter un sujet pour la première fois : la web app demande alors nationalité, sexe (« Femme » ou « Homme ») et année de naissance, puis la note est prise.
- [ ] Se déconnecter (« Autre »), puis revenir avec le même téléphone : c'est le même compte, avec sa note.
- [ ] Sur un ordinateur, créer un deuxième compte avec une clé d'accès.
- [ ] Sur opidia.org, les questions de l'accueil disent « Le pilote est ouvert » ; les conditions portent « Pilote » sous leur titre.
- [ ] Sur opidia.org, taper « Marie Curie » dans la recherche : la liste propose des pages de Wikipédia. En ouvrir une : la photo, la mention « chiffres tirés au hasard », et trois filtres (sexe, âge, pays).
- [ ] `https://opidia.org/manifeste.html`, `https://opidia.org/cgu.html`, `https://opidia.org/confidentialite.html` et `https://opidia.org/preuves.html` s'ouvrent.
- [ ] La web app a cinq onglets en bas (Popularité, La une, Chercher, Opinion, MyIA) et une icône « Autre » en haut. Au bas de « Autre » : « Un jour sur Opidia ».
- [ ] Chercher « Pont du Gard », l'ouvrir, le noter, écrire un commentaire.
- [ ] Chercher « Zinédine Zidane », l'ouvrir : sous son nom, « Football · Entraîneurs », et plus bas « Pourquoi ici ? ».
- [ ] Si `OPIDIA_AI_KEY` est posée : chercher une personnalité peu connue (un maire, un sportif régional), l'ouvrir : sous son nom, un rôle, et « Pourquoi ici ? » cite des mots de sa page Wikipédia. Sans la clé : la page s'ouvre et se note, sans rôle.
- [ ] Popularité, « Classement », ouvrir une catégorie de personnalités : le choix « En vie ou non » est là. Les boutons par rôle n'apparaissent que lorsqu'au moins deux rôles comptent 3 pages avec un résultat (au pilote, 5 notes par page) : au début, il n'y en a pas, c'est normal.
- [ ] La une : partager un article (le titre arrive quand on colle le lien).
- [ ] Opinion : écrire un post. Avec le deuxième compte, pousser ▲ et commenter.
- [ ] « Autre », « Votre avis sur Opidia » : envoyer un message. Puis `https://opidia.org/admin.html`, entrer la clé `OPIDIA_ADMIN` : la page dit « Pilote », les chiffres s'affichent, et le message est dans la liste.
- [ ] Refaire l'essai du 23 décembre : dix entrées ratées avec un `X-Forwarded-For` inventé à chaque fois. La onzième répond `{"error": "too_many", …}`.
- [ ] La console du navigateur ne montre pas d'erreur « Content Security Policy ».
- [ ] `curl -s -D - -o /dev/null https://opidia.org/ | grep -i strict` et `curl -s -D - -o /dev/null https://opidia.org/api/version | grep -i strict` montrent tous deux `strict-transport-security: max-age=31536000`.

## Ce qu'il faut savoir

- **Le pilote est ouvert à tous.** Une clé d'accès suffit pour créer un compte. Les comptes ne sont pas vérifiés, et chaque résultat le dit. La vérification d'identité vient ensuite, de mars à mai 2027 : elle n'est pas encore construite.
- **Une clé d'accès ne se devine pas.** Après 10 entrées ratées en 10 minutes, une adresse est bloquée ; les autres entrent toujours. Une adresse crée au plus 30 comptes par heure.
- **Des données personnelles sont enregistrées** : nationalité, sexe, année de naissance, commune si la personne la donne, et des avis qui peuvent être politiques. Le RGPD les protège plus fortement que les autres. Les conditions générales et la politique de confidentialité sont des projets, à faire relire par un juriste avant d'inviter au-delà d'un petit groupe.
- **Mentions légales** : les conditions donnent la société (NFGO SAS), le directeur de la publication et l'hébergeur. Restent à renseigner : une adresse électronique et un numéro de téléphone de contact (les conditions le disent), et le pays des serveurs (la politique de confidentialité le dit).
- **Le site montre des chiffres inventés sur de vraies personnes**, dans le simulateur et sur les pages de sujet ; la recherche ouvre n'importe quelle page de Wikipédia avec des chiffres tirés au hasard. Chaque page le dit (« À titre indicatif »). La web app, elle, ne montre que de vraies notes.
- **Titre et photo des articles** : la fonction Lambda ouvre la page du journal et lit les balises prévues pour les réseaux sociaux. La photo n'est pas copiée, elle reste chez le journal. Certains journaux refusent les robots : la personne écrit alors le titre, et l'article dit que ce titre vient d'elle, pas du journal.
- **Le manifeste, les conditions et la confidentialité** sont les textes du fondateur, mis en place par `tools/manifeste.py` et `tools/conditions.py` (dans `code/`, les sources des deux derniers dans `code/textes/`). Ne pas les corriger à la main dans `site/` : une nouvelle version se réinstalle avec ces outils.
- **Modération** : un signalement ne masque rien pour le moment ; les signalements sont gardés dans la collection `reports`. La règle viendra plus tard. Il n'y a pas encore d'écran pour modérer.
- **Copies de sécurité** : le plus petit cluster Atlas n'en fait pas. Prévoir un `mongodump` régulier dès que le pilote est ouvert.
