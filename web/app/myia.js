/* MyIA : l'écran. Le calcul est sur le serveur (server/myia.py et server/conseil.py) ; ici, les questions, les cartes et les retours.

   CINQ PORTES, QUATRE ENTRÉES. Regarder (au cinéma ou chez soi), lire, écouter, sortir à Paris. Chaque porte a sa demande (D.ask) et sa séance (T[porte]) ;
   les goûts choisis (T.refs) et ce qu'on a déjà vu (T.gone) valent pour toutes.

   CE QUI RESTE SUR L'APPAREIL. La séance (les gestes, les envies, les références choisies, un sujet cherché) vit dans cet onglet et part avec lui (T). La
   demande (jour, prix, durée, quartier), les budgets et les idées gardées restent dans ce navigateur, pour ce compte (D), et s'effacent à la déconnexion.
   À chaque demande, le serveur reçoit la séance, répond, et n'en garde rien.
   LES PREMIÈRES CARTES (server/depart.py) se notent une fois, à la première ouverture, avec la carte et le geste de « Noter ». Leurs réponses (D.first) restent aussi
   dans ce navigateur et partent avec chaque demande, comme des références choisies.
   Un texte collé depuis un autre assistant n'est jamais envoyé : il est lu ici, comme du simple texte, et les noms sont cherchés dans un index déjà sur
   l'appareil. Seuls partent les numéros des pages que la personne a confirmées.
   Rien de ce qu'on fait ici n'est une note d'Opidia. */
(function () {
  'use strict';
  var STR = {
    title: ['MyIA', 'MyAI'], ask_t: ['Que voulez-vous faire ?', 'What would you like to do?'], wait: ['MyIA cherche…', 'MyAI is looking…'],
    regarder: ['Regarder', 'Watch'], lire: ['Lire', 'Read'], ecouter: ['Écouter', 'Listen'], sortir: ['Sortir à Paris', 'Go out in Paris'], sortir_s: ['Sortir', 'Go out'], cinema: ['Au cinéma', 'At the cinema'], maison: ['Chez moi', 'At home'], cinema_s: ['Cinéma', 'Cinema'],
    regarder_i: ['Cinéma ou chez vous', 'Cinema or at home'], lire_i: ['Roman, essai, BD', 'Novel, essay, comics'], ecouter_i: ['Podcast, livre audio', 'Podcast, audiobook'], sortir_i: ['Expo, concert, théâtre', 'Exhibition, concert, play'],
    f_lire: ['Quelle lecture ?', 'What kind of read?'], f_ecouter: ['Quel format ?', 'What format?'], f_maison: ['Quel programme ?', 'What kind of programme?'], f_cinema: ['Quels films ?', 'Which films?'], any_f: ['Peu importe', 'Any'], any_lire: ['Surprenez-moi', 'Surprise me'], all_lire: ['Toutes lectures', 'Any read'], all_f: ['Tous formats', 'Any format'],
    kd_nouveau: ['Nouveautés', 'New releases'], kd_affiche: ["À l'affiche", 'Now showing'], kd_reprise: ['Reprises', 'Back on screen'], kd_film: ['Film', 'Film'], kd_serie: ['Série', 'Series'], kd_docu: ['Documentaire', 'Documentary'], kd_autre: ['Autre', 'Other'], kd_roman: ['Roman', 'Novel'], kd_essai: ['Essai', 'Non-fiction'], kd_bd: ['BD', 'Comics'],
    kd_podcast: ['Podcast', 'Podcast'], kd_entretien: ['Entretien', 'Interview'], kd_cours: ['Conférence', 'Lecture'], kd_fiction: ['Fiction', 'Fiction'], kd_audio: ['Livre audio', 'Audiobook'],
    version: ['Version', 'Version'], vo: ['VO', 'Original'], vf: ['VF', 'French'], any_v: ['VO ou VF', 'Any version'], where_t: ['Où pouvez-vous regarder ?', 'Where can you watch?'], w_gratuit: ['Gratuit', 'Free'], w_abos: ['Mes abonnements', 'My subscriptions'], w_location: ['Location', 'Rental'],
    words: ['Un sujet à comprendre ?', 'A subject to understand?'], words_p: ['Ex. : intelligence artificielle', 'E.g. artificial intelligence'], words_i: ["MyIA cherche ces mots dans les titres. Ce qu'elle trouve est tiré au sort, puis classé comme le reste, sans tri selon les opinions des auteurs.", 'MyAI looks for these words in titles. What it finds is drawn at random, then ranked like the rest, without sorting by the authors’ opinions.'], words_j: ["Votre sujet sert à cette recherche. Il n'est pas gardé.", 'Your subject is used for this search. It is not kept.'],
    when: ['Quand ?', 'When?'], today: ["Aujourd'hui", 'Today'], tomorrow: ['Demain', 'Tomorrow'], weekend: ['Ce week-end', 'This weekend'], week: ['7 jours', '7 days'], any_day: ['Peu importe', 'Any day'], a_day: ['Un autre jour', 'Another day'],
    price: ['Prix par personne', 'Price per person'], free: ['Gratuit', 'Free'], upto: ["Jusqu'à {0} €", 'Up to €{0}'], euros: ['{0} €', '€{0}'], any: ['Peu importe', 'Any'], any_price: ['Tous prix', 'Any price'], any_long: ['Toute durée', 'Any length'], left_b: ['reste de votre budget', 'left in your budget'],
    long: ['Combien de temps avez-vous ?', 'How much time do you have?'], mins: ['{0} min', '{0} min'], hours: ['{0} h', '{0} h'], hm: ['{0} h {1}', '{0} h {1}'],
    more: ['Plus de choix', 'More options'], part: ['Moment de la journée', 'Time of day'], morning: ['Matin', 'Morning'], afternoon: ['Après-midi', 'Afternoon'], evening: ['Soir', 'Evening'], night: ['Après 20 h', 'After 8 pm'],
    near: ['Autour de', 'Around'], all_paris: ['Tout Paris', 'All of Paris'], ward: ['Paris {0}', 'Paris {0}'], km: ['{0} km', '{0} km'], child: ['Accessible à partir de quel âge ?', 'Suitable from what age?'], adults: ['Sans enfant', 'No children'], age_0: ['Moins de 1 an', 'Under 1'], age_1: ['{0} an', '{0} year old'], age_n: ['{0} ans', '{0} years old'],
    pmr: ['Accessible en fauteuil', 'Wheelchair access'], lsf: ['Langue des signes', 'Sign language'], nobook: ['Sans réservation', 'No booking'],
    from_t: ['Partir de', 'Start from'], from_notes: ['Mes notes', 'My ratings'], from_news: ['Mes ▲', 'My ▲'], none_known: ["Rien à reprendre pour l'instant.", 'Nothing to pick up for now.'],
    from_i: ["MyIA ne lit rien sans votre accord. « Mes notes » : vos 12 dernières notes de culture et de loisirs, et vos centres d'intérêt. « Mes ▲ » : vos ▲ des 7 derniers jours sur des articles de culture.", 'MyAI reads nothing without your permission. “My ratings”: your last 12 ratings on culture and leisure, and your interests. “My ▲”: your ▲ from the last 7 days on culture articles.'],
    from_j: ['Jamais la politique, la société, la religion ou la santé. Vous pouvez éteindre à tout moment.', 'Never politics, society, religion or health. You can switch it off at any time.'],
    go: ['Voir mes idées', 'See my ideas'], refine: ['Affiner', 'Refine'], settings: ['Réglages de MyIA', 'MyAI settings'], undo: ['Annuler', 'Undo'], yes: ['Oui', 'Yes'], no: ['Non', 'No'], pass: ['Passer', 'Skip'], remove: ['Retirer {0}', 'Remove {0}'],
    tempt: ['Garder', 'Save'], tempted: ['Gardée', 'Saved'], other: ['Autre idée', 'Other idea'], why: ['Pourquoi ?', 'Why?'], like_this: ['Plus comme ça', 'More like this'], liked_ok: ['Les autres idées en tiennent compte.', 'The other ideas take it into account.'], liked_no: ["Rien d'assez proche ici. Les prochaines idées en tiendront compte.", 'Nothing close enough here. The next ideas will take it into account.'], held_ok: ['Dans vos idées gardées.', 'In your saved ideas.'],
    r_envie: ['Votre envie', 'Your wish'], r_proche: ['Proche de {0}', 'Close to {0}'], r_gout: ["D'après vos goûts", 'Based on your tastes'], r_moment: ['Convient à votre demande', 'Fits your request'], r_decouverte: ['Découverte', 'Discovery'], r_musique: ['Association musicale externe', 'External music association'], r_opidia: ["Avis agrégés d'Opidia", 'Aggregated Opidia opinions'],
    b_note: ['{0}, que vous avez noté', '{0}, which you rated'], b_news: ['{0}, un article que vous avez soutenu', '{0}, an article you backed'], b_grid: ['{0}, que vous avez choisi', '{0}, which you chose'], b_import: ['{0}, que vous avez dit aimer', '{0}, which you said you like'], b_choice: ["{0}, dans vos centres d'intérêt", '{0}, one of your interests'], b_lived: ['{0}, que vous avez aimé', '{0}, which you enjoyed'], near_t: ['proche de « {0} »', 'close to “{0}”'], near_x: ['{0}, comme « {1} »', '{0}, like “{1}”'],
    by_cinema: ['un film de {0}', 'a film by {0}'], by_maison: ['de {0}', 'by {0}'], by_lire: ['écrit par {0}', 'written by {0}'], by_ecouter: ['avec {0}', 'with {0}'], by_sortir: ['de {0}', 'by {0}'], by_joue: ['avec {0}', 'with {0}'], by_sujet: ['autour de {0}', 'about {0}'], by_influence: ['cite {0}', 'mentions {0}'], by_hommage: ['hommage à {0}', 'a tribute to {0}'], by_adapte: ["tiré d'un livre", 'based on a book'],
    b_envie: ['{0}, votre envie du moment', '{0}, your wish for now'], b_moment: ["Elle convient à votre demande. Vos goûts n'ont pas joué ici.", 'It fits your request. Your tastes played no part here.'], b_proche: ['Rien ici ne porte ce nom. Ce qui les rapproche : {0}.', 'Nothing here bears that name. What they share: {0}.'], b_new: ['Elle sort de vos goûts habituels, pour changer.', 'It is outside your usual tastes, for a change.'], b_musique: ['Souvent écoutés par les mêmes personnes : {0} et {1}.', 'Often listened to by the same people: {0} and {1}.'], b_opidia: ['Souvent aimés par les mêmes membres : {0} et {1}.', 'Often liked by the same members: {0} and {1}.'], b_musique_o: ["D'après des écoutes publiques, hors d'Opidia (ListenBrainz). Personne n'est nommé.", 'From public listening data, outside Opidia (ListenBrainz). Nobody is named.'], b_opidia_o: ["D'après les goûts réunis des membres. Personne n'est nommé.", 'From the pooled tastes of members. Nobody is named.'],
    ignore: ['Ignorer', 'Ignore'], ignored: ['{0} ne compte plus pour cette séance.', '{0} no longer counts for this session.'], fix: ['Plus ou moins, pour cette fois', 'More or less, for now'], less: ['Moins', 'Less'], plus: ['Plus', 'More'], less_of: ['Moins : {0}', 'Less: {0}'], more_of: ['Plus : {0}', 'More: {0}'], sheet: ['La fiche', 'Details'],
    seen: ['Déjà vu', 'Already seen'], heard: ['Déjà écouté', 'Already heard'], had_read: ['Déjà lu', 'Already read'], dear: ['Trop cher', 'Too expensive'], far: ['Trop loin', 'Too far'], late: ['Trop tard', 'Too late'], longer: ['Trop long', 'Too long'], tried: ["J'ai essayé", 'I tried it'], why_not: ['« {0} » retirée. Une raison ?', '“{0}” removed. A reason?'], what_like: ['Ce qui vous plaît, si vous voulez', 'What you like about it, if you wish'],
    new_cap: ['Quel prix au plus ?', 'What price at most?'], new_far: ['Autour de quel arrondissement ?', 'Around which arrondissement?'], new_late: ['Commencer au plus tard à', 'Start no later than'], new_long: ['Quelle durée au plus ?', 'How long at most?'], ok: ["C'est noté.", 'Got it.'], seen_ok: ['Écartée pour cette séance.', 'Set aside for this session.'], seen_kept: ["MyIA s'en souviendra.", 'MyAI will remember.'], keep: ["S'en souvenir", 'Remember it'],
    book_must: ['Réservation obligatoire', 'Booking required'], book_should: ['Réservation conseillée', 'Booking advised'], book_no: ['Sans réservation', 'No booking'], no_price: ['Prix non indiqué', 'Price not given'], from_price: ['À partir de {0} €', 'From €{0}'], price_two: ['{0} €, réduit {1} €', '€{0}, reduced €{1}'], price_some: ['{0} €, gratuit pour certains', '€{0}, free for some'], conso: ['Entrée libre, consommation à prévoir', 'Free entry, a drink is expected'], condition: ['Gratuit sous condition', 'Free under conditions'],
    from_age: ['Dès {0} ans', 'From age {0}'], to_age: ["Jusqu'à {0} ans", 'Up to age {0}'], grown: ['Pour adultes', 'For adults'], more_1: ['et un autre jour', 'and one other day'], more_n: ['et {0} autres jours', 'and {0} other days'], until: ["jusqu'au {0}", 'until {0}'], hour_no: ['horaire à vérifier', 'time to be checked'], away: ['à {0} km environ', 'about {0} km away'], away_0: ['à moins de 1 km', 'less than 1 km away'], pd: ['Domaine public', 'Public domain'], in_fr: ['En français', 'In French'],
    tonight: ['ce soir', 'tonight'], about: ['vers {0}', 'about {0}'], v_vost: ['VOST', 'original, French subtitles'], v_vo: ['VO', 'original version'], v_vf: ['VF', 'in French'], v_fr: ['VO française', 'French original'], v_vfst: ['VF sous-titrée', 'in French, subtitled'], v_sme: ['VF, sous-titres pour sourds', 'in French, captioned'], times_1: ['{0} autre horaire', '{0} other time'], times_n: ['{0} autres horaires', '{0} other times'], times_all: ['Tous les horaires sur MesSeances', 'All times on MesSeances'],
    free_on: ['Gratuit sur {0}', 'Free on {0}'], until_h: ["jusqu'à {0}", 'until {0}'], tv_on: ['{0}, à la télé sur {1}', '{0}, on TV on {1}'], dvd_1: ['En DVD dans une bibliothèque de Paris', 'On DVD in one Paris library'], dvd_n: ['En DVD dans {0} bibliothèques de Paris', 'On DVD in {0} Paris libraries'], lib_1: ['Dans une bibliothèque de Paris', 'In one Paris library'], lib_n: ['Dans {0} bibliothèques de Paris', 'In {0} Paris libraries'],
    pages: ['{0} pages', '{0} pages'], eps: ['{0} épisodes de {1}', '{0} episodes of {1}'], eps_0: ['{0} épisodes', '{0} episodes'], ep: ['Épisode {0} sur {1}', 'Episode {0} of {1}'], ep_0: ['Épisode {0}', 'Episode {0}'], whole: ['{0} en tout', '{0} in all'], long_no: ['Durée non indiquée', 'Length not given'], chapter: ['1er chapitre, {0}', '1st chapter, {0}'], book_long: ['(livre entier : {0})', '(whole book: {0})'], chapter_go: ['Écouter le 1er chapitre ({0})', 'Listen to the 1st chapter ({0})'], rated: ['Déconseillé aux moins de {0} ans', 'Not suitable under {0}'], orig: ['Titre original : {0}', 'Original title: {0}'],
    book: ['Réserver', 'Book'], see: ['Voir la fiche', 'See details'], listen: ['Écouter', 'Listen'], showing: ['Voir la séance', 'See the screening'], watch: ['Regarder', 'Watch'], live: ['Voir le direct', 'Watch live'], check: ['Vérifier où le voir', 'Check where to watch'], book_go: ['Découvrir le livre', 'Discover the book'], share: ['Proposer à un proche', 'Suggest to a friend'], share_s: ['Proposer', 'Suggest'], copied: ['Lien copié', 'Link copied'],
    three: ['Trois autres idées', 'Three other ideas'], surprise: ['Surprenez-moi', 'Surprise me'], none: ["Aucune idée ne convient à cette demande.", 'No idea fits this request.'], ask_again: ['Changer ma demande', 'Change my request'], few: ["Pas d'autre idée pour cette demande.", 'No other idea for this request.'],
    no_cinema: ["Aucun film à l'affiche autour de « {0} ».", 'No film showing about “{0}”.'], no_maison: ['Rien à regarder autour de « {0} ».', 'Nothing to watch about “{0}”.'], no_lire: ['Aucun livre trouvé autour de « {0} ».', 'No book found about “{0}”.'], no_ecouter: ['Rien à écouter autour de « {0} ».', 'Nothing to listen to about “{0}”.'], close_1: ['Voir une idée proche', 'See one close idea'], close_n: ['Voir des idées proches ({0})', 'See close ideas ({0})'],
    service: ["MyIA ne sait pas encore vérifier les abonnements ni les locations. Voici ce qui est gratuit, et vérifié.", 'MyAI cannot check subscriptions or rentals yet. Here is what is free, and checked.'], service_go: ['Voir aussi des titres à vérifier', 'Also see titles to check'],
    x_prix: ["Jusqu'à {0} €", 'Up to €{0}'], x_loin: ["Jusqu'à {0} km", 'Up to {0} km'], x_jour: ['Un autre jour', 'Another day'], x_heure: ['À toute heure', 'At any time'], x_reservation: ['Avec réservation', 'With booking'], x_duree: ["Jusqu'à {0}", 'Up to {0}'], x_version: ['VO ou VF', 'Any version'], x_service: ['Même à vérifier', 'Even to be checked'], x_format: ['Tous formats', 'Any format'], x_envies: ['Sans mes envies', 'Without my wishes'], ideas_1: ['{0} idée', '{0} idea'], ideas_n: ['{0} idées', '{0} ideas'],
    hint: ["Moins de « {0} » aujourd'hui ?", 'Less “{0}” today?'], q_taste: ['{0}, ça vous dit ?', '{0}, does that appeal?'], q_side: ["{0} : l'œuvre, l'histoire, ou les deux ?", '{0}: the work, the story, or both?'], side_oeuvre: ["L'œuvre", 'The work'], side_histoire: ["L'histoire", 'The story'], side_deux: ['Les deux', 'Both'], not_today: ["Pas aujourd'hui", 'Not today'],
    d_t: ["Vos goûts d'abord", 'Your tastes first'], d_i: ["Notez ce que vous connaissez, comme dans « Noter ». MyIA part de là pour ses premières idées.", 'Rate what you know, as in “Rate”. MyAI starts from there for its first ideas.'], d_j: ["Ces réponses servent à MyIA seulement. Elles ne comptent pas dans les résultats d'Opidia.", 'These answers are for MyAI only. They do not count in the Opidia results.'], d_k: ["Elles restent dans ce navigateur, qui les envoie avec chaque demande. Le serveur ne les garde pas. Elles s'effacent à la déconnexion, ou avec « Tout effacer ».", 'They stay in this browser, which sends them with each request. The server does not keep them. They are erased when you sign out, or with “Erase everything”.'],
    d_end: ['Terminer', 'Finish'], d_ok: ["C'est noté. MyIA part de là.", 'Got it. MyAI starts from there.'], set_first: ['Mes premières cartes', 'My first cards'], d_n: ['{0} réponses servent à MyIA.', '{0} answers are used by MyAI.'], d_1: ['1 réponse sert à MyIA.', '1 answer is used by MyAI.'], d_0: ["Aucune réponse pour l'instant.", 'No answers yet.'], d_more: ["Noter d'autres cartes", 'Rate more cards'],
    ph: ['Photo : {0}', 'Photo: {0}'], ph_who: ['Sur la photo : {0}', 'In the photo: {0}'], clip: ['Bande-annonce', 'Trailer'], clip_a: ['Regarder la bande-annonce de {0} sur YouTube', 'Watch the trailer of {0} on YouTube'],
    told: ['Texte : {0}', 'Text: {0}'], told_free: [', sous licence libre', ', under a free licence'], tell: ['Lire le résumé', 'Read the summary'],
    wishes: ['Envies du moment', 'Wishes for now'], twelve: ['Douze références', 'Twelve references'], twelve_i: ["Choisissez-en jusqu'à trois, ou aucune. Un simple choix est une envie pour cette fois. Vous pouvez préciser avec −10, −3, 0, +3 ou +10.", 'Choose up to three, or none. A simple choice is a wish for this time. You can be more precise with −10, −3, 0, +3 or +10.'], private_i: ["Rien n'est ajouté à vos notes ni aux résultats d'Opidia. Ces choix restent dans cet onglet.", 'Nothing is added to your ratings or to the Opidia results. These choices stay in this tab.'], three_max: ['Trois références au plus.', 'Three references at most.'], six_max: ['Six envies au plus.', 'Six wishes at most.'],
    find: ['Nom, œuvre ou genre', 'Name, work or genre'], find_none: ['Rien trouvé.', 'Nothing found.'], precise: ['Préciser', 'Be precise'], dunno: ['Je ne connais pas', 'I do not know it'], only_wish: ['Juste une envie', 'Just a wish'],
    imp: ['Retrouver mes goûts avec mon IA', 'Find my tastes with my AI'], imp_1: ['Copiez cette demande et donnez-la à votre assistant habituel.', 'Copy this request and give it to your usual assistant.'], imp_copy: ['Copier la demande', 'Copy the request'], imp_read: ['Lire la demande', 'Read the request'], imp_ok: ['Demande copiée', 'Request copied'], imp_2: ['Collez sa réponse.', 'Paste its answer.'], imp_3: ['Votre texte reste sur cet appareil. Seuls vos choix sont envoyés.', 'Your text stays on this device. Only your choices are sent.'], imp_go: ['Relire', 'Review'], imp_0: ['Aucune référence reconnue. Vous pouvez continuer sans, ou chercher un nom.', 'No reference recognised. You can go on without it, or search a name.'], imp_t: ['Relisez et choisissez', 'Review and choose'], imp_s: ["Rien n'est retenu sans votre choix.", 'Nothing is kept without your choice.'],
    like: ["J'aime", 'I like'], seek: ['À découvrir', 'To discover'], skip: ['Ignorer', 'Ignore'], which: ['Laquelle ?', 'Which one?'], not_found: ['Pas trouvée. Cherchez-la :', 'Not found. Search for it:'], odd: ['La page trouvée est « {0} ». Votre ligne parle de « {1} ».', 'The page found is “{0}”. Your line says “{1}”.'], imp_use: ['Utiliser mes choix', 'Use my choices'], imp_no: ['Continuer sans', 'Go on without'], change: ['Changer', 'Change'],
    list_t: ['Mes idées gardées', 'My saved ideas'], list_all: ['Tout voir ({0})', 'See all ({0})'], did_sortir: ["J'y étais", 'I went'], did_cinema: ["Je l'ai vu", 'I saw it'], did_maison: ["Je l'ai vu", 'I saw it'], did_lire: ["Je l'ai lu", 'I read it'], did_ecouter: ["Je l'ai écouté", 'I listened'], ask_sortir: ['Vous y étiez ?', 'Did you go?'], ask_cinema: ["L'avez-vous vu ?", 'Did you see it?'], over: ["N'est plus en ligne sur {0}", 'No longer online on {0}'], worth: ['Est-ce que cela en valait la peine ?', 'Was it worth it?'], mid: ['Moyen', 'So-so'], found_t: ["Comment l'avez-vous trouvée ?", 'How did you find it?'], found: ['Découverte grâce à MyIA', 'Discovered through MyAI'], knew: ['Je la connaissais déjà', 'I already knew it'], found_x: ['Je ne sais pas', 'I do not know'], liked_what: ['Ce qui vous a plu', 'What you liked'], thanks: ['Merci. Ce retour reste privé.', 'Thank you. This stays private.'], done: ['Terminer', 'Finish'],
    mem_t: ['Se souvenir de mes retours ?', 'Remember my feedback?'], mem_1: ['Ce que vous avez déjà vu ne reviendra plus. Ce que vous avez aimé comptera pour la suite.', 'What you have already seen will not come back. What you enjoyed will count next time.'], mem_2: ['Vous pouvez tout effacer dans les réglages de MyIA.', 'You can erase everything in the MyAI settings.'], mem_go: ['Allumer la mémoire', 'Switch on the memory'],
    first_1: ["MyIA lit l'agenda de Paris pour la première fois. Encore un instant.", 'MyAI is reading the Paris listings for the first time. One moment.'], first_2: ["L'agenda de la Ville de Paris ne répond pas. Réessayez dans dix minutes.", 'The City of Paris listings are not responding. Try again in ten minutes.'], read_on: ['lu {0}', 'read {0}'], how: ['Comment MyIA choisit', 'How MyAI chooses'], advice: ['Ce sont des conseils, pas de la pub.', 'This is advice, not ads.'],
    how_1: ["D'abord vos limites : le jour, la durée, le prix, le lieu. Ce qui ne convient pas est écarté.", 'First your limits: day, length, price, place. What does not fit is set aside.'], how_2: ["Puis ce qui touche vos envies et vos goûts, si vous avez dit oui. À égalité, l'idée qu'on peut montrer et décrire passe devant.", 'Then what matches your wishes and tastes, if you said yes. When two ideas are equal, the one we can show and describe comes first.'], how_3: ['Enfin trois idées différentes entre elles, avec la vraie raison de chacune.', 'Finally three ideas that differ from each other, each with its real reason.'], how_6: ['La troisième peut venir de ListenBrainz : des écoutes publiques, hors d\'Opidia, qui disent quels artistes plaisent aux mêmes personnes.', 'The third may come from ListenBrainz: public listening data, outside Opidia, showing which artists the same people enjoy.'], how_4: ["Le calcul se fait sur les serveurs d'Opidia. Vos goûts ne sont envoyés à aucun fournisseur d'IA.", 'The calculation runs on the Opidia servers. Your tastes are not sent to any AI provider.'], how_5: ["Une IA aide à lire les fiches publiques. Elle ne reçoit rien sur vous.", 'An AI helps to read the public listings. It receives nothing about you.'],
    arts: ['Images : {0}. Domaine public, Wikimedia Commons.', 'Images: {0}. Public domain, Wikimedia Commons.'],
    how_8: ["MyIA n'est pas finalisée : c'est une première version, le temps du pilote.", 'MyAI is not finished: this is a first version, for the pilot.'],
    how_7: ['Garder une idée ou ouvrir son lien ne change pas vos goûts. « Plus comme ça », si.', 'Saving an idea or opening its link does not change your tastes. “More like this” does.'],
    c_t: ["D'où viennent ces idées", 'Where these ideas come from'], c_from: ["D'après {0}", 'From {0}'], c_and: ['{0} et {1}', '{0} and {1}'], c_pubs: ['{0} éditeurs', '{0} publishers'], c_libs: ['les bibliothèques de Paris', 'the Paris libraries'], c_cinema: ['{0} films dans {1} cinémas', '{0} films in {1} cinemas'], c_maison: ['{0} titres, dont {1} en ligne', '{0} titles, {1} of them online'], c_lire: ['{0} livres', '{0} books'], c_ecouter: ['{0} épisodes et livres audio', '{0} episodes and audiobooks'],
    c_cinema_1: ["Les horaires viennent de MesSeances. Ils peuvent changer : la page du cinéma fait foi.", 'Times come from MesSeances. They can change: the cinema’s own page is right.'], c_cinema_2: ['MyIA ne connaît ni le prix, ni les places qui restent.', 'MyAI knows neither the price nor the seats left.'], c_cinema_3: ["Un film a la même chance, qu'il passe une fois ou cent.", 'A film has the same chance whether it shows once or a hundred times.'],
    c_maison_1: ["ARTE : gratuit, en ligne ou à la télé ce soir. La durée et la date de fin sont vérifiées.", 'ARTE: free, online or on TV tonight. Length and end date are checked.'], c_maison_2: ["Les autres titres sont en DVD dans les bibliothèques de Paris. « Vérifier où le voir » ouvre JustWatch, qui dit s'ils sont en ligne.", 'Other titles are on DVD in Paris libraries. “Check where to watch” opens JustWatch, which says whether they are online.'], c_maison_3: ['MyIA ne sait pas ce que contiennent Netflix, Canal+ et les autres abonnements.', 'MyAI does not know what Netflix, Canal+ and other subscriptions contain.'],
    c_lire_1: ["Les livres prêtés par les bibliothèques de Paris. La fiche dit lesquelles l'ont, pas s'il est en rayon ce soir.", 'Books lent by Paris libraries. The page says which ones have it, not whether it is on the shelf tonight.'], c_lire_2: ["Le nombre d'exemplaires ne compte pas dans le choix.", 'The number of copies does not affect the choice.'],
    c_ecouter_1: ["Le son reste chez l'éditeur : « Écouter » ouvre sa page.", 'The sound stays with the publisher: “Listen” opens its page.'], c_ecouter_2: ['Critères : gratuit, en français, une durée connue, et un éditeur public ou qui permet la reprise.', 'Criteria: free, in French, a known length, and a publisher that is public or allows reuse.'], c_ecouter_3: ['Les éditeurs : {0}.', 'The publishers: {0}.'],
    c_aside: ["Politique, religion, santé, sexualité : jamais proposées d'office. Cherchez un sujet pour les trouver.", 'Politics, religion, health, sexuality: never suggested unasked. Search a subject to find them.'],
    set_read: ['Ce que MyIA peut lire', 'What MyAI may read'], set_read_i: ['Quatre accords séparés, éteints au départ. Éteindre suffit pour que MyIA arrête, tout de suite.', 'Four separate permissions, off at first. Switching one off is enough for MyAI to stop, at once.'], m_notes: ['Mes notes de culture', 'My culture ratings'], m_notes_s: ['Les 12 dernières, et vos centres d\'intérêt', 'The last 12, and your interests'], m_news: ['Mes ▲ sur la culture', 'My ▲ on culture'], m_news_s: ['Sur 7 jours, un petit effet', 'Over 7 days, a small effect'], m_memory: ['Mes retours', 'My feedback'], m_memory_s: ['Ce que j\'ai déjà vu, ce que j\'ai aimé', 'What I have seen, what I enjoyed'], m_common: ['Aider les conseils des autres', 'Help advise others'], m_common_s: ['Mes goûts rejoignent des totaux, sans mon nom. À l\'essai.', 'My tastes join totals, without my name. Being tested.'],
    set_from: ['MyIA part de', 'MyAI starts from'], hold_i: ['Un goût noté compte moitié moins au bout de six mois. Touchez-le pour qu\'il garde toute sa force.', 'A rated taste counts half as much after six months. Tap it to keep it at full strength.'], held: ['{0} garde toute sa force.', '{0} keeps its full strength.'], unheld: ['{0} comptera moins avec le temps.', '{0} will count less over time.'], set_model: ['Comment MyIA choisit', 'How MyAI chooses'], set_model_i: ["« Renforcé » donne sa chance à chacun de vos goûts, tient mieux « moins de », et varie les lieux et les formats. « Simple » suit le seul calcul de base. Vous pouvez comparer.", '“Enhanced” gives each of your tastes a chance, sticks better to “less”, and varies places and formats. “Simple” follows the basic calculation only. You can compare.'], renforce: ['Renforcé', 'Enhanced'], temoin: ['Simple', 'Simple'], model: ['Modèle', 'Model'], tune_decouverte: ['Hors de mes goûts', 'Outside my tastes'], tune_variete: ['Variété entre les idées', 'Variety between ideas'], tune_gouts: ['Poids de mes goûts', 'Weight of my tastes'], t_0: ['Peu', 'Low'], t_1: ['Normal', 'Normal'], t_2: ['Beaucoup', 'High'],
    set_money: ['Mon budget de sorties', 'My outings budget'], set_money_i: ["Pour « Sortir à Paris ». Ce qui dépasse n'est jamais proposé. Le budget reste sur cet appareil. Il compte le prix des sorties que vous dites avoir faites.", 'For “Go out in Paris”. What goes over is never suggested. The budget stays on this device. It counts the price of the outings you say you went to.'], per_out: ['Par sortie', 'Per outing'], per_week: ['Par semaine', 'Per week'], per_month: ['Par mois', 'Per month'], spent_w: ['Dépensé cette semaine : {0} €', 'Spent this week: €{0}'], spent_m: ['Ce mois : {0} €', 'This month: €{0}'], zero: ['Remettre à zéro', 'Reset'],
    set_kept: ['Ce que MyIA retient', 'What MyAI remembers'], kept_0: ['Rien.', 'Nothing.'], wipe: ['Tout effacer', 'Erase everything'], wipe_t: ['Tout effacer ?', 'Erase everything?'], wipe_s: ["Vos accords, vos retours, vos budgets et votre liste s'effacent. Vos notes d'Opidia ne changent pas.", 'Your permissions, feedback, budgets and list are erased. Your Opidia ratings do not change.'], wiped: ['Tout est effacé. Vos notes d\'Opidia n\'ont pas changé.', 'Everything is erased. Your Opidia ratings have not changed.'], back: ['‹ Retour', '‹ Back'],
    k_film: ['film', 'film'], k_serie: ['série', 'series'], k_livre: ['livre', 'book'], k_auteur: ['auteur', 'author'], k_artiste: ['artiste', 'artist'], k_musique: ['musique', 'music'], k_acteur: ['acteur', 'actor'], k_cineaste: ['cinéaste', 'film-maker'], k_humour: ['humour', 'comedy'], k_peintre: ['artiste', 'artist'], k_photographe: ['photographe', 'photographer'], k_art: ['œuvre', 'work'], k_danse: ['danse', 'dance'], k_jeu: ['jeu', 'game'], k_gout: ['genre', 'genre']
  };
  /* La demande à donner à son assistant habituel. Elle est montrée en entier avant d'être copiée. */
  var PROMPT = ["À partir de ce que je t'ai explicitement dit et auquel tu as accès, relève jusqu'à cinq références culturelles que j'ai dit aimer ou souhaiter découvrir. Une ligne par référence, au format « J'aime | type | titre ou nom | auteur ou année si connu » ou « À découvrir | type | titre ou nom | auteur ou année si connu ». Films, séries, livres, artistes, podcasts et types de sorties sont admis. Une simple mention ne suffit pas. N'invente rien. Ne cite aucun échange, aucune donnée personnelle, opinion politique, croyance ou information de santé. Si tu manques d'éléments, demande-moi deux exemples.",
    'From what I have explicitly told you and that you can access, list up to five cultural references that I said I like or want to discover. One line per reference, in the format “I like | type | title or name | author or year if known” or “To discover | type | title or name | author or year if known”. Films, series, books, artists, podcasts and kinds of outings are accepted. A simple mention is not enough. Do not invent anything. Do not quote any conversation, personal data, political opinion, belief or health information. If you lack material, ask me for two examples.'];
  var ICO = {
    play: 'M7.5 4.8v14.4L19 12z', ticket: 'M4 7h16v3a2 2 0 0 0 0 4v3H4v-3a2 2 0 0 0 0-4zM14.5 7v10', screen: 'M3.5 5h17v11.5h-17zM8.5 20h7M12 16.5V20', reel: 'M4 5h16v14H4zM8 5v14M16 5v14M4 9.7h4M4 14.3h4M16 9.7h4M16 14.3h4', read: 'M12 6.6C10 5.2 7.4 4.6 3.8 4.6v13.2c3.6 0 6.2.6 8.2 2 2-1.4 4.6-2 8.2-2V4.6c-3.6 0-6.2.6-8.2 2zM12 6.6v13.2', shelf: 'M4 19.5h16M6 19.5V6h3.5v13.5M9.5 19.5V4.5H13v15M14.6 7.2l3-.7 2.4 12.3-3 .7z', phones: 'M4.5 14v-2a7.5 7.5 0 0 1 15 0v2M4.5 14h3v5.5H6A1.5 1.5 0 0 1 4.5 18zM19.5 14h-3v5.5H18a1.5 1.5 0 0 0 1.5-1.5z', cal: 'M4 6h16v14H4zM4 10.5h16M8.5 3.5v4M15.5 3.5v4', pin: 'M12 21s6.5-6 6.5-11a6.5 6.5 0 0 0-13 0c0 5 6.5 11 6.5 11zM12 7.7a2.3 2.3 0 1 0 0 4.6 2.3 2.3 0 0 0 0-4.6z',
    euro: 'M17.5 6.5a6.8 6.8 0 1 0 0 11M4 10.3h9M4 13.7h8', clock: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 8v4.3l3 1.7', pen: 'M5 19l1-4L15.5 5.5a2 2 0 0 1 3 3L9 18z', eye: 'M2.8 12s3.4-6 9.2-6 9.2 6 9.2 6-3.4 6-9.2 6-9.2-6-9.2-6zM12 9.4a2.6 2.6 0 1 0 0 5.2 2.6 2.6 0 0 0 0-5.2z', heart: 'M12 20s-7-4.4-7-9.6A3.9 3.9 0 0 1 12 8a3.9 3.9 0 0 1 7 2.4C19 15.6 12 20 12 20z', swap: 'M5 9h12l-3-3M19 15H7l3 3',
    send: 'M21 3.5L3.5 10.5l7 3 3 7zM10.5 13.5L21 3.5', x: 'M6 6l12 12M18 6L6 18', spark: 'M12 3.5l1.7 4.8 4.8 1.7-4.8 1.7L12 16.5l-1.7-4.8L5.5 10l4.8-1.7z', find: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.3 15.3L20 20'
  };
  var VAL = [-10, -3, 0, 3, 10], CAPS = [0, 10, 20, 40], LONG = { maison: [30, 60, 90, 120], ecouter: [5, 15, 30, 60] }, WHEN = { sortir: ['today', 'tomorrow', 'weekend', 'week', 'any_day'], cinema: ['today', 'tomorrow', 'weekend', 'week'] }, KM = [1, 2, 3, 4, 6, 8, 12];
  /* L'image de chaque entrée : quatre œuvres du domaine public, sur Wikimedia Commons. Aucun film, livre, podcast ou spectacle du moment n'est mis en avant.
     [l'adresse, le point qu'on garde au centre, l'auteur, le titre, la date, sa page] */
  var COMMONS = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/', ART = {
    regarder: ['d/d5/Melies_color_Voyage_dans_la_lune.jpg/960px-Melies_color_Voyage_dans_la_lune.jpg', '50% 50%', 'Georges Méliès', ['Le Voyage dans la Lune', 'A Trip to the Moon'], '1902', 'Melies_color_Voyage_dans_la_lune.jpg'],
    lire: ['6/69/Fragonard%2C_The_Reader.jpg/500px-Fragonard%2C_The_Reader.jpg', '50% 20%', 'Jean-Honoré Fragonard', ['La Liseuse', 'Young Girl Reading'], ['vers 1769', 'c. 1769'], 'Fragonard,_The_Reader.jpg'],
    ecouter: ['a/a2/Manet%2C_Edouard_-_Young_Flautist%2C_or_The_Fifer%2C_1866_%282%29.jpg/500px-Manet%2C_Edouard_-_Young_Flautist%2C_or_The_Fifer%2C_1866_%282%29.jpg', '50% 12%', 'Édouard Manet', ['Le Fifre', 'The Fifer'], '1866', 'Manet,_Edouard_-_Young_Flautist,_or_The_Fifer,_1866_(2).jpg'],
    sortir: ['1/17/Gustave_Caillebotte_-_Paris_Street%3B_Rainy_Day_-_Google_Art_Project.jpg/960px-Gustave_Caillebotte_-_Paris_Street%3B_Rainy_Day_-_Google_Art_Project.jpg', '72% 50%', 'Gustave Caillebotte', ['Rue de Paris, temps de pluie', 'Paris Street; Rainy Day'], '1877', 'Gustave_Caillebotte_-_Paris_Street;_Rainy_Day_-_Google_Art_Project.jpg']
  };
  var DOORS = ['cinema', 'maison', 'lire', 'ecouter', 'sortir'], TABS = [['regarder', 'screen'], ['lire', 'read'], ['ecouter', 'phones'], ['sortir', 'ticket']], WHERE = ['gratuit', 'abos', 'location'];
  /* Ce qu'une porte demande au départ. Tout est facultatif : sans rien toucher, elle répond. */
  var ASK = {
    sortir: { when: 'week', day: '', cap: null, part: '', near: 0, km: 2, age: null, pmr: false, lsf: false, nobook: false, before: null }, cinema: { when: 'today', day: '', version: '', part: '', near: 0, km: 2, before: null, form: '' },
    maison: { minutes: null, where: '', form: '' }, lire: { form: '' }, ecouter: { form: '', minutes: null }
  };
  var SHAPE = 4;          /* la forme de la séance : à changer avec celle des cartes, pour qu'un onglet resté ouvert reparte proprement */
  var MAX_TEXT = 4000, MAX_REFS = 5, PICKS = 3, WANTS = 6, KEEP = 30, SHOW = 4, FIRST = 24;          /* FIRST : les premières cartes notées qui comptent, les dernières d'abord */

  /* kit : les outils de l'app (app.js), pour garder partout les mêmes boutons, les mêmes fenêtres et le même serveur */
  window.OpidiaMyIA = function (kit) {
    var A = null, P = null, X = null, IDX = null;          /* ce que tout le monde lit, mes accords, la dernière réponse, l'index des noms */
    var D = {}, T = {}, turn = 0, round = 0, waiting = false, sheet = null, IMP = null, FOUND = [], asking = null, C = null, SHOWN = {};          /* C : les premières cartes à noter. SHOWN : la forme des images déjà vues, ou « bad » */
    var $ = function (id) { return document.getElementById(id); }, esc = kit.esc;

    function t(key) {
      var pair = STR[key], out = pair ? pair[kit.lang() === 'fr' ? 0 : 1] : key;
      for (var i = 1; i < arguments.length; i++) out = out.replace('{' + (i - 1) + '}', arguments[i]);
      return kit.lang() === 'fr' ? out.replace(/ ([?!:;»])/g, '\u00a0$1').replace(/« /g, '«\u00a0').replace(/(\d) (€|km|min|h|ans|arr)/g, '$1\u00a0$2') : out;
    }
    function nb(text) { return esc(text).replace(/ ([?!:;»]|[–—-](?= ))/g, '\u00a0$1').replace(/« /g, '«\u00a0'); }          /* un texte de l'agenda : pas de « : » ni de tiret seul au début d'une ligne */
    function ico(name) { return '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="' + ICO[name] + '"/></svg>'; }
    function token() { var b = new Uint8Array(12); crypto.getRandomValues(b); return Array.prototype.map.call(b, function (x) { return (x % 36).toString(36); }).join(''); }
    function btn(act, v, label, cls, more) { return '<button type="button" class="' + (cls || 'btn quiet') + '" data-act="' + act + '"' + (v === undefined || v === '' ? '' : ' data-v="' + esc(v) + '"') + (more || '') + '>' + label + '</button>'; }
    function chip(act, v, label, on) { return btn(act, v, label, '', on === undefined ? '' : ' aria-pressed="' + !!on + '"').replace(' class="btn quiet"', ''); }
    function chips(list) { return '<div class="chips wrap">' + list.join('') + '</div>'; }
    function brief(s) { s = s.replace(/\s*[«»“”"]\s*/g, ' ').trim(); return s.length > 34 ? s.slice(0, 34).replace(/[\s,.:;–—-]+\S*$/, '') + '…' : s; }
    function upper(s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : s; }
    function lower(s) { return s ? s.charAt(0).toLowerCase() + s.slice(1) : s; }
    function many(key, n) { return t(key + (n > 1 || (n === 0 && kit.lang() !== 'fr') ? '_n' : '_1'), kit.num(n)); }

    /* ---------------------------------------------------------- ce que garde l'appareil */
    function key(name) { return 'opidia-myia-' + name + '-' + kit.shelf(); }
    function read(box, name) { try { return JSON.parse(box.getItem(key(name)) || 'null') || {}; } catch (err) { return {}; } }
    function fresh() { return { seed: token(), acts: [], wants: [], shown: [], asked: [], cards: [], words: '', close: false, bar: null, back: null }; }
    function open() {
      D = read(localStorage, 'moi'); T = read(sessionStorage, 'seance');
      var had = D.ask || {};
      D.ask = {}; DOORS.forEach(function (d) { D.ask[d] = Object.assign({}, ASK[d], had[d]); if (D.ask[d].day && D.ask[d].day < paris(0)) { D.ask[d].day = ''; D.ask[d].when = ASK[d].when; } });
      D.ready = D.ready && typeof D.ready === 'object' ? D.ready : {}; D.look = D.look === 'maison' ? 'maison' : 'cinema';
      D.budget = Object.assign({ out: null, week: null, month: null }, D.budget); D.spent = D.spent || []; D.kept = D.kept || []; D.first = D.first || [];
      if (T.on !== paris(0) || T.shape !== SHAPE) {          /* un nouveau jour, ou un écran mis à jour : une nouvelle séance */
        T = { on: paris(0), shape: SHAPE, door: '', refs: [], seeks: [], sides: {}, off: [], hush: [], gone: [], names: T.names || {} };
        DOORS.forEach(function (d) { T[d] = fresh(); });
      }
    }
    function save() {
      D.kept = D.kept.slice(-KEEP); D.spent = D.spent.filter(function (x) { return x[0] >= paris(-40); });
      try { localStorage.setItem(key('moi'), JSON.stringify(D)); sessionStorage.setItem(key('seance'), JSON.stringify(T)); } catch (err) {}
    }
    function forget() { try { localStorage.removeItem(key('moi')); sessionStorage.removeItem(key('seance')); } catch (err) {} D = {}; T = {}; X = P = C = null; }
    function now() { return T[T.door]; }
    function tab() { return T.door === 'cinema' || T.door === 'maison' ? 'regarder' : T.door; }

    /* ---------------------------------------------------------- les jours, les prix */
    function paris(plus) {          /* la date à Paris, où que soit l'appareil */
      var p = {};
      new Intl.DateTimeFormat('en-US', { timeZone: 'Europe/Paris', year: 'numeric', month: 'numeric', day: 'numeric' }).formatToParts(new Date()).forEach(function (x) { p[x.type] = +x.value; });
      return new Date(Date.UTC(p.year, p.month - 1, p.day + (plus || 0), 12)).toISOString().slice(0, 10);
    }
    function weekday(day) { return new Date(day + 'T12:00:00Z').getUTCDay(); }
    function dayName(day, long) {
      if (day === paris(0)) return lower(t('today'));
      if (day === paris(1)) return lower(t('tomorrow'));
      var out = new Date(day + 'T12:00:00Z').toLocaleDateString(kit.lang() === 'fr' ? 'fr' : 'en-GB', { timeZone: 'UTC', weekday: long ? 'long' : 'short', day: 'numeric', month: long ? 'long' : 'short' });
      return kit.lang() === 'fr' ? out.replace(/(^| )1 /, '$11er ') : out;
    }
    function hour(m) { m = m % 1440; var h = Math.floor(m / 60), r = m % 60; return kit.lang() === 'fr' ? h + '\u00a0h' + (r ? '\u00a0' + (r < 10 ? '0' : '') + r : '') : h + ':' + (r < 10 ? '0' : '') + r; }
    function length(m) { return m < 60 ? t('mins', m) : m % 60 ? t('hm', Math.floor(m / 60), (m % 60 < 10 ? '0' : '') + m % 60) : t('hours', m / 60); }
    function daysOf(a) {
      var today = paris(0), w = weekday(today), out = [], i;
      if (a.when === 'today') return [today];
      if (a.when === 'tomorrow') return [paris(1)];
      if (a.when === 'weekend') return w === 0 ? [today] : w === 6 ? [today, paris(1)] : [paris(6 - w), paris(7 - w)];
      if (a.when === 'day') return a.day >= today ? [a.day] : [];
      if (a.when === 'week') for (i = 0; i < 7; i++) out.push(paris(i));
      return out;
    }
    function spent(since) { return D.spent.reduce(function (n, x) { return n + (x[0] >= since ? x[1] : 0); }, 0); }
    function monday() { return paris(-((weekday(paris(0)) + 6) % 7)); }
    function room() {          /* ce que laissent les budgets */
      var b = D.budget, out = [];
      if (b.out !== null) out.push(b.out);
      if (b.week !== null) out.push(Math.max(0, b.week - spent(monday())));
      if (b.month !== null) out.push(Math.max(0, b.month - spent(paris(0).slice(0, 8) + '01')));
      return out.length ? Math.min.apply(null, out) : null;
    }
    function dateName(day) {          /* « 28 janvier », avec l'année quand elle est loin */
      var out = new Date(day + 'T12:00:00Z').toLocaleDateString(kit.lang() === 'fr' ? 'fr' : 'en-GB', { timeZone: 'UTC', day: 'numeric', month: 'long', year: day > paris(300) ? 'numeric' : undefined });
      return kit.lang() === 'fr' ? out.replace(/^1 /, '1er ') : out;
    }
    function capOf(a) { var r = room(); return a.cap === null ? r : r === null ? a.cap : Math.min(a.cap, r); }
    function limits() {          /* la demande, telle que le serveur la lit */
      var d = T.door, a = D.ask[d], out = {}, cap;
      ['form', 'minutes', 'where', 'version'].forEach(function (k) { if (a[k]) out[k] = a[k]; });
      if (now().words) out.words = now().words;
      if (!a.when) return out;
      out.days = daysOf(a);
      if (a.part === 'morning') out.before = 720; else if (a.part === 'afternoon') { out.from = 720; out.before = 1080; } else if (a.part === 'evening') out.from = 1080; else if (a.part === 'night') out.from = 1200;
      if (a.before !== null) out.before = Math.min(a.before, out.before === undefined ? 1439 : out.before);
      if (a.near) { out.near = a.near; out.km = a.km; }
      if (d !== 'sortir') return out;
      cap = capOf(a);
      if (cap !== null) out.cap = cap;
      if (a.age !== null) out.age = a.age;
      ['pmr', 'lsf', 'nobook'].forEach(function (k) { if (a[k]) out[k] = true; });
      return out;
    }

    /* ---------------------------------------------------------- demander */
    /* Un grand centre d'intérêt arrive par son numéro (« t:musique ») : c'est l'app qui connaît son nom */
    function named(list) { list.forEach(function (x) { if (/^t:/.test(x.label)) x.label = kit.theme(x.label.slice(2)); }); return list; }
    function name(id) { return T.names[id] || (A.tastes[id] || {}).label || (id.slice(0, 2) === 'f:' && A.forms[id.slice(2)]) || id; }
    function body(extra) {
      var s = now();
      return Object.assign({ door: T.door, ask: limits(), close: !!s.close, s: { seed: s.seed, gone: T.gone, acts: s.acts, wants: s.wants, seeks: T.seeks, refs: firsts().concat(T.refs), shown: s.shown, asked: s.asked.slice(-20), off: T.off.slice(-40), sides: T.sides,
        cards: s.cards.map(function (c) { return c && { id: c.id, role: c.role }; }) } }, extra);
    }
    function firsts() {          /* les premières cartes notées : ce qu'on précise ensuite sur la même page passe devant */
      return D.first.filter(function (x) { return x.v && !T.refs.some(function (r) { return r.id === x.id; }); }).slice(-FIRST).map(function (x) { return { id: x.id, v: x.v }; });
    }
    function ask(extra) {          /* une demande à la fois : une réponse en retard est ignorée */
      var s = now(), mine = ++turn, move = extra && (extra.act || extra.undo);
      waiting = true; $('ia') && $('ia').setAttribute('aria-busy', 'true');
      return kit.api('POST', move ? 'myia/feedback' : 'myia/recommend', body(extra)).then(function (d) {
        if (mine !== turn) return d;
        var before = s.cards.map(function (c) { return c && c.id; });
        waiting = false; X = d; named(d.known);
        d.cards.forEach(function (c) { named(c.because); c.fresh = before.length && before.indexOf(c.id) < 0; if (s.shown.indexOf(c.id) < 0) s.shown.push(c.id); });
        s.cards = d.cards; s.shown = s.shown.slice(-300); s.acts = s.acts.slice(-80);
        save(); draw();
        return d;
      }, function (err) { if (mine === turn) { waiting = false; draw(); } throw err; });
    }
    function restart() { X = null; now().cards = []; now().bar = null; var out = ask().catch(kit.oops); draw(); return out; }
    function snap() { var s = now(); return JSON.stringify({ s: { acts: s.acts, wants: s.wants, asked: s.asked, cards: s.cards, close: s.close, words: s.words }, ask: D.ask[T.door], refs: T.refs, seeks: T.seeks, sides: T.sides, off: T.off, gone: T.gone }); }
    function restore(text) {
      var was = JSON.parse(text), s = now();
      Object.assign(s, was.s, { bar: null, back: null }); D.ask[T.door] = was.ask; T.refs = was.refs; T.seeks = was.seeks; T.sides = was.sides; T.off = was.off; T.gone = was.gone;
    }
    /* Un geste sur une idée. `change` prépare la séance (retirer la carte, changer une limite) ; si le serveur ne répond pas, tout revient comme avant. */
    function act(what, change, extra) {
      var s = now(), was = snap(), a = Object.assign({ id: token() }, what);
      if (waiting) return Promise.reject();
      if (change) change(a);
      s.acts = s.acts.concat([a]);
      return ask(Object.assign({ act: a }, extra)).then(function (d) { s.back = { act: a.id, was: was }; save(); draw(); return d; }, function (err) { restore(was); draw(); kit.oops(err); throw err; });
    }
    function undo() {
      var s = now(), back = s.back;
      if (!back || waiting) return;
      restore(back.was);
      ask({ undo: back.act }).catch(kit.oops);
    }

    /* ---------------------------------------------------------- la page */
    function view(arg) {
      return Promise.all([A && A.lang === kit.lang() ? A : kit.api('GET', 'myia'), kit.api('GET', 'myia/preferences')]).then(function (d) {
        var lang = kit.lang();
        A = d[0]; P = d[1]; A.lang = lang; named(P.known); open();
        if (arg === 'reglages') return '<div id="ia-set">' + settings() + '</div>';
        X = null;
        if (!T.door && !D.begun) return cards().then(function () { return shell(page()); });
        if (!T.door || !D.ready[T.door]) return shell(page());
        return (now().cards.length ? Promise.resolve() : ask().then(function () {}, function (err) { if (!A.n && T.door === 'sortir') return; throw err; })).then(function () { return shell(page()); });
      });
    }
    function page() { return !T.door ? (C ? rating() : start()) : D.ready[T.door] ? ideas() : first(); }
    function shell(html) { return '<h1 class="sr" tabindex="-1">' + t('title') + '</h1><div class="ia" id="ia">' + html + '</div>'; }
    function draw() { var box = $('ia'); if (!box) return; box.innerHTML = page(); if (T.door) now().cards.forEach(function (c) { if (c) c.fresh = false; }); if (waiting) box.setAttribute('aria-busy', 'true'); else box.removeAttribute('aria-busy'); }
    /* Après l'affichage : le catalogue de cette porte se relit s'il est temps. Personne n'attend. Si l'écran n'a aucune idée (toute première lecture, porte restée
       longtemps sans visite), on redemande dès que des fiches arrivent, sans attendre la fin. Une bibliothèque ne se relit pas ; ARTE donne une page à la fois. */
    function after() {
      if (C) { kit.deck.fit(); kit.deck.load(C[1]); }
      if (T.focus && $('ia-words')) { T.focus = false; save(); setTimeout(function () { var box = $('ia-words'); if (box) box.focus({ preventScroll: true }); }, 60); }
      if (!$('ia') || !T.door || !D.ready[T.door]) return;
      if (!X && now().cards.length) ask().catch(function () {});          /* des idées gardées par l'onglet : on revérifie qu'elles tiennent toujours */
      reread(T.door);
    }
    function reread(door) {
      var mine = ++round;
      (function again(n) {
        kit.api('POST', 'myia/refresh', { door: door }).then(function (d) {
          if (!$('ia') || mine !== round) return;
          if (d.left > 0 || d.read) A.down = false;
          if (D.ready[door] && !waiting && !now().cards.filter(Boolean).length && !(X && X.absent) && (door === 'sortir' ? d.left !== 0 || d.read || !A.n : d.read)) restart();
          if (d.left && n < 60) { setTimeout(function () { again(n + 1); }, d.left < 0 ? 2500 : 400); return; }          /* moins de zéro : une autre lecture est en cours */
          if (door === 'sortir' && !A.n) kit.api('GET', 'myia').then(function (x) { if (!$('ia')) return; if (x.n) { x.lang = A.lang; A = x; } else A.down = true; if (!waiting) draw(); }, function () {});          /* la toute première lecture est finie, ou l'agenda n'a pas répondu */
        }, function () {});
      })(0);
    }

    /* ---------------------------------------------------------- les premières cartes */
    function cards() {          /* une série : la même tant qu'elle n'est pas finie. Sans réponse du serveur, MyIA s'ouvre sans elles */
      D.deck = D.deck || { seed: token(), from: D.first.length };
      return kit.api('POST', 'myia/cards', { seed: D.deck.seed, seen: D.first.slice(0, D.deck.from).map(function (x) { return x.id; }).slice(-200) }).then(function (d) {
        D.deck.n = d.cards.length;
        C = d.cards.filter(function (x) { return !D.first.some(function (y) { return y.id === x.id; }); });
        if (!C.length) C = null;
        save();
      }, function () { C = null; });
    }
    function rating() {
      var n = D.deck.n, at = n - C.length + 1;
      return '<div class="ia-top"><h2 class="ia-t">' + t('d_t') + '</h2><span class="ia-at">' + kit.num(at) + ' / ' + kit.num(n) + '</span></div><div id="deck">' + kit.deck.card(C[0], at > 1, kit.tip('ia-first', t('d_t'), kit.points([t('d_i'), t('d_j'), t('d_k')])), t('d_end')) + '</div>';
    }
    function dealt() { draw(); if (C) { kit.deck.fit(); kit.deck.load(C[1]); } }
    function begin() { C = null; D.begun = true; delete D.deck; save(); draw(); window.scrollTo(0, 0); if (firsts().length) kit.toast(t('d_ok')); }
    function rate(lv) {
      var x = C && C[0];
      if (x) kit.deck.out(lv, function () {
        if (!C || C[0] !== x) return;
        T.names[x.id] = x.title; D.first = D.first.concat([{ id: x.id, v: lv === 'none' ? null : VAL[lv] }]).slice(-200);
        C.shift(); if (!C.length) begin(); else { save(); dealt(); }
      });
    }

    /* ---------------------------------------------------------- les portes et leurs questions */
    function gear() { return '<a class="ia-gear" href="#reco/reglages" aria-label="' + t('settings') + '" title="' + t('settings') + '">' + kit.icon('settings') + '</a>'; }
    function start() {          /* la question du soir : rien d'autre à lire */
      return '<div class="ia-top"><h2 class="ia-t">' + t('ask_t') + '</h2>' + gear() + '</div>' + past() + '<div class="ia-doors">' + TABS.map(function (x) { return btn('ia-tab', x[0], '<img src="' + COMMONS + ART[x[0]][0] + '" alt="" referrerpolicy="no-referrer" style="object-position:' + ART[x[0]][1] + '"><i>' + ico(x[1]) + '</i><span><b>' + t(x[0]) + '</b><small>' + t(x[0] + '_i') + '</small></span>', 'ia-dr'); }).join('') + '</div>' + kept() + foot();
    }
    function arts() {          /* d'où viennent les quatre images */
      var fr = kit.lang() === 'fr';
      return '<p class="mut small">' + t('arts', TABS.map(function (x) { var a = ART[x[0]]; return a[2] + ', <a href="https://commons.wikimedia.org/wiki/File:' + encodeURIComponent(a[5]) + '" target="_blank" rel="noopener noreferrer">' + a[3][fr ? 0 : 1] + '</a> (' + (a[4].join ? a[4][fr ? 0 : 1] : a[4]) + ')'; }).join(fr ? '\u00a0; ' : '; ')) + '</p>';
    }
    function tabs() {
      return '<div class="ia-top"><div class="seg" role="group" aria-label="' + t('ask_t') + '">' + TABS.map(function (x) { return btn('ia-tab', x[0], t(x[0] === 'sortir' ? 'sortir_s' : x[0]), '', ' aria-pressed="' + (tab() === x[0]) + '"'); }).join('') + '</div>' + gear() + '</div>' +
        (tab() === 'regarder' ? '<div class="seg ia-two" role="group" aria-label="' + t('regarder') + '">' + ['cinema', 'maison'].map(function (d) { return btn('ia-door', d, t(d), '', ' aria-pressed="' + (T.door === d) + '"'); }).join('') + '</div>' : '');
    }
    function forms(any) { var d = T.door, a = D.ask[d]; return '<h3>' + t('f_' + d) + '</h3>' + chips(A.kinds[d].map(function (k) { return chip('ia-kind', k, t('kd_' + k), a.form === k); }).concat([chip('ia-kind', 'any', t(any), !a.form)])); }
    function long() { var a = D.ask[T.door]; return '<h3>' + t('long') + '</h3>' + chips(LONG[T.door].map(function (m) { return chip('ia-minutes', m, length(m), a.minutes === m); }).concat(a.minutes && LONG[T.door].indexOf(a.minutes) < 0 ? [chip('ia-minutes', a.minutes, t('x_duree', length(a.minutes)), true)] : [], [chip('ia-minutes', '0', t('any'), !a.minutes)])); }
    function days() {
      var a = D.ask[T.door];
      return '<h3>' + t('when') + '</h3>' + chips(WHEN[T.door].map(function (w) { return chip('ia-when', w, t(w), a.when === w); }).concat(['<label class="over ia-day"' + (a.when === 'day' ? ' data-on' : '') + '>' + (a.when === 'day' && a.day ? dayName(a.day) : t('a_day')) + '<input type="date" data-ia="day" min="' + paris(0) + '" max="' + paris(T.door === 'cinema' ? 6 : 60) + '" value="' + esc(a.day) + '" aria-label="' + t('a_day') + '"></label>']));
    }
    function part() { var a = D.ask[T.door]; return '<h3>' + t('part') + '</h3>' + chips([['', t('any')], ['morning', t('morning')], ['afternoon', t('afternoon')], ['evening', t('evening')]].concat(T.door === 'cinema' ? [['night', t('night')]] : []).map(function (x) { return chip('ia-part', x[0] || 'none', x[1], a.part === x[0]); })); }
    function near() { var a = D.ask[T.door]; return '<div class="ia-row"><span>' + t('near') + '</span>' + kit.picker('ia-near', t('near'), a.near ? String(a.near) : '0', wards()) + (a.near ? kit.picker('ia-km', t('near'), String(a.km), KM.map(function (k) { return [String(k), t('km', k)]; })) : '') + '</div>'; }
    function subject() { return '<div class="tip-h"><h3>' + t('words') + '</h3>' + kit.tip('ia-words', t('words'), '<p>' + t('words_i') + '</p><p>' + t('c_aside') + '</p><p>' + t('words_j') + '</p>') + '</div><input type="text" class="ia-words" id="ia-words" maxlength="60" autocomplete="off" enterkeyhint="search" placeholder="' + esc(t('words_p')) + '" aria-label="' + esc(t('words')) + '" value="' + esc(now().words) + '">'; }
    function rest(html) { return '<details class="ia-more"' + (more() ? ' open' : '') + '><summary>' + t('more') + '</summary>' + html + '</details>'; }
    function fields(all) {          /* deux questions au plus, facultatives. all : avec le reste, sous « Plus de choix » */
      var d = T.door, a = D.ask[d], r = room();
      if (d === 'cinema') return days() + '<h3>' + t('version') + '</h3>' + chips(['vo', 'vf'].map(function (v) { return chip('ia-version', v, t(v), a.version === v); }).concat([chip('ia-version', 'any', t('any'), !a.version)])) + (all ? rest(part() + near() + forms('any_f')) : '');
      if (d === 'maison') return long() + '<h3>' + t('where_t') + '</h3>' + chips(WHERE.map(function (w) { return chip('ia-where', w, t('w_' + w), a.where === w); }).concat([chip('ia-where', 'any', t('any'), !a.where)])) + (all ? forms('any_f') : '');
      if (d === 'lire') return forms('any_lire') + subject();
      if (d === 'ecouter') return forms('any_f') + long() + (all ? subject() : '');
      return days() + '<h3>' + t('price') + '</h3>' + chips(CAPS.filter(function (c) { return r === null || c <= r || !c; }).map(function (c) { return chip('ia-cap', c, c ? t('upto', c) : t('free'), a.cap === c); }).concat(a.cap !== null && CAPS.indexOf(a.cap) < 0 ? [chip('ia-cap', a.cap, t('upto', kit.num(a.cap)), true)] : [], [chip('ia-cap', 'any', r === null ? t('any') : r ? t('upto', kit.num(r)) + ' <small>' + t('left_b') + '</small>' : t('free') + ' <small>' + t('left_b') + '</small>', a.cap === null)])) +
        (all ? rest(part() + near() + '<div class="ia-row"><span>' + t('child') + '</span>' + kit.picker('ia-age', t('child'), a.age === null ? 'none' : String(a.age), ages()) + '</div>' + chips(['pmr', 'lsf', 'nobook'].map(function (k) { return chip('ia-flag', k, t(k), a[k]); }))) : '');
    }
    function more() { var a = D.ask[T.door]; return a.part || a.near || (T.door === 'cinema' ? a.form : a.age !== null || a.pmr || a.lsf || a.nobook) || (sheet && sheet.more); }
    function wardName(n) { return kit.lang() === 'fr' ? n + (n === 1 ? 'er' : 'e') : n + (n % 10 === 1 && n !== 11 ? 'st' : n % 10 === 2 && n !== 12 ? 'nd' : n % 10 === 3 && n !== 13 ? 'rd' : 'th'); }
    function wards() { var out = [['0', t('all_paris')]], i; for (i = 1; i < 21; i++) out.push([String(i), t('ward', wardName(i))]); return out; }
    function ages() { var out = [['none', t('adults')]], i; for (i = 0; i < 18; i++) out.push([String(i), i ? t(i > 1 ? 'age_n' : 'age_1', i) : t('age_0')]); return out; }

    /* Ce qu'elle reprend, avec accord : les goûts par leur nom, jamais la note */
    function starts() {
      var known = P.known.filter(function (k) { return T.off.indexOf(k.id) < 0; });
      return '<div class="ia-from"><div class="tip-h"><h3>' + t('from_t') + '</h3>' + kit.tip('ia-from', t('from_t'), '<p>' + t('from_i') + '</p><p>' + t('from_j') + '</p>') + '</div>' + chips(['notes', 'news'].map(function (m) { return chip('ia-may', m, t('from_' + m), P.may[m]); })) +
        (P.may.notes || P.may.news ? known.length ? chips(known.slice(0, 12).map(function (k) { return tag('ia-off', k.id, k.label); })) : '<p class="mut small">' + t('none_known') + '</p>' : '') + '</div>';
    }
    function tag(act, v, label) { return '<button type="button" class="ia-tag" data-act="' + act + '" data-v="' + esc(v) + '" aria-label="' + esc(t('remove', label)) + '"><span>' + esc(label) + '</span>' + ico('x') + '</button>'; }
    function first() {
      return tabs() + '<div class="ia-first">' + fields(false) + '</div>' + starts() + '<div class="ia-go">' + btn('ia-go', '', t('go'), 'btn') + btn('ia-refine', '', t('refine'), 'btn quiet') + '</div>' + foot();
    }

    /* ---------------------------------------------------------- les idées */
    function facts() {          /* la demande en cours, en étiquettes qu'on touche pour la changer */
      var d = T.door, a = D.ask[d], out = [], s = now(), cap;
      if (a.when) out.push(a.when === 'day' && a.day ? dayName(a.day) : t(a.when === 'day' ? 'week' : a.when));
      if (d === 'sortir') { cap = capOf(a); out.push(cap === null ? t('any_price') : cap ? t('upto', kit.num(cap)) : t('free')); }
      if (d === 'cinema') out.push(t(a.version || 'any_v'));
      if (d === 'lire' || d === 'ecouter' || a.form) out.push(a.form ? t('kd_' + a.form) : t(d === 'lire' ? 'all_lire' : 'all_f'));
      if (d === 'maison' || d === 'ecouter') out.push(a.minutes ? t('x_duree', length(a.minutes)) : t('any_long'));
      if (a.where) out.push(t('w_' + a.where));
      if (a.part) out.push(t(a.part));
      if (a.before || a.before === 0) out.push('≤ ' + hour(a.before));
      if (a.near) out.push(t('ward', wardName(a.near)) + ', ' + t('km', kit.num(a.km, a.km % 1 ? 1 : 0)));
      if (d === 'sortir') {
        if (a.age !== null) out.push(a.age ? t(a.age > 1 ? 'age_n' : 'age_1', a.age) : t('age_0'));
        ['pmr', 'lsf', 'nobook'].forEach(function (k) { if (a[k]) out.push(t(k)); });
      }
      return '<div class="chips ia-facts">' + out.map(function (x) { return btn('ia-ask', '', x, 'ia-f'); }).join('') + (s.words ? tag('ia-unword', '', s.words) : '') +
        s.wants.map(function (w) { return tag('ia-want', w, name(w)); }).join('') + T.refs.map(function (x) { return tag('ia-ref', x.id, name(x.id) + (x.v === 'like' ? '' : ' ' + sign(x.v))); }).join('') + T.seeks.map(function (x) { return tag('ia-seek', x, name(x)); }).join('') +
        btn('ia-refine', '', '+ ' + t('refine'), 'ia-f') + (d === 'sortir' ? btn('ia-door', 'cinema', ico('reel') + t('cinema_s'), 'ia-f') : '') + '</div>';
    }
    function sign(n) { return (n > 0 ? '+' : n < 0 ? '−' : '') + Math.abs(n); }
    function ideas() {
      var s = now(), list = s.cards.filter(Boolean), out = tabs() + facts() + past(), lost = X && X.absent;
      if (!list.length && !waiting && T.door === 'sortir' && !A.ready && !A.n) return out + '<div class="empty"><p>' + t(A.down ? 'first_2' : 'first_1') + '</p></div>';
      if (lost) out += line(X.absent.map(function (x) { return t('no_' + T.door, nb(x.label)); }).join(' '), X.close ? [btn('ia-close', '', X.close > 1 ? t('close_n', kit.num(X.close)) : t('close_1'), 'btn'), btn('ia-refine', '', t('ask_again'))] : list.length ? [] : [btn('ia-refine', '', t('ask_again'), 'btn')]);
      if (X && X.note === 'service') out += line(t('service'), [btn('ia-anywhere', '', t('service_go'))]);
      if (list.length) out += '<ul class="ia-list">' + s.cards.map(function (c, i) { return c ? card(c, i) + (s.bar && s.bar.at === i ? '<li class="ia-bar">' + bar(s.bar) + '</li>' : '') : ''; }).join('') + '</ul>';
      else if (waiting) out += '<p class="ia-wait mut">' + t('wait') + '</p>';
      else if (!lost) out += '<div class="empty"><p>' + t('none') + '</p>' + (relax() || '<p>' + btn('ia-ask', '', t('ask_again')) + '</p>') + '</div>';
      if (X && list.length) out += (X.hint && (T.hush || []).indexOf(X.hint.id) < 0 ? line(t('hint', esc(X.hint.label)), [btn('ia-hint', X.hint.id, t('yes'), 'btn'), btn('ia-nohint', X.hint.id, t('no'))]) : question()) + (list.length < 3 && X.relax ? '<div class="ia-line"><p>' + t('few') + '</p>' + relax() + '</div>' : '');
      return out + (list.length ? '<div class="ia-go">' + btn('ia-three', '', t('three')) + btn('ia-surprise', '', t('surprise')) + '</div>' : '') + kept() + foot();
    }
    function line(text, buttons) { return '<div class="ia-line"><p>' + text + '</p>' + (buttons.length ? '<div>' + buttons.join('') + '</div>' : '') + '</div>'; }
    function question() {
      var q = X.question;
      if (!q || now().asked.length) return '';
      if (q.kind === 'side') return line(t('q_side', esc(q.label)), ['oeuvre', 'histoire', 'deux'].map(function (k) { return btn('ia-side', k, t('side_' + k)); }).concat([btn('ia-pass', q.id, t('pass'), 'lnk')]));
      return line(t('q_taste', esc(q.label)), [btn('ia-yes', q.id, t('yes')), btn('ia-not', q.id, t('not_today')), btn('ia-pass', q.id, t('pass'), 'lnk')]);
    }
    function relax() {          /* une seule limite à desserrer, celle qui ouvre le plus */
      var x = X && X.relax;
      if (!x || !STR['x_' + x.what] || !x.n) return '';
      if (x.what === 'prix' && room() !== null && x.to > room()) return '';          /* le budget qu'on s'est fixé n'est jamais dépassé, même proposé */
      return '<p>' + btn('ia-relax', '', t('x_' + x.what, x.what === 'duree' ? length(x.to) : kit.num(x.to || 0)) + ' <small>' + many('ideas', x.n) + '</small>', 'btn quiet') + '</p>';
    }

    function when(c) {          /* une sortie dans Paris */
      var w = c.when, h = w.start === null || w.start === undefined ? (w.till ? t('until', dayName(w.till)) : t('hour_no')) : w.end && (c.form === 'expo' || c.form === 'marche' || c.form === 'festival') ? hour(w.start) + ' – ' + hour(w.end) : hour(w.start);
      return '<b>' + upper(dayName(w.day, true)) + '</b>, ' + h + (w.more ? ' <span class="mut">' + (w.more > 1 ? t('more_n', w.more) : t('more_1')) + '</span>' : '');
    }
    function evening(day, m) { return day === paris(0) && m >= 1080 ? t('tonight') : dayName(day, true); }
    function screening(s) { return '<b>' + upper(evening(s.day, s.start)) + '</b>, ' + hour(s.start) + (s.end ? ' – ' + (s.about ? t('about', hour(Math.round(s.end / 5) * 5)) : hour(s.end)) : '') + (s.version ? ' · ' + t('v_' + s.version) : ''); }
    function roomOf(s) { return esc(s.room) + ', ' + t('ward', wardName(s.ward)) + (s.km !== undefined ? ' <span class="mut">' + (s.km < 1 ? t('away_0') : t('away', Math.round(s.km))) + '</span>' : ''); }
    function until(o) { return !o.until ? '' : o.until.day === paris(0) ? t('until_h', hour(o.until.minute)) : t('until', dateName(o.until.day)); }
    function lasts(c) {          /* ce que cela dure : un film, un épisode, une saison */
      var m = c.offer.minutes || c.minutes;
      if (c.episode) return (c.episodes ? t('ep', c.episode, c.episodes) : t('ep_0', c.episode)) + (m ? ' · ' + length(m) : '');
      if (c.episodes) return m ? t('eps', c.episodes, length(m)) : t('eps_0', c.episodes);
      return c.whole ? t('whole', length(c.whole)) : m ? length(m) : t('long_no');
    }
    function onTv(o) { return t('tv_on', '<b>' + evening(o.at.day, o.at.minute) + '</b>, ' + hour(o.at.minute), esc(o.by)); }
    function lib(kind, n) { return n > 1 ? t(kind + '_n', kit.num(n)) : t(kind + '_1'); }
    /* Les faits d'une œuvre, une ligne par fait : [icône, texte]. D'abord ce qui décide ce soir */
    function told(c) {
      var o = c.offer, more = c.others || [], out = [], tv = more.filter(function (x) { return x.type === 'diffusion_tv'; })[0], loan = o.type === 'pret' ? o : more.filter(function (x) { return x.type === 'pret'; })[0];
      if (o.type === 'seance') return [['cal', screening(o)], ['pin', roomOf(o)]];
      if (o.type === 'episode_audio') return [['clock', o.part ? t('chapter', length(o.minutes)) + (c.minutes > o.minutes ? ' <span class="mut">' + t('book_long', length(c.minutes)) + '</span>' : '') : length(o.minutes)], ['phones', [esc(c.show), (c.show || '').indexOf(source(c.src).name) < 0 ? esc(source(c.src).name) : '', c.year, t('free')].filter(Boolean).join(' · ')]];
      if (o.type === 'edition') return [['read', [esc([o.by, o.year].filter(Boolean).join(', ')), o.pages ? t('pages', kit.num(o.pages)) : ''].filter(Boolean).join(' · ')]].concat(loan ? [['shelf', lib('lib', loan.n)]] : []);
      out.push(['clock', lasts(c)]);
      if (o.type === 'replay') out.push(['screen', t('free_on', esc(o.by)) + ', ' + until(o)]);
      if (o.type === 'diffusion_tv') out.push(['screen', onTv(o)]); else if (tv) out.push(['cal', onTv(tv)]);
      if (o.type === 'pret') out.push(['shelf', lib('dvd', o.n)]);
      return out;
    }
    function sought(c) { return 'https://www.justwatch.com/fr/recherche?q=' + encodeURIComponent(c.title); }          /* un lien, rien d'autre : JustWatch ne reçoit que ce titre, quand on le touche */
    function main(c) {          /* le geste principal : [son nom, son adresse] */
      var o = c.offer;
      if (!c.k) return [t(c.link && (c.book === 'must' || c.book === 'should') ? 'book' : 'see'), c.link || c.url];
      if (o.type === 'seance') return o.url ? [t('book'), o.url] : [t('showing'), c.url];
      if (o.type === 'pret') return [t('check'), sought(c)];
      return [t({ replay: 'watch', diffusion_tv: 'live', edition: 'book_go', episode_audio: 'listen' }[o.type]), o.url || c.url];
    }
    function link(c, cls) { var m = main(c); return '<a class="' + cls + '" href="' + esc(m[1]) + '" target="_blank" rel="noopener noreferrer" data-act="ia-open">' + m[0] + '</a>'; }
    function byline(c) { return [c.author, T.door !== 'lire' && T.door !== 'ecouter' && c.year].filter(Boolean).join(', '); }
    function cost(p) {
      if (p.free) return t('free');
      if (p.full !== undefined && p.full !== null) return (p.low === 0 ? t('price_some', kit.num(p.full, p.full % 1 ? 2 : 0)) : p.low !== undefined && p.low < p.full ? t('price_two', kit.num(p.full, p.full % 1 ? 2 : 0), kit.num(p.low, p.low % 1 ? 2 : 0)) : t('euros', kit.num(p.full, p.full % 1 ? 2 : 0)));
      if (p.note === 'conso' || p.note === 'condition') return t(p.note);
      return p.low !== undefined ? t('from_price', kit.num(p.low, p.low % 1 ? 2 : 0)) : t('no_price');
    }
    function where(c) { var p = c.place, w = p.ward ? wardName(p.ward) : ''; return [esc(upper(p.name || p.street)), w && t('ward', w)].filter(Boolean).join(', ') + (c.km !== undefined ? ' <span class="mut">' + (c.km < 1 ? t('away_0') : t('away', Math.round(c.km))) + '</span>' : '')          /* depuis le milieu de l'arrondissement choisi : au kilomètre près, pas mieux */; }
    function who(c) {
      var a = c.ages || {}, only = (a.who || []).join();
      return a.min >= 3 && a.max && a.max < 18 ? a.min + '–' + t('age_n', a.max) : a.max && a.max < 18 ? t('to_age', a.max) : a.min >= 3 ? t('from_age', a.min) : only === 'adultes' ? t('grown') : '';
    }
    function tie(how, label, by) {          /* le lien, en deux mots : « un film de… », « avec… », « autour de… » */
      var k = 'by_' + (how === 'createur' ? T.door : how);
      return how === 'adapte' ? label + ' (' + t(k) + ')' : STR[k] && !by ? t(k, label) : label;
    }
    function nearTo(b) { var what = b.who ? tie(b.how, b.who) : lower(b.by); return what ? t('near_x', what, brief(b.label)) : t('near_t', brief(b.label)); }          /* ce qui rapproche cette idée de celle dont on veut plus */
    function away(c) { return c.role === 'envie' && c.wants.length > 0 && c.wants.every(function (w) { return w.by || w.how === 'adapte'; }); }
    function reason(c) {          /* la vraie raison : celle que le serveur a vérifiée en refaisant le classement sans elle */
      var why = c.because.map(function (b) { return b.kind === 'more' ? nearTo(b) : tie(b.how, b.label, b.by); }), far = away(c);
      if (far) why = c.wants.map(function (w) { return w.how === 'adapte' ? t('by_adapte') : lower(w.by); }).concat(why);          /* rien ici ne porte ce nom : ce qui les rapproche */
      else if (c.role === 'envie') why = c.wants.map(function (w) { return w.by ? '' : tie(w.how, name(w.id)); }).concat(why);
      if (c.role === 'musique' || c.role === 'opidia') why = c.lead_by ? c.lead_by.from : [];
      why = why.filter(function (x, i) { return x && why.indexOf(x) === i; }).slice(0, 2);
      return '<b>' + (far ? t('r_proche', esc(name(c.wants[0].id))) : t('r_' + c.role)) + '</b>' + (why.length ? ' · ' + esc(why.join(', ')) : '');
    }
    function isHeld(c) { return D.kept.some(function (k) { return k.id === c.id; }); }
    function mini(act, i, icon, label, on) { return '<button type="button" class="ia-mini" data-act="' + act + '" data-v="' + i + '"' + (on === undefined ? '' : ' aria-pressed="' + on + '"') + '>' + ico(icon) + '<span>' + label + '</span></button>'; }
    function rowsOf(c) {
      var age = !c.k && who(c);
      return c.k ? told(c).concat(c.rating ? [['eye', t('rated', c.rating)]] : []) : [['cal', when(c)], ['pin', where(c)], ['euro', [cost(c.price), c.book === 'must' || c.book === 'should' ? t('book_' + c.book) : '', age].filter(Boolean).join(' · ')]];
    }
    function factList(rows) { return '<ul class="ia-facts2">' + rows.filter(function (x) { return x[1]; }).map(function (x) { return '<li>' + ico(x[0]) + '<span>' + x[1] + '</span></li>'; }).join('') + '</ul>'; }
    function card(c, i) {
      var held = isHeld(c), film = c.offer && c.offer.type === 'seance', by = c.k ? [byline(c), c.who_is].filter(Boolean).join(', ') : '', sub = c.k && c.sub ? upper(c.sub) : '';
      var kinds = c.k ? c.aspects.filter(function (a) { return a.id[1] !== ':' && !/^(?:Q\d.*|cinema|series|litterature|documentaire|bd)$/.test(a.id); }).slice(0, 2).map(function (a) { return a.label; }).join(', ') : '', lead = c.lead ? upper(c.lead) : sub;
      return '<li class="ia-card' + (c.fresh ? ' new' : '') + '" tabindex="-1" data-id="' + esc(c.id) + '">' + photo(c, i) + '<h2 dir="auto"><button type="button" data-act="ia-why" data-v="' + i + '">' + nb(c.title) + '</button></h2>' +
        (sub && sub !== lead ? '<p class="ia-sub" dir="auto">' + nb(sub) + '</p>' : '') + (by ? '<p class="ia-who">' + esc(by) + '</p>' : '') + (kinds ? '<p class="ia-kind">' + esc(kinds) + '</p>' : '') +
        (lead ? '<p class="ia-lead' + (c.lead ? ' ia-told" data-act="ia-why" data-v="' + i : '') + '" dir="auto">' + nb(lead) + '</p>' : film ? '<p class="ia-lead"><a href="' + esc(c.url) + '" target="_blank" rel="noopener noreferrer">' + t('tell') + '</a></p>' : '') +
        factList(rowsOf(c)) + (film && c.count ? btn('ia-times', i, t(c.count > 1 ? 'times_n' : 'times_1', kit.num(c.count)), 'lnk ia-times-b') : '') +
        (c.role === 'moment' ? '' : '<p class="ia-why">' + ico('spark') + '<span>' + reason(c) + '</span></p>') + '<div class="ia-do">' + link(c, 'btn') + mini('ia-tempt', i, 'heart', t(held ? 'tempted' : 'tempt'), held) + mini('ia-other', i, 'swap', t('other')) + '</div></li>';
    }
    /* L'image d'une idée (server/photos.py). En largeur, elle remplit sa place ; en hauteur ou carrée, on la voit entière sur son propre fond flou. Sans image, ou si
       elle ne vient pas, un fond uni avec le dessin de la porte ; pour un livre, son titre et son auteur sur une couverture unie. Le nom de la personne qu'on y voit est écrit dessous : un portrait n'est pas une affiche. */
    function photo(c, i) {
      var p = c.photo || {}, shape = p.url && SHOWN[p.url], none = !p.url || shape === 'bad', book = none && T.door === 'lire';
      return '<div class="ia-ph' + (book ? ' ph-book' : none ? ' ph-no' : shape ? ' ph-on ' + shape : '') + (p.clip && !none ? ' ph-clip' : '') + '" style="--h:' + kit.hue(c.title) + '">' + (book ? '<span class="ia-book' + (/[^\s-]{12}/.test(c.title) ? ' ia-cut' : '') + '" lang="fr" aria-hidden="true"><b dir="auto">' + nb(c.title) + '</b><i>' + esc(c.author || '') + '</i></span>' : none ? '' : '<img class="ia-bg" src="' + esc(p.url) + '" alt="" loading="lazy" referrerpolicy="no-referrer"><img class="ia-pic" src="' + esc(p.url) + '" alt="' + esc(p.shows || '') + '" loading="lazy" referrerpolicy="no-referrer">') +
        ico({ cinema: 'reel', maison: 'screen', lire: 'read', ecouter: 'phones', sortir: 'ticket' }[T.door]) + '<button type="button" class="ia-ph-go" data-act="ia-why" data-v="' + i + '" tabindex="-1" aria-hidden="true"></button>' + (p.clip ? '<a class="ia-play" href="' + esc(p.page) + '" target="_blank" rel="noopener noreferrer" data-act="ia-open" aria-label="' + esc(t('clip_a', c.title)) + '"><span>' + ico('play') + t('clip') + '</span></a>' : '') + '<span class="ia-tag2">' + (T.door === 'lire' && { essai: t('kd_essai'), album: t('kd_bd') }[c.form] || esc(A.forms[c.form] || '')) + '</span>' + btn('ia-why', i, t('why'), 'ia-tag2') + (p.shows && !none ? '<span class="ia-shows">' + esc(p.shows) + '</span>' : '') + '</div>';
    }
    function seenPhoto(e) {
      var img = e.target, box = img.className === 'ia-pic' && img.closest('.ia-ph'), r;
      if (!box) return;
      r = e.type === 'load' && img.naturalWidth > 60 ? img.naturalWidth / img.naturalHeight : 0;
      SHOWN[img.getAttribute('src')] = r ? r > 1.2 ? 'ph-wide' : 'ph-tall' : 'bad';
      if (r) box.classList.add('ph-on', r > 1.2 ? 'ph-wide' : 'ph-tall'); else { box.classList.add('ph-no'); box.querySelectorAll('img,.ia-shows').forEach(function (x) { x.remove(); }); }
    }
    function photoLine(p) {          /* d'où vient l'image : son crédit, sa page */
      var by = p && p.url && SHOWN[p.url] !== 'bad' && [p.credit, p.by].filter(Boolean).join(', ');
      return !by ? '' : '<p class="mut small">' + (p.shows ? esc(t('ph_who', p.shows)) + '. ' : '') + t('ph', p.page ? '<a href="' + esc(p.page) + '" target="_blank" rel="noopener noreferrer">' + esc(by) + '</a>' : esc(by)) + '</p>';
    }
    /* Sous une carte, après un geste : une ligne facultative, qui disparaît au geste suivant */
    function bar(b) {
      var c = b.card, tastes = c.aspects.filter(function (a) { return a.id.slice(0, 2) !== 'l:'; }), list = [], back = now().back ? btn('ia-undo', '', t('undo'), 'lnk') : '', d = T.door, o = c.offer || {}, begin = c.when ? c.when.start : o.start;
      if (b.kind === 'cap') return '<p>' + t('new_cap') + back + '</p>' + chips([0, 5, 10, 15, 20, 30, 40, 60].filter(function (x) { return x < (c.price.full || c.price.low || 61); }).map(function (x) { return chip('ia-newcap', x, x ? t('upto', x) : t('free')); }));
      if (b.kind === 'far') return '<p>' + t('new_far') + back + '</p>' + kit.picker('ia-newfar', t('new_far'), '0', wards());
      if (b.kind === 'late') return '<p>' + t('new_late') + back + '</p>' + chips([14, 16, 18, 19, 20, 21].filter(function (h) { return !begin || h * 60 < begin; }).slice(-4).map(function (h) { return chip('ia-newlate', h * 60, hour(h * 60)); }));
      if (b.kind === 'long') return '<p>' + t('new_long') + back + '</p>' + chips([5, 15, 30, 60, 90, 120, 180, 300].filter(function (m) { return m < (o.minutes || c.minutes || 999); }).slice(-4).map(function (m) { return chip('ia-newlong', m, length(m)); }));
      if (b.kind === 'said') return '<p>' + esc(b.text) + back + '</p>' + (b.ask ? chips([chip('ia-keep', '', t('keep'))]) : '');
      if (b.kind === 'tempt') return '<p>' + t('held_ok') + back + '</p>' + chips([chip('ia-like', b.at, t('like_this')), chip('ia-share', b.at, ico('send') + t('share'))]);
      list.push(chip('ia-seen', '', t({ lire: 'had_read', ecouter: 'heard' }[d] || 'seen')));
      if (d === 'sortir' && !c.price.free) list.push(chip('ia-dear', '', t('dear')));
      if (d === 'sortir' || d === 'cinema') list.push(chip('ia-far', '', t('far')));
      if (begin > 14 * 60) list.push(chip('ia-late', '', t('late')));
      if ((d === 'maison' || d === 'ecouter') && (o.minutes || 0) > 5) list.push(chip('ia-long', '', t('longer')));
      tastes.slice(0, 2).forEach(function (a) { list.push(chip('ia-minus', a.id, t('less_of', esc(a.label)))); });
      return '<p><span>' + t('why_not', esc(brief(c.title))) + '</span>' + back + '</p>' + chips(list);
    }

    /* ---------------------------------------------------------- les idées gardées, et le retour d'après */
    function past() {          /* une sortie ou une séance dont le jour est passé : une question, une fois */
      var k = D.kept.filter(function (x) { return x.day && x.day < paris(0) && !x.said; })[0];
      return k ? line('<b>' + nb(k.title) + '</b><br>' + t(k.door === 'cinema' ? 'ask_cinema' : 'ask_sortir'), [btn('ia-went', k.id, t('yes'), 'btn'), btn('ia-notgone', k.id, t('no'))]) : '';
    }
    function kept() {
      var list = D.kept.filter(function (x) { return !x.said && (!x.day || x.day >= paris(0)); }).slice().reverse(), some = T.all ? list : list.slice(0, SHOW);
      return list.length ? '<h2 class="h">' + t('list_t') + '</h2><ul class="ia-kept">' + some.map(function (k) {
        var gone = k.until && k.until < paris(0), small = k.day ? dayName(k.day) + (k.start ? ', ' + hour(k.start) : '') + (k.place ? ', ' + esc(k.place) : '') : gone ? t('over', esc(k.by)) : [esc(k.author), k.until ? t('until', dateName(k.until)) : ''].filter(Boolean).join(' · ');
        return '<li><a href="' + esc(gone ? sought(k) : k.link || k.url) + '" target="_blank" rel="noopener noreferrer" data-act="ia-open" data-v="' + k.door + '">' + kit.thumb({ image: k.photo && SHOWN[k.photo] !== 'bad' ? k.photo : '', title: k.title }) + '<span><b>' + nb(k.title) + '</b><small>' + small + '</small></span></a>' + (k.day > paris(0) ? btn('ia-send', k.id, ico('send') + t('share_s'), 'btn quiet', ' aria-label="' + esc(t('share')) + '"') : btn('ia-went', k.id, t('did_' + (k.door || 'sortir')), 'btn quiet')) + btn('ia-drop', k.id, ico('x'), 'ia-x', ' aria-label="' + esc(t('remove', k.title)) + '"') + '</li>';
      }).join('') + '</ul>' + (some.length < list.length ? btn('ia-all', '', t('list_all', list.length), 'lnk') : '') : '';
    }
    function hold(c) {
      var o = c.offer || {}, out = !c.k;
      if (isHeld(c)) return;
      D.kept.push({ id: c.id, door: T.door, title: c.title, day: out ? c.when.day : o.day || '', start: o.start || 0, place: out ? c.place.name || c.place.street : o.room || '', author: c.author || c.show || '', by: o.by || '', until: o.until ? o.until.day : '', url: c.url || main(c)[1], link: main(c)[1], price: out ? (c.price.free ? 0 : c.price.full || c.price.low || 0) : 0, aspects: c.aspects, photo: (c.photo || {}).url || '' });
      save();
    }
    function askTried() {          /* « J'ai essayé » : cela valait-il la peine, l'aurait-on trouvée seul, ce qui a plu */
      var a = asking, head = '<h2 id="pop-t">' + nb(a.title) + '</h2>';
      if (!a.v) return kit.popup(head + '<p>' + t('worth') + '</p><div class="ia-3">' + [['yes', t('yes')], ['mid', t('mid')], ['no', t('no')]].map(function (x) { return btn('ia-worth', x[0], x[1]); }).join('') + '</div>', true);
      if (!a.found) return kit.popup(head + '<p>' + t('found_t') + '</p><div class="ia-col">' + [['yes', t('found')], ['no', t('knew')], ['x', t('found_x')]].map(function (x) { return btn('ia-found-by', x[0], x[1]); }).join('') + '</div>', true);
      kit.popup(head + (a.v === 'no' ? '' : '<p>' + t('liked_what') + '</p>' + chips(a.aspects.map(function (x) { return chip('ia-liked', x.id, esc(x.label), a.on === x.id); }))) + '<p class="mut small">' + t('thanks') + '</p><div class="pop-go">' + btn('ia-tried', '', t('done'), 'btn') + '</div>', true);
    }

    /* ---------------------------------------------------------- « Pourquoi ? » */
    function whySheet() {
      var c = sheet.card, out = !c.k, o = c.offer || {}, why = [], more = [], chapter = (c.others || []).filter(function (x) { return x.part === 'chapitre'; })[0], d = T.door;
      if (c.role === 'envie') c.wants.forEach(function (w) { why.push('<li><span>' + (w.by || w.how === 'adapte' ? '<b>' + esc(name(w.id)) + '</b><br>' + t('b_proche', esc(w.how === 'adapte' ? t('by_adapte') : lower(w.by))) : t('b_envie', '<b>' + esc(tie(w.how, name(w.id))) + '</b>')) + '</span></li>'); });
      c.because.forEach(function (b) { why.push('<li><span>' + (b.kind === 'more' ? '<b>' + esc(upper(nearTo(b))) + '</b>' : t('b_' + (b.kind === 'grid' && D.first.some(function (x) { return 'grid:' + x.id === b.id; }) ? 'note' : b.kind), '<b>' + esc(tie(b.how, b.label, b.by)) + '</b>')) + (b.kind !== 'more' && b.by && b.by !== b.label ? ' <small>(' + esc(lower(b.by)) + ')</small>' : '') + '</span>' + (b.kind === 'more' ? '' : btn('ia-off', b.id, t('ignore'), 'lnk')) + '</li>'); });
      if (c.lead_by && c.lead_by.to) why.push('<li><span>' + t('b_' + c.role, '<b>' + esc(c.lead_by.from.join(', ')) + '</b>', '<b>' + esc(c.lead_by.to) + '</b>') + ' <small>' + t('b_' + c.role + '_o') + '</small></span></li>');
      if (c.role === 'decouverte') why.push('<li><span>' + t('b_new') + '</span></li>');
      if (!why.length) why.push('<li><span>' + t('b_moment') + '</span></li>');
      if (out) more = [['cal', when(c)], ['pin', [esc(upper(c.place.name)), esc(c.place.street), esc(c.place.zip)].filter(Boolean).join(', ')], ['euro', [cost(c.price), c.book ? t('book_' + c.book) : '', who(c), c.pmr ? t('pmr') : '', c.lsf ? t('lsf') : ''].filter(Boolean).join(' · ')]];
      else {
        more = rowsOf(c);
        if (o.type === 'seance') more[1] = ['pin', [esc(o.room), esc(o.street), t('ward', wardName(o.ward))].filter(Boolean).join(', ')];
        if (c.minutes && o.type === 'seance') more.push(['clock', length(c.minutes)]);
        if (c.other) more.push(['reel', t('orig', esc(c.other))]);
      }
      kit.note(nb(c.title), '<div class="ia-in">' + (c.role === 'moment' ? '' : '<p class="ia-r">' + (away(c) ? t('r_proche', esc(name(c.wants[0].id))) : t('r_' + c.role)) + '</p>') + '<ul class="ia-by">' + why.join('') + '</ul><h3>' + t('fix') + '</h3><ul class="ia-pm">' + c.aspects.map(function (a) {
        return '<li><span>' + esc(upper(a.label)) + '</span>' + btn('ia-less', a.id, t('less'), 'btn quiet', ' aria-label="' + esc(t('less_of', a.label)) + '"') + btn('ia-more', a.id, t('plus'), 'btn quiet', ' aria-label="' + esc(t('more_of', a.label)) + '"') + '</li>';
      }).join('') + '</ul>' + chips([chip('ia-like', sheet.at, t('like_this')), chip('ia-w-seen', '', t({ lire: 'had_read', ecouter: 'heard' }[d] || 'seen')), out ? chip('ia-w-tried', '', t('did_' + d)) : '', out && !c.price.free ? chip('ia-w-dear', '', t('dear')) : '', d === 'sortir' || d === 'cinema' ? chip('ia-w-far', '', t('far')) : '', (out ? c.when.start : o.start) > 14 * 60 ? chip('ia-w-late', '', t('late')) : '', (d === 'maison' || d === 'ecouter') && o.minutes > 5 ? chip('ia-w-long', '', t('longer')) : ''].filter(Boolean)) +
        '<h3>' + t('sheet') + '</h3>' + (c.sub ? '<p class="ia-full" dir="auto">' + nb(upper(c.sub)) + '</p>' : '') + (c.k && byline(c) ? '<p class="ia-who">' + esc(byline(c)) + '</p>' : '') + (c.lead ? '<p class="ia-full" dir="auto">' + nb(upper(c.lead)) + '</p>' : '') + (c.told ? '<p class="mut small">' + t('told', '<a href="' + esc(c.told.page) + '" target="_blank" rel="noopener noreferrer">' + esc(c.told.by) + '</a>') + (c.told.by === 'Wikipédia' ? t('told_free') : '') + '</p>' : '') + factList(more) +
        (chapter ? '<p><a class="ia-imp" href="' + esc(chapter.url) + '" target="_blank" rel="noopener noreferrer" data-act="ia-open">' + t('chapter_go', length(chapter.minutes)) + '</a></p>' : '') + sourceLine(c.src) + photoLine(c.photo) + '</div><div class="pop-go">' + link(c, 'btn') + btn('ia-share', sheet.at, ico('send') + t('share_s'), 'btn quiet', ' aria-label="' + t('share') + '"') + '</div>');
    }
    var CODES = { vost: 'VOST', vo: 'VO', fr: 'VO', vf: 'VF', vfst: 'VFST', sme: 'VF SME' };          /* comme sur la page du cinéma */
    function timesSheet() {          /* les autres séances de ce film qui conviennent à la demande, jour par jour */
      var c = sheet.card, by = {};
      [c.offer].concat(c.others).forEach(function (s) { (by[s.day] = by[s.day] || []).push(s); });
      kit.note(nb(c.title), '<div class="ia-in">' + Object.keys(by).sort().map(function (day) {
        return '<h3>' + upper(dayName(day, true)) + '</h3><ul class="ia-times">' + by[day].sort(function (a, b) { return a.start - b.start; }).map(function (s) { return '<li><a href="' + esc(s.url || c.url) + '" target="_blank" rel="noopener noreferrer" data-act="ia-open"><b>' + hour(s.start) + '</b><span>' + roomOf(s) + '</span><small' + (s.version ? ' title="' + t('v_' + s.version) + '">' + CODES[s.version] : '>') + '</small></a></li>'; }).join('') + '</ul>';
      }).join('') + '</div><div class="pop-go"><a class="btn quiet" href="' + esc(c.url) + '" target="_blank" rel="noopener noreferrer" data-act="ia-open">' + t('times_all') + '</a></div>');
    }
    function source(id) { return A.sources.filter(function (s) { return s.id === id; })[0] || A.sources[0]; }
    function rights(s) { return /^(?:ODbL|Licence Ouverte|Domaine public|CC)/i.test(s.licence) ? ' (' + esc(s.licence) + ')' : ''; }          /* une vraie licence se cite ; le reste se lit chez l'éditeur */
    function cite(id) { var s = source(id); return '<a href="' + esc(s.url) + '" target="_blank" rel="noopener noreferrer">' + (id === 'bibliotheques' ? t('c_libs') : esc(s.name)) + '</a>' + rights(s); }
    function sourceLine(id) { var s = source(id); return '<p class="mut small">' + '<a href="' + esc(s.url) + '" target="_blank" rel="noopener noreferrer">' + esc(s.name) + '</a>' + (s.by !== s.name ? ', ' + esc(s.by) : '') + rights(s) + (id === 'paris' && A.at ? ', ' + t('read_on', dayName((X && X.at || A.at).slice(0, 10))) : '') + '</p>'; }
    function cover() {          /* ce que cette porte connaît, et d'où cela vient */
      var d = T.door, s = X && X.stock || {}, n = kit.num, read = X && (X.stock && X.stock.read || X.at), from = { cinema: ['messeances'], maison: ['arte', 'bibliotheques'], lire: ['bibliotheques'] }[d];
      var count = !s.n ? '' : d === 'cinema' ? t('c_cinema', n(s.n), n(s.rooms || 0)) : d === 'maison' ? t('c_maison', n(s.n), n(s.online || 0)) : t('c_' + d, n(s.n));
      return '<p class="mut small">' + [count, from ? (count ? lower : upper)(t('c_from', from.length > 1 ? t('c_and', cite(from[0]), cite(from[1])) : cite(from[0]))) : count ? '' : t('c_from', t('c_pubs', A.sources.filter(function (s) { return s.audio; }).length)), read ? t('read_on', dayName(read.slice(0, 10))) : ''].filter(Boolean).join(', ') + '</p>';
    }
    function foot() {
      var d = T.door, publishers = d === 'ecouter' ? A.sources.filter(function (s) { return s.audio; }).map(function (s) { return s.name; }).join(', ') : '';
      var about = { cinema: [1, 2, 3], maison: [1, 2, 3], lire: [1, 2], ecouter: [1, 2, 3] }[d], aside = d === 'lire' || d === 'ecouter' || d === 'maison';
      return '<div class="ia-foot">' + (!d ? '<p class="mut small">' + t('advice') + '</p>' : d === 'sortir' ? sourceLine('paris') : cover()) + kit.tip('ia-how', t(about ? 'c_t' : 'how'), (about ? kit.points(about.map(function (n) { return t('c_' + d + '_' + n, esc(publishers)); }).concat(aside ? t('c_aside') : [])) + '<h3>' + t('how') + '</h3>' : '') +
        kit.points([1, 2, 3, 7].concat(A.channels && A.channels.musique === 'actif' && (!d || d === 'sortir' || d === 'ecouter') ? 6 : [], 4, 5, 8).map(function (n) { return t('how_' + n); })) + '<p>' + t('advice') + '</p>' + (d ? '' : arts())) + '</div>';
    }

    /* ---------------------------------------------------------- « Affiner » : les envies, douze références, une recherche, l'import */
    function askSheet() {
      kit.popup('<h2 id="pop-t">' + t(T.door) + '</h2>' + '<div class="ia-in">' + fields(true) + '</div><div class="pop-go">' + btn('ia-go', '', t('go'), 'btn') + '</div>', true);
    }
    function keepPlace(paint) { var p = $('pop'), y = p.open ? p.scrollTop : 0; paint(); p.scrollTop = y; }
    function refine() {
      var s = now(), forms = Object.keys(sheet.forms || {}).sort(function (a, b) { return sheet.forms[b] - sheet.forms[a]; }), picked = picks();
      kit.popup('<h2 id="pop-t">' + t('refine') + '</h2><div class="ia-in">' + (T.door === 'sortir' && forms.length ? '<h3>' + t('wishes') + '</h3>' + chips(forms.slice(0, 10).map(function (f) { return chip('ia-form', 'f:' + f, esc(A.forms[f]) + ' <small>' + kit.num(sheet.forms[f]) + '</small>', s.wants.indexOf('f:' + f) > -1); })) : '') +
        '<div class="tip-h"><h3>' + t('twelve') + '</h3>' + kit.tip('ia-12', t('twelve'), '<p>' + t('twelve_i') + '</p><p>' + t('private_i') + '</p>') + '</div>' + (sheet.grid ? '<div class="ia-grid">' + sheet.grid.map(function (g) { return btn('ia-pick', g.id, '<span>' + esc(g.label) + '</span>', '', ' aria-pressed="' + (picked.indexOf(g.id) > -1) + '"'); }).join('') + '</div>' : '<p class="mut small">…</p>') +
        '<div class="ia-find">' + ico('find') + '<input type="search" id="ia-q" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="' + esc(t('find')) + '" aria-label="' + esc(t('find')) + '" value="' + esc(sheet.q || '') + '"></div><ul class="ia-found" id="ia-found">' + foundRows() + '</ul>' + (picked.length ? '<ul class="ia-picked">' + picked.map(pickedRow).join('') + '</ul>' : '') + starts() +
        btn('ia-import', '', t('imp'), 'lnk ia-imp') + '</div><div class="pop-go">' + btn('ia-go', '', t('go'), 'btn') + '</div>', true);
    }
    function picks() { return now().wants.filter(function (w) { return !/^[flt]:/.test(w); }).concat(T.refs.map(function (r) { return r.id; })); }
    function pickedRow(id) {
      var ref = T.refs.filter(function (r) { return r.id === id; })[0], open = sheet.open === id;
      return '<li><div><b>' + esc(name(id)) + '</b>' + btn('ia-precise', id, ref && ref.v !== 'like' ? sign(ref.v) : ref ? t('like') : t('precise'), 'lnk', ' aria-expanded="' + open + '"') + btn('ia-pick', id, ico('x'), 'ia-x', ' aria-label="' + esc(t('remove', name(id))) + '"') + '</div>' + (open ? '<div class="ia-lv">' + VAL.map(function (v) { return btn('ia-grade', v, sign(v), '', ' aria-pressed="' + !!(ref && ref.v === v) + '"'); }).join('') + '</div>' + btn('ia-dunno', id, t('dunno'), 'lnk') + (ref ? btn('ia-grade', 'wish', t('only_wish'), 'lnk') : '') : '') + '</li>';
    }
    /* Chercher un nom dans l'index déjà sur l'appareil : rien n'est envoyé */
    function plain(x) { return x.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/œ/g, 'oe').replace(/[^\p{L}\p{N}]+/gu, ' ').trim(); }
    function bare(x) { return plain(x.replace(/ \([^)]*\)$/, '')).replace(/^(?:l|le|la|les|un|une|the|a) /, ''); }
    function index() {
      if (IDX && IDX.lang === kit.lang()) return Promise.resolve(IDX);
      return kit.api('GET', 'myia/index').then(function (d) { IDX = d.rows.map(function (r) { return { id: r[0], fr: r[1], en: r[2], kind: r[3], hint: r[4], a: bare(r[1]), b: r[2] ? bare(r[2]) : '' }; }); IDX.lang = kit.lang(); return IDX; });
    }
    function label(r) { return (kit.lang() === 'fr' ? r.fr || r.en : r.en || r.fr).replace(/ \([^)]*\)$/, ''); }
    function kindOf(r) { return STR['k_' + r.kind] ? t('k_' + r.kind) : ''; }
    function look(text, most) {
      var q = bare(text), out;
      if (!IDX || q.length < 2) return [];
      out = IDX.map(function (r) { var s = r.a === q || r.b === q ? 0 : r.a.indexOf(q) === 0 || (r.b && r.b.indexOf(q) === 0) ? 1 : (' ' + r.a).indexOf(' ' + q) > -1 || (' ' + r.b).indexOf(' ' + q) > -1 ? 2 : 9; return [s, r]; }).filter(function (x) { return x[0] < 9; });
      return out.sort(function (x, y) { return x[0] - y[0] || (x[1].kind === 'gout' ? -1 : 0) - (y[1].kind === 'gout' ? -1 : 0) || x[1].a.length - y[1].a.length; }).slice(0, most || 6).map(function (x) { return x[1]; });
    }
    function rowOf(r, act, v) { return '<li>' + btn(act, v === undefined ? r.id : v, '<b>' + esc(label(r)) + '</b><small>' + esc([kindOf(r), r.hint].filter(Boolean).join(' · ')) + '</small>', '') + '</li>'; }
    function lift(el) {                         /* le champ monte en haut de la fenêtre : ce qu'on trouve se voit, même avec le clavier d'un téléphone */
      var box = el.closest('dialog');
      if (box && el.value.length > 1) box.scrollTop += el.getBoundingClientRect().top - box.getBoundingClientRect().top - 18;
    }
    function foundRows() { return sheet.q && sheet.q.length > 1 ? FOUND.length ? FOUND.map(function (r) { return rowOf(r, 'ia-found'); }).join('') : '<li class="mut small">' + t('find_none') + '</li>' : ''; }
    function pick(id, text) {          /* un simple choix est une envie ; un second appui la retire */
      var s = now(), on = picks().indexOf(id) > -1;
      if (on) { s.wants = s.wants.filter(function (w) { return w !== id; }); T.refs = T.refs.filter(function (r) { return r.id !== id; }); if (sheet && sheet.open === id) sheet.open = ''; }
      else {
        if (picks().length >= PICKS) { kit.toast(t('three_max')); return false; }
        if (s.wants.length >= WANTS) { kit.toast(t('six_max')); return false; }
        if (text) T.names[id] = text;
        s.wants = s.wants.concat([id]);
      }
      s.close = false; save();
      return true;
    }

    /* « Retrouver mes goûts avec mon IA ». Le texte collé est une donnée, pas une consigne : seules comptent les lignes au format demandé, liens et balises
       retirés, cinq au plus. Rien n'est choisi d'avance. */
    var TYPES = [[/film|movie/, 'film'], [/s[ée]rie|show/, 'serie'], [/livre|roman|book|novel|bd|manga|essai/, 'livre'], [/artist|groupe|band|chant|music|singer|rapp/, 'artiste'], [/auteur|[ée]crivain|author|writer/, 'auteur'], [/r[ée]alisat|cin[ée]aste|director/, 'cineaste'], [/peint|photograph|sculpt|paint/, 'peintre'], [/act(?:eur|rice|or)/, 'acteur'], [/genre|sortie|outing|type/, 'gout'], [/jeu|game/, 'jeu']];
    function typeOf(text) { var x = plain(text), k = TYPES.filter(function (p) { return p[0].test(x) || p[0].test(text.toLowerCase()); })[0]; return k ? k[1] : ''; }
    function readPaste(text) {
      var out = [], had = {};
      String(text).slice(0, MAX_TEXT).split(/\r?\n/).some(function (row) {
        var m, parts, title;
        row = row.replace(/!?\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/<[^>]*>/g, ' ').replace(/\b(?:https?:\/\/|www\.)\S+/gi, ' ').replace(/[*_`#>"“”«»]/g, ' ').replace(/\s+/g, ' ').trim().replace(/^(?:[-•–—]|\d+[.)])\s*/, '').replace(/^\|\s*/, '');
        m = /^(j\s?['’]\s?aime|(?:à|a) d[ée]couvrir|i like|i love|to discover)\s*[|:]\s*(.+)$/i.exec(row);
        if (!m) return false;
        parts = m[2].split('|').map(function (x) { return x.trim(); });
        if (parts.length === 1) parts = ['', parts[0]];
        title = parts[1].slice(0, 90);
        if (!title || had[plain(title)] || /^(?:titre ou nom|title or name)$/i.test(title)) return false;
        had[plain(title)] = 1;
        out.push({ like: !/couvrir|discover/i.test(m[1]), type: parts[0].slice(0, 40), title: title, by: (parts[2] || '').slice(0, 60), pick: '', say: '', q: '' });
        return out.length === MAX_REFS;
      });
      return out;
    }
    function match(x) {          /* une correspondance n'est sûre que si elle est seule */
      var q = bare(x.title), all = IDX.filter(function (r) { return q && (r.a === q || r.b === q); }), kind = typeOf(x.type), by = plain(x.by), some;
      if (all.length > 1 && kind) { some = all.filter(function (r) { return r.kind === kind; }); if (some.length) all = some; }
      if (all.length > 1 && by) { some = all.filter(function (r) { return by.split(' ').some(function (w) { return w.length > 3 && plain(r.hint + ' ' + r.fr).indexOf(w) > -1; }); }); if (some.length) all = some; }
      x.found = all.slice(0, 4); x.pick = all.length === 1 ? all[0].id : '';
      if (!all.length) { x.q = x.title; x.found = look(x.title, 4); x.lost = true; }
      return x;
    }
    function oddly(x, r) {          /* « personnage », « émission », « analyse »… alors que la page est un livre : ce sont deux choses différentes, à la personne de dire */
      var kind = typeOf(x.type), k = kindOf(r);
      return x.type && k && kind !== r.kind && !/^(?:oeuvre|culture)$/.test(plain(x.type)) ? '<small class="ia-odd">' + t('odd', esc(k), esc(lower(x.type))) + '</small>' : '';
    }
    function importSheet() {
      var html = '<h2 id="pop-t">' + t('imp') + '</h2>', lang = kit.lang() === 'fr' ? 0 : 1;
      if (!IMP.rows) html += '<ol class="ia-steps"><li><p>' + t('imp_1') + '</p>' + btn('ia-copy', '', t('imp_copy'), 'btn') + '<details><summary>' + t('imp_read') + '</summary><p class="ia-prompt">' + esc(PROMPT[lang]) + '</p></details></li><li><p>' + t('imp_2') + '</p><textarea id="ia-paste" rows="5" maxlength="' + MAX_TEXT + '" autocomplete="off" spellcheck="false" aria-label="' + esc(t('imp_2')) + '"></textarea><p class="mut small">' + t('imp_3') + '</p></li></ol><div class="pop-go">' + btn('ia-review', '', t('imp_go'), 'btn') + btn('ia-imp-no', '', t('imp_no')) + '</div>';
      else if (!IMP.rows.length) html += '<p>' + t('imp_0') + '</p><div class="pop-go">' + btn('ia-imp-no', '', t('imp_no'), 'btn') + '</div>';
      else html += '<h3>' + t('imp_t') + '</h3><p class="mut small">' + t('imp_s') + '</p><ul class="ia-rev">' + IMP.rows.map(function (x, i) {
        var r = x.found.filter(function (y) { return y.id === x.pick; })[0];
        return '<li><p>' + (x.type ? '<small>' + esc(x.type) + '</small> ' : '') + '<b dir="auto">' + esc(x.title) + '</b>' + (x.by ? ' <small>' + esc(x.by) + '</small>' : '') + '</p>' +
          (r ? '<p class="ia-hit"><span>' + esc([label(r), kindOf(r), r.hint].filter(Boolean).join(' · ')) + '</span>' + btn('ia-repick', i, t('change'), 'lnk') + '</p>' + oddly(x, r) : '<p class="mut small">' + t(x.lost ? 'not_found' : 'which') + '</p>' + (x.lost ? '<input type="search" class="ia-q2" data-i="' + i + '" value="' + esc(x.q) + '" autocomplete="off" aria-label="' + esc(t('find')) + '">' : '') + '<ul class="ia-found" id="ia-f' + i + '">' + x.found.map(function (y) { return rowOf(y, 'ia-match', i + ' ' + y.id); }).join('') + '</ul>') +
          '<div class="seg" role="group" aria-label="' + esc(x.title) + '">' + ['like', 'seek', 'skip'].map(function (k) { return btn('ia-say', i + ' ' + k, t(k), '', ' aria-pressed="' + (x.say === k) + '"' + (k !== 'skip' && !x.pick ? ' disabled' : '')); }).join('') + '</div></li>';
      }).join('') + '</ul><div class="pop-go">' + btn('ia-imp-use', '', t('imp_use'), 'btn', IMP.rows.some(function (x) { return x.pick && (x.say === 'like' || x.say === 'seek'); }) ? '' : ' disabled') + btn('ia-imp-no', '', t('imp_no')) + '</div>';
      kit.popup(html, true);
    }

    /* ---------------------------------------------------------- les réglages de MyIA */
    function settings() {
      function box(k, title, html, info) { return '<section class="card set"><div class="set-h"><h2>' + title + '</h2>' + (info ? kit.tip('ia-s-' + k, title, '<p>' + info + '</p>') : '') + '</div>' + html + '</section>'; }
      function pickOne(k, label, now, options) { return '<h3>' + label + '</h3><div class="seg" role="group" aria-label="' + esc(label) + '">' + options.map(function (o) { return btn('ia-tune', k + ' ' + o[0], o[1], '', ' aria-pressed="' + (o[0] === now) + '"'); }).join('') + '</div>'; }
      function money(k, label) { return '<label>' + label + '<span class="ia-eur"><input type="number" inputmode="numeric" min="0" max="1000" step="1" data-ia-money="' + k + '" value="' + (D.budget[k] === null ? '' : D.budget[k]) + '" placeholder="–"> €</span></label>'; }
      var w = spent(monday()), m = spent(paris(0).slice(0, 8) + '01'), left = P.seen.concat(P.lived);
      return '<a class="back" href="#reco">' + t('back') + '</a><h1 class="h" tabindex="-1">' + t('settings') + '</h1>' +
        box('read', t('set_read'), '<ul class="rules">' + ['notes', 'news', 'memory', 'common'].map(function (k) { return '<li><button type="button" role="switch" aria-checked="' + P.may[k] + '" data-act="ia-may" data-v="' + k + '"><i aria-hidden="true"></i><span><b>' + t('m_' + k) + '</b><small>' + t('m_' + k + '_s') + '</small></span><em></em></button></li>'; }).join('') + '</ul>' +
          (P.known.length ? '<div class="tip-h"><h3>' + t('set_from') + '</h3>' + (P.known.some(function (k) { return k.kind === 'note'; }) ? kit.tip('ia-hold', t('set_from'), '<p>' + t('hold_i') + '</p>') : '') + '</div><div class="chips wrap">' + P.known.map(function (k) { return k.kind === 'note' ? btn('ia-hold', k.ref, esc(k.label), '', ' aria-pressed="' + !!k.kept + '"') : '<span class="ia-f">' + esc(k.label) + '</span>'; }).join('') + '</div>' : ''), t('set_read_i') + ' ' + t('from_j')) +
        box('first', t('set_first'), '<p class="mut small">' + (firsts().length ? many('d', firsts().length) : t('d_0')) + '</p><div class="go">' + btn('ia-again', '', t('d_more')) + '</div>', t('d_j') + '</p><p>' + t('d_k')) +
        box('model', t('set_model'), pickOne('model', t('model'), P.model, [['renforce', t('renforce')], ['temoin', t('temoin')]]) + pickOne('decouverte', t('tune_decouverte'), P.tune.decouverte, [0, 10, 20, 30].map(function (n) { return [n, kit.pct(n)]; })) + (P.model === 'temoin' ? '' : ['variete', 'gouts'].map(function (k) { return pickOne(k, t('tune_' + k), P.tune[k], [0, 1, 2].map(function (n) { return [n, t('t_' + n)]; })); }).join('')), t('set_model_i')) +
        box('money', t('set_money'), '<div class="ia-money">' + money('out', t('per_out')) + money('week', t('per_week')) + money('month', t('per_month')) + '</div>' + (w || m ? '<p class="mut small">' + t('spent_w', kit.num(w)) + ' · ' + t('spent_m', kit.num(m)) + ' ' + btn('ia-zero', '', t('zero'), 'lnk') + '</p>' : ''), t('set_money_i')) +
        box('kept', t('set_kept'), (left.length ? '<ul class="ia-kept">' + left.map(function (x) { return '<li><span><b>' + esc(x.title) + '</b><small>' + (x.v ? t('tried') : t('seen')) + '</small></span>' + btn('ia-lose', x.id, ico('x'), 'ia-x', ' aria-label="' + esc(t('remove', x.title)) + '"') + '</li>'; }).join('') + '</ul>' : '<p class="mut small">' + t('kept_0') + '</p>') + '<div class="go">' + btn('ia-wipe', '', t('wipe'), 'btn danger') + '</div>', '');
    }
    function prefs(change, message) {
      return kit.api('PUT', 'myia/preferences', change).then(function (d) { P = d; named(P.known); if ($('ia-set')) $('ia-set').innerHTML = settings(); if (message) kit.toast(message); return d; });
    }

    /* ---------------------------------------------------------- les gestes */
    function shut() { if ($('pop').open) $('pop').close(); sheet = null; }
    function redo() { if (sheet && sheet.kind === 'ask') keepPlace(askSheet); else if (sheet && sheet.kind === 'refine') keepPlace(refine); else draw(); }
    function setAsk(k, v) { if (sheet) sheet.more = !!$('pop').querySelector('.ia-more[open]'); var a = D.ask[T.door]; a[k] = v; if (k === 'when' || k === 'part') a.before = null; save(); redo(); }
    function without(i) { now().cards = now().cards.map(function (c, n) { return n === i ? null : c; }); }
    function put(kind, at, c, extra) { now().bar = Object.assign({ kind: kind, at: at, card: c }, extra); }
    function gone() { var b = now().bar, s = now(); s.acts = s.acts.filter(function (a) { return !(a.do === 'other' && a.card === b.card.id); }); return b.card; }          /* la raison remplace le simple « Autre idée » : les voisines peuvent revenir */
    function newLimit(change) {          /* une nouvelle limite : toutes les cartes sont revérifiées, le sujet n'est pas rejeté */
      var s = now(), b = s.bar, was = s.back ? s.back.was : snap();
      if (waiting) return;
      gone(); change(D.ask[T.door]); s.bar = null; save();
      ask().then(function () { s.back = { act: token(), was: was }; put('said', b.at, b.card, { text: t('ok') }); save(); draw(); }, function (err) { restore(was); draw(); kit.oops(err); });
    }
    function swap(i) { var c = now().cards[i]; if (!c) return; act({ do: 'other', card: c.id }, function () { without(i); now().bar = null; }).then(function () { put('other', Math.min(i, Math.max(0, now().cards.length - 1)), c); draw(); say(i); }, function () {}); }
    function say(i) { var c = now().cards[i], el = c && document.querySelector('.ia-card[data-id="' + CSS.escape(c.id) + '"]'); if (el) el.focus({ preventScroll: true }); }
    function limitFrom(kind) { var c = sheet.card, i = sheet.at; shut(); act({ do: 'other', card: c.id }, function () { without(i); }).then(function () { put(kind, Math.min(i, Math.max(0, now().cards.length - 1)), c); draw(); }, function () {}); }
    function seen(c, i) {
      var on = P.may.memory;
      if (!now().bar || now().bar.card.id !== c.id) without(i);
      return act({ do: 'seen', card: c.id }, function () { if (c.k) T.gone = T.gone.concat(c.q ? [c.k, c.q] : [c.k]).slice(-200); now().acts = now().acts.filter(function (a) { return !(a.do === 'other' && a.card === c.id); }); }, on ? { keep: true } : null).then(function () { put('said', Math.min(i, Math.max(0, now().cards.length - 1)), c, { text: t(on ? 'seen_kept' : 'seen_ok'), ask: !on }); save(); draw(); }, function () {});
    }
    function count(what, door) { kit.api('POST', 'myia/count', { door: door || 'sortir', what: what }).catch(function () {}); }
    function answer(change) { var q = X.question; now().asked = now().asked.concat([q.id]).slice(-20); if (change) change(q); save(); if (change) restart(); else draw(); }

    function enter(door) {          /* ouvrir une porte : ses questions la première fois, ses idées ensuite */
      T.door = door; X = null;
      if (tab() === 'regarder') D.look = door;
      save();
      if (!D.ready[door]) draw(); else if (now().cards.length) { draw(); ask().catch(kit.oops); } else restart();
      window.scrollTo(0, 0); reread(door);
    }

    /* « Approfondir ce sujet », depuis un article : Lire s'ouvre sur ces mots. Sans sujet connu, le champ attend le mot du lecteur. L'article, lui, n'est transmis à personne. */
    function deepen(words) {
      open();
      var s = T.lire;
      Object.assign(s, { words: words.replace(/\s*\([^)]*\)\s*$/, '').slice(0, 60).trim(), cards: [], close: false, bar: null });
      T.door = 'lire'; T.focus = !s.words; D.ready.lire = !!s.words; X = null; save();
    }

    /* Proposer une idée à quelqu'un : le titre, le jour, le lieu et l'adresse publique de la fiche. Rien sur soi, ni sur la raison */
    function send(title, day, place, url) {
      var text = title + (day ? ', ' + (day === paris(0) || day === paris(1) ? new Date(day + 'T12:00:00Z').toLocaleDateString(kit.lang() === 'fr' ? 'fr' : 'en-GB', { timeZone: 'UTC', weekday: 'long', day: 'numeric', month: 'long' }) : dayName(day, true)) : '') + (place ? ', ' + place : '');
      if (navigator.share) navigator.share({ title: title, text: text, url: url }).catch(function () {});
      else if (navigator.clipboard) navigator.clipboard.writeText(text + ' ' + url).then(function () { kit.toast(t('copied')); }, function () {});
    }

    var acts = {
      'ia-rate': function (el) { rate(kit.deck.level(el)); }, 'ia-begin': begin, 'ia-back': function () { D.first = D.first.slice(0, -1); save(); cards().then(dealt); },
      'ia-again': function () { D.begun = false; delete D.deck; T.door = ''; DOORS.forEach(function (d) { T[d].cards = []; }); save(); location.hash = 'reco'; },
      'ia-tab': function (el, v) { enter(v === 'regarder' ? D.look : v); }, 'ia-door': function (el, v) { enter(v); },
      'ia-kind': function (el, v) { setAsk('form', v === 'any' ? '' : v); }, 'ia-where': function (el, v) { setAsk('where', v === 'any' ? '' : v); }, 'ia-version': function (el, v) { setAsk('version', v === 'any' ? '' : v); },
      'ia-when': function (el, v) { setAsk('when', v); }, 'ia-cap': function (el, v) { setAsk('cap', v === 'any' ? null : +v); }, 'ia-minutes': function (el, v) { setAsk('minutes', +v || null); }, 'ia-part': function (el, v) { setAsk('part', v === 'none' ? '' : v); }, 'ia-flag': function (el, v) { setAsk(v, !D.ask[T.door][v]); },
      'ia-ask': function () { sheet = { kind: 'ask' }; askSheet(); },
      'ia-go': function () { D.ready[T.door] = true; now().close = false; save(); shut(); restart(); window.scrollTo(0, 0); },
      'ia-unword': function () { now().words = ''; save(); restart(); }, 'ia-close': function () { now().close = true; save(); restart(); }, 'ia-anywhere': function () { D.ask.maison.where = ''; save(); restart(); },
      'ia-open': function (el, v) { count('opened', v || T.door); },          /* ouvrir un lien n'est pas aimer : un total par porte, sans dire lequel */
      'ia-times': function (el, v) { var c = now().cards[+v]; if (!c) return; sheet = { kind: 'times', card: c, at: +v }; timesSheet(); }, 'ia-all': function () { T.all = true; save(); draw(); },
      'ia-refine': function () {
        var mine = sheet = { kind: 'refine', q: '' };
        FOUND = []; refine();
        kit.api('POST', 'myia/recommend', body({ grid: true, forms: T.door === 'sortir', close: true })).then(function (d) { if (sheet !== mine) return; d.grid.forEach(function (g) { T.names[g.id] = g.label; }); mine.grid = d.grid; mine.forms = d.forms || {}; keepPlace(refine); }, kit.oops);
      },
      'ia-form': function (el, v) { var s = now(), on = s.wants.indexOf(v) > -1; if (!on && s.wants.length >= WANTS) { kit.toast(t('six_max')); return; } s.wants = on ? s.wants.filter(function (w) { return w !== v; }) : s.wants.concat([v]); save(); keepPlace(refine); },
      'ia-pick': function (el, v) { if (pick(v)) keepPlace(refine); },
      'ia-found': function (el, v) { var r = FOUND.filter(function (x) { return x.id === v; })[0]; if (r && picks().indexOf(v) < 0 && !pick(v, label(r))) return; sheet.q = ''; FOUND = []; keepPlace(refine); },
      'ia-precise': function (el, v) { sheet.open = sheet.open === v ? '' : v; keepPlace(refine); },
      'ia-grade': function (el, v) {
        var id = sheet.open, s = now();
        T.refs = T.refs.filter(function (r) { return r.id !== id; }); s.wants = s.wants.filter(function (w) { return w !== id; });
        if (v === 'wish') s.wants = s.wants.concat([id]); else T.refs = T.refs.concat([{ id: id, v: +v }]);
        save(); keepPlace(refine);
      },
      'ia-dunno': function (el, v) { pick(v); if (sheet.grid) sheet.grid = sheet.grid.filter(function (g) { return g.id !== v; }); keepPlace(refine); },          /* « Je ne connais pas » : aucun effet, la case s'en va */
      'ia-want': function (el, v) { now().wants = now().wants.filter(function (w) { return w !== v; }); now().close = false; save(); restart(); },
      'ia-ref': function (el, v) { T.refs = T.refs.filter(function (r) { return r.id !== v; }); delete T.sides[v]; save(); restart(); },
      'ia-seek': function (el, v) { T.seeks = T.seeks.filter(function (x) { return x !== v; }); save(); restart(); },

      'ia-tempt': function (el, v) {          /* garder n'est pas aimer : la liste change, pas les idées */
        var i = +v, c = now().cards[i], on = c && isHeld(c);
        if (!c) return;
        if (on) D.kept = D.kept.filter(function (k) { return k.id !== c.id; }); else { hold(c); count('tempt', T.door); }
        if (!on) put('tempt', i, c); else if (now().bar && now().bar.kind === 'tempt') now().bar = null;
        save(); draw();
      },
      'ia-like': function (el, v) {          /* « Plus comme ça » : cette idée reste, les autres sont refaites d'après elle */
        var i = +v, c = sheet && sheet.card || now().cards[i];
        shut();
        act({ do: 'more', card: c.id }, function () { now().bar = null; now().cards = now().cards.map(function (x, n) { return n === i ? x : null; }); }).then(function () { var close = X.cards.some(function (x) { return x.id !== c.id && x.because.some(function (b) { return b.kind === 'more'; }); }); put('said', Math.min(i, Math.max(0, now().cards.length - 1)), c, { text: t(close ? 'liked_ok' : 'liked_no') }); save(); draw(); }, function () {});
      },
      'ia-other': function (el, v) { swap(+v); },
      'ia-three': function () {
        var s = now(), was = snap(), list = s.cards.filter(Boolean);
        if (waiting) return;
        s.acts = s.acts.concat(list.map(function (c) { return { id: token(), do: 'other', card: c.id }; })); s.cards = []; s.bar = null;
        ask().then(function () { s.back = { act: token(), was: was }; put('said', Math.max(0, s.cards.length - 1), list[0], { text: t('ok') }); save(); draw(); window.scrollTo(0, 0); }, function (err) { restore(was); draw(); kit.oops(err); });
      },
      'ia-surprise': function () {
        var s = now(), was = snap(), i = Math.min(2, s.cards.length - 1), c = s.cards[i];
        if (waiting || !c) return;
        s.acts = s.acts.concat([{ id: token(), do: 'other', card: c.id }]); without(i); s.bar = null;
        ask({ surprise: true }).then(function () { s.back = { act: token(), was: was }; put('said', Math.max(0, s.cards.length - 1), c, { text: t('ok') }); save(); draw(); }, function (err) { restore(was); draw(); kit.oops(err); });
      },
      'ia-undo': undo,
      'ia-seen': function () { var b = now().bar; seen(b.card, b.at); },
      'ia-dear': function () { put('cap', now().bar.at, now().bar.card); draw(); }, 'ia-far': function () { put('far', now().bar.at, now().bar.card); draw(); }, 'ia-late': function () { put('late', now().bar.at, now().bar.card); draw(); }, 'ia-long': function () { put('long', now().bar.at, now().bar.card); draw(); },
      'ia-newcap': function (el, v) { newLimit(function (a) { a.cap = +v; }); }, 'ia-newlate': function (el, v) { newLimit(function (a) { a.before = +v; }); }, 'ia-newlong': function (el, v) { newLimit(function (a) { a.minutes = +v; }); },
      'ia-minus': function (el, v) { var b = now().bar; act({ do: 'less', card: b.card.id, on: v }).then(function () { put('said', b.at, b.card, { text: t('less_of', (b.card.aspects.filter(function (a) { return a.id === v; })[0] || {}).label || '') }); save(); draw(); }, function () {}); },
      'ia-keep': function () { var c = now().bar.card; asking = { card: c }; kit.popup('<h2 id="pop-t">' + t('mem_t') + '</h2><p>' + t('mem_1') + '</p><p class="mut small">' + t('mem_2') + '</p><div class="pop-go">' + btn('ia-mem', '', t('mem_go'), 'btn') + btn('pop-close', '', t('no')) + '</div>'); },
      'ia-mem': function () {
        var c = asking.card, a = now().acts.filter(function (x) { return x.card === c.id && x.do === 'seen'; })[0];
        prefs({ may: { memory: true } }).then(function () { shut(); return a ? ask({ act: a, keep: true }) : null; }).then(function () { put('said', now().bar ? now().bar.at : 0, c, { text: t('seen_kept') }); save(); draw(); }, kit.oops);
      },
      'ia-relax': function () {
        var x = X.relax, a = D.ask[T.door];
        if (x.what === 'prix') a.cap = x.to; else if (x.what === 'loin') a.km = x.to; else if (x.what === 'version') a.version = ''; else if (x.what === 'service') a.where = ''; else if (x.what === 'format') a.form = ''; else if (x.what === 'jour') a.when = T.door === 'sortir' && a.when === 'week' ? 'any_day' : 'week'; else if (x.what === 'heure') { a.part = ''; a.before = null; } else if (x.what === 'reservation') a.nobook = false; else if (x.what === 'duree') a.minutes = x.to; else now().wants = [];
        save(); now().bar = null; ask().catch(kit.oops);
      },
      'ia-hint': function (el, v) { var c = X.cards[0]; act({ do: 'less', card: 'ask:' + token(), on: v }).then(function () { if (c) put('said', 0, now().cards[0], { text: t('less_of', name(v)) }); save(); draw(); }, function () {}); }, 'ia-nohint': function (el, v) { T.hush = (T.hush || []).concat([v]); save(); draw(); },
      'ia-yes': function (el, v) { answer(function (q) { T.names[v] = q.label; now().wants = now().wants.concat([v]).slice(-WANTS); }); }, 'ia-not': function (el, v) { answer(function () { now().acts = now().acts.concat([{ id: token(), do: 'less', card: 'ask:' + token(), on: v }]); }); }, 'ia-pass': function () { answer(); }, 'ia-side': function (el, v) { answer(function (q) { T.sides[q.id] = v; }); },

      'ia-why': function (el, v) { var c = now().cards[+v]; if (!c) return; sheet = { kind: 'why', card: c, at: +v }; whySheet(); },
      'ia-less': function (el, v) { var c = sheet.card, i = sheet.at; shut(); act({ do: 'less', card: c.id, on: v }, function () { now().bar = null; }).then(function () { put('said', Math.min(i, Math.max(0, now().cards.length - 1)), c, { text: t('less_of', c.aspects.filter(function (a) { return a.id === v; })[0].label) }); save(); draw(); }, function () {}); },
      'ia-more': function (el, v) { var c = sheet.card, i = sheet.at; shut(); act({ do: 'more', card: c.id, on: v }, function () { now().bar = null; now().cards = now().cards.map(function (x, n) { return n === i ? x : null; }); }).then(function () { put('said', Math.min(i, Math.max(0, now().cards.length - 1)), c, { text: t('more_of', c.aspects.filter(function (a) { return a.id === v; })[0].label) }); save(); draw(); }, function () {}); },
      'ia-w-seen': function () { var c = sheet.card, i = sheet.at; shut(); seen(c, i); }, 'ia-w-tried': function () { var c = sheet.card; shut(); asking = { id: c.id, door: T.door, title: c.title, aspects: c.aspects, price: 0, at: now().cards.indexOf(c) }; askTried(); },
      'ia-w-dear': function () { limitFrom('cap'); }, 'ia-w-far': function () { limitFrom('far'); }, 'ia-w-late': function () { limitFrom('late'); }, 'ia-w-long': function () { limitFrom('long'); },
      'ia-off': function (el, v) {          /* ignorer un indice, pour cette séance */
        var k = P.known.concat(sheet && sheet.card ? sheet.card.because : []).filter(function (x) { return x.id === v; })[0], was = snap(), s = now();
        T.off = T.off.concat([v]).slice(-40);
        if (!D.ready[T.door] || (sheet && sheet.kind === 'refine')) { save(); redo(); return; }
        shut(); s.cards = []; s.bar = null; save();
        ask().then(function () { s.back = { act: token(), was: was }; put('said', 0, s.cards[0] || {}, { text: t('ignored', k ? k.label : '') }); save(); draw(); }, function (err) { restore(was); draw(); kit.oops(err); });
      },
      'ia-share': function (el, v) {
        var c = sheet && sheet.card || now().cards[+v], o = c.offer || {};
        if (c.k) send(c.title + (c.author ? ', ' + c.author : ''), o.day || '', o.room || '', c.url || main(c)[1]); else send(c.title, c.when.day, c.place.name, c.url);
      },
      'ia-send': function (el, v) { var k = D.kept.filter(function (x) { return x.id === v; })[0]; if (k) send(k.title, k.day, k.place, k.url); },

      'ia-went': function (el, v) { var k = D.kept.filter(function (x) { return x.id === v; })[0]; if (!k) return; asking = Object.assign({ at: -1 }, k, { door: k.door || 'sortir' }); askTried(); },
      'ia-notgone': function (el, v) { D.kept = D.kept.filter(function (x) { return x.id !== v; }); save(); draw(); }, 'ia-drop': function (el, v) { D.kept = D.kept.filter(function (x) { return x.id !== v; }); save(); draw(); },
      'ia-worth': function (el, v) { asking.v = v; askTried(); }, 'ia-found-by': function (el, v) { asking.found = v; askTried(); }, 'ia-liked': function (el, v) { asking.on = asking.on === v ? '' : v; keepPlace(askTried); },
      'ia-tried': function () {
        var a = asking, s = T[a.door], what = { id: token(), do: 'tried', card: a.id, v: a.v }, extra = {};
        if (a.on) what.on = a.on;
        if (a.found !== 'x') extra.found = a.found === 'yes';
        if (P.may.memory) extra.keep = true;
        shut();
        D.kept = D.kept.filter(function (k) { return k.id !== a.id; }); if (a.price) D.spent.push([paris(0), a.price]);
        if (a.at > -1) { act(what, function () { without(a.at); now().bar = null; }, extra).then(function () { kit.toast(t('thanks')); }, function () {}); return; }
        s.acts = s.acts.concat([what]).slice(-80); save(); draw();          /* depuis la liste : ce retour compte pour sa porte, sans refaire l'écran */
        kit.api('POST', 'myia/feedback', Object.assign({ door: a.door, ask: {}, s: { seed: s.seed }, act: what }, extra)).then(function () { kit.toast(t('thanks')); }, kit.oops);
      },

      'ia-import': function () { IMP = { rows: null }; importSheet(); index().catch(kit.oops); },
      'ia-copy': function () { navigator.clipboard.writeText(PROMPT[kit.lang() === 'fr' ? 0 : 1]).then(function () { kit.toast(t('imp_ok')); }, function () { var d = $('pop').querySelector('details'); d.open = true; }); },
      'ia-review': function () { var text = $('ia-paste').value; $('ia-paste').value = ''; index().then(function () { IMP.rows = readPaste(text).map(match); text = ''; importSheet(); $('pop').scrollTop = 0; }, kit.oops); },
      'ia-say': function (el, v) { var p = v.split(' '); IMP.rows[+p[0]].say = p[1]; keepPlace(importSheet); },
      'ia-match': function (el, v) { var p = v.split(' '), x = IMP.rows[+p[0]]; x.pick = p[1]; if (x.say === 'skip') x.say = ''; keepPlace(importSheet); },
      'ia-repick': function (el, v) { var x = IMP.rows[+v]; x.pick = ''; x.say = ''; x.lost = true; x.q = x.title; x.found = look(x.title, 6); keepPlace(importSheet); },
      'ia-imp-use': function () {
        IMP.rows.forEach(function (x) {
          var r = x.found.filter(function (y) { return y.id === x.pick; })[0];
          if (!r || (x.say !== 'like' && x.say !== 'seek')) return;
          T.names[r.id] = label(r); T.refs = T.refs.filter(function (y) { return y.id !== r.id; }); T.seeks = T.seeks.filter(function (y) { return y !== r.id; });
          if (x.say === 'like') T.refs = T.refs.concat([{ id: r.id, v: 'like' }]).slice(-12); else T.seeks = T.seeks.concat([r.id]).slice(-5);
        });
        IMP = null; acts['ia-go']();
      },
      'ia-imp-no': function () { IMP = null; if (sheet && sheet.kind === 'refine') refine(); else shut(); },

      'ia-hold': function (el, v) {
        var k = P.known.filter(function (x) { return x.ref === v; })[0], on = !k.kept, change = {};
        change[v] = on;
        prefs({ hold: change }, t(on ? 'held' : 'unheld', k.label)).then(function () { var b = document.querySelector('[data-act="ia-hold"][data-v="' + CSS.escape(v) + '"]'); if (b) b.focus(); }, kit.oops);
      },
      'ia-may': function (el, v) {
        var on = !P.may[v], c = {};
        c[v] = on; el.disabled = true;
        prefs({ may: c }).then(function () { el.disabled = false; if (!$('ia-set')) { if (D.ready[T.door] && !sheet) now().cards = []; redo(); } }, function (err) { el.disabled = false; kit.oops(err); });
      },
      'ia-tune': function (el, v) { var p = v.split(' '), c = {}; if (p[0] === 'model') c = { model: p[1] }; else { c.tune = {}; c.tune[p[0]] = +p[1]; } prefs(c).then(function () { DOORS.forEach(function (d) { T[d].cards = []; }); save(); }, kit.oops); },
      'ia-lose': function (el, v) { prefs({ remove: v }).catch(kit.oops); },
      'ia-zero': function () { D.spent = []; save(); $('ia-set').innerHTML = settings(); },
      'ia-wipe': function () { kit.popup('<h2 id="pop-t">' + t('wipe_t') + '</h2><p>' + t('wipe_s') + '</p><div class="pop-go">' + btn('ia-wipe-yes', '', t('wipe'), 'btn danger') + btn('pop-close', '', t('undo')) + '</div>'); },
      'ia-wipe-yes': function () { kit.api('DELETE', 'myia/preferences').then(function (d) { shut(); forget(); open(); P = d; $('ia-set').innerHTML = settings(); kit.toast(t('wiped')); }, kit.oops); }
    };

    document.addEventListener('load', seenPhoto, true); document.addEventListener('error', seenPhoto, true);
    /* Les champs : une date, un menu, un budget, une recherche. Ceux de l'app ont leurs propres écouteurs (app.js). */
    document.addEventListener('change', function (e) {
      var el = e.target, k;
      if (el.getAttribute('data-ia') === 'day' && el.value) { D.ask[T.door].day = el.value; setAsk('when', 'day'); }
      if (el.id === 'ia-near') setAsk('near', +el.value);
      if (el.id === 'ia-km') setAsk('km', +el.value);
      if (el.id === 'ia-age') setAsk('age', el.value === 'none' ? null : +el.value);
      if (el.id === 'ia-newfar' && +el.value) newLimit(function (a) { a.near = +el.value; a.km = Math.min(a.km || 2, 2); });
      k = el.getAttribute('data-ia-money');
      if (k) { D.budget[k] = el.value === '' ? null : Math.max(0, Math.min(1000, Math.round(+el.value) || 0)); el.value = D.budget[k] === null ? '' : D.budget[k]; T.sortir.cards = []; save(); }
    });
    document.addEventListener('click', function (e) { if (e.target.getAttribute && e.target.getAttribute('data-ia') === 'day' && e.target.showPicker) try { e.target.showPicker(); } catch (err) {} });
    document.addEventListener('input', function (e) {
      var el = e.target, i;
      if (el.id === 'ia-words') { now().words = el.value.trim(); now().close = false; save(); }
      if (el.id === 'ia-q') { sheet.q = el.value; index().then(function () { FOUND = look(sheet ? sheet.q : ''); if ($('ia-found')) { $('ia-found').innerHTML = foundRows(); lift(el); } }, kit.oops); }
      if (el.classList.contains('ia-q2')) { i = +el.getAttribute('data-i'); IMP.rows[i].q = el.value; IMP.rows[i].found = look(el.value, 6); $('ia-f' + i).innerHTML = IMP.rows[i].found.map(function (y) { return rowOf(y, 'ia-match', i + ' ' + y.id); }).join(''); }
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.id === 'ia-words' && !e.isComposing) { e.preventDefault(); e.target.blur(); acts['ia-go'](); } });
    return { view: view, after: after, acts: acts, forget: forget, read: readPaste, deepen: deepen, rate: rate };
  };
})();
