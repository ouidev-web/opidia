/* Opidia, version de test : noter les pages Wikipédia, commenter, partager des articles, écrire des textes longs, ▲ et ▼.
   L'inscription est sur le site (index.html#sign-up). L'API est décrite dans server/app.py.

   Cinq onglets, comme dans le simulateur du site : Popularité (noter, classement, points chauds),
   Infos (les articles de presse : la Une, poussée ▲ par les lecteurs, et « Pour vous »), Chercher au milieu (partout par défaut, ou seulement la presse, les posts ou le blogue),
   Opinions (les posts, un avis court sur un sujet ; le blogue, les textes longs jusqu'à 10 000 caractères) et MyIA.
   En haut, l'icône « … » ouvre « Autre » : le profil, les sondages (polls), les décisions de la commune (town), les réglages (settings), la langue,
   puis « Un jour sur Opidia » : deux idées annoncées sans date (Débat différé, Affinité). On voit leurs noms ; un clic ouvre le dessin et l'explication.
   Écrans (adresse après #) : rate, rank, rank/CATÉGORIE, hot, topic/Q90, news, link/ID, search, feed, blog, blog/ID, reco, more, polls, town, settings, feedback (« Votre avis sur Opidia »), me, u/PSEUDO
   « reco », « polls » et « town » ne sont qu'un aperçu (apercu.js). « settings » a deux vrais réglages, les cartes à noter
   (server/pile.py) et « Mes journaux » (server/posts.py) ; le reste de l'écran est un aperçu.
   Depuis le 23 décembre 2026 : l'en-tête tient sur une ligne (le « O », les écrans de l'onglet, le bouton « ⋯ » qui ouvre « Autre ») et
   le logo ne ramène plus au site ; le réglage des cartes n'est plus que dans « Réglages » ; « Revoir mes notes » est retiré ; un accueil après
   l'inscription (welcome) ; « En bref », le résumé des commentaires par l'IA (tldr). */
(function () {
  'use strict';

  /* ------------------------------------------------------------ les textes : [français, anglais] */
  var STR = {
    test: ['Version de test', 'Test version'], test_p: ['Pilote', 'Pilot'], test_s: ['Test', 'Test'], test_s_p: ['Pilote', 'Pilot'],
    /* Le pilote. Une clé « …_p » remplace la clé du même nom dès que le serveur n'est plus en version de test (voir t). Tant que les comptes ne sont
       pas vérifiés, on écrit « comptes » et jamais « personnes » à côté d'un résultat. */
    res_who_p: ["Ces notes viennent de comptes qui ne sont pas encore vérifiés. Ce n'est pas l'avis de toute la population.", 'These ratings come from accounts that are not verified yet. This is not the opinion of the whole population.'],
    none_one_p: ['{0} compte a répondu «\u00a0Pas d\'avis\u00a0».', '{0} account answered "No opinion".'], none_many_p: ['{0} comptes ont répondu «\u00a0Pas d\'avis\u00a0».', '{0} accounts answered "No opinion".'],
    unverified: ['Pendant le pilote, les notes viennent de comptes qui ne sont pas encore vérifiés.', 'During the pilot, ratings come from accounts that are not verified yet.'],
    v_3_p: ["Avec {0} voix (pendant le pilote) et plus de ▲ que de ▼, on devient Voice : un badge, et plus de place pour écrire.", 'With {0} voices (during the pilot) and more ▲ than ▼, you become a Voice: a badge, and more room to write.'],
    l_title_p: ['Bientôt', 'Coming soon'], l_reco_p: ["MyIA est à l'essai chez les pionniers, les 100 premiers inscrits. Cet écran en donne un aperçu.", 'MyAI is being tested by the pioneers, the first 100 members. This screen is a preview.'], l_polls_p: ["Les sondages ne sont pas encore ouverts : cet écran en donne un aperçu.", 'Surveys are not open yet: this screen is a preview.'], l_town_p: ["Les décisions de la commune ne sont pas encore ouvertes : cet écran en donne un aperçu.", 'Town decisions are not open yet: this screen is a preview.'],
    l_settings_p: ["Les réglages ne sont pas encore ouverts : cet écran en donne un aperçu.", 'The settings are not open yet: this screen is a preview.'],
    /* Le mode lecteur : avec la clé d'accès seule on lit tout ; les trois questions viennent au moment de noter ou d'écrire */
    r_mode: ['Mode lecteur', 'Reader mode'], r_title: ['Vous pouvez tout lire.', 'You can read everything.'],
    r_text: ['Pour noter et écrire, Opidia vous pose trois questions : votre nationalité, votre sexe et votre année de naissance. Elles ne sont posées qu\'une fois. Le code postal est facultatif.', 'To rate and write, Opidia asks you three questions: your nationality, your sex and your year of birth. They are asked only once. The postal code is optional.'],
    r_go: ['Répondre aux trois questions', 'Answer the three questions'],
    popularity: ['Popularité', 'Popularity'], infos: ['Infos', 'News'], opinion: ['Opinions', 'Opinions'], ai: ['MyIA', 'MyAI'], search: ['Chercher', 'Search'], other: ['Autre', 'More'], me: ['Profil', 'Profile'], polls: ['Sondages', 'Surveys'], town: ['Ma commune', 'My town'], settings: ['Réglages', 'Settings'],
    rate: ['Noter', 'Rate'], rank: ['Classement', 'Ranking'], hot: ['Points chauds', 'Hot spots'], news: ['La Une', 'Front page'], feed: ['Posts', 'Posts'], blog: ['Blogue', 'Blog'],
    period: ['Période', 'Period'], p_day: ['24 h', '24 h'], p_week: ['7 jours', '7 days'], p_month: ['30 jours', '30 days'],
   
   
    hot_t: ['Lire la carte', 'Reading the map'], hot_1: ["Couleur : l'avis général sur la période, en cinq degrés (jugement majoritaire). Le gris veut dire « Neutre ».", 'Colour: the general opinion over the period, in five degrees (majority judgment). Grey means “Neutral”.'],
    hot_3: ['Taille de la case : le nombre de notes sur la période, écrit sous le nom.', 'Size of the box: the number of ratings over the period, written under the name.'],
    hot_key: ['Taille : nombre de notes · Couleur : avis général', 'Size: number of ratings · Colour: general opinion'], hot_few: ['Sans couleur : moins de {0} notes', 'No colour: fewer than {0} ratings'], hot_4: ['Touchez une case pour voir le détail.', 'Tap a box to see the details.'],
    pilot_s: ['Phase pilote : comptes non vérifiés', 'Pilot phase: accounts not verified'],
    hot_up: ['Les plus positifs', 'Most positive'], hot_down: ['Les plus négatifs', 'Most negative'], hot_no: ['Aucun sur cette période.', 'None over this period.'], hot_more: ['{0} : voir plus', '{0}: see more'], hot_rank: ['Voir tout le classement', 'See the whole ranking'],
    hot_none: ['Aucune note ici depuis {0}.', 'No rating here in the last {0}.'], hot_box: ['{0} : {1}, {2}', '{0}: {1}, {2}'], hot_box_x: ['{0} : {1}', '{0}: {1}'],
    people: ['Personnalités', 'People'], things: ['Sujets', 'Topics'], all_groups: ['Catégories', 'Categories'],
    'p-art': ['Art et culture', 'Arts and culture'], 'p-business': ['Business', 'Business'], 'p-fashion': ['Mode', 'Fashion'], 'p-media': ['Médias', 'Media'], 'p-music': ['Musique', 'Music'],
    'p-politics': ['Politique', 'Politics'], 'p-science': ['Sciences', 'Science'], 'p-spiritual': ['Spiritualité', 'Spirituality'], 'p-sport': ['Sport', 'Sports'], 'p-other': ['Autres', 'Others'],
    /* Les rôles des personnalités, puis les rubriques des sujets (server/roles.py) : les classements plus fins qu'on propose dans une catégorie. */
    'r-acteur': ['Acteurs et actrices', 'Actors'], 'r-realisateur': ['Réalisation', 'Directing'], 'r-humoriste': ['Humoristes', 'Comedians'], 'r-ecrivain': ['Écrivains', 'Writers'], 'r-artiste_visuel': ['Arts visuels', 'Visual arts'], 'r-danseur': ['Danse', 'Dance'], 'r-cuisinier': ['Cuisine', 'Chefs'], 'r-chanteur': ['Chant', 'Singers'], 'r-rappeur': ['Rap', 'Rap'], 'r-musicien': ['Musiciens', 'Musicians'], 'r-groupe': ['Groupes', 'Bands'], 'r-footballeur': ['Football', 'Football'], 'r-tennis': ['Tennis', 'Tennis'], 'r-rugby': ['Rugby', 'Rugby'], 'r-basket': ['Basket', 'Basketball'], 'r-cyclisme': ['Cyclisme', 'Cycling'], 'r-athletisme': ['Athlétisme', 'Athletics'], 'r-sport_mecanique': ['Sports mécaniques', 'Motorsport'], 'r-sport_combat': ['Sports de combat', 'Combat sports'], 'r-autre_sportif': ['Autres sports', 'Other sports'], 'r-entraineur': ['Entraîneurs', 'Coaches'], 'r-chef_etat': ['Chefs d\'État et de gouvernement', 'Heads of state and government'], 'r-souverain': ['Familles royales', 'Royal families'], 'r-responsable_politique': ['Responsables politiques', 'Politicians'], 'r-militant': ['Militants', 'Activists'], 'r-juriste': ['Juristes', 'Lawyers and judges'], 'r-militaire': ['Militaires', 'Military'], 'r-journaliste': ['Journalistes', 'Journalists'], 'r-commentateur': ['Commentateurs', 'Commentators'], 'r-animateur': ['Animateurs', 'TV and radio hosts'], 'r-createur_web': ['Créateurs web', 'Web creators'], 'r-celebrite': ['Célébrités', 'Celebrities'], 'r-dirigeant': ['Dirigeants', 'Business leaders'], 'r-scientifique': ['Scientifiques', 'Scientists'], 'r-intellectuel': ['Intellectuels', 'Thinkers'], 'r-religieux': ['Figures religieuses', 'Religious figures'], 'r-mode': ['Mode', 'Fashion'], 'r-fait_divers': ['Faits divers', 'Crime and court cases'],
    'r-film': ['Films', 'Films'], 'r-serie': ['Séries', 'TV series'], 'r-emission': ['Émissions', 'TV shows'], 'r-livre': ['Livres', 'Books'], 'r-bd': ['BD et mangas', 'Comics and manga'], 'r-univers': ['Univers et personnages', 'Fictional worlds'], 'r-musique': ['Musique', 'Music'], 'r-art': ['Arts et mode', 'Arts and fashion'], 'r-evenement_culturel': ['Festivals et prix', 'Festivals and awards'], 'r-jeu_video': ['Jeux vidéo', 'Video games'], 'r-jeu': ['Jeux', 'Games'], 'r-reseau_social': ['Réseaux et messageries', 'Social media and messaging'], 'r-assistant_ia': ['Assistants IA', 'AI assistants'], 'r-appli': ['Applis et sites', 'Apps and sites'], 'r-plat': ['Plats', 'Dishes'], 'r-dessert': ['Desserts', 'Desserts'], 'r-boisson': ['Boissons', 'Drinks'], 'r-aliment': ['Aliments', 'Foods'], 'r-cuisine': ['Cuisines et régimes', 'Cuisines and diets'], 'r-discipline': ['Disciplines', 'Sports'], 'r-club': ['Clubs', 'Clubs'], 'r-equipe': ['Équipes nationales', 'National teams'], 'r-competition': ['Compétitions', 'Competitions'], 'r-ville': ['Villes', 'Cities'], 'r-pays': ['Pays', 'Countries'], 'r-region': ['Régions et îles', 'Regions and islands'], 'r-monument': ['Monuments et lieux', 'Landmarks'], 'r-site_naturel': ['Sites naturels', 'Natural sites'], 'r-voyage': ['Façons de voyager', 'Ways to travel'], 'r-entreprise': ['Entreprises et marques', 'Companies and brands'], 'r-argent': ['Argent et impôts', 'Money and taxes'], 'r-travail': ['Travail et retraite', 'Work and pensions'], 'r-parti': ['Partis et mouvements', 'Parties and movements'], 'r-institution': ['Institutions', 'Institutions'], 'r-courant': ['Courants d\'idées', 'Schools of thought'], 'r-election': ['Élections', 'Elections'], 'r-mesure': ['Mesures et débats', 'Policies and debates'], 'r-media': ['Médias', 'Media'], 'r-fete': ['Fêtes', 'Celebrations'], 'r-ecole': ['École', 'School'], 'r-societe': ['Vie en société', 'Ways of life'], 'r-histoire': ['Histoire', 'History'], 'r-religion': ['Religion', 'Religion'], 'r-communaute': ['Communautés', 'Communities'], 'r-animal': ['Animaux', 'Animals'], 'r-nature': ['Climat et nature', 'Climate and nature'], 'r-ecologie': ['Écologie', 'Environment'], 'r-transport': ['Transports', 'Transport'], 'r-technologie': ['Technologies', 'Technology'], 'r-energie': ['Énergie', 'Energy'], 'r-espace': ['Espace', 'Space'], 'r-savoir': ['Savoirs', 'Knowledge'], 'r-sante': ['Santé et soins', 'Health and care'], 'r-substance': ['Tabac, drogues, médicaments', 'Tobacco, drugs, medicines'],
    role_every: ['Toutes les sous-catégories', 'All subcategories'], role_pick: ['Choisir un classement', 'Choose a ranking'], life: ['En vie ou disparues', 'Living or deceased'],
    life_all: ['En vie ou non', 'Living or not'], life_alive: ['En vie', 'Living'], life_dead: ['Disparues', 'Deceased'],
    why_t: ['Pourquoi ici ?', 'Why here?'],
    why_ia: ["Cette page est rangée d'après ce que dit Wikipédia : {0}. Une IA a lu la page ; le programme a vérifié que ces mots y sont bien.", 'This page is placed according to what Wikipedia says: {0}. An AI read the page; the program checked that these words are really there.'],
    why_main: ["Cette page a été rangée à la main par l'équipe d'Opidia.", 'This page was placed by hand by the Opidia team.'],
    why_regle: ["Wikidata dit que cette page est celle d'un groupe de musique.", 'Wikidata says this page is about a band.'],
    why_wrong: ['Une erreur ? {0}', 'A mistake? {0}'], why_tell: ['Dites-le-nous', 'Tell us'],
    shut_t: ["Cette page n'est pas ouverte sur Opidia", 'This page is not open on Opidia'],
    shut_foi: ["Pour beaucoup de gens, c'est sacré. Alors ici, on ne le note pas : c'est une question de respect pour celles et ceux qui y croient.", 'For many people, this is sacred. So nobody rates it here: it is a matter of respect for those who believe in it.'],
    shut_groupe: ["Une personne n'est pas une opinion. Son origine, sa religion, son orientation sexuelle, son genre, son handicap : c'est ce qu'elle est. Alors ici, on ne le note pas, par respect pour chacun.", 'A person is not an opinion. Their origin, their religion, their sexual orientation, their gender, their disability: this is who they are. So nobody rates it here, out of respect for everyone.'],
    shut_royaute: ["Dans son pays, cette famille est sacrée pour beaucoup de gens. Alors ici, on ne la note pas, par respect pour eux.", 'In its country, this family is sacred to many people. So nobody rates it here, out of respect for them.'],
    shut_s: ['Ni note ni commentaire, pour tout le monde pareil. Pour le reste, vous avez la parole.', 'No rating and no comment, the same for everyone. On everything else, you have the floor.'],
    shut_go: ['Noter autre chose', 'Rate something else'],
    e_closed: ["Cette page n'est pas ouverte sur Opidia : elle ne se note pas et ne se commente pas.", 'This page is not open on Opidia: it cannot be rated or commented on.'],
    skip: ['Passer', 'Skip'], skip_how: ['Passer ne donne aucune note. Vous pourrez revoir cette carte sur cet appareil.', 'Skipping gives no rating. You can see this card again on this device.'],
    skip_visit: ['Passer ne donne aucune note. Ce navigateur ne garde rien : les cartes passées reviendront à votre prochaine visite.', 'Skipping gives no rating. This browser keeps nothing: skipped cards will come back on your next visit.'],
    dk_again_one: ['Revoir la carte passée (1)', 'See the skipped card again (1)'], dk_again: ['Revoir les cartes passées ({0})', 'See the skipped cards again ({0})'],
    rev_now: ['Cartes passées de cette sélection', 'Skipped cards in this selection'], rev_back: ['Revenir à mes cartes', 'Back to my cards'], rev_end: ['Vous avez revu les cartes passées de cette sélection.', 'You have gone through the skipped cards in this selection.'], rev_none: ['Aucune carte passée dans cette sélection.', 'No skipped card in this selection.'],
    sk_t: ['Cartes passées', 'Skipped cards'], sk_0: ['Aucune carte passée.', 'No skipped card.'], sk_n_one: ['{0} carte passée sur cet appareil.', '{0} skipped card on this device.'], sk_n: ['{0} cartes passées sur cet appareil.', '{0} skipped cards on this device.'],
    sk_how: ["Seul ce navigateur s'en souvient. Cette mémoire s'efface quand vous vous déconnectez, ou si le navigateur supprime les données du site.", 'Only this browser remembers them. This memory is erased when you sign out, or if the browser deletes the data of the site.'],
    sk_again: ['Revoir', 'See again'], sk_clear: ['Effacer les cartes passées', 'Clear the skipped cards'], sk_gone_one: ['Effacée. La carte revient dans vos suggestions.', 'Cleared. The card is back in your suggestions.'], sk_gone: ['Effacées. Les {0} cartes reviennent dans vos suggestions.', 'Cleared. The {0} cards are back in your suggestions.'],
    dk_end: ['Vous avez fait le tour de cette sélection.', 'You have been through this whole selection.'], dk_end_land: ['Vous avez fait le tour des personnalités {0} dans cette sélection.', 'You have been through the public figures from {0} in this selection.'],
    dk_zero: ['Aucune carte avec ces filtres.', 'No card with these filters.'], dk_order: ["Il n'y a plus de carte dans l'ordre «\u00a0{0}\u00a0».", 'There are no more cards in the “{0}” order.'], dk_suggest: ['Passer aux Suggestions', 'Switch to Suggestions'],
    dk_wide: ['Élargir à tous les pays', 'Widen to all countries'], dk_filters: ['Modifier mes filtres', 'Change my filters'], dk_off: ["Les cartes ne sont pas arrivées.", 'The cards did not arrive.'],
    land_ask: ['De quel pays souhaitez-vous voir les personnalités en premier ?', 'Which country would you like to see public figures from first?'], land_pick: ['Choisir un pays', 'Choose a country'],
    land_empty: ['Pas encore de personnalités pour ce pays : {0}. Voici tous les pays.', 'No public figures for this country yet: {0}. Here are all countries.'], land_visit: ['Tous les pays, le temps de cette visite.', 'All countries, for this visit.'], land_keep: ['Garder ce choix', 'Keep this choice'],
    land_home: ["Ce pays est celui de la nationalité que vous avez déclarée. Choisissez-en un autre si vous voulez : votre nationalité ne change pas.", 'This country is that of the nationality you declared. Choose another if you like: your nationality does not change.'],
    /* « Mes centres d'intérêt » (server/priorites.py) */
    both: ['Pour vous', 'For you'], th_t: ["Mes centres d'intérêt", 'My interests'], th_q: ['Sur quoi voulez-vous donner votre avis ?', 'What do you want to give your opinion on?'],
    th_how: ["Touchez jusqu'à cinq thèmes, en commençant par votre préféré. Vous pourrez changer l'ordre.", 'Tap up to five themes, starting with your favourite. You can change the order.'],
    th_full: ['Cinq thèmes, c\'est le maximum. Touchez-en un pour le retirer.', 'Five themes is the maximum. Tap one to remove it.'],
    th_all: ['Tous les thèmes ({0})', 'All themes ({0})'], th_less: ['Réduire la liste', 'Shorten the list'], th_sort: ["Modifier l'ordre", 'Change the order'], th_sorted: ["Fermer l'ordre", 'Close the order'],
    th_up: ['Monter {0}', 'Move {0} up'], th_down: ['Descendre {0}', 'Move {0} down'], th_n_one: ['{0} carte', '{0} card'], th_n: ['{0} cartes', '{0} cards'],
    th_more: ["Envie de découvrir d'autres thèmes ?", 'Want to discover other themes?'], th_no: ['Non', 'No'], th_in: ['{0} sur 10', '{0} in 10'],
    th_0: ["Vos thèmes seulement, tant qu'il leur reste des cartes.", 'Your themes only, as long as they have cards left.'], th_1: ['9 cartes sur vos thèmes, 1 sur un autre thème tiré au sort.', '9 cards on your themes, 1 on another theme drawn at random.'],
    th_2: ["{0} cartes sur vos thèmes, {1} sur d'autres thèmes tirés au sort.", '{0} cards on your themes, {1} on other themes drawn at random.'],
    th_land: ['Personnalités proposées', 'Public figures offered'], th_land_s: ['Ce choix ne change ni votre nationalité, ni les sujets.', 'This choice changes neither your nationality nor the topics.'],
    th_see: ['Des cartes de vos thèmes', 'Cards from your themes'], th_see_0: ['Choisissez un thème pour en voir des cartes.', 'Choose a theme to see some of its cards.'],
    th_zero: ['Aucune carte pour le moment : {0}. La place ira à vos autres thèmes.', 'No card for now: {0}. Its place will go to your other themes.'],
    th_zero_all: ['Aucune carte pour le moment dans ce choix. Ajoutez un thème, ou changez de pays.', 'No card for now with this choice. Add a theme, or change the country.'],
    th_go: ['Commencer à noter', 'Start rating'], th_later: ['Choisir plus tard', 'Choose later'], th_none: ['Aucun thème choisi.', 'No theme chosen.'], th_pick: ['Choisir', 'Choose'],
    th_press: ['Utiliser aussi ces thèmes pour ma presse, dans « Pour vous » à côté de la Une.', 'Also use these themes for my press, in “For you” beside the front page.'],
    th_who: ["Personne d'autre ne voit ce choix, et il ne change aucun résultat.", 'Nobody else sees this choice, and it changes no result.'], th_b: ['Mes thèmes', 'My themes'], th_add: ['Ajouter un thème', 'Add a theme'],
    th_off: ["Sans thème, vos cartes suivent l'ordre « Suggestions », le même pour tous.", 'With no theme, your cards follow the “Suggestions” order, the same for everyone.'],
   
    th_no0: ['Votre premier choix', 'Your first choice'], th_no1: ['Votre deuxième choix', 'Your second choice'], th_no2: ['Votre troisième choix', 'Your third choice'], th_no3: ['Votre quatrième choix', 'Your fourth choice'], th_no4: ['Votre cinquième choix', 'Your fifth choice'],
    th_found: ['Découverte', 'Discovery'], th_end: ['Vous avez fait le tour de vos thèmes.', 'You have been through your themes.'], th_end_0: ["Vos thèmes n'ont aucune carte ici pour le moment.", 'Your themes have no card here for now.'],
    fit_q: ['Ces suggestions vous correspondent-elles ?', 'Do these suggestions suit you?'], fit_yes: ['Oui', 'Yes'], fit_partly: ['En partie', 'Partly'], fit_no: ['Non', 'No'], fit_ok: ['Merci !', 'Thank you!'],
    fit_s: ['Votre réponse est comptée sans votre compte.', 'Your answer is counted without your account.'],
    'th-foot': ['Football', 'Football'], 'th-cinema': ['Cinéma', 'Cinema'], 'th-ia': ['Intelligence artificielle', 'Artificial intelligence'], 'th-societe': ['Société', 'Society'], 'th-musique': ['Musique', 'Music'],
    'th-medias': ['Médias et débat public', 'Media and public debate'], 'th-voyage': ['Villes et voyages', 'Cities and travel'], 'th-economie': ['Économie et travail', 'Economy and work'], 'th-politique': ['Politique', 'Politics'],
    'th-series': ['Séries', 'TV series'], 'th-sport': ['Autres sports', 'Other sports'], 'th-cuisine': ['Cuisine', 'Food'], 'th-livres': ['Livres et BD', 'Books and comics'], 'th-tech': ['Numérique', 'Digital'],
    'th-nature': ['Nature et environnement', 'Nature and environment'], 'th-sciences': ['Sciences et espace', 'Science and space'], 'th-jeux': ['Jeux et jeux vidéo', 'Games and video games'], 'th-sante': ['Santé', 'Health'],
    'th-histoire': ['Histoire et actualité', 'History and current events'], 'th-education': ['École et études', 'School and studies'], 'th-arts': ['Arts et spectacles', 'Arts and shows'],
    pf: ['Filtres', 'Filters'], pf_t: ['Filtrer mes cartes', 'Filter my cards'], pf_go: ['Appliquer', 'Apply'], pf_reset: ['Réinitialiser', 'Reset'], pf_role: ['Sous-catégorie', 'Subcategory'], pf_find: ['Chercher dans la liste', 'Search the list'], pf_more: ['+ {0} autres', '+ {0} more'],
    pf_n_one: ['{0} carte à noter', '{0} card to rate'], pf_n: ['{0} cartes à noter', '{0} cards to rate'], pf_off: ['Retirer le filtre : {0}', 'Remove the filter: {0}'], life_all_s: ['Toutes', 'All'], why_start: ['Sélection de départ', 'Starting selection'],
    rv_first: ['Vous avez donné le premier avis', 'You gave the first opinion'], rv_opens: ['Votre note ouvre le résultat', 'Your rating opens the result'],
    nw_one: ['{0} nouveau résultat', '{0} new result'], nw_many: ['{0} nouveaux résultats', '{0} new results'],
    nw_t: ["Ce qu'en pensent les participants", 'What participants think'], nw_how: ["Vos pages notées ont maintenant assez de notes pour montrer l'avis général.", 'The pages you rated now have enough ratings to show the general opinion.'],
    nw_told: ["Dès que son résultat s'ouvre, vous le trouvez en bas de « Classement ».", 'As soon as its result opens, you will find it at the bottom of “Ranking”.'], nw_wait: ["Dès que le résultat s'ouvre, vous le trouvez aussi en bas de « Classement ».", 'As soon as the result opens, you will also find it at the bottom of “Ranking”.'],
    why_known: ['Parmi les plus connues', 'Among the best known'], why_any: ['Au hasard', 'At random'],
    edit: ['Modifier', 'Change'], info: ['À quoi ça sert ?', 'What is this for?'],
    pl_who: ['Chez les personnalités', 'Among public figures'], pl_country: ['Pays', 'Country'], pl_all_countries: ['Tous les pays', 'All countries'],
    pl_who_s: ["Le pays vient de la page Wikipédia de la personne : sans pays connu, elle ne paraît que dans « Tous les pays ». Pour certains pays, l'équipe ajoute aux cartes des personnalités de la diaspora. « En vie » veut dire que Wikidata ne donne pas de date de décès ; quand on ne sait pas, elle ne paraît que dans « Toutes ».", "The country comes from the person's Wikipedia page: with no known country, they appear only under “All countries”. For some countries, the team adds public figures from the diaspora to the cards. “Living” means Wikidata gives no date of death; when we do not know, they appear only under “All”."],
    ar_up: ['Cet article mérite plus de place.', 'This article deserves more room.'], ar_down: ['Il mérite moins de place.', 'It deserves less room.'], ar_up_k: ['Plus de place', 'More room'], ar_down_k: ['Moins de place', 'Less room'], ar_none_k: ['Rien', 'Neither'], ar_none: ['Je ne me prononce pas.', 'I am not saying either way.'],
    ar_info: ['À quoi servent ▲ et ▼ ?', 'What are ▲ and ▼ for?'],
    wy_open: ['Voir le détail du solde', 'See how this balance is made'], wy_t: ['Le solde de cet article', 'The balance of this article'], wy_up: ['Pour plus de place', 'For more room'], wy_down: ['Pour moins de place', 'For less room'],
    wy_n: ['Participants', 'Participants'], wy_sum: ['Solde', 'Balance'], wy_pc: ['Soutien', 'Support'], wy_once: ['Une appréciation par personne. Elle compte pareil, quel que soit le statut ou le nombre d\'abonnés.', 'One appraisal per person. Each counts the same, whatever the status or the number of followers.'],
    wy_why: ['Et pour la Une ?', 'And for the front page?'], wy_now: ['Le classement ne compte que les {0} dernières heures : {1} ▲ et {2} ▼.', 'The ranking only counts the last {0} hours: {1} ▲ and {2} ▼.'], wy_in: ['Score : {0}.', 'Score: {0}.'], wy_rank: ['Place à la Une : {0}.', 'Place on the front page: {0}.'],
    wy_miss_one: ['Il manque {0} participant pour entrer au classement.', '{0} more participant is needed to enter the ranking.'], wy_miss: ['Il manque {0} participants pour entrer au classement.', '{0} more participants are needed to enter the ranking.'], wy_neg: ['Il faut plus de ▲ que de ▼ pour entrer au classement.', 'More ▲ than ▼ are needed to enter the ranking.'],
    un_t: ['Comment se fait la Une ?', 'How is the front page made?'], un_lead: ["Une personne peut réagir une fois par article et changer d'avis. Pour entrer au classement, il faut au moins {0} participants en {1} jours, avec plus de ▲ que de ▼.", 'Each person can react once per article and change their mind. To enter the ranking, an article needs at least {0} participants within {1} days, with more ▲ than ▼.'],
    un_0: ['Un article vient toujours d\'un média de la liste.', 'An article always comes from a listed media outlet.'],
    un_1: ['Seuls comptent les ▲ et les ▼ des {0} dernières heures.', 'Only the ▲ and ▼ of the last {0} hours count.'], un_2: ['Pour entrer au classement, il faut {0} participants, et plus de ▲ que de ▼.', 'To enter the ranking, an article needs {0} participants, and more ▲ than ▼.'],
    un_3: ['Le meilleur score passe en premier. Score = (▲ − ▼) ÷ (▲ + ▼ + {0}).', 'The best score comes first. Score = (▲ − ▼) ÷ (▲ + ▼ + {0}).'], un_ex: ['{0} ▲ et {1} ▼ donnent {2} ; {3} ▲ et {4} ▼ donnent {5}.', '{0} ▲ and {1} ▼ give {2}; {3} ▲ and {4} ▼ give {5}.'],
    un_4: ['Un même journal a au plus {0} articles parmi les {1} premiers.', 'A newspaper has at most {0} articles among the first {1}.'], un_5: ['Un emplacement sur {0} va à un article récent que peu de gens ont jugé, tiré au sort : « À découvrir ».', 'One place in {0} goes to a recent article few people have judged, drawn at random: "To discover".'],
    un_6: ['Quand plusieurs journaux ont le même titre, leurs articles sont réunis.', 'When several newspapers have the same headline, their articles are gathered.'],
    un_no: ['Ce qui ne compte pas : les clics, le temps de lecture, le nombre de commentaires, la popularité de la personne qui partage, les intérêts commerciaux d\'Opidia et vos opinions.', 'What does not count: clicks, reading time, the number of comments, the popularity of the person who shares, the commercial interests of Opidia and your opinions.'],
    un_more: ['Lire la page Transparence', 'Read the Transparency page (in French)'],
    un_f: ["Pendant le pilote, le fondateur d'Opidia partage des articles sans limite de nombre, pour lancer la Une. C'est écrit sur chacun, et ils se classent comme les autres.", 'During the pilot, the founder of Opidia shares any number of articles, to get the front page started. It is written on each one, and they are ranked like the others.'],
    n_found: ['À découvrir', 'To discover'], n_left: ['Encore {0} cette semaine', '{0} left this week'],
    wl_go_t: ['Par où commencer ?', 'Where to start?'], wl_go_1: ["<b>La Une.</b> Donnez un ▲ aux articles qui méritent d'être lus.", '<b>The front page.</b> Give a ▲ to the articles that deserve to be read.'],
    wl_go_2: ['<b>Votre communauté.</b> Créez la Une de votre groupe : famille, promo, quartier.', "<b>Your community.</b> Create your group's front page: family, class, neighbourhood."], wl_go_3: ['<b>Noter.</b> Donnez votre avis sur des personnalités et des sujets, en un geste.', '<b>Rate.</b> Give your opinion on people and topics, in one gesture.'], wl_next: ['Continuer', 'Continue'],
    kp: ['Enregistrer', 'Save'], kp_on: ['Enregistré', 'Saved'], kp_of: ['Enregistrer : {0}', 'Save: {0}'], kp_t: ['Mes enregistrements', 'Saved items'], m_saved: ['Les pages que vous gardez pour plus tard.', 'The pages you keep for later.'],
    m_saved_one: ['{0} page enregistrée', '{0} saved page'], m_saved_n: ['{0} pages enregistrées', '{0} saved pages'], kp_only: ['Vous seul pouvez voir cette liste.', 'Only you can see this list.'], kp_all: ['Tout voir', 'See all'],
    kp_f: ['Tout', 'All'], kp_things: ['Sujets', 'Topics'], kp_people: ['Personnalités', 'People'], kp_link: ['Articles', 'Articles'], kp_empty: ['Touchez le signet sur une carte pour la retrouver ici.', 'Tap the bookmark on a card to find it here.'],
    kp_go: ['Découvrir des sujets', 'Explore topics'], kp_none: ['Rien de ce genre dans votre liste.', 'Nothing of this kind in your list.'], kp_rate: ['Noter', 'Rate'], kp_res: ['Voir le résultat', 'See the result'], kp_page: ['Voir la fiche', 'See the page'], kp_read: ["Voir l'article", 'See the article'],
    kp_add: ["Enregistrer l'article", 'Save the article'], kp_rm: ['Retirer de mes enregistrements', 'Remove from my saved items'],
    deep: ['Approfondir ce sujet', 'Go deeper on this subject'], sh: ["Partager l'article", 'Share the article'], sh_copy: ["Copier le lien de l'article", 'Copy the link of the article'], sh_talk: ['Copier le lien de la discussion', 'Copy the link of the discussion'], sh_p: ['Partager cette page', 'Share this page'], sh_pc: ['Copier le lien de cette page', 'Copy the link of this page'], sh_say: ['{0} : votre avis compte.', '{0}: your opinion counts.'], cp_done: ['Lien copié', 'Link copied'], cp_hand: ['Copiez ce lien', 'Copy this link'], to_talk: ['Aller aux commentaires', 'Go to the comments'],
    kp_done: ['Ajouté à vos enregistrements', 'Added to your saved items'], kp_off: ['Retiré de vos enregistrements', 'Removed from your saved items'], kp_see: ['Voir', 'See'], kp_undo: ['Annuler', 'Undo'], e_saved_full: ["Votre liste est pleine. Retirez une page d'abord.", 'Your list is full. Remove a page first.'],
    /* une page de la liste, au singulier */
    'one-film': ['Film', 'Film'], 'one-serie': ['Série', 'Series'], 'one-emission': ['Émission', 'TV show'], 'one-livre': ['Livre', 'Book'], 'one-bd': ['BD', 'Comic'], 'one-jeu_video': ['Jeu vidéo', 'Video game'], 'one-musique': ['Musique', 'Music'], 'one-people': ['Personnalité', 'Person'], 'one-things': ['Sujet', 'Topic'], 'one-link': ['Article', 'Article'],
    heat: ['Points chauds', 'Hot spots'], heat_sub: ['Les articles qui font réagir depuis {0} jours', 'The articles people have reacted to in the last {0} days'],
    heat_low: ['Réactions récentes', 'Recent reactions'], heat_r1: ['{0} réaction en {1} jours', '{0} reaction in {1} days'],
    heat_rn: ['{0} réactions en {1} jours', '{0} reactions in {1} days'], heat_s1: ['{0} réaction', '{0} reaction'], heat_sn: ['{0} réactions', '{0} reactions'], heat_pc: ['{0} de ▲', '{0} ▲'],
    heat_in: ['{0} : parmi les {1} articles de cette liste', '{0}: among the {1} articles of this list'], heat_th: ['Thème', 'Theme'],
    heat_every: ['Tous les thèmes', 'All themes'], heat_map: ['Voir la carte', 'See the map'], heat_list: ['Voir la liste', 'See the list'],
    heat_1: ['Couleur : la part de ▲, à partir de {0} participants.', 'Colour: the share of ▲, from {0} participants.'], heat_2: ['Taille de la case : le nombre de participants.', 'Size of the box: the number of participants.'], heat_3: ["Touchez une case pour ouvrir l'article.", 'Tap a box to open the article.'], heat_typed: ['* Titre proposé par un membre', '* Title suggested by a member'],
    info_heat: ["On additionne les ▲ et les ▼ des {0} derniers jours, article par article. Le pourcentage de ▲ s'affiche à partir de {1} participants.", 'We add up the ▲ and the ▼ of the last {0} days, article by article. The percentage of ▲ shows from {1} participants.'],
   
    heat_none: ["Aucun ▲ ni ▼ depuis {0} jours. Donnez le premier : c'est vous qui faites la Une.", 'No ▲ or ▼ in the last {0} days. Give the first one: you make the front page.'], heat_go: ['Voir la Une', 'See the front page'],
    heat_up: ['Ce qui monte depuis 24 h', 'Rising in the last 24 h'], heat_day: ['+{0} en 24 h', '+{0} in 24 h'], heat_all: ['{0} en {1} jours', '{0} in {1} days'],
    heat_box: ['{0} : {1}, {2} % de ▲', '{0}: {1}, {2}% ▲'], heat_one: ['{0} participant', '{0} participant'], heat_n: ['{0} participants', '{0} participants'],
    nw_sec: ['Catégorie', 'Category'], nw_all: ['Toutes catégories', 'All categories'], nw_mine_b: ['Mes choix', 'My choices'], nw_cats: ['Mes catégories', 'My categories'], nw_papers_0: ['Aucun journal choisi.', 'No newspaper chosen.'],
    nw_mine_sub: ["Personne d'autre ne voit ces choix. La Une reste la même pour tout le monde.", 'Nobody else sees these choices. The front page stays the same for everyone.'],
    nw_pick: ['Choisir mes thèmes', 'Choose my themes'],
    nw_known: ['Pour noter, vous avez choisi : {0}.', 'For rating, you chose: {0}.'], nw_take: ['Reprendre mes thèmes', 'Use the same themes'],
    nw_share_q: ['Quelle place laisser à la découverte ?', 'How much room for discovery?'], nw_d: ["Choisissez d'abord un thème.", 'Choose a theme first.'], nw_d0: ['Mes thèmes uniquement.', 'My themes only.'],
    nw_d1: ["Jusqu'à 1 article sur 10 hors de mes thèmes.", 'Up to 1 article in 10 outside my themes.'], nw_d2: ["Jusqu'à {0} articles sur 10 hors de mes thèmes.", 'Up to {0} articles in 10 outside my themes.'],
    nw_sig_t: ['Mes gestes', 'My actions'], sg_arrows: ['▲ et ▼', '▲ and ▼'], sg_rated: ['Sujets notés', 'Rated topics'], sg_opened: ['Articles ouverts', 'Opened articles'],
    sg_1: ['Touchez ceux qui peuvent faire avancer des articles ici, de quelques places seulement. La Une ne change pas.', 'Tap those that may move articles forward here, by a few places only. The front page does not change.'],
    sg_2: ["<b>▲ et ▼</b> Un ▲ fait avancer les articles du même sujet, et de moins en moins au fil des jours. Un ▼ retire l'article d'ici.", '<b>▲ and ▼</b> A ▲ moves articles on the same topic forward, less and less as days go by. A ▼ removes the article from here.'],
    sg_3: ['<b>Sujets notés</b> Le sens de vos notes ne change rien.', '<b>Rated topics</b> Whether you rated for or against changes nothing.'],
    sg_4: ['<b>Articles ouverts</b> Les {0} derniers. Cette liste reste sur votre appareil et Opidia ne la garde pas.', '<b>Opened articles</b> The last {0}. This list stays on your device and Opidia does not keep it.'],
    sg_5: ["La politique, la santé et la religion n'y comptent pas.", 'Politics, health and religion do not count.'],
    ls_t: ["J'en veux moins", 'I want less of'], ls_back: ['Rétablir {0}', 'Restore {0}'], ls_topic: ['Moins de ce sujet', 'Less of this topic'], ls_ok: ['Moins de ce sujet pendant 7 jours', 'Less of this topic for 7 days'],
    aw_b: ['Pas pour moi', 'Not for me'], aw_ok: ['Retiré de votre sélection', 'Removed from your selection'], ds_other: ['Autre source', 'Other source'],
    ask_th: ['Ajouter «\u00a0{0}\u00a0» à vos thèmes ?', 'Add “{0}” to your themes?'], ask_pa: ["Moins d'articles de {0} ici ?", 'Fewer articles from {0} here?'],
    op_q: ['Mieux choisir ici, d\'après les articles que vous ouvrez ?', 'Choose better here, from the articles you open?'], op_yes: ['Oui', 'Yes'], op_no: ['Non', 'No'],
    op_t: ['Les articles que vous ouvrez', 'The articles you open'], op_ok: ["C'est noté. Vous pouvez arrêter dans «\u00a0Mes choix\u00a0».", 'Noted. You can stop in “My choices”.'],
    op_how: ["Les {0} derniers articles que vous ouvrez, ou que vous résumez avec «\u00a0En bref\u00a0», font avancer leurs thèmes et leurs sujets dans «\u00a0Pour vous\u00a0».", 'The last {0} articles you open, or sum up with “TL;DR”, bring their themes and topics forward in “For you”.'],
    op_kept: ["Cette liste reste sur votre appareil. Opidia la lit pour choisir vos articles et ne la garde pas.", 'This list stays on your device. Opidia reads it to choose your articles and does not keep it.'],
    op_not: ["La politique et la santé n'y comptent pas. La Une ne change pas.", 'Politics and health do not count. The front page does not change.'],
    nw_only: ['Si vous en choisissez, seuls leurs articles entrent dans la sélection, découvertes comprises.', 'If you choose any, only their articles enter the selection, discoveries included.'], nw_more: ['Tous les journaux ({0})', 'All newspapers ({0})'],
    pw_t: ['Pourquoi cet article ?', 'Why this article?'], pw_k_reads: ['Vos lectures', 'Your reading'], pw_reads: ['Vous avez ouvert des articles sur «\u00a0{0}\u00a0».', 'You opened articles about “{0}”.'], pw_read: ['Vous avez ouvert un article sur le même sujet.', 'You opened an article on the same topic.'],
    pw_near: ["Proche d'un sujet que vous avez soutenu.", 'Close to a topic you supported.'], pw_follow: ["Suite d'un sujet que vous avez soutenu.", 'The next article on a topic you supported.'], pw_up_1: ['Il gagne {0} place.', 'It moves up {0} place.'], pw_up_n: ['Il gagne {0} places.', 'It moves up {0} places.'], pw_k_paper: ['Votre journal', 'Your newspaper'], pw_k_chosen: ['Votre catégorie', 'Your category'],
    pw_k_ranked: ['Au classement', 'In the ranking'], pw_k_latest: ['Partagé récemment', 'Shared recently'], nw_adj: ['Ajuster mes choix', 'Adjust my choices'],
    nw_now: ["En ce moment, à l'écran : {0}.", 'On screen right now: {0}.'], nw_zero: ["Pas d'article pour le moment : {0}.", 'No article for now: {0}.'],
    nw_start: ['Choisissez vos thèmes pour personnaliser cette sélection.', 'Choose your themes to personalise this selection.'],
    nw_on_1: ['{0} article sur vos thèmes', '{0} article on your themes'], nw_on_n: ['{0} articles sur vos thèmes', '{0} articles on your themes'], nw_disc_1: ['{0} découverte', '{0} discovery'], nw_disc_n: ['{0} découvertes', '{0} discoveries'],
    nw_end: ['Vous avez fait le tour de cette sélection.', 'You have been through this selection.'], nw_wide: ['Élargir mes choix', 'Widen my choices'], nw_top: ['Voir la Une', 'See the front page'], nw_far: ['Remonter plus loin', 'Go further back'],
    pw_theme: ['Vous avez choisi «\u00a0{0}\u00a0».', 'You chose “{0}”.'], pw_topic: ["L'article est relié à un sujet de ce thème.", 'The article is linked to a topic of this theme.'],
    pw_press: ['Le journal le range dans cette rubrique.', 'The newspaper files it under this section.'], pw_section: ["C'est la catégorie de l'article.", "It is the article's category."], pw_ai: ["L'IA a trouvé ce thème en lisant l'article ou son titre.", 'The AI found this theme by reading the article or its title.'],
    pw_rated: ['Vous avez noté le sujet relié.', 'You rated the linked topic.'], pw_backed: ['Ce sujet rejoint un article que vous avez soutenu.', 'This topic matches an article you supported.'],
    pw_disc: ['Découverte, en dehors de vos thèmes : «\u00a0{0}\u00a0».', 'Discovery, outside your themes: “{0}”.'], pw_paper: ['Vous avez choisi ce journal.', 'You chose this newspaper.'], pw_chosen: ['Vous avez choisi cette catégorie.', 'You chose this category.'],
    pw_ranked: ['Il est au classement public, le même pour tout le monde.', 'It is in the public ranking, the same for everyone.'], pw_latest: ["Il vient d'être partagé. Vos goûts n'y sont pour rien.", 'It was shared recently. Your tastes play no part.'],
    nw_empty: ['Aucun article dans vos choix pour le moment.', 'No article in your choices for now.'], 
    nw_none_sec: ['Aucun article dans cette catégorie pour le moment.', 'No article in this category for now.'], 
    comm_s: ['Communautés', 'Communities'], cm_t: ['La Une de votre groupe', "Your group's front page"], cm_sub: ['Famille, promo, quartier : choisissez ensemble les articles à lire.', 'Family, class, neighbourhood: choose together what to read.'], cm_new: ['Voir', 'See'], cm_add: ['Nouvelle', 'New'],
    pp_t: ['Mes journaux', 'My newspapers'],
    pp_all: ['Aucun', 'None'], pp_none: ["Aucun article n'a encore été partagé. Les journaux apparaîtront ici dès le premier.", 'No article has been shared yet. Newspapers will appear here from the first one.'], pp_go: ['Voir mes journaux', 'See my newspapers'], pp_set: ['Choisir', 'Choose'],
    info_pile: ["Ce réglage choisit les cartes que l'écran « Noter » vous propose, et leur ordre. Les filtres au-dessus des cartes sont les mêmes. Il ne change aucun résultat, et personne d'autre ne le voit.", 'This setting chooses the cards the "Rate" screen offers you, and their order. The filters above the cards are the same ones. It changes no result, and nobody else sees it.'],
    info_papers: ["Choisissez un ou plusieurs journaux : leurs articles sont réunis sous « Pour vous », à côté de la Une. Vous y réglez aussi vos thèmes, avec « Mes choix ». La Une reste la même pour tout le monde. Personne d'autre ne voit ce réglage.", 'Pick one or more newspapers: their articles are gathered under "For you", beside the front page. You set your themes there too, with "My choices". The front page stays the same for everyone. Nobody else sees this setting.'],
    info_feed_t: ['Mon fil', 'My feed'], info_feed: ["Vous réglerez ici ce que l'onglet « Opinions » vous montre : la part d'opinions opposées aux vôtres, et la part de publications hors de vos catégories. Ce réglage n'est pas encore ouvert.", 'Here you will set what the "Opinions" tab shows you: the share of opinions opposite to yours, and the share of posts outside your categories. This setting is not open yet.'],
    mi_sub: ['Ce que MyIA peut lire, sa façon de choisir, votre budget de sorties.', 'What MyAI may read, how it chooses, your outings budget.'], mi_go: ['Régler MyIA', 'Set up MyAI'],
    info_reco2_t: ['Mes recommandations', 'My recommendations'], info_reco2: ["MyIA s'appuiera aussi sur ces choix : vos écrans, pour les films et les séries, et qui vous aimeriez croiser. Ces réglages ne sont pas encore ouverts.", 'MyAI will also rely on these choices: your screens, for films and series, and who you would like to meet. These settings are not open yet.'],
    info_reco_t: ['Mes recommandations', 'My recommendations'], info_reco: ["Votre IA s'appuiera sur ces choix pour ses conseils : votre ville, vos écrans, votre budget, vos sorties. Ce réglage n'est pas encore ouvert.", 'Your AI will rely on these choices for its advice: your city, your screens, your budget, your outings. This setting is not open yet.'],
    brief_wait: ["L'IA lit l'article…", 'The AI is reading the article…'], brief_by: ["Résumé écrit par une IA à partir de l'article de {0}. Elle peut se tromper : c'est l'article qui fait foi.", 'Summary written by an AI from the article of {0}. It can be wrong: the article is what counts.'],
    brief_th: ['Thèmes : {0}', 'Themes: {0}'],
    brief_none: ["Pas de résumé : {0} ne laisse pas lire assez de cet article. Lisez-le sur son site.", 'No summary: {0} does not let us read enough of this article. Read it on its site.'],
    tldr: ['En bref', 'TL;DR'], tldr_wait: ["L'IA lit les commentaires…", 'The AI is reading the comments…'],
    tldr_by: ["Résumé écrit par une IA à partir de {0} commentaires. Elle peut se tromper : ce sont les commentaires qui font foi.", 'Summary written by an AI from {0} comments. It can be wrong: the comments are what counts.'],
    e_summary_few: ['Pas encore assez de commentaires à résumer.', 'Not enough comments to summarise yet.'], e_summary_off: ["Le résumé n'est pas disponible pour le moment. Réessayez plus tard.", 'The summary is not available right now. Try again later.'],
    read_at: ['Lire sur {0}', 'Read on {0}'], about_rate: ['Sujet à noter', 'Topic to rate'],
    why_c: ['Pays retenu : {0}', 'Country kept: {0}'],
    /* L'accueil d'après l'inscription. Dix raisons, les mêmes que dans web/admin.html. */
    wl_thanks: ['Merci !', 'Thank you!'], wl_1: ['Votre compte est créé. Bienvenue sur Opidia.', 'Your account is created. Welcome to Opidia.'],
    wl_name: ['Votre pseudo', 'Your Opidia name'], wl_later: ['Vous pourrez le changer plus tard, dans votre profil.', 'You can change it later, in your profile.'], wl_keep: ['Garder ce pseudo', 'Keep this name'], wl_edit: ['Modifier mon pseudo', 'Change my name'],
    wl_new: ['Choisissez votre pseudo', 'Choose your name'], wl_new_s: ['Ce pseudo sera public. Choisissez-en un que vous n’utilisez pas ailleurs si vous souhaitez rester discret.', 'This name will be public. Choose one you do not use elsewhere if you want to stay discreet.'],
    wl_key_t: ['Votre clé est prête.', 'Your passkey is ready.'], wl_key: ['Pour revenir sur Opidia, choisissez « Se connecter » et déverrouillez votre appareil comme d’habitude.', 'To come back to Opidia, choose "Sign in" and unlock your device as usual.'],
    wl_key_1: ['Vous n’avez aucun mot de passe à mémoriser pour Opidia.', 'You have no password to remember for Opidia.'],
    wl_key_2: ['Quand vous vous connectez avec votre clé, Opidia ne reçoit ni votre code, ni votre empreinte, ni l’image de votre visage.', 'When you sign in with your passkey, Opidia receives neither your code, nor your fingerprint, nor an image of your face.'],
    wl_key_3: ['La même clé vous donne accès à toutes vos communautés.', 'The same passkey gives you access to all your communities.'],
    wl_q: ["Qu'est-ce qui vous intéresse dans le projet ?", 'What interests you in the project?'], wl_many: ['Plusieurs réponses possibles.', 'You can pick several.'],
    wl_anon: ['Vos réponses sont comptées sans votre compte : on ne sait pas qui a répondu quoi.', 'Your answers are counted without your account: nobody knows who answered what.'],
    wl_o_t: ['Et les autres, pourquoi sont-ils là ?', 'And the others, why are they here?'], wl_o_one: ['{0} personne a répondu, vous compris.', '{0} person answered, you included.'], wl_o_n: ['{0} personnes ont répondu, vous compris.', '{0} people answered, you included.'],
    wl_o_like: ['Comme vous, {0} % sont là pour ceci : {1}.', 'Like you, {0}% are here for this: {1}.'], wl_you: ['vous', 'you'], wl_start: ['Commencer', 'Start'],
    wl_o_foot: ['Plusieurs réponses possibles : le total dépasse 100 %. Des totaux seulement : on ne sait pas qui a répondu quoi.', 'Several answers possible: the total exceeds 100%. Totals only: nobody knows who answered what.'],
    wl_o_first: ["Vous êtes parmi les premiers à répondre. Comme tout résultat sur Opidia, les réponses des autres ne s'affichent qu'à partir de {0} réponses.", 'You are among the first to answer. Like any result on Opidia, the answers of others only show from {0} answers.'],
    wl_voice: ['Faire entendre ma voix, même sans audience', 'Making my voice heard, even with no audience'], wl_others: ['Découvrir ce que les autres pensent vraiment', 'Finding out what others really think'],
    wl_anonymous: ["Pouvoir m'exprimer anonymement", 'Being able to speak anonymously'], wl_no_bots: ['Participer au débat public sans bots ni faux comptes', 'Taking part in public debate with no bots or fake accounts'],
    wl_front: ['Choisir avec les autres les articles qui méritent la Une', 'Choosing with others the articles that deserve the front page'], wl_feed: ["Garder le contrôle de mon fil d'actualité", 'Keeping control of my news feed'],
    wl_advice: ['Obtenir des recommandations sans influence commerciale', 'Getting recommendations with no commercial influence'], wl_my_ai: ['Choisir et personnaliser ma propre IA', 'Choosing and customising my own AI'],
    wl_alternative: ['Soutenir une alternative au monopole des géants de la tech', 'Supporting an alternative to the monopoly of the tech giants'], wl_curious: ['Tout simplement par curiosité', 'Simply out of curiosity'],
    pl_t: ['Mes cartes à noter', 'My cards to rate'], pl_sub: ["Vous décidez de ce qu'Opidia vous propose.", 'You decide what Opidia suggests to you.'], pl_tune: ['Régler mes cartes', 'Set up my cards'],
    pl_groups: ['Mes catégories', 'My categories'], pl_all: ['Toutes', 'All'], pl_rules: ['Ordre des cartes', 'Order of the cards'],
    pl_suggest: ['Suggestions', 'Suggestions'], pl_suggest_s: ["Une page proche de celles que vous avez notées, d'après les lectures de Wikipédia, puis deux parmi les plus notées, puis une à qui il manque peu de notes. Le sens de vos notes n'y change rien.", 'One page close to those you rated, based on what people read on Wikipedia, then two among the most rated, then one that needs only a few more ratings. Whether your ratings are positive or negative changes nothing.'],
    why_linked: ["Proche d'une page notée", 'Close to a page you rated'], why_central: ['Souvent lue sur Wikipédia', 'Often read on Wikipedia'],
    pl_most: ['Les plus notées', 'Most rated'], pl_most_s: ["Du plus grand nombre d'avis au plus petit.", 'From the highest number of ratings to the lowest.'],
    pl_mix: ['Ma combinaison', 'My mix'], pl_mix_s: ['Vous avez réuni plusieurs ordres dans les réglages.', 'You combined several orders in the settings.'],
    pl_known: ['Les plus connues', 'The best known'], pl_known_s: ["D'abord ce qui a fait parler en 2026 dans la presse, sur le web et sur Wikipédia, puis d'autres pages très lues.", 'First what people talked about in 2026 in the press, on the web and on Wikipedia, then other widely read pages.'],
    pl_near: ['Bientôt un résultat', 'Nearly a result'], pl_near_s: ["Il leur manque quelques notes pour montrer l'avis général.", 'They need a few more ratings to show the general opinion.'],
    pl_any: ['Au hasard', 'At random'], pl_any_s: ["N'importe quelle page, même peu connue.", 'Any page, even a little-known one.'],
    pl_share: ['{0} sur 10', '{0} in 10'], pl_one: ['Gardez au moins un choix.', 'Keep at least one choice.'], pl_saved: ["C'est enregistré.", 'Saved.'],
    pl_how: ["Les trois derniers se combinent. On compte les avis sans regarder ce qu'ils disent : l'ordre des cartes n'apprend rien sur le résultat. Il ne dépend ni de vos notes, ni de votre âge, ni de votre sexe. Personne d'autre ne voit ce réglage.", 'The last three can be combined. We count the ratings without looking at what they say: the order of the cards tells nothing about the result. It does not depend on your ratings, your age or your sex. Nobody else sees this setting.'],
    pl_go: ['Voir mes cartes', 'See my cards'],
    dk_write: ['Commenter', 'Comment'], c_done: ['Commentaire publié', 'Comment published'], c_see: ['Voir', 'See'],
    need_one: ['Encore {0} note pour un premier résultat', '{0} more rating for a first result'], need_many: ['Encore {0} notes pour un premier résultat', '{0} more ratings for a first result'],
    need_s_one: ['Encore {0} note', '{0} more rating'], need_s_many: ['Encore {0} notes', '{0} more ratings'],
    split: ['Avis divisés', 'Divided'], waiting: ['En attente de résultat', 'Waiting for a result'],
    say_pos_one: ['{0} note sur {1} est positive.', '{0} of {1} ratings is positive.'], say_pos: ['{0} notes sur {1} sont positives.', '{0} of {1} ratings are positive.'],
    say_neg_one: ['{0} note sur {1} est négative.', '{0} of {1} ratings is negative.'], say_neg: ['{0} notes sur {1} sont négatives.', '{0} of {1} ratings are negative.'],
    say_neu_one: ['{0} note sur {1} est neutre.', '{0} of {1} ratings is neutral.'], say_neu: ['{0} notes sur {1} sont neutres.', '{0} of {1} ratings are neutral.'],
    say_mix: ['Pas de majorité : {0} en positif, {1} en neutre, {2} en négatif.', 'No majority: {0} positive, {1} neutral, {2} negative.'],
    say_split: ['Note du milieu : {0}. {1} en négatif, {2} en positif : les deux groupes atteignent le seuil de 40 %.', 'Middle rating: {0}. {1} negative, {2} positive: both groups reach the 40% threshold.'],
    say_half: ['Autant de notes négatives que de positives : {0} de chaque côté.', 'As many negative ratings as positive ones: {0} on each side.'],
    res_who: ['Ce sont les avis des personnes qui ont noté ici, pas ceux de toute la population.', 'These are the opinions of the people who rated here, not of the whole population.'],
    evo_t: ["L'évolution des avis", 'How opinions changed'], evo_day: ['Jour', 'Day'], evo_week: ['Semaine', 'Week'], evo_month: ['Mois', 'Month'], evo_year: ['Année', 'Year'],
    evo_ago_day: ['Il y a un jour', 'A day ago'], evo_ago_week: ['Il y a une semaine', 'A week ago'], evo_ago_month: ['Il y a un mois', 'A month ago'], evo_ago_year: ['Il y a un an', 'A year ago'],
    evo_now: ['Maintenant', 'Now'], evo_pos: ['{0} de notes positives', '{0} positive ratings'], evo_neg: ['{0} de négatives', '{0} negative'],
    evo_that: ['Partagé le {0}', 'Shared on {0}'],
    evo_slide: ["Revoir l'avis à un instant", 'See the opinion at a given moment'], evo_tip: ["Glissez sur la courbe pour revoir l'avis à un instant T.", 'Slide along the curve to see the opinion at any moment.'],
    evo_how: ['La courbe suit les nouvelles notes, à partir de {0} notes sur le sujet.', 'The curve follows new ratings, from {0} ratings on the topic.'],
    evo_none: ["Pas encore d'évolution à montrer. La courbe se dessinera à mesure que les notes arrivent.", 'No change to show yet. The curve will draw itself as ratings come in.'],
    calc: ['Voir le calcul', 'See how it is worked out'], res_even: ["S'il y a deux notes au milieu, on garde la plus basse.", 'If two ratings are in the middle, the lower one is kept.'],
    split_how: ['On dit « avis divisés » quand au moins 4 notes sur 10 sont négatives et au moins 4 sur 10 sont positives.', 'We say "divided" when at least 4 ratings in 10 are negative and at least 4 in 10 are positive.'],
    half_how: ['Ici, une moitié des notes est négative et l\'autre positive : aucune note du milieu ne parle pour tous. La plus basse des deux est « {0} ».', 'Here, half of the ratings are negative and half are positive: no rating in the middle speaks for everyone. The lower of the two is "{0}".'],
    wait_t: ['Pas encore de résultat', 'No result yet'], wait_why: ['Il faut au moins {0} notes pour afficher un résultat : avec moins, on verrait ce que chacun a répondu.', 'At least {0} ratings are needed to show a result: with fewer, you could see what each person answered.'],
    secret: ['Aucun autre membre ne voit votre note. Elle est comptée avec celles des autres.', "No other member sees your rating. It is counted with everyone else's."],
    rank_how_t: ['Comment est fait ce classement ?', 'How is this ranking made?'],
    rank_how: ["Pour chaque sujet, on range les notes de la plus basse à la plus haute. Celle du milieu donne l'avis général ; s'il y en a deux au milieu, on garde la plus basse. « Les mieux jugées » classe les pages selon cet avis. À égalité, on retire à chacun une note du milieu et on compare de nouveau, autant de fois qu'il le faut ; puis on regarde le nombre de notes. Il faut au moins {0} notes pour être classé.", 'For each topic, the ratings are lined up from the lowest to the highest. The one in the middle gives the general opinion; if two are in the middle, the lower one is kept. "Best judged" ranks pages by that opinion. When tied, one middle rating is removed from each and they are compared again, as many times as needed; then we look at the number of ratings. A topic needs at least {0} ratings to be ranked.'],
    dk_how: ['Noter une carte', 'Rating a card'], dk_1: ['Touchez un visage, ou glissez la carte : à droite, une note positive ; à gauche, une note négative.', 'Tap a face, or swipe the card: right for a positive rating, left for a negative one.'], dk_2: ['Glissez un peu pour 0, plus loin pour ±3, plus loin encore pour ±10.', 'Swipe a little for 0, further for ±3, further still for ±10.'], dk_3: ["Vers le haut : « Pas d'avis ».", 'Up: “No opinion”.'], last_none: ['Pas encore de note', 'No rating yet'], dk_undo: ["Revenir à la carte d'avant", 'Back to the previous card'],
    dk_rank: ['Voir le classement', 'See the ranking'],
    so: ['Trier', 'Sort'], so_median: ['Les mieux jugées', 'Best judged'], so_low: ['Les moins bien jugées', 'Worst judged'], so_median_m: ['Les mieux jugés', 'Best judged'], so_low_m: ['Les moins bien jugés', 'Worst judged'], so_new: ['En ce moment (7 jours)', 'Trending now (7 days)'], so_score: ['Score pop', 'Pop score'], so_n: ['Les plus notées', 'Most rated'], so_n_m: ['Les plus notés', 'Most rated'],
    info_rank_t: ['Qui a noté ?', 'Who rated?'], rank_who_p: ['Avis de tous les participants ayant noté chaque personnalité.', 'Opinions of all participants who rated each public figure.'], rank_who_t: ['Avis de tous les participants ayant noté chaque sujet.', 'Opinions of all participants who rated each topic.'],
    rank_whole: ["Les notes portent sur la personne entière, pas sur l'un de ses métiers : une personnalité qui a deux rôles paraît dans les deux classements, avec les mêmes notes.", 'Ratings are about the whole person, not about one of their jobs: someone with two roles appears in both rankings, with the same ratings.'],
    rk_rest: ['Autres pages', 'Other pages'], rk_open: ['Explorer', 'Explore'], rk_res_one: ['{0} résultat', '{0} result'], rk_res: ['{0} résultats', '{0} results'], rk_wait: ['{0} en attente', '{0} waiting'], rk_more: ['Voir la suite', 'See more'],
    rank_go_p: ['Noter ces personnalités', 'Rate these public figures'], rank_go_t: ['Noter ces sujets', 'Rate these topics'], rank_deck: ['Vos cartes : {0}', 'Your cards: {0}'],
    see_all: ['Tout voir ({0})', 'See all ({0})'], rank_none: ['Pas encore assez de résultats pour établir un classement.', 'Not enough results yet to make a ranking.'], rank_go: ['Noter le premier', 'Be the first to rate'],
    swipe_hint: ['Pour noter une ligne, glissez un peu pour 0, plus loin pour ±3 ou ±10. À droite positif, à gauche négatif.', 'To rate a row, swipe a little for 0, further for ±3 or ±10. Right is positive, left is negative.'],
    w_new: ['+{0} cette semaine', '+{0} this week'], w_score: ['Score pop {0}', 'Pop score {0}'],
    res_what: ['Ce que les gens en pensent', 'What people think'], opinion_col: ['Avis général', 'General opinion'],
    res_how: ["On range toutes les notes, de la plus basse à la plus haute. Celle du milieu donne l'avis général : c'est la médiane.", 'Line up all the ratings, from the lowest to the highest. The one in the middle gives the general opinion: it is the median.'],
    res_score_how: ['toutes les notes additionnées', 'all the ratings added up'], res_avg_how: ['la note moyenne, de −10 à +10', 'the average rating, from −10 to +10'],
    news_sub: ['Vous pouvez être en désaccord avec un article et le mettre à la Une.', 'You can disagree with an article and put it on the front page.'],
    to_pub: ['La Une publique', 'The public front page'], propose: ['Proposer', 'Suggest'], filter_b: ['Filtrer', 'Filter'],
    vw_t: ['Les vues de la Une', 'The views of the front page'], vw_go: ['Choisir une autre vue de la Une', 'Choose another view of the front page'],
    vw_top: ['Le choix des lecteurs', "The readers' choice"],
    vw_top_s: ['Les articles retenus et les propositions à départager.', 'The articles chosen, and the suggestions still to decide.'],
    vw_heat_s: ['Les articles qui font le plus réagir depuis {0} jours.', 'The articles with the most reactions in the last {0} days.'],
    vw_recent_s: ['Les articles par ordre de partage.', 'The articles in the order they were shared.'], fh_prop: ['Articles proposés', 'Suggested articles'],
    fh_prop_s: ['Quels articles méritent la Une ?', 'Which articles deserve the front page?'],
    fh_rank_s: ['Classement des {0} derniers jours', 'Ranking over the last {0} days'], fh_recent_s: ['Du plus récent au plus ancien', 'From the latest to the oldest'],
    fh_mine: ['Ma sélection', 'My selection'], fh_mine_s: ['Les derniers articles partagés', 'The latest shared articles'],
    n_top: ['À la Une des lecteurs', "The readers' top story"], n_top_sec: ['En tête : {0}', 'Leading: {0}'],
    n_rest: ['Propositions à départager', 'Suggestions still to decide'],
    info_recent: ['Le premier article est le dernier partagé sur Opidia. La date de publication du journal peut être différente.', 'The first article is the latest one shared on Opidia. The newspaper may have published it on another date.'],
    info_recent_t: ['Derniers partages', 'Latest shares'], m_topic: ['Sujet : {0}', 'Topic: {0}'], m_same: ['Le même événement : {0}', 'The same event: {0}'],
    dest: ['Destination : <b>La Une publique</b>', 'Destination: <b>the public front page</b>'],
    dest_s: ['Tout le monde pourra lire cet article.', 'Everyone will be able to read this article.'],
    dest_c: ['Le proposer plutôt à un groupe', 'Suggest it to a group instead'],
    n_recent: ['Derniers partages', 'Latest shares'], about: ['Sur', 'About'],
    in_: ['Où chercher', 'Where to search'], in_all: ['Opidia', 'Opidia'], in_wiki: ['Wikipédia', 'Wikipedia'], in_links: ['Presse', 'Press'], in_posts: ['Posts', 'Posts'], in_blogs: ['Blogue', 'Blog'],
    find_all: ['Chercher sur Opidia', 'Search Opidia'], find_wiki: ['Chercher sur Wikipédia', 'Search Wikipedia'], find_links: ['Chercher dans la presse', 'Search the press'], find_posts: ['Chercher dans les posts', 'Search posts'], find_blogs: ['Chercher dans le blogue', 'Search the blog'],
    find_how_all: ['Un sujet, une personnalité, un article, un post : tapez au moins deux lettres.', 'A topic, a public figure, an article, a post: type at least two letters.'], find_how_links: ['Les articles de presse que les gens ont partagés.', 'The press articles people have shared.'],
    find_how_wiki: ['Les sujets à noter : presque toutes les pages de Wikipédia.', 'Topics to rate: almost any Wikipedia page.'], find_how_posts: ['Les avis en quelques lignes.', 'Opinions in a few lines.'], find_how_blogs: ['Les textes longs.', 'Long posts.'],
    find_lang: ['Langue de Wikipédia', 'Wikipedia language'], s_wiki: ['Sujets à noter', 'Topics to rate'], s_more: ['Voir plus de sujets', 'See more topics'],
    o_none: ['Rien trouvé pour cette recherche.', 'Nothing found for this search.'], o_none_all: ["Aucun article, post ou texte long pour cette recherche.", 'No article, post or long post for this search.'],
    m_polls: ['Des entreprises et des institutions demandent votre avis.', 'Companies and institutions ask for your opinion.'], m_town: ['Des questions à décider ensemble, entre habitants.', 'Questions to decide together, among residents.'],
    m_settings: ['Vos cartes à noter, vos journaux.', 'Your cards to rate, your newspapers.'],
    fab: ["La Fabrique d'Opidia", 'The Opidia Workshop'], m_fab: ['Décider avec nous de ce que deviendra Opidia.', 'Decide with us what Opidia will become.'], m_fab_one: ['{0} nouveauté depuis votre dernière visite.', '{0} new item since your last visit.'], m_fab_n: ['{0} nouveautés depuis votre dernière visite.', '{0} new items since your last visit.'],
    pioneer: ['Pionnier', 'Pioneer'],
    fab_debate: ['Débat', 'Debate'], fab_lab: ['Laboratoire', 'Lab'], fab_decisions: ['Décisions', 'Decisions'], fab_log: ['Coulisses', 'Backstage'],
    fab_sub: ['Le forum des pionniers', 'The pioneers\' forum'], fab_in1: ['Nous avons écrit un manifeste. À nous, désormais, de lui donner vie ensemble.', 'We have written a manifesto. Now it is up to us to bring it to life together.'], fab_in2: ["Certaines convictions sont fondatrices. Tout le reste mérite d'être discuté, y compris les idées auxquelles nous sommes le plus attachés.", 'Some convictions are founding ones. Everything else deserves to be discussed, including the ideas we are most attached to.'], fab_in3: ['Vous êtes les premiers à pouvoir les remettre en question.', 'You are the first who can call them into question.'],
    fab_lab_s: ['Essayer les nouvelles fonctionnalités en avant-première.', 'Try new features before everyone else.'], fab_decisions_s: ['Les propositions retenues, reportées ou écartées, et pourquoi.', 'The proposals kept, postponed or dropped, and why.'], fab_log_s: ["Suivre les avancées de l'équipe, humains et IA.", 'Follow the progress of the team, humans and AI.'],
    fab_me: ['Vous faites partie des {0} pionniers : vous ouvrez des discussions, vous proposez et vous notez.', 'You are one of the {0} pioneers: you open discussions, you propose and you rate.'], fab_not: ['Tout le monde note ici. Proposer et discuter est réservé aux {0} pionniers, le temps de la construction.', 'Everyone rates here. Proposing and discussing is for the {0} pioneers, while Opidia is being built.'],
    fab_keep: ["Votre place est gardée jusqu'au {0}. Chaque avis, commentaire ou ▲ la prolonge de deux semaines.", 'Your place is kept until {0}. Every opinion, comment or ▲ extends it by two weeks.'], fab_over: ['Vous n\'avez rien apporté depuis deux semaines : votre place ira au prochain qui attend. Un avis suffit pour la garder.', 'You have not brought anything for two weeks: your place will go to the next person waiting. One opinion is enough to keep it.'],
    fab_next: ['Après deux semaines sans avis, commentaire ni ▲, une place passe au suivant. Participez, et la prochaine peut être la vôtre.', 'After two weeks without an opinion, a comment or a ▲, a place goes to the next person. Take part, and the next one can be yours.'], fab_lost: ['Votre place est passée au suivant, après deux semaines sans avis, commentaire ni ▲. Participez, et la prochaine peut être la vôtre.', 'Your place went to the next person, after two weeks without an opinion, a comment or a ▲. Take part, and the next one can be yours.'],
    fab_left_one: ['Il reste {0} place de pionnier. Donnez un premier avis pour la prendre.', '{0} pioneer place left. Give a first opinion to take it.'], fab_left_n: ['Il reste {0} places de pionnier. Donnez un premier avis pour prendre la vôtre.', '{0} pioneer places left. Give a first opinion to take yours.'],
    th_experience: ["L'expérience Opidia", 'The Opidia experience'], th_count: ['Le droit de compter', 'The right to count'], th_debate: ['La qualité du débat', 'The quality of the debate'], th_ai: ['MyIA, une intelligence à soi', 'MyAI, an intelligence of your own'], th_independence: ["L'indépendance d'Opidia", "Opidia's independence"],
    pl_1: ['Le droit de compter', 'The right to count'], pl_2: ['Le jugement majoritaire', 'Majority judgment'], pl_3: ['Une personne, une voix', 'One person, one voice'], pl_4: ["Le droit à l'anonymat", 'The right to anonymity'], pl_5: ['La souveraineté cognitive', 'Cognitive sovereignty'], pl_6: ['Une intelligence à soi', 'An intelligence of your own'], pl_7: ['Le droit de vérifier', 'The right to verify'], fab_pillar: ['Dans les sept piliers :', 'In the seven pillars:'],
    fab_week: ['La question de la semaine', 'Question of the week'], fab_until: ["jusqu'au {0}", 'until {0}'], fab_themes: ['Les cinq axes', 'The five areas'], fab_all_q: ['Voir tout : {0}', 'See all: {0}'], fab_q_one: ['{0} question', '{0} question'], fab_q_n: ['{0} questions', '{0} questions'], fab_t_one: ['{0} discussion', '{0} discussion'], fab_t_n: ['{0} discussions', '{0} discussions'],
    fab_open: ['Ouvrir une discussion', 'Open a discussion'], fab_open_s: ['Un sujet à part, ouvert par vous. Une idée mûre pourra y devenir une proposition, que tout le monde note.', 'A separate topic, opened by you. A ripe idea can become a proposal there, for everyone to rate.'], fab_theme: ["L'axe", 'The area'], fab_ot: ['Le sujet', 'The topic'], fab_ot_ph: ["Par exemple : l'architecture de MyIA", 'For example: the architecture of MyAI'], fab_ob: ['Votre premier message', 'Your first message'], fab_open_go: ['Ouvrir', 'Open'], fab_open_ok: ['La discussion est ouverte', 'The discussion is open'],
    fab_qs: ["Les questions de l'équipe", "The team's questions"], fab_ts: ['Les discussions', 'Discussions'], fab_ts_none: ['Aucune discussion pour le moment.', 'No discussion for now.'], fab_ts_first: ['Aucune discussion pour le moment. Ouvrez la première !', 'No discussion for now. Open the first one!'], fab_ripe: ['Les propositions', 'Proposals'], fab_ripe_s: ['Une idée est mûre ? Proposez-la : tout le monde pourra la noter.', 'Is an idea ripe? Propose it: everyone will be able to rate it.'], fab_t_gone: ['Discussion supprimée par son auteur', 'Discussion deleted by its author'],
    fab_go_one: ['Noter {0} proposition', 'Rate {0} proposal'], fab_go_n: ['Noter {0} propositions', 'Rate {0} proposals'], fab_see_one: ['Voir la proposition', 'See the proposal'], fab_see_n: ['Voir les {0} propositions', 'See the {0} proposals'], fab_go_put: ['Proposer une réponse', 'Propose an answer'], fab_go_see: ['Ouvrir la question', 'Open the question'],
    fab_p_none: ['Aucune proposition', 'No proposal'], fab_p_one: ['{0} proposition', '{0} proposal'], fab_p_n: ['{0} propositions', '{0} proposals'], fab_top: ['En tête :', 'Leading:'], fab_todo_n: ['{0} à noter', '{0} to rate'],
    fab_from: ['Manifeste', 'Manifesto'], fab_from_s: ['Une question du manifeste.', 'A question from the manifesto.'], fab_from_go: ['Lire le passage', 'Read the passage'], fab_ch: ['La charte fondatrice ajoute :', 'The founding charter adds:'], fab_ch_go: ['Lire la charte', 'Read the charter'], fab_fr: ['(en français)', '(in French)'],
    fab_free: ["L'équipe demande votre avis. Elle dira ce qu'elle en fait, et pourquoi.", 'The team asks for your opinion. It will say what it does with it, and why.'], fab_bound: ["L'équipe s'engage à suivre la proposition la mieux jugée.", 'The team commits to following the best judged proposal.'],
    fab_rules: ['Qui décide, et à quelles conditions ?', 'Who decides, and on what terms?'],
    fab_r1: ['Qui propose ?', 'Who proposes?'], fab_a1: ['Les {0} pionniers, le temps de la construction. Après deux semaines sans avis, commentaire ni ▲, une place passe au suivant.', 'The {0} pioneers, while Opidia is being built. After two weeks without an opinion, a comment or a ▲, a place goes to the next person.'], fab_r2: ['Qui note ?', 'Who rates?'], fab_a2: ["Tout le monde. Une personne, une note : celle d'un pionnier ne compte pas plus.", "Everyone. One person, one rating: a pioneer's does not count for more."],
    fab_r3: ["Qu'est-ce qui passe devant ?", 'What comes first?'], fab_a3: ["La proposition la mieux jugée, celle dont la note du milieu est la plus haute. C'est la méthode de tous les résultats d'Opidia.", 'The best judged proposal, the one with the highest middle rating. It is the method behind every result on Opidia.'], fab_r4: ["Jusqu'à quand ?", 'Until when?'], fab_a4: ["Vous pouvez changer votre note jusqu'à la réponse de l'équipe.", 'You can change your rating until the team answers.'],
    fab_r5: ["Et s'il y a trop peu de notes ?", 'What if there are too few ratings?'], fab_a5: ['Pas de résultat avant {0} notes.', 'No result before {0} ratings.'], fab_r6: ['Qui a le dernier mot ?', 'Who has the last word?'], fab_a8: ["Un pionnier peut aussi ouvrir une discussion à part dans un axe, sans attendre une question de l'équipe.", 'A pioneer can also open a separate discussion in an area, without waiting for a question from the team.'], fab_a6: ["L'équipe répond, et la page montre si elle suit l'avis collectif. Elle peut aussi s'engager d'avance à le suivre : la question le dit alors.", 'The team answers, and the page shows whether it follows the collective opinion. It can also commit in advance to follow it: the question then says so.'],
    fab_r7: ["Qu'est-ce qui ne se décide pas ici ?", 'What is not decided here?'], fab_a7: ['Les convictions fondatrices du manifeste. On décide ici comment les tenir. Tout le reste se discute.', 'The founding convictions of the manifesto. Here we decide how to hold them. Everything else is open to discussion.'],
    fab_todo: ['À noter', 'To rate'], fab_rank: ['Le classement', 'The ranking'], fab_rank_s: ['La mieux jugée est devant.', 'The best judged comes first.'], fab_rank_no: ["Une proposition y entre à partir de {0} notes.", 'A proposal enters it from {0} ratings.'], fab_more: ['En attente de notes', 'Waiting for ratings'],
    fab_put: ['Votre proposition', 'Your proposal'], fab_put_ph: ['Commencez par un verbe : ajouter, changer, retirer…', 'Start with a verb: add, change, remove…'], fab_put_n: ['Faire une proposition', 'Make a proposal'], fab_put_go: ['Proposer', 'Propose'], fab_put_ok: ["C'est proposé. Les autres peuvent la noter.", 'Proposed. Others can now rate it.'], fab_i_none: ['Aucune proposition pour le moment.', 'No proposal for now.'], fab_i_first: ['Aucune proposition pour le moment. Écrivez la première !', 'No proposal for now. Write the first one!'],
    fab_word: ['Votre message', 'Your message'], fab_word_go: ['Publier', 'Post'], fab_word_ok: ['Message publié', 'Message posted'], fab_a_none: ['Aucun message', 'No message'], fab_a_one: ['{0} message', '{0} message'], fab_a_n: ['{0} messages', '{0} messages'], fab_talk: ['La discussion', 'Discussion'], fab_first: ['Pas encore de message.', 'No message yet.'],
    fab_team: ["L'équipe d'Opidia", 'The Opidia team'], fab_rate: ['Votre note', 'Your rating'], fab_rated: ["Vous avez noté. Vous pouvez changer jusqu'à la réponse de l'équipe.", 'You have rated. You can change it until the team answers.'], fab_same: ["Une personne, une note. Celle d'un pionnier ne compte pas plus.", "One person, one rating. A pioneer's does not count for more."], fab_change: ['Changer ma note', 'Change my rating'],
    fab_all: ["L'avis collectif", 'The collective opinion'], fab_no: ['n° {0} sur {1}', 'no. {0} of {1}'], fab_kept: ['Retenue', 'Kept'], fab_later: ['Reportée', 'Postponed'], fab_dropped: ['Écartée', 'Dropped'], fab_done: ['En place', 'In place'], fab_why: ["La réponse de l'équipe", "The team's answer"], fab_gone: ['Proposition supprimée par son auteur', 'Proposal deleted by its author'],
    fab_st1: ['Proposée', 'Proposed'], fab_st2: ['Notée', 'Rated'], fab_st3: ['Réponse', 'Answer'], fab_st4: ['En place', 'In place'], fab_st5: ['Vérifiée', 'Checked'], fab_path: ['Le chemin de la proposition', 'The path of the proposal'],
    fab_wait: ["L'avis collectif est connu. L'équipe doit répondre.", 'The collective opinion is known. The team owes an answer.'], fab_yes: ["L'équipe suit l'avis collectif.", 'The team follows the collective opinion.'], fab_nope: ["L'équipe ne suit pas l'avis collectif.", 'The team does not follow the collective opinion.'], fab_broke: ["Elle s'était engagée à le suivre.", 'It had committed to follow it.'], fab_few: ["L'équipe a répondu avant qu'il y ait assez de notes pour un avis collectif.", 'The team answered before there were enough ratings for a collective opinion.'],
    fab_due: ['Prévu pour le {0}.', 'Planned for {0}.'], fab_due_1: ["D'abord annoncé pour le {0}.", 'First announced for {0}.'], fab_late: ['La date est passée.', 'The date has passed.'],
    fab_check: ["C'est en place. Est-ce bien ce qui avait été décidé ?", 'It is in place. Is it what had been decided?'], fab_ok: ['Oui', 'Yes'], fab_ko: ['Non', 'No'], fab_ck_n: ['{0} personnes sur {1} disent oui.', '{0} people out of {1} say yes.'], fab_ck_one: ['Encore {0} réponse avant de montrer le résultat.', '{0} more answer before showing the result.'], fab_ck_more: ['Encore {0} réponses avant de montrer le résultat.', '{0} more answers before showing the result.'], fab_ck_ok: ['Merci, votre réponse compte.', 'Thank you, your answer counts.'],
    fab_fix: ['Proposer une version corrigée', 'Propose a corrected version'], fab_fix_s: ["La discussion a fait avancer l'idée ? Une version corrigée se note à nouveau : les notes de celle-ci ne la suivent pas.", 'Has the discussion moved the idea forward? A corrected version is rated afresh: the ratings of this one do not follow it.'], fab_fix_of: ['Version corrigée de :', 'Corrected version of:'], fab_fix_to: ['Une version corrigée existe :', 'A corrected version exists:'],
    fab_d_none: ["Aucune réponse pour le moment. Chaque proposition retenue, reportée ou écartée s'affichera ici, avec la raison.", 'No answer for now. Every proposal kept, postponed or dropped will appear here, with the reason.'], fab_l_none: ['Rien pour le moment.', 'Nothing for now.'], fab_waiting: ["En attente de l'équipe", 'Waiting for the team'], fab_answers: ["Les réponses de l'équipe", "The team's answers"], fab_follow_1: ["L'équipe a suivi l'avis collectif {0} fois sur {1}.", 'The team followed the collective opinion {0} out of {1} times.'],
    fab_lab_3: ['MyIA est ouverte à l\'essai.', 'MyAI is open for testing.'], fab_lab_4: ["Elle vous propose jusqu'à trois idées pour sortir à Paris ou écouter un livre, et vous dit pourquoi. Essayez-la, puis décidez avec nous de ses règles.", 'It suggests up to three ideas for going out in Paris or listening to a book, and tells you why. Try it, then decide its rules with us.'], fab_lab_try: ['Essayer MyIA', 'Try MyAI'],
    fab_lab_1: ["MyIA est à l'essai chez les pionniers.", 'MyAI is being tested by the pioneers.'], fab_lab_2: ['Vous pouvez en voir un aperçu, et décider avec nous de ses règles.', 'You can see a preview, and decide on its rules with us.'], fab_lab_go: ["Voir l'aperçu de MyIA", 'See the MyAI preview'], fab_lab_q: ['Décider de ses règles', 'Decide on its rules'], fab_lab_new: ['En place : à vous de vérifier', 'In place: yours to check'],
    fab_badge: ['Montrer mon badge « Pionnier »', 'Show my "Pioneer" badge'], fab_badge_s: ["Vous êtes le pionnier n° {0}, un numéro que vous seul voyez. Le badge ne donne aucun poids de plus à vos avis.", 'You are pioneer no. {0}, a number only you can see. The badge gives your opinions no extra weight.'],
    e_pioneers: ['Seuls les pionniers écrivent ici.', 'Only pioneers write here.'], e_idea_closed: ["L'équipe a déjà répondu à cette proposition.", 'The team has already answered this proposal.'], e_theme: ['Choisissez un axe.', 'Choose an area.'], e_heading_empty: ["Écrivez d'abord le sujet.", 'Write the topic first.'], e_heading_long: ['Le sujet est trop long.', 'The topic is too long.'], e_not_done: ["Cette proposition n'est pas encore en place.", 'This proposal is not in place yet.'], e_item: ["Cet élément n'existe plus.", 'This item no longer exists.'],
    in_t: ["Ajouter à l'écran d'accueil", 'Add to Home Screen'], in_t_pc: ["Ajouter à l'ordinateur", 'Add to this computer'], in_s: ["Opidia s'ouvrira comme une app.", 'Opidia will open like an app.'], in_go: ['Ajouter', 'Add'], in_ok: ['Opidia est ajoutée', 'Opidia is added'], in_copy: ["Copier l'adresse", 'Copy the address'],
    in_i1: ['Touchez « Partager »', 'Tap "Share"'], in_i1_s: ["Vous ne le voyez pas ? Touchez d'abord les trois points.", 'Not there? Tap the three dots first.'], in_i2: ["Choisissez « Sur l'écran d'accueil »", 'Choose "Add to Home Screen"'], in_i2_s: ["C'est plus bas dans la liste.", 'It is further down the list.'], in_i3: ['Touchez « Ajouter »', 'Tap "Add"'],
    in_i_k: ["À la première ouverture, connectez-vous une fois, comme d'habitude.", 'The first time you open it, sign in once, as usual.'],
    in_a1: ['Ouvrez le menu du navigateur', 'Open the browser menu'], in_a1_s: ['Les trois points, ou les trois traits.', 'The three dots, or the three lines.'], in_a2: ["Choisissez « Ajouter à l'écran d'accueil »", 'Choose "Add to Home screen"'], in_a2_s: ["Ou « Installer l'application ».", 'Or "Install app".'], in_a3: ['Confirmez', 'Confirm'],
    in_m1: ['Ouvrez le menu « Fichier » de Safari', 'Open the "File" menu of Safari'], in_m2: ['Choisissez « Ajouter au Dock »', 'Choose "Add to Dock"'],
    in_x: ["Vous lisez Opidia dans une autre app. Pour l'ajouter, ouvrez la même adresse dans Safari ou Chrome.", 'You are reading Opidia inside another app. To add it, open the same address in Safari or Chrome.'],
    fb: ['Votre avis sur Opidia', 'Your feedback on Opidia'], m_feedback: ['Une idée, un problème : dites-le-nous.', 'An idea, a problem: tell us.'],
    soon: ['Un jour sur Opidia', 'One day on Opidia'], soon_debate: ['Débat différé', 'Slow debate'], soon_affinity: ['Affinité', 'Affinity'],
    soon_debate_t: ["Sur un plateau télé, on se coupe la parole et la formule choc l'emporte. Sur Opidia, chacun enregistrera sa vidéo à distance et répondra à l'autre sans être coupé, avec le temps de réfléchir. À la fin, le débat sera rassemblé et publié.", 'On a TV set, people cut each other off and the punchline wins. On Opidia, each person will record a video from wherever they are and answer the other without being interrupted, with time to think. At the end, the debate will be put together and published.'],
    soon_affinity_t: ["Si vous l'activez, vous retrouverez des personnes qui ont exactement les mêmes opinions que vous.", 'If you turn it on, you will find people who have exactly the same opinions as you.'],
    fb_t: ["La plateforme vient de naître, et c'est vous qui la façonnez, dans le cadre {0}.", 'The platform has just been born, and you are the ones shaping it, within {0}.'], fb_man: ['du manifeste', 'the manifesto'],
    fb_kind: ['De quoi s\'agit-il ?', 'What is it about?'], fb_idea: ['Une idée', 'An idea'], fb_problem: ['Un problème', 'A problem'], fb_other: ['Autre chose', 'Something else'],
    fb_text: ['Votre message', 'Your message'], fb_ph: ['Ce qui vous plaît, ce qui vous manque, ce qui ne marche pas…', 'What you like, what you miss, what does not work…'],
    fb_who: ["Votre message arrive à l'équipe d'Opidia, sans votre pseudonyme.", 'Your message reaches the Opidia team, without your pseudonym.'], fb_send: ['Envoyer', 'Send'],
    fb_ok: ['Merci !', 'Thank you!'], fb_ok2: ['Votre message est arrivé.', 'Your message has arrived.'], fb_more: ['Écrire un autre message', 'Write another message'],
    e_kind: ["Dites d'abord de quoi il s'agit.", 'First say what it is about.'], e_feedback_many: ["Vous avez envoyé beaucoup de messages aujourd'hui. Revenez demain !", 'You have sent many messages today. Come back tomorrow!'], language: ['Langue', 'Language'],
    s_people: ['Personnes', 'People'], s_links: ['Articles de presse', 'Press articles'], s_posts: ['Posts', 'Posts'], s_blogs: ['Textes longs', 'Long posts'],
    finding: ['Recherche…', 'Searching…'], find_none: ['Aucune page Wikipédia trouvée.', 'No Wikipedia page found.'],
    find_down: ['Wikipédia ne répond pas. Réessayez dans un instant.', 'Wikipedia is not answering. Try again in a moment.'],
    opening: ['Ouverture…', 'Opening…'], loading: ['Chargement…', 'Loading…'],
    politics: ['Politique', 'Politics'], sports: ['Sport', 'Sports'], culture: ['Culture', 'Culture'], society: ['Société', 'Society'],
    economy: ['Économie', 'Economy'], environment: ['Environnement', 'Environment'], science: ['Sciences et techno', 'Science and tech'], health: ['Santé', 'Health'], places: ['Lieux', 'Places'],
    sort: ['Trier par', 'Sort by'],
    recent: ['Récents', 'Recent'], top: ['Les plus poussés ▲', 'Most pushed ▲'],
    n_rating: ['{0} note', '{0} rating'], n_ratings: ['{0} notes', '{0} ratings'], rated: ['✓ Noté', '✓ Rated'], given: ['Ma note : <b>{0}</b>', 'My rating: <b>{0}</b>'], sending: ['Envoi…', 'Sending…'], unsaved: ['Pas enregistré', 'Not saved'],
    lv0: ['Très négatif', 'Very negative'], lv1: ['Négatif', 'Negative'], lv2: ['Neutre', 'Neutral'], none: ["Pas d'avis", 'No opinion'],
    none_one: ['{0} personne a répondu «\u00a0Pas d\'avis\u00a0».', '{0} person answered "No opinion".'], none_many: ['{0} personnes ont répondu «\u00a0Pas d\'avis\u00a0».', '{0} people answered "No opinion".'],
    none_how: ["Cette réponse ne compte pas dans l'avis général.", 'This answer does not count in the general opinion.'], lv3: ['Positif', 'Positive'], lv4: ['Très positif', 'Very positive'],
    sv: ['{0} · {1} enregistré', '{0} · {1} saved'], sv_card: ['{0} enregistré', '{0} saved'], sv_none: ["« Pas d'avis » · enregistré", '“No opinion” · saved'],
    op_one: ['{0} avis', '{0} rating'], op_many: ['{0} avis', '{0} ratings'], op_need_one: ['Encore {0} avis pour découvrir le résultat', '{0} more rating to see the result'], op_need_many: ['Encore {0} avis pour découvrir le résultat', '{0} more ratings to see the result'],
    undo: ['Retirer', 'Undo'], removed: ['Note retirée', 'Rating removed'],
    back: ['← Retour', '← Back'], on_wiki: ['Lire sur Wikipédia', 'Read on Wikipedia'], sum_more: ['Voir plus', 'See more'], sum_less: ['Voir moins', 'See less'], photo: ['Auteur et licence de la photo', 'Photo author and licence'],
    your_rating: ['Votre note', 'Your rating'], you_rated: ['Vous avez noté ce sujet.', 'You have rated this topic.'], again: ['Changer ma note', 'Change my rating'], unrate: ['Retirer ma note', 'Remove my rating'],
    results: ['Les résultats', 'The results'], no_result: ["Pas encore de note. La première sera la vôtre ?", 'No rating yet. Will yours be the first?'],
    pop: ['Score pop', 'Pop score'], avg: ['Moyenne', 'Average'], median: ['Médiane', 'Median'], ratings: ['Notes', 'Ratings'],
    by_sex: ['Sexe', 'Sex'], by_age: ['Âge', 'Age'], by_country: ['Nationalité', 'Nationality'],
    /* Les lignes courtes suivies d'un « i » (tip) : l'explication entière est dans la fenêtre */
    swipe_s: ['Glissez une ligne pour la noter', 'Swipe a row to rate it'], f_lead_s: ['Choisissez qui vous voulez écouter.', 'Choose who you want to hear.'], land_s: ['Pays de votre nationalité déclarée', 'Country of the nationality you declared'],
    ai_s: ['Résumé écrit par une IA, qui peut se tromper', 'Summary written by an AI, which can be wrong'], no_title_s: ['{0} ne donne pas son titre : corrigez celui-ci.', '{0} does not give its title: correct this one.'],
    fab_pio: ['Les pionniers', 'The pioneers'], fab_keep_s: ["Votre place est gardée jusqu'au {0}.", 'Your place is kept until {0}.'], fab_not_s: ['Proposer et discuter : réservé aux {0} pionniers.', 'Proposing and discussing: for the {0} pioneers.'], fab_lost_s: ['Votre place est passée au suivant.', 'Your place went to the next person.'],
    everyone: ['Tout le monde', 'Everyone'], f_title: ['Filtrer les notes', 'Filter the ratings'], f_lead: ["La couleur annonce l'avis du groupe, le chiffre son nombre de notes.", "The colour tells the group's opinion, the figure its number of ratings."],
    f_all: ['Tous', 'All'], f_all_f: ['Toutes', 'All'], f_go: ['Valider', 'Apply'], f_clear: ['Retirer le filtre', 'Remove the filter'], f_less: ['Retirez un critère.', 'Remove one criterion.'],
    f_none: ["Le résultat s'affiche à partir de {0} notes.", 'The result shows from {0} ratings.'],
    F: ['Femme', 'Woman'], M: ['Homme', 'Man'], X: ['Autre', 'Other'], Fs: ['Femmes', 'Women'], Ms: ['Hommes', 'Men'], Xs: ['Autres', 'Others'], years: ['{0} ans', '{0} years old'],
    comments: ['Commentaires', 'Comments'], press: ['Presse', 'Press'],
    your_comment: ['Ajouter un commentaire…', 'Add a comment…'], your_reply: ['Écrire une réponse…', 'Write a reply…'], options: ["Plus d'options", 'More options'], shared_by: ['Partagé par', 'Shared by'], publish: ['Publier', 'Publish'], cancel: ['Annuler', 'Cancel'],
    no_comment: ['Pas encore de commentaire. Écrivez le premier !', 'No comment yet. Write the first one!'], no_press: ["Pas encore d'article.", 'No article yet.'],
    reply: ['Répondre', 'Reply'], report: ['Signaler', 'Report'], reported: ['Merci, c\'est signalé.', 'Thank you, it is reported.'], del: ['Supprimer', 'Delete'], del_sure: ['Supprimer pour de bon ?', 'Delete for good?'], deleted: ['Supprimé', 'Deleted'],
    gone: ['Commentaire supprimé', 'Comment deleted'], nobody: ['Compte supprimé', 'Deleted account'],
    ar_on_1: ['▲ Plus de place', '▲ More room'], ar_on_2: ['▼ Moins de place', '▼ Less room'], ar_off: ['Réaction annulée', 'Reaction cancelled'],
    own_react: ['Vous avez proposé cet article : ce sont les autres qui réagissent.', 'You suggested this article: it is for the others to react.'],
    wy_all: ["Tous les ▲ et les ▼ reçus depuis le partage de l'article.", 'All the ▲ and ▼ received since the article was shared.'],
    un_calc: ['Le calcul détaillé', 'The detailed calculation'],
    push_up: ['Pousser vers le haut', 'Push up'], push_down: ['Pousser vers le bas', 'Push down'], own_push: ['Les autres peuvent pousser ce que vous publiez', 'Others can push what you publish'],
    n_comment: ['{0} commentaire', '{0} comment'], n_comments: ['{0} commentaires', '{0} comments'], n_reply: ['{0} réponse', '{0} reply'], n_replies: ['{0} réponses', '{0} replies'],
    share: ['Proposer un article', 'Suggest an article'], share_url: ["Collez le lien de l'article", 'Paste the link of the article'], share_title: ["Titre de l'article", 'Title of the article'], shared: ['Article proposé', 'Article suggested'], known: ['Cet article est déjà là. Le voici.', 'This article is already here.'], known_go: ['Cet article est déjà là.', 'This article is already here.'], see: ['Le voir', 'See it'],
    sh_press: ['Un article d\'un média de la liste.', 'An article from a listed media outlet.'], sh_list: ['Voir la liste', 'See the list'],
    md_t: ['Les médias acceptés', 'Accepted media'], md_p: ['{0} médias, {1} pays et territoires. Être dans la liste ne donne aucune avance à la Une.', '{0} media outlets, {1} countries and territories. Being on the list gives no advantage on the front page.'],
    md_find: ['Un média, un pays, une adresse', 'A media outlet, a country, an address'], md_none: ['Rien de ce nom dans la liste.', 'Nothing by that name on the list.'], md_miss: ['Il en manque un ?', 'Is one missing?'], md_tell: ['Proposez-le', 'Suggest it'],
    your_town: ['Votre commune', 'Your town'], zip: ['Votre code postal', 'Your postal code'], town_find: ['Nous cherchons votre ville…', 'Looking for your town…'], town_none: ["Aucune commune de France n'a ce code postal.", 'No town in France has this postal code.'],
    town_pick: ['Votre ville', 'Your town'], town_choose: ['Choisir', 'Choose'], town_why: ["À titre indicatif : nous ne la vérifions pas, et les autres ne la voient pas.", 'For information only: we do not check it, and others never see it.'],
    town_change: ['Changer', 'Change'], town_clear: ['Effacer', 'Clear'], town_saved: ['Ville enregistrée', 'Town saved'], town_cleared: ['Ville effacée', 'Town cleared'],
    e_zip: ['Un code postal a cinq chiffres.', 'A postal code has five digits.'], e_town: ['Choisissez votre ville dans la liste.', 'Choose your town in the list.'], e_town_down: ["L'annuaire des communes ne répond pas. Réessayez un peu plus tard.", 'The list of towns is not answering. Try again a little later.'],
    about_t: ['Sujet (facultatif)', 'Topic (optional)'], about_s: ['Sujet', 'Topic'], about_ph: ['Chercher sur Wikipédia', 'Search Wikipedia'], about_why: ["L'article apparaîtra aussi sur la page de ce sujet.", 'The article will also appear on the page of this topic.'],
    about_change: ['Changer de sujet', 'Change topic'], about_go: ['Relier à un sujet à noter', 'Link to a topic to rate'], about_done: ['Sujet ajouté', 'Topic added'],
    e_about: ['Touchez un sujet dans la liste, ou effacez ce que vous avez tapé.', 'Tap a topic in the list, or clear what you typed.'],
    reading: ["On lit l'article…", 'Reading the article…'], no_title: ["{0} ne nous donne pas son titre. Celui-ci vient de l'adresse du lien, où les accents manquent : corrigez-le, ou recopiez le bon. Les autres verront qu'il vient de vous.", '{0} does not give us its title. This one comes from the address of the link, where accents are missing: correct it, or copy the right one. Others will see that it comes from you.'], no_title_2: ["{0} ne nous donne pas son titre. Recopiez-le ici. Les autres verront qu'il vient de vous.", '{0} does not give us its title. Copy it here. Others will see that it comes from you.'],
    tr_t: ['Traduit', 'Translated'], tr_o: ['Original', 'Original'], tr_go: ['Voir le titre du journal', "See the newspaper's title"], tr_back: ['Voir la traduction', 'See the translation'],
    typed: ['Titre proposé par un membre', 'Title suggested by a member'], typed_f: ["Titre recopié par le fondateur d'Opidia", 'Title copied by the founder of Opidia'], founder: ["le fondateur d'Opidia", 'the founder of Opidia'],
    feed_empty: ['Aucun post pour le moment. Ouvrez un sujet et écrivez le premier commentaire !', 'No post for now. Open a topic and write the first comment!'],
    feed_t: ['Votre avis, en quelques lignes.', 'Your opinion, in a few lines.'], feed_sub: ['Les commentaires que les gens écrivent sur les sujets. Pour écrire le vôtre, ouvrez un sujet.', 'The comments people write on topics. To write yours, open a topic.'], feed_go: ['Choisir un sujet', 'Pick a topic'],
    blog_t: ['Pour développer une idée.', 'To develop an idea.'], blog_sub: ['Un titre, puis votre réflexion détaillée : jusqu\'à {0} caractères.', 'A title, then your detailed thinking: up to {0} characters.'],
    blog_write: ['Écrire un texte', 'Write a long post'], blog_resume: ['Reprendre mon texte', 'Back to my draft'], blog_title: ['Titre', 'Title'], blog_text: ['Votre texte', 'Your text'], pick_cat: ['Choisir une catégorie', 'Pick a category'],
    draft_kept: ['Ce que vous écrivez est gardé sur cet appareil jusqu\'à la publication.', 'What you write is kept on this device until you publish.'],
    blogged: ['Texte publié', 'Long post published'], blog_empty: ['Aucun texte pour le moment. Écrivez le premier !', 'No long post for now. Write the first one!'], blog_gone: ['Texte supprimé par son auteur', 'Post deleted by its author'],
    mins: ['{0} min de lecture', '{0} min read'], on_blog: ['Sur un texte du blogue', 'On a long post'],
    left_b: ['Il vous reste {0} texte long cette semaine dans cette catégorie.', 'You have {0} long post left this week in this category.'], left_bs: ['Il vous reste {0} textes longs cette semaine dans cette catégorie.', 'You have {0} long posts left this week in this category.'], none_b: ["Vous n'avez plus de texte long cette semaine dans cette catégorie. Le compteur repart lundi.", 'You have no long post left this week in this category. The counter starts again on Monday.'],
    news_empty: ['Aucun article pour le moment. Partagez le premier !', 'No article for now. Share the first one!'],
    more: ['Voir la suite', 'Show more'], on_article: ['Sur un article', 'On an article'],
    p_ratings: ['Notes données', 'Ratings given'], p_avg: ['Moyenne', 'Average'], p_pushed: ['Poussés reçus', 'Pushes received'], p_avg_why: ['La moyenne se montre à partir de {0} notes. Les notes, elles, ne se montrent jamais.', 'The average shows from {0} ratings. The ratings themselves never show.'],
    p_posts: ['Publications', 'Posts'], p_none: ['Aucune publication.', 'No post yet.'],
    rename: ['Changer de pseudo', 'Change my name'], new_name: ['Nouveau pseudo', 'New name'], save: ['Enregistrer', 'Save'], renamed: ['Pseudo changé', 'Name changed'],
    comm: ['Mes communautés', 'My communities'], m_comm: ['La Une d\'un groupe, choisie ensemble', 'A group\'s front page, chosen together'], comm_to: ['Proposer à une communauté', 'Suggest to a community'],
    comm_del: ['Vous sortez aussi de vos communautés. Ce que vous y avez proposé s\'efface, sauf un article qu\'une autre personne soutient.', 'You also leave your communities. What you suggested there is erased, except an article that someone else supports.'], comm_man: ['Voir mes communautés', 'See my communities'],
    signout: ['Se déconnecter', 'Sign out'], delete_me: ['Supprimer mon compte', 'Delete my account'],
    delete_why: ['Vos notes, vos commentaires et vos informations seront effacés. On ne peut pas revenir en arrière.', 'Your ratings, your comments and your details will be erased. This cannot be undone.'], delete_yes: ['Oui, tout effacer', 'Yes, erase everything'],
    b_title: ['Votre solde', 'Your balance'], b_chip: ['Il vous reste {0} commentaires cette semaine.', 'You have {0} comments left this week.'],
    b_articles: ['Articles', 'Articles'], b_replies: ['Réponses', 'Replies'], this_week: ['cette semaine', 'this week'], today: ["aujourd'hui", 'today'],
    b_why: ['Chaque semaine, vous avez {0} commentaires, {1} article et {2} texte long par catégorie. Le compteur repart lundi.', 'Each week, you have {0} comments, {1} article and {2} long post per category. The counter starts again on Monday.'],
    b_each: ['Voir par catégorie', 'See by category'], category: ['Catégorie', 'Category'], of: ['{0}/{1}', '{0}/{1}'], voices: ['Voix', 'Voices'], v_mine: ['Ma voix : {0}', 'My voice: {0}'],
    member: ['Membre', 'Member'], voice: ['Voice', 'Voice'], big_voice: ['Big Voice', 'Big Voice'],
    write_one: ['Ajouter un commentaire (reste {0})', 'Add a comment ({0} left)'], left_c: ['{0} : il vous reste {1} commentaire cette semaine.', '{0}: you have {1} comment left this week.'], left_cs: ['{0} : il vous reste {1} commentaires cette semaine.', '{0}: you have {1} comments left this week.'], left_r: ["Il vous reste {0} réponse aujourd'hui.", 'You have {0} reply left today.'], left_rs: ["Il vous reste {0} réponses aujourd'hui.", 'You have {0} replies left today.'],
    none_c: ["{0} : vous n'avez plus de commentaire cette semaine. Vous pouvez encore répondre aux autres. Le compteur repart lundi.", '{0}: you have no comment left this week. You can still reply to others. The counter starts again on Monday.'],
    left_a: ['Il vous reste {0} article cette semaine dans cette catégorie.', 'You have {0} article left this week in this category.'], left_as: ['Il vous reste {0} articles cette semaine dans cette catégorie.', 'You have {0} articles left this week in this category.'], none_a: ["Vous n'avez plus d'article cette semaine dans cette catégorie. Le compteur repart lundi.", 'You have no article left this week in this category. The counter starts again on Monday.'],
    v_give: ['Donner ma voix', 'Give my voice'], v_title: ['Donner ma voix à {0}', 'Give my voice to {0}'], v_lead: ["Donner votre voix, c'est soutenir une personne. Elle devient votre porte-parole.", 'Giving your voice means supporting someone. They become your spokesperson.'],
    v_1: ['Une seule personne par catégorie.', 'One person only per category.'], v_2: ['Ça vous coûte 1 commentaire par semaine dans cette catégorie.', 'It costs you 1 comment a week in that category.'], v_3: ["Avec {0} voix (pendant le test) et plus de ▲ que de ▼, on devient Voice : un badge, et plus de place pour écrire.", 'With {0} voices (during the test) and more ▲ than ▼, you become a Voice: a badge, and more room to write.'], v_4: ['Vous reprenez votre voix quand vous voulez. Vos notes ne changent pas.', 'You take your voice back whenever you like. Your ratings do not change.'],
    v_where: ['Dans quelle catégorie ?', 'In which category?'], v_cost: ['{0} : vous aurez {1} commentaires par semaine au lieu de {2}.', '{0}: you will have {1} comments a week instead of {2}.'], v_move: ['{0} : votre voix est à {1} pour le moment. Elle ira à {2}. Votre solde ne change pas.', '{0}: your voice is with {1} for now. It will go to {2}. Your balance does not change.'], v_has: ['{0} : {1} a déjà votre voix. Si vous la reprenez, vous retrouvez 1 commentaire par semaine.', '{0}: {1} already has your voice. If you take it back, you get 1 comment a week back.'],
    v_take: ['Reprendre ma voix', 'Take back my voice'], v_given: ['{0} a votre voix', '{0} has your voice'], v_taken: ['Vous avez repris votre voix', 'You took your voice back'], v_none: ["{0} n'a encore rien publié. Vous pourrez lui donner votre voix après sa première publication.", '{0} has not published anything yet. You can give them your voice after their first post.'], v_yours: ['Votre voix', 'Your voice'],
    p_cats: ['Ses catégories', 'Their categories'], n_post: ['{0} publication', '{0} post'], n_posts: ['{0} publications', '{0} posts'], ok: ["J'ai compris", 'Got it'], close: ['Fermer', 'Close'],
    l_title: ['Bientôt, avec les vrais comptes', 'Soon, with real accounts'], l_reco: ["Vous avez un compte de test. L'IA personnelle sera débloquée à l'ouverture des vrais comptes Opidia.", 'You have a test account. The personal AI will be unlocked when real Opidia accounts open.'], l_polls: ["Vous avez un compte de test. Les sondages seront débloqués à l'ouverture des vrais comptes Opidia.", 'You have a test account. Surveys will be unlocked when real Opidia accounts open.'], l_town: ["Vous avez un compte de test. Les décisions de la commune seront débloquées à l'ouverture des vrais comptes Opidia.", 'You have a test account. Town decisions will be unlocked when real Opidia accounts open.'],
    l_settings: ["Vous avez un compte de test. Les réglages seront débloqués à l'ouverture des vrais comptes Opidia.", 'You have a test account. Settings will be unlocked when real Opidia accounts open.'],
    e_no_comments: ["Vous n'avez plus de commentaire cette semaine dans cette catégorie. Le compteur repart lundi.", 'You have no comment left this week in this category. The counter starts again on Monday.'], e_no_articles: ["Vous n'avez plus d'article cette semaine dans cette catégorie. Le compteur repart lundi.", 'You have no article left this week in this category. The counter starts again on Monday.'], e_no_replies: ["Vous n'avez plus de réponse aujourd'hui. Revenez demain !", 'You have no reply left today. Come back tomorrow!'],
    e_no_blogs: ["Vous n'avez plus de texte long cette semaine dans cette catégorie. Le compteur repart lundi.", 'You have no long post left this week in this category. The counter starts again on Monday.'], e_heading_empty: ['Écrivez un titre.', 'Write a title.'], e_heading_long: ['Le titre est trop long.', 'The title is too long.'], e_section: ['Choisissez une catégorie.', 'Pick a category.'],
    e_no_posts: ["Cette personne n'a rien publié dans cette catégorie.", 'This person has not published anything in this category.'], e_own_voice: ['On ne se donne pas sa propre voix.', 'You cannot give your voice to yourself.'],
    now: ["à l'instant", 'just now'], min: ['{0}\u00a0min', '{0}\u00a0min'], hour: ['{0}\u00a0h', '{0}\u00a0h'], day: ['{0}\u00a0j', '{0}\u00a0d'],
    retry: ['Réessayer', 'Try again'],
    e_server: ["Quelque chose n'a pas marché. Réessayez.", 'Something went wrong. Try again.'], e_offline: ['Le serveur ne répond pas.', 'The server is not answering.'],
    e_wiki_busy: ['Wikipédia demande de ralentir. Réessayez dans une minute.', 'Wikipedia asks us to slow down. Try again in a minute.'], e_wiki_down: ['Wikipédia ne répond pas. Réessayez dans un instant.', 'Wikipedia is not answering. Try again in a moment.'],
    e_topic: ["Cette page n'est pas un sujet à noter.", 'This page is not a topic to rate.'], e_item: ["Ce contenu n'existe plus.", 'This content no longer exists.'], e_profile: ["Ce profil n'existe pas.", 'This profile does not exist.'],
    e_text_empty: ["Écrivez quelque chose d'abord.", 'Write something first.'], e_text_long: ['Le texte est trop long.', 'The text is too long.'],
    e_title_empty: ["Écrivez le titre de l'article.", 'Write the title of the article.'], e_title_long: ['Le titre est trop long.', 'The title is too long.'],
    e_url: ["Cette adresse n'est pas celle d'un article.", 'This is not the address of an article.'], e_not_listed: ["Ce site n'est pas dans la liste des médias acceptés.", 'This site is not on the list of accepted media.'], e_not_article: ["Ce lien mène à un accueil ou à une rubrique. Collez le lien d'un article.", 'This link leads to a home page or a section. Paste the link of an article.'], e_link_hidden: ['Cet article a été retiré.', 'This article was removed.'], e_link_missing: ["Le journal répond que cette page n'existe pas. Vérifiez le lien.", 'The newspaper says this page does not exist. Check the link.'], e_link_commented: ["D'autres personnes l'ont déjà commenté.", 'Other people have already commented on it.'],
    e_too_many: ['Vous publiez beaucoup. Réessayez un peu plus tard.', 'You are posting a lot. Try again a little later.'], e_search_busy: ['Trop de recherches à la suite. Réessayez dans quelques minutes.', 'Too many searches in a row. Try again in a few minutes.'],
    e_pseudo_format: ['De 3 à 24 lettres, chiffres ou tirets, sans espace.', '3 to 24 letters, digits or dashes, no space.'], e_pseudo_taken: ['Ce pseudo est déjà pris.', 'This name is already taken.']
  };
  var WIKIS = [['fr', 'Français'], ['en', 'English'], ['ar', 'العربية'], ['es', 'Español'], ['de', 'Deutsch'], ['it', 'Italiano'], ['pt', 'Português'], ['nl', 'Nederlands'], ['pl', 'Polski'], ['sv', 'Svenska'], ['tr', 'Türkçe'],
    ['ru', 'Русский'], ['uk', 'Українська'], ['he', 'עברית'], ['fa', 'فارسی'], ['hi', 'हिन्दी'], ['id', 'Indonesia'], ['vi', 'Tiếng Việt'], ['ko', '한국어'], ['ja', '日本語'], ['zh', '中文']];
  var SECTIONS = ['politics', 'sports', 'culture', 'society', 'economy', 'environment', 'science', 'health', 'places'];
  var VAL = [-10, -3, 0, 3, 10];
  var MAX_TEXT = 1000, MAX_BLOG = 10000;          /* les mêmes nombres que dans server/posts.py */
  var POP = ['rate', 'rank', 'hot'];                /* les trois onglets de Popularité */
  var FRONT = ['top', 'mine', 'comm'];          /* les trois onglets de la Une : celle de tout le monde, la sienne, celles des communautés (communautes.html) */
  var FEED = { top: 'news', mine: 'both', recent: 'n_recent' };   /* trois listes sont le même écran (« #news »), triées autrement : S.news dit laquelle. « recent » est une vue de la Une, comme les points chauds (« #heat ») : VIEWS */
  var OPINION = ['feed', 'blog'];                   /* les deux onglets d'Opinions */
  var SCOPES = ['all', 'wiki', 'links', 'posts', 'blogs'];  /* où chercher : partout, ou dans un seul rayon. « wiki » : les sujets à noter seulement, demandés à Wikipédia sans passer par le serveur ; les trois autres : server/posts.py, search */
  var DRAFT = 'opidia-draft';                       /* le texte long en cours : gardé sur l'appareil jusqu'à la publication */

  var $ = function (id) { return document.getElementById(id); };
  var main = $('main'), LANG = 'fr', ME = null, FAB = 0, BAL = null, AI = 0, PHASE = 'test';      /* AI : « En bref » s'affiche à partir de ce nombre de commentaires ; 0 : l'IA n'est pas branchée sur le serveur */
  /* PHASE : l'étape du lancement, dite par le serveur (« test » ou « pilote ») */
  var SLIDE = 0;          /* le sens du dernier glissement entre deux fils de la Une : l'écran suivant arrive de ce côté */
  var S = { kind: 'people', visit: '', kept: '', sort: 'median', life: '', land: 'auto', hot: 'week', feed: 'recent', news: 'top', sec: '', heat: '', map: false, blog: 'recent', tab: 'comments', q: '', scope: 'all', wiki: '' };
  var KINDS = ['people', 'things'], SORTS = ['median', 'low', 'new', 'score', 'n'];
  var scrolls = {}, route = '', seq = 0;

  function load(key) { try { return localStorage.getItem(key); } catch (err) { return null; } }
  function store(key, value) { try { localStorage.setItem(key, value); } catch (err) {} }

  function t(key) {
    var pair = (PHASE !== 'test' && STR[key + '_p']) || STR[key], out = pair ? pair[LANG === 'fr' ? 0 : 1] : key;
    for (var i = 1; i < arguments.length; i++) out = out.replace('{' + (i - 1) + '}', arguments[i]);
    return LANG === 'fr' ? out.replace(/ ([?!:;])/g, ' $1') : out;
  }
  function esc(s) { return String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  function num(n, digits) { return Number(n).toLocaleString(LANG, { maximumFractionDigits: digits || 0, minimumFractionDigits: digits || 0 }).replace('-', '\u2212'); }
  function sign(n, digits) { return (n > 0 ? '+' : n < 0 ? '−' : '') + num(Math.abs(n), digits); }
  function many(one, several, n) { return t(n > 1 || (n === 0 && LANG === 'en') ? several : one, num(n)); }
  function country(code) { try { return new Intl.DisplayNames([LANG], { type: 'region' }).of(code); } catch (err) { return code; } }
  function age(range) { return t('years', range.replace('-', '–')); }
  function ago(iso) {
    var m = Math.floor((Date.now() - new Date(iso)) / 60000);
    return m < 1 ? t('now') : m < 60 ? t('min', m) : m < 1440 ? t('hour', Math.floor(m / 60)) : m < 43200 ? t('day', Math.floor(m / 1440)) : new Date(iso).toLocaleDateString(LANG);
  }
  function small(url) { return url.replace(/\/\d+px-/, '/120px-'); }
  function pct(n) { return num(n) + (LANG === 'fr' ? ' %' : '%'); }
  function hue(text) { for (var h = 0, i = 0; i < (text || '').length; i++) h = (h * 31 + text.charCodeAt(i)) % 360; return h; }
  function thumb(x, big) { return '<span class="thumb">' + (x.image ? '<img src="' + esc(big ? x.image : small(x.image)) + '" alt="" loading="lazy" referrerpolicy="no-referrer">' : '<span aria-hidden="true">' + esc(Array.from(x.title)[0]) + '</span>') + '</span>'; }

  /* ------------------------------------------------------------ parler au serveur */
  /* Le mode lecteur. Un compte qui n'a pas encore dit sa nationalité, son sexe et son année de naissance lit tout, et n'envoie rien d'autre que ce
     que READS laisse passer : se déconnecter, son compte (pseudo, suppression), les cartes passées, ouvrir un sujet, son avis sur Opidia, demander une idée à MyIA. Dès qu'il veut noter ou écrire,
     il part répondre aux trois questions sur la page d'inscription du site, qui le ramène à l'écran d'où il vient. */
  var READS = /^(session|me|deck|news|pile|pile\/fit|papers|saved|summary|links\/[0-9a-f]{24}\/brief|welcome|topics|feedback|myia\/[a-z]+)(\?|$)/;
  function askWho() {
    try { sessionStorage.setItem('opidia-ask', '1'); sessionStorage.setItem('opidia-back', location.hash); } catch (err) {}
    location.href = 'index.html#sign-up';
    return new Promise(function () {});      /* la page s'en va : ni réponse, ni message d'erreur */
  }
  /* Sans compte, ou déconnecté : la page d'inscription ramène ensuite à l'écran demandé, la discussion d'un article dont on a reçu le lien par exemple.
     L'invitation d'une communauté, si elle attend, garde sa place. */
  function signIn() {
    try { if (location.hash && sessionStorage.getItem('opidia-back') !== '#groupes') sessionStorage.setItem('opidia-back', location.hash); } catch (err) {}
    location.replace('index.html#sign-up');
  }
  function api(method, path, data) {
    if (method !== 'GET' && ME && !ME.complete && !READS.test(path)) return askWho();
    var url = '/api/' + path + (path.indexOf('?') > -1 ? '&' : '?') + 'lang=' + LANG;
    return fetch(url, { method: method, headers: data ? { 'Content-Type': 'application/json' } : {}, body: data ? JSON.stringify(data) : undefined })
      .then(function (r) {
        return r.json().catch(function () { throw { error: 'offline' }; }).then(function (d) {
          if (r.ok) return d;
          if (d.error === 'sign_in') signIn();
          if (d.error === 'incomplete') askWho();
          throw d;
        });
      }, function () { throw { error: 'offline' }; });
  }
  function message(err) { return t(err && STR['e_' + err.error] ? 'e_' + err.error : 'e_server'); }

  /* La Une des communautés (server/communautes.py) a sa page, communautes.html. COMM dit si elle est ouverte ; sinon, rien n'en parle ici. */
  var COMM = false;
  /* MyIA (server/myia.py) a son écran dans myia.js. MYIA reste vide tant qu'elle n'est pas ouverte : l'onglet montre alors l'aperçu (apercu.js). */
  var MYIA = null;
  function myiaStart() {
    MYIA = OpidiaMyIA({ lang: function () { return LANG; }, shelf: function () { return ME.shelf; }, api: api, esc: esc, num: num, pct: pct, ago: ago, popup: popup, note: note, toast: toast, oops: oops, tip: tipButton, points: points, picker: picker, icon: icon, theme: function (k) { return t('th-' + k); }, hue: hue, thumb: thumb, deck: { card: cardHTML, out: cardOut, fit: fitFace, load: loadFace, level: levelOf } });
    Object.assign(ACTS, MYIA.acts);
  }
  function quit(next) { try { sessionStorage.removeItem('opidia-groupe'); } catch (err) {} location.href = next; }          /* en sortant du compte, l'invitation gardée par l'onglet s'efface */

  var toastTimer;
  function toast(text, label, action) {
    var box = $('toast'), row = $('deck') && main.querySelector('.rate5');
    box.style.bottom = row ? innerHeight - row.getBoundingClientRect().top + 10 + 'px' : '';          /* sur « Noter », au-dessus des cinq notes : le message ne couvre aucun bouton */
    box.innerHTML = '<span>' + esc(text) + '</span>' + (label ? '<button type="button">' + esc(label) + '</button>' : '');
    if (label) box.lastChild.onclick = function () { box.hidden = true; action(); };
    box.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { box.hidden = true; }, label ? 5000 : 3000);
  }
  function oops(err) { toast(message(err)); }

  /* ------------------------------------------------------------ le solde : ce qu'il reste à écrire */
  function line(section) { return BAL.sections.filter(function (s) { return s.section === section; })[0]; }
  function setBalance(d) {
    var chip = $('bal'), dock = main.querySelector('.dock');
    BAL = d;      /* « ⋯ » ouvre « Autre » : le profil, les réglages, la langue… Un lecteur n'écrit pas encore : pas de solde affiché à côté. */
    chip.classList.toggle('new', !!fabNews());
    chip.innerHTML = (ME.complete ? ico('talk') + '<b>' + num(d.comments) + '</b>' : '') + '<span class="plus">' + ico('dots') + '</span>';
    chip.setAttribute('aria-label', t('other')); chip.title = t('other') + (ME.complete ? ' · ' + t('b_chip', num(d.comments)) : '');
    if (dock && (!dock.text || (!dock.text.value && document.activeElement !== dock.text))) dock.outerHTML = dockForm();
    if ($('me-bal')) $('me-bal').outerHTML = balanceCard();
    if ($('share-left')) $('share-left').outerHTML = shareLeft();
  }
  function refreshBalance() { return api('GET', 'balance').then(setBalance, function () {}); }
  function balanceCard() {
    var open = $('me-bal') && $('me-bal').querySelector('details').open;
    function cell(x) { return '<td' + (x.left ? '' : ' class="mut"') + '>' + t('of', num(x.left), num(x.max)) + '</td>'; }
    return '<section class="card" id="me-bal"><div class="set-h"><h2>' + t('b_title') + '</h2>' + tipButton('bal', t('b_title'), para(t('b_why', BAL.rules.comments, BAL.rules.articles, BAL.rules.blogs)) + (BAL.rules.founder ? '<p class="un-f">' + t('un_f') + '</p>' : '')) + '</div><dl class="nums"><div><dt>' + t('comments') + '</dt><dd>' + num(BAL.comments) + '</dd><small>' + t('this_week') + '</small></div><div><dt>' + t('b_articles') + '</dt><dd>' + num(BAL.articles) + '</dd><small>' + t('this_week') + '</small></div><div><dt>' + t('blog') + '</dt><dd>' + num(BAL.blogs) + '</dd><small>' + t('this_week') + '</small></div><div><dt>' + t('b_replies') + '</dt><dd>' + num(BAL.replies.left) + '</dd><small>' + t('today') + '</small></div></dl>' +
      '<details' + (open ? ' open' : '') + '><summary>' + t('b_each') + '</summary><table class="grp"><thead><tr><th>' + t('category') + '</th><th>' + t('comments') + '</th><th>' + t('b_articles') + '</th><th>' + t('blog') + '</th><th>' + t('voices') + '</th></tr></thead><tbody>' + BAL.sections.map(function (s) {
        return '<tr><td>' + t(s.section) + '<small>' + t(s.level) + '</small>' + (s.to ? '<small class="to">' + esc(t('v_mine', s.to)) + '</small>' : '') + '</td>' + cell(s.comments) + cell(s.articles) + cell(s.blogs) + '<td>' + num(s.voices) + '</td></tr>';
      }).join('') + '</tbody></table></details></section>';
  }

  /* ------------------------------------------------------------ les messages au milieu de l'écran */
  function popup(html, low) { var p = $('pop'); p.className = low ? 'pop low' : 'pop'; p.innerHTML = html; if (!p.open) p.showModal(); }
  /* Une explication : son titre, une croix, le texte. Toucher à côté la ferme aussi. Il n'y a qu'une fenêtre dans la page : une seule est ouverte à la fois. */
  function note(title, html) { popup('<div class="pop-hd"><h2 id="pop-t">' + title + '</h2><button type="button" class="pop-x" data-act="pop-close" aria-label="' + t('close') + '">' + ico('x') + '</button></div>' + html); $('pop').scrollTop = 0; }
  /* Une ligne courte, puis un « i » : le texte entier attend dans TIPS que quelqu'un le demande. tipTop : la même chose à côté d'un titre. */
  var TIPS = {};
  function tipButton(key, title, html) { TIPS[key] = [title, html]; return infoButton(key, title); }
  function tip(key, short, title, html) { return '<div class="tip"><p>' + short + '</p>' + tipButton(key, title, html) + '</div>'; }
  function tipTop(key, title, html) { return '<div class="tip-h"><h3>' + title + '</h3>' + tipButton(key, title, html) + '</div>'; }
  function points(list) { return '<ul class="pop-l">' + list.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ul>'; }
  function para(text) { return '<p>' + text + '</p>'; }
  var VOICE = null;       /* la personne à qui l'on donne sa voix, et la catégorie choisie */
  function askVoice(pseudo, section) {
    return api('GET', 'people/' + encodeURIComponent(pseudo)).then(function (d) {
      var has = d.standing.filter(function (s) { return s.posts; }).map(function (s) { return s.section; });
      VOICE = { pseudo: d.pseudo, sections: has, section: has.indexOf(section) > -1 ? section : has.filter(function (s) { return line(s).to === d.pseudo; })[0] || has[0] };
      voicePopup();
    }, oops);
  }
  function voicePopup() {
    var v = VOICE, s = v.section && line(v.section), cat = s && t(v.section), has = s && s.to === v.pseudo, head = '<h2 id="pop-t">' + esc(t(has ? 'v_take' : 'v_title', v.pseudo)) + '</h2>';
    if (!s) { popup(head + '<p>' + esc(t('v_none', v.pseudo)) + '</p><div class="pop-go"><button type="button" class="btn" data-act="pop-close">' + t('close') + '</button></div>'); return; }
    popup('<span class="pop-ico">' + ico('voice') + '</span>' + head + (has ? '' : '<p>' + t('v_lead') + '</p><ul class="pop-l"><li>' + t('v_1') + '</li><li>' + t('v_2') + '</li><li>' + t('v_3', num(BAL.rules.voice)) + '</li><li>' + t('v_4') + '</li></ul>') +
      '<p class="pop-q">' + t('v_where') + '</p><div class="chips wrap">' + v.sections.map(function (x) { return '<button type="button" data-act="v-pick" data-v="' + x + '" aria-pressed="' + (x === v.section) + '">' + (line(x).to === v.pseudo ? '✓ ' : '') + t(x) + '</button>'; }).join('') + '</div>' +
      '<p class="pop-n">' + esc(has ? t('v_has', cat, v.pseudo) : s.to ? t('v_move', cat, s.to, v.pseudo) : t('v_cost', cat, s.comments.max - 1, s.comments.max)) + '</p><p class="err" role="alert"></p>' +
      '<div class="pop-go"><button type="button" class="btn" data-act="v-go">' + t(has ? 'v_take' : 'v_give') + ' · ' + cat + '</button><button type="button" class="btn quiet" data-act="pop-close">' + t('cancel') + '</button></div>');
  }

  /* ------------------------------------------------------------ morceaux communs */
  function seg(act, label, current, options) {
    return '<div class="seg" role="group" aria-label="' + esc(label) + '">' + options.map(function (o) {
      return '<button type="button" data-act="' + act + '" data-v="' + o[0] + '" aria-pressed="' + (o[0] === current) + '">' + esc(o[1]) + '</button>';
    }).join('') + '</div>';
  }
  /* La réglette sous une ligne qu'on glisse : la largeur de chaque case est celle de sa zone (SW), et le repère est là où est le doigt */
  function meter() {
    var wide = [SW.max - SW.z2, SW.z2 - SW.z1, 2 * SW.z1, SW.z2 - SW.z1, SW.max - SW.z2];
    return '<div class="meter" aria-hidden="true">' + VAL.map(function (v, i) { return '<span data-lv="' + i + '" style="flex:' + wide[i] + '">' + sign(v) + '</span>'; }).join('') + '</div>';
  }
  /* Les écrans d'un même onglet (Noter | Classement | Points chauds, Posts | Blogue) : dans l'en-tête, sur la même ligne que le logo et le bouton « ⋯ ».
     Sur un téléphone, le logo se réduit alors à son « O ». La Une a sa propre ligne, sous l'en-tête : trois onglets entiers, et « Proposer » à côté de « ⋯ ». */
  function subnav(list) {
    var here = route.split('/')[0], nav = $('sub'), front = list === FRONT, more = !!list && !front;
    nav.hidden = !more; $('top').classList.toggle('has-sub', more); $('top').classList.toggle('front', front); $('feeds').hidden = $('add').hidden = !front;
    if (more) nav.setAttribute('aria-label', t(list === POP ? 'popularity' : 'opinion'));
    nav.innerHTML = more ? list.map(function (n) { return '<a href="#' + n + '" data-act="tab-go"' + (n === here ? ' aria-current="page"' : '') + '>' + t(n) + '</a>'; }).join('') : '';
    if (!front) return;
    $('add').innerHTML = '<span aria-hidden="true">+</span>' + t('propose'); $('add').setAttribute('aria-label', t('share'));
    $('feeds').setAttribute('aria-label', t('infos'));
    $('feeds').innerHTML = FRONT.filter(function (n) { return n !== 'comm' || COMM; }).map(function (n) {
      return n === 'comm' ? '<a href="communautes.html#une">' + t('comm_s') + '</a>' :
        '<a href="#news" data-act="feed-go" data-v="' + n + '"' + ((n === 'mine') === (here === 'news' && S.news === 'mine') ? ' aria-current="page"' : '') + '>' + t(FEED[n]) + '</a>';
    }).join('');
  }
  /* L'onglet d'à côté, dans la ligne de la Une : +1 vers la droite, -1 vers la gauche. C'est le geste du doigt glissé de côté. */
  function feedStep(by) {
    var all = [].slice.call($('feeds').querySelectorAll('a')), to = all[all.indexOf($('feeds').querySelector('[aria-current]')) + by];
    if ($('feeds').hidden || !to) return;
    SLIDE = by; to.click();
  }
  /* L'en-tête d'un fil : son nom (avec un chevron, il ouvre les autres vues de la Une), un bouton à droite, puis une ligne qui dit ce qu'on regarde. */
  var CHEV = '\u2060<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9.5l6 6 6-6"/></svg>';
  function feedHead(title, views, side, note, more) {
    return '<div class="fh"><h1 class="fh-t">' + (views ? '<button type="button" data-act="views" aria-haspopup="dialog" title="' + esc(t('vw_go')) + '">' + title + CHEV + '</button>' : title) + '</h1>' + side + '</div><div class="fh-n"><p>' + note + '</p>' + more + '</div><div class="slot" id="share-slot"></div>';
  }
  /* Un choix passager : le bouton dit « Filtrer », ou ce qui est choisi ; le menu qui s'ouvre est celui de l'appareil. `quiet` : un simple texte. */
  function filterButton(id, label, current, options, quiet) {
    var on = options.filter(function (o) { return o[0] === current; })[0];
    return '<label class="over ' + (quiet ? 'fh-f' : 'fh-b') + '"' + (current ? ' data-on' : '') + '>' + (quiet ? '' : ico('filter')) + '<span>' + esc(quiet || current ? on[1] : t('filter_b')) + '</span>' + (quiet ? CHEV : '') +
      '<select id="' + id + '" aria-label="' + esc(label) + '">' + options.map(function (o) { return '<option value="' + o[0] + '"' + (o === on ? ' selected' : '') + '>' + esc(o[1]) + '</option>'; }).join('') + '</select></label>';
  }
  function words(n) { return (LANG === 'fr' ? ['', 'un', 'deux', 'trois', 'quatre', 'cinq'] : ['', 'one', 'two', 'three', 'four', 'five'])[n] || num(n); }
  function uneDays() { return BAL.rules.une.hours / 24; }
  function arrowsButton() { return '<button type="button" class="info" data-act="une" aria-label="' + esc(t('ar_info')) + '" title="' + esc(t('ar_info')) + '">i</button>'; }
  function infoButton(key, title) { var name = esc(title || t(key === 'rank' ? 'info_rank_t' : 'info')); return '<button type="button" class="info" data-act="info" data-v="' + key + '" aria-label="' + name + '" title="' + name + '">i</button>'; }
  function kindSeg() { return seg('kind', t('popularity'), S.kind, KINDS.map(function (k) { return [k, t(k)]; })); }
  /* Un menu de choix : ce qu'on lit est un texte, le menu de l'appareil est posé dessus, invisible et écrit en 16 pixels (.over, dans fil.css).
     En dessous de cette taille, l'iPhone agrandit la page dès qu'on touche un champ, et elle reste décalée ensuite. */
  function picker(id, label, current, options) {
    var on = options.filter(function (o) { return o[0] === current; })[0] || options[0];
    return '<span class="pick over" data-for="' + id + '"><span>' + esc(on[1]) + '</span>' + CHEV + '<select id="' + id + '" aria-label="' + esc(label) + '">' + options.map(function (o) { return '<option value="' + o[0] + '"' + (o === on ? ' selected' : '') + '>' + esc(o[1]) + '</option>'; }).join('') + '</select></span>';
  }
  /* L'avis général : la médiane, dite avec un mot et jamais avec un chiffre */
  function verdict(median) { return t('lv' + VAL.indexOf(median)); }
  function verdictChip(median) { return '<i class="vd" data-lv="' + VAL.indexOf(median) + '">' + verdict(median) + '</i>'; }
  function opinionChip(x) {
    if (!x.open) return '<i class="vd wait">' + many('need_s_one', 'need_s_many', x.need) + '</i>';
    return '<i class="vd" data-lv="' + lvOf(x) + '">' + wordOf(x) + '</i>';
  }
  /* Le mot du haut est celui de la note du milieu. Une exception : au moins 4 notes sur 10 sont négatives et au moins 4 sur 10 positives
     (split, dans server/topics.py). L'écran écrit alors « Avis divisés » à la place du mot, et la page du sujet dit la note du milieu juste
     en dessous (sayIt).
     Transparence : « Ce signal est un choix d'Opidia. La médiane reste calculée. » */
  function lvOf(x) { return x.split ? 'split' : VAL.indexOf(x.median); }
  function wordOf(x) { return x.split ? t('split') : verdict(x.median); }
  function row(x, i, bare) {          /* bare : une page qui a son résultat, dans un ensemble trop petit ou trop mêlé pour donner des rangs */
    return '<li class="row"><div class="row-rate"></div><button type="button" class="row-main ranked" data-act="open" data-id="' + x.id + '"><span class="row-rank">' + (x.open && !bare ? i + 1 : '·') + '</span>' + thumb(x) +
      '<span class="row-txt"><b>' + esc(x.title) + '</b><small>' + esc(x.desc) + '</small></span><span class="row-num">' + rowNum(x) + '</span></button></li>';
  }
  /* À droite d'une ligne : l'avis général, le nombre de notes, puis où en est la note de la personne */
  function rowNum(x) {
    var side = !x.open ? many('n_rating', 'n_ratings', x.n) : S.sort === 'score' ? t('w_score', sign(x.score)) : S.sort === 'new' && x.new ? t('w_new', num(x.new)) : many('n_rating', 'n_ratings', x.n), lv = GIVEN[x.id];
    return opinionChip(x) + '<small>' + side + '</small>' + (SENT[x.id] ? '<small>' + t('sending') + '</small>' : UNSAVED[x.id] ? '<small class="bad">' + t('unsaved') + '</small>' :
      lv !== undefined ? '<small class="given">' + (lv === 'none' ? t('none') : t('given', sign(VAL[lv]))) + '</small>' : x.rated ? '<small>' + t('rated') + '</small>' : '');
  }
  /* Noter : cinq visages, du plus fâché au plus content. « Pas d'avis » est une réponse à part, qui n'est pas une note. */
  var DOTS = '<circle cx="8.4" cy="9.7" r="1.55"/><circle cx="15.6" cy="9.7" r="1.55"/>';
  var FACES = {
    0: DOTS + '<path d="M7.4 17.5q4.6-4.9 9.2 0M5.7 5.5l4.1 2M18.3 5.5l-4.1 2"/>',
    1: DOTS + '<path d="M8.1 16.7q3.9-2.9 7.8 0"/>',
    2: DOTS + '<path d="M8.2 15.7h7.6"/>',
    3: DOTS + '<path d="M7.9 14.4q4.1 3.3 8.2 0"/>',
    4: '<path class="full" d="M8.2 12.7C4.1 9.8 6.2 6.3 8.2 8.6C10.2 6.3 12.3 9.8 8.2 12.7zM15.8 12.7C11.7 9.8 13.8 6.3 15.8 8.6C17.8 6.3 19.9 9.8 15.8 12.7z"/><path d="M7.5 15.3q4.5 4.5 9 0"/>',      /* des cœurs dans les yeux : on adore */
    none: '<path d="M6.3 10q1.9 1.8 3.8 0M13.2 10q1.9 1.8 3.8 0M10.2 15.6h3.6M17.4 2.5h3.2l-3.2 3.4h3.2"/>'      /* les yeux fermés : pas d'avis */
  };
  function smiley(i) { return '<svg class="fc" viewBox="0 0 24 24" aria-hidden="true">' + FACES[i] + '</svg>'; }
  function rateButtons(act) {
    return '<div class="rate5">' + VAL.map(function (v, i) { return '<button type="button" data-act="' + act + '" data-lv="' + i + '" aria-label="' + sign(v) + ', ' + t('lv' + i) + '" title="' + t('lv' + i) + '"><i>' + smiley(i) + '</i><b>' + sign(v) + '</b></button>'; }).join('') + '</div>';
  }
  /* Les sujets qui n'ont pas encore assez de notes ne sont pas classés : ils viennent après, sous un petit titre */
  function rowList(rows, ranked) {
    var first = -1;
    rows.some(function (x, i) { if (!x.open) first = i; return !x.open; });
    return rows.map(function (x, i) { return (i === first ? '<li class="wait-h">' + t('waiting') + '</li>' : '') + row(x, i, !ranked); }).join('');
  }
  function noneButton(act) { return '<p class="none-row"><button type="button" class="none" data-act="' + act + '" data-lv="none"><i>' + smiley('none') + '</i>' + t('none') + '</button></p>'; }
  function levelOf(el) { var v = el.getAttribute('data-lv'); return v === 'none' ? v : +v; }
  var ICO = {
    off: 'M4 4l16 16M10.4 6.2Q11.2 6 12 6c5 0 8.3 4.2 9.3 6q-.7 1.5-2.3 3M6.5 7.7C4.6 9 3.3 10.7 2.7 12c1 1.8 4.3 6 9.3 6q2 0 3.8-.9M9.9 9.9a3 3 0 0 0 4.2 4.2',
    mark: 'M7 4h10a1 1 0 0 1 1 1v15l-6-4-6 4V5a1 1 0 0 1 1-1z', filter: 'M4 8h8M17 8h3M4 16h3M12 16h8M14.5 5.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM9.5 13.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z', x: 'M6 6l12 12M18 6L6 18',
    undo: 'M8 5L3.5 9.5 8 14M3.5 9.5H14a5.5 5.5 0 0 1 0 11h-3', next: 'M6 6.5l5.5 5.5L6 17.5M12.5 6.5L18 12l-5.5 5.5',
    more: 'M9 5.5l6.5 6.5L9 18.5', back: 'M15 5.5L8.5 12l6.5 6.5', share: 'M12 15V3.5M7.5 8L12 3.5 16.5 8M5 12.5V19a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 19v-6.5', up: 'M12 4l7.5 8H15v8H9v-8H4.5z', down: 'M12 20l-7.5-8H9V4h6v8h4.5z', dots: 'M5.5 12h.01M12 12h.01M18.5 12h.01',
    voice: 'M4 9.5v5h3.5L13 19V5L7.5 9.5zM16.5 9a4 4 0 0 1 0 6M19 6.5a7.5 7.5 0 0 1 0 11', lock: 'M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3',
    spark: 'M12 3.5l1.7 4.8 4.8 1.7-4.8 1.7L12 16.5l-1.7-4.8L5.5 10l4.8-1.7zM18.5 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z', key: 'M7.5 15.5a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9zM12 11h9.5M18 11v3.5M21.5 11v2.5',
    talk: 'M20.5 11.5c0 4.1-3.8 7.5-8.5 7.5-1.3 0-2.6-.3-3.7-.8L3.5 19.5l1.4-3.9A7 7 0 0 1 3.5 11.5C3.5 7.4 7.3 4 12 4s8.5 3.4 8.5 7.5z'
  };
  /* « ↗ » dessiné : écrit en caractère, l'iPhone le remplace par un carré bleu */
  var OUT = '<svg class="out" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17L17 7M8.5 7H17v8.5"/></svg>';
  function ico(name) { return '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="' + ICO[name] + '"/></svg>'; }
  /* Comme dans le simulateur : une initiale de couleur, jamais une photo. La couleur dépend du pseudo. */
  function avatar(name, cls) {
    var h = 0, i, first = name && name.replace(/[^\p{L}\p{N}]/gu, '').charAt(0).toUpperCase();
    for (i = 0; i < (name || '').length; i++) h = (h * 31 + name.charCodeAt(i)) % 360;
    return '<span class="av' + (cls ? ' ' + cls : '') + (name ? '' : ' none') + '" style="--h:' + h + '" aria-hidden="true">' + esc(first || '') + '</span>';
  }
  /* ▲, le solde et ▼. Sur un article, ▲ dit « à voir davantage » et ▼ « à voir moins », jamais « d'accord » ou « pas d'accord » ; son solde se touche,
     et la fenêtre dit d'où il vient (whyPopup). */
  var LINKS = {};          /* les articles à l'écran, par numéro : ce que la fenêtre du solde raconte */
  function signed(n) { return (n > 0 ? '+' : '') + num(n); }
  function pushBox(x) {
    var link = x.type === 'link', title = x.mine ? ' disabled title="' + esc(t(link ? 'own_react' : 'own_push')) + '"' : '';
    if (link) LINKS[x.id] = x;
    return '<span class="push" data-on="' + x.my + '" data-kind="' + x.type + '" data-id="' + x.id + '"><button type="button" data-act="push" data-v="1" aria-pressed="' + (x.my === 1) + '" aria-label="' + esc(t(link ? 'ar_up_k' : 'push_up')) + '"' + title + '>' + ico('up') + '</button>' +
      (x.hot ? '' : link ? '<button type="button" class="sum" data-act="why" data-v="' + x.id + '" title="' + esc(t('wy_open')) + '"><b>' + signed(x.score) + '</b><span class="sr"> ' + t('wy_open') + '</span></button>' : '<b>' + signed(x.score) + '</b>') +
      '<button type="button" data-act="push" data-v="-1" aria-pressed="' + (x.my === -1) + '" aria-label="' + esc(t(link ? 'ar_down_k' : 'push_down')) + '"' + title + '>' + ico('down') + '</button></span>';
  }
  function uneLink() { return '<p class="small"><button type="button" class="lnk" data-act="une">' + t('un_t') + '</button></p>'; }
  /* Le détail du solde (tous les ▲ et les ▼ reçus), puis ce qui compte pour la Une (ceux des trois derniers jours ; server/une.py). */
  function whyPopup(x) {
    var n = x.up + x.down, u = x.une, seen = u.up + u.down, rules = BAL.rules.une, miss = rules.enough - seen;
    function row(name, value, cls) { return '<div' + (cls ? ' class="' + cls + '"' : '') + '><dt>' + name + '</dt><dd>' + value + '</dd></div>'; }
    note(t('wy_t'), '<p class="mut small">' + t('wy_all') + '</p><dl class="tally">' + row('<i aria-hidden="true">▲</i> ' + t('wy_up'), num(x.up)) + row('<i aria-hidden="true">▼</i> ' + t('wy_down'), num(x.down)) + row(t('wy_n'), num(n)) + row(t('wy_sum'), signed(x.score), 'all') + (n ? row(t('wy_pc'), pct(Math.round(100 * x.up / n))) : '') + '</dl>' +
      '<p class="mut small">' + t('wy_once') + '</p>' + (x.mine ? '<p class="small"><b>' + t('own_react') + '</b></p>' : '') + '<h3>' + t('wy_why') + '</h3><p>' + t('wy_now', num(rules.hours), num(u.up), num(u.down)) + ' ' + (u.in ? t('wy_in', pct(u.score)) + (x.rank ? ' ' + t('wy_rank', num(x.rank)) : '') : miss > 0 ? many('wy_miss_one', 'wy_miss', miss) : t('wy_neg')) + '</p>' + uneLink());
  }
  /* Ce que veulent dire ▲ et ▼, la règle en deux phrases, puis le calcul. Les nombres sont les réglages du serveur : si l'un d'eux change, le texte change avec lui. */
  function unePopup() {
    var u = BAL.rules.une;
    function score(up, down) { return pct(Math.round(100 * (up - down) / (up + down + u.weight))); }
    note(t('un_t'), '<dl class="arrows"><div><dt>▲</dt><dd>' + t('ar_up') + '</dd></div><div><dt>▼</dt><dd>' + t('ar_down') + '</dd></div><div><dt class="void">' + t('ar_none_k') + '</dt><dd>' + t('ar_none') + '</dd></div></dl><p>' + t('un_lead', words(u.enough), words(uneDays())) + '</p><p><b>' + t('news_sub') + '</b></p>' + (BAL.rules.founder ? '<p class="un-f small">' + t('un_f') + '</p>' : '') +
      '<details class="un-c"><summary>' + t('un_calc') + '</summary><ul class="pop-l"><li>' + [t('un_0') + ' ' + mediasLink(), t('un_1', num(u.hours)), t('un_2', num(u.enough)), t('un_3', num(u.weight)) + ' <span class="mut">' + t('un_ex', 45, 5, score(45, 5), 500, 400, score(500, 400)) + '</span>', t('un_4', num(u.per_paper), num(u.first)), t('un_5', num(u.one_in)), t('un_6')].join('</li><li>') + '</li></ul>' +
      '<p class="mut small">' + t('un_no') + '</p><p class="small"><a href="transparence.html#la-une" target="_blank" rel="noopener">' + t('un_more') + '</a></p></details>');
  }
  function pioneer(a) { return a.pioneer ? '<i class="pio">' + t('pioneer') + '</i>' : ''; }
  function person(a) { return a.pseudo ? '<a href="#u/' + encodeURIComponent(a.pseudo) + '">' + esc(a.pseudo) + '</a>' + pioneer(a) : a.founder ? '<b>' + t('founder') + '</b>' : '<span>' + t('nobody') + '</span>'; }
  function badge(level) { return level && level !== 'member' ? '<i class="lvl">' + t(level) + '</i>' : ''; }
  function who(a, at, level) {
    return '<p class="who">' + person(a) + badge(level) + '<span>· ' + ago(at) + '</span></p>' + (a.pseudo ? '<p class="ident">' + esc(country(a.country)) + ' · ' + t(a.sex) + ' · ' + age(a.age) + '</p>' : '');
  }
  /* Le menu ⋯ : supprimer ce qui est à soi, signaler le reste. Pour un article dans une liste, il dit aussi qui l'a partagé, son sujet et les autres
     journaux qui racontent le même événement ; sur la page de l'article (`page`), cela se lit déjà. */
  /* « ⋯ ». Sur un article : le garder, le lien de sa discussion, une communauté ; puis d'où il vient ; puis le signaler. Rien ne part sans un geste de plus. */
  function dots(x, page) {
    var link = x.type === 'link', kept = x.mine && link && x.comments, saved = SAVED['link|' + x.id];
    var first = !link ? '' : (page ? '' : '<button type="button" data-act="keep" data-k="link" data-v="' + x.id + '"><span data-off="kp_add" data-on="kp_rm">' + t(saved ? 'kp_rm' : 'kp_add') + '</span></button>') + sendButton(x, true) +
      '<button type="button" data-act="copy-talk" data-v="' + x.id + '">' + t('sh_talk') + '</button>' + (COMM ? '<button type="button" data-act="comm-to" data-v="' + esc(x.url) + '">' + t('comm_to') + '</button>' : '') +
      (MYIA ? '<button type="button" data-act="deepen" data-v="' + esc(x.topic ? x.topic.title : '') + '">' + t('deep') + '</button>' : '');
    if (x.pick) first = '<button type="button" data-act="away">' + t('aw_b') + '</button>' + first;          /* « Pour vous » seulement */
    var about = !link || page ? '' : (x.author.pseudo ? '<a href="#u/' + encodeURIComponent(x.author.pseudo) + '">' + t('shared_by') + ' <b>' + esc(x.author.pseudo) + '</b>' + pioneer(x.author) + badge(x.level) + '</a>' : x.author.founder ? '<p>' + t('shared_by') + ' <b>' + t('founder') + '</b></p>' : '') +
      (x.topic ? '<a href="#topic/' + x.topic.id + '">' + t('m_topic', '<b dir="auto">' + esc(x.topic.title) + '</b>') + '</a>' : '') + (x.also || []).map(function (o) { return '<a href="#link/' + o.id + '">' + t('m_same', '<b>' + esc(paperOf(o)) + '</b>') + '</a>'; }).join('');
    var give = !x.mine && x.author.pseudo ? '<button type="button" data-act="voice" data-v="' + esc(x.author.pseudo) + '" data-s="' + x.section + '">' + t('v_give') + '</button>' : '';
    return '<span class="dots"><button type="button" class="ib" data-act="dots" aria-expanded="false" aria-label="' + t('options') + '">' + ico('dots') + '</button><span class="menu" hidden>' + first + about + give + (kept ? '' : '<button type="button" data-act="' + (x.mine ? 'del' : 'report') + '">' + t(x.mine ? 'del' : 'report') + '</button>') + '</span></span>';
  }
  function shutMenu(el) { var m = el.closest('.menu'); if (m) { m.hidden = true; m.previousSibling.setAttribute('aria-expanded', 'false'); m.previousSibling.focus({ preventScroll: true }); } }
  function talkPill(href, n, label) { return '<a class="ib" href="' + href + '" aria-label="' + esc(label) + '">' + ico('talk') + (n ? num(n) : '') + '</a>'; }          /* sans commentaire : la bulle seule */
  /* Un commentaire, sous son sujet ou son article : on peut y répondre. (Dans le fil, c'est opinion().) */
  function comment(x) {
    var small = x.parent ? 'sm' : '';
    if (x.deleted) return '<li class="post">' + avatar('', small) + '<div class="body"><p class="gone">' + t('gone') + '</p>' + replies(x) + '</div></li>';
    return '<li class="post" data-kind="comment" data-id="' + x.id + '">' + avatar(x.author.pseudo, small) + '<div class="body">' + who(x.author, x.at, x.level) + '<p class="txt" dir="auto">' + esc(x.text) + '</p><div class="acts">' + pushBox(x) +
      '<button type="button" class="pill" data-act="reply" aria-label="' + t('reply') + '">' + ico('talk') + '<span>' + t('reply') + '</span></button>' + dots(x) + '</div><div class="slot"></div>' + replies(x) + '</div></li>';
  }
  function replies(x) { return x.replies && x.replies.length ? '<ul class="replies">' + x.replies.map(comment).join('') + '</ul>' : ''; }
  function shot(url) { return url ? '<img class="shot" src="' + esc(url) + '" alt="" loading="lazy" referrerpolicy="no-referrer">' : ''; }
  function pressLink(x, inside) { return '<a class="press" href="' + esc(x.url) + '" target="_blank" rel="noopener noreferrer nofollow">' + inside + '</a>'; }
  /* La photo d'un article est celle du journal, et rien d'autre. Certains journaux refusent les robots (Le Monde l'écrit dans ses règles) et
     n'en donnent pas : l'article s'affiche alors sans image, et le titre prend toute la largeur. */
  /* Le journal n'a pas donné son titre (il refuse les robots, par exemple) : la personne l'a écrit elle-même, et on le dit sous le titre. */
  function typedNote(x) { return x.typed ? '<p class="n-note typed">' + t(x.author.founder ? 'typed_f' : 'typed') + '</p>' : ''; }
  /* Le titre est traduit (server/titres.py) : un mot le dit à côté du journal, à la place de la rubrique, et le toucher montre le titre d'origine. */
  function translated(x) { return x.original ? ' <button type="button" class="n-tr" data-act="original" data-v="' + x.id + '" aria-pressed="false" title="' + esc(t('tr_go')) + '">' + t('tr_t') + '</button>' : ''; }
  function paperOf(x) { return x.paper || x.source; }          /* le nom du journal, d'après la liste des médias ; à défaut, son adresse */
  function secOf(x) { return x.section && STR[x.section] ? t(x.section) : ''; }
  /* « En bref » : le résumé d'un article, écrit par l'IA quand on le demande. Le bouton ne se montre que si le journal laisse lire l'article
     (x.tldr, server/bref.py). Il ouvre la zone de sa propre carte (.n-brief), et la referme. */
  function briefButton(x) { return AI && x.tldr ? '<button type="button" class="pill tldr" data-act="brief" data-v="' + x.id + '" aria-expanded="false">' + ico('spark') + '<span>' + t('tldr') + '</span></button>' : ''; }
  /* « Pour vous » seulement (server/pour_vous.py) : pourquoi cet article est là, en un mot ; le toucher ouvre la phrase entière. Ni l'un ni l'autre ne disent
     la note donnée, ou son sens. */
  function pickName(k) { return t(k.why === 'theme' ? 'th-' + k.theme : k.why === 'discovery' ? 'th_found' : 'pw_k_' + (k.why === 'reads' ? 'reads' : k.how)); }
  function pickedFor(x) { return x.pick ? '<button type="button" class="n-why" data-act="reason" data-v="' + x.id + '" aria-haspopup="dialog">' + esc(pickName(x.pick)) + '<i aria-hidden="true">i</i><span class="sr"> ' + t('pw_t') + '</span></button>' : ''; }
  function reasonPopup(x) {
    var k = x.pick, theme = k.theme && esc(t('th-' + k.theme));
    note(t('pw_t'), '<p>' + [k.why === 'start' ? t('pw_' + k.how) : theme ? t({ theme: 'pw_theme', reads: 'pw_reads' }[k.why] || 'pw_disc', theme) : '', k.why === 'start' || k.why === 'reads' || !k.how ? '' : t('pw_' + k.how), k.read ? t('pw_read') : '', k.rated ? t('pw_rated') : '', k.follow ? t('pw_follow') : k.backed ? t('pw_backed') : k.near ? t('pw_near') : '', k.up && (k.rated || k.backed || k.near || k.read) ? many('pw_up_1', 'pw_up_n', k.up) : ''].filter(Boolean).join(' ') + '</p>' +
      '<div class="pop-go"><button type="button" class="btn quiet" data-act="nw-mine">' + t('nw_mine_b') + '</button>' + (k.about && !calmed(k.about) ? '<button type="button" class="btn quiet" data-act="calm" data-v="' + x.id + '">' + t('ls_topic') + '</button>' : '') + '</div>');
  }
  /* Un article dans une liste, partout le même. La vue peut ajouter une mention au-dessus (x.mark), ou le mettre en avant (x.top : le premier du classement). */
  /* Partager un article : son titre, celui du journal, et l'adresse du journal, rien d'autre (ni pseudo, ni avis, ni communauté). Fermer la fenêtre du téléphone n'envoie et ne copie rien.
     Là où cette fenêtre n'existe pas, le même bouton copie l'adresse. line : dans « ⋯ », où il descend quand l'écran est trop étroit (fil.css). */
  function sendButton(x, line) {
    var name = t(navigator.share ? 'sh' : 'sh_copy');
    return '<button type="button" class="' + (line ? 'sh-m' : 'ib sh') + '" data-act="send-on" data-v="' + esc(x.url) + '" data-t="' + esc(x.original || x.title) + '"' + (line ? '>' + name : ' aria-label="' + name + '" title="' + name + '">' + ico('share')) + '</button>';
  }
  /* L'adresse d'une page d'Opidia à envoyer : elle donne à la messagerie le titre, quelques mots et l'image, puis ouvre l'app sur cette page (server/partage.py).
     Après « # », une messagerie ne lit rien. Le message porte le nom de la page, jamais la note donnée. */
  function pageLink(id) { return location.origin + '/api/p/' + id + (LANG === 'en' ? '?lang=en' : ''); }
  function sendPage(id, title) {
    var name = t(navigator.share ? 'sh_p' : 'sh_pc');
    return '<button type="button" class="ib" data-act="send-on" data-v="' + pageLink(id) + '" data-t="' + esc(title) + '" data-s="' + esc(t('sh_say', title)) + '" aria-label="' + name + '" title="' + name + '">' + ico('share') + '</button>';
  }
  /* Le partage du navigateur envoie l'adresse « canonical » de la page, quand elle en a une : sur un sujet ou un article, la même que celle du bouton. */
  function canonical(id) {
    var link = document.querySelector('link[rel="canonical"]');
    if (!id) { if (link) link.remove(); return; }
    if (!link) { link = document.createElement('link'); link.rel = 'canonical'; document.head.appendChild(link); }
    link.href = pageLink(id);
  }
  /* « Lien copié » ne s'affiche que si c'est fait. Sinon, le lien est montré, déjà sélectionné. */
  function copyLink(url) {
    function byHand() { note(t('cp_hand'), '<input class="cp" readonly value="' + esc(url) + '" aria-label="' + t('cp_hand') + '">'); var i = $('pop').querySelector('.cp'); i.focus(); i.select(); }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(function () { toast(t('cp_done')); }, byHand); else byHand();
  }
  /* Les gestes d'un article, dans le même ordre partout : voter, « En bref », les commentaires, partager, « ⋯ » */
  function newsActs(x, page) {
    return '<div class="acts">' + pushBox(x) + briefButton(x) + '<span class="ibs">' + (page ? '<button type="button" class="ib" data-act="to-talk" aria-label="' + t('to_talk') + '">' + ico('talk') + '<span id="a-count">' + (x.comments ? num(x.comments) : '') + '</span></button>' : talkPill('#link/' + x.id, x.comments, many('n_comment', 'n_comments', x.comments))) +
      sendButton(x) + dots(x, page) + '</span></div><div class="n-brief"></div>';
  }
  function newsCard(x) {
    var sec = secOf(x), title = '<b dir="auto">' + esc(x.title) + '</b>', from = '<strong>' + esc(paperOf(x)) + '</strong> ' + OUT + (sec && !x.original && !(x.pick && pickName(x.pick) === sec) ? '\u00a0· ' + sec : '') + '\u00a0· <time datetime="' + x.at + '">' + ago(x.at) + '</time>';
    return '<li class="ncard' + (x.top ? ' n-top' : '') + (x.image ? '' : ' nopic') + '" data-kind="link" data-id="' + x.id + '"' + (x.pick ? ' data-why="' + x.pick.why + '"' : '') + '><div class="n-body">' + (x.mark ? '<p class="n-mark">' + x.mark + '</p>' : '') +
      (x.original ? '<p class="n-src">' + pressLink(x, from) + translated(x) + '</p>' + pressLink(x, title) : pressLink(x, '<span class="n-src">' + from + '</span>' + title)) + typedNote(x) + pickedFor(x) + '</div>' +
      (x.image ? '<a class="n-pic" href="' + esc(x.url) + '" target="_blank" rel="noopener noreferrer nofollow" tabindex="-1" aria-hidden="true">' + shot(x.image) + '</a>' : '') +
      newsActs(x) + '</li>';
  }
  /* Un avis dans le fil : d'abord qui parle et, à côté, de quoi ; puis ce qui est dit.
     L'auteur est en avant : avec la photo du sujet en tête, on pourrait croire que c'est le sujet qui parle. */
  function opinion(x) {
    var about = x.topic ? '<a class="op-on" href="#topic/' + x.topic.id + '"><span><small>' + t('about') + '</small> <b dir="auto">' + esc(x.topic.title) + '</b></span>' + thumb(x.topic) + '</a>' :
      x.link ? '<a class="op-on" href="#link/' + x.link + '"><span><b>' + t('on_article') + '</b></span></a>' :
      x.blog ? '<a class="op-on" href="#blog/' + x.blog + '"><span><b>' + t('on_blog') + '</b></span></a>' : '';
    return '<li class="op" data-kind="comment" data-id="' + x.id + '"><div class="op-head"><div class="op-by">' + avatar(x.author.pseudo) + '<div>' + who(x.author, x.at, x.level) + '</div></div>' + about + '</div><p class="txt" dir="auto">' + esc(x.text) + '</p>' +
      '<div class="acts">' + pushBox(x) + (x.topic ? talkPill('#topic/' + x.topic.id, x.comments, many('n_reply', 'n_replies', x.comments)) : '') + dots(x) + '</div></li>';
  }
  /* La page d'un article : la photo du journal s'il en donne une, le journal, le titre, un
     bouton clair pour aller lire, puis qui l'a partagé. Le sujet relié vient en dernier, à part, avec son nom : « Sujet à noter ». */
  function aboutLine(topic) {
    return '<a class="about-l" href="#topic/' + topic.id + '">' + thumb(topic) + '<span><small>' + t('about_rate') + '</small><b dir="auto">' + esc(topic.title) + '</b></span><i aria-hidden="true">›</i></a>';
  }
  function articlePage(x) {
    return '<article class="lead art" data-kind="link" data-id="' + x.id + '">' + shot(x.image) +
      '<p class="art-src">' + esc(paperOf(x)) + (secOf(x) ? ' <span>· ' + secOf(x) + '</span>' : '') + translated(x) + '</p><h1 class="art-t" tabindex="-1" dir="auto">' + esc(x.title) + '</h1>' + typedNote(x) +
      '<p class="art-go"><a class="btn" href="' + esc(x.url) + '" target="_blank" rel="noopener noreferrer nofollow">' + t('read_at', esc(paperOf(x))) + ' ' + OUT + '</a></p>' + newsActs(x, true) +
      '<p class="by art-by">' + avatar(x.author.founder ? 'O' : x.author.pseudo, 'xs') + '<span>' + t('shared_by') + ' ' + person(x.author) + ' · ' + ago(x.at) + '</span></p><p class="art-n"><button type="button" class="lnk" data-act="why" data-v="' + x.id + '">' + t('wy_why') + '</button>' + arrowsButton() + (COMM ? '<button type="button" class="lnk comm-l" data-act="comm-to" data-v="' + esc(x.url) + '">' + t('comm_to') + ' ›</button>' : '') + '</p>' +
      (x.topic ? aboutLine(x.topic) : x.mine ? '<div class="slot opts"><button type="button" class="lnk" data-act="about-open">' + t('about_go') + '</button></div>' : '') + '</article>';
  }
  /* « En bref » : le résumé des commentaires, écrit par l'IA quand on le demande (server/posts.py, summary). Le bouton ne se montre que si l'IA est
     branchée et que la discussion compte plus de cinq commentaires (thread le règle, d'après le nombre donné par le serveur). */
  function tldrButton() { return AI ? '<button type="button" class="pill tldr" data-act="tldr" hidden>' + ico('spark') + '<span>' + t('tldr') + '</span></button>' : ''; }
  function threadHead() { return '<div class="th-h"><h2 class="h" id="l-count">' + t('comments') + '</h2>' + tldrButton() + '</div><div id="tldr"></div>'; }
  /* Un texte long dans une liste : sa catégorie et son temps de lecture, son titre, son début. Le reste se lit sur sa page. */
  function mins(x) { return t(x.section) + ' · ' + t('mins', num(x.minutes)); }
  function blogCard(x) {
    return '<li class="op" data-kind="blog" data-id="' + x.id + '"><a class="bl-go" href="#blog/' + x.id + '"><small>' + mins(x) + '</small><b dir="auto">' + esc(x.title) + '</b><span dir="auto">' + esc(x.text) + '</span></a>' +
      '<div class="op-by">' + avatar(x.author.pseudo, 'sm') + '<div>' + who(x.author, x.at, x.level) + '</div></div>' +
      '<div class="acts">' + pushBox(x) + talkPill('#blog/' + x.id, x.comments, many('n_comment', 'n_comments', x.comments)) + dots(x) + '</div></li>';
  }
  /* Un article sans photo, parce que le journal ne répondait pas quand on l'a partagé : le serveur relit sa page (server/posts.py, read_again), et la
     photo prend sa place à l'écran. Un journal qui refuse n'est pas redemandé. */
  var ASKED = {};
  function lookAgain(items) {
    if (!ME.complete) return;
    items.filter(function (x) { return x.silent && !ASKED[x.id]; }).slice(0, 4).forEach(function (x) {
      ASKED[x.id] = 1;
      api('POST', 'links/' + x.id + '/photo').then(function (d) {
        var el = main.querySelector('[data-kind="link"][data-id="' + x.id + '"]');
        x.image = d.image; x.title = d.title; x.original = d.original; x.typed = d.typed; x.tldr = d.tldr;
        if (d.image && el && !el.querySelector('.n-brief').firstChild) el.outerHTML = el.matches('.art') ? articlePage(x) : newsCard(x);          /* un résumé ouvert reste ouvert */
      }, function () {});
    });
  }
  /* Des articles dont on ne sait pas encore si le journal les laisse lire : le serveur essaie, quelques-uns à la fois (server/bref.py, fill), et le
     bouton « En bref » prend sa place sur les cartes déjà à l'écran. */
  function askBriefs(items, turn) {
    if (!AI || !ME.complete || !turn && !items.some(function (x) { return x.tldr === null; })) return;
    api('POST', 'links/tldr').then(function (d) {
      Object.keys(d.done).forEach(function (id) {
        var x = LINKS[id], el = main.querySelector('[data-kind="link"][data-id="' + id + '"] .acts');
        if (x) x.tldr = d.done[id];
        if (x && x.tldr && el && !el.querySelector('.tldr')) el.querySelector('.push').insertAdjacentHTML('afterend', briefButton(x));
      });
      if (d.more && (turn || 0) < 8) askBriefs([], (turn || 0) + 1);
    }, function () {});
  }
  /* Après un partage, l'IA lit les derniers titres et les traduit (server/themes.py, server/titres.py), quelques-uns à la fois. Celui qu'on vient de partager
     change à l'écran si sa page est encore ouverte. */
  function readTitles(id, turn) {
    api('POST', 'links/themes').then(function (d) {
      if (turn === 1 && route === 'link/' + id) api('GET', 'links/' + id).then(function (x) {
        var el = main.querySelector('.art[data-id="' + id + '"]');
        if (!el || !x.original || el.querySelector('.n-tr')) return;
        LINKS[id] = x; el.querySelector('.art-t').textContent = x.title; el.querySelector('.art-src').insertAdjacentHTML('beforeend', translated(x));
      }).catch(function () {});
      if (d.more && turn < 8) readTitles(id, turn + 1);
    }, function () {});
  }
  function post(x) { return x.type === 'link' ? newsCard(x) : x.type === 'blog' ? blogCard(x) : opinion(x); }
  /* Écrire un texte long. Le brouillon reste sur l'appareil : changer d'écran ou fermer la page ne fait rien perdre. */
  function draft() { var d = null; try { d = JSON.parse(load(DRAFT) || 'null'); } catch (err) {} return d && d.who === ME.pseudo && (d.title || d.text) ? d : null; }
  function keepDraft(f) { store(DRAFT, JSON.stringify({ who: ME.pseudo, section: f.section.value, title: f.title.value, text: f.long.value })); }
  function blogForm() {
    var d = draft() || {};
    return '<form class="form card" data-form="blog"><label>' + t('category') + '<select name="section" required><option value="" disabled' + (d.section ? '' : ' selected') + '>' + t('pick_cat') + '</option>' +
      SECTIONS.map(function (s) { return '<option value="' + s + '"' + (s === d.section ? ' selected' : '') + '>' + t(s) + '</option>'; }).join('') + '</select></label><p class="mut small" data-left></p>' +
      '<label>' + t('blog_title') + '<input name="title" type="text" required maxlength="120" autocomplete="off" value="' + esc(d.title || '') + '"></label>' +
      '<label>' + t('blog_text') + '<textarea name="long" rows="10" required maxlength="' + MAX_BLOG + '">' + esc(d.text || '') + '</textarea></label><p class="mut small">' + t('draft_kept') + '</p><p class="err" role="alert"></p>' +
      '<div class="go"><button class="btn" type="submit">' + t('publish') + '</button><button type="button" class="lnk" data-act="unblog">' + t('cancel') + '</button><small data-count></small></div></form>';
  }
  function blogsLeft(f) {
    var b = f.section.value && line(f.section.value).blogs, box = f.querySelector('[data-left]');
    box.textContent = !b ? '' : b.left ? many('left_b', 'left_bs', b.left) : t('none_b'); box.classList.toggle('down', !!b && !b.left);
    f.querySelector('[type=submit]').disabled = !!b && !b.left;
  }
  function countLong(f) { f.querySelector('[data-count]').textContent = num(f.long.value.length) + ' / ' + num(MAX_BLOG); }
  /* Écrire : une ligne qui s'ouvre quand on appuie dessus. Sans parent, elle reste en bas de l'écran, sous les commentaires. */
  function writeForm(parent) {
    var b = parent ? BAL.replies : line(talk.section).comments, label = esc(parent ? t('your_reply') : t('write_one', num(b.left)));
    return '<form class="write' + (parent ? ' open' : ' dock') + '" data-form="comment" data-parent="' + (parent || '') + '">' + avatar(ME.pseudo, 'sm') + '<div class="field"><textarea name="text" rows="1" maxlength="' + MAX_TEXT + '" placeholder="' + label + '" aria-label="' + label + '"></textarea><p class="left">' + (parent ? many('left_r', 'left_rs', b.left) : t(b.left > 1 ? 'left_cs' : 'left_c', t(talk.section), num(b.left))) + '</p><p class="err" role="alert"></p><div class="go"><small data-count></small><button type="button" class="lnk" data-act="unwrite">' +
      t('cancel') + '</button><button class="btn" type="submit">' + t('publish') + '</button></div></div></form>';
  }
  /* En bas des commentaires : la ligne pour écrire ou, quand le solde est vide, pourquoi on ne peut plus */
  function dockForm() { return line(talk.section).comments.left ? writeForm() : '<p class="dock full">' + ico('talk') + '<span>' + t('none_c', t(talk.section)) + '</span></p>'; }
  function grow(area) { area.style.height = 'auto'; area.style.height = Math.min(area.scrollHeight + area.offsetHeight - area.clientHeight, 240) + 'px'; }
  function closeWrite(f) { f.reset(); grow(f.text); f.classList.remove('open'); f.querySelector('.err').textContent = f.querySelector('[data-count]').textContent = ''; f.text.blur(); }
  function shareForm(topic) {
    return '<form class="form card" data-form="share" data-topic="' + (topic || '') + '" data-section="' + (topic ? talk.section : '') + '"><p class="dest">' + t('dest') + '<small>' + t('dest_s') + (COMM ? ' <a href="communautes.html#une">' + t('dest_c') + '</a>' : '') + '</small></p><label>' + t('share_url') + '<input name="url" type="text" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="https://"></label><p class="mut small sh-press">' + t('sh_press') + ' ' + mediasLink() + '</p><div class="look" aria-live="polite"></div><p class="err" role="alert"></p><div class="go"><button class="btn" type="submit">' + t('propose') + '</button><button type="button" class="lnk" data-act="unshare">' + t('cancel') + '</button>' + shareLeft() + '</div></form>';
  }
  /* La liste des médias dont on peut partager un article (server/medias.py). Le pays de la personne vient en premier. */
  var MEDIAS = null;
  function mediasLink() { return '<button type="button" class="lnk" data-act="medias">' + t('sh_list') + '</button>'; }
  function mediasPopup() {
    var by = {}, lands;
    MEDIAS.forEach(function (m) { (by[m[0]] = by[m[0]] || []).push(m); });
    lands = Object.keys(by).map(function (c) { return { id: c, name: country(c) }; }).sort(function (a, b) { return (b.id === ME.country) - (a.id === ME.country) || a.name.localeCompare(b.name, LANG); });
    popup('<h2 id="pop-t">' + t('md_t') + '</h2><p class="mut">' + t('md_p', num(MEDIAS.length), num(lands.length)) + '</p><input type="search" class="pf-q md-q" placeholder="' + esc(t('md_find')) + '" aria-label="' + esc(t('md_find')) + '" autocomplete="off" autocapitalize="off" spellcheck="false">' +
      lands.map(function (c) { return '<section class="md"><h3>' + esc(c.name) + '</h3><ul>' + by[c.id].map(function (m) { return '<li><bdi>' + esc(m[1]) + '</bdi> <small>' + esc(m[2]) + '</small></li>'; }).join('') + '</ul></section>'; }).join('') +
      '<p class="md-0" role="status"></p><div class="pop-go"><p class="mut small">' + t('md_miss') + ' <button type="button" class="lnk" data-act="md-tell">' + t('md_tell') + '</button></p><button type="button" class="btn" data-act="pop-close">' + t('close') + '</button></div>', true);
  }
  function mediasFind(q) {          /* un pays trouvé montre tous ses médias */
    var seen = 0; q = plain(q.trim());
    $('pop').querySelectorAll('.md').forEach(function (box) {
      var land = plain(box.firstChild.textContent).indexOf(q) > -1, n = 0;
      box.querySelectorAll('li').forEach(function (li) { li.hidden = !land && plain(li.textContent).indexOf(q) < 0; if (!li.hidden) n++; });
      box.hidden = !n; seen += n;
    });
    $('pop').querySelector('.md-0').textContent = seen ? '' : t('md_none');
  }
  /* Le sujet de l'article : facultatif, cherché sur Wikipédia. Dans le formulaire de partage et, pour un article déjà partagé sans sujet, sur sa page. */
  function aboutField(alone) {
    return '<div class="about"><label>' + t(alone ? 'about_s' : 'about_t') + '<input name="about" type="search" autocomplete="off" enterkeyhint="search" maxlength="80" placeholder="' + esc(t('about_ph')) + '"></label><p class="mut small">' + esc(t('about_why')) + '</p><div class="about-list" aria-live="polite"></div></div>';
  }
  function aboutFind(f) {
    var box = f.querySelector('.about'), out = box.querySelector('.about-list'), q = f.about.value.trim(), key = LANG + '|' + q.toLowerCase();
    clearTimeout(box.timer); box.asked = q; f.querySelector('.err').textContent = '';
    if (q.length < 2) { out.innerHTML = ''; return; }
    if (!out.firstChild) out.innerHTML = '<p class="mut small">' + t('finding') + '</p>';
    box.timer = setTimeout(function () {
      (known[key] ? Promise.resolve(known[key]) : askWikipedia(q, LANG)).then(function (list) {
        if (list) known[key] = list;
        if (box.asked !== q || !out.isConnected) return;
        box.list = (list || []).slice(0, WIKI_FIRST);
        out.innerHTML = box.list.length ? '<ol>' + box.list.map(function (x, i) { return foundRow(x, i, 'about'); }).join('') + '</ol>' : '<p class="mut small">' + t(list ? 'find_none' : 'find_down') + '</p>';
      });
    }, 350);
  }
  function aboutShow(f, d) {        /* le sujet choisi ; sa catégorie devient celle de l'article */
    var box = f.querySelector('.about');
    f.chosen = d; f.querySelector('.err').textContent = '';
    box.innerHTML = '<p class="lab">' + t(f.section ? 'about_t' : 'about_s') + '</p><div class="sheet"><p dir="auto"><b>' + esc(d.title) + '</b></p><p class="mut small">' + (f.section ? t(d.section) + ' · ' : '') + t('about_why') + '</p></div><button type="button" class="lnk" data-act="about-change">' + t('about_change') + '</button>';
    if (f.section) { f.section.value = d.section; f.section.closest('label').hidden = true; articlesLeft(f); }
  }
  /* Dès que le lien est collé, le serveur lit le titre et la photo chez le journal. S'il ne les donne pas, on demande le titre. */
  function look(f, sure) {
    var url = f.url.value.trim(), box = f.querySelector('.look');
    if (url === f.seen && (f.asked || !sure)) return f.looking;
    if (!sure) f.querySelector('[type=submit]').disabled = false;
    f.seen = url; f.known = f.chosen = null; f.asked = false; box.innerHTML = ''; f.querySelector('.err').textContent = '';
    if (!sure && !/^(https?:\/\/)?[^\s\/]+\.[^\s\/]{2,}\/./i.test(url)) return (f.looking = Promise.resolve());
    f.asked = true; box.innerHTML = '<p class="mut small">' + t('reading') + '</p>';
    return (f.looking = api('POST', 'preview', { url: url }).then(function (d) {
      if (f.seen !== url) return;
      f.known = d.known;
      var own = f.getAttribute('data-section'), cat = '<label' + (own ? ' hidden' : '') + '>' + t('category') + '<select name="section">' + SECTIONS.map(function (s) { return '<option value="' + s + '"' + (s === (own || d.section) ? ' selected' : '') + '>' + t(s) + '</option>'; }).join('') + '</select></label><p class="mut small" data-left></p>';
      if (!own) cat = aboutField() + cat;
      box.innerHTML = d.known ? '<p><b>' + t('known_go') + '</b> <a href="#link/' + d.known + '">' + t('see') + '</a></p>' :
        d.title ? '<div class="sheet">' + shot(d.image) + '<p dir="auto"><b>' + esc(d.title) + '</b></p><p class="mut small">' + esc(d.source) + '</p></div>' + cat :
        '<label>' + t('share_title') + '<textarea name="title" rows="3" maxlength="200">' + esc(d.guess) + '</textarea></label>' + (d.guess ? tip('no-title', esc(t('no_title_s', d.source)), t('share_title'), para(esc(t('no_title', d.source)))) : '<p class="mut small">' + esc(t('no_title_2', d.source)) + '</p>') + cat;
      if (f.section) articlesLeft(f);
    }, function (err) {
      if (f.seen !== url) return;
      f.seen = null; box.innerHTML = ''; f.querySelector('.err').textContent = message(err);
      throw err;
    }));
  }
  function articlesLeft(f) {
    var a = line(f.section.value).articles, box = f.querySelector('[data-left]');
    box.textContent = a.left ? many('left_a', 'left_as', a.left) : t('none_a'); box.classList.toggle('down', !a.left);
    f.querySelector('[type=submit]').disabled = !a.left;
  }
  function shareButton() { return '<button type="button" class="btn quiet" data-act="share">' + t('share') + '</button>'; }
  function shareLeft() { return ME.complete ? '<small id="share-left">' + t('n_left', num(BAL.articles)) + '</small>' : ''; }
  function empty(text) { return '<p class="empty">' + esc(text) + '</p>'; }

  /* ------------------------------------------------------------ Popularité, écran 1 : noter, une carte à la fois */
  var DECK = null;        /* les cartes à noter : la première est celle qu'on voit */
  /* Commenter depuis la carte : une fenêtre s'ouvre par-dessus, la carte reste où elle est */
  function writePopup(x) {
    var s = line(x.section), b = s && s.comments, head = '<h2 id="pop-t">' + esc(x.title) + '</h2>';
    if (!b || !b.left) { popup(head + '<p>' + esc(t('none_c', t(x.section))) + '</p><div class="pop-go"><button type="button" class="btn" data-act="pop-close">' + t('close') + '</button></div>'); return; }
    popup(head + '<form class="write open" data-form="deck-comment" data-id="' + x.id + '">' + avatar(ME.pseudo, 'sm') + '<div class="field"><textarea name="text" rows="3" required maxlength="' + MAX_TEXT + '" placeholder="' + esc(t('your_comment')) + '" aria-label="' + esc(t('your_comment')) + '"></textarea>' +
      '<p class="left">' + t(b.left > 1 ? 'left_cs' : 'left_c', t(x.section), num(b.left)) + '</p><p class="err" role="alert"></p><div class="go"><small data-count></small><button type="button" class="lnk" data-act="pop-close">' + t('cancel') + '</button><button class="btn" type="submit">' + t('publish') + '</button></div></div></form>');
    $('pop').querySelector('textarea').focus();
  }
  /* Les cartes passées. Passer n'est pas un avis : le serveur n'en garde rien. C'est ce navigateur qui s'en souvient, pour ce compte : la liste
     des identifiants de ces pages, rangés par numéro, donc sans dire quand ni dans quel ordre elles ont été passées. Le nom du tiroir vient du
     serveur (shelf, server/accounts.py) et ne dit pas de quel compte il s'agit. La liste s'efface quand on se déconnecte, quand on supprime son
     compte ou avec « Effacer les cartes passées ». Si le navigateur refuse de garder quelque chose, elle ne tient que le temps de la visite. */
  var SKIP = {}, SKIP_OK = false, SKIP_LOT = 500;          /* SKIP_LOT : autant que SKIP_MAX, dans server/pile.py */
  function skipKey() { return 'opidia-passees-' + ME.shelf; }
  function skipRead() {
    var out = {}, list;
    try { list = JSON.parse(localStorage.getItem(skipKey()) || '[]'); } catch (err) { list = []; }
    if (Array.isArray(list)) list.forEach(function (q) { if (/^Q[1-9]\d{0,11}$/.test(q)) out[q] = 1; });
    return out;
  }
  function skipKeep(id, on) {          /* on relit la liste avant d'écrire : un autre onglet a pu la changer */
    if (SKIP_OK) SKIP = skipRead();
    if (id) { if (on) SKIP[id] = 1; else delete SKIP[id]; }
    try {
      if (!SKIP_OK && id) return;
      localStorage.setItem(skipKey(), JSON.stringify(Object.keys(SKIP).sort(function (x, y) { return x.slice(1) - y.slice(1); })));
      SKIP_OK = localStorage.getItem(skipKey()) !== null;
    } catch (err) { SKIP_OK = false; }
  }
  function skipStart() { SKIP = skipRead(); skipKeep(); }
  function skipForget(leaving) { SKIP = {}; if (leaving && MYIA) MYIA.forget(); try { localStorage.removeItem(skipKey()); if (leaving) { localStorage.removeItem(flowKey()); localStorage.removeItem(openKey()); localStorage.removeItem(lessKey()); } } catch (err) {} }          /* leaving : on se déconnecte, ou le compte est supprimé */
  function skipCount() { return Object.keys(SKIP).length; }
  /* Où en est la suite de « Mes centres d'intérêt ». Comme les cartes passées : dans ce navigateur, pour ce compte, et effacé avec elles.
     draw : un nombre tiré au hasard ici, qui sert à tirer les découvertes. at : pour chaque vue, l'état reçu avec la dernière carte notée ou passée ; le serveur
     reprend à la suivante. Une carte qu'on a seulement vue ne compte pas. n, passed : le début de la suite, pour la question posée après dix cartes. */
  var FLOW = null;
  function flowKey() { return 'opidia-suite-' + ME.shelf; }
  function flowKeep(next) { FLOW = next; store(flowKey(), JSON.stringify(FLOW)); }
  function flowStart() {
    var d = null;
    try { d = JSON.parse(localStorage.getItem(flowKey())); } catch (err) {}
    FLOW = d && d.at && d.n >= 0 && d.passed >= 0 && d.draw > 0 && d.draw < 2147483648 && d.draw % 1 === 0 ? d : { draw: 1 + Math.floor(Math.random() * 2147483646), at: {}, n: 0, passed: 0 };
  }
  function flowStep(d, x, passed) {          /* la carte est notée ou passée. Rend ce qu'il y avait avant, pour « Annuler » */
    var was = FLOW, at = {};
    if (!x.state) return null;
    at[d.kind] = x.state;
    flowKeep({ draw: was.draw, at: Object.assign({}, was.at, at), n: was.n + 1, passed: was.passed + (passed && was.n < 10 ? 1 : 0) });
    return was;
  }
  function flowing() { return PILE ? PILE.interest_order.length > 0 : !!ME.themed; }

  var KEPT = null, deckAt = 0;        /* le paquet qu'on a quitté : on retrouve la même carte en revenant d'un sujet. deckAt : la dernière demande partie ; une réponse plus ancienne est ignorée */
  /* Ce qui a servi à choisir les cartes. Si l'un de ces choix change, le paquet d'avant ne sert plus. */
  function deckKey() { return JSON.stringify([S.kind, LANG, S.kind === 'things' ? '' : S.visit, PILE && pileBody()]); }
  function deckAsk(body, state) {          /* state : où reprendre la suite des thèmes, quand la carte en cours n'est pas encore partie */
    var kind = S.kind;
    if (kind !== 'things' && S.visit) body.country = S.visit;
    if (flowing()) { body.draw = FLOW.draw; if (state || FLOW.at[kind]) body.state = state || FLOW.at[kind]; }
    return api('POST', 'deck?kind=' + kind, body);
  }
  /* Une carte passée ne revient pas toute seule, quelle que soit la réponse qui arrive ou le paquet qu'on reprend. Dans « Revoir les cartes passées », c'est l'inverse. */
  function deckClean(d) {
    var n = d.cards.length;
    d.cards = d.cards.filter(function (x) { return d.review ? SKIP[x.id] && !d.seen[x.id] : !SKIP[x.id]; });
    d.left = Math.max(0, d.left - n + d.cards.length);
    return d;
  }
  function deckGet(review, state) {
    var ids = Object.keys(SKIP), seen = review ? review.seen || {} : null;
    if (review) ids = ids.filter(function (q) { return !seen[q]; });
    return (review ? deckLots(ids, 0) : ids.length > SKIP_LOT ? deckScan(ids, 0) : deckAsk({ skip: ids }, state)).then(function (d) {
      if (d.shelf !== ME.shelf) { location.reload(); throw { error: 'sign_in' }; }          /* un autre compte est entré depuis un autre onglet */
      d.key = deckKey(); d.at = Date.now(); d.review = !!review; d.seen = seen;
      return deckClean(d);
    });
  }
  /* Des cartes proches des pages qu'on vient de noter (server/clickstream.py). `again` dit après combien de notes les redemander : après la première, puis
     toutes les quatre. La demande part pendant que le résultat s'affiche. On ne l'attend pas : si elle n'est pas là quand la carte s'en va, les cartes
     déjà reçues continuent, et on redemande à la note suivante. Sans thèmes, le nouveau paquet s'ouvre sur une page proche : AFAR compte les cartes
     notées depuis la précédente, pour qu'il y en ait toujours trois entre deux. Avec des thèmes, la suite le compte elle-même (x.state). */
  var AFAR = { n: 3, x: null };
  function deckSoon(mine, x, lv) {
    if (AFAR.x !== x) { AFAR.n = x.related ? 0 : AFAR.n + 1; AFAR.x = x; }
    if (!mine.again || mine.review || lv === 'none' || (mine.noted = (mine.noted || 0) + 1) < mine.again || !x.state && AFAR.n < 3 || skipCount() > SKIP_LOT) return;
    var at = deckAt;
    deckGet(null, x.state).then(function (d) { if (at === deckAt && DECK === mine && mine.cards[0] === x && d.cards.length) { mine.soon = d; loadFace(d.cards[0]); } }, function () {});
  }
  function deckTake(mine) {          /* la carte vient de partir : le nouveau paquet, s'il est là. from : le paquet d'avant, pour « Annuler » */
    var d = mine.soon;
    mine.soon = null;
    if (!d || DECK !== mine || d.key !== deckKey() || !deckClean(d).cards.length) return mine;
    d.last = mine.last; d.last.from = mine; mine.last = null;
    return (DECK = d);
  }
  /* Plus de cartes passées qu'une demande n'en accepte : le serveur donne l'ordre de la pile par lots, on y retire celles qu'on a passées, puis on
     demande les suivantes. Un lot entièrement passé ne veut pas dire que la sélection est vide. */
  function deckScan(ids, at) {
    return deckAsk({ skip: ids.slice(0, SKIP_LOT), scan: at }).then(function (d) {
      var fresh = d.ids.filter(function (q) { return !SKIP[q]; }), lots = [], i;
      if (fresh.length) return deckAsk({ only: fresh.slice(0, d.flow ? SKIP_LOT : 20) }).then(function (e) { e.left = fresh.length + (d.next === null ? 0 : 1); return e; });
      if (d.next !== null) return deckScan(ids, d.next);
      for (i = 0; i < ids.length; i += SKIP_LOT) lots.push(deckAsk({ only: ids.slice(i, i + SKIP_LOT), review: true }));
      return Promise.all(lots).then(function (all) { d.skipped = all.reduce(function (n, e) { return n + e.left; }, 0); d.left = Math.max(0, d.left - d.skipped); return d; });
    });
  }
  function deckLots(ids, i) {          /* les cartes à revoir : celles de la sélection en cours, un lot après l'autre */
    return deckAsk({ only: ids.slice(i, i + SKIP_LOT), review: true }).then(function (d) { return d.cards.length || i + SKIP_LOT >= ids.length ? d : deckLots(ids, i + SKIP_LOT); });
  }
  /* Aller chercher des cartes et les montrer. last : la carte d'avant, pour « Annuler ». Seule la dernière demande compte. */
  function deckLoad(review, last) {
    var mine = ++deckAt;
    return deckGet(review).then(function (d) {
      if (mine !== deckAt) return;
      if (route !== 'rate') { KEPT = null; return; }
      d.last = last || null; DECK = d; drawBar(); drawDeck();
    }, function (err) {
      if (mine !== deckAt || route !== 'rate' || !$('deck') || err.error === 'sign_in') return;
      $('deck').innerHTML = '<div class="empty" id="deck-off"><p><b>' + t('dk_off') + '</b></p><p style="margin-top:6px">' + esc(message(err)) + '</p><p style="margin-top:14px"><button type="button" class="btn" data-act="deck-retry">' + t('retry') + '</button></p></div>';
      $('deck').classList.remove('wait');
      DECK = null; deckRetry = function () { deckLoad(review, last); };
    });
  }
  var deckRetry = null;
  function deckNext(mine) {          /* la carte d'avant est partie : la suivante, ou la suite du paquet */
    if (DECK !== mine) return;
    if (mine.cards.length) drawDeck(); else deckLoad(mine.review ? mine : null, mine.last);
  }
  /* On revient sur l'onglet, ou un autre onglet a passé des cartes : on relit la liste et on les retire */
  function skipBack() {
    var d = DECK, first = d && d.cards[0];
    if (!ME || !SKIP_OK) return;
    SKIP = skipRead();
    if (KEPT) deckClean(KEPT);
    if (!d || d.busy) return;
    deckClean(d);
    if (d.cards[0] !== first) deckNext(d);
  }
  window.addEventListener('storage', function (e) { if (ME && (e.key === null || e.key === skipKey())) skipBack(); });
  window.addEventListener('pageshow', function (e) { if (e.persisted) skipBack(); });
  document.addEventListener('visibilitychange', function () { if (!document.hidden) skipBack(); });

  /* Les résultats qui se sont ouverts sur des pages que la personne a notées (server/topics.py, news). Une ligne sous le
     classement ; on la touche : la liste, avec l'avis général de chaque page. Vue une fois, la ligne part. */
  var NEWS = null;
  function newsGet() {
    if (NEWS && NEWS.lang === LANG && Date.now() - NEWS.at < 3e5) return Promise.resolve(NEWS);
    return api('GET', 'news').then(function (d) { d.at = Date.now(); d.lang = LANG; return (NEWS = d); }, function () { return { n: 0, items: [] }; });      /* sans réponse : pas de ligne, le classement vient quand même */
  }
  function newsLine(d) { return d.n ? '<button type="button" class="nw" data-act="news-open" aria-haspopup="dialog"><i aria-hidden="true"></i><span><b>' + many('nw_one', 'nw_many', d.n) + '</b></span><i class="nw-go" aria-hidden="true">›</i></button>' : ''; }
  function fabNews() { return ME && (ME.pioneer || ME.workshop) ? FAB : 0; }
  function pileGet() { return PILE ? Promise.resolve(PILE) : api('GET', 'pile').then(function (d) { return (PILE = d); }); }
  function viewRate() {
    var old = DECK || KEPT;
    KEPT = null;
    if (old && (old.key !== deckKey() || Date.now() - old.at > 18e5 || !deckClean(old).cards.length)) old = null;
    var mine = ++deckAt;
    return Promise.all([old || deckGet(), pileGet()]).then(function (got) {
      if (mine === deckAt || !DECK) { DECK = got[0]; DECK.key = deckKey(); }
      return '<h1 class="sr">' + t('rate') + '</h1><div id="dbar">' + barHTML() + '</div><div id="deck">' + deckHTML() + '</div>';
    });
  }
  /* Les filtres, au-dessus des cartes. C'est le réglage « Mes cartes à noter » (Autre, Réglages), à portée de main : les mêmes choix, enregistrés au
     même endroit (server/pile.py). L'ordre se change d'un geste ; le bouton « Filtres » ouvre le reste : le pays, les catégories, en vie ou disparues. */
  var ORDER = ['suggest', 'most', 'near', 'known', 'any'];
  function orderOf(p) { return p.order !== 'mix' ? p.order : p.rules.length === 1 ? p.rules[0] : 'mix'; }
  function orderSet(p, v) { if (v === 'suggest' || v === 'most') p.order = v; else if (v !== 'mix') { p.order = 'mix'; p.rules = [v]; } }
  function landName(code) { return code ? country(code) : t('pl_all_countries'); }
  function landList(list, now, bare) {          /* les pays par ordre alphabétique, « Tous les pays » en tête, et celui qu'on a choisi même s'il n'a plus rien. bare : sans les nombres */
    if (now && !list.some(function (c) { return c.id === now; })) list = list.concat([{ id: now, n: 0 }]);
    return [['all', t('pl_all_countries')]].concat(list.map(function (c) { return [c.id, country(c.id) + (bare ? '' : ' (' + num(c.n) + ')')]; }).sort(function (a, b) { return a[1].localeCompare(b[1], LANG); }));
  }
  function groupsIn(p, kind) { return p.known[kind].filter(function (g) { return p.groups.indexOf(g) > -1; }); }
  function rolesIn(p, kind) { return p.roles.filter(function (r) { return (kind === 'people') === !!ROLE_HOME[r]; }); }
  function barHTML() {
    var kind = S.kind, d = DECK, mine = groupsIn(PILE, kind), fine = rolesIn(PILE, kind), n = mine.length + fine.length, on = n + (kind !== 'people' ? 0 : (PILE.life ? 1 : 0) + (d.from === 'choice' && d.country && d.country !== ME.country ? 1 : 0)),
      what = fine.length ? (mine.length === 1 ? [t(mine[0])] : []).concat(t('r-' + fine[0])).join(' · ') + (fine.length > 1 ? ' +' + (fine.length - 1) : '') : n ? t(mine[0]) + (n > 1 ? ' +' + (n - 1) : '') : '',
      orders = ORDER.map(function (o) { return [o, t('pl_' + o)]; }), order = orderOf(PILE);
    if (order === 'mix') orders.push(['mix', t('pl_mix')]);
    /* Une seule ligne, pour que la photo reste grande. on : ce qu'on a choisi derrière le bouton. Avec une catégorie choisie, la ligne se fait glisser sur un téléphone */
    return '<div class="bar one">' + seg('deck-kind', t('popularity'), kind, KINDS.map(function (k) { return [k, t(k)]; })) +
      '<button type="button" class="fil-b" data-act="pf"' + (on ? ' data-on' : '') + ' aria-haspopup="dialog" aria-label="' + t('pf') + (on ? ' (' + on + ')' : '') + '">' + ico('filter') + (on ? '<b>' + on + '</b>' : '') + '</button>' +
      (n ? '<button type="button" class="pf-on" data-act="pf-off" aria-label="' + esc(t('pf_off', what)) + '"><span>' + esc(what) + '</span>' + ico('x') + '</button>' : '') +
      picker('pf-order', t('pl_rules'), order, orders) + '</div>' + barNote(d);
  }
  function barNote(d) {
    if (d.review) return '<p class="note-l">' + t('rev_now') + ' <button type="button" class="lnk" data-act="deck-back">' + t('rev_back') + '</button></p>';
    if (d.from === 'ask') return '<div class="lead-in land-ask"><p>' + t('land_ask') + '</p>' + picker('pf-first', t('pl_country'), '', [['', t('land_pick')]].concat(landList(PILE.countries).slice(1))) + '<button type="button" class="btn quiet" data-act="pf-every">' + t('pl_all_countries') + '</button></div>';
    if (d.from === 'empty') return '<p class="note-l">' + esc(t('land_empty', country(ME.country))) + '</p>';
    if (d.from === 'visit') return '<p class="note-l">' + t('land_visit') + ' <button type="button" class="lnk" data-act="pf-every">' + t('land_keep') + '</button></p>';
    return '';
  }
  function drawBar() {          /* la ligne reste où on l'avait fait glisser */
    var box = $('dbar'), x;
    if (!box || !DECK) return;
    x = box.firstChild.scrollLeft; box.innerHTML = barHTML(); box.firstChild.scrollLeft = x;
  }
  /* La photo garde les proportions qu'elle a sur Wikipédia : elle n'est jamais recadrée. La carte a toujours
     la même hauteur (les boutons ne bougent pas), et sa largeur suit la photo. */
  var RATIO = {};
  function face(x, bare) {          /* toute la carte ouvre la page (.face-go) ; la bulle et le signet sont des boutons à part, posés dessus. bare : sans eux, avec le rôle précis (« Films »), et un logo sur fond blanc, comme sur Wikipédia */
    return '<div class="face' + (bare && /\.svg|logo|wordmark|sigla/i.test(x.image || '') ? ' plain' : '') + '" data-act="open" data-id="' + x.id + '" style="--h:' + hue(x.title) + '">' +
      (x.image ? '<img class="face-bg" src="' + esc(x.image) + '" alt="" draggable="false" referrerpolicy="no-referrer"><img class="face-pic" src="' + esc(x.image) + '" alt="" draggable="false" referrerpolicy="no-referrer">' : '<span class="face-no" aria-hidden="true">' + esc(Array.from(x.title)[0]) + '</span>') +
      '<span class="face-tag">' + (bare && x.roles.length ? t((STR['one-' + x.roles[0]] ? 'one-' : 'r-') + x.roles[0]) : tagHTML(x)) + '</span><span class="face-txt" aria-hidden="true"><b dir="auto">' + esc(x.title) + '</b><small dir="auto">' + esc(x.desc) + '</small></span><span class="face-i" aria-hidden="true">i</span>' +
      '<button type="button" class="face-go" data-act="open" data-id="' + x.id + '" aria-label="' + esc(x.title + (x.desc ? ' · ' + x.desc : '')) + '"></button>' +
      (bare ? '' : '<button type="button" class="face-c" data-act="deck-write" aria-label="' + t('dk_write') + '" title="' + t('dk_write') + '">' + ico('talk') + '</button>' + markButton('topic', x.id, x.title)) + '<span class="seal" hidden></span></div>';
  }
  /* Les premières cartes de MyIA (myia.js) : la même carte et le même geste. La réponse ne part pas au serveur : `done` la garde sur l'appareil. */
  function cardHTML(x, back, info, end) {
    return '<div class="card-rate">' + face(x, true) + '</div>' + rateButtons('ia-rate') + '<div class="deck-row">' + (back ? '<button type="button" class="undo" data-act="ia-back" aria-label="' + t('dk_undo') + '" title="' + t('dk_undo') + '">' + ico('undo') + '</button>' : '') +
      noneButton('ia-rate') + info + '<button type="button" class="skip" data-act="ia-begin">' + end + ico('next') + '</button></div>';
  }
  function cardOut(lv, done) {
    var card = $('deck') && $('deck').querySelector('.face'), wrap = card && card.parentNode;
    if (!card || wrap.hasAttribute('data-pick')) return;
    card.style.transform = ''; card.style.removeProperty('--sx');
    sealCard(card, lv); wrap.setAttribute('data-pick', lv);
    $('deck').querySelectorAll('.rate5 button, .none, .undo').forEach(function (b) { b.disabled = true; });
    setTimeout(function () { wrap.setAttribute('data-out', lv); setTimeout(done, SHOW.out); }, SHOW.wait * 2);
  }
  /* « de France », « du Maroc », « des États-Unis » : le nom d'un pays derrière « les personnalités » */
  function ofLand(code) {
    var n = country(code);
    if (LANG === 'en') return (/^(US|GB|NL|PH|AE|CZ|DO|CF|CG|CD|BS|MV|SC|KM|GM)$/.test(code) ? 'the ' : '') + n;
    return (/^(US|NL|PH|AE|MV|SC|KM|FJ|BS)$/.test(code) ? 'des ' : /^[aeiouyàâéèêëîïôöûü]/i.test(n) ? "d'" : /^(MX|KH|MZ|ZW|BZ)$/.test(code) || !/e$/.test(n) && !/^(CU|CY|MT|MC|SG|TW|MG|BH|DJ|SM|PR|VC|LC|KN|ST|TT|HK|MO|GE|NZ|PG|XK|TO|TV|NR|KI|PW|WS)$/.test(code) ? 'du ' : 'de ') + n;
  }
  /* Plus de carte à montrer. Quatre raisons différentes, et l'écran ne choisit jamais à la place de la personne : il lui propose. */
  function emptyHTML(d) {
    var land = d.kind !== 'things' && d.country, go = [], say, more = '';
    function b(act, label, quiet) { go.push('<button type="button" class="btn' + (quiet ? ' quiet' : '') + '" data-act="' + act + '">' + label + '</button>'); }
    if (d.review) { say = t(d.last || Object.keys(d.seen).length ? 'rev_end' : 'rev_none'); b('deck-back', t('rev_back')); }
    else if (d.flow) {          /* les thèmes sont épuisés : la pile s'arrête là, elle ne s'élargit pas toute seule */
      say = t(d.total ? 'th_end' : 'th_end_0');
      b('themes', t('th_add'));
      if (land) b('pf-wide', t('dk_wide'), true);
      if (d.skipped) b('deck-again', many('dk_again_one', 'dk_again', d.skipped), true);
    }
    else if (!d.total) { say = t('dk_zero'); if (land) b('pf-wide', t('dk_wide')); b('pf', t('dk_filters'), land); }
    else if (d.left > 0) { say = t('dk_order', t('pl_' + orderOf(PILE))); b('pf-suggest', t('dk_suggest')); b('pf', t('dk_filters'), true); }
    else {
      say = land ? t('dk_end_land', ofLand(d.country)) : t('dk_end');
      if (land) b('pf-wide', t('dk_wide'));
      b('pf', t('dk_filters'), land);
      if (d.skipped) b('deck-again', many('dk_again_one', 'dk_again', d.skipped), true);
      more = '<p style="margin-top:12px"><a class="lnk" href="#rank">' + t('dk_rank') + '</a></p>';
    }
    return '<div class="empty"><p><b>' + esc(say) + '</b></p><div class="dk-go">' + go.join('') + '</div>' + more +
      (d.last ? '<p style="margin-top:14px"><button type="button" class="lnk" data-act="deck-undo">↩ ' + t('dk_undo') + '</button></p>' : '') + '</div>';
  }
  /* Au-dessus de la photo : pourquoi cette carte. « Football · Votre premier choix », « Découverte · Villes et voyages », ou sa catégorie et la règle suivie. */
  function tagHTML(x) {
    var rank = x.theme && PILE ? PILE.interest_order.indexOf(x.theme) : -1;
    if (x.related) return t(x.theme ? 'th-' + x.theme : x.group) + '<small>' + t('why_' + x.related) + '</small>';
    if (!x.theme) return t(x.group) + whyHTML(x);
    if (x.reason === 'discovery') return t('th_found') + '<small>' + t('th-' + x.theme) + '</small>';
    return t('th-' + x.theme) + (rank > -1 ? '<small>' + t('th_no' + rank) + '</small>' : '');
  }
  function whyHTML(x) { return !x.say ? '' : '<small>' + (x.say === 'n' ? many('op_one', 'op_many', x.n) : x.say === 'near' ? countOf(x) : t('why_' + x.say)) + '</small>'; }
  /* Une seule fois, après dix cartes venues des centres d'intérêt. On peut passer. La réponse s'ajoute à un total (server/admin.py, fit). */
  function fitHTML() {
    return '<div class="empty fit"><p><b>' + t('fit_q') + '</b></p><div class="dk-go">' + ['yes', 'partly', 'no'].map(function (k) { return '<button type="button" class="btn quiet" data-act="fit" data-v="' + k + '">' + t('fit_' + k) + '</button>'; }).join('') + '</div>' +
      '<p class="mut small">' + t('fit_s') + '</p><p><button type="button" class="lnk" data-act="themes">' + t('th_t') + '</button><button type="button" class="lnk" data-act="fit" data-v="">' + t('skip') + '</button></p></div>';
  }
  function deckHTML() {
    var x = DECK.cards[0];
    if (!x) return emptyHTML(DECK);
    if (x.state && FLOW.n >= 10 && !ME.fit) return fitHTML();
    return '<div class="card-rate">' + face(x) + '</div>' + rateButtons('deck-rate') + '<div class="deck-row">' +
      (DECK.last ? '<button type="button" class="undo" data-act="deck-undo" aria-label="' + t('dk_undo') + '" title="' + t('dk_undo') + '">' + ico('undo') + '</button>' : '') + noneButton('deck-rate') + tipButton('deck', t('dk_how'), points([t('dk_1'), t('dk_2'), t('dk_3'), t(SKIP_OK ? 'skip_how' : 'skip_visit')])) +
      '<button type="button" class="skip" data-act="deck-skip" aria-describedby="skip-how">' + t('skip') + ico('next') + '</button></div><span class="sr" id="skip-how">' + t(SKIP_OK ? 'skip_how' : 'skip_visit') + '</span>';
  }
  function fitFace() {
    var deck = $('deck'), el = deck && deck.querySelector('.face'), pic, box, at, ratio, room;
    if (!el) return;
    pic = el.querySelector('.face-pic'); box = el.parentNode; at = box.getBoundingClientRect();
    /* Sur un téléphone, tout tient sur un écran : la carte prend la hauteur qui reste entre le haut et les visages */
    room = window.innerHeight - (at.top + window.pageYOffset) - (deck.getBoundingClientRect().bottom - at.bottom) - ($('tabs') && getComputedStyle($('tabs')).position === 'fixed' ? $('tabs').offsetHeight : 0) - 10;
    box.style.height = Math.round(Math.max(166, Math.min(520, room))) + 'px';
    ratio = pic ? RATIO[pic.src] || (pic.naturalWidth && (RATIO[pic.src] = pic.naturalWidth / pic.naturalHeight)) : 0.8;
    if (!ratio) { pic.addEventListener('load', fitFace, { once: true }); ratio = 0.8; }
    el.style.width = Math.round(Math.max(Math.min(box.clientWidth, 210), box.clientHeight * 0.62, Math.min(box.clientWidth, box.clientHeight * ratio))) + 'px';
  }
  function loadFace(x) {          /* une photo qui va servir : elle arrive sans attendre, et on connaît déjà sa forme */
    var img;
    if (!x || !x.image || RATIO[x.image]) return;
    img = new Image(); img.referrerPolicy = 'no-referrer';
    img.onload = function () { RATIO[img.src] = img.naturalWidth / img.naturalHeight; };
    img.src = x.image;
  }
  function drawDeck() {
    if (route !== 'rate' || !$('deck')) return;
    $('deck').innerHTML = deckHTML();
    $('deck').classList.remove('wait');
    fitFace();
    loadFace(DECK.cards[1]);
  }
  window.addEventListener('resize', fitFace);
  /* Après le choix, deux temps. Le jeu : la carte prend la couleur de l'avis, avec son visage. Le sérieux : elle
     montre ce que les gens en pensent. Puis elle part du côté de l'avis. Toucher la carte passe tout de suite à la suivante. */
  /* Le rythme des cartes : le résultat reste le temps d'un coup d'œil, puis la suivante arrive. Toucher la carte passe tout de suite.
     read : il y a un avis général à lire ; opens : cette note vient d'ouvrir le résultat ; quick : pas encore de résultat, rien à comparer. */
  var SHOW = { wait: 240, read: 1000, opens: 1800, quick: 850, out: 300 };
  function revealHTML(d, lv, opens) {
    var i, dots = '';
    if (d.open) return '<em' + (opens ? ' class="long">' + t('rv_opens') : '>' + t('opinion_col')) + '</em><span class="seal-p">' + opinionChip(d) + '<span>' + many('n_rating', 'n_ratings', d.n) + '</span></span><span class="mini">' +
      d.dist.map(function (n, k) { return n ? '<u data-lv="' + k + '" style="flex:' + n + '"></u>' : ''; }).join('') + '</span>';
    for (i = 0; i < d.n + d.need; i++) dots += '<u' + (i < d.n ? ' class="got"' : '') + '></u>';
    /* une seule note n'est pas un « avis général » : on le dit, et on montre ce qu'il manque */
    return '<em class="long">' + (d.n === 1 && lv !== 'none' ? t('rv_first') : d.n ? many('n_rating', 'n_ratings', d.n) : t('last_none')) + '</em><span class="seal-p wrap"><span>' + many('need_one', 'need_many', d.need) + '</span></span><span class="mini wait">' + dots + '</span>';
  }
  function deckRate(lv) {
    var x = DECK && DECK.cards[0], box = $('deck'), mine = DECK, card = box && box.querySelector('.face'), wrap, res, t0 = Date.now(), timer, gone = false, held = false;
    if (!x || !card || mine.busy) return;
    var was = !!SKIP[x.id];          /* une carte passée qu'on revoit : notée, elle quitte la liste */
    mine.busy = true;
    mine.hold = function () { held = true; clearTimeout(timer); };
    mine.release = function () { held = false; if (mine.skip) mine.skip(); };
    wrap = card.parentNode;
    sealCard(card, lv);
    res = document.createElement('span');          /* sa place est gardée tout de suite : rien ne saute quand la réponse arrive */
    res.className = 'seal-res'; res.innerHTML = '<em>&nbsp;</em><span class="seal-p"><i class="vd">&nbsp;</i></span>';
    card.querySelector('.seal').appendChild(res);
    card.style.transform = ''; card.style.removeProperty('--sx');
    wrap.setAttribute('data-pick', lv);
    box.querySelectorAll('.rate5 button, .none, .undo, .skip').forEach(function (b) { b.disabled = true; });
    function next(got) {
      mine.cards.shift(); mine.left--; mine.busy = false; mine.skip = mine.hold = mine.release = null; mine.last = { x: x, d: got, was: was, flow: flowStep(mine, x) };
      deckNext(deckTake(mine));
    }
    rate(x.id, lv).then(function (d) {
      var opens = !x.open && d.open && lv !== 'none';          /* il manquait une note, et c'était la sienne */
      function leave() {
        if (gone) return;
        gone = true; clearTimeout(timer);
        if (DECK !== mine || !document.body.contains(wrap)) { next(d); return; }
        wrap.setAttribute('data-out', lv);
        setTimeout(function () { next(d); }, SHOW.out);
      }
      mine.skip = leave;
      deckSoon(mine, x, lv);
      if (lv !== 'none' && card.querySelector('.seal-me small')) card.querySelector('.seal-me small').textContent = t('sv_card', sign(VAL[lv]));          /* « 0 enregistré » : le serveur l'a bien reçu */
      timer = setTimeout(function () {
        res.innerHTML = revealHTML(d, lv, opens);
        res.classList.add('in');
        if (!held) timer = setTimeout(leave, opens ? SHOW.opens : d.open ? SHOW.read : SHOW.quick);
        if (!d.open && lv !== 'none' && !load('opidia-told')) { store('opidia-told', '1'); toast(t('nw_told')); }        /* la première fois qu'il manque des notes : on dit la suite, une seule fois */
      }, Math.max(0, SHOW.wait - (Date.now() - t0)));
    }, function (err) {          /* pas de réponse : la carte reste là, avec le même choix à renvoyer d'un geste */
      mine.busy = false; mine.skip = mine.hold = mine.release = null;
      if (DECK === mine) drawDeck();
      toast(message(err), t('retry'), function () { if (DECK === mine && mine.cards[0] === x) deckRate(lv); });
    });
  }

  /* ------------------------------------------------------------ Popularité, écran 2 : les classements
     On compare ce qui est comparable : un rôle (« Commentateurs ») ou une rubrique (« Films »). Une grande catégorie sert à y entrer ; elle n'a
     pas de rangs à elle. Le pays et « en vie » disent quelles personnalités sont classées, pas qui les note. Au départ, le pays est celui des cartes
     à noter ; en changer ici ne change pas les cartes. */
  function rankUrl(start) {
    var parts = route.split('/'), group = parts[1], role = parts[2], people = S.kind === 'people';
    return 'rank?by=role&kind=' + S.kind + '&sort=' + S.sort + (group ? '&group=' + group : '') + (role ? '&role=' + encodeURIComponent(role) : '') +
      (people ? '&person_country=' + S.land + (S.life ? '&life=' + S.life : '') : '') + (start ? '&start=' + start : '');
  }
  /* Les rôles des personnalités (« Acteurs et actrices ») et les rubriques des sujets (« Films », « Desserts »), avec leur grande catégorie. */
  var ROLE_HOME = { acteur: 'p-art', realisateur: 'p-art', humoriste: 'p-art', ecrivain: 'p-art', artiste_visuel: 'p-art', danseur: 'p-art', cuisinier: 'p-art', chanteur: 'p-music', rappeur: 'p-music', musicien: 'p-music', groupe: 'p-music', footballeur: 'p-sport', tennis: 'p-sport', rugby: 'p-sport', basket: 'p-sport', cyclisme: 'p-sport', athletisme: 'p-sport', sport_mecanique: 'p-sport', sport_combat: 'p-sport', autre_sportif: 'p-sport', entraineur: 'p-sport', chef_etat: 'p-politics', souverain: 'p-politics', responsable_politique: 'p-politics', militant: 'p-politics', juriste: 'p-politics', militaire: 'p-politics', journaliste: 'p-media', commentateur: 'p-media', animateur: 'p-media', createur_web: 'p-media', celebrite: 'p-media', dirigeant: 'p-business', scientifique: 'p-science', intellectuel: 'p-science', religieux: 'p-spiritual', mode: 'p-fashion', fait_divers: 'p-other',
    film: 'culture', serie: 'culture', emission: 'culture', livre: 'culture', bd: 'culture', univers: 'culture', musique: 'culture', art: 'culture', evenement_culturel: 'culture', jeu_video: 'culture', jeu: 'culture', reseau_social: 'culture', assistant_ia: 'culture', appli: 'culture', plat: 'culture', dessert: 'culture', boisson: 'culture', aliment: 'culture', cuisine: 'culture', discipline: 'sports', club: 'sports', equipe: 'sports', competition: 'sports', ville: 'places', pays: 'places', region: 'places', monument: 'places', site_naturel: 'places', voyage: 'places', entreprise: 'economy', argent: 'economy', travail: 'economy', parti: 'politics', institution: 'politics', courant: 'politics', election: 'politics', mesure: 'politics', media: 'society', fete: 'society', ecole: 'society', societe: 'society', histoire: 'society', religion: 'society', communaute: 'society', animal: 'environment', nature: 'environment', ecologie: 'environment', transport: 'science', technologie: 'science', energie: 'science', espace: 'science', savoir: 'science', sante: 'health', substance: 'health' };      /* la catégorie de chaque rôle et de chaque rubrique (server/roles.py) */
  var RANKED = 3, BOARD = null;          /* en dessous de trois résultats, un rang ne voudrait rien dire : les pages sont montrées sans numéro */
  function sortName(k) { return t('so_' + k + (S.kind === 'things' && STR['so_' + k + '_m'] ? '_m' : '')); }
  /* « Commentateurs · France · En vie » : ce qui est comparé, dans le titre */
  function scopeName(d, first) { return [first, d.country && country(d.country), d.life && t('life_' + d.life)].filter(Boolean).join(' · '); }
  function goRole(role) { var group = route.split('/')[1]; if (group) location.hash = 'rank/' + group + (role ? '/' + role : ''); }
  function viewRank(group) {
    if (group) S.kind = group.indexOf('p-') === 0 ? 'people' : 'things';
    return Promise.all([api('GET', rankUrl()), group ? null : newsGet()]).then(function (got) { return '<div id="board">' + board(got[0]) + '</div>' + (group ? '' : newsLine(got[1])); });
  }
  function rankBar(d) {
    var people = d.kind === 'people';
    return '<div class="pf-row">' + (d.group ? picker('role', t('role_pick'), d.role, [['', t('role_every')]].concat(Object.keys(ROLE_HOME).filter(function (r) { return ROLE_HOME[r] === d.group; }).map(function (r) { return [r, t('r-' + r)]; }))) : '') +
      (people ? picker('rk-land', t('pl_country'), d.country || 'all', landList(d.countries, d.country, true)) + picker('life', t('life'), S.life, [['', t('life_all_s')], ['alive', t('life_alive')], ['dead', t('life_dead')]]) : '') +
      picker('so', t('so'), S.sort, SORTS.map(function (k) { return [k, sortName(k)]; })) + '</div>';
  }
  /* Un ensemble comparable : numéroté dès qu'il a RANKED résultats. Les pages sous le seuil suivent, sans rang ni indice. */
  function setRows(s) { return '<ol class="rows">' + rowList(s.rows, s.id !== '' && s.results >= RANKED) + '</ol>'; }
  function groupHead(g, s) {
    var name = s.id ? t('r-' + s.id) : t('rk_rest'), more = s.id && s.total > s.rows.length;
    return '<h2 class="h">' + (more ? '<a href="#rank/' + g + '/' + s.id + '">' : '<span>') + esc(name) + (more ? '<small>' + t('see_all', num(s.total)) + ' ›</small></a>' : '</span>') + '</h2>';
  }
  /* Pas de classement ici, ou pas encore : on le dit, et on propose de noter ces pages-là */
  function noRank(d) {
    return '<div class="empty rk-none"><p><b>' + t('rank_none') + '</b></p><div class="dk-go">' + (d.group ? '<button type="button" class="btn" data-act="rank-rate">' + t(d.kind === 'people' ? 'rank_go_p' : 'rank_go_t') + '</button>' : '<a class="btn" href="#rate">' + t('rate') + '</a>') +
      (d.country ? '<button type="button" class="btn quiet" data-act="rank-wide">' + t('dk_wide') + '</button>' : '') + '</div></div>';
  }
  /* Qui a noté, et si les comptes sont vérifiés : derrière le « i » du classement. La page d'un résultat l'écrit toujours sous le résultat. */
  function whoRated() { return t(S.kind === 'people' ? 'rank_who_p' : 'rank_who_t') + (PHASE === 'test' ? '' : ' ' + t('unverified')); }
  function board(d) {
    var how = $('board') && $('board').querySelector('.how') && $('board').querySelector('.how').open, people = d.kind === 'people', sets = [], any, title = scopeName(d, d.role ? t('r-' + d.role) : d.group ? t(d.group) : t('rank'));
    BOARD = d;
    (d.sets || []).forEach(function (g) { sets = sets.concat(g.sets.filter(function (x) { return x.id; })); });
    any = d.rows ? d.results >= RANKED : sets.some(function (x) { return x.results >= RANKED; });
    var head = (d.role ? '<a class="back" href="#rank/' + d.group + '" data-act="back">← ' + t(d.group) + '</a>' : d.group ? '<a class="back" href="#rank" data-act="back">← ' + t('rank') + '</a>' : '') +
      (d.group ? '<div class="set-h">' : '') + '<h1 class="' + (d.group ? 'h' : 'sr') + '" tabindex="-1">' + esc(title) + '</h1>' + (d.group ? '' : '<div class="bar">' + kindSeg()) + infoButton('rank') + '</div>' + rankBar(d);
    var hint = (d.rows ? '<p class="sub"><b>' + many('rk_res_one', 'rk_res', d.results) + (d.total > d.results ? ' · ' + t('rk_wait', num(d.total - d.results)) : '') + '</b></p>' : '') + tip('swipe', t('swipe_s'), t('swipe_s'), para(t('swipe_hint'))) + '<details class="how"' + (how ? ' open' : '') + '><summary>' + t('rank_how_t') + '</summary><p>' + t('rank_how', d.min_notes) + '</p>' + (people ? '<p>' + t('rank_whole') + '</p>' : '') + '</details>';
    if (d.rows) return head + (any ? '' : noRank(d)) + (d.rows.length ? hint + setRows({ id: d.role, rows: d.rows, results: d.results }) : '') +
      (d.rows.length < d.total ? '<p class="rk-more"><button type="button" class="btn quiet" data-act="rank-more">' + t('rk_more') + '</button></p>' : '');
    if (d.group) return head + (any ? '' : noRank(d)) + (d.sets.length ? hint + d.sets[0].sets.map(function (x) { return '<section class="grp-sec">' + groupHead(d.group, x) + setRows(x) + '</section>'; }).join('') : '');
    /* Toutes les catégories : pour chacune, ses classements à ouvrir, et les premiers de celui qui a le plus de résultats */
    return head + (any ? '' : noRank(d)) + (d.sets.length ? hint : '') + d.sets.map(function (g) {
      var parts = g.sets.filter(function (x) { return x.id; }), best = (parts.length ? parts : g.sets).slice().sort(function (a, b) { return b.results - a.results || b.total - a.total; })[0];
      return '<section class="grp-sec rk-g"><h2 class="h"><a href="#rank/' + g.group + '">' + t(g.group) + '<small>' + t('rk_open') + ' ›</small></a></h2>' +
        (parts.length > 1 ? '<div class="chips">' + parts.map(function (x) { return '<a href="#rank/' + g.group + '/' + x.id + '">' + esc(t('r-' + x.id)) + '<small>' + num(x.total) + '</small></a>'; }).join('') + '</div>' : '') +
        '<h3>' + esc(scopeName(d, best.id ? t('r-' + best.id) : t('rk_rest'))) + '</h3>' + setRows(best) + '</section>';
    }).join('');
  }
  function refreshBoard() {
    if (route.split('/')[0] !== 'rank' || !$('board')) return;
    var mine = ++seq;
    api('GET', rankUrl()).then(function (d) {
      if (mine !== seq || !$('board')) return;
      if (drag && drag.on && drag.el.isConnected) { setTimeout(refreshBoard, 400); return; }          /* une ligne suit le doigt : la liste attend qu'il se lève */
      drag = null;
      $('board').innerHTML = board(d);
    }, oops);
  }
  /* Une note est partie, est arrivée ou a été retirée : seule sa ligne change, avec ce que le serveur a répondu (d). La liste ne se recharge pas,
     donc rien ne bouge sous le doigt pendant qu'on note. Les rangs sont recalculés à la prochaine ouverture du classement. */
  function rowNew(id, d) {
    var x = null;
    if (!BOARD || !$('board')) return;
    (BOARD.rows ? [{ sets: [{ rows: BOARD.rows }] }] : BOARD.sets || []).forEach(function (g) { g.sets.forEach(function (s) { (s.rows || []).forEach(function (y) {
      if (y.id !== id) return;
      if (d) ['n', 'score', 'avg', 'median', 'open', 'need', 'split', 'half', 'rated'].forEach(function (k) { y[k] = d[k]; });
      x = y;
    }); }); });
    if (x) $('board').querySelectorAll('.row-main[data-id="' + id + '"] .row-num').forEach(function (el) { el.innerHTML = rowNum(x); });
  }

  /* ------------------------------------------------------------ Popularité, écran 3 : les points chauds
     Une carte : une case par sujet, rangée par catégorie. La taille d'une case est le nombre de notes reçues pendant la période, écrit dedans ;
     sa couleur, l'avis général de ces notes (leur médiane : cinq degrés, de « Très négatif » à « Très positif », les couleurs des notes), avec son
     mot quand il y a la place, et toujours pour « Neutre ». Personnalités et sujets à part.
     Une case qui a moins de min_notes notes dans la période n'a pas de couleur : son nom, son portrait et son nombre de notes (server/topics.py, hot).
     Ce que montre chaque case, et où, est décidé dans carte.js. Le même écran, avec des chiffres d'exemple, est dans le simulateur du site
     (web/index.html, viewSpots) et se sert du même fichier. La carte des articles (viewHeat) garde ses propres cases : hotFit et hotPic. */
  var HOT = { periods: ['day', 'week', 'month'], min: 0.22, gmin: 0.12 }, hotSeen = null;   /* min, gmin : pour la carte des articles, la plus petite case dans sa catégorie, la plus petite catégorie sur la carte */
  /* Comment se lit une case de w sur h pixels : la part du nom qu'elle peut montrer (de 0 à 1), avec son chiffre. La feuille de style écrit le nom
     au-dessus du chiffre, sur trois lignes au plus, ou à côté quand la case est basse ; une lettre fait environ 6,4 pixels de large. */
  function hotFit(w, h, letters) {
    var lines = h >= 64 ? 3 : h >= 51 ? 2 : h >= 32 ? 1 : 0, above = w < 58 ? 0 : lines * (w - 12) / 6.4 * (lines > 1 ? 0.8 : 1), beside = h < 21 || w < 92 ? 0 : (w - 66) / 6.4;
    /* quatorze lettres suffisent à reconnaître un nom ; la racine carrée fait qu'une case illisible coûte plus que deux cases au nom coupé */
    return { fit: Math.sqrt(Math.max(0, Math.min(1, Math.max(above, beside) / Math.min(letters, 14)))), bad: Math.abs(Math.log(w / h / 1.1)) };
  }
  /* Y a-t-il la place d'une photo sous le nom ? Il faut 28 pixels de haut : en dessous, on ne reconnaît personne. */
  function hotPic(w, h, letters) {
    var lines = Math.max(1, Math.min(3, Math.ceil(letters * (w >= 104 && h >= 66 ? 7.4 : 6.5) / (w - 10)))), left = h - 12 - lines * (w >= 104 && h >= 66 ? 15 : 13);
    return w < 104 && h >= 112 ? w >= 56 && left >= 46 : w >= 78 && left >= 28;          /* une case étroite et haute : la photo va sous le chiffre */
  }
  /* Une ligne reçue du serveur, prête pour la carte de Popularité */
  function hotCell(r) {
    var who = r.group.indexOf('p-') === 0;
    return CARTE.cell({ r: r, id: r.id, title: r.title, brief: r.brief, person: who, n: r.new, word: r.verdict === null ? '' : verdict(r.verdict), neutral: r.verdict === 0, count: many('n_rating', 'n_ratings', r.new),
      image: r.image, logo: /\.svg/.test(r.image) || !who && /\.png/.test(r.image) });
  }
  function hotRows(list) {
    return list.length ? '<ol>' + list.map(function (r) {
      return '<li><a href="#topic/' + r.id + '"><span>' + esc(r.title) + '</span>' + verdictChip(r.verdict) + '</a></li>';
    }).join('') + '</ol>' : '<p class="sub">' + t('hot_no') + '</p>';
  }
  /* Les cinq couleurs, entre les deux bouts de l'échelle */
  function hotScale(low, high) { return '<span class="hm-sc"><span>' + low + '</span><i aria-hidden="true">' + VAL.map(function (v, i) { return '<u data-lv="' + i + '"></u>'; }).join('') + '</i><span>' + high + '</span></span>'; }
  /* La carte entière, ou une seule de ses catégories (group), avec plus de cases, puis son classement */
  function viewHot(group) {
    if (group) S.kind = group.indexOf('p-') === 0 ? 'people' : 'things';
    return api('GET', 'hot?kind=' + S.kind + '&period=' + S.hot + (group ? '&group=' + group : '')).then(function (d) {
      var rows = [], told, name = group ? t(group) : t('hot');
      d.groups.forEach(function (g) { rows = rows.concat(g.rows); });
      told = rows.filter(function (r) { return r.verdict !== null; });
      hotSeen = d; d.one = !!group;
      return (group ? '<div class="hd-row"><a class="hd-back" href="#hot" data-act="back" aria-label="' + esc(t('hot')) + '">' + ico('back') + '</a><h1 class="h" tabindex="-1">' + esc(name) + '</h1></div>' : '<h1 class="sr">' + name + '</h1><div class="bar">' + kindSeg() + '</div>') +
        '<div class="chips" role="group" aria-label="' + esc(t('period')) + '">' + HOT.periods.map(function (p) { return '<button type="button" data-act="hot" data-v="' + p + '" aria-pressed="' + (p === d.period) + '">' + t('p_' + p) + '</button>'; }).join('') + '</div>' +
        (rows.length ? '<p class="hm-key"><span>' + t('hot_key') + '</span>' + (told.length < rows.length ? '<span>' + t('hot_few', num(d.min_notes)) + '</span>' : '') + '</p>' +
          '<div class="hm" id="hm" role="group" aria-label="' + esc(name) + '"></div>' +
          '<div class="tips">' + tip('hot', hotScale(t('lv0'), t('lv4')), t('hot_t'), points([t('hot_3'), t('hot_1'), t('hot_4')])) + (PHASE === 'test' ? '' : tip('pilot', t('pilot_s'), t('pilot_s'), para(t('unverified')))) + '</div>' +
          (told.length && !group ? '<div class="hm-two"><section><h2>' + t('hot_up') + '</h2>' + hotRows(told.filter(function (r) { return r.verdict > 0; }).sort(function (a, b) { return b.verdict - a.verdict || b.mean - a.mean || b.new - a.new; }).slice(0, 3)) + '</section>' +
            '<section><h2>' + t('hot_down') + '</h2>' + hotRows(told.filter(function (r) { return r.verdict < 0; }).sort(function (a, b) { return a.verdict - b.verdict || a.mean - b.mean || b.new - a.new; }).slice(0, 3)) + '</section></div>' : '')
          : '<div class="empty"><p>' + t('hot_none', t('p_' + d.period)) + '</p><p style="margin-top:12px"><a class="btn" href="#rate">' + t('rank_go') + '</a></p></div>') +
        (group ? '<p class="rk-more"><a class="btn quiet" href="#rank/' + group + '">' + t('hot_rank') + '</a></p>' : '');
    });
  }
  /* Les points chauds de l'actualité : les articles qui font réagir depuis trois jours (server/posts.py, hot). D'abord une liste, chaque article une fois, avec
     son nombre de réactions (▲ et ▼ réunis) et, à partir de cinq participants, la part de ▲. La même carte que dans Popularité s'ouvre en option quand
     elle a de quoi comparer : au moins MAP.all articles, dont MAP.told avec une couleur. */
  var MAP = { all: 6, told: 3 };
  function shareLv(share) { return share >= 80 ? 4 : share >= 60 ? 3 : share >= 40 ? 2 : share >= 20 ? 1 : 0; }
  function heatMark(n, share) { return t(n > 1 || (n === 0 && LANG === 'en') ? 'heat_rn' : 'heat_r1', num(n), num(uneDays())) + (share === null ? '' : ' · ' + t('heat_pc', pct(share))); }
  function told(r) { return r.share !== null; }
  function viewHeat() {
    return api('GET', 'links/hot').then(function (d) {
      var names = d.groups.map(function (g) { return [g.group, t(g.group)]; }), rows, all, groups, map, rising;
      function flat(list) { return [].concat.apply([], list.map(function (g) { return g.rows; })).sort(function (a, b) { return b.new - a.new || (a.at < b.at ? 1 : -1); }); }
      if (!names.some(function (n) { return n[0] === S.heat; })) S.heat = '';
      all = flat(d.groups); groups = d.groups.filter(function (g) { return !S.heat || g.group === S.heat; }); rows = flat(groups);
      map = rows.length >= MAP.all && rows.filter(told).length >= MAP.told;
      hotSeen = { news: true, days: d.days, enough: d.enough, groups: groups };
      rows.forEach(function (r) { r.hot = true; r.mark = heatMark(r.new, r.share); });
      rising = rows.filter(function (r) { return r.day > 0; }).sort(function (a, b) { return b.day - a.day || b.new - a.new; });
      return feedHead(t(all.length && !all.some(told) ? 'heat_low' : 'heat'), true, names.length > 1 ? filterButton('heat-th', t('heat_th'), S.heat, [['', t('heat_every')]].concat(names)) : '',
        S.heat ? esc(t('heat_in', t(S.heat), num(all.length))) : t('heat_sub', words(d.days)), infoButton('heat') + (map ? '<button type="button" class="lnk hm-go" data-act="heat-map">' + t(S.map ? 'heat_list' : 'heat_map') + '</button>' : '')) +
        (!rows.length ? '<div class="empty"><p>' + t('heat_none', d.days) + '</p><p style="margin-top:12px"><a class="btn quiet" href="#news" data-act="feed-go" data-v="top">' + t('heat_go') + '</a></p></div>' : !map || !S.map ? '<ol id="list" class="nlist">' + rows.map(newsCard).join('') + '</ol>' :
          '<div class="hm" id="hm" role="group" aria-label="' + esc(t('heat')) + '"></div>' +
          '<div class="tips">' + tip('heat-map', hotScale('▼', '▲'), t('hot_t'), points([t('heat_1', d.enough), t('heat_2'), t('heat_3')].concat(rows.some(function (r) { return r.typed; }) ? t('heat_typed') : []))) + '</div>' +
          (rising.length ? '<div class="hm-two heat-up"><section><h2>' + t('heat_up') + '</h2><ol>' + rising.slice(0, 3).map(function (r) {
            return '<li><a href="#link/' + r.id + '"><span>' + esc(r.title) + '</span><small>' + t('heat_day', num(r.day)) + ' · ' + t('heat_all', num(r.new), d.days) + '</small></a></li>';
          }).join('') + '</ol></section></div>' : '')) + viewsEnd('heat');
    });
  }
  /* La carte se dessine une fois l'écran en place : il faut sa largeur, et la place qui reste jusqu'en bas de l'écran
     (sur un téléphone, la barre des onglets prend le bas). Elle tient dans cette place si chaque case y garde de quoi écrire un nom et montrer
     une photo, environ 11 000 pixels carrés ; sinon elle descend plus bas, jusqu'à deux fois sa largeur. Avec peu de cases, elle est moins haute. */
  function drawHot() {
    var box = $('hm'), d = hotSeen, W, H, room, low, n, sum = 0, groups, head;
    if (!box || !d) return;
    W = box.clientWidth;
    head = d.one ? 0 : d.news ? 17 : 28;          /* le titre d'une catégorie, en pixels (.hm-h) ; seule, elle a déjà son titre au-dessus de la carte */
    room = window.innerHeight - (box.getBoundingClientRect().top + window.scrollY) - (window.innerWidth <= 620 ? 66 : 24);
    groups = d.groups.map(function (g) {
      var rows = g.rows.map(d.news ? function (r) { return { r: r, len: Array.from(r.title).length }; } : hotCell), all = g.rows.reduce(function (acc, r) { return acc + r.new; }, 0), v = 0;
      if (d.news) rows.forEach(function (o) { o.v = Math.max(o.r.new, all * HOT.min); v += o.v; });
      sum += v;
      return { to: (g.total > rows.length ? '#hot/' : '#rank/') + g.group, name: t(g.group).split(/ et | and /)[0], all: all, rows: rows, v: v };          /* to : la suite de cette catégorie, sur la carte s'il lui reste des pages, sinon dans son classement */
    });
    if (d.news) {
      n = groups.reduce(function (acc, g) { return acc + g.rows.length; }, 0);
      low = Math.min(W * 2, 11000 * n / W);
      H = Math.round(Math.max(150, Math.min(Math.max(room, low), Math.max(W * 1.16, low)) * Math.max(0.4, Math.min(1, (n + groups.length) / 12))));
      groups.forEach(function (g) { g.v = Math.max(g.v, sum * HOT.gmin); });
      groups.sort(function (a, b) { return b.v - a.v; });
      CARTE.place(groups, CARTE.cut(groups, W, H, function (g, w, h) {      /* une catégorie : son titre, puis ses cases */
        var iw = Math.max(w - 4, 1), ih = Math.max(h - 3 - head, 1), res = CARTE.cut(g.rows, iw, ih, function (o, cw, ch) { return hotFit(cw, ch, o.len); });
        res.iw = iw; res.ih = ih;
        return res;
      }));
      groups.forEach(function (g) { CARTE.place(g.rows, g.read); });
    } else {
      groups.sort(function (a, b) { return b.all - a.all; });
      H = CARTE.lay(groups, W, room, head, d.one);
    }
    box.style.height = H + 'px';
    box.setAttribute('data-w', W);
    box.innerHTML = groups.map(function (g) {
      return '<section class="hm-g" style="' + CARTE.box(g, W, H) + '" aria-label="' + esc(g.name) + '">' + (d.one ? '' : d.news ? '<p class="hm-h" aria-hidden="true"><span>' + g.name + '</span><small>' + many('heat_s1', 'heat_sn', g.all) + '</small></p>' :
        '<a class="hm-h" href="' + g.to + '" aria-label="' + esc(t('hot_more', g.name)) + '"><span>' + g.name + '</span>' + ico('more') + '</a>') + '<div class="hm-in">' +
        g.rows.map(d.news ? newsBox : rateBox, g).join('') + '</div></section>';
    }).join('');
    /* une case de Popularité : carte.js a décidé de ce qu'elle montre */
    function rateBox(o) {
      return '<a class="hm-c hm-p" href="#topic/' + o.id + '" ' + (o.told ? 'data-lv="' + VAL.indexOf(o.r.verdict) + '"' : 'data-ch="x"') + ' style="' + CARTE.box(o, this.read.iw, this.read.ih) + '" aria-label="' + esc(t(o.told ? 'hot_box' : 'hot_box_x', o.title, o.count, o.word)) + '">' +
        CARTE.inside(o) + '</a>';
    }
    /* une case de la carte des articles : le titre, sur trois lignes au plus, et la part de ▲ */
    function newsBox(o) {
      var r = o.r, count = many('heat_one', 'heat_n', r.new), sure = r.share !== null;
      return '<a class="hm-c" href="#link/' + r.id + '" ' + (sure ? 'data-lv="' + shareLv(r.share) + '"' : 'data-ch="x"') + ' style="' + CARTE.box(o, this.read.iw, this.read.ih) + '" aria-label="' + esc(sure ? t('heat_box', r.title, count, r.share) : r.title + (LANG === 'fr' ? ' : ' : ': ') + count) + '">' +
        '<span class="hm-t"><b>' + esc(r.title) + (r.typed ? ' *' : '') + '</b><small>' + (sure ? r.share + ' % ▲' : o.w < 100 ? num(r.new) + ' ▲▼' : count) + '</small>' + (r.image && (sure || o.w >= 125 || o.w < 104 && o.h >= 112) && hotPic(o.w, o.h, o.len) ? '<img src="' + esc(r.image) + '" alt="" referrerpolicy="no-referrer">' : '') + '</span></a>';
    }
  }
  var hotTimer;
  window.addEventListener('resize', function () {
    clearTimeout(hotTimer);
    hotTimer = setTimeout(function () { var box = $('hm'); if (box && box.clientWidth !== Number(box.getAttribute('data-w'))) drawHot(); }, 150);       /* la largeur seulement : sur un téléphone, la hauteur change dès qu'on fait défiler */
  });

  /* ------------------------------------------------------------ écran : un sujet
     En haut, l'essentiel d'abord. Le résumé de Wikipédia tient en deux lignes, un bouton montre la suite. Quand on a déjà noté, les
     résultats viennent tout de suite, et sa note n'est plus qu'une ligne en dessous. Pas encore noté : la carte pour noter d'abord, les
     résultats juste après.
     Manifeste : « Celle du milieu, la médiane, donne la mention majoritaire. » Le mot vient donc en premier, puis la répartition ; la moyenne et le
     score pop sont derrière « Voir le calcul ». */
  var topic = null;
  function viewTopic(id) {
    return api('GET', 'topics/' + id).then(function (d) {
      if (FIL_OF !== d.id) { FIL_OF = d.id; FIL = { sex: '', age: '', country: '' }; }
      topic = d; topic.again = false;
      return (d.closed ? '<a class="back" href="#rank" data-act="back">' + t('back') + '</a>' : backRow('#rank', 'topic', d)) + '<div class="cover">' + thumb(d, true) + '<div>' + (d.closed ? '' : '<a class="kind" href="#rank/' + d.group + '">' + t(d.kind) + ' · ' + t(d.group) + '</a>') + '<h1 tabindex="-1" dir="auto">' + esc(d.title) + '</h1><p dir="auto">' + esc(d.desc) + '</p>' + topicRoles(d) + '</div></div>' +
        '<div class="sum-box cut" id="t-sum-box"><p class="sum" id="t-sum" dir="auto" lang="' + d.page_lang + '">' + esc(d.extract) + '</p><button type="button" class="lnk sum-more" data-act="sum" aria-expanded="false" aria-controls="t-sum" hidden>' + t('sum_more') + '</button></div>' +
        '<p class="src"><a href="' + esc(d.url) + '" target="_blank" rel="noopener noreferrer">' + t('on_wiki') + '</a>' +
        (d.image && d.file ? ' · <a href="https://' + d.page_lang + '.wikipedia.org/wiki/File:' + encodeURIComponent(d.file) + '" target="_blank" rel="noopener noreferrer">' + t('photo') + '</a>' : '') + '</p>' +
        (d.closed ? topicShut(d) : topicWhy(d) + '<div id="t-main">' + topicMain() + '</div><div id="t-tabs" class="opts">' + topicTabs() + '</div><div id="t-body"></div>');
    });
  }
  /* Avec quoi cette page est classée : un ou deux rôles, ou une rubrique ; chacun mène à son classement. Les notes sont les mêmes partout. */
  function topicRoles(d) {
    if (!d.roles.length || d.closed) return '';
    return '<p class="roles">' + d.roles.map(function (r) { return '<a href="#rank/' + ROLE_HOME[r] + '/' + r + '">' + esc(t('r-' + r)) + '</a>'; }).join(' · ') + '</p>';
  }
  /* Une page fermée (server/categories.py) se lit, mais ne se note pas : la mention prend la place de la note, des résultats et des commentaires.
     Un message en dit la raison, sans reproche : le respect des autres. */
  function topicShut(d) {
    return '<section class="card shut">' + ico('lock') + '<div><h2>' + t('shut_t') + '</h2><p>' + t('shut_' + d.closed) + '</p><p class="mut small">' + t('shut_s') + '</p><p class="shut-go"><a class="btn" href="#rate">' + t('shut_go') + '</a><span class="mut small">' + t('why_wrong', '<a href="#feedback">' + t('why_tell') + '</a>') + '</span></p></div></section>';
  }
  /* « Pourquoi ici ? » : qui a rangé la page, et sur quels mots de Wikipédia. Replié : on vient d'abord pour le résultat. */
  function topicWhy(d) {
    var said;
    if (!d.roles.length || !d.role_by) return '';
    said = d.role_by === 'ia' ? t('why_ia', d.why.map(function (w) { return '« ' + esc(w) + ' »'; }).join(' ; ')) : t(d.role_by === 'main' ? 'why_main' : 'why_regle');
    if (d.countries.length) said += ' ' + t('why_c', esc(d.countries.map(country).join(', '))) + (d.where ? ' (« ' + esc(d.where) + ' »)' : '') + '.';
    return '<details class="how why"><summary>' + t('why_t') + '</summary><p dir="auto">' + said + ' ' + t('why_wrong', '<a href="#feedback">' + t('why_tell') + '</a>') + '</p></details>';
  }
  function sumFit() {           /* après l'affichage : un résumé qui tient en deux lignes n'a pas besoin de bouton */
    var box = $('t-sum-box'), p = $('t-sum');
    if (!box) return;
    if (p.scrollHeight <= p.clientHeight + 2) { box.classList.remove('cut'); return; }
    box.querySelector('button').hidden = false;
    if (getComputedStyle(p).direction === 'rtl') box.classList.add('rtl');        /* un texte qui se lit de droite à gauche finit à gauche : le bouton aussi */
  }
  function slim() { return topic.rated && !topic.again; }      /* déjà noté, et pas en train de changer sa note */
  function topicMain() {        /* noté : les résultats, puis la ligne de sa note ; pas encore noté : la carte pour noter, puis les résultats */
    var res = '<section class="card" id="t-res">' + resultCard() + '</section>', mine = '<section id="t-rate" class="' + (slim() ? 'mine-row' : 'card') + '">' + rateCard() + '</section>';
    res += topic.open ? '<section class="card evo" id="t-evo">' + evoCard() + '</section>' : '';
    return topic.rated ? res + mine : mine + res;
  }
  function rateCard() {         /* la phrase du cadenas accompagne les boutons pour noter ; une fois la note donnée, elle n'est plus répétée */
    if (slim()) return '<div class="voted' + (topic.lv === undefined ? '' : ' mine') + '">' + (topic.lv === undefined ? '' : '<i class="mine-f" data-lv="' + topic.lv + '">' + smiley(topic.lv) + '</i>') + '<b>' + t('you_rated') + '</b><button type="button" class="lnk" data-act="again">' + t('again') + '</button><button type="button" class="lnk" data-act="unrate">' + t('unrate') + '</button></div>';
    return '<h2>' + t('your_rating') + '</h2>' + rateButtons('rate') + noneButton('rate') + '<p class="secret">' + ico('lock') + '<span>' + t('secret') + '</span></p>';
  }
  /* Les résultats : d'abord l'avis général en un mot, puis qui a répondu quoi, comme un sondage */
  var RES_OF = null;
  function sayIt(d) {          /* une phrase qu'on comprend sans calcul, toujours d'accord avec le mot affiché au-dessus */
    var neg = d.dist[0] + d.dist[1], neu = d.dist[2], pos = d.dist[3] + d.dist[4];
    if (d.half) return t('say_half', num(neg));
    if (d.split) return t('say_split', verdict(d.median), num(neg), num(pos));
    if (d.median > 0) return t(pos > 1 ? 'say_pos' : 'say_pos_one', num(pos), num(d.n));
    if (d.median < 0) return t(neg > 1 ? 'say_neg' : 'say_neg_one', num(neg), num(d.n));
    return neu * 2 > d.n ? t(neu > 1 ? 'say_neu' : 'say_neu_one', num(neu), num(d.n)) : t('say_mix', num(pos), num(neu), num(neg));
  }
  /* Le filtre des résultats : sexe, âge, nationalité, sans encombrer la page. Sur la carte, un seul bouton dit de qui l'on voit
     les notes (« Tout le monde »). Il ouvre une fenêtre : on y choisit, chaque choix dit tout de suite ce qu'il donne, et « Valider » met la
     carte à jour (le mot, la phrase, les barres, le calcul). Un trait sur chaque barre garde l'avis de tout le monde sous les yeux.
     Ici on ne calcule rien : le serveur ne donne un groupe ou un croisement que s'il ne peut trahir la note de personne (topics.breakdown). */
  var DIMS = ['sex', 'age', 'country'], FIL = { sex: '', age: '', country: '' }, FIL_OF = null, PICK = null;
  function filOn(sel) { return DIMS.some(function (k) { return sel[k]; }); }
  function filName(k, v) { return k === 'sex' ? t(v + 's') : k === 'age' ? age(v) : country(v); }
  function filLabel(sel) { return filOn(sel) ? DIMS.filter(function (k) { return sel[k]; }).map(function (k) { return filName(k, sel[k]); }).join(' · ') : t('everyone'); }
  function cellOf(sel) {          /* les notes de ce groupe : avec « dist » si le résultat est donné, l'effectif seul s'il est masqué, ou rien */
    var on = DIMS.filter(function (k) { return sel[k]; });
    if (!on.length) return topic;
    if (on.length === 1) return topic.groups[on[0]].filter(function (g) { return g.key === sel[on[0]]; })[0] || null;
    return (topic.cross || {})[DIMS.map(function (k) { return sel[k]; }).join('|')] || null;
  }
  function filterPopup() {
    var sel = PICK, now = cellOf(sel), ok = now && now.dist, y = $('pop').open ? $('pop').scrollTop : 0;
    function chip(k, v, label) {      /* chaque choix annonce ce qu'il donnerait, avec les autres choix déjà faits : une pastille de couleur et un nombre de notes */
      var to = { sex: sel.sex, age: sel.age, country: sel.country }, r, got;
      to[k] = v; r = v && cellOf(to); got = r && r.dist;
      return '<button type="button" data-act="f-pick" data-k="' + k + '" data-v="' + esc(v) + '" aria-pressed="' + (sel[k] === v) + '"' + (v && !got ? ' class="dim"' : '') + '>' +
        (got ? '<i class="dot" data-lv="' + lvOf(r) + '"></i>' : '') + '<span>' + esc(label) + '</span>' + (r ? '<small>' + num(r.n) + '</small>' : '') + (got ? '<span class="sr">' + wordOf(r) + '</span>' : '') + '</button>';
    }
    popup('<h2 id="pop-t">' + t('f_title') + '</h2>' + tip('fil', t('f_lead_s'), t('f_title'), para(t('f_lead'))) + DIMS.map(function (k) {
      return '<h3>' + t('by_' + k) + '</h3><div class="chips wrap" role="group" aria-label="' + t('by_' + k) + '">' + chip(k, '', t(k === 'country' ? 'f_all_f' : 'f_all')) +
        topic.groups[k].map(function (g) { return chip(k, g.key, filName(k, g.key)); }).join('') + '</div>';
    }).join('') + '<div class="pop-go"><p class="fil-now" aria-live="polite"><b>' + esc(filLabel(sel)) + '</b>' +
      (ok ? '<span><i class="vd" data-lv="' + lvOf(now) + '">' + wordOf(now) + '</i><small>' + many('n_rating', 'n_ratings', now.n) + '</small></span>' : '<small>' + t('f_none', num(topic.min_group)) + (DIMS.filter(function (k) { return sel[k]; }).length > 1 ? ' ' + t('f_less') : '') + '</small>') + '</p>' +
      '<button type="button" class="btn" data-act="f-go"' + (ok ? '' : ' disabled') + '>' + t('f_go') + '</button><button type="button" class="btn quiet" data-act="pop-close">' + t('cancel') + '</button></div>', true);
    $('pop').scrollTop = y;
  }
  function refilter() {           /* la carte se met à jour d'un coup, et le bouton du filtre garde la main */
    var box = $('t-res');
    box.innerHTML = resultCard();
    box.classList.remove('fresh'); void box.offsetWidth; box.classList.add('fresh');
    box.querySelector('.fil-b').focus({ preventScroll: true });
    var at = box.getBoundingClientRect(), bar = $('tabs').getBoundingClientRect(), head = bar.top < 10 ? bar.bottom : 0;          /* la carte entière vient sous les yeux : sous les onglets s'ils sont en haut, au-dessus de la barre du bas */
    if (at.top < head || at.bottom > innerHeight - 140) scrollTo({ top: scrollY + at.top - head - 14, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }
  function resultCard() {
    var all = topic, box = RES_OF === all.id && $('t-res'), i, dots = '', g, d, mid;
    var calc = box && box.querySelector('.calc') && box.querySelector('.calc').open;
    RES_OF = all.id;
    var none = all.none ? '<p class="res-none">' + ico('off') + '<span><b>' + many('none_one', 'none_many', all.none) + '</b> ' + t('none_how') + '</span></p>' : '';
    if (!all.n) return '<h2>' + t('res_what') + '</h2><p class="mut">' + t('no_result') + '</p>' + none;
    if (!all.open) {          /* pas encore assez de notes : on dit combien il y en a, et ce qu'il manque */
      for (i = 0; i < all.n + all.need; i++) dots += '<u' + (i < all.n ? ' class="got"' : '') + '></u>';
      return '<div class="res-top"><h2>' + t('res_what') + '</h2><span>' + many('n_rating', 'n_ratings', all.n) + '</span></div><div class="res-wait"><span class="mini wait">' + dots + '</span>' + tip('wait', '<b>' +
        (all.n === 1 && all.lv !== undefined && all.lv !== 'none' ? t('rv_first') : t('wait_t')) + '.</b> ' + many('need_one', 'need_many', all.need) + '.', t('wait_t'), para(t('wait_why', num(all.n + all.need)) + (all.lv !== undefined && all.lv !== 'none' ? ' ' + t('nw_wait') : ''))) + '</div>' + none;
    }
    g = filOn(FIL) ? cellOf(FIL) : null;
    if (!g || !g.dist) { g = null; FIL = { sex: '', age: '', country: '' }; }          /* un groupe qui n'est plus donné (une note retirée) : on revient à tout le monde */
    d = g || all; mid = d.half ? -1 : VAL.indexOf(d.median);
    return '<div class="res-top"><h2>' + t('res_what') + '</h2><span>' + many('n_rating', 'n_ratings', d.n) + '</span></div>' +
      '<div class="fil"><button type="button" class="fil-b" data-act="fil" aria-haspopup="dialog" aria-label="' + esc(t('f_title') + (LANG === 'fr' ? ' : ' : ': ') + filLabel(FIL)) + '"' + (g ? ' data-on' : '') + '>' + ico('filter') + '<span>' + esc(filLabel(FIL)) + '</span></button>' +
      (g ? '<button type="button" class="fil-x" data-act="fil-clear" aria-label="' + t('f_clear') + '" title="' + t('f_clear') + '">' + ico('x') + '</button>' : '') + '</div>' +
      '<p class="res-v" data-lv="' + lvOf(d) + '">' + wordOf(d) + '</p><p class="res-say">' + sayIt(d) + '</p>' +
      (g ? '<p class="res-all"><u></u><span>' + t('everyone') + (LANG === 'fr' ? ' : ' : ': ') + '<b>' + wordOf(all) + '</b> · ' + many('n_rating', 'n_ratings', all.n) + '</span></p>' : '') +
      '<ul class="poll">' + [4, 3, 2, 1, 0].map(function (i) {
        var n = d.dist[i];
        return '<li data-lv="' + i + '"' + (i === mid ? ' class="mid"' : '') + '><span>' + t('lv' + i) + '</span><i style="--w:' + n / d.n + '">' + (g ? '<u style="--a:' + all.dist[i] / all.n + '"></u>' : '') + '</i><b>' + pct(Math.round(100 * n / d.n)) + '</b><small>' + num(n) + '</small></li>';
      }).join('') + '</ul>' + (g ? '' : none) + (PHASE === 'test' ? '<p class="res-who">' + t('res_who') + '</p>' : tip('who', t('pilot_s'), t('pilot_s'), para(t('res_who')))) +
      '<details class="calc"' + (calc ? ' open' : '') + '><summary>' + t('calc') + '</summary><p class="res-how">' + t('res_how') + ' ' + t('res_even') + (d.split ? ' ' + t('split_how') : '') + (d.half ? ' ' + t('half_how', verdict(d.median)) : '') + '</p>' +
      '<dl class="res-nums"><div><dt>' + t('pop') + '</dt><dd>' + sign(d.score) + '</dd><small>' + t('res_score_how') + '</small></div><div><dt>' + t('avg') + '</dt><dd>' + sign(d.avg, 1) + '</dd><small>' + t('res_avg_how') + '</small></div></dl></details>';
  }
  /* L'évolution des avis sur un jour, une semaine, un mois ou une année, et l'avis à un instant T. En haut, l'avis au début de la période et celui de l'instant choisi, en un mot ; en dessous,
     la part des notes positives et négatives. On glisse sur la courbe pour changer d'instant. Le serveur ne garde un point que s'il ne peut trahir
     la note de personne (topics._remember). Le dernier point est le résultat du moment, celui de la carte au-dessus. */
  var EVO = { id: null, span: 'week', d: null, at: 1 }, SPANS = ['day', 'week', 'month', 'year'];
  function evoLoad() {
    var id = topic.id, span = EVO.span;
    if (!$('t-evo')) return;
    api('GET', 'topics/' + id + '/history?period=' + span).then(function (d) {
      if (!$('t-evo') || topic.id !== id || EVO.span !== span) return;
      EVO.id = id; EVO.d = d; EVO.at = 1; $('t-evo').innerHTML = evoCard();
    }, function () {});          /* sans réponse, la page reste utile : la courbe manque, le résultat est là */
  }
  function evoPoints() {          /* x : la place dans la période, de 0 à 1 ; le premier point peut dater d'avant : il commence à gauche */
    var from = Date.parse(EVO.d.since), all = topic.dist, n = topic.n, end = Date.now();
    return EVO.d.points.map(function (p) { var at = Date.parse(p.at); return { at: at, x: Math.max(0, Math.min(1, (at - from) / (end - from))), old: at <= from, median: p.median, split: p.split, pos: p.pos, neg: p.neg }; })
      .concat({ at: end, x: 1, now: true, median: topic.median, split: topic.split, pos: Math.round(100 * (all[3] + all[4]) / n), neg: Math.round(100 * (all[0] + all[1]) / n) });
  }
  function evoWhen(p, short) {
    var how = EVO.span === 'day' ? { hour: '2-digit', minute: '2-digit' } : EVO.span === 'week' ? (short ? { day: 'numeric', month: 'short' } : { weekday: 'long', hour: '2-digit', minute: '2-digit' }) : EVO.span === 'month' ? { day: 'numeric', month: short ? 'short' : 'long' } : { day: 'numeric', month: short ? 'short' : 'long', year: 'numeric' };
    var said = p.now ? t('evo_now') : p.old ? t('evo_ago_' + EVO.span) : new Date(p.at).toLocaleString(LANG, how);
    if (LANG === 'fr') said = said.replace(/^1 /, '1er ');
    return said.charAt(0).toUpperCase() + said.slice(1);
  }
  function evoWord(p) { return '<i class="vd" data-lv="' + lvOf(p) + '">' + wordOf(p) + '</i>'; }
  function evoSay(points) {          /* l'avis à l'instant choisi : le dernier résultat connu à ce moment-là */
    var first = points[0], p = points.filter(function (q) { return q.x <= EVO.at; }).pop() || first;
    return { p: p, html: '<div><small>' + evoWhen(first) + '</small>' + evoWord(first) + '</div><span aria-hidden="true">→</span><div><small>' + evoWhen(p) + '</small>' + evoWord(p) + '</div>',
      shares: '<b class="up">' + t('evo_pos', pct(p.pos)) + '</b> · <b class="down">' + t('evo_neg', pct(p.neg)) + '</b>', text: evoWhen(p) + (LANG === 'fr' ? ' : ' : ': ') + wordOf(p) };
  }
  /* Ce qui s'est passé ce jour-là : l'article partagé sur ce sujet près de l'instant choisi. Tant que personne n'a
     touché la courbe, c'est celui du plus grand changement, s'il y en a un d'au moins quinze points. On montre l'article, on ne dit pas qu'il explique le reste. */
  function evoPins() {
    var from = Date.parse(EVO.d.since), end = Date.now();
    return EVO.d.press.map(function (a) { return { a: a, x: Math.max(0, Math.min(1, (Date.parse(a.at) - from) / (end - from))) }; });
  }
  function evoThat(points) {
    function near(x) { return evoPins().filter(function (p) { return Math.abs(p.x - x) <= 0.04; }).sort(function (a, b) { return Math.abs(a.x - x) - Math.abs(b.x - x); })[0]; }
    var turn = null, most = 15, pin = near(EVO.at), a;
    if (!pin && EVO.at === 1) {
      points.forEach(function (p, i) { var q = points[i - 1], by = q ? Math.abs(p.pos - p.neg - q.pos + q.neg) : 0; if (by >= most) { most = by; turn = p; } });
      pin = turn && near(turn.x);
    }
    if (!pin) return '';
    a = pin.a;
    return '<a class="evo-that" href="#link/' + a.id + '"><small>' + t('evo_that', new Date(a.at).toLocaleDateString(LANG, { day: 'numeric', month: 'long' }).replace(/^1 /, LANG === 'fr' ? '1er ' : '1 ')) + '</small><b>' + esc(a.title) + '</b><span>' + esc(a.source) + ' ›</span></a>';
  }
  function evoCard() {
    var head = '<div class="evo-h"><h2>' + t('evo_t') + '</h2>' + seg('evo', t('evo_t'), EVO.span, SPANS.map(function (s) { return [s, t('evo_' + s)]; })) + '</div>', points, say;
    if (EVO.id !== topic.id || !EVO.d) return head + '<div class="evo-wait"></div>';
    if (!EVO.d.points.length) return head + '<p class="mut">' + t('evo_none') + '</p>';
    points = evoPoints(); say = evoSay(points);
    function path(k) { return points.map(function (p, i) { return i ? 'H' + (p.x * 1000).toFixed(1) + 'V' + (100 - p[k]) : 'M' + (p.x * 1000).toFixed(1) + ' ' + (100 - p[k]); }).join(''); }
    return head + '<div class="evo-say" id="evo-say">' + say.html + '</div><p class="evo-sh" id="evo-sh">' + say.shares + '</p>' +
      '<div class="evo-box"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><path class="neg" d="' + path('neg') + '"/><path class="pos" d="' + path('pos') + '"/></svg>' + evoPins().map(function (p) { return '<em class="evo-pin" style="left:' + (p.x * 100).toFixed(2) + '%"></em>'; }).join('') +
      '<div class="evo-band" aria-hidden="true">' + points.slice(0, -1).map(function (p, i) { return '<u data-lv="' + lvOf(p) + '" style="left:' + (p.x * 100).toFixed(2) + '%;right:' + (100 - points[i + 1].x * 100).toFixed(2) + '%"></u>'; }).join('') + '</div>' +
      '<input type="range" id="evo-at" min="0" max="1000" step="1" value="' + Math.round(EVO.at * 1000) + '" aria-label="' + esc(t('evo_slide')) + '" aria-valuetext="' + esc(say.text) + '"><s id="evo-x" style="left:' + EVO.at * 100 + '%"></s></div>' +
      '<div class="evo-ax" aria-hidden="true"><span>' + evoWhen({ at: Date.parse(EVO.d.since) }, true) + '</span><span>' + t('evo_now') + '</span></div><div id="evo-that">' + evoThat(points) + '</div>' +
      tip('evo', t('evo_tip'), t('evo_t'), para(t('evo_how', num(EVO.d.min_notes))));
  }
  function evoMove(el) {
    var say, points = evoPoints();
    EVO.at = Math.max(points[0].x, el.value / 1000);
    say = evoSay(points);
    $('evo-say').innerHTML = say.html; $('evo-sh').innerHTML = say.shares; $('evo-that').innerHTML = evoThat(points); $('evo-x').style.left = EVO.at * 100 + '%'; el.setAttribute('aria-valuetext', say.text);
  }
  function topicTabs() { return seg('tab', t('comments'), S.tab, [['comments', t('comments') + ' ' + num(topic.comments)], ['press', t('press') + ' ' + num(topic.links)]]); }
  function showTopic(d) {       /* après une note : les chiffres changent, ce que la personne est en train d'écrire reste */
    if (!topic || d.id !== topic.id || !$('t-main')) return;
    topic = d; topic.again = false;
    $('t-main').innerHTML = topicMain(); evoLoad();
  }
  function topicBody() {
    var body = $('t-body'), id = topic.id;
        talk = { kind: 'topic', target: id, section: topic.section };
    if (S.tab === 'comments') { body.innerHTML = (AI ? '<div class="th-h solo">' + tldrButton() + '</div><div id="tldr"></div>' : '') + '<div id="thread"></div>' + dockForm(); return thread(); }
    body.innerHTML = '<div class="slot opts">' + shareButton() + '</div><div id="list"></div>';
    return api('GET', 'links?topic=' + id).then(function (d) {
      if (!$('list') || topic.id !== id) return;
      $('list').innerHTML = d.items.length ? '<ol class="nlist">' + d.items.map(function (x) { x.topic = null; return newsCard(x); }).join('') + '</ol>' : empty(t('no_press'));
      topic.links = Math.max(d.items.length, d.more ? topic.links : 0); $('t-tabs').innerHTML = topicTabs();
    }, oops);
  }

  /* Les commentaires d'un sujet ou d'un article, dans #thread */
  var talk = { kind: '', target: '', section: '' };
  function thread() {
    var kind = talk.kind, target = talk.target;
    return api('GET', { topic: 'topics/', link: 'links/', blog: 'blogs/' }[kind] + target + '/comments').then(function (d) {
      if (!$('thread') || talk.target !== target) return;
      $('thread').innerHTML = d.items.length ? '<ol>' + d.items.map(comment).join('') + '</ol>' : empty(t('no_comment'));
      var n = d.items.reduce(function (n, x) { return n + (x.deleted ? 0 : 1) + x.replies.length; }, 0);
      if (kind === 'topic' && topic) { topic.comments = n; $('t-tabs').innerHTML = topicTabs(); }
      if ($('l-count')) $('l-count').textContent = n ? many('n_comment', 'n_comments', n) : t('comments');
      if ($('a-count')) $('a-count').textContent = n ? num(n) : '';
      main.querySelectorAll('[data-act=tldr]').forEach(function (b) { b.hidden = n < AI; });
      if ($('tldr') && +$('tldr').getAttribute('data-n') !== n) $('tldr').innerHTML = '';      /* le fil a changé : le résumé n'est plus le bon */
    }, oops);
  }

  /* ------------------------------------------------------------ écrans : la une, les posts, le blogue, un article, un texte long */
  /* ------------------------------------------------------------ écran : chercher
     Un seul champ pour tout, au milieu de la barre. Par défaut on cherche partout : les sujets, sur
     Wikipédia, puis les personnes, les articles de presse, les posts et les textes longs d'Opidia. On peut aussi ne garder que Wikipédia (les sujets à
     noter, et rien d'autre), la presse, les posts ou le blogue.
     Ce qu'on a tapé reste quand on ouvre une réponse et qu'on revient. */
  var WIKI_FIRST = 4, WIKI_ALL = 8;  /* quand on cherche partout : sujets montrés d'abord, et sujets en tout après le bouton. Dans le rayon Wikipédia, toutes les réponses se voient d'emblée */
  var findTimer, findSeq = 0, results = [], known = {};      /* known : les réponses de Wikipédia déjà reçues, pour ne pas les redemander au retour */
  function viewSearch() {
    return Promise.resolve('<h1 class="sr">' + t('search') + '</h1><div class="find"><label class="sr" for="q" id="q-label"></label><input id="q" type="search" autocomplete="off" enterkeyhint="search" maxlength="80" value="' + esc(S.q) + '"></div>' +
      '<div class="opts scopes">' + seg('scope', t('in_'), S.scope, SCOPES.map(function (k) { return [k, t('in_' + k)]; })) + '</div><p class="sub" id="find-how"></p>' +
      '<div id="found" hidden><section id="f-wiki"><div class="found-h"><h2 class="h">' + t('s_wiki') + '</h2><label class="sr" for="wl">' + t('find_lang') + '</label><select id="wl">' + WIKIS.map(function (w) { return '<option value="' + w[0] + '"' + (w[0] === S.wiki ? ' selected' : '') + '>' + w[1] + '</option>'; }).join('') + '</select></div>' +
      '<div id="found-list" aria-live="polite"></div></section><div id="ofound" class="ofound" aria-live="polite"></div></div>');
  }
  function find() {
    var q = S.q.trim(), all = S.scope === 'all', wiki = all || S.scope === 'wiki', mine = ++findSeq, key = S.wiki + '|' + q.toLowerCase(), old;
    clearTimeout(findTimer);
    if (!$('found')) return;
    $('q').placeholder = $('q-label').textContent = t('find_' + S.scope);
    $('find-how').textContent = t('find_how_' + S.scope);
    $('find-how').hidden = !($('found').hidden = q.length < 2);
    $('f-wiki').hidden = !wiki;
    results = [];
    if (q.length < 2) { $('found-list').innerHTML = $('ofound').innerHTML = ''; return; }
    old = wiki && known[key];
    if (old) showTopics(old); else if (!$('found-list').firstChild) $('found-list').innerHTML = '<p class="sub">' + t('finding') + '</p>';
    if (!$('ofound').firstChild) $('ofound').innerHTML = wiki ? '' : '<p class="sub">' + t('finding') + '</p>';
    findTimer = setTimeout(function () {
      if (wiki && !old) askWikipedia(q, S.wiki).then(function (list) {
        if (list) known[key] = list;
        if (mine === findSeq && $('found-list')) showTopics(list);
      });
      if (S.scope !== 'wiki') api('GET', 'search?q=' + encodeURIComponent(q) + (all ? '' : '&in=' + S.scope)).then(function (d) {
        if (mine === findSeq && $('ofound')) $('ofound').innerHTML = showOpinions(d, all);
      }, function (err) { if (mine === findSeq && $('ofound')) $('ofound').innerHTML = '<p class="sub">' + esc(message(err)) + '</p>'; });
    }, 350);
  }
  /* Deux questions à Wikipédia en même temps : les pages dont le nom commence par ce qui est tapé, et celles qui y répondent le mieux
     par n'importe quel mot de leur nom ou de leur texte (« truchot » trouve « Olivier Truchot »). Une question sans réponse rend null :
     l'autre suffit pour afficher une liste. La recherche de l'accueil du site et celle du simulateur font de même (web/index.html).
     Rend la liste des pages, ou null si Wikipédia n'a répondu à aucune des deux. */
  function askWikipedia(q, lang) {
    function ask(how) {
      return fetch('https://' + lang + '.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&origin=*&redirects=1' + how + encodeURIComponent(q) +
        '&prop=pageimages%7Cdescription%7Cpageprops&ppprop=wikibase_item%7Cdisambiguation&piprop=thumbnail&pilicense=free&pithumbsize=120', { credentials: 'omit', referrerPolicy: 'no-referrer' })
        .then(function (r) { if (!r.ok) throw r.status; return r.json(); })
        .then(function (d) {
          return (d.query && d.query.pages || []).filter(function (p) { return p.pageprops && p.pageprops.wikibase_item && !('disambiguation' in p.pageprops); })
            .sort(function (a, b) { return a.index - b.index; }).map(function (p) { return { lang: lang, title: p.title, desc: p.description || '', image: p.thumbnail && p.thumbnail.source || '' }; });
        })
        .catch(function () { return null; });
    }
    return Promise.all([ask('&generator=prefixsearch&gpsnamespace=0&gpslimit=8&gpssearch='), ask('&generator=search&gsrnamespace=0&gsrlimit=8&gsrsearch=')]).then(function (both) {
      return both[0] || both[1] ? mixFound(q, both[0] || [], both[1] || []) : null;
    });
  }
  /* Les deux réponses en une liste : d'abord les pages dont le nom commence par le texte, puis les meilleures réponses de la recherche par mots, puis les autres noms */
  function mixFound(q, names, texts) {
    function bare(s) { return String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
    var key = bare(q), out = [], seen = {};
    function take(list, test) { list.forEach(function (x) { if (!seen[x.title] && (!test || test(x))) { seen[x.title] = 1; out.push(x); } }); }
    take(names, function (x) { return bare(x.title).indexOf(key) === 0; });
    take(texts);
    take(names);
    return out;
  }
  function foundRow(x, i, act, open) {      /* open : la ligne se voit d'emblée, même après les premières */
    return '<li class="row"' + (open || i < WIKI_FIRST ? '' : ' hidden') + '><button type="button" class="row-main" data-act="' + act + '" data-v="' + i + '">' + thumb(x) + '<span class="row-txt" dir="auto"><b>' + esc(x.title) + '</b><small>' + esc(x.desc) + '</small></span><span aria-hidden="true">›</span></button></li>';
  }
  function showTopics(list) {        /* les sujets trouvés sur Wikipédia ; null : Wikipédia n'a pas répondu */
    var only = S.scope === 'wiki';
    results = list = list && (only ? list : list.slice(0, WIKI_ALL));
    results = results || [];
    $('found-list').innerHTML = !list || !list.length ? '<p class="sub">' + t(list ? 'find_none' : 'find_down') + '</p>' : '<ol>' + list.map(function (x, i) {
      return foundRow(x, i, 'found', only);
    }).join('') + '</ol>' + (!only && list.length > WIKI_FIRST ? '<button type="button" class="lnk" data-act="found-all">' + t('s_more') + '</button>' : '');
  }
  function showOpinions(d, all) {    /* ce que le serveur a trouvé dans Opidia, rayon par rayon (server/posts.py, search) */
    function part(name, list, open, each, close) { return list.length ? '<section>' + (all ? '<h2 class="h">' + t('s_' + name) + '</h2>' : '') + open + list.map(each).join('') + close + '</section>' : ''; }
    return part('people', d.people, '<ul class="o-people">', function (a) { return '<li><a href="#u/' + encodeURIComponent(a.pseudo) + '">' + avatar(a.pseudo, 'sm') + '<b>' + esc(a.pseudo) + '</b><span aria-hidden="true">›</span></a></li>'; }, '</ul>') +
      part('links', d.links, '<ol class="nlist">', function (x) { return newsCard(x); }, '</ol>') +
      part('posts', d.posts, '<ol class="flist">', opinion, '</ol>') +
      part('blogs', d.blogs, '<ol class="flist">', blogCard, '</ol>') || '<p class="' + (all ? 'sub none-too' : 'empty') + '">' + t(all ? 'o_none_all' : 'o_none') + '</p>';
  }

  function listPage(name, page) {
    var mine = name === 'news' && S.news === 'mine', ask = '?sort=' + S[name] + '&page=' + page + (name === 'news' && S.sec ? '&section=' + S.sec : '') + (mine && READ.at ? '&at=' + READ.at + (READ.far ? '&far=1' : '') : '');
    if (mine && !READ.at) READ.sent = toSend();
    return mine && READ.sent ? api('POST', 'links/mine' + ask, READ.sent) : api('GET', { news: 'links', feed: 'feed', blog: 'blogs' }[name] + ask);
  }
  /* La Une : ce sont les gens qui la font. Le premier du classement passe en tête, puis viennent les articles classés et ceux à départager (server/une.py).
     Manifeste : « Ensemble, vous choisissez aussi les articles qui méritent la Une. » « Pour vous » est une autre liste, à côté : les catégories et
     les journaux que la personne a choisis elle-même. Aucun réglage ne change la Une. Le menu des catégories réduit la liste montrée à une seule.
     Entre deux pages, l'ordre peut bouger (un ▲ arrive, l'heure tourne) : un article déjà à l'écran n'est pas montré une seconde fois. */
  /* « Mes enregistrements » (server/suivis.py) : garder une page pour y revenir. SAVED : ce que la personne garde, pour dessiner les signets sans rien
     demander au serveur. Enregistrer n'est pas noter : aucun résultat n'en dépend, et personne d'autre ne le voit.
     Un signet ne se remplit, et ne se vide, que lorsque le serveur a répondu. SAVING : les envois en cours ; un deuxième appui n'en fait pas partir un autre. */
  var SAVED = {}, SAVING = {};
  function savedSet(keys) { SAVED = {}; keys.forEach(function (k) { SAVED[k] = 1; }); }
  function markButton(kind, id, title) {
    var on = !!SAVED[kind + '|' + id];
    return '<button type="button" class="keep" data-act="keep" data-k="' + kind + '" data-v="' + id + '" aria-pressed="' + on + '" aria-label="' + esc(t('kp_of', title)) + '" title="' + t(on ? 'kp_on' : 'kp') + '">' + ico('mark') + '</button>';
  }
  function marks(kind, id) {          /* tous les signets de cette page à l'écran, d'un coup : le bouton reste le même, le doigt et le lecteur d'écran ne le perdent pas */
    var on = !!SAVED[kind + '|' + id];
    document.querySelectorAll('[data-act="keep"][data-k="' + kind + '"][data-v="' + id + '"]').forEach(function (b) {
      var say = b.querySelector('span');
      b.setAttribute('aria-busy', !!SAVING[kind + '|' + id]); if (b.hasAttribute('aria-pressed')) b.setAttribute('aria-pressed', on);
      if (say) say.textContent = t(say.getAttribute(on ? 'data-on' : 'data-off') || (on ? 'kp_on' : 'kp')); else b.title = t(on ? 'kp_on' : 'kp');
    });
  }
  function keep(kind, id, on, back) {          /* back : ce qu'un retrait a enlevé ; « Annuler » le rend, avec sa date */
    var key = kind + '|' + id;
    if (SAVING[key]) return;
    SAVING[key] = true; marks(kind, id);
    api('PUT', 'saved', { kind: kind, id: id, on: on, back: back }).then(function (d) {
      delete SAVING[key]; savedSet(d.keys); marks(kind, id);
      if (route === 'saved') savedGone(key, on);
      if (!on) toast(t('kp_off'), t('kp_undo'), function () { keep(kind, id, true, d.back); });
      else if (route === 'saved') toast(t('kp_done')); else toast(t('kp_done'), t('kp_see'), function () { location.hash = 'saved'; });
    }, function (err) { delete SAVING[key]; marks(kind, id); toast(message(err), t('retry'), function () { keep(kind, id, on, back); }); });
  }
  /* En haut d'une page : le retour, le signet et, pour un sujet, le partage. Un article a déjà le sien, avec ses autres gestes */
  function backRow(href, kind, x) { return '<div class="back-row"><a class="back" href="' + href + '" data-act="back">' + t('back') + '</a><span>' + markButton(kind, x.id, x.title) + (kind === 'topic' ? sendPage(x.id, x.title) : '') + '</span></div>'; }
  /* Une ligne de la liste : le nom, ce que c'est, et ce qu'on peut y faire. Si l'avis général a changé depuis le jour de l'ajout, elle le dit. */
  function savedRow(x, full) {
    var link = x.type === 'link', what = link ? 'link' : (x.roles || []).filter(function (r) { return STR['one-' + r]; })[0] || x.kind;
    function word(o) { return o.split ? t('split') : verdict(o.median); }
    return '<li data-p="' + (link ? 'link' : 'topic') + '|' + x.id + '" data-k="' + (link ? 'link' : x.kind) + '"><a href="#' + (link ? 'link' : 'topic') + '/' + x.id + '">' + thumb(x) + '<span><b dir="auto">' + esc(x.title) + '</b><small>' + (link ? esc(paperOf(x)) : t('one-' + what)) + ' · <i>' + t(link ? 'kp_read' : !x.rated ? 'kp_rate' : x.open ? 'kp_res' : 'kp_page') + '</i></small>' +
      (!link && x.was && x.open && word(x.was) !== word(x) ? '<small class="kp-ev">' + word(x.was) + ' → ' + word(x) + '</small>' : '') + '</span></a>' + (full ? markButton(link ? 'link' : 'topic', x.id, x.title) : '') + '</li>';
  }
  function savedNone() { return '<div class="empty"><p>' + t('kp_empty') + '</p><p style="margin-top:12px"><a class="btn" href="#rate">' + t('kp_go') + '</a></p></div>'; }
  /* Dans « Mon profil », sous le pseudo : les trois dernières. Seul le compte lui-même reçoit sa liste, et son compteur. */
  function savedCard(d) {
    return !d ? '' : '<section class="card kp-card"><div class="kp-h"><h2>' + t('kp_t') + (d.n ? ' <span>(' + num(d.n) + ')</span>' : '') + '</h2>' + (d.n ? '<a href="#saved">' + t('kp_all') + ' ›</a>' : '') + '</div><p class="mut small">' + t('kp_only') + '</p>' +
      (d.n ? '<ul class="kp">' + d.items.map(function (x) { return savedRow(x); }).join('') + '</ul>' : '<p>' + t('kp_empty') + '</p><p class="kp-go"><a class="btn quiet" href="#rate">' + t('kp_go') + '</a></p>') + '</section>';
  }
  function savedTop() { return api('GET', 'saved?top=3').catch(function () { return null; }); }          /* sans réponse, le profil s'affiche quand même */
  var KEPT_KINDS = ['', 'things', 'people', 'link'];
  function viewSaved() {
    return api('GET', 'saved').then(function (d) {
      d.items.forEach(function (x) { SAVED[(x.type === 'link' ? 'link' : 'topic') + '|' + x.id] = 1; });          /* une page gardée depuis un autre appareil a son signet plein, ici aussi */
      return toMore() + '<h1 class="h" tabindex="-1">' + t('kp_t') + '</h1><p class="mut small kp-only">' + t('kp_only') + '</p>' + (!d.items.length ? savedNone() :
        '<div class="chips" role="group" aria-label="' + t('kp_t') + '">' + KEPT_KINDS.map(function (k) { return '<button type="button" data-act="kp-f" data-v="' + k + '" aria-pressed="' + (k === S.kept) + '">' + t('kp_' + (k || 'f')) + '</button>'; }).join('') + '</div>' +
        '<ul class="kp" id="kp">' + d.items.map(function (x) { return savedRow(x, true); }).join('') + '</ul><p class="mut" id="kp-0" hidden>' + t('kp_none') + '</p>');
    });
  }
  function savedShow() {          /* le filtre, et ce qui vient d'être retiré */
    var n = 0;
    if (!$('kp')) return;
    $('kp').querySelectorAll('li').forEach(function (li) { li.hidden = li.hasAttribute('data-gone') || !!S.kept && li.getAttribute('data-k') !== S.kept; n += !li.hidden; });
    $('kp-0').hidden = n > 0;
  }
  function savedGone(key, on) {          /* une ligne retirée s'en va ; « Annuler » la remet à sa place */
    var li = $('kp') && $('kp').querySelector('li[data-p="' + key + '"]'), next;
    if (on ? !li : !Object.keys(SAVED).length) { render(true); return; }
    if (!li) return;
    if (on) li.removeAttribute('data-gone'); else li.setAttribute('data-gone', '');
    next = li.nextElementSibling || li.previousElementSibling;
    savedShow();
    if (!on && next && next.firstChild) next.firstChild.focus({ preventScroll: true });
  }
  var MINE = { papers: [], sections: [], themes: [], less: [], pile: { themes: [] }, ask: { themes: [], papers: [] } };          /* ce que la personne a choisi pour « Pour vous », d'après la dernière liste reçue */
  /* La lecture en cours de « Pour vous » : l'instant de sa première page, que les suivantes renvoient (la liste ne bouge pas pendant qu'on la lit, ni
     au retour d'un article), et si la personne a voulu remonter plus loin. Rouvrir l'onglet, ou une demi-heure, la remet à jour. */
  var READ = { at: 0, since: 0, far: false, sent: null };
  function readAgain() { READ = { at: 0, since: 0, far: false, sent: null }; }
  /* Les articles ouverts chez le journal, ou résumés par « En bref » : les OPENED derniers, sur cet appareil et pour ce compte, si la personne a dit oui.
     Ils partent avec la demande de « Pour vous » (server/pour_vous.py, _reads), qui ne les garde pas. Rien d'écrit : la question n'a pas eu de
     réponse. « 0 » : c'est non. Les communautés ont leur propre page : rien n'y est retenu. */
  var OPENED = 30, NOASK = false;
  function openKey() { return 'opidia-lus-' + ME.shelf; }
  function opened() { var list = null; try { list = JSON.parse(load(openKey())); } catch (err) {} return Array.isArray(list) ? list : null; }
  function openedSet(on) { if (on ? !opened() : load(openKey()) !== '0') store(openKey(), on ? '[]' : '0'); }          /* dire non efface la liste */
  function openedAdd(id) { var list = opened(); if (list) store(openKey(), JSON.stringify([id].concat(list.filter(function (x) { return x !== id; })).slice(0, OPENED))); }
  /* Ce que la personne ne veut plus voir ici, sur cet appareil et pour ce compte : les articles « Pas pour moi » (away) et les sujets dont elle veut
     moins (calm), sept jours ; les questions auxquelles elle a dit non (no), et l'heure de sa dernière réponse (asked). Aucun compte public n'en dépend. */
  function lessKey() { return 'opidia-moins-' + ME.shelf; }
  function lessGet() {
    var d = null, from = Date.now() - 6048e5;
    function live(list) { return (Array.isArray(list) ? list : []).filter(function (x) { return x[1] > from; }).slice(0, 200); }
    try { d = JSON.parse(load(lessKey())); } catch (err) {}
    return { away: live(d && d.away), calm: live(d && d.calm), no: d && Array.isArray(d.no) ? d.no : [], asked: d && +d.asked > from ? d.asked : 0 };
  }
  function lessSet(k, value) { var d = lessGet(); d[k] = value; store(lessKey(), JSON.stringify(d)); }
  function lessHas(k, id) { return lessGet()[k].some(function (x) { return x[0] === id; }); }
  function calmed(id) { return lessHas('calm', id); }
  function calm(x) { lessSet('calm', [[x.pick.about, Date.now(), x.topic.title]].concat(lessGet().calm)); toast(t('ls_ok')); }
  /* Ce qui part avec la demande, figé au début d'une lecture : la liste ne bouge pas entre deux pages. Rien : une demande ordinaire. */
  function toSend() {
    var d = lessGet(), sent = { opened: opened() || [], away: d.away.map(function (x) { return x[0]; }), calm: d.calm.map(function (x) { return x[0]; }) };
    return sent.opened.length + sent.away.length + sent.calm.length ? sent : null;
  }
  function openedInfo() { return tipButton('opened', t('op_t'), para(t('op_how', OPENED)) + para(t('op_kept')) + para(t('op_not'))); }
  /* Une question à la fois, sur une ligne, après le troisième article : les articles ouverts d'abord, puis un thème où vont les gestes, puis un journal
     qui ne reçoit que des ▼ (server/pour_vous.py, _questions). « Non » est retenu : elle ne revient pas. Après une réponse, aucune autre question pendant sept jours. */
  function askRow() {
    var no = lessGet().no, theme = MINE.ask.themes.filter(function (k) { return no.indexOf('th-' + k) < 0; })[0], paper = MINE.ask.papers.filter(function (p) { return no.indexOf('pa-' + p.id) < 0; })[0];
    function row(text, act, v, info) {
      function b(yes) { return '<button type="button" class="btn quiet" data-act="' + act + '" data-v="' + esc(v) + '"' + (yes ? ' data-yes' : '') + '>' + t(yes ? 'op_yes' : 'op_no') + '</button>'; }
      return '<li class="fil-now nw-start nw-ask"><p>' + text + '</p><span>' + b(true) + b(false) + info + '</span></li>';
    }
    if (!NOASK && load(openKey()) === null) return row(t('op_q'), 'op-say', '', openedInfo());
    if (lessGet().asked) return '';
    return theme ? row(t('ask_th', esc(t('th-' + theme))), 'ask-say', 'th-' + theme, '') : paper ? row(t('ask_pa', esc(paper.paper || paper.id)), 'ask-say', 'pa-' + paper.id, '') : '';
  }
  /* Le texte qui présente un écran s'affiche en entier la première fois qu'on y vient sur cet appareil. Ensuite il se range derrière un « i », et
     il reste l'action. FIRST garde la réponse tant que l'app est ouverte : le texte ne disparaît pas sous les yeux. */
  var FIRST = {}, LEADS = { feed: ['feed_t', 'feed_sub'], blog: ['blog_t', 'blog_sub'] };
  function firstTime(name) { if (!(name in FIRST)) { FIRST[name] = !load('opidia-vu-' + name); store('opidia-vu-' + name, '1'); } return FIRST[name]; }
  function leadText(name) { return '<b>' + t(LEADS[name][0]) + '</b> ' + t(LEADS[name][1], num(MAX_BLOG)); }
  function leadInfo(name) { return '<button type="button" class="info" data-act="lead" data-v="' + name + '" aria-label="' + esc(t('info')) + '" title="' + esc(t('info')) + '">i</button>'; }
  function lead(name, action) { return firstTime(name) ? '<div class="lead-in"><p>' + leadText(name) + '</p>' + action + '</div>' : '<div class="lead-s">' + leadInfo(name) + action + '</div>'; }
  function flip(list, v) { return list.indexOf(v) > -1 ? list.filter(function (x) { return x !== v; }) : list.concat([v]); }
  function themeNames(list) { return list.map(function (k) { return t('th-' + k); }); }
  function mineNames() { return MINE.sections.map(function (s) { return t(s); }).concat(MINE.papers); }
  /* « Mes choix » : un brouillon, comme « Mes centres d'intérêt », dont il reprend les gestes (TH, plus bas). Rien n'est enregistré avant le bouton,
     et chaque geste est éteint tant que la personne ne l'a pas allumé elle-même. */
  var PAPERS_TOP = 10;
  function mineOpen() {
    return api('GET', 'papers').then(function (d) {
      PAPERS = d; THN = null;
      TH = { press: true, order: d.themes.slice(), pct: d.themes.length ? d.discovery : d.start, signals: d.signals.concat(opened() ? ['opened'] : []), less: d.less, calm: lessGet().calm, sections: d.sections.slice(), papers: d.mine.slice(), all: false, sort: false, more: false };
      mineDraw(); $('pop').scrollTop = 0;
    }, oops);
  }
  function mineDraw(focus) {
    var n = TH.order.length, tenth = TH.pct / 10, pile = PAPERS.pile.themes, known = PAPERS.known.filter(function (p, i) { return TH.more || i < PAPERS_TOP || TH.papers.indexOf(p.id) > -1; });
    function toggle(act, v, on, label) { return '<button type="button" data-act="' + act + '" data-v="' + esc(v) + '" aria-pressed="' + on + '">' + esc(label) + '</button>'; }
    thShow('<h2 id="pop-t">' + t('nw_mine_b') + '</h2><p class="mut small">' + t('nw_mine_sub') + '</p><h3>' + t('th_b') + '</h3><p class="mut small">' + t(n >= TH_MOST ? 'th_full' : 'th_how') + '</p>' + thChips(PAPERS.all_themes, t('th_b')) + mineNow() +
      (pile.length && pile.join() !== TH.order.join() ? '<p class="small">' + esc(t('nw_known', themeNames(pile).join(', '))) + ' <button type="button" class="lnk" data-act="nw-same">' + t('nw_take') + '</button></p>' : '') +
      '<h3>' + t('nw_share_q') + '</h3><fieldset class="th-pct"' + (n ? '' : ' disabled') + '>' + seg('th-pct', t('nw_share_q'), n ? String(TH.pct) : '', [0, 10, 20, 30].map(function (v) { return [String(v), pct(v)]; })) + '<p class="mut small" aria-live="polite">' + t(!n ? 'nw_d' : tenth > 1 ? 'nw_d2' : 'nw_d' + tenth, tenth) + '</p></fieldset>' +
      tipTop('signals', t('nw_sig_t'), para(t('sg_1')) + para(t('sg_2')) + para(t('sg_3')) + para(t('sg_4', OPENED)) + para(t('sg_5'))) + '<div class="chips wrap" role="group" aria-label="' + esc(t('nw_sig_t')) + '">' + ['arrows', 'rated', 'opened'].map(function (s) { return toggle('nw-sig', s, TH.signals.indexOf(s) > -1, t('sg_' + s)); }).join('') + '</div>' +
      '<h3>' + t('nw_cats') + '</h3><p class="mut small">' + t('nw_only') + '</p><div class="chips wrap" role="group" aria-label="' + esc(t('nw_cats')) + '">' + SECTIONS.map(function (s) { return toggle('nw-cat', s, TH.sections.indexOf(s) > -1, t(s)); }).join('') + '</div>' +
      '<h3>' + t('pp_t') + '</h3>' + (PAPERS.known.length ? '<div class="chips wrap" role="group" aria-label="' + esc(t('pp_t')) + '">' + known.map(function (p) { return toggle('nw-paper', p.id, TH.papers.indexOf(p.id) > -1, p.id); }).join('') + '</div>' +
        (known.length < PAPERS.known.length ? '<button type="button" class="lnk" data-act="nw-papers">' + t('nw_more', PAPERS.known.length) + '</button>' : '') : '<p class="mut small">' + t('pp_none') + '</p>') + lessChips() +
      '<div class="pop-go"><button type="button" class="btn" data-act="nw-save">' + t('save') + '</button><button type="button" class="btn quiet" data-act="pop-close">' + t('cancel') + '</button></div>', focus);
  }
  /* Les journaux et les sujets dont on veut moins. Rien si la liste est vide ; un appui les rétablit. */
  function lessChips() {
    var all = TH.less.map(function (p) { return ['pa', p, p]; }).concat(TH.calm.map(function (x) { return ['to', x[0], x[2]]; }));
    return all.length ? '<h3>' + t('ls_t') + '</h3><div class="chips wrap">' + all.map(function (x) { return '<button type="button" class="ls-x" data-act="nw-back" data-k="' + x[0] + '" data-v="' + esc(x[1]) + '" aria-label="' + esc(t('ls_back', x[2])) + '"><span dir="auto">' + esc(x[2]) + '</span>' + ico('x') + '</button>'; }).join('') + '</div>' : '';
  }
  function mineSet(change) {          /* enregistre, puis montre la nouvelle sélection depuis le début */
    return api('PUT', 'papers', change).then(function (d) {
      ME.papers = d.mine; readAgain(); scrolls.news = 0;
      if (route === 'news') { window.scrollTo(0, 0); render(true); }
    });
  }
  /* Dans « Mes choix » : ce que la sélection montre vraiment en ce moment, et les thèmes qui n'ont pas d'article. Rien si elle n'est pas à l'écran. */
  function mineNow() {
    var list = route === 'news' && S.news === 'mine' && MINE.themes.length && $('list');
    if (!list) return '';
    function n(why) { return list.querySelectorAll('[data-why="' + why + '"]').length; }
    return '<p class="mut small">' + t('nw_now', many('nw_on_1', 'nw_on_n', n('theme')) + (n('discovery') ? ' · ' + many('nw_disc_1', 'nw_disc_n', n('discovery')) : '')) + (MINE.zero.length ? ' ' + esc(t('nw_zero', themeNames(MINE.zero).join(', '))) : '') + '</p>';
  }
  /* Sans thème : proposer d'en choisir, ou de reprendre ceux des cartes à noter. Les articles, eux, sont déjà là. */
  function mineStart(pile) {
    return '<div class="fil-now nw-start"><p>' + (pile.length ? esc(t('nw_known', themeNames(pile).join(', '))) : t('nw_start')) + '</p><button type="button" class="btn quiet" data-act="' + (pile.length ? 'nw-take' : 'nw-mine') + '">' + t(pile.length ? 'nw_take' : 'nw_pick') + '</button></div>';
  }
  /* Sous la liste : la suite, ou la fin. Elle s'arrête là où les choix s'arrêtent : elle ne s'élargit pas toute seule. */
  function mineAfter(d, next, any) {
    var picked = MINE.themes.length || mineNames().length;
    return moreButton(d, next) || '<div class="nw-end"><p>' + t(any ? 'nw_end' : S.sec ? 'nw_none_sec' : picked ? 'nw_empty' : 'news_empty') + '</p><div>' + (picked ? '<button type="button" class="btn quiet" data-act="nw-mine">' + t(any ? 'nw_adj' : 'nw_wide') + '</button>' : '') +
      (d.older ? '<button type="button" class="btn quiet" data-act="more" data-v="0" data-far>' + t('nw_far') + '</button>' : '') + '<button type="button" class="btn quiet" data-act="feed-go" data-v="top">' + t('nw_top') + '</button></div></div>';
  }
  /* Les articles d'une page de la liste, chacun une seule fois. À la Une : le premier du classement est mis en avant (une place, x.rank, vient toujours du
     serveur), et un titre sépare les articles classés de ceux qui restent à départager. */
  function newsItems(d) {
    var top = S.news === 'top', seen = {}, gone = S.news === 'mine' && {};
    if (gone) lessGet().away.forEach(function (x) { gone[x[0]] = 1; });
    return d.items.filter(function (x) {
      if (gone && [x].concat(x.also || []).some(function (y) { return gone[y.id]; })) return false;
      if (seen[x.id] || main.querySelector('#list [data-kind="link"][data-id="' + x.id + '"]') && !d.fresh) return false;
      return (seen[x.id] = true);
    }).map(function (x, i) {
      x.top = top && x.rank === 1;
      x.mark = x.top ? t(S.sec ? 'n_top_sec' : 'n_top', S.sec && t(S.sec)) : x.found ? t('n_found') : '';
      return newsCard(x) + (top && x.rank && x.rank === d.ranked ? '<li class="n-sep" role="presentation"><h2>' + t('n_rest') + '</h2></li>' : '') +
        (S.news === 'mine' && d.fresh && i === 2 ? askRow() : '');
    }).join('');
  }
  /* Au bout d'une vue de la Une : les deux autres */
  function viewsEnd(here) {
    return '<div class="fh-end">' + ['top', 'heat', 'recent'].filter(function (v) { return v !== here; }).map(function (v) { return '<button type="button" data-act="view" data-v="' + v + '">' + t(VIEWS[v]) + '</button>'; }).join('') + '</div>';
  }
  var VIEWS = { top: 'vw_top', heat: 'heat', recent: 'n_recent' };
  function viewsPopup() {
    var here = route === 'heat' ? 'heat' : S.news, days = words(uneDays());
    popup('<h2 id="pop-t">' + t('vw_t') + '</h2><ul class="views">' + Object.keys(VIEWS).map(function (v) {
      return '<li><button type="button" data-act="view" data-v="' + v + '"' + (v === here ? ' aria-current="true"' : '') + '><span><b>' + t(VIEWS[v]) + '</b><small>' + t('vw_' + v + '_s', days) + '</small></span><i aria-hidden="true">' + (v === here ? '✓' : '›') + '</i></button></li>';
    }).join('') + '</ul><div class="pop-go"><button type="button" class="btn quiet" data-act="pop-close">' + t('close') + '</button></div>');
  }
  function viewNews() {
    if (Date.now() - READ.since > 18e5) readAgain();
    return listPage('news', 0).then(function (d) {
      var mine = S.news === 'mine', top = S.news === 'top', first = d.items[0], cats = [['', t('nw_all')]].concat(SECTIONS.map(function (s) { return [s, t(s)]; })), ranked, picked, head;
      lookAgain(d.items); askBriefs(d.items); d.fresh = true;
      if (mine) {
        MINE = { papers: d.papers, sections: d.sections, themes: d.themes, pile: d.pile, zero: d.zero, less: d.less, ask: d.ask };
        if (!READ.at) READ = { at: d.at, since: Date.now(), far: false, sent: READ.sent };
        picked = themeNames(MINE.themes).concat(MINE.themes.length ? [] : mineNames());
        return feedHead(t('fh_mine'), false, '<button type="button" class="fh-b" data-act="nw-mine" aria-haspopup="dialog">' + ico('filter') + '<span>' + t('nw_mine_b') + '</span></button>', picked.length ? esc(picked.join(' · ')) : t('fh_mine_s'), filterButton('nw-sec', t('nw_sec'), S.sec, cats, true)) +
          (MINE.themes.length ? '' : mineStart(d.pile.themes)) + '<ol id="list" class="nlist">' + newsItems(d) + '</ol><div id="nw-after">' + mineAfter(d, 1, d.items.length) + '</div>';
      }
      ranked = top && !!first && first.rank === 1;
      head = feedHead(t(!top ? 'n_recent' : ranked ? 'vw_top' : 'fh_prop'), true, filterButton('nw-sec', t('nw_sec'), S.sec, cats), t(!top ? 'fh_recent_s' : ranked ? 'fh_rank_s' : 'fh_prop_s', words(uneDays())), top ? arrowsButton() : infoButton('recent'));
      return head + (d.items.length ? '<ol id="list" class="nlist">' + newsItems(d) + '</ol>' + moreButton(d, 1) : empty(t(S.sec ? 'nw_none_sec' : 'news_empty'))) + viewsEnd(S.news) +
        (COMM && top ? '<div class="cm-0"><p><b>' + t('cm_t') + '</b> ' + t('cm_sub') + '</p><a class="btn quiet" href="communautes.html#une">' + t('cm_new') + '</a></div>' : '');
    });
  }
  function viewFeed() {
    return listPage('feed', 0).then(function (d) {
      return '<h1 class="sr">' + t('feed') + '</h1>' + lead('feed', '<a class="btn quiet" href="#search">' + t('feed_go') + '</a>') +
        '<div class="opts">' + seg('list', t('sort'), S.feed, [['recent', t('recent')], ['top', t('top')]]) + '</div>' +
        (d.items.length ? '<ol id="list" class="flist">' + d.items.map(post).join('') + '</ol>' + moreButton(d, 1) : empty(t('feed_empty')));
    });
  }
  /* Le blogue : les textes longs. On écrit ici même, le formulaire s'ouvre sous le bouton. */
  function viewBlogs() {
    return listPage('blog', 0).then(function (d) {
      return '<h1 class="sr">' + t('blog') + '</h1>' + lead('blog', '<button type="button" class="btn quiet" data-act="blog-write">' + t(draft() ? 'blog_resume' : 'blog_write') + '</button>') + '<div class="slot" id="write-slot"></div>' +
        '<div class="opts">' + seg('list', t('sort'), S.blog, [['recent', t('recent')], ['top', t('top')]]) + '</div>' +
        (d.items.length ? '<ol id="list" class="flist">' + d.items.map(post).join('') + '</ol>' + moreButton(d, 1) : empty(t('blog_empty')));
    });
  }
  /* La page d'un texte long : le texte entier, puis les commentaires. Supprimé mais commenté, il reste les commentaires. */
  function viewBlog(id) {
    return api('GET', 'blogs/' + id).then(function (d) {
      talk = { kind: 'blog', target: id, section: d.section };
      return '<a class="back" href="#blog" data-act="back">' + t('back') + '</a>' + (d.deleted ? '<h1 class="sr" tabindex="-1">' + t('blog_gone') + '</h1>' + empty(t('blog_gone')) :
        '<article class="lead long" data-kind="blog" data-id="' + d.id + '"><p class="kind">' + mins(d) + '</p><h1 tabindex="-1" dir="auto">' + esc(d.title) + '</h1><div class="op-by">' + avatar(d.author.pseudo, 'sm') + '<div>' + who(d.author, d.at, d.level) + '</div></div>' +
        '<div class="long-txt" dir="auto">' + d.text.split(/\n{2,}/).map(function (p) { return '<p>' + esc(p) + '</p>'; }).join('') + '</div><div class="acts">' + pushBox(d) + dots(d) + '</div></article>') +
        threadHead() + '<div id="thread"' + (d.deleted ? ' class="frozen"' : '') + '></div>' + (d.deleted ? '' : dockForm());
    });
  }
  function moreButton(d, next) { return d.more ? '<button type="button" class="btn quiet more" data-act="more" data-v="' + next + '">' + t('more') + '</button>' : ''; }
  function viewLink(id) {
    return api('GET', 'links/' + id).then(function (d) {
      talk = { kind: 'link', target: id, section: d.section };
      lookAgain([d]); askBriefs([d]);
      return backRow('#news', 'link', d) + articlePage(d) + threadHead() + '<div id="thread"></div>' + dockForm();
    });
  }

  /* ------------------------------------------------------------ écran : profil */
  /* Les réglages. Chacun dans son cadre, avec son titre et un « i » qui dit à quoi il sert.
     Deux sont vrais : « Mes cartes à noter » (les catégories, les personnalités en vie ou disparues et leur pays, puis une à trois règles ;
     server/pile.py) et « Mes journaux » (réunir certains journaux à côté de la une ; server/posts.py). Chaque geste est enregistré tout de suite.
     Le reste de l'écran, sous « Bientôt », est un aperçu (apercu.js). */
  var PILE = null, PAPERS = null, pileBusy = false, pileAgain = false;
  /* Ce qui part au serveur. Un pays qu'on n'a pas choisi (celui de la nationalité) ne part pas : il resterait à la place de la règle de départ. */
  function pileBody() { return { groups: PILE.groups, roles: PILE.roles, order: PILE.order, rules: PILE.rules, life: PILE.life, country: PILE.from === 'choice' ? PILE.country || 'all' : '', interest_order: PILE.interest_order, discovery_pct: PILE.discovery_pct }; }
  function pileSet(change) {          /* un choix, fait depuis la barre, la fenêtre, les réglages ou un classement */
    PILE = Object.assign({}, PILE, change);
    if ('country' in change) { PILE.from = change.country ? 'choice' : 'profile'; PILE.country = change.country === 'all' ? '' : change.country; S.visit = ''; }
    pileSave();
  }
  function setHead(title, key) { return '<div class="set-h"><h2>' + title + '</h2>' + infoButton(key) + '</div>'; }
  function viewSettings() {
    return Promise.all([api('GET', 'pile'), api('GET', 'papers')]).then(function (d) {
      PILE = d[0]; PAPERS = d[1];
      return toMore() + '<h1 class="h" tabindex="-1">' + t('settings') + '</h1><section class="card set" id="pile">' + pileHTML() + '</section><section class="card set" id="papers">' + papersHTML() + '</section>' + (MYIA ? '<section class="card set"><div class="set-h"><h2>' + t('ai') + '</h2></div><p class="mut small">' + t('mi_sub') + '</p><div class="go"><a class="btn quiet" href="#reco/reglages">' + t('mi_go') + '</a></div></section>' : '') + (canInstall() ? '<section class="card set"><div class="set-h"><h2>' + installName() + '</h2></div><p class="mut small">' + t('in_s') + '</p><div class="go"><button type="button" class="btn quiet" data-act="install">' + t('in_go') + '</button></div></section>' : '') + OpidiaPreview.settings(LANG, ME.town && ME.town.name, infoButton, !!MYIA);
    });
  }
  /* Ce que fait chaque ordre des cartes. Ce qu'aucun ne regarde (pl_how) est derrière le « i » du réglage entier. */
  function rulesTip() { return '<div class="tip-d">' + ORDER.map(function (o) { return '<p><b>' + t('pl_' + o) + '</b> ' + t('pl_' + o + '_s') + '</p>'; }).join('') + '</div>'; }
  function pileHTML() {
    function chip(v, label, on) { return '<button type="button" data-act="pile-group" data-v="' + v + '" aria-pressed="' + on + '">' + esc(label) + '</button>'; }
    var order = orderOf(PILE), mixed = PILE.order === 'mix';
    return setHead(t('pl_t'), 'pile') + '<p class="mut small">' + t('pl_sub') + '</p><h3>' + t('th_t') + '</h3>' + thRow() + '<h3>' + t('pl_groups') + '</h3>' + ['people', 'things'].map(function (kind) {
      var mine = groupsIn(PILE, kind), fine = rolesIn(PILE, kind);
      return '<p class="mut small" id="pl-' + kind + '">' + t(kind) + '</p><div class="chips wrap" role="group" aria-labelledby="pl-' + kind + '">' + chip(kind, t('pl_all'), !mine.length) +
        PILE.known[kind].map(function (g) { return chip(g, t(g), mine.indexOf(g) > -1); }).join('') + fine.map(function (r) { return '<button type="button" class="pf-on" data-act="pile-role" data-v="' + r + '" aria-label="' + esc(t('pf_off', t('r-' + r))) + '"><span>' + esc(t('r-' + r)) + '</span>' + ico('x') + '</button>'; }).join('') + '</div>';
    }).join('') + tipTop('pl-who', t('pl_who'), para((PILE.from === 'profile' ? t('land_home') + ' ' : '') + t('pl_who_s'))) + '<div class="set-row">' + seg('pile-life', t('life'), PILE.life, [['', t('life_all')], ['alive', t('life_alive')], ['dead', t('life_dead')]]) +
      picker('pl-land', t('pl_country'), PILE.country || 'all', landList(PILE.countries, PILE.country)) + '</div>' +
      tipTop('pl-rules', t('pl_rules'), rulesTip()) + '<ul class="rules">' + ORDER.map(function (r) {
      var on = mixed ? PILE.rules.indexOf(r) > -1 : r === order;
      return '<li><button type="button" role="switch" aria-checked="' + on + '" data-act="pile-rule" data-v="' + r + '"><i aria-hidden="true"></i><span><b>' + t('pl_' + r) + '</b></span><em>' + (mixed && on && PILE.rules.length > 1 && PILE.shares[r] ? t('pl_share', PILE.shares[r]) : '') + '</em></button></li>';
    }).join('') + '</ul>' + skipHTML() + '<div class="go"><a class="btn" href="#rate">' + t('pl_go') + '</a><span class="mut small" role="status"></span></div>';
  }
  /* Les cartes passées : combien sur cet appareil, les revoir, les effacer. Dans les réglages et dans la fenêtre des filtres. */
  function skipHTML() {
    var n = skipCount();
    return '<h3>' + t('sk_t') + '</h3>' + tip('skip', n ? many('sk_n_one', 'sk_n', n) : t('sk_0'), t('sk_t'), para(t(SKIP_OK ? 'sk_how' : 'skip_visit'))) +
      (n ? '<div class="sk-go"><button type="button" class="btn quiet" data-act="deck-again">' + t('sk_again') + '</button><button type="button" class="btn quiet" data-act="skip-clear">' + t('sk_clear') + '</button></div>' : '');
  }
  function pileDraw(saved) {
    var box = $('pile'), on = box && box.contains(document.activeElement) && document.activeElement, at = on && (on.id ? '#' + on.id : '[data-act="' + on.getAttribute('data-act') + '"][data-v="' + on.getAttribute('data-v') + '"]');
    if (!box) return;
    box.innerHTML = pileHTML();
    if (at && box.querySelector(at)) box.querySelector(at).focus({ preventScroll: true });
    if (saved) box.querySelector('[role=status]').textContent = t('pl_saved');
  }
  function pileSave() {          /* un envoi à la fois : le dernier choix gagne toujours */
    pileDraw();
    if (route === 'rate' && $('deck')) $('deck').classList.add('wait');          /* les cartes d'avant ce choix s'en vont */
    if (pileBusy) { pileAgain = true; return; }
    pileBusy = true; KEPT = null;
    api('PUT', 'pile', pileBody()).then(function (d) {
      pileBusy = false;
      if (pileAgain) { pileAgain = false; pileSave(); return; }
      PILE = d; KEPT = null; pileDraw(true);
      if (route === 'rate') deckLoad();
    }, function (err) {          /* pas enregistré : on relit ce que le serveur a gardé, pour ne pas montrer un réglage qui n'existe pas */
      pileBusy = pileAgain = false; PILE = null;
      if (route === 'settings' || route === 'rate') render(true);
      oops(err);
    });
  }

  /* « Mes centres d'intérêt » : la même fenêtre à l'accueil, dans les filtres, dans les réglages et sur le profil. TH, un brouillon : les thèmes dans l'ordre où on
     les a touchés, la part de découvertes, le pays s'il a changé. Rien n'est coché d'avance. À chaque choix, le serveur dit combien de cartes il reste dans
     chaque thème et donne les trois premières, celles qui viendront (POST pile, server/pile.py, ahead). Rien n'est enregistré avant le bouton. */
  var TH = null, THN = null, thAt = 0, TH_TOP = 9, TH_MOST = 5;
  function thRow() {
    var mine = PILE.interest_order;
    return '<div class="th-row"><p>' + (mine.length ? mine.map(function (k) { return t('th-' + k); }).join(' · ') : '<span class="mut">' + t('th_none') + '</span>') + '</p><button type="button" class="btn quiet" data-act="themes">' + t(mine.length ? 'edit' : 'th_pick') + '</button></div>';
  }
  function thCard() { return '<section class="card set"><h2>' + t('th_t') + '</h2><div id="th-mine">' + thRow() + '</div></section>'; }
  function thOpen(first) {
    return pileGet().then(function () {
      TH = { first: first, order: PILE.interest_order.slice(), pct: PILE.discovery_pct, land: null, all: false, sort: false }; THN = null;
      thDraw(); $('pop').scrollTop = 0; thCount();
    }, oops);
  }
  function thWant() { return Object.assign({ interest_order: TH.order, discovery_pct: TH.order.length ? TH.pct : 0 }, TH.land === null ? {} : { country: TH.land }); }
  function thCount() {
    var mine = ++thAt;
    api('POST', 'pile', Object.assign({ kind: 'both', skip: Object.keys(SKIP).slice(0, SKIP_LOT) }, pileBody(), thWant())).then(function (d) {
      if (mine === thAt && TH && $('th-see')) { THN = d; thDraw(); }
    }, function (err) { if (mine === thAt) oops(err); });
  }
  function thSet(change, focus) {
    Object.assign(TH, change);
    if (TH.press) mineDraw(focus); else { thDraw(focus); if ('order' in change || 'land' in change) thCount(); }
  }
  /* Les pastilles numérotées, puis l'ordre qu'on change : les mêmes gestes pour les cartes à noter et pour la presse (mineDraw) */
  function thChips(list, label) {
    var n = TH.order.length, full = n >= TH_MOST;
    return '<div class="chips wrap thm" role="group" aria-label="' + esc(label) + '">' + list.map(function (k, i) {
      var on = TH.order.indexOf(k);
      return !TH.all && i >= TH_TOP && on < 0 ? '' : '<button type="button" data-act="th-pick" data-v="' + k + '" aria-pressed="' + (on > -1) + '"' + (full && on < 0 ? ' disabled' : '') + '>' + (on > -1 ? '<b>' + (on + 1) + '</b>' : '') + '<span>' + esc(t('th-' + k)) + '</span></button>';
    }).join('') + '</div><div class="th-do"><button type="button" class="lnk" data-act="th-all" aria-expanded="' + TH.all + '">' + t(TH.all ? 'th_less' : 'th_all', list.length) + '</button>' +
      (n > 1 ? '<button type="button" class="lnk" data-act="th-sort" aria-expanded="' + TH.sort + '">' + t(TH.sort ? 'th_sorted' : 'th_sort') + '</button>' : '') + '</div>' +
      (TH.sort && n > 1 ? '<ol class="th-l">' + TH.order.map(function (k, i) {
        function go(by, key, sign, off) { return '<button type="button" data-act="th-move" data-v="' + k + '" data-by="' + by + '" aria-label="' + esc(t(key, t('th-' + k))) + '"' + (off ? ' disabled' : '') + '>' + sign + '</button>'; }
        return '<li><b>' + (i + 1) + '</b><span>' + esc(t('th-' + k)) + (THN ? '<small>' + many('th_n_one', 'th_n', THN.themes[k]) + '</small>' : '') + '</span>' + go(-1, 'th_up', '↑', !i) + go(1, 'th_down', '↓', i === n - 1) + '</li>';
      }).join('') + '</ol>' : '');
  }
  function thShow(html, focus) {          /* redessine la fenêtre sans la faire défiler, et rend le clavier au bouton qu'on vient de toucher */
    var box = $('pop'), y = box.scrollTop, at;
    popup(html, true);
    box.scrollTop = y;
    at = focus && box.querySelector(focus);
    if (at) (at.disabled ? at.parentNode.querySelector('button:not(:disabled)') || at : at).focus({ preventScroll: true });
  }
  function thDraw(focus) {
    var n = TH.order.length, at = document.activeElement, land = TH.land !== null ? TH.land : PILE.from === 'ask' ? '' : PILE.country || 'all',
      lands = landList(PILE.countries, land === 'all' ? '' : land, true), zero = THN ? TH.order.filter(function (k) { return !THN.themes[k]; }) : [], pct = TH.pct / 10;
    if (!focus && at && at.id === 'th-land') focus = '#th-land';
    if (!land) lands.unshift(['', t('land_pick')]);
    thShow('<h2 id="pop-t">' + t(TH.first ? 'th_q' : 'th_t') + '</h2><p class="mut">' + t(n >= TH_MOST ? 'th_full' : 'th_how') + '</p>' + thChips(PILE.themes, t('th_t')) +
      '<h3>' + t('th_more') + '</h3>' + seg('th-pct', t('th_more'), String(TH.pct), [['0', t('th_no')], ['10', t('th_in', 1)], ['20', t('th_in', 2)], ['30', t('th_in', 3)]]) + '<p class="mut small" aria-live="polite">' + t(pct > 1 ? 'th_2' : 'th_' + pct, 10 - pct, pct) + '</p>' +
      '<h3>' + t('th_land') + '</h3><div class="th-land">' + picker('th-land', t('th_land'), land, lands) + '</div><p class="mut small">' + t('th_land_s') + '</p>' +
      '<h3>' + t('th_see') + '</h3><div id="th-see" aria-live="polite">' + (!n ? '<p class="mut small">' + t(PILE.interest_order.length ? 'th_off' : 'th_see_0') + '</p>' :
        !THN ? '' : zero.length === n ? '<p class="small">' + t('th_zero_all') + '</p>' : '<ol class="th-first">' + THN.cards.map(function (x) {
          return '<li>' + (x.image ? '<img src="' + esc(small(x.image)) + '" alt="" referrerpolicy="no-referrer">' : '<i aria-hidden="true">' + esc(Array.from(x.title)[0]) + '</i>') + '<span><b dir="auto">' + esc(x.title) + '</b><small>' + esc(t('th-' + x.theme)) + '</small></span></li>';
        }).join('') + '</ol>' + (zero.length ? '<p class="small">' + t('th_zero', esc(zero.map(function (k) { return t('th-' + k); }).join(', '))) + '</p>' : '')) + '</div>' + (TH.first ? '<div class="wl-list"><label><input type="checkbox" data-act="th-also"' + (TH.also ? ' checked' : '') + '><span>' + t('th_press') + '</span></label></div>' : '') + '<p class="mut small">' + t('th_who') + '</p>' +
      '<div class="pop-go"><button type="button" class="btn" data-act="th-go"' + (n || PILE.interest_order.length ? '' : ' disabled') + '>' + t(TH.first ? 'th_go' : 'save') + '</button><button type="button" class="btn quiet" data-act="pop-close">' + t(TH.first ? 'th_later' : 'cancel') + '</button></div>', focus);
  }

  /* La fenêtre « Filtres » : un brouillon du réglage. À chaque choix, le serveur dit combien de cartes il reste derrière chacun des autres
     (POST pile, server/pile.py, counts). Rien n'est enregistré avant « Appliquer ». */
  var PF = null, PFN = null, PFQ = {}, pfAt = 0, PF_TOP = { land: 5, group: 12, role: 10 };
  function pfCount() {
    var mine = ++pfAt;
    api('POST', 'pile', Object.assign({ kind: S.kind, skip: Object.keys(SKIP).slice(0, SKIP_LOT) }, PF)).then(function (d) {
      if (mine !== pfAt || !PF || !$('pop').open || !$('pf-n')) return;
      PFN = d; PF.roles = PF.roles.filter(function (r) { return (S.kind === 'people') !== !!ROLE_HOME[r] || d.roles_kept.indexOf(r) > -1; });          /* un rôle qui n'est plus dans les catégories choisies s'en va */
      pfDraw();
    }, function (err) { if (mine === pfAt) oops(err); });
  }
  function pfPick(k, v) {
    function flip(list) { return list.indexOf(v) > -1 ? list.filter(function (x) { return x !== v; }) : list.concat([v]); }
    PF = Object.assign({}, PF);
    if (k === 'land') PF.country = v; else if (k === 'life') PF.life = v; else if (k === 'order') orderSet(PF, v); else if (k === 'more') PFQ[v] = Object.assign({}, PFQ[v], { all: true });
    else if (k === 'group') PF.groups = v ? flip(PF.groups) : PF.groups.filter(function (g) { return PILE.known[S.kind].indexOf(g) < 0; });
    else PF.roles = flip(PF.roles);
    pfDraw('[data-k="' + k + '"][data-v="' + v + '"]');
    if (k !== 'order' && k !== 'more') pfCount();
  }
  function pfDraw(focus) {
    var people = S.kind === 'people', n = PFN || {}, y = $('pop').open ? $('pop').scrollTop : 0, order = orderOf(PF), at,
      land = PF.country === 'all' ? '' : PF.country || (PFN ? PFN.country : PILE.from === 'choice' ? '' : PILE.country), mine = groupsIn(Object.assign({}, PF, { known: PILE.known }), S.kind);
    function chip(k, v, label, on, c, far) { return '<button type="button" data-act="pf-pick" data-k="' + k + '" data-v="' + v + '" aria-pressed="' + on + '"' + (far && !on ? ' data-far' : '') + (c === 0 && !on ? ' class="dim"' : '') + '><span>' + esc(label) + '</span>' + (c === undefined ? '' : '<small>' + num(c) + '</small>') + '</button>'; }
    function part(k, title, first, list, picked) {          /* une liste longue montre les plus fournis ; la recherche, ou « + 64 », donne les autres */
      var top = PF_TOP[k], long = list.length > top + 2;
      return '<h3>' + title + '</h3>' + (long ? '<input type="search" class="pf-q" data-pf-q="' + k + '" value="' + esc((PFQ[k] || {}).q || '') + '" placeholder="' + esc(t('pf_find')) + '" aria-label="' + esc(t('pf_find') + ' : ' + title) + '" autocomplete="off">' : '') +
        '<div class="chips wrap" role="group" aria-label="' + esc(title) + '" data-pf="' + k + '">' + first + list.map(function (x, i) { return chip(k, x.id, x.name, picked(x.id), x.n, long && i >= top); }).join('') +
        (long ? '<button type="button" class="pf-more" data-act="pf-pick" data-k="more" data-v="' + k + '">' + t('pf_more', list.length - top) + '</button>' : '') + '</div>';
    }
    function has(list) { return function (v) { return list.indexOf(v) > -1; }; }
    function named(list, prefix) { return list.map(function (x) { return { id: x.id, n: x.n, name: prefix === null ? country(x.id) : t(prefix + x.id) }; }); }
    var lands = named(PFN ? n.countries : PILE.countries, null), groups = PFN ? named(n.groups, '') : PILE.known[S.kind].map(function (g) { return { id: g, name: t(g) }; });
    if (land && !lands.some(function (x) { return x.id === land; })) lands.unshift({ id: land, n: 0, name: country(land) });
    popup('<div class="pf-h"><h2 id="pop-t">' + t('pf_t') + '</h2><button type="button" class="lnk" data-act="pf-reset">' + t('pf_reset') + '</button></div><h3>' + t('th_t') + '</h3>' + thRow() +
      (people ? part('land', t('pl_country'), chip('land', 'all', t('pl_all_countries'), !land, PFN ? n.everywhere : undefined), lands, function (v) { return v === land; }) + (land && !PF.country ? tip('pf-land', t('land_s'), t('pl_country'), para(t('land_home'))) : '') +
        tipTop('pf-who', t('life'), para(t('pl_who_s'))) + '<div class="chips wrap" role="group" aria-label="' + esc(t('life')) + '">' + [['', 'life_all_s'], ['alive', 'life_alive'], ['dead', 'life_dead']].map(function (x) { return chip('life', x[0], t(x[1]), PF.life === x[0], PFN ? n.life[x[0]] : undefined); }).join('') + '</div>' : '') +
      part('group', t('category'), chip('group', '', t('pl_all'), !mine.length), groups, has(PF.groups)) +
      (PFN && n.roles.length ? part('role', t('pf_role'), '', named(n.roles.slice().sort(function (a, b) { return mine.length ? 0 : b.n - a.n; }), 'r-'), has(PF.roles)) : '') +
      tipTop('pf-rules', t('pl_rules'), rulesTip()) + '<div class="chips wrap" role="group" aria-label="' + esc(t('pl_rules')) + '">' + ORDER.concat(order === 'mix' ? ['mix'] : []).map(function (o) { return chip('order', o, t('pl_' + o), o === order); }).join('') + '</div>' +
      skipHTML() + '<div class="pop-go"><p class="fil-now" id="pf-n" aria-live="polite"><b>' + (!PFN ? '…' : n.n ? many('pf_n_one', 'pf_n', n.n) : t('dk_zero')) + '</b></p><button type="button" class="btn" data-act="pf-go">' + t('pf_go') + '</button><button type="button" class="btn quiet" data-act="pop-close">' + t('cancel') + '</button></div>', true);
    $('pop').scrollTop = y;
    ['land', 'group', 'role'].forEach(pfFind);
    at = focus && $('pop').querySelector(focus);
    if (at) at.focus({ preventScroll: true });
  }
  function pfFind(k) {
    var box = $('pop').querySelector('[data-pf="' + k + '"]'), ask = PFQ[k] || {}, q = plain(ask.q || '');
    if (!box) return;
    box.querySelectorAll('button').forEach(function (b) {
      b.hidden = b.classList.contains('pf-more') ? !!(ask.all || q) : q ? plain(b.firstChild.textContent).indexOf(q) < 0 : b.hasAttribute('data-far') && !ask.all;
    });
  }
  function plain(text) { return text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
  /* « Mes journaux » : ceux dont on a partagé des articles, les plus partagés d'abord. On en touche un ou plusieurs : leurs articles ont leur page, à côté de la une. */
  function papersHTML(saved) {
    var mine = PAPERS.mine;
    function chip(v, label, on, n) { return '<button type="button" data-act="paper" data-v="' + esc(v) + '" aria-pressed="' + on + '">' + esc(label) + (n ? ' <small>' + num(n) + '</small>' : '') + '</button>'; }
    return setHead(t('pp_t'), 'papers') +
      (PAPERS.known.length ? '<div class="chips wrap" role="group" aria-label="' + t('pp_t') + '">' + chip('', t('pp_all'), !mine.length) + PAPERS.known.map(function (p) { return chip(p.id, p.id, mine.indexOf(p.id) > -1, p.n); }).join('') + '</div>' : '<p class="small" style="margin-top:10px">' + t('pp_none') + '</p>') +
      '<div class="go"><button type="button" class="btn quiet" data-act="pp-go">' + t('pp_go') + '</button><span class="mut small" role="status">' + (saved ? t('pl_saved') : '') + '</span></div>';
  }
  /* « Ma commune » : la vraie ville de la personne, à partir de son code postal. Le reste de l'écran est un aperçu. */
  function townBox() {
    if (!ME.town) return townForm();
    return '<section class="card town"><h2>' + t('your_town') + '</h2><p><b>' + esc(ME.town.name) + '</b> · ' + esc(ME.town.zip) + '</p><p class="mut small">' + t('town_why') + '</p><div class="go"><button type="button" class="btn quiet" data-act="town-change">' + t('town_change') + '</button><button type="button" class="lnk" data-act="town-clear">' + t('town_clear') + '</button></div></section>';
  }
  function townForm() {
    return '<form class="form card town" data-form="town"><label>' + t('zip') + '<input name="zip" type="text" inputmode="numeric" maxlength="5" autocomplete="postal-code"></label><div class="town-out" role="status"></div><p class="mut small">' + t('town_why') + '</p><p class="err" role="alert"></p><div class="go"><button class="btn" type="submit">' + t('save') + '</button></div></form>';
  }
  function townFind(f) {      /* cinq chiffres tapés : la ville s'affiche, ou une liste s'il y en a plusieurs */
    var z = f.zip.value.replace(/\D/g, ''), out = f.querySelector('.town-out');
    if (z !== f.zip.value) f.zip.value = z;
    if (f.asked === z) return;
    f.asked = z; f.towns = null; out.innerHTML = f.querySelector('.err').textContent = '';
    if (z.length < 5) return;
    out.innerHTML = '<p class="mut small">' + t('town_find') + '</p>';
    api('POST', 'towns', { zip: z }).then(function (d) {
      if (f.asked !== z) return;
      f.towns = d.towns;
      out.innerHTML = !d.towns.length ? '<p class="small">' + t('town_none') + '</p>' : d.towns.length === 1 ? '<p><b>' + esc(d.towns[0].name) + '</b></p>' :
        '<label>' + t('town_pick') + '<select name="code"><option value="">' + t('town_choose') + '</option>' + d.towns.map(function (x) { return '<option value="' + esc(x.code) + '">' + esc(x.name) + '</option>'; }).join('') + '</select></label>';
      if (f.wait && d.towns.length === 1) f.querySelector('[type=submit]').click();      /* « Enregistrer » touché avant la réponse */
      f.wait = false;
    }, function () { if (f.asked === z) { f.asked = ''; f.wait = false; out.innerHTML = '<p class="small">' + t('e_town_down') + '</p>'; } });
  }
  function viewReader() {      /* le profil de qui n'a que sa clé d'accès : rien à montrer, tout à lire */
    return Promise.all([savedTop(), pileGet()]).then(function (got) { return toMore() + '<div class="me"><div class="id">' + avatar(ME.pseudo, 'big') + '<div><h1 tabindex="-1">' + esc(ME.pseudo) + '</h1><p class="mut">' + t('r_mode') + '</p></div></div>' + savedCard(got[0]) +
      '<section class="card" style="margin-top:16px"><h2>' + t('r_title') + '</h2><p>' + t('r_text') + '</p><div class="go"><button type="button" class="btn" data-act="who">' + t('r_go') + '</button></div></section>' + thCard() +
      '<div class="go"><button type="button" class="btn quiet" data-act="rename">' + t('rename') + '</button><button type="button" class="btn quiet" data-act="signout">' + t('signout') + '</button></div><div class="slot" style="margin-top:14px"></div></div>' +
      '<p style="margin-top:34px"><button type="button" class="lnk" data-act="delete">' + t('delete_me') + '</button></p><div id="bye"></div>'; });
  }
  function viewProfile(pseudo) {
    return Promise.all([api('GET', 'people/' + encodeURIComponent(pseudo)), pseudo === ME.pseudo ? pileGet() : null, pseudo === ME.pseudo ? savedTop() : null]).then(function (got) {
      var d = got[0], gave = d.standing.filter(function (s) { return line(s.section).to === d.pseudo; }), best = d.standing.filter(function (s) { return s.level !== 'member'; })[0];
      return (d.me ? toMore() : '<a class="back" href="#feed" data-act="back">' + t('back') + '</a>') + '<div class="me"><div class="id">' + avatar(d.pseudo, 'big') + '<div><div class="pn"><h1 tabindex="-1">' + esc(d.pseudo) + '</h1>' + pioneer(d) + '</div><p class="mut">' + esc(country(d.country)) + ' · ' + t(d.sex) + ' · ' + age(d.age) + '</p>' + (best ? '<p>' + badge(best.level) + ' <small>' + t(best.section) + '</small></p>' : '') + '</div></div>' +
        (d.me ? savedCard(got[2]) + balanceCard() + thCard() : '<div class="go"><button type="button" class="btn' + (gave.length ? ' quiet' : '') + '" data-act="voice" data-v="' + esc(d.pseudo) + '">' + ico('voice') + (gave.length ? t('v_yours') + ' · ' + gave.map(function (s) { return t(s.section); }).join(', ') : t('v_give')) + '</button></div>') +
        '<dl class="nums"><div><dt>' + t('p_ratings') + '</dt><dd>' + num(d.ratings) + '</dd></div><div><dt>' + t('p_avg') + '</dt><dd>' + (d.avg === null ? '–' : sign(d.avg, 1)) + '</dd></div><div><dt>' + t('p_pushed') + '</dt><dd>' + sign(d.pushed) + '</dd></div></dl><p class="mut small">' + t('p_avg_why', d.min_public) + '</p>' +
        (d.me || !d.standing.length ? '' : '<section class="card" style="margin-top:16px"><h2>' + t('p_cats') + '</h2><table class="grp"><tbody>' + d.standing.map(function (s) {
          return '<tr><td>' + t(s.section) + '<small>' + t(s.level) + '</small></td><td>' + many('n_post', 'n_posts', s.posts) + '</td><td>' + num(s.voices) + ' ' + t('voices').toLowerCase() + '</td></tr>';
        }).join('') + '</tbody></table></section>') +
        (d.me && ME.pioneer ? '<ul class="rules pio-set"><li><button type="button" role="switch" aria-checked="' + ME.badge + '" data-act="badge"><i aria-hidden="true"></i><span><b>' + t('fab_badge') + '</b><small>' + t('fab_badge_s', num(ME.pioneer)) + '</small></span><em></em></button></li></ul>' : '') +
        (d.me ? '<div class="go"><button type="button" class="btn quiet" data-act="rename">' + t('rename') + '</button><button type="button" class="btn quiet" data-act="signout">' + t('signout') + '</button></div><div class="slot" style="margin-top:14px"></div>' : '') +
        '</div><h2 class="h">' + t('p_posts') + '</h2>' + (d.items.length ? '<ol class="flist">' + d.items.map(post).join('') + '</ol>' : empty(t('p_none'))) +
        (d.me ? '<p style="margin-top:34px"><button type="button" class="lnk" data-act="delete">' + t('delete_me') + '</button></p><div id="bye"></div>' : '');
    });
  }

  /* ------------------------------------------------------------ d'un écran à l'autre */
  var ICONS = { popularity: 'M3 17l6-6 4 4 8-9M15 6h6v6', news: 'M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7 9h7M7 13h7', search: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.3 15.3L20.5 20.5', opinion: ICO.talk, ai: 'M12 3.5l1.7 4.8 4.8 1.7-4.8 1.7L12 16.5l-1.7-4.8L5.5 10l4.8-1.7zM18.5 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z', more: 'M5 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2zM19 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z', me: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 20c1-4 4-6 8-6s7 2 8 6' };
  ICONS.polls = 'M5 20V11M12 20V4M19 20v-6'; ICONS.town = 'M4 20h16M6 20v-9M10 20v-9M14 20v-9M18 20v-9M3.5 11h17L12 4z'; ICONS.settings = 'M4 7h9M17 7h3M15 5v4M4 17h3M11 17h9M9 15v4'; ICONS.feedback = 'M4 5h16v11H11l-5 4v-4H4zM8.5 10.5h7';
  ICONS.saved = ICO.mark;
  ICONS.install = 'M8 3h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM12 7v7M9 11.2l3 3 3-3M10.5 17.8h3'; ICONS.share = ICO.share; ICONS.plus = 'M7 4h10a3 3 0 0 1 3 3v10a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V7a3 3 0 0 1 3-3zM12 8.3v7.4M8.3 12h7.4'; ICONS.check = 'M5 12.5l4.5 4.5L19 7.5';
  ICONS.comm = 'M9 11.2a3.4 3.4 0 1 0 0-6.8 3.4 3.4 0 0 0 0 6.8zM3 19.5a6 6 0 0 1 12 0M15.5 4.8a3.2 3.2 0 0 1 0 6M17.2 14a5.6 5.6 0 0 1 3.8 5.5';
  ICONS.fabrique = 'M14.5 6.5a4 4 0 0 0-5.2 5.1L4 17l3 3 5.4-5.3a4 4 0 0 0 5.1-5.2L15 12l-3-3z';
  ICONS.language = 'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17zM3.5 12h17M12 3.5c5 5 5 12 0 17M12 3.5c-5 5-5 12 0 17';
  function icon(name) { return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + ICONS[name] + '"/></svg>'; }
  var BAR = ['news', 'popularity', 'search', 'opinion', 'ai'];          /* Infos d'abord, sur la Une : c'est aussi l'écran sur lequel on arrive */
  var HOME = { popularity: 'rate', news: 'news', search: 'search', opinion: 'feed', ai: 'reco' };      /* l'écran où mène chaque onglet : le dernier qu'on y a ouvert */
  function tabs() {
    var parts = route.split('/'), name = parts[0], mine = parts[1] && ME && decodeURIComponent(parts[1]) === ME.pseudo;
    var on = { rate: 'popularity', rank: 'popularity', hot: 'popularity', topic: 'popularity', news: 'news', heat: 'news', link: 'news', search: 'search', feed: 'opinion', blog: 'opinion', reco: 'ai', more: 'more', saved: 'more', polls: 'more', town: 'more', settings: 'more', feedback: 'more', fabrique: 'more', me: 'more', u: mine ? 'more' : 'opinion' }[name];
    if (/^(rate|rank|hot|feed)$/.test(name) || route === 'blog') HOME[on] = name;
    $('tabs').setAttribute('aria-label', 'Opidia');
    $('tabs').innerHTML = BAR.map(function (n) {
      return '<a href="#' + HOME[n] + '" data-act="tab-go"' + (n === on ? ' aria-current="page"' : '') + '>' + icon(n) + t(n === 'news' ? 'infos' : n) + '</a>';
    }).join('');
    subnav(/^(rate|rank|hot)$/.test(name) ? POP : name === 'feed' || route === 'blog' ? OPINION : route === 'news' || route === 'heat' ? FRONT : null);
    if (on === 'more') $('bal').setAttribute('aria-current', 'page'); else $('bal').removeAttribute('aria-current');
    document.querySelectorAll('[data-s]').forEach(function (el) { el.textContent = t(el.getAttribute('data-s')); });
  }
  /* « Autre » : ce qui n'a pas d'onglet en bas. Une ligne par écran, et la langue. */
  function toMore() { return '<a class="back" href="#more" data-act="back">' + t('back') + '</a>'; }
  /* « Un jour sur Opidia », au bas de « Autre » : deux idées annoncées sans date. On ne voit que leurs
     noms ; un clic ouvre l'explication, un dessin au trait et quelques phrases.
     Rien n'est construit : ce n'est pas un aperçu. Les mêmes dessins et les mêmes mots sont dans le simulateur du site
     (web/index.html, viewOther). FACE : un profil qui regarde à droite, l'œil fermé. */
  var FACE = '<path d="M28 9C24.5 17 25.5 25 29 30.5C31.5 35 36 39.5 38.5 44C39.5 46.2 37 47.2 34.2 47.2C34.6 49 36.8 49.8 36.6 51.2C36.4 52.4 34.6 52.4 33.6 52.8C35.4 53.4 36.6 54.6 35.8 56.4C35.2 57.6 33.8 58 34.2 60.2C34.8 64.6 32.6 67.4 28 68C24 68.5 20.8 66.6 19 63.5"/><path d="M23.4 34.2q2.3 1.6 4.6 0"/><path d="M21.4 66.2C22.6 70.5 21.8 74.5 19.5 78"/>';
  var ART = {
    debate: '<g transform="translate(-9 0)">' + FACE + '</g><g transform="translate(129 0) scale(-1 1)">' + FACE + '</g><path d="M40 42q3.5-5.5 7 0t7 0 7 0 7 0"/><circle cx="72.5" cy="42" r="1.15"/><circle cx="55" cy="51" r="1"/><circle cx="60" cy="51" r="1"/><circle cx="65" cy="51" r="1"/><path d="M80 60q-3.5-5.5-7 0t-7 0-7 0-7 0"/><circle cx="47.5" cy="60" r="1.15"/>',      /* face à face : l'un parle jusqu'au point, un silence, puis l'autre répond */
    affinity: '<g transform="translate(-9 0)" opacity=".32">' + FACE + '</g><g transform="translate(13 0)" opacity=".62">' + FACE + '</g><g transform="translate(35 0)">' + FACE + '</g><path d="M81 51q3.5-5.5 7 0t7 0 7 0 7 0"/><circle cx="113.5" cy="51" r="1.15"/>'      /* trois profils qui regardent dans la même direction, et une seule phrase */
  };
  function soon() {
    return '<section class="m-soon" aria-labelledby="m-soon"><h2 id="m-soon">' + t('soon') + '</h2>' + ['debate', 'affinity'].map(function (k) {
      return '<details><summary>' + t('soon_' + k) + '</summary><div><svg class="m-art" viewBox="0 0 120 80" aria-hidden="true">' + ART[k] + '</svg><p>' + t('soon_' + k + '_t') + '</p></div></details>';
    }).join('') + '</section>';
  }
  /* Ajouter Opidia à l'écran d'accueil : la même page, avec son icône et sa propre fenêtre (installer.json). Android et Chrome donnent leur fenêtre d'installation
     (INSTALL) ; ailleurs, le navigateur ne laisse personne le faire à la place du lecteur, et l'app montre les gestes. Une fois installée (ALONE), elle n'en parle plus.
     Sur iPhone, l'app installée ne partage pas la connexion de Safari : il faut se connecter une fois. */
  var INSTALL = null, ALONE = navigator.standalone === true || matchMedia('(display-mode:standalone)').matches;
  window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); INSTALL = e; if (ME && route === 'more' && !$('pop').open) render(true); });
  window.addEventListener('appinstalled', function () { INSTALL = null; toast(t('in_ok')); });
  function device() {
    var ua = navigator.userAgent, apple = /iPhone|iPad|iPod/.test(ua);
    if (/LinkedInApp|FBAN|FBAV|FB_IAB|Instagram|BytedanceWebview|Snapchat|; wv\)/.test(ua) || (apple && !/Safari\//.test(ua))) return 'in';
    if (apple || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)) return 'ios';
    return /Android/.test(ua) ? 'android' : /Macintosh/.test(ua) && /Version\/[\d.]+ Safari\//.test(ua) ? 'mac' : 'pc';
  }
  function canInstall() { return !ALONE && (!!INSTALL || device() !== 'pc'); }
  function installName() { return t(/^(mac|pc)$/.test(device()) ? 'in_t_pc' : 'in_t'); }
  function installHow(next) {          /* next : l'étape de l'accueil où reprendre ensuite */
    var kind = device();
    function step(pic, key) { return '<li><i aria-hidden="true">' + icon(pic) + '</i><span><b>' + t(key) + '</b>' + (STR[key + '_s'] ? '<small>' + t(key + '_s') + '</small>' : '') + '</span></li>'; }
    var how = { ios: [['share', 'in_i1'], ['plus', 'in_i2'], ['check', 'in_i3']], android: [['more', 'in_a1'], ['install', 'in_a2'], ['check', 'in_a3']], mac: [['more', 'in_m1'], ['plus', 'in_m2']] }[kind];
    note(installName(), (how ? '<ol class="in-l">' + how.map(function (s) { return step(s[0], s[1]); }).join('') + '</ol>' + (kind === 'ios' ? '<p class="mut small">' + t('in_i_k') + '</p>' : '') : '<p>' + t('in_x') + '</p>') +
      '<div class="pop-go">' + (how ? '' : '<button type="button" class="btn' + (next ? ' quiet' : '') + '" data-act="install-copy">' + t('in_copy') + '</button>') +
      (next ? '<button type="button" class="btn" data-act="welcome" data-v="' + next + '">' + t('wl_next') + '</button>' : how ? '<button type="button" class="btn" data-act="pop-close">' + t('ok') + '</button>' : '') + '</div>');
  }
  /* Installée, l'app n'a pas de bouton pour recharger : après une heure en arrière-plan, elle repart à neuf, sauf fenêtre ouverte ou texte commencé. */
  if (ALONE) (function () {
    var left = 0;
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) { left = Date.now(); return; }
      if (left && Date.now() - left > 36e5 && !$('pop').open && route.split('/')[0] !== 'reco' && ![].some.call(main.querySelectorAll('textarea'), function (x) { return x.value; })) location.reload();
    });
  })();
  function viewMore() {
    function go(name, title, text) { return '<li><a href="#' + name + '">' + (name === 'me' ? avatar(ME.pseudo, 'sm') : icon(name)) + '<span><b>' + esc(title) + '</b><small>' + esc(text) + '</small></span><i aria-hidden="true">›</i></a></li>'; }
    return Promise.resolve('<h1 class="sr">' + t('other') + '</h1><ul class="m-list">' + go('me', t('me'), ME.pseudo + (ME.complete && BAL ? ' · ' + t('b_chip', num(BAL.comments)) : '')) + (canInstall() ? '<li><button type="button" class="m-go" data-act="install">' + icon('install') + '<span><b>' + installName() + '</b><small>' + t('in_s') + '</small></span><i aria-hidden="true">›</i></button></li>' : '') + go('fabrique', t('fab'), FAB && ME.workshop ? many('m_fab_one', 'm_fab_n', FAB) : t('m_fab')) + (COMM ? '<li><a href="communautes.html">' + icon('comm') + '<span><b>' + t('comm') + '</b><small>' + t('m_comm') + '</small></span><i aria-hidden="true">›</i></a></li>' : '') + go('saved', t('kp_t'), Object.keys(SAVED).length ? many('m_saved_one', 'm_saved_n', Object.keys(SAVED).length) : t('m_saved')) + go('polls', t('polls'), t('m_polls')) + go('town', t('town'), ME.town ? ME.town.name : t('m_town')) + go('settings', t('settings'), t('m_settings')) + go('feedback', t('fb'), t('m_feedback')) +
      '<li class="m-lang">' + icon('language') + '<b id="m-lang">' + t('language') + '</b><div class="lang" role="group" aria-labelledby="m-lang">' + [['fr', 'Français'], ['en', 'English']].map(function (l) { return '<button type="button" data-lang="' + l[0] + '" lang="' + l[0] + '" aria-pressed="' + (l[0] === LANG) + '">' + l[1] + '</button>'; }).join('') + '</div></li></ul>' + soon());
  }
  /* « Votre avis sur Opidia » : un mot à l'équipe, gardé sans le compte (server/admin.py). */
  function viewFeedback() {
    return Promise.resolve(toMore() + '<h1 class="h">' + t('fb') + '</h1><p class="fb-t">' + t('fb_t', '<a href="manifeste.html">' + t('fb_man') + '</a>') + '</p><form class="form card" data-form="feedback"><fieldset class="fb-k"><legend>' + t('fb_kind') + '</legend>' +
      ['idea', 'problem', 'other'].map(function (k) { return '<label><input type="radio" name="kind" value="' + k + '"><span>' + t('fb_' + k) + '</span></label>'; }).join('') + '</fieldset>' +
      '<label>' + t('fb_text') + '<textarea name="body" rows="5" required maxlength="2000" placeholder="' + t('fb_ph') + '"></textarea></label><p class="mut small">' + t('fb_who') + '</p><p class="err" role="alert"></p><div class="go"><button class="btn" type="submit">' + t('fb_send') + '</button></div></form>');
  }
  /* « La Fabrique d'Opidia » (server/fabrique.py) : quatre espaces sur un même écran. Dans le débat, cinq axes ; dans un axe, des questions
     et des discussions ; sous une question, des propositions que tout le monde note. La mieux jugée passe devant.
     Les pionniers proposent et discutent ; l'équipe répond et dit pourquoi, depuis sa page de suivi (admin.html). */
  var ROOMS = ['debate', 'lab', 'decisions', 'log'], ROOM = 'debate', FABX = {};
  /* Un axe : son dessin, et les piliers d'Opidia qu'il couvre (leur numéro, leur page sur le site). À eux cinq, ils couvrent les sept. */
  var THEMES = {
    experience: ['M8 3h8a1.5 1.5 0 0 1 1.5 1.5v15A1.5 1.5 0 0 1 16 21H8a1.5 1.5 0 0 1-1.5-1.5v-15A1.5 1.5 0 0 1 8 3zM10.8 18h2.4', []],
    count: ['M6 5.5v13M10 5.5v13M14 5.5v13M18 5.5v13M3.5 15.5l17-7', [[1, 'wikipedia'], [2, 'structured-data']]],
    debate: ['M3.5 5h11v8.2H8.2l-2.7 2.5v-2.5h-2zM17.5 9h3v8.2H19v2.5l-3-2.5h-5', [[3, 'no-bots'], [4, 'anonymous']]], ai: [ICONS.ai, [[5, 'custom-feed'], [6, 'personal-ai']]],
    independence: ['M6.5 21V4M6.5 5H18l-3 3.7 3 3.8H6.5', [[7, 'open-source']]]
  };
  function pillars(k) { return THEMES[k][1].length ? '<p class="mut small">' + t('fab_pillar') + ' ' + THEMES[k][1].map(function (x) { return '<a href="index.html#' + x[1] + '">' + t('pl_' + x[0]) + '</a>'; }).join(', ') + '</p>' : ''; }
  function tidy(text) {          /* ni « ? » seul à la ligne, ni « voulez-vous » coupé en deux */
    return esc(text).replace(/ ([?!:;»])/g, '\u00a0$1').replace(/« /g, '«\u00a0').replace(/[^\s;]+-(?:vous|nous|on|il|elle|même)(?=[\s\u00a0,.?]|$)/g, '<span class="nb">$&</span>');
  }
  function theme(k) { return '<svg class="th" viewBox="0 0 24 24" aria-hidden="true"><path d="' + THEMES[k][0] + '"/></svg>'; }
  function themeTag(k) { return '<p class="fab-th">' + theme(k) + '<span>' + t('th_' + k) + '</span></p>'; }
  function dayOf(date) { return new Date(date).toLocaleDateString(LANG === 'fr' ? 'fr' : 'en-GB', { day: 'numeric', month: 'long' }); }
  function viewFab() {
    return api('GET', 'fabrique').then(function (d) {
      ME.workshop = true; ME.turn = null; FAB = 0; if (BAL) setBalance(BAL);
      return toMore() + '<h1 class="h fab-h">' + t('fab') + '</h1><p class="mut">' + t('fab_sub') + '</p>' +
        '<div class="chips fab-n" role="group" aria-label="' + t('fab') + '">' + ROOMS.map(function (k) { return '<button type="button" data-act="fab-room" data-v="' + k + '" aria-pressed="' + (k === ROOM) + '">' + t('fab_' + k) + '</button>'; }).join('') + '</div>' +
        ROOMS.map(function (k) { return '<section class="fab" id="fab-' + k + '"' + (k === ROOM ? '' : ' hidden') + '>' + FABS[k](d) + '</section>'; }).join('');
    });
  }
  function fabCount(q, ideas) {
    if (ideas) { var left = ideas.filter(function (x) { return x.state === 'open' && !x.rated; }).length; return left ? many('fab_go_one', 'fab_go_n', left) : many('fab_see_one', 'fab_see_n', ideas.length); }
    return (q.ideas ? many('fab_p_one', 'fab_p_n', q.ideas) : t('fab_p_none')) + (q.notes ? ' · ' + many('n_rating', 'n_ratings', q.notes) : '');
  }
  /* La place de la personne : jusqu'à quand elle la garde, ou comment en avoir une */
  function fabPlace(d) {
    var safe = new Date(d.until) > new Date(), left = !ME.complete && d.left && many('fab_left_one', 'fab_left_n', d.left);
    return '<div class="fab-pl">' + (ME.pioneer ? tip('fab', safe ? t('fab_keep_s', dayOf(d.until)) : '<b>' + t('fab_over') + '</b>', t('fab_pio'), para(t('fab_me', num(d.places)) + ' ' + (safe ? t('fab_keep', dayOf(d.until)) : ''))) :
      tip('fab', left || (d.lost ? t('fab_lost_s') : t('fab_not_s', num(d.places))), t('fab_pio'), para(t('fab_not', num(d.places))) + (left ? '' : para(t(d.lost ? 'fab_lost' : 'fab_next'))))) + '</div>';
  }
  /* À la place d'un formulaire réservé aux pionniers */
  function fabNot(n) { return '<div class="fab-put">' + tip('fab', t('fab_not_s', num(n)), t('fab_pio'), para(t('fab_not', num(n)))) + '</div>'; }
  function fabRules(d) {
    return '<details class="fab-rules"><summary>' + t('fab_rules') + '</summary><dl>' + [1, 2, 3, 4, 5, 6, 7].map(function (n) { return '<div><dt>' + t('fab_r' + n) + '</dt><dd>' + t('fab_a' + n, num(n === 1 ? d.places : d.min)) + (n === 1 ? ' ' + t('fab_a8') : '') + '</dd></div>'; }).join('') + '</dl></details>';
  }
  function fabTitle(x) { return tidy(x.text) || t(x.kind === 'talk' ? 'fab_t_gone' : 'fab_gone'); }
  /* Une question ou une discussion, dans un axe */
  function fabEntry(q) {
    var talk = q.kind === 'talk';
    return '<a class="fab-li" href="#fabrique/' + q.id + '">' + (talk ? ico('talk') : '') + '<span><span dir="auto">' + fabTitle(q) + '</span><small>' + (talk ? fabWords(q.words) + (q.ideas ? ' · ' + many('fab_p_one', 'fab_p_n', q.ideas) : '') + ' · ' + ago(q.last) : (q.source ? t('fab_from') + ' · ' : '') + fabCount(q)) + (q.todo ? ' · <b>' + t('fab_todo_n', num(q.todo)) + '</b>' : '') + '</small></span></a>';
  }
  /* Le formulaire d'une nouvelle discussion ; sans axe donné, la personne le choisit */
  function fabOpen(k, open) {
    return '<details class="fab-rules"' + (open ? ' open' : '') + '><summary>' + t('fab_open') + '</summary><p class="mut small">' + t('fab_open_s') + '</p><form class="form card" data-form="fab-open">' +
      (k ? '<input type="hidden" name="theme" value="' + k + '">' : '<label>' + t('fab_theme') + '<select name="theme" required><option value="">' + t('town_choose') + '</option>' + Object.keys(THEMES).map(function (x) { return '<option value="' + x + '">' + t('th_' + x) + '</option>'; }).join('') + '</select></label>') +
      '<label>' + t('fab_ot') + '<input name="title" required maxlength="150" autocomplete="off"' + (k && k !== 'ai' ? '' : ' placeholder="' + esc(t('fab_ot_ph')) + '"') + '></label><label>' + t('fab_ob') + '<textarea name="body" rows="4" required maxlength="1000"></textarea></label><p class="err" role="alert"></p><div class="go"><button class="btn" type="submit">' + t('fab_open_go') + '</button></div></form></details>';
  }
  /* Un axe entier : les questions de l'équipe, puis les discussions ouvertes par les pionniers */
  function viewFabTheme(k) {
    return api('GET', 'fabrique').then(function (d) {
      var x = d.themes.filter(function (x) { return x.id === k; })[0];
      return '<a class="back" href="#fabrique" data-act="back">' + t('back') + '</a><div class="fab-hd">' + theme(k) + '<h1 class="h" tabindex="-1">' + t('th_' + k) + '</h1></div>' + pillars(k) +
        (x.questions.length ? '<h2 class="h">' + t('fab_qs') + '</h2><div class="fab-lis">' + x.questions.map(fabEntry).join('') + '</div>' : '') + '<h2 class="h">' + t('fab_ts') + '</h2>' + (x.talks.length ? '<div class="fab-lis">' + x.talks.map(fabEntry).join('') + '</div>' : empty(t(ME.pioneer ? 'fab_ts_first' : 'fab_ts_none'))) +
        (ME.pioneer ? fabOpen(k, !x.talks.length) : fabNot(d.places));
    });
  }
  var FABS = {
    debate: function (d) {          /* l'introduction, la question de la semaine, la place de la personne, puis les cinq axes */
      var all = [].concat.apply([], d.themes.map(function (x) { return x.questions; })), q = d.front && all.filter(function (x) { return x.id === d.front.id; })[0];
      return '<div class="fab-in0"><p>' + t('fab_in1') + '</p><p>' + t('fab_in2') + '</p><p>' + t('fab_in3') + '</p></div>' + (q ? '<section class="fab-w" aria-labelledby="fab-w"><p class="fab-wh"><b>' + t('fab_week') + '</b> · ' + t('fab_until', dayOf(d.front.until)) + '</p>' + themeTag(q.theme) + '<h2 id="fab-w" dir="auto">' + tidy(q.text) + '</h2><p class="fab-wn">' + fabCount(q) + (q.top ? '<br>' + t('fab_top') + ' <b dir="auto">' + tidy(q.top) + '</b>' : '') + '</p>' +
        '<div class="go"><a class="btn" href="#fabrique/' + q.id + '">' + (q.todo ? many('fab_go_one', 'fab_go_n', q.todo) : t(ME.pioneer ? 'fab_go_put' : 'fab_go_see')) + '</a></div></section>' : '') +
        fabPlace(d) + '<h2 class="h">' + t('fab_themes') + '</h2>' + (ME.pioneer ? fabOpen() : '') + '<ul class="fab-ts">' + d.themes.map(function (x) {
          return '<li>' + theme(x.id) + '<div><h3><a href="#fabrique/' + x.id + '">' + t('th_' + x.id) + '<i aria-hidden="true">›</i></a></h3>' + x.questions.slice(0, 2).concat(x.talks.slice(0, 2)).map(fabEntry).join('') +
            (x.questions.length > 2 || x.talks.length > 2 ? '<a class="fab-li fab-all" href="#fabrique/' + x.id + '">' + t('fab_all_q', many('fab_q_one', 'fab_q_n', x.questions.length) + (x.talks.length ? ', ' + many('fab_t_one', 'fab_t_n', x.talks.length) : '')) + '</a>' : '') + '</div></li>';
        }).join('') + '</ul>' + fabRules(d);
    },
    lab: function (d) {
      var fresh = d.decisions.filter(function (x) { return x.state === 'done'; }), ai = d.themes.filter(function (x) { return x.id === 'ai'; })[0].questions[0];
      return '<p class="mut small">' + t('fab_lab_s') + '</p>' + (fresh.length ? '<h2 class="h">' + t('fab_lab_new') + '</h2><ul class="fab-l">' + fresh.map(fabRow).join('') + '</ul>' : '') +
        '<div class="card fab-c">' + '<p><b>' + t(MYIA ? 'fab_lab_3' : 'fab_lab_1') + '</b></p>' + '<p>' + t(MYIA ? 'fab_lab_4' : 'fab_lab_2') + '</p><div class="go"><a class="btn' + (MYIA ? '' : ' quiet') + '" href="#reco">' + t(MYIA ? 'fab_lab_try' : 'fab_lab_go') + '</a>' + (ai ? '<a class="btn quiet" href="#fabrique/' + ai.id + '">' + t('fab_lab_q') + '</a>' : '') + '</div></div>';
    },
    decisions: function (d) {
      return '<p class="mut small">' + t('fab_decisions_s') + '</p>' + (d.follows.n ? '<p class="fab-f"><b>' + t('fab_follow_1', num(d.follows.yes), num(d.follows.n)) + '</b><span class="fab-fb" aria-hidden="true">' + Array(d.follows.n).fill(0).slice(0, 40).map(function (x, i) { return '<i' + (i < d.follows.yes ? ' class="yes"' : '') + '></i>'; }).join('') + '</span></p>' : '') +
        (d.waiting.length ? '<h2 class="h">' + t('fab_waiting') + '</h2><ul class="fab-l">' + d.waiting.map(fabRow).join('') + '</ul>' : '') +
        (d.decisions.length ? '<h2 class="h">' + t('fab_answers') + '</h2><ul class="fab-l">' + d.decisions.map(fabRow).join('') + '</ul>' : empty(t('fab_d_none')));
    },
    log: function (d) { return '<p class="mut small">' + t('fab_log_s') + '</p>' + (d.log.length ? '<ol class="fab-log">' + d.log.map(function (x) { return '<li><small>' + ago(x.at) + '</small><p dir="auto">' + esc(x.text) + '</p></li>'; }).join('') + '</ol>' : empty(t('fab_l_none'))); }
  };
  function fabWords(n) { return n ? many('fab_a_one', 'fab_a_n', n) : t('fab_a_none'); }
  function fabState(x) { return x.state !== 'open' && x.state !== 'gone' ? '<i class="st" data-st="' + x.state + '">' + t('fab_' + x.state) + '</i>' : ''; }
  function fabMeta(d) { return '<p class="mut small fab-by"><span>' + fabBy(d) + ' · ' + ago(d.at) + '</span>' + fabDots(d) + '</p>'; }
  function fabBy(x) { return x.team ? '<b>' + t('fab_team') + '</b>' : person(x.author); }
  function fabText(x) { return tidy(x.text) || t('fab_gone'); }
  /* Une proposition dans une liste. `n` : sa place dans le classement de sa question ; sinon, la ligne rappelle la question. */
  function fabRow(x, n, list) {
    var ranked = list === true;
    return '<li>' + (ranked ? '<span class="fab-no">' + num(n + 1) + '</span>' : '') + '<a href="#fabrique/' + x.id + '"><span>' + (ranked ? '' : '<small class="fab-q" dir="auto">' + tidy(x.question) + '</small>') + '<b dir="auto">' + fabText(x) + '</b>' + (x.why && !ranked ? '<span class="fab-why" dir="auto">' + esc(x.why) + '</span>' : '') +
      '<small>' + fabState(x) + (x.state === 'gone' ? '' : opinionChip(x)) + (x.open ? '<span>' + many('n_rating', 'n_ratings', x.n) + '</span>' : '') + (x.words ? '<span>' + fabWords(x.words) + '</span>' : '') + '</small></span><i aria-hidden="true">›</i></a></li>';
  }
  function fabForm(of, k, after, text) {          /* k : fab_put (une proposition) ou fab_word (un message) */
    var idea = k === 'fab_put';
    return '<form class="form card" data-form="fab" data-of="' + of + '" data-after="' + (after || '') + '" data-k="' + k + '"><label>' + t(k) + '<textarea name="body" rows="' + (idea ? 2 : 3) + '" required maxlength="' + (idea ? 300 : 1000) + '"' + (idea ? ' placeholder="' + esc(t('fab_put_ph')) + '"' : '') + '>' + esc(text || '') + '</textarea></label><p class="err" role="alert"></p><div class="go"><button class="btn" type="submit">' + t(k + '_go') + '</button></div></form>';
  }
  /* Les trois points, comme sur un commentaire : supprimer ce qui est à soi, signaler ce qu'un autre a écrit */
  function fabDots(x) {
    var one = x.mine ? fabDel(x) : x.team || !x.author.pseudo ? '' : '<button type="button" data-act="fab-report" data-v="' + x.id + '">' + t('report') + '</button>';
    return one && '<span class="dots"><button type="button" class="pill" data-act="dots" aria-expanded="false" aria-label="' + t('options') + '">' + ico('dots') + '</button><span class="menu" hidden>' + one + '</span></span>';
  }
  function fabDel(x) {
    return x.kind !== 'idea' || x.state === 'open' ? '<button type="button" data-act="fab-del" data-v="' + x.id + '" data-k="' + x.kind + '" data-of="' + (x.of || x.theme) + '">' + t('del') + '</button>' : '';
  }
  function fabBar(x) { return x.open ? '<span class="mini">' + x.dist.map(function (n, k) { return n ? '<u data-lv="' + k + '" style="flex:' + n + '" title="' + t('lv' + k) + ' : ' + num(n) + '"></u>' : ''; }).join('') + '</span>' : ''; }
  function fabGot(x) { return '<p class="fab-r">' + opinionChip(x) + ' <span>' + many('n_rating', 'n_ratings', x.n) + (x.rank ? ' · ' + t('fab_no', num(x.rank), num(x.ranked)) : '') + '</span></p>' + fabBar(x); }
  /* Une proposition à noter sur la page de la question : ses cinq notes, puis l'avis collectif à la place. */
  function fabCard(x) {
    FABX[x.id] = x;
    return '<li class="fab-card" data-id="' + x.id + '"><a href="#fabrique/' + x.id + '" dir="auto">' + fabText(x) + '</a><p class="mut small">' + fabBy(x) + ' · ' + fabWords(x.words) + '</p>' +
      (x.rated ? fabGot(x) + '<p class="fab-ch"><button type="button" class="lnk" data-act="fab-again" data-v="' + x.id + '">' + t('fab_change') + '</button></p>' : rateButtons('fab-rate')) + '</li>';
  }
  function viewFabItem(id) {
    return api('GET', 'fabrique/' + id).then(function (d) { FABX = {}; return d.kind === 'idea' ? fabIdea(d) : d.kind === 'talk' ? fabTalk(d) : fabQuestion(d); });
  }
  function fabThread(d) {
    return d.thread.length ? '<ol class="fab-talk">' + d.thread.map(function (x) {
      return '<li class="post">' + avatar(x.team ? 'O' : x.author.pseudo, 'sm') + '<div class="body"><p class="who">' + fabBy(x) + '<span>· ' + ago(x.at) + '</span>' + fabDots(x) + '</p><p class="txt" dir="auto">' + esc(x.text) + '</p></div></li>';
    }).join('') + '</ol>' : '<p class="mut small">' + t('fab_first') + '</p>';
  }
  function fabTalk(d) {          /* on parle d'abord ; une idée mûre devient une proposition, en bas */
    return '<a class="back" href="#fabrique/' + d.theme + '" data-act="back">' + t('back') + '</a>' + themeTag(d.theme) + '<h1 class="h fab-t" tabindex="-1" dir="auto">' + fabTitle(d) + '</h1>' + fabMeta(d) + (d.ideas.length ? '<p class="fab-jump"><button type="button" class="btn quiet" data-act="fab-see">' + fabCount(d, d.ideas) + '</button></p>' : '') + '<div class="fab-put">' + fabThread(d) + '</div>' +
      (ME.pioneer ? fabForm(d.id, 'fab_word') : '') + '<div class="fab-in"><h2 class="h" id="fab-ripe">' + t('fab_ripe') + '</h2>' + (d.ideas.length ? '' : '<p class="mut small">' + t(ME.pioneer ? 'fab_ripe_s' : 'fab_i_none') + '</p>') + fabIdeas(d) + '</div>' +
      (ME.pioneer ? '<details class="fab-rules"><summary>' + t('fab_put_n') + '</summary>' + fabForm(d.id, 'fab_put') + '</details>' : fabNot(100));
  }
  /* Une question du manifeste : le passage où elle est posée, et ce que la charte en dit. Les deux textes n'existent qu'en français. */
  function fabFrom(d) {
    var fr = LANG === 'en' ? ' <small>' + t('fab_fr') + '</small>' : '';
    return d.source ? '<div class="fab-src"><p class="mut small">' + t('fab_from_s') + ' <a href="manifeste.html#a-vous-de-juger" hreflang="fr">' + t('fab_from_go') + '</a>' + fr + '</p>' +
      (d.more ? '<p class="mut small">' + t('fab_ch') + '</p><blockquote dir="auto">' + tidy(d.more) + '</blockquote><p class="mut small"><a href="charte.html#debattre" hreflang="fr">' + t('fab_ch_go') + '</a>' + fr + '</p>' : '') + '</div>' : '';
  }
  function fabQuestion(d) {
    return '<a class="back" href="#fabrique" data-act="back">' + t('back') + '</a>' + themeTag(d.theme) + '<h1 class="h fab-t" tabindex="-1" dir="auto">' + tidy(d.text) + '</h1>' + fabFrom(d) +
      '<p class="mut small">' + t(d.binding ? 'fab_bound' : 'fab_free') + '</p>' + fabIdeas(d) +
      (d.ideas.length ? '' : empty(t(ME.pioneer ? 'fab_i_first' : 'fab_i_none'))) + (ME.pioneer ? '<div class="fab-put">' + fabForm(d.id, 'fab_put') + '</div>' : fabNot(100));
  }
  /* Les propositions : celles que la personne n'a pas notées, puis le classement, puis celles qui attendent des notes */
  function fabIdeas(d) {
    var todo = d.ideas.filter(function (x) { return x.state === 'open' && !x.rated; }).sort(function (a, b) { return a.n - b.n; }), ranked = d.ideas.filter(function (x) { return x.open; }), rest = d.ideas.filter(function (x) { return !x.open && todo.indexOf(x) < 0; });
    return (todo.length ? '<h2 class="h">' + t('fab_todo') + ' <small>' + num(todo.length) + '</small></h2><ul class="fab-cards">' + todo.map(fabCard).join('') + '</ul>' : '') +
      (ranked.length ? '<h2 class="h">' + t('fab_rank') + '</h2><p class="mut small">' + t('fab_rank_s') + ' ' + t('fab_rank_no', num(d.min)) + '</p><ol class="fab-l fab-rk">' + ranked.map(function (x, i) { return fabRow(x, i, true); }).join('') + '</ol>' : '') +
      (rest.length ? '<h2 class="h">' + t('fab_more') + '</h2><ul class="fab-l">' + rest.map(function (x) { x.question = ''; return fabRow(x); }).join('') + '</ul>' : '');
  }
  function fabSteps(d) {          /* proposée, notée, réponse, en place, vérifiée. Écartée : le chemin s'arrête à la réponse. */
    var on = [true, d.open, d.state !== 'open', d.state === 'done', !!(d.check && d.check.good)], n = d.state === 'dropped' ? 3 : 5;
    return '<ol class="fab-st" aria-label="' + t('fab_path') + '">' + on.slice(0, n).map(function (x, i) { return '<li' + (x ? ' class="past"' : '') + '><i aria-hidden="true"></i>' + t('fab_st' + (i + 1)) + (x ? '<span class="sr"> ✓</span>' : '') + '</li>'; }).join('') + '</ol>';
  }
  function fabLinks(k, list) { return list.map(function (x) { return '<p class="mut small">' + t(k) + ' <a href="#fabrique/' + x.id + '" dir="auto">' + esc(x.text) + '</a></p>'; }).join(''); }
  function fabIdea(d) {
    return '<a class="back" href="#fabrique/' + d.of + '" data-act="back">' + t('back') + '</a>' + themeTag(d.theme) + '<p class="fab-k"><a href="#fabrique/' + d.of + '" dir="auto">' + tidy(d.question) + '</a></p><h1 class="h fab-t" tabindex="-1" dir="auto">' + fabText(d) + '</h1>' +
      fabMeta(d) + fabLinks('fab_fix_of', d.before) + fabLinks('fab_fix_to', d.next) + '<div id="fab-res">' + fabResult(d) + '</div>' +
      '<h2 class="h">' + t('fab_talk') + (d.thread.length ? ' <small>' + num(d.thread.length) + '</small>' : '') + '</h2>' + fabThread(d) +
      (ME.pioneer ? fabForm(d.id, 'fab_word') + (d.state === 'gone' ? '' : '<details class="fab-rules"><summary>' + t('fab_fix') + '</summary><p class="mut small">' + t('fab_fix_s') + '</p>' + fabForm(d.of, 'fab_put', d.id, d.text) + '</details>') : fabNot(100));
  }
  function fabAnswer(d) {
    var due = d.dues[d.dues.length - 1], late = due && d.state === 'kept' && due < new Date().toISOString().slice(0, 10);
    if (d.state === 'open') return d.open ? '<p class="fab-wait">' + t('fab_wait') + ' <span class="mut">' + ago(d.ready) + '</span></p>' : '';
    return '<section class="card fab-c"><h2>' + t('fab_why') + '</h2><p>' + fabState(d) + '</p><p dir="auto">' + esc(d.why) + '</p>' +
      (due && d.state !== 'done' ? '<p>' + t('fab_due', dayOf(due)) + (d.dues.length > 1 ? ' ' + t('fab_due_1', dayOf(d.dues[0])) : '') + (late ? ' <b>' + t('fab_late') + '</b>' : '') + '</p>' : '') +
      (d.follows === null ? (d.open || d.state === 'later' ? '' : '<p class="mut small">' + t('fab_few') + '</p>') : '<p class="fab-fo" data-ok="' + d.follows + '">' + t(d.follows ? 'fab_yes' : 'fab_nope') + (!d.follows && d.binding ? ' ' + t('fab_broke') : '') + '</p>') + '</section>' + fabCheck(d);
  }
  function fabCheck(d) {
    var c = d.check;
    if (!c) return '';
    return '<section class="card fab-c"><h2>' + t('fab_check') + '</h2><div class="go">' + [['1', 'fab_ok'], ['', 'fab_ko']].map(function (x) { return '<button type="button" class="btn quiet" data-act="fab-check" data-v="' + x[0] + '">' + t(x[1]) + '</button>'; }).join('') + '</div><p class="mut small">' + (d.checked ? t('fab_ck_ok') + ' ' : '') + (c.need ? many('fab_ck_one', 'fab_ck_more', c.need) : t('fab_ck_n', num(c.yes), num(c.n))) + '</p></section>';
  }
  function fabResult(d) {
    if (d.state === 'gone') return '';
    return fabSteps(d) + fabAnswer(d) + '<section class="card fab-c">' + (d.state === 'open' ? '<h2>' + t('fab_rate') + '</h2>' + rateButtons('fab-rate') + '<p class="mut small">' + t(d.rated ? 'fab_rated' : 'fab_same') + '</p>' : '') + '<h2>' + t('fab_all') + '</h2>' + fabGot(d) + '</section>';
  }
  function render(quiet) {
    var hash = location.hash.slice(1) || 'news', parts = hash.split('/'), name = parts[0], arg = parts[1], mine = ++seq, views, promise, top, timer, page = '';
    if (name === 'news' && arg) { if (FEED[arg]) S.news = arg; history.replaceState(null, '', '#news'); hash = name; arg = ''; }          /* « #news/mine » : un lien de la page des communautés, qui ouvre ce fil */
    views = {
      rate: viewRate, rank: (!arg || STR[arg]) && (!parts[2] || ROLE_HOME[parts[2]] === arg) && viewRank, hot: (!arg || STR[arg]) && viewHot, feed: viewFeed, news: viewNews, blog: arg ? /^[0-9a-f]{24}$/.test(arg) && viewBlog : viewBlogs, me: function () { return ME.complete ? viewProfile(ME.pseudo) : viewReader(); }, search: viewSearch, more: viewMore, saved: viewSaved, heat: viewHeat,
      reco: MYIA ? MYIA.view : !arg && function () { return Promise.resolve(OpidiaPreview.reco(LANG)); },
      polls: function () { return Promise.resolve(toMore() + OpidiaPreview.asks(LANG, 'polls')); }, town: function () { return Promise.resolve(toMore() + OpidiaPreview.asks(LANG, 'town', townBox())); },
      settings: viewSettings, feedback: viewFeedback, fabrique: arg ? (THEMES.hasOwnProperty(arg) ? viewFabTheme : /^[0-9a-f]{24}$/.test(arg) && viewFabItem) : viewFab,
      topic: /^Q\d+$/.test(arg) && viewTopic, link: /^[0-9a-f]{24}$/.test(arg) && viewLink, u: arg && function (p) { return viewProfile(decodeURIComponent(p)); }
    };
    if (name === 'wiki') {          /* « #wiki/fr/Tour_de_France » : une page de Wikipédia nommée dans l'adresse (la fiche d'un sujet, sur le site, y mène). Le serveur trouve son sujet ou le crée, comme pour un résultat de la recherche */
      try { page = decodeURIComponent(parts.slice(2).join('/')).replace(/_/g, ' ').trim(); } catch (err) {}
      if (!/^[a-z][a-z-]{1,11}$/.test(arg || '') || !page) { location.replace('#search'); return; }
      main.innerHTML = '<p class="mut" style="padding:24px 0">' + t('opening') + '</p>';
      api('POST', 'topics', { lang: arg, title: page }).then(function (d) { location.replace('#topic/' + d.id); }, function (err) { location.replace('#search'); oops(err); });
      return;
    }
    if (!views[name]) { location.replace(name === 'trends' ? '#rank' : '#news'); return; }
    if (route && route !== hash) scrolls[route] = window.scrollY;
    if (name !== 'topic') topic = null;
    if (DECK && name !== 'rate') { KEPT = DECK; DECK = null; }
    var moved = route !== hash;
    route = hash;
    tabs();
    timer = setTimeout(function () { if (mine === seq && !quiet) main.innerHTML = '<p class="mut" style="padding:24px 0">' + t('loading') + '</p>'; }, 250);
    promise = views[name](arg);
    promise.then(function (html) {
      clearTimeout(timer);
      if (mine !== seq) return;
      top = scrolls[hash] || 0;
      main.innerHTML = html;
      if (SLIDE && main.animate && !matchMedia('(prefers-reduced-motion:reduce)').matches) main.animate([{ transform: 'translateX(' + 36 * SLIDE + 'px)', opacity: .2 }, { transform: 'none', opacity: 1 }], { duration: 190, easing: 'ease-out' });
      SLIDE = 0;
      canonical(name === 'link' || (name === 'topic' && !topic.closed) ? arg : '');
      if (name === 'topic') { sumFit(); if (!topic.closed) { evoLoad(); topicBody(); } }
      if (name === 'link' || (name === 'blog' && arg)) thread();
      if (name === 'search') find();
      if (name === 'rate') drawDeck();
      if (name === 'hot' || name === 'heat') drawHot();
      if (name === 'reco' && MYIA) MYIA.after();
      document.title = (name === 'topic' ? topic.title : ((main.querySelector('h1') || {}).textContent || 'Opidia').replace('\u2060', '')) + ' · Opidia';
      if (moved) { window.scrollTo(0, /^(rank|hot|feed|news|reco|search|saved)$/.test(name) || hash === 'blog' ? top : 0); if (started) (name === 'search' && !S.q ? $('q') : main).focus({ preventScroll: true }); }
      started = true;
    }, function (err) {
      clearTimeout(timer);
      if (mine === seq) main.innerHTML = '<div class="empty"><p>' + esc(message(err)) + '</p><p style="margin-top:12px"><button type="button" class="btn quiet" data-act="retry">' + t('retry') + '</button></p></div>';
    });
  }
  var started = false;
  /* L'accueil d'après l'inscription : merci, avec une petite animation, et le pseudonyme tiré au sort, qu'on garde ou qu'on change tout de suite ; puis la clé d'accès en quelques mots ; puis « Sur quoi voulez-vous donner votre
     avis ? », la fenêtre de « Mes centres d'intérêt » (thOpen). On peut fermer à tout moment : l'accueil ne revient pas.
     À la visite suivante, une question à plusieurs réponses, « Qu'est-ce qui vous intéresse dans le projet ? » (askWhy), une seule fois. Les réponses sont
     comptées sans le compte (server/admin.py, welcome). Elles ne servent pas à choisir des cartes. */
  var INTERESTS = ['voice', 'others', 'anonymous', 'no_bots', 'front', 'feed', 'advice', 'my_ai', 'alternative', 'curious'], greeting = false, asking = false;
  var O = 'M52.68 -52.68A74.5 74.5 0 0 0 -68.06 30.30L-43.81 36.46L-49.07 9.60A50 50 0 0 1 35.36 -35.36ZM-52.68 52.68A74.5 74.5 0 0 0 68.06 -30.30L43.81 -36.46L49.07 -9.60A50 50 0 0 1 -35.36 35.36Z';
  function whySaid(list) {          /* la réponse, ou rien si la fenêtre est fermée. En retour : ce que les autres ont coché */
    asking = ME.ask_why = false;
    return api('POST', 'welcome', { interests: list }).then(function (d) { return d.others; }, function () { return null; });
  }
  function askWhy() {
    asking = true;
    $('pop').addEventListener('close', function () { if (asking) whySaid([]); }, { once: true });
    popup('<form data-form="why"><h2 id="pop-t">' + t('wl_q') + '</h2><p class="mut small">' + t('wl_many') + '</p><div class="wl-list">' + INTERESTS.map(function (k) { return '<label><input type="checkbox" name="i" value="' + k + '"><span>' + t('wl_' + k) + '</span></label>'; }).join('') +
      '</div><p class="mut small">' + t('wl_anon') + '</p><p class="err" role="alert"></p><div class="pop-go"><button class="btn" type="submit">' + t('fb_send') + '</button><button type="button" class="btn quiet" data-act="pop-close">' + t('skip') + '</button></div></form>');
  }
  /* « Et les autres, pourquoi sont-ils là ? » : juste après sa réponse, la personne voit ce qui motive
     les autres inscrits, ses propres raisons mises en avant. Des totaux, à partir du même nombre de réponses que tout résultat (d.need). */
  function othersPopup(d, mine) {
    var rows = d.choices.slice().sort(function (a, b) { return b.n - a.n; }), best = rows.filter(function (c) { return mine.indexOf(c.id) > -1; })[0];
    function pct(c) { return Math.round(100 * c.n / d.answers); }
    if (d.need) { popup('<h2 id="pop-t">' + t('wl_o_t') + '</h2><p>' + t('wl_o_first', num(d.min)) + '</p><div class="pop-go"><button type="button" class="btn" data-act="pop-close">' + t('wl_start') + '</button></div>'); return; }
    popup('<h2 id="pop-t">' + t('wl_o_t') + '</h2><p class="mut small">' + many('wl_o_one', 'wl_o_n', d.answers) + '</p>' +
      (best && d.answers > 1 ? '<p class="wl-like">' + t('wl_o_like', pct(best), '<b>' + t('wl_' + best.id).replace(/^./, function (c) { return c.toLowerCase(); }) + '</b>') + '</p>' : '') +
      '<ul class="wl-bars">' + rows.map(function (c, i) {
        var me = mine.indexOf(c.id) > -1;
        return '<li' + (me ? ' class="me"' : '') + ' style="--v:' + pct(c) + '%;--d:' + i * 50 + 'ms"><span>' + t('wl_' + c.id) + (me ? ' <small>' + t('wl_you') + '</small>' : '') + '</span><b>' + pct(c) + (LANG === 'fr' ? ' %' : '%') + '</b><i aria-hidden="true"></i></li>';
      }).join('') + '</ul><p class="mut small">' + t('wl_o_foot') + '</p><div class="pop-go"><button type="button" class="btn" data-act="pop-close">' + t('wl_start') + '</button></div>');
    $('pop').scrollTop = 0;
  }
  function nameCard() { return '<div class="wl-name">' + avatar(ME.pseudo, 'sm') + '<p><small>' + t('wl_name') + '</small><b>' + esc(ME.pseudo) + '</b></p></div><p class="mut small wl-later">' + t('wl_later') + '</p>'; }
  function welcome(step) {
    var dots = [[-92, -34], [-56, -80], [0, -98], [56, -80], [92, -34]];
    if (!greeting) { greeting = true; $('pop').addEventListener('close', function () { greeting = false; ME.welcomed = true; api('POST', 'welcome', {}).catch(function () {}); }, { once: true }); }
    if (!step) popup('<div class="wl"><svg class="wl-art" viewBox="-110 -110 220 220" aria-hidden="true"><path class="wl-o" fill="currentColor" d="' + O + '"/><path class="wl-ck" d="M-24 2L-7 20L26 -17"/>' +
      dots.map(function (d, i) { return '<circle r="7" style="--x:' + d[0] + 'px;--y:' + d[1] + 'px;--d:' + (i * 60) + 'ms;fill:var(--z' + (i - 2) + ')"/>'; }).join('') + '</svg><h2 id="pop-t">' + t('wl_thanks') + '</h2><p>' + t('wl_1') + '</p></div>' + nameCard() +
      '<div class="pop-go"><button type="button" class="btn" data-act="welcome" data-v="1">' + t('wl_keep') + '</button><button type="button" class="btn quiet" data-act="welcome" data-v="name">' + t('wl_edit') + '</button></div>');
    else if (step === 'name') {
      popup('<form class="form" data-form="welcome-name"><h2 id="pop-t">' + t('wl_new') + '</h2><p class="mut small">' + t('wl_new_s') + '</p><label><span class="sr">' + t('new_name') + '</span><input name="pseudo" maxlength="24" autocomplete="off" autocapitalize="none" spellcheck="false" value="' + esc(ME.pseudo) + '"></label><p class="err" role="alert"></p>' +
        '<div class="pop-go"><button class="btn" type="submit">' + t('save') + '</button><button type="button" class="btn quiet" data-act="welcome" data-v="0">' + t('cancel') + '</button></div></form>');
      $('pop').querySelector('input').select();
    }
    else if (step === 1) popup('<span class="pop-ico">' + ico('key') + '</span><h2 id="pop-t">' + t('wl_key_t') + '</h2><p>' + t('wl_key') + '</p><ul class="pop-l"><li>' + t('wl_key_1') + '</li><li>' + t('wl_key_2') + '</li><li>' + t('wl_key_3') + '</li></ul>' +
      '<div class="pop-go"><button type="button" class="btn" data-act="welcome" data-v="2">' + t('ok') + '</button></div>');
    else if (step === 2) popup('<h2 id="pop-t">' + t('wl_go_t') + '</h2><ol class="pop-l wl-go"><li>' + t('wl_go_1') + '</li>' + (COMM ? '<li>' + t('wl_go_2') + '</li>' : '') + '<li>' + t('wl_go_3') + '</li></ol>' +
      '<div class="pop-go"><button type="button" class="btn" data-act="welcome" data-v="3">' + t('wl_next') + '</button>' + (canInstall() ? '<button type="button" class="btn quiet" data-act="install" data-v="3">' + installName() + '</button>' : '') + '</div>');
    else thOpen(true);
  }

  /* ------------------------------------------------------------ noter
     Manifeste : « vous pouvez noter en un geste des sujets et des personnalités qui ont une page Wikipédia » Un visage touché, ou une carte glissée : rien à écrire. Sans ce geste, aucune note ne part. */
  var SENT = {};          /* les notes en route : tant que le serveur n'a pas répondu, un second geste sur la même page n'envoie rien */
  var UNSAVED = {};       /* celles que le serveur n'a pas enregistrées : la ligne le dit */
  var GIVEN = {};         /* celles données depuis l'ouverture de l'app : cet écran seul s'en souvient, le serveur ne rend jamais une note (server/topics.py) */
  function rate(id, lv) {          /* lv est un rang dans VAL (2 vaut 0, 0 vaut −10) ou « none » : jamais une valeur qu'on teste par vrai ou faux */
    if (SENT[id]) return SENT[id];
    delete UNSAVED[id];
    return (SENT[id] = api('PUT', 'topics/' + id + '/rating', { value: lv === 'none' ? lv : VAL[lv] }).then(function (d) {
      delete SENT[id]; GIVEN[id] = lv;
      if (SKIP[id]) skipKeep(id, false);          /* notée : elle n'est plus à revoir */
      if (KEPT) KEPT.cards = KEPT.cards.filter(function (x) { return x.id !== id || (KEPT.left--, false); });          /* notée ailleurs : elle quitte la pile */
      return d;
    }, function (err) { delete SENT[id]; UNSAVED[id] = true; throw err; }));
  }
  /* Ce qui vient d'être enregistré, une fois que le serveur l'a dit : « Neutre · 0 enregistré », puis le nombre d'avis ou ce qu'il en manque */
  function savedAs(lv) { return lv === 'none' ? t('sv_none') : t('sv', t('lv' + lv), sign(VAL[lv])); }
  function countOf(d) { return d.open ? many('op_one', 'op_many', d.n) : many('op_need_one', 'op_need_many', d.need); }
  function unrate(id) { return api('DELETE', 'topics/' + id + '/rating').then(function (d) { delete GIVEN[id]; showTopic(d); rowNew(id, d); toast(t('removed')); }, oops); }
  function saved(id, lv, d) { toast(savedAs(lv) + ' · ' + countOf(d), t('undo'), function () { unrate(id); }); }

  /* Glisser : une seule règle, pour une carte, une ligne de classement et le simulateur du site (web/index.html). On mesure en pixels depuis
     l'endroit où le doigt s'est posé. Moins de `dead` : rien ne part, c'est aussi ainsi qu'on annule. Puis Neutre (0), puis ±3 à partir de `z1`,
     puis ±10 à partir de `z2`. Avant `lock` pixels, on ne sait pas encore si c'est un geste, un défilement ou un simple appui.
     « Rien » s'écrit null. Le rang 2 est la note 0, le rang 0 est la note −10. */
  var SW = { lock: 10, dead: 16, z1: 56, z2: 112, max: 150 }, drag = null, dragged = 0, BAND = { show: 1000, done: 700, wait: 1500, bad: 2000 };
  function level(dx) { var a = Math.abs(dx); return a < SW.dead ? null : a < SW.z1 ? 2 : 2 + (a < SW.z2 ? 1 : 2) * (dx > 0 ? 1 : -1); }
  function paint(d, dx) {
    var lv = level(dx), box = d.rate, at = (Math.max(-SW.max, Math.min(SW.max, dx)) + SW.max) / (2 * SW.max) * 100;
    d.el.style.transform = 'translateX(' + dx + 'px)';
    box.setAttribute('data-dir', dx > 0 ? '1' : '-1');
    if (!d.meter) {
      d.row.insertAdjacentHTML('beforeend', meter()); d.meter = d.row.lastChild; d.meter.appendChild(document.createElement('i'));
      d.row.insertAdjacentHTML('beforeend', '<div class="row-say" hidden></div>'); d.say = d.row.lastChild;          /* ce qui partira si on lève le doigt */
    }
    d.meter.lastChild.style.left = at + '%'; d.say.style.left = Math.max(18, Math.min(82, at)) + '%';
    if (lv === d.lv) return;
    d.say.hidden = lv === null;
    if (lv === null) { box.removeAttribute('data-lv'); box.innerHTML = ''; } else {
      box.setAttribute('data-lv', lv); box.innerHTML = '<span><b>' + sign(VAL[lv]) + '</b></span>';
      d.say.setAttribute('data-lv', lv); d.say.innerHTML = t('lv' + lv) + ' · <b>' + sign(VAL[lv]) + '</b>';
    }
    for (var i = 0; i < 5; i++) d.meter.children[i].className = i === lv ? 'on' : '';
    if (d.touch && d.lv !== undefined && navigator.vibrate) { try { navigator.vibrate(8); } catch (err) {} }
    d.lv = lv;
  }
  function sealCard(el, lv) {          /* le choix, en grand sur la carte : un visage, un mot, un chiffre */
    var seal = el.querySelector('.seal');
    seal.hidden = lv === null; el.classList.toggle('sealed', lv !== null);
    if (lv !== null) { seal.setAttribute('data-lv', lv); seal.innerHTML = '<span class="seal-me"><i>' + smiley(lv) + '</i><b>' + t(lv === 'none' ? 'none' : 'lv' + lv) + '</b>' + (lv === 'none' ? '' : '<small>' + sign(VAL[lv]) + '</small>') + '</span>'; }
    $('deck').querySelectorAll('.rate5 button, .none').forEach(function (b) { b.classList.toggle('on', levelOf(b) === lv); });
  }
  function paintCard(d) {
    var lv = d.up ? (d.dy < -SW.z1 - 20 ? 'none' : null) : level(d.dx);
    d.el.style.transform = d.up ? 'translateY(' + d.dy + 'px) scale(' + Math.max(0.86, 1 + d.dy / 900) + ')' : 'translateX(' + d.dx + 'px) rotate(' + d.dx / 24 + 'deg)';
    d.el.style.setProperty('--sx', Math.max(-1, Math.min(1, -d.dx / 2 / Math.max(1, d.el.offsetWidth / 2 - 62))) * Math.max(0, d.el.offsetWidth / 2 - 62) + 'px');      /* le visage reste du côté de la carte qu'on voit encore */
    if (lv === d.lv) return;
    sealCard(d.el, lv);
    if (d.touch && d.lv !== undefined && navigator.vibrate) { try { navigator.vibrate(8); } catch (err) {} }
    d.lv = lv;
  }
  function drop(cancelled) {
    if (!drag) return;
    var d = drag, lv;
    drag = null;
    if (d.moved) dragged = Date.now();          /* un doigt qui a bougé n'ouvre pas la page */
    if (!d.on) return;
    if (!d.el.isConnected) cancelled = true;          /* la ligne n'est plus à l'écran : rien ne part */
    d.el.classList.remove('drag');
    if (d.card) {
      lv = cancelled || d.lv === undefined ? null : d.lv;
      if (lv === null) { d.el.style.transform = ''; d.el.style.removeProperty('--sx'); sealCard(d.el, null); } else if (route === 'rate') deckRate(lv); else MYIA.rate(lv);
      return;
    }
    lv = cancelled ? null : level(d.dx);
    d.el.style.transform = '';
    if (d.meter) { d.meter.remove(); d.say.remove(); }
    d.rate.removeAttribute('data-lv'); d.rate.innerHTML = '';
    if (lv === null) return;
    rowRate(d.row, d.id, lv);
  }
  /* Le bandeau d'une ligne notée. Chaque ligne a le sien, avec sa propre minuterie : noter la suivante, faire défiler ou perdre le réseau n'y change rien.
     Il reste une seconde (BAND.show). Le ✓ n'arrive qu'avec la réponse du serveur, et se lit au moins BAND.done. Sans réponse, le bandeau s'en va
     quand même (BAND.wait) et la ligne dit « Envoi… ». En cas d'échec, il le dit (BAND.bad), la ligne garde « Pas enregistré », et on peut réessayer. */
  function rowRate(row, id, lv) {
    var band = document.createElement('div'), timer, from = Date.now(), sent = rate(id, lv);
    function leave(ms) { clearTimeout(timer); timer = setTimeout(function () { band.remove(); }, ms); }
    band.className = 'row-done'; band.setAttribute('data-lv', lv);
    band.innerHTML = '<span>' + t('lv' + lv) + '</span><b>' + sign(VAL[lv]) + '</b>';
    row.querySelectorAll('.row-done').forEach(function (old) { old.remove(); });
    row.appendChild(band); rowNew(id); leave(BAND.wait);
    sent.then(function (d) {
      band.innerHTML = '<span>✓ ' + savedAs(lv) + '</span>'; leave(Math.max(BAND.done, BAND.show - (Date.now() - from)));
      rowNew(id, d); saved(id, lv, d);
    }, function (err) {
      band.removeAttribute('data-lv'); band.classList.add('bad'); band.innerHTML = '<span>' + t('unsaved') + '</span>'; leave(BAND.bad);
      rowNew(id); toast(message(err), t('retry'), function () { if (row.isConnected && !SENT[id]) rowRate(row, id, lv); });
    });
  }
  main.addEventListener('pointerdown', function (e) {
    var el = e.target.closest('.face-c, .face .keep') ? null : e.target.closest('.row-main[data-act="open"], .face');          /* un doigt posé sur la bulle ou le signet ne fait pas glisser la carte */
    drop(true);          /* un geste dont on n'a jamais vu la fin, ou un deuxième doigt : la ligne revient */
    if (!el || e.button || e.isPrimary === false || (DECK && DECK.busy) || SENT[el.getAttribute('data-id')]) return;
    drag = { el: el, card: el.classList.contains('face'), row: el.parentNode, rate: el.previousElementSibling, id: el.getAttribute('data-id'), finger: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, on: false, touch: e.pointerType !== 'mouse' };
  });
  main.addEventListener('pointermove', function (e) {
    if (!drag || e.pointerId !== drag.finger) return;
    if (e.pointerType === 'mouse' && !e.buttons) { drop(true); return; }
    var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (!drag.on) {          /* de quel côté va ce geste ? Tant que ce n'est pas net, rien ne bouge ; une ligne qu'on fait défiler n'est plus un geste pour noter */
      var ax = Math.abs(dx), ay = Math.abs(dy), up = drag.card && dy < 0 && ay > ax;          /* la carte, vers le haut : pas d'avis */
      if (drag.off || Math.max(ax, ay) < SW.lock) return;
      drag.moved = true;
      if (!up && ax < ay * 1.3) { if (!drag.card && ay >= ax) drag.off = true; return; }
      drag.on = true; drag.up = up; drag.el.classList.add('drag');
      try { drag.el.setPointerCapture(e.pointerId); } catch (err) {}
    }
    if (drag.card) { drag.dx = drag.up ? 0 : dx; drag.dy = drag.up ? Math.min(0, dy) : 0; paintCard(drag); return; }
    if (Math.abs(dx) > SW.max) dx = (dx > 0 ? 1 : -1) * Math.min(SW.max + 30, SW.max + (Math.abs(dx) - SW.max) * 0.3);
    drag.dx = dx;
    paint(drag, dx);
  });
  /* La fin d'un geste, d'où qu'elle vienne : le doigt se lève, le téléphone reprend la main pour faire défiler, un appel arrive, on change
     d'app. Seul le premier cas donne une note ; dans tous les autres, la ligne revient à sa place. */
  main.addEventListener('pointerup', function (e) { if (drag && e.pointerId === drag.finger) drop(false); });
  main.addEventListener('pointercancel', function (e) { if (drag && e.pointerId === drag.finger) drop(true); });
  ['touchend', 'touchcancel'].forEach(function (k) {          /* plus aucun doigt sur l'écran, et le geste n'est toujours pas fini un instant après */
    document.addEventListener(k, function (e) { var d = drag; if (d && !e.touches.length) setTimeout(function () { if (drag === d) drop(true); }, 120); }, { passive: true });
  });
  window.addEventListener('blur', function () { drop(true); });
  document.addEventListener('visibilitychange', function () { if (document.hidden) drop(true); });
  main.addEventListener('dragstart', function (e) { if (e.target.closest('.row, .face')) e.preventDefault(); });

  /* ------------------------------------------------------------ ce que fait chaque bouton */
  function host(el) { return el.closest('[data-id]'); }
  function afterChange() {          /* un contenu a été supprimé : on relit l'endroit où l'on est */
    refreshBalance();
    if ($('thread')) thread(); else if ($('t-body')) topicBody(); else render(true);
  }
  var ACTS = {
    open: function (el) {
      if (Date.now() - dragged <= 300) return;
      if (DECK && DECK.busy && el.closest('.face')) { if (DECK.skip) DECK.skip(); return; }          /* la carte montre le résultat : la toucher passe à la suivante */
      location.hash = 'topic/' + el.getAttribute('data-id');
    },
    found: function (el) {
      var x = results[el.getAttribute('data-v')], txt = el.querySelector('small');
      if (!x || el.disabled) return;
      el.disabled = true; txt.textContent = t('opening');
      api('POST', 'topics', { lang: x.lang, title: x.title }).then(function (d) { location.hash = 'topic/' + d.id; }, function (err) { el.disabled = false; txt.textContent = x.desc; oops(err); });
    },
    'found-all': function (el) { $('found-list').querySelectorAll('.row[hidden]').forEach(function (li) { li.hidden = false; }); el.remove(); },
    scope: function (el, v) {
      S.scope = SCOPES.indexOf(v) > -1 ? v : 'all'; $('ofound').innerHTML = $('found-list').innerHTML = '';
      el.parentNode.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', String(b === el)); });
      find();
    },
    hot: function (el, v) { if (HOT.periods.indexOf(v) > -1 && v !== S.hot) { S.hot = v; render(true); } },
    'rank-wide': function () { S.land = 'all'; refreshBoard(); },
    'rank-more': function (el) {
      var d = BOARD, mine = ++seq;
      el.disabled = true;
      api('GET', rankUrl(d.rows.length)).then(function (e) {
        var got = {};
        if (mine !== seq || BOARD !== d || !$('board')) return;
        d.rows.forEach(function (x) { got[x.id] = 1; });
        d.rows = d.rows.concat(e.rows.filter(function (x) { return !got[x.id]; }));
        $('board').innerHTML = board(d);
      }, function (err) { el.disabled = false; oops(err); });
    },
    'rank-rate': function () {          /* « Noter ces personnalités » : les cartes suivent ce groupe. C'est demandé, dit, et ça s'annule */
      var d = BOARD, was;
      pileGet().then(function () {
        was = pileBody();
        pileSet(Object.assign({ groups: PILE.groups.filter(function (g) { return PILE.known[d.kind].indexOf(g) < 0; }).concat([d.group]),
          roles: PILE.roles.filter(function (r) { return (d.kind === 'people') !== !!ROLE_HOME[r]; }).concat(d.role ? [d.role] : []) }, d.kind === 'people' ? { country: d.country || 'all', life: d.life } : {}));
        S.kind = d.kind; store('opidia-kind', d.kind); location.hash = 'rate';
        toast(t('rank_deck', scopeName(d, t(d.role ? 'r-' + d.role : d.group))), t('cancel'), function () { pileSet(was); });
      }, oops);
    },
    kind: function (el, v) { S.kind = v; store('opidia-kind', v); if (route === 'rate' || route === 'hot') render(true); else { el.parentNode.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', String(b === el)); }); refreshBoard(); } },
    'deck-rate': function (el) { deckRate(levelOf(el)); },
    'deck-undo': function () {          /* on s'est trompé : l'avis est retiré et la carte revient */
      var mine = DECK, x = mine && mine.last && mine.last.x;
      function back() {          /* la suite des thèmes revient aussi d'un pas, et le paquet d'avant avec elle */
        var was = mine.last, now = DECK === mine;
        if (was.flow) flowKeep(was.flow);
        mine.last = null;
        if (was.from) { mine = was.from; if (now) DECK = mine; }
        mine.cards.unshift(x); mine.left++;
      }
      if (!x || mine.busy) return;
      if (mine.last.skipped) {          /* une carte passée : rien à retirer, elle revient simplement */
        if (mine.review) delete mine.seen[x.id]; else { skipKeep(x.id, false); mine.skipped = Math.max(0, (mine.skipped || 0) - 1); }
        back(); drawDeck(); return;
      }
      mine.busy = true;
      api('DELETE', 'topics/' + x.id + '/rating').then(function () {
        if (mine.last.was) skipKeep(x.id, true);
        mine.busy = false; back();
        if (DECK === mine) drawDeck();
      }, function (err) { mine.busy = false; oops(err); });
    },
    'deck-write': function () {
      var mine = DECK, x = mine && mine.cards[0];
      if (!x || Date.now() - dragged <= 300) return;
      if (mine.busy) {
        if (!mine.hold) return;          /* la carte est en train de partir */
        mine.hold();
        $('pop').addEventListener('close', function () { if (DECK === mine && mine.release) mine.release(); }, { once: true });
      }
      writePopup(x);
    },
    'deck-skip': function () {          /* passer : aucun avis n'est enregistré. La carte quitte la pile tout de suite ; l'animation ne fait que le montrer */
      var mine = DECK, x = mine && mine.cards[0], wrap = $('deck') && $('deck').querySelector('.card-rate');
      if (!x || !wrap || mine.busy) return;
      if (mine.review) mine.seen[x.id] = 1; else { skipKeep(x.id, true); mine.skipped = (mine.skipped || 0) + 1; }
      mine.cards.shift(); mine.left--; mine.last = { x: x, skipped: true, flow: flowStep(mine, x, true) };
      mine.busy = true;
      wrap.setAttribute('data-out', 'skip');
      setTimeout(function () { mine.busy = false; deckNext(mine); }, 240);
    },
    'deck-retry': function () { if (deckRetry) deckRetry(); },
    'deck-again': function () { if ($('pop').open) $('pop').close(); if (route !== 'rate') { location.hash = 'rate'; } deckLoad({}); },          /* « Revoir les cartes passées » : celles des filtres en cours. Les autres restent de côté */
    'deck-back': function () { deckLoad(); },
    'skip-clear': function () {
      var n = skipCount();
      skipForget(); skipKeep(); KEPT = null;
      toast(many('sk_gone_one', 'sk_gone', n));
      if ($('pop').open) $('pop').close();
      if (route === 'rate') deckLoad(); else pileDraw();
    },
    /* Les filtres. Un choix de la barre s'enregistre tout de suite ; dans la fenêtre, avec « Appliquer ». */
    pf: function () { PF = pileBody(); PFN = null; PFQ = {}; pfDraw(); pfCount(); },
    'pf-off': function () { var ids = PILE.known[S.kind], fine = rolesIn(PILE, S.kind); pileSet({ groups: PILE.groups.filter(function (g) { return ids.indexOf(g) < 0; }), roles: PILE.roles.filter(function (r) { return fine.indexOf(r) < 0; }) }); },
    'pf-every': function () { pileSet({ country: 'all' }); },
    'pf-suggest': function () { pileSet({ order: 'suggest' }); },
    'pf-wide': function () { S.visit = 'all'; deckLoad(); },          /* seul le pays s'efface, et pour cette visite ; un mot propose de garder ce choix */
    'pf-pick': function (el, v) { pfPick(el.getAttribute('data-k'), v); },
    'pf-go': function () { var next = PF; $('pop').close(); pileSet(next); },
    'pf-reset': function () { PF = { groups: PF.groups.filter(function (g) { return PILE.known[S.kind].indexOf(g) < 0; }), roles: PF.roles.filter(function (r) { return (S.kind === 'people') !== !!ROLE_HOME[r]; }), order: 'suggest', rules: PILE.all_rules, life: S.kind === 'people' ? '' : PF.life, country: S.kind === 'people' ? '' : PF.country }; PFQ = {}; pfDraw(); pfCount(); },
    'pile-life': function (el, v) { pileSet({ life: v }); },
    'pile-role': function (el, v) { pileSet({ roles: PILE.roles.filter(function (r) { return r !== v; }) }); },
    'pp-go': function () { S.news = 'mine'; location.hash = 'news'; },
    paper: function (el, v) {          /* « Aucun » vide la liste ; un journal s'ajoute ou se retire */
      var mine = !v ? [] : PAPERS.mine.indexOf(v) > -1 ? PAPERS.mine.filter(function (p) { return p !== v; }) : PAPERS.mine.concat([v]);
      api('PUT', 'papers', { papers: mine }).then(function (d) {
        PAPERS = d; ME.papers = d.mine;
        if ($('papers')) { $('papers').innerHTML = papersHTML(true); ($('papers').querySelector('[data-v="' + v + '"]') || $('papers').querySelector('button')).focus({ preventScroll: true }); }
      }, oops);
    },
    /* Le « i ». Dans une fenêtre déjà ouverte (les filtres), le texte se déplie sous sa ligne : la fenêtre et ses choix restent là. */
    info: function (el, v) {
      var title = { pile: t('pl_t'), papers: t('pp_t'), heat: t('heat') }[v] || t('info_' + v + '_t'), say = TIPS[v] || [title, para(v === 'rank' ? whoRated() : v === 'heat' ? t('info_heat', words(uneDays()), words(BAL.rules.une.enough)) : v === 'pile' ? t('info_pile') + '</p><p>' + t('pl_how') : t('info_' + v))], line = el.parentNode, old = $('pop').querySelector('.tip-in'), same = old && old.previousSibling === line;
      if (!el.closest('#pop')) { note(say[0], say[1]); return; }
      if (old) { old.previousSibling.querySelector('.info').setAttribute('aria-expanded', 'false'); old.remove(); }
      if (same) return;
      line.insertAdjacentHTML('afterend', '<div class="tip-in">' + say[1] + '</div>'); el.setAttribute('aria-expanded', 'true');
      line.nextSibling.scrollIntoView({ block: 'nearest' });
    },
    /* « En bref » sur un article : son résumé, écrit par l'IA quand on le demande (server/posts.py, brief). Rien n'est demandé avant ce geste. Chaque carte a
       sa zone : une réponse lente s'écrit dans la sienne, jamais dans une autre. Le bouton reste là : il referme le résumé, et le rouvre sans le redemander. */
    brief: function (el, v) {
      var box = el.closest('.ncard, .art').querySelector('.n-brief');
      if (box.firstChild) { box.hidden = !box.hidden; el.setAttribute('aria-expanded', String(!box.hidden)); return; }
      el.setAttribute('aria-expanded', 'true'); box.innerHTML = '<p class="mut small" role="status">' + t('brief_wait') + '</p>'; openedAdd(v);
      api('POST', 'links/' + v + '/brief').then(function (d) {
        var paper = esc(LINKS[v] ? paperOf(LINKS[v]) : d.source);
        if (!box.isConnected) return;
        box.innerHTML = '<section class="tldr-box" tabindex="-1"><h3>' + ico('spark') + t('tldr') + '</h3>' + (d.text ? '<p dir="auto">' + esc(d.text) + '</p>' + tip('brief-' + v, t('ai_s'), t('tldr'), para(t('brief_by', paper))) : '<p>' + t('brief_none', paper) + '</p>') + (d.themes.length ? '<p class="mut small">' + t('brief_th', esc(themeNames(d.themes).join(', '))) + '</p>' : '') + '</section>';
        if (!box.hidden) { box.firstChild.focus({ preventScroll: true }); box.scrollIntoView({ block: 'nearest' }); }
      }, function (err) { box.innerHTML = ''; box.hidden = false; el.setAttribute('aria-expanded', 'false'); oops(err); });
    },
    tldr: function (el) {
      var box = $('tldr'), target = talk.target;
      if (el.disabled || !box) return;
      el.disabled = true; box.innerHTML = '<p class="mut small">' + t('tldr_wait') + '</p>';
      api('POST', 'summary', { kind: talk.kind, target: target }).then(function (d) {
        el.disabled = false;
        if (talk.target !== target || !box.isConnected) return;
        box.setAttribute('data-n', d.n);
        box.innerHTML = '<section class="tldr-box" tabindex="-1"><h3>' + ico('spark') + t('tldr') + '</h3><p dir="auto">' + esc(d.text) + '</p>' + tip('tldr', t('ai_s'), t('tldr'), para(t('tldr_by', num(d.n)))) + '</section>';
        box.firstChild.focus({ preventScroll: true });
      }, function (err) { el.disabled = false; box.innerHTML = ''; oops(err); });
    },
    welcome: function (el, v) { welcome(v === 'name' ? v : +v); },
    themes: function () { thOpen(false); },
    'th-pick': function (el, v) { thSet({ order: TH.order.indexOf(v) > -1 ? TH.order.filter(function (k) { return k !== v; }) : TH.order.concat([v]) }, '[data-act="th-pick"][data-v="' + v + '"]'); },
    'th-also': function (el) { TH.also = el.checked; },
    'th-all': function () { thSet({ all: !TH.all }, '[data-act="th-all"]'); },
    'th-sort': function () { thSet({ sort: !TH.sort }, '[data-act="th-sort"]'); },
    'th-pct': function (el, v) { thSet({ pct: +v }, '[data-act="th-pct"][data-v="' + v + '"]'); },
    'th-move': function (el, v) {
      var by = +el.getAttribute('data-by'), list = TH.order.slice(), i = list.indexOf(v);
      list.splice(i, 1); list.splice(i + by, 0, v);
      thSet({ order: list }, '[data-act="th-move"][data-v="' + v + '"][data-by="' + by + '"]');
    },
    'th-go': function () {          /* enregistré d'abord, puis les cartes (pileSave), là où ces thèmes en ont */
      var want = thWant(), first = TH.first, seen = THN && THN.cards || [];
      if (TH.also && TH.order.length) mineSet({ themes: TH.order, discovery: TH.pct }).catch(oops);
      if (seen.length && !seen.some(function (x) { return x.kind === S.kind; })) { S.kind = seen[0].kind; store('opidia-kind', S.kind); }
      TH = null;
      $('pop').close(); pileSet(want);
      if ($('th-mine')) $('th-mine').innerHTML = thRow();
      if (first && route !== 'rate') location.hash = 'rate';
    },
    fit: function (el, v) {
      ME.fit = true;
      api('POST', 'pile/fit', v ? { answer: v, passed: FLOW.passed } : { answer: null }).catch(function () {});
      drawDeck();
      if (v === 'yes') toast(t('fit_ok')); else if (v) toast(t('fit_ok'), t('th_t'), function () { thOpen(false); });
    },
    'deck-kind': function (el, v) {
      S.kind = v; store('opidia-kind', v);
      render(true);
    },
    'pile-group': function (el, v) {
      var all = v === 'people' || v === 'things', ids = PILE.known[all ? v : v.indexOf('p-') === 0 ? 'people' : 'things'];
      pileSet({ groups: PILE.groups.filter(function (g) { return all ? ids.indexOf(g) < 0 : g !== v; }).concat(all || PILE.groups.indexOf(v) > -1 ? [] : [v]) });
    },
    'pile-rule': function (el, v) {
      /* « Suggestions » et « Les plus notées » vont seuls ; les trois autres se combinent entre eux */
      var now = PILE.order === 'mix' ? PILE.rules : [], on = now.indexOf(v) > -1 || v === PILE.order;
      if (on && now.length < 2) { toast(t('pl_one')); return; }
      if (v === 'suggest' || v === 'most') pileSet({ order: v });
      else pileSet({ order: 'mix', rules: PILE.all_rules.filter(function (r) { return r === v ? !on : now.indexOf(r) > -1; }) });
    },
    'pv-kind': function (el, v) {          /* aperçu IA : ne montrer qu'un genre de sortie */
      var list = main.querySelector('.outs');
      el.parentNode.querySelectorAll('button').forEach(function (b) { b.classList.toggle('picked', b === el); });
      list.querySelectorAll('li').forEach(function (li) { li.hidden = !!v && li.getAttribute('data-k') !== v; });
      list.scrollLeft = 0;
    },
    list: function (el, v) { S[route] = v; render(true); },
    'nw-mine': function () { mineOpen(); },
    keep: function (el, v) { shutMenu(el); keep(el.getAttribute('data-k'), v, !SAVED[el.getAttribute('data-k') + '|' + v]); },
    install: function (el, v) {
      if (!INSTALL) { installHow(v); return; }
      var ask = INSTALL;
      INSTALL = null;          /* la fenêtre du navigateur ne se demande qu'une fois */
      ask.prompt();
    },
    'install-copy': function () { $('pop').close(); copyLink(location.origin + '/app.html'); },
    'send-on': function (el, v) {
      shutMenu(el);
      var what = { title: el.getAttribute('data-t'), url: v }, say = el.getAttribute('data-s');
      if (say) what.text = say;
      if (navigator.share) navigator.share(what).catch(function (err) { if (!err || err.name !== 'AbortError') copyLink(v); });
      else copyLink(v);
    },
    'copy-talk': function (el, v) { shutMenu(el); copyLink(pageLink(v)); },
    'deepen': function (el, v) { MYIA.deepen(v); location.hash = 'reco'; },          /* des lectures sur ce sujet, dans MyIA. Un ▲ ou une note n'y entrent pas */
    'to-talk': function () { var h = $('l-count'); h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); h.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); },
    'kp-f': function (el, v) { S.kept = v; el.parentNode.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', b === el); }); savedShow(); },
    lead: function (el, v) { note(t(LEADS[v][0]), para(t(LEADS[v][1], num(MAX_BLOG)))); },
    'nw-cat': function (el, v) { thSet({ sections: flip(TH.sections, v) }, '[data-act="nw-cat"][data-v="' + v + '"]'); },
    'nw-paper': function (el, v) { thSet({ papers: flip(TH.papers, v) }, '[data-act="nw-paper"][data-v="' + v + '"]'); },
    'nw-papers': function () { thSet({ more: true }, '[data-act="nw-paper"]'); },
    'nw-sig': function (el, v) { thSet({ signals: flip(TH.signals, v) }, '[data-act="nw-sig"][data-v="' + v + '"]'); },
    'nw-back': function (el, v) { thSet(el.getAttribute('data-k') === 'pa' ? { less: flip(TH.less, v) } : { calm: TH.calm.filter(function (x) { return x[0] !== v; }) }, '[data-act="nw-save"]'); },
    'op-say': function (el) { var yes = el.hasAttribute('data-yes'); NOASK = true; openedSet(yes); lessSet('asked', Date.now()); el.closest('li').remove(); if (yes) toast(t('op_ok')); },
    'ask-say': function (el, v) {
      var k = v.slice(3), paper = v.slice(0, 2) === 'pa';
      lessSet('asked', Date.now());
      if (!el.hasAttribute('data-yes')) { lessSet('no', lessGet().no.concat([v])); el.closest('li').remove(); return; }
      el.disabled = true;
      mineSet(paper ? { less: MINE.less.concat([k]) } : { themes: MINE.themes.concat([k]) }).then(function () { toast(t('op_ok')); }, function (err) { el.disabled = false; oops(err); });
    },
    away: function (el) {          /* « Pas pour moi » : l'article quitte cette sélection. Ni ▲ ni ▼ : aucun compte public ne change */
      var li = el.closest('.ncard'), next = li.nextSibling, list = li.parentNode, id = li.getAttribute('data-id');
      shutMenu(el); lessSet('away', [[id, Date.now()]].concat(lessGet().away)); li.remove();
      toast(t('aw_ok'), t('cancel'), function () { lessSet('away', lessGet().away.filter(function (x) { return x[0] !== id; })); if (list.isConnected) list.insertBefore(li, next && next.parentNode === list ? next : null); });
    },
    calm: function (el, v) { $('pop').close(); if (LINKS[v]) calm(LINKS[v]); },
    'nw-same': function () { thSet({ order: PAPERS.pile.themes.slice(), pct: PAPERS.pile.discovery }, '[data-act="th-pick"]'); },
    'nw-take': function (el) { el.disabled = true; mineSet({ themes: MINE.pile.themes, discovery: MINE.pile.discovery }).catch(function (err) { el.disabled = false; oops(err); }); },
    'nw-save': function (el) {
      el.disabled = true;
      openedSet(TH.signals.indexOf('opened') > -1); lessSet('calm', TH.calm);
      mineSet(Object.assign({ themes: TH.order, sections: TH.sections, papers: TH.papers, less: TH.less, signals: TH.signals.filter(function (s) { return s !== 'opened'; }) }, TH.order.length ? { discovery: TH.pct } : {}))
        .then(function () { TH = null; $('pop').close(); }, function (err) { el.disabled = false; oops(err); });
    },
    more: function (el, v) {
      var name = route, mine = name === 'news' && S.news === 'mine';
      el.disabled = true;
      if (mine && el.hasAttribute('data-far')) READ.far = true;
      (function go(page) {
        listPage(name, page).then(function (d) {
          var html;
          if (route !== name) return;
          html = name === 'news' ? newsItems(d) : d.items.map(post).join('');
          if (!html && d.more) { go(page + 1); return; }          /* tout ce qui vient est déjà à l'écran : la suite */
          $('list').insertAdjacentHTML('beforeend', html);
          if (!mine) { el.outerHTML = moreButton(d, page + 1); return; }
          $('nw-after').innerHTML = mineAfter(d, page + 1, $('list').children.length);
        }, function (err) { el.disabled = false; oops(err); });
      })(+v);
    },
    retry: function () { render(); },
    back: function (el, v, e) { if (history.length > 1 && started) { e.preventDefault(); history.back(); } },
    'feed-go': function (el, v) { S.news = v; scrolls.news = 0; readAgain(); if (route === 'news') { window.scrollTo(0, 0); render(true); } },
    views: function () { viewsPopup(); },
    view: function (el, v) {          /* une autre vue de la Une : le choix des lecteurs, les points chauds, les derniers partages */
      if ($('pop').open) $('pop').close();
      if (v !== 'heat') S.news = v;
      scrolls.news = scrolls.heat = 0; readAgain(); window.scrollTo(0, 0);
      if (route === (v === 'heat' ? 'heat' : 'news')) render(true); else location.hash = v === 'heat' ? 'heat' : 'news';
    },
    'heat-map': function () { S.map = !S.map; render(true); },
    reason: function (el, v) { if (LINKS[v]) reasonPopup(LINKS[v]); },
    original: function (el, v) {
      var x = LINKS[v], box = el.closest('[data-kind="link"]').querySelector('.press b, .art-t'), on = el.getAttribute('aria-pressed') !== 'true';
      if (!x) return;
      box.textContent = on ? x.original : x.title;
      el.setAttribute('aria-pressed', String(on)); el.textContent = t(on ? 'tr_o' : 'tr_t'); el.title = t(on ? 'tr_back' : 'tr_go');
    },
    'tab-go': function (el) { scrolls[el.getAttribute('href').slice(1)] = 0; readAgain(); if (el.getAttribute('href').slice(1) === route) { window.scrollTo(0, 0); render(true); } },
    rate: function (el) {
      var id = topic.id;
      $('t-rate').querySelectorAll('button').forEach(function (b) { b.disabled = true; });
      var lv = levelOf(el);
      rate(id, lv).then(function (d) { d.lv = lv; showTopic(d); saved(id, lv, d); }, function (err) {
        if (!topic || topic.id !== id || !$('t-rate')) { oops(err); return; }
        $('t-rate').innerHTML = rateCard();
        toast(message(err), t('retry'), function () { var b = topic && topic.id === id && $('t-rate') && $('t-rate').querySelector('[data-act="rate"][data-lv="' + lv + '"]'); if (b) b.click(); });
      });
    },
    again: function () { var box = $('t-rate'); topic.again = true; box.className = 'card'; box.innerHTML = rateCard(); box.querySelector('button').focus(); },
    sum: function (el) { var open = !$('t-sum-box').classList.toggle('cut'); el.setAttribute('aria-expanded', String(open)); el.textContent = t(open ? 'sum_less' : 'sum_more'); },
    unrate: function () { unrate(topic.id); },
    fil: function () { PICK = { sex: FIL.sex, age: FIL.age, country: FIL.country }; filterPopup(); },
    'f-pick': function (el, v) {          /* toucher de nouveau le choix fait le retire */
      var k = el.getAttribute('data-k'), on;
      PICK[k] = PICK[k] === v ? '' : v; filterPopup();
      on = $('pop').querySelector('[data-k="' + k + '"][aria-pressed="true"]'); if (on) on.focus({ preventScroll: true });
    },
    'f-go': function () { FIL = PICK; $('pop').close(); refilter(); },
    'fil-clear': function () { FIL = { sex: '', age: '', country: '' }; refilter(); },
    evo: function (el, v) { EVO.span = v; EVO.d = null; $('t-evo').innerHTML = evoCard(); $('t-evo').querySelector('[data-v="' + v + '"]').focus({ preventScroll: true }); evoLoad(); },
    tab: function (el, v) { S.tab = v; $('t-tabs').innerHTML = topicTabs(); topicBody(); },
    push: function (el, v) {
      var box = el.closest('.push'), value = el.getAttribute('aria-pressed') === 'true' ? 0 : +v;
      api('PUT', 'push', { kind: box.getAttribute('data-kind'), id: box.getAttribute('data-id'), value: value }).then(function (d) {
        var x = LINKS[box.getAttribute('data-id')], n = d.une && d.une.up + d.une.down;
        if (box.querySelector('b')) box.querySelector('b').textContent = signed(d.score);
        box.setAttribute('data-on', d.my);
        box.querySelectorAll('[data-act="push"]').forEach(function (b) { b.setAttribute('aria-pressed', String(+b.getAttribute('data-v') === d.my)); });
        if (box.getAttribute('data-kind') !== 'link') return;
        if (x) Object.assign(x, d);
        if (x && x.hot && box.closest('.ncard')) box.closest('.ncard').querySelector('.n-mark').textContent = x.mark = heatMark(n, n >= BAL.rules.une.enough ? Math.round(100 * d.une.up / n) : null);
        n = d.my < 0 && x && x.pick && route === 'news' && ((x.also || []).length ? [t('ds_other'), function () { location.hash = 'link/' + x.also[0].id; }] : x.pick.about && !calmed(x.pick.about) ? [t('ls_topic'), function () { calm(x); }] : 0) || [];
        toast(t(!d.my ? 'ar_off' : d.my > 0 ? 'ar_on_1' : 'ar_on_2') + ' · ' + t('to_pub'), n[0], n[1]);          /* où le geste compte ; après un ▼ dans « Pour vous », une autre source, ou moins de ce sujet */
      }, oops);
    },
    why: function (el, v) { if (LINKS[v]) whyPopup(LINKS[v]); },
    une: function () { unePopup(); },
    report: function (el) { var h = host(el); api('POST', 'report', { kind: h.getAttribute('data-kind'), id: h.getAttribute('data-id') }).then(function () { el.closest('.dots').remove(); toast(t('reported')); }, oops); },
    dots: function (el) {
      var m = el.nextSibling, open = m.hidden, box, from = el.parentNode.getBoundingClientRect().left;
      m.hidden = !open; el.setAttribute('aria-expanded', String(open)); m.removeAttribute('style');
      if (!open) return;
      box = m.getBoundingClientRect();          /* il s'ouvre vers la gauche et vers le bas : s'il sort de l'écran, à 8 px du bord ; s'il passe sous la barre du bas, vers le haut */
      if (box.left < 8) { m.style.left = 8 - from + 'px'; m.style.right = 'auto'; box = m.getBoundingClientRect(); }
      if (!m.contains(document.elementFromPoint(box.left + 20, box.bottom - 12))) { m.style.top = 'auto'; m.style.bottom = '44px'; }
    },
    del: function (el) {            /* deux appuis : le premier demande, le second supprime */
      var h = host(el);
      if (!el.hasAttribute('data-sure')) { el.setAttribute('data-sure', ''); el.style.color = 'var(--down)'; el.textContent = t('del_sure'); return; }
      var kind = h.getAttribute('data-kind');
      api('DELETE', ({ link: 'links/', blog: 'blogs/' }[kind] || 'comments/') + h.getAttribute('data-id')).then(function () {
        toast(t('deleted'));
        if (kind !== 'comment' && route.indexOf(kind + '/') === 0) { refreshBalance(); location.hash = kind === 'link' ? 'news' : 'blog'; } else afterChange();
      }, oops);
    },
    reply: function (el) { var h = host(el), slot = h.querySelector('.slot'); slot.innerHTML = slot.firstChild ? '' : writeForm(h.getAttribute('data-id')); if (slot.firstChild) slot.querySelector('textarea').focus(); },
    unwrite: function (el) { var f = el.closest('form'), slot = f.parentNode; if (f.getAttribute('data-parent')) slot.innerHTML = ''; else closeWrite(f); },
    voice: function (el, v) { askVoice(v, el.getAttribute('data-s')); },
    'v-pick': function (el, v) { VOICE.section = v; voicePopup(); $('pop').querySelector('[data-act="v-pick"][aria-pressed="true"]').focus(); },
    'v-go': function (el) {
      var taken = line(VOICE.section).to === VOICE.pseudo;
      el.disabled = true;
      api('PUT', 'voice', { section: VOICE.section, to: taken ? null : VOICE.pseudo }).then(function (d) {
        $('pop').close(); setBalance(d); toast(t(taken ? 'v_taken' : 'v_given', VOICE.pseudo));
        if (route.indexOf('u/') === 0) render(true);
      }, function (err) { el.disabled = false; $('pop').querySelector('.err').textContent = message(err); });
    },
    'fab-room': function (el, v) {
      ROOM = v;
      ROOMS.forEach(function (k) { $('fab-' + k).hidden = k !== v; });
      el.parentNode.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', String(b === el)); });
    },
    'fab-rate': function (el) {
      var card = el.closest('.fab-card'), id = card ? card.getAttribute('data-id') : route.split('/')[1], box = el.closest('.rate5');
      function off(on) { box.querySelectorAll('button').forEach(function (b) { b.disabled = on; }); }
      off(true);
      api('PUT', 'fabrique/' + id + '/note', { value: VAL[+el.getAttribute('data-lv')] }).then(function (d) {
        if (card && card.isConnected) { d.words = d.thread.length; card.outerHTML = fabCard(d); } else if (route === 'fabrique/' + id) $('fab-res').innerHTML = fabResult(d);
      }, function (err) { off(false); oops(err); });
    },
    'fab-again': function (el, v) { var x = FABX[v]; x.rated = false; el.closest('.fab-card').outerHTML = fabCard(x); },
    'fab-check': function (el, v) {
      var id = route.split('/')[1], both = el.parentNode.querySelectorAll('button');
      both.forEach(function (b) { b.disabled = true; });
      api('PUT', 'fabrique/' + id + '/check', { ok: !!v }).then(function (d) { if (route === 'fabrique/' + id) $('fab-res').innerHTML = fabResult(d); }, function (err) { both.forEach(function (b) { b.disabled = false; }); oops(err); });
    },
    'fab-report': function (el, v) { el.disabled = true; api('POST', 'fabrique/' + v + '/report', {}).then(function () { el.closest('.dots').remove(); toast(t('reported')); }, function (err) { el.disabled = false; oops(err); }); },
    'fab-see': function () { $('fab-ripe').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); },
    'fab-del': function (el, v) {
      if (!el.hasAttribute('data-sure')) { el.setAttribute('data-sure', ''); el.style.color = 'var(--down)'; el.textContent = t('del_sure'); return; }
      api('DELETE', 'fabrique/' + v).then(function () { toast(t('deleted')); if (el.getAttribute('data-k') !== 'word') location.hash = 'fabrique/' + el.getAttribute('data-of'); else render(true); }, oops);
    },
    badge: function (el) {
      el.disabled = true;
      api('PUT', 'me', { badge: el.getAttribute('aria-checked') !== 'true' }).then(function (d) { ME = d.account; render(true); }, function (err) { el.disabled = false; oops(err); });
    },
    'news-open': function (el) {
      var d = NEWS;
      popup('<h2 id="pop-t">' + t('nw_t') + '</h2><p class="mut small">' + t('nw_how') + '</p><ul class="nw-l">' + d.items.map(function (x) {
        return '<li><a href="#topic/' + x.id + '" data-act="pop-close">' + thumb(x) + '<b dir="auto">' + esc(x.title) + '</b><span>' + opinionChip(x) + '<small>' + many('n_rating', 'n_ratings', x.n) + '</small></span></a></li>';
      }).join('') + '</ul><div class="pop-go"><button type="button" class="btn quiet" data-act="pop-close">' + t('close') + '</button></div>');
      $('pop').scrollTop = 0; el.remove();
      api('PUT', 'news', { seen: d.items.map(function (x) { return x.id; }) }).then(function (left) { left.at = Date.now(); left.lang = LANG; NEWS = left; }, function () { NEWS = null; });
    },
    'pop-close': function () { $('pop').close(); },
    'md-tell': function () { $('pop').close(); location.hash = 'feedback'; },
    medias: function () {
      if (MEDIAS) { mediasPopup(); return; }
      api('GET', 'medias').then(function (d) { MEDIAS = d.items; mediasPopup(); }, oops);
    },
    locked: function (el, v) { popup('<span class="pop-ico">' + ico('lock') + '</span><h2 id="pop-t">' + t('l_title') + '</h2><p>' + t('l_' + v) + '</p><div class="pop-go"><button type="button" class="btn" data-act="pop-close">' + t('ok') + '</button></div>'); },
    share: function (el) {          /* à la une et dans le fil, le formulaire s'ouvre sous le bouton ; sur un sujet, à sa place */
      var slot = $('share-slot') || el.closest('.slot');
      if (slot.id && slot.firstChild) { slot.innerHTML = ''; return; }
      slot.innerHTML = shareForm(topic && topic.id); slot.className = 'slot'; if (slot.id) window.scrollTo(0, 0); slot.querySelector('input').focus();
    },
    'blog-write': function () {
      var slot = $('write-slot'), f;
      if (slot.firstChild) { slot.innerHTML = ''; return; }
      slot.innerHTML = blogForm(); f = slot.firstChild;
      countLong(f); blogsLeft(f); (f.section.value ? f.title.value ? f.long : f.title : f.section).focus();
    },
    unblog: function () { $('write-slot').innerHTML = ''; },
    about: function (el, v) {
      var f = el.closest('form'), x = f.querySelector('.about').list[v], txt = el.querySelector('small');
      if (!x || el.disabled) return;
      el.disabled = true; txt.textContent = t('opening');
      api('POST', 'topics', { lang: x.lang, title: x.title }).then(function (d) { if (f.isConnected) aboutShow(f, d); }, function (err) { el.disabled = false; txt.textContent = x.desc; oops(err); });
    },
    'town-change': function (el) { el.closest('.town').outerHTML = townForm(); document.querySelector('.town input').focus(); },
    'town-clear': function (el) { el.disabled = true; api('PUT', 'me', { town: null }).then(function (d) { ME = d.account; toast(t('town_cleared')); render(true); }, function (err) { el.disabled = false; oops(err); }); },
    'about-change': function (el) {
      var f = el.closest('form'), box = f.querySelector('.about');
      f.chosen = null; box.outerHTML = aboutField(!f.section); f.about.focus();
      if (f.section) f.section.closest('label').hidden = false;
    },
    'about-open': function (el) {      /* sur la page d'un article partagé sans sujet, par la personne qui l'a partagé */
      var slot = el.closest('.slot'), lead = el.closest('.lead');
      slot.className = 'slot';
      slot.innerHTML = '<form class="form card" data-form="about" data-link="' + lead.getAttribute('data-id') + '">' + aboutField(true) + '<p class="err" role="alert"></p><div class="go"><button class="btn" type="submit">' + t('save') + '</button><button type="button" class="lnk" data-act="about-close">' + t('cancel') + '</button></div></form>';
      slot.querySelector('input').focus();
    },
    'about-close': function (el) { var slot = el.closest('.slot'); slot.className = 'slot opts'; slot.innerHTML = '<button type="button" class="lnk" data-act="about-open">' + t('about_go') + '</button>'; },
    unshare: function (el) { var slot = el.closest('.slot'); if (slot.id) { slot.innerHTML = ''; return; } slot.className = 'slot opts'; slot.innerHTML = shareButton(); },
    rename: function () {
      var slot = main.querySelector('.me .slot');
      slot.innerHTML = slot.firstChild ? '' : '<form class="form" data-form="pseudo"><label>' + t('new_name') + '<input name="pseudo" maxlength="24" autocomplete="off" value="' + esc(ME.pseudo) + '"></label><p class="err" role="alert"></p><div class="go"><button class="btn" type="submit">' + t('save') + '</button></div></form>';
      if (slot.firstChild) slot.querySelector('input').select();
    },
    who: function () { askWho(); },
    signout: function () { api('DELETE', 'session').then(function () { skipForget(true); store(DRAFT, ''); quit('index.html#sign-up'); }, oops); },
    'comm-to': function (el) { location.href = 'communautes.html#u=' + encodeURIComponent(el.getAttribute('data-v').split(/[?#]/)[0]); },
    'delete': function () {
      $('bye').innerHTML = '<div class="card" style="margin-top:10px"><p>' + t('delete_why') + '</p>' + (COMM ? '<p style="margin-top:10px">' + t('comm_del') + ' <a href="communautes.html">' + t('comm_man') + '</a></p>' : '') + '<div class="opts" style="margin:14px 0 0"><button type="button" class="btn danger" data-act="delete-yes">' + t('delete_yes') + '</button><button type="button" class="btn quiet" data-act="delete-no">' + t('cancel') + '</button></div></div>';
      $('bye').scrollIntoView({ block: 'center' });
    },
    'delete-no': function () { $('bye').innerHTML = ''; },
    'delete-yes': function (el) { el.disabled = true; api('DELETE', 'me').then(function () { skipForget(true); store(DRAFT, ''); quit('index.html'); }, function (err) { el.disabled = false; oops(err); }); }
  };
  document.addEventListener('click', function (e) {
    var el = e.target.closest('[data-act]'), box = e.target.closest('.dots');
    document.querySelectorAll('.menu:not([hidden])').forEach(function (m) { if (m.parentNode !== box) { m.hidden = true; m.previousSibling.setAttribute('aria-expanded', 'false'); } });
    if (el && ACTS[el.getAttribute('data-act')]) ACTS[el.getAttribute('data-act')](el, el.getAttribute('data-v'), e);
    el = e.target.closest('a[target="_blank"]'); box = el && el.closest('[data-kind="link"]');
    if (box) openedAdd(box.getAttribute('data-id'));
    el = e.target.closest('[data-lang]');
    if (el) { langSet(el.getAttribute('data-lang')); langKeep(); if (BAL) setBalance(BAL); render(true); }
    if (e.target === $('pop')) {       /* appuyer à côté du message le ferme */
      box = $('pop').getBoundingClientRect();
      if (e.clientX < box.left || e.clientX > box.right || e.clientY < box.top || e.clientY > box.bottom) $('pop').close();
    }
  });

  var FORMS = {
    'deck-comment': function (f) {
      var id = f.getAttribute('data-id');
      return api('POST', 'comments', { kind: 'topic', target: id, text: f.text.value, parent: null }).then(function () {
        $('pop').close(); refreshBalance();
        toast(t('c_done'), t('c_see'), function () { location.hash = 'topic/' + id; });
      });
    },
    comment: function (f) {
      return api('POST', 'comments', { kind: talk.kind, target: talk.target, text: f.text.value, parent: f.getAttribute('data-parent') || null }).then(function (d) {
        closeWrite(f);
        refreshBalance();
        return thread().then(function () {      /* on montre à la personne ce qu'elle vient d'écrire */
          var mine = main.querySelector('.post[data-id="' + d.id + '"]');
          if (mine) { mine.classList.add('new'); mine.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); }
        });
      });
    },
    share: function (f) {
      var from = f.getAttribute('data-topic'), early = !f.querySelector('.look').children.length || !!f.querySelector('.look>p:only-child');
      if (!f.chosen && f.about && f.about.value.trim()) return Promise.reject({ error: 'about' });      /* un sujet tapé mais pas choisi */
      return look(f, true).then(function () {
        if (f.known) { location.hash = 'link/' + f.known; return null; }
        var field = f.querySelector('[name=title]');
        if (early && field) { field.focus(); return null; }       /* le titre vient d'apparaître : la personne le vérifie d'abord */
        return api('POST', 'links', { url: f.url.value, title: field ? field.value : '', topic: from || f.chosen && f.chosen.id || null, section: from || f.chosen ? null : f.section.value });
      }).then(function (d) {
        if (!d) return;
        toast(t(d.new ? 'shared' : 'known')); refreshBalance(); readAgain();
        if (d.new && AI) readTitles(d.id, 1);
        if (from && d.new) return topicBody();
        location.hash = 'link/' + d.id;
      });
    },
    about: function (f) {
      if (!f.chosen) return Promise.reject({ error: 'about' });
      return api('PUT', 'links/' + f.getAttribute('data-link'), { topic: f.chosen.id }).then(function () { toast(t('about_done')); render(true); });
    },
    blog: function (f) {
      return api('POST', 'blogs', { title: f.title.value, text: f.long.value, section: f.section.value }).then(function (d) {
        store(DRAFT, ''); toast(t('blogged')); refreshBalance();
        location.hash = 'blog/' + d.id;
      });
    },
    why: function (f) {
      var picked = [].map.call(f.querySelectorAll('[name=i]:checked'), function (b) { return b.value; });
      return whySaid(picked).then(function (d) { if (d && picked.length) othersPopup(d, picked); else $('pop').close(); });
    },
    'fab-open': function (f) {
      return api('POST', 'fabrique', { theme: f.theme.value, title: f.title.value, text: f.body.value }).then(function (d) { toast(t('fab_open_ok')); location.hash = 'fabrique/' + d.id; });
    },
    fab: function (f) {
      var after = f.getAttribute('data-after');
      return api('POST', 'fabrique', { text: f.body.value, of: f.getAttribute('data-of'), idea: f.getAttribute('data-k') === 'fab_put', after: after || null }).then(function (d) { toast(t(f.getAttribute('data-k') + '_ok')); if (after) location.hash = 'fabrique/' + d.id; else render(true); });
    },
    feedback: function (f) {
      var picked = f.querySelector('[name=kind]:checked');
      if (!picked) return Promise.reject({ error: 'kind' });
      return api('POST', 'feedback', { kind: picked.value, text: f.body.value }).then(function () {
        f.outerHTML = '<div class="empty" id="fb-ok" tabindex="-1"><p><b>' + t('fb_ok') + '</b></p><p>' + t('fb_ok2') + '</p><p style="margin-top:14px"><button type="button" class="btn quiet" data-act="retry">' + t('fb_more') + '</button></p></div>';
        $('fb-ok').focus();
      });
    },
    town: function (f) {
      var code = !f.towns || !f.towns.length ? '' : f.towns.length === 1 ? f.towns[0].code : f.code.value;
      if (f.zip.value.length !== 5) return Promise.reject({ error: 'zip' });
      if (!f.towns) { f.wait = true; townFind(f); return Promise.resolve(); }
      if (!f.towns.length) { f.zip.focus(); return Promise.resolve(); }      /* « aucune commune » est déjà écrit */
      if (!code) return Promise.reject({ error: 'town' });
      return api('PUT', 'me', { town: { zip: f.zip.value, code: code } }).then(function (d) { ME = d.account; toast(t('town_saved')); render(true); });
    },
    'welcome-name': function (f) {
      return api('PUT', 'me', { pseudo: f.pseudo.value }).then(function (d) { ME = d.account; if (BAL) setBalance(BAL); toast(t('renamed')); welcome(1); });
    },
    pseudo: function (f) { return api('PUT', 'me', { pseudo: f.pseudo.value }).then(function (d) { ME = d.account; if (BAL) setBalance(BAL); toast(t('renamed')); render(true); }); }
  };
  document.addEventListener('focusin', function (e) {      /* un lecteur qui veut écrire : les trois questions d'abord, avant qu'il ait tapé son texte */
    var f = e.target.form, name = f && f.getAttribute('data-form');
    if (ME && !ME.complete && name && name !== 'pseudo' && name !== 'feedback' && name !== 'why') askWho();
  });
  document.addEventListener('submit', function (e) {
    var f = e.target, b = f.querySelector('[type=submit]');
    if (!FORMS[f.getAttribute('data-form')]) return;
    e.preventDefault();
    if (b.disabled) return;
    b.disabled = true; f.querySelector('.err').textContent = '';
    FORMS[f.getAttribute('data-form')](f).then(function () { b.disabled = false; }, function (err) { b.disabled = false; f.querySelector('.err').textContent = message(err); });
  });
  document.addEventListener('keydown', function (e) {      /* « Entrée » dans la recherche d'un sujet range le clavier ; il n'envoie pas le formulaire */
    if (e.key === 'Enter' && e.target.name === 'about') { e.preventDefault(); e.target.blur(); }
  });
  document.addEventListener('input', function (e) {
    if (e.target.id === 'q') { S.q = e.target.value; find(); }
    if (e.target.id === 'evo-at') evoMove(e.target);
    if (e.target.classList.contains('md-q')) mediasFind(e.target.value);
    if (e.target.hasAttribute('data-pf-q')) { PFQ[e.target.getAttribute('data-pf-q')] = { q: e.target.value }; pfFind(e.target.getAttribute('data-pf-q')); }
    if (e.target.name === 'url') { var f = e.target.form; clearTimeout(f.timer); f.timer = setTimeout(function () { look(f).catch(function () {}); }, e.inputType === 'insertFromPaste' ? 0 : 600); }
    if (e.target.name === 'about') aboutFind(e.target.form);
    if (e.target.name === 'zip') townFind(e.target.form);
    if (e.target.form && e.target.form.getAttribute('data-form') === 'blog') { keepDraft(e.target.form); countLong(e.target.form); }
    if (e.target.name === 'text') { grow(e.target); e.target.form.querySelector('[data-count]').textContent = e.target.value.length > MAX_TEXT - 200 ? num(e.target.value.length) + ' / ' + num(MAX_TEXT) : ''; }
  });
  /* Pendant qu'on écrit sur un téléphone, le menu du bas laisse la place au clavier (app.css, body.writing) */
  document.addEventListener('focusin', function (e) { if (e.target.name === 'text') { e.target.form.classList.add('open'); document.body.className = e.target.form.matches('.dock') ? 'writing' : 'writing replying'; } });
  document.addEventListener('focusout', function (e) {
    var f = e.target.form;
    if (e.target.name !== 'text') return;
    setTimeout(function () {
      if (document.activeElement && document.activeElement.name === 'text') return;
      document.body.className = '';
      if (f.matches('.dock') && !f.text.value) closeWrite(f);
    }, 150);
  });
  if (window.visualViewport) {
    var keyboard = function () { document.documentElement.style.setProperty('--kb', Math.max(0, Math.round(window.innerHeight - visualViewport.height - visualViewport.offsetTop)) + 'px'); };
    visualViewport.addEventListener('resize', keyboard); visualViewport.addEventListener('scroll', keyboard);
  }
  /* Sur la Une, glisser le doigt de côté ouvre le fil voisin de l'en-tête. Le geste doit être net (plus large que haut, et court) ; il laisse
     tranquilles le bord de l'écran (le retour du navigateur), une ligne qui défile déjà de côté, un champ, un menu ou une fenêtre ouverte. */
  (function () {
    var from = null;
    function aside(el) { for (; el && el !== document.body; el = el.parentElement) if (el.scrollWidth > el.clientWidth + 4 && /auto|scroll/.test(getComputedStyle(el).overflowX)) return true; return false; }
    document.addEventListener('touchstart', function (e) {
      var p = e.touches[0], el = e.target;
      from = null;
      if (e.touches.length !== 1 || $('feeds').hidden || document.querySelector('dialog[open], .menu:not([hidden])')) return;
      if (p.clientX < 24 || p.clientX > innerWidth - 24 || !el.closest || el.closest('input, textarea, select, [contenteditable]') || aside(el)) return;
      if ([].some.call(main.querySelectorAll('input[type=text], input[type=url], textarea'), function (i) { return i.value; })) return;          /* un lien ou un texte est en train d'être écrit : il ne se perd pas */
      from = { x: p.clientX, y: p.clientY, at: Date.now() };
    }, { passive: true });
    document.addEventListener('touchmove', function (e) { if (e.touches.length > 1) from = null; }, { passive: true });
    document.addEventListener('touchcancel', function () { from = null; }, { passive: true });
    document.addEventListener('touchend', function (e) {
      var p = e.changedTouches[0], dx, dy, was = from;
      from = null;
      if (!was) return;
      dx = p.clientX - was.x; dy = p.clientY - was.y;
      if (Math.abs(dx) >= 64 && Math.abs(dx) > 2.2 * Math.abs(dy) && Date.now() - was.at < 700) feedStep(dx < 0 ? 1 : -1);
    }, { passive: true });
  })();
  document.addEventListener('error', function (e) {   /* une photo retirée par le journal ne laisse pas de trou : l'article s'affiche sans image */
    var img = e.target, card = img.className === 'shot' && img.closest('.ncard');
    if (img.tagName === 'IMG' && img.closest('.hm')) { img.remove(); return; }          /* sur la carte : la case garde son nom et son chiffre */
    if (img.className !== 'shot') return;
    if (card) card.classList.add('nopic');
    (img.closest('.n-pic') || img).remove();
  }, true);
  document.addEventListener('change', function (e) {
    if (e.target.nodeName === 'SELECT' && e.target.closest('.pick')) e.target.closest('.pick').firstChild.textContent = e.target.options[e.target.selectedIndex].text;
    if (e.target.name === 'section') { if (e.target.form.getAttribute('data-form') === 'blog') { keepDraft(e.target.form); blogsLeft(e.target.form); } else articlesLeft(e.target.form); }
    if (e.target.id === 'wl') { S.wiki = e.target.value; store('opidia-wiki', S.wiki); $('found-list').innerHTML = ''; find(); }
    if ((e.target.id === 'pl-land' || e.target.id === 'pf-first') && e.target.value) pileSet({ country: e.target.value });
    if (e.target.id === 'th-land' && e.target.value) thSet({ land: e.target.value });
    if (e.target.id === 'nw-sec') { S.sec = e.target.value; render(true); }
    if (e.target.id === 'heat-th') { S.heat = e.target.value; render(true); }
    if (e.target.id === 'pf-order') { var o = { order: PILE.order, rules: PILE.rules }; orderSet(o, e.target.value); pileSet(o); }
    if (e.target.id === 'so') { S.sort = e.target.value; refreshBoard(); }
    if (e.target.id === 'role') goRole(e.target.value);
    if (e.target.id === 'life') { S.life = e.target.value; refreshBoard(); }
    if (e.target.id === 'rk-land') { S.land = e.target.value; refreshBoard(); }
  });

  /* ------------------------------------------------------------ au départ */
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  /* La langue : le français, sauf choix contraire. Un choix se garde sur l'appareil et dans le compte (server/accounts.py, set_lang), pour le retrouver sur
     un autre appareil. « opidia-lang-compte » : ce que le compte disait la dernière fois. Un choix fait depuis, ici ou sur la page des communautés, passe devant. */
  function langSet(lang) { LANG = lang === 'en' ? 'en' : 'fr'; document.documentElement.lang = LANG; }
  function langKeep() { store('opidia-lang', LANG); if (ME) api('PUT', 'me/lang', { lang: LANG }).then(function () { store('opidia-lang-compte', LANG); }, function () {}); }
  function langStart() {
    var here = load('opidia-lang'), last = load('opidia-lang-compte');
    if (here && here !== last && (last || !ME.lang)) langKeep();
    else if (ME.lang) { if (ME.lang !== LANG) { langSet(ME.lang); tabs(); } store('opidia-lang', LANG); store('opidia-lang-compte', LANG); }
  }
  langSet(load('opidia-lang'));
  S.wiki = load('opidia-wiki') || LANG;
  if (load('opidia-kind') === 'things') S.kind = 'things';
  if (!WIKIS.some(function (w) { return w[0] === S.wiki; })) S.wiki = LANG;
  tabs();
  function start() {
    api('GET', 'me').then(function (d) {
      PHASE = d.phase || 'test'; COMM = !!d.communautes;
      if (!d.account || (!d.account.complete && PHASE === 'test')) { signIn(); return; }
      ME = d.account; langStart();
      if (d.myia && window.OpidiaMyIA) myiaStart();
      skipStart(); flowStart(); FAB = d.fabrique || 0; AI = +d.ai || 0; savedSet(d.saved || []); tabs(); setBalance(d.balance);
      ACTS.retry = function () { render(); };
      render();
      if (!ME.welcomed) welcome(0); else if (ME.ask_why) askWhy();
      window.addEventListener('hashchange', function () { render(); });
    }, function (err) {
      ACTS.retry = start;
      main.innerHTML = '<div class="empty"><p>' + esc(message(err)) + '</p><p style="margin-top:12px"><button type="button" class="btn quiet" data-act="retry">' + t('retry') + '</button></p></div>';
    });
  }
  start();
})();
