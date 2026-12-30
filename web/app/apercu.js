/* Reco, Sondages, Ma commune et la suite des Réglages : un APERÇU, pour montrer l'idée. Rien ici n'est calculé ni enregistré, et tout ce
   qu'on touche ouvre le même message (data-act="locked", dans app.js). Seul le tri des sorties par genre
   marche vraiment (data-act="pv-kind"). Les exemples sont ceux du simulateur du site.
   Charte : « La Une et les conseils de MyIA ne seront jamais à vendre. » Il n'y a encore aucune réponse : ces cartes sont écrites ici, à la main. */
(function () {
  'use strict';
  var ICO = {
    spark: 'M12 3.5l1.7 4.8 4.8 1.7-4.8 1.7L12 16.5l-1.7-4.8L5.5 10l4.8-1.7zM18.5 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z',
    bag: 'M4 8h16v11.5H4zM9 8V5.5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1V8M8.5 8v11.5M15.5 8v11.5', cal: 'M4 6h16v14H4zM4 10.5h16M8.5 3.5v4M15.5 3.5v4',
    gift: 'M4.5 11h15v9h-15zM3.5 7.5h17V11h-17zM12 7.5V20M12 7.5C10.5 4.5 7 4 7 6s3 1.5 5 1.5zM12 7.5c1.5-3 5-3.5 5-1.5s-3 1.5-5 1.5z',
    ticket: 'M4 7h16v3a2 2 0 0 0 0 4v3H4v-3a2 2 0 0 0 0-4zM14.5 7v10',
    heart: 'M12 20s-7-4.4-7-9.6A3.9 3.9 0 0 1 12 8a3.9 3.9 0 0 1 7 2.4C19 15.6 12 20 12 20z',
    people: 'M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM2 20c0-3 3-5 6-5s6 2 6 5M16 11a3 3 0 1 0 0-6M17 15c3 .4 5 2.3 5 5', send: 'M21 3.5L3.5 10.5l7 3 3 7zM10.5 13.5L21 3.5'
  };
  var TASKS = [['bag', ['Planifier un voyage', 'Plan a trip'], 210], ['cal', ['Planifier mon week-end', 'Plan my weekend'], 28], ['gift', ['Trouver un cadeau', 'Find a gift'], 330], ['people', ['Soirée entre amis', 'Evening with friends'], 140]];
  var KINDS = [['', ['Tout', 'All']], ['concert', ['Concerts', 'Concerts']], ['play', ['Théâtre', 'Theatre']], ['opera', ['Opéra', 'Opera']], ['museum', ['Musées', 'Museums']], ['nature', ['Nature', 'Nature']]];
  var KIND = { concert: ['Concert', 'Concert'], play: ['Théâtre', 'Play'], opera: ['Opéra', 'Opera'], museum: ['Musée', 'Museum'], nature: ['Nature', 'Nature'] };
  var STEPS = [['Choisissez une sortie', 'Pick an outing'], ['Proposez-la à vos amis', 'Suggest it to your friends'], ['Allez-y ensemble, puis notez-la', 'Go together, then rate it']];
  var ITEMS = {
    out: [
      {"k": "museum", "t": ["Le Louvre en nocturne", "The Louvre at night"], "s": ["Ouverture du soir", "Late opening"], "b": ["Le musée reste ouvert le soir, avec moins de monde dans les salles.", "The museum stays open in the evening, with fewer people in the rooms."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/66/Louvre_Museum_Wikimedia_Commons.jpg/500px-Louvre_Museum_Wikimedia_Commons.jpg", "by": "Benh LIEU SONG ( Flickr ), CC BY-SA 3.0", "file": "Louvre Museum Wikimedia Commons.jpg"},
      {"k": "concert", "t": ["La Neuvième Symphonie de Beethoven", "Beethoven's Ninth Symphony"], "s": ["Orchestre et chœur", "Orchestra and choir"], "b": ["La symphonie qui finit par l'Ode à la joie, chantée par un grand chœur.", "The symphony that ends with the Ode to Joy, sung by a full choir."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6e/The_Premiere_of_Symphony_No._9.jpg/500px-The_Premiere_of_Symphony_No._9.jpg", "by": "Carl Offterdinger, Public domain", "file": "The Premiere of Symphony No. 9.jpg"},
      {"k": "nature", "t": ["Balade dans les Calanques", "Walk in the Calanques"], "s": ["Sortie nature", "Nature outing"], "b": ["Des falaises blanches et des criques turquoise, à deux pas de la ville.", "White cliffs and turquoise coves, a short ride from the city."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7a/En-Vau_calanque_4.jpg/500px-En-Vau_calanque_4.jpg", "by": "kallerna, CC BY-SA 4.0", "file": "En-Vau calanque 4.jpg"},
      {"k": "play", "t": ["Cyrano de Bergerac", "Cyrano de Bergerac"], "s": ["Edmond Rostand, 1897", "Edmond Rostand, 1897"], "b": ["Un poète au grand nez écrit des lettres d'amour pour un autre homme.", "A poet with a big nose writes love letters for another man."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9e/Savinien_de_Cyrano_de_Bergerac.JPG/500px-Savinien_de_Cyrano_de_Bergerac.JPG", "by": "ZH, pinxit (Zacharie Heince, 1611-1669) LAH, delin. et Sculpsit, Public domain", "file": "Savinien de Cyrano de Bergerac.JPG"},
      {"k": "concert", "t": ["Soirée swing", "Swing night"], "s": ["Club de jazz", "Jazz club"], "b": ["Une cave où l'on danse sur du jazz depuis 1946.", "A cellar where people have danced to jazz since 1946."]},
      {"k": "opera", "t": ["La Flûte enchantée", "The Magic Flute"], "s": ["Mozart, 1791", "Mozart, 1791"], "b": ["Un prince, un oiseleur et une reine de la nuit, dans un opéra-conte.", "A prince, a bird-catcher and a queen of the night, in a fairy-tale opera."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3e/Mozart_magic_flute.jpg/500px-Mozart_magic_flute.jpg", "by": "Karl Friedrich Schinkel, Public domain", "file": "Mozart magic flute.jpg"},
      {"k": "museum", "t": ["Musée des Confluences", "Musée des Confluences"], "s": ["Musée des sciences et des sociétés", "Science and society museum"], "b": ["Un musée sur l'histoire de la vie et de l'humanité, là où deux fleuves se rejoignent.", "A museum about the story of life and of humankind, where two rivers meet."], "img": "https://thumb.wikimedia.org/wikipedia/en/thumb/7/77/Confluence_museum_from_Raymond_Barre_bridge.jpg/500px-Confluence_museum_from_Raymond_Barre_bridge.jpg", "by": "Original work: Coop Himmelb(l)au Depiction: SashiRolls, CC-BY-SA-4.0", "file": "Confluence museum from Raymond Barre bridge.jpg"},
      {"k": "play", "t": ["Le Misanthrope", "The Misanthrope"], "s": ["Molière, 1666", "Molière, 1666"], "b": ["Un homme qui refuse de flatter qui que ce soit, dans un monde de mensonges polis.", "A man who will not flatter anyone, in a world of polite lies."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/08/LeMisanthrope.jpg/500px-LeMisanthrope.jpg", "by": "Unknown artist Unknown artist, Public domain", "file": "LeMisanthrope.jpg"},
      {"k": "opera", "t": ["Carmen", "Carmen"], "s": ["Bizet, 1875", "Bizet, 1875"], "b": ["Une femme libre, un soldat et un torero, à Séville.", "A free woman, a soldier and a bullfighter, in Seville."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d4/Prudent-Louis_Leray_-_Poster_for_the_premi%C3%A8re_of_Georges_Bizet%27s_Carmen.jpg/500px-Prudent-Louis_Leray_-_Poster_for_the_premi%C3%A8re_of_Georges_Bizet%27s_Carmen.jpg", "by": "Prudent-Louis Leray (1820-1879); Restored by Adam Cuerden, Public domain", "file": "Prudent-Louis Leray - Poster for the première of Georges Bizet's Carmen.jpg"},
      {"k": "concert", "t": ["Les Quatre Saisons", "The Four Seasons"], "s": ["Vivaldi, orchestre de chambre", "Vivaldi, chamber orchestra"], "b": ["Quatre concertos pour violon, un pour chaque saison.", "Four violin concertos, one for each season."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/27/Antonio_Vivaldi_2.jpg/500px-Antonio_Vivaldi_2.jpg", "by": "François Morellon la Cave, Public domain", "file": "Antonio Vivaldi 2.jpg"},
      {"k": "concert", "t": ["Le Boléro de Ravel", "Ravel's Boléro"], "s": ["Orchestre symphonique", "Symphony orchestra"], "b": ["Une seule mélodie, de plus en plus forte, pendant un quart d'heure.", "One melody, louder and louder, for a quarter of an hour."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3a/Ida_Rubinstein_1922c.jpg/500px-Ida_Rubinstein_1922c.jpg", "by": "Unknown author Unknown author, Public domain", "file": "Ida Rubinstein 1922c.jpg"}
    ],
    watch: [
      {"t": ["Douze Hommes en colère", "12 Angry Men"], "s": ["Film, 1957", "Film, 1957"], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b5/12_Angry_Men_%281957_film_poster%29.jpg/500px-12_Angry_Men_%281957_film_poster%29.jpg", "by": "Illustrator unknown; \"Copyright 1957 United Artists Corp. \", Public domain", "file": "12 Angry Men (1957 film poster).jpg"},
      {"t": ["Parasite", "Parasite"], "s": ["Film, 2019", "Film, 2019"]},
      {"t": ["Chernobyl", "Chernobyl"], "s": ["Mini-série, 2019", "Miniseries, 2019"], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/73/Chernobyl_NPP_Site_Panorama_with_NSC_Construction_-_June_2013.jpg/500px-Chernobyl_NPP_Site_Panorama_with_NSC_Construction_-_June_2013.jpg", "by": "Ingmar Runge, CC BY-SA 3.0", "file": "Chernobyl NPP Site Panorama with NSC Construction - June 2013.jpg"},
      {"t": ["Le Voyage de Chihiro", "Spirited Away"], "s": ["Film d'animation, 2001", "Animated film, 2001"]},
      {"t": ["Le Bureau des légendes", "The Bureau"], "s": ["Série, 2015", "Series, 2015"]}
    ],
    read: [
      {"t": ["Sapiens", "Sapiens"], "s": ["Une histoire de l'humanité, des premiers hommes à aujourd'hui.", "A history of humankind from the first humans to today."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6d/Sapiens-_A_Brief_History_of_Humankind.png/120px-Sapiens-_A_Brief_History_of_Humankind.png", "by": "Public domain", "file": "Sapiens- A Brief History of Humankind.png"},
      {"t": ["L'Étranger", "The Stranger"], "s": ["Un court roman sur un homme indifférent aux règles de sa société.", "A short novel about a man indifferent to the rules of his society."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/97/L%27%C3%89tranger_-_Albert_Camus.jpg/120px-L%27%C3%89tranger_-_Albert_Camus.jpg", "by": "Jean Louis, Public domain", "file": "L'Étranger - Albert Camus.jpg"},
      {"t": ["Catan", "Catan"], "s": ["Les joueurs échangent des ressources pour coloniser une île.", "Players trade resources to settle an island."]}
    ],
    go: [
      {"t": ["Randonnée", "Hiking"], "s": ["Une longue marche sur des sentiers, pour un jour ou plus.", "A long walk on trails, for a day or more."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a9/Hiking_to_the_Ice_Lakes._San_Juan_National_Forest%2C_Colorado.jpg/120px-Hiking_to_the_Ice_Lakes._San_Juan_National_Forest%2C_Colorado.jpg", "by": "Paxson Woelber, CC BY-SA 4.0", "file": "Hiking to the Ice Lakes. San Juan National Forest, Colorado.jpg"},
      {"t": ["Poterie", "Pottery"], "s": ["Façonner l'argile à la main ou au tour.", "Shaping clay by hand or on a wheel."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f2/Traditional_pottery_in_Nigeria_%28Ikpu_ite%29_19.jpg/120px-Traditional_pottery_in_Nigeria_%28Ikpu_ite%29_19.jpg", "by": "Chukwukajustice, CC BY-SA 4.0", "file": "Traditional pottery in Nigeria (Ikpu ite) 19.jpg"},
      {"t": ["Astronomie amateur", "Amateur astronomy"], "s": ["Observer le ciel à l'œil nu ou avec un petit télescope.", "Watching the sky with the naked eye or a small telescope."], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/22/Astronomy_Amateur_3_V2.jpg/120px-Astronomy_Amateur_3_V2.jpg", "by": "User Halfblue on en.wikipedia, CC BY-SA 3.0", "file": "Astronomy Amateur 3 V2.jpg"}
    ],
    trip: [
      {"t": ["Lisbonne", "Lisbon"], "s": ["Séjour en ville", "City trip"], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/41/Lisbon_%2836831596786%29_%28cropped%29.jpg/500px-Lisbon_%2836831596786%29_%28cropped%29.jpg", "by": "Deensel, CC BY 2.0", "file": "Lisbon (36831596786) (cropped).jpg"},
      {"t": ["Kyoto", "Kyoto"], "s": ["Séjour en ville", "City trip"], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ae/Kiyomizu-dera%2C_Kyoto%2C_November_2016_-02.jpg/500px-Kiyomizu-dera%2C_Kyoto%2C_November_2016_-02.jpg", "by": "Martin Falbisoner, CC BY-SA 4.0", "file": "Kiyomizu-dera, Kyoto, November 2016 -02.jpg"},
      {"t": ["Barcelone", "Barcelona"], "s": ["Séjour en ville", "City trip"], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a6/Evening_light_over_Barcelona.jpg/500px-Evening_light_over_Barcelona.jpg", "by": "M McBey, CC BY 2.0", "file": "Evening light over Barcelona.jpg"},
      {"t": ["Patagonie", "Patagonia"], "s": ["Voyage nature", "Nature trip"], "img": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/ce/Torres_del_Paine_y_cuernos_del_Paine%2C_montaje.jpg/500px-Torres_del_Paine_y_cuernos_del_Paine%2C_montaje.jpg", "by": "Karen Chan 16 y Miguel.v ( local | logs | global ) (originales), y Jo…, CC BY 4.0", "file": "Torres del Paine y cuernos del Paine, montaje.jpg"}
    ]
  };
  var SCREENS = [['Télé', 'TV'], 'Netflix', 'Canal+', 'Disney+', 'Prime Video', 'Max', 'Apple TV+'];
  var BUDGETS = [['Par sortie : 40 €', 'Per outing: €40'], ['Par semaine : 100 €', 'Per week: €100'], ['Par mois : 200 €', 'Per month: €200']];   /* des exemples */
  var CROWD = [['Peu importe', 'No matter'], ['Des gens qui pensent comme moi', 'People who think like me'], ['Un mélange, gauche et droite ensemble', 'A mix, left and right together']];
  var GO = [['Entre amis', 'Among friends'], ['Ambiance calme', 'Quiet'], ["Jusqu'à 30 km", 'Up to 30 km']];

  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  function ico(name) { return '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="' + ICO[name] + '"/></svg>'; }

  /* n : 0 en français, 1 en anglais. part : « reco », « polls », « town » ou « settings », pour le message. */
  function maker(n, part) {
    var L = function (x) { return typeof x === 'string' ? x : x[n]; }, lock = '<button type="button" data-act="locked" data-v="' + part + '"';
    return {
      L: L, lock: lock,
      head: function (title, text) { return '<div class="pv-h"><h1 class="h">' + L(title) + '</h1><span class="tag">' + L(['Aperçu', 'Preview']) + '</span></div><p class="sub">' + L(text) + '</p>'; },
      h: function (x) { return '<h2 class="h">' + L(x) + '</h2>'; },
      img: function (x) { return x.img ? '<img src="' + esc(x.img) + '" alt="" loading="lazy" referrerpolicy="no-referrer">' : ''; },
      chips: function (list, on) { return '<div class="chips wrap">' + list.map(function (x, i) { return lock + (on.indexOf(i) > -1 ? ' class="picked"' : '') + '>' + esc(L(x)) + '</button>'; }).join('') + '</div>'; },
      slide: function (label, value) { return lock + ' class="slide"><span>' + L(label) + '</span><b>' + value + (n ? '%' : ' %') + '</b><i style="--v:' + value * 2 + '%"></i></button>'; }
    };
  }
  function reco(lang) {
    var m = maker(lang === 'fr' ? 0 : 1, 'reco'), L = m.L, hour = new Date().getHours(), credits = [];
    function shelf(list) {
      return '<ul class="shelf">' + list.map(function (x, i) {
        return '<li>' + m.lock + ' class="poster"><span class="po-img" style="--h:' + (i * 67 + 20) % 360 + '">' + (m.img(x) || '<b>' + esc(L(x.t)) + '</b>') + '</span><b>' + esc(L(x.t)) + '</b><small>' + esc(L(x.s)) + '</small></button></li>';
      }).join('') + '</ul>';
    }
    function rows(list) {
      return '<ul>' + list.map(function (x) {
        return '<li class="row">' + m.lock + ' class="row-main"><span class="thumb">' + (m.img(x) || '<span aria-hidden="true">' + esc(L(x.t).charAt(0)) + '</span>') + '</span><span class="row-txt"><b>' + esc(L(x.t)) + '</b><small>' + esc(L(x.s)) + '</small></span><span aria-hidden="true">›</span></button></li>';
      }).join('') + '</ul>';
    }
    function outings() {          /* les sorties : de grandes cartes. On réserve, et on propose la sortie à ses amis. */
      return '<div class="chips">' + KINDS.map(function (k, i) { return '<button type="button" data-act="pv-kind" data-v="' + k[0] + '"' + (i ? '' : ' class="picked"') + '>' + L(k[1]) + '</button>'; }).join('') + '</div>' +
        '<ul class="outs">' + ITEMS.out.map(function (x, i) {
          var book = x.k !== 'nature';          /* une balade ne se réserve pas */
          return '<li data-k="' + x.k + '"><span class="out-img" style="--h:' + (i * 47 + 200) % 360 + '">' + (m.img(x) || '<b aria-hidden="true">' + esc(L(x.t)) + '</b>') + '<i>' + L(KIND[x.k]) + '</i>' +
            m.lock + ' class="out-heart" aria-label="' + L(['Ça me tente', 'I am in']) + '" title="' + L(['Ça me tente', 'I am in']) + '">' + ico('heart') + '</button></span><div class="out-txt"><b>' + esc(L(x.t)) + '</b><small>' + esc(L(x.s)) + '</small><p>' + esc(L(x.b)) + '</p></div>' +
            '<div class="out-go' + (book ? '' : ' one') + '">' + m.lock + ' class="btn">' + ico('send') + L(['Proposer', 'Suggest']) + '</button>' + (book ? m.lock + ' class="btn quiet">' + ico('ticket') + L(['Réserver', 'Book']) + '</button>' : '') + '</div></li>';
        }).join('') + '</ul><ol class="steps">' + STEPS.map(function (x, i) { return '<li><i>' + (i + 1) + '</i>' + L(x) + '</li>'; }).join('') + '</ol>';
    }
    Object.keys(ITEMS).forEach(function (k) { ITEMS[k].forEach(function (x) { if (x.by) credits.push('<li>' + esc(L(x.t)) + ' : <a href="https://commons.wikimedia.org/wiki/File:' + encodeURIComponent(x.file) + '" target="_blank" rel="noopener noreferrer">' + esc(x.by) + '</a></li>'); }); });
    return m.head('Reco', ['Voici à quoi ressembleront les conseils de votre IA. Ce sont des exemples.', 'This is what advice from your AI will look like. These are examples.']) +
      '<section class="ai"><p class="ai-top">' + ico('spark') + L(['Votre IA', 'Your AI']) + '</p><p class="ai-hi">' + L(hour >= 5 && hour < 18 ? ['Bonjour.', 'Hello.'] : ['Bonsoir.', 'Good evening.']) + '</p><p>' +
      L(['Dites-moi ce que vous aimez, je cherche pour vous. Un film, un livre, une sortie, un voyage.', 'Tell me what you like, I look for you. A film, a book, an outing, a trip.']) + '</p>' +
      m.lock + ' class="ask"><span>' + L(['Demandez-moi : un voyage, un cadeau…', 'Ask me: a trip, a gift…']) + '</span>' + ico('send') + '</button></section>' +
      '<ul class="tasks">' + TASKS.map(function (x) { return '<li>' + m.lock + ' class="task" style="--h:' + x[2] + '"><i>' + ico(x[0]) + '</i><b>' + L(x[1]) + '</b></button></li>'; }).join('') + '</ul>' +
      m.h(['Sortir pour de vrai', 'Go out for real']) + '<p class="sub">' + L(["Opidia veut vous faire lever les yeux de l'écran. Votre IA vous propose une sortie, vous la proposez à vos amis, et vous y allez ensemble.", 'Opidia wants you to look up from the screen. Your AI suggests an outing, you suggest it to your friends, and you go together.']) + '</p>' + outings() +
      m.h(['À essayer', 'To try']) + rows(ITEMS.go) + m.h(['À regarder', 'To watch']) + shelf(ITEMS.watch) + m.h(['Lire et jouer', 'Read and play']) + rows(ITEMS.read) + m.h(['Partir', 'Getaways']) + shelf(ITEMS.trip) +
      '<p class="pv-foot">' + L(['Ce sont des conseils, pas de la pub.', 'This is advice, not ads.']) + '</p><details class="credits"><summary>' + L(['Auteurs des photos', 'Photo credits']) + '</summary><ul>' + credits.join('') + '</ul></details>';
  }
  /* L'onglet « Autre ». polls : une entreprise ou une institution demande un avis. town : une commune décide avec ses habitants.
     Chaque exemple : qui demande, pourquoi, la question, les réponses. */
  var ASKS = {
    polls: { t: ['Sondages', 'Surveys'], s: ['Une entreprise ou une institution vous demande votre avis. Vous voyez qui pose la question et pourquoi. Vous répondez si vous voulez.', 'A company or an institution asks for your opinion. You see who is asking and why. You answer if you want to.'],
      q: [
        [['Une compagnie de train', 'A train company'], ["Pour choisir ses priorités de l'an prochain", 'To choose its priorities for next year'], ['Que faut-il améliorer en premier ?', 'What should be improved first?'], [['La ponctualité', 'Punctuality'], ['Le confort', 'Comfort'], ['Le prix', 'The price']]],
        [['Un hôpital public', 'A public hospital'], ['Pour changer la prise de rendez-vous', 'To change the way appointments are made'], ['Comment préférez-vous prendre rendez-vous ?', 'How do you prefer to make an appointment?'], [['Sur Internet', 'Online'], ['Par téléphone', 'By phone'], ['Sur place', 'On site']]]
      ] },
    town: { t: ['Ma commune', 'My town'], s: ['Votre commune pose une question à ses habitants, et vous décidez ensemble. Chaque habitant compte une fois.', 'Your town asks its residents a question, and you decide together. Each resident counts once.'],
      q: [
        [['Votre mairie', 'Your town hall'], ["L'ancienne école est vide", 'The old school is empty'], ["Que faire de l'ancienne école ?", 'What should the old school become?'], [['Une crèche', 'A nursery'], ['Une salle de sport', 'A sports hall'], ['Des logements', 'Housing']]],
        [['Votre mairie', 'Your town hall'], ['Pour un essai de trois mois', 'For a three-month trial'], ['Faut-il fermer la rue du marché aux voitures le samedi ?', 'Should the market street be closed to cars on Saturdays?'], [['Oui', 'Yes'], ['Non', 'No'], ['Je ne sais pas', 'I do not know']]]
      ] }
  };
  function asks(lang, part, own) {      /* own : ce qui est vrai, au-dessus des exemples (la commune de la personne) */
    var m = maker(lang === 'fr' ? 0 : 1, part), L = m.L, a = ASKS[part];
    return m.head(a.t, a.s) + (own || '') + '<p class="sub">' + L(['Ces questions sont des exemples.', 'These questions are examples.']) + '</p><ul class="qs">' + a.q.map(function (x) {
      return '<li><small><b>' + L(x[0]) + '</b> · ' + L(x[1]) + '</small><h2>' + L(x[2]) + '</h2>' + m.chips(x[3], []) + '</li>';
    }).join('') + '</ul><p class="pv-foot">' + L(['Votre réponse reste secrète. Seul le résultat de tous est partagé.', 'Your answer stays secret. Only the overall result is shared.']) + '</p>';
  }
  /* Sous les vrais réglages (app.js : les cartes à noter, les journaux) : ce qui viendra ensuite. Chaque réglage a son cadre, son titre et son « i »
     (info : le bouton que dessine app.js). open : MyIA est ouverte ; la ville, le budget et les sorties se règlent alors chez elle (myia.js). */
  function settings(lang, town, info, open) {
    var m = maker(lang === 'fr' ? 0 : 1, 'settings'), L = m.L;
    function card(key, title, body) { return '<section class="card set soon"><div class="set-h"><h2>' + L(title) + '</h2>' + info(key) + '</div>' + body + '</section>'; }
    return '<div class="pv-h"><h2 class="h">' + L(['Bientôt', 'Coming soon']) + '</h2><span class="tag">' + L(['Aperçu', 'Preview']) + '</span></div><p class="sub">' + L(['Voici ce que vous pourrez régler ensuite. Ici, rien ne change encore.', 'This is what you will be able to set next. Nothing changes here yet.']) + '</p>' +
      card('feed', ['Mon fil', 'My feed'], m.slide(['Opinions opposées aux miennes', 'Opinions opposite to mine'], 20) + m.slide(['Publications hors de mes catégories', 'Posts outside my categories'], 10)) +
      card(open ? 'reco2' : 'reco', ['Mes recommandations', 'My recommendations'], (open ? '' : '<p class="sub">' + L(['Ma ville', 'My city']) + '</p>' + m.chips(town ? [town] : ['Paris', 'Lyon', 'Marseille'], [0])) +
        '<p class="sub">' + L(['Où je regarde films et séries', 'Where I watch films and series']) + '</p>' + m.chips(SCREENS, [0, 1]) +
        (open ? '' : '<p class="sub">' + L(['Mon budget', 'My budget']) + '</p>' + m.chips(BUDGETS, [0, 1, 2])) +
        '<p class="sub">' + L(["Qui j'aimerais croiser", 'The people I would like to meet']) + '</p>' + m.chips(CROWD, [0]) +
        '<p class="sub">' + L(['Votre IA se sert de vos opinions pour cela seulement si vous le demandez. Personne ne voit qui pense quoi.', 'Your AI uses your opinions for this only if you ask it to. Nobody sees who thinks what.']) + '</p>' +
        (open ? '' : '<p class="sub">' + L(['Mes sorties', 'My outings']) + '</p>' + m.chips(GO, [0, 1, 2]) + m.slide(['Différent de mes goûts habituels', 'Different from my usual tastes'], 15)));
  }
  window.OpidiaPreview = { reco: reco, asks: asks, settings: settings };
})();
