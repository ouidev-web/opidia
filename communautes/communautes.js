/* La Une des communautés : les écrans. Le service est dans server/communautes.py.

   Ces pages ont leur propre adresse. Elles ne reçoivent ni le compte, ni ses notes, ni le cookie d'Opidia, et ne chargent rien ailleurs.

   Ce que garde le navigateur, et lui seul :
     porte      une valeur tirée au hasard dans ce navigateur, une par compte (web/app/app.js, door). Elle n'est jamais envoyée : on en calcule une
                autre pour chaque groupe (local), et c'est celle-là qui part. Elle s'efface quand on se déconnecte d'Opidia.
     liste-…    les raccourcis de « Mes communautés », si la personne les a voulus.
     l'onglet   l'invitation ouverte et le geste en attente. Ils disparaissent avec l'onglet.

   Une seule clé : ces pages n'appellent jamais navigator.credentials. Pour participer, on passe par la connexion habituelle d'Opidia, qui ne reçoit
   qu'une demande générale (« #groupes »), sans le groupe ni l'invitation, puis on revient ici reprendre le geste, une fois (ask, arrive, run). */
(function () {
  'use strict';
  var HOURS = 12;          /* au-delà, on repasse par Opidia : une connexion terminée ne laisse pas les groupes ouverts */
  var STR = {
    title: ['Communautés · Opidia', 'Communities · Opidia'], all: ['Tout Opidia', 'All of Opidia'], close: ['Fermer', 'Close'], cancel: ['Annuler', 'Cancel'], retry: ['Réessayer', 'Try again'], wait: ['Un instant…', 'One moment…'],
    mine: ['Mes communautés', 'My communities'], mine_t: ['La Une d\'un groupe, choisie par celles et ceux qui la lisent.', 'A group\'s front page, chosen by the people who read it.'],
    mine_0: ['Aucun raccourci dans ce navigateur. Pour retrouver une communauté, ouvrez son invitation.', 'No shortcut in this browser. To find a community again, open its invitation.'],
    shut: ['Vos communautés s\'ouvrent avec votre clé Opidia, la même pour toutes.', 'Your communities open with your Opidia passkey, the same one for all of them.'], open: ['Ouvrir mes communautés', 'Open my communities'],
    new_t: ['Créer la Une d\'un groupe', 'Create a group\'s front page'], paste: ['Collez le lien du premier article', 'Paste the link of the first article'], check: ['Continuer', 'Continue'],
    name: ['Le nom du groupe', 'The name of the group'], name_ex: ['La promo, la famille, le quartier…', 'The class, the family, the neighbourhood…'], create: ['Créer la communauté', 'Create the community'], change: ['Changer d\'article', 'Change the article'],
    new_note: ['Vous gérez la communauté que vous créez : inviter, annuler une invitation, choisir l\'article d\'accueil. Ce droit reste dans ce navigateur. Votre clé Opidia ne le transporte pas sur un autre appareil : avant d\'en changer, confiez la gestion.', 'You manage the community you create: inviting, cancelling an invitation, choosing the welcome article. This right stays in this browser. Your Opidia passkey does not carry it to another device: before you change, hand it over.'],
    create_k: ['Créer et garder un raccourci', 'Create and keep a shortcut'], create_n: ['Créer sans raccourci', 'Create without a shortcut'],
    made: ['« {0} » est prête', '“{0}” is ready'], made_t: ['Envoyez l\'invitation à votre groupe. Le premier article se lit tout de suite, sans inscription.', 'Send the invitation to your group. The first article can be read right away, without signing up.'], see: ['Voir la Une', 'See the front page'],
    inv_t: ['Vous avez reçu une invitation', 'You have received an invitation'], read_at: ['Lire sur {0}', 'Read on {0}'], join: ['Rejoindre', 'Join'], group_une: ['Voir la Une du groupe', 'See the group\'s front page'],
    warn: ['Toute personne qui reçoit cette invitation peut accéder au groupe.', 'Anyone who receives this invitation can enter the group.'],
    first_gone: ['L\'article d\'accueil n\'est plus là. La personne qui gère la communauté peut en choisir un autre.', 'The welcome article is no longer here. The person who manages the community can choose another one.'],
    wipe: ['Effacer cette invitation de cet onglet', 'Erase this invitation from this tab'], wiped: ['Invitation effacée de cet onglet', 'Invitation erased from this tab'], about: ['Qu\'est-ce qu\'Opidia ?', 'What is Opidia?'],
    join_t: ['Rejoindre « {0} »', 'Join “{0}”'],
    key: ['Votre clé Opidia suffit pour toutes vos communautés. Les autres membres ne voient pas qui a réagi. Dans un petit groupe, le contexte peut parfois permettre de le deviner.', 'Your Opidia passkey is enough for all your communities. The other members do not see who reacted. In a small group, the context can sometimes let them guess.'],
    join_k: ['Rejoindre et garder un raccourci', 'Join and keep a shortcut'], join_n: ['Rejoindre sans raccourci', 'Join without a shortcut'], short: ['Le raccourci reste dans ce navigateur. Une autre personne qui l\'utilise pourrait le voir.', 'The shortcut stays in this browser. Another person who uses it could see it.'],
    add: ['Proposer un article', 'Suggest an article'], add_url: ['Collez le lien de l\'article', 'Paste the link of the article'], add_go: ['Proposer', 'Suggest'], added: ['Proposé à la communauté', 'Suggested to the community'], already: ['Déjà proposé : le voici', 'Already suggested: here it is'],
    kept: ['Lectures retenues', 'Chosen by the group'], recent: ['Propositions récentes', 'Recent suggestions'], none: ['Aucun article pour le moment. Proposez le premier.', 'No article for now. Suggest the first one.'], why: ['Pourquoi cet ordre ?', 'Why this order?'],
    up: ['À lire davantage', 'Worth reading more'], down: ['À lire moins', 'Worth reading less'], own: ['proposé par vous', 'suggested by you'], own_push: ['On ne pousse pas ce qu\'on a proposé soi-même', 'You cannot push what you suggested yourself'], also: ['Le même événement ailleurs', 'The same story elsewhere'],
    today: ['Aujourd\'hui', 'Today'], yesterday: ['Hier', 'Yesterday'],
    why_1: ['▲ veut dire « à lire davantage », ▼ « à lire moins ». Ce n\'est pas un avis sur ce que dit l\'article.', '▲ means “worth reading more”, ▼ “worth reading less”. It is not an opinion on what the article says.'],
    why_2: ['Un article est retenu quand cinq participants au moins l\'ont jugé en trois jours, avec plus de ▲ que de ▼. Son score est celui de la Une d\'Opidia : (▲ − ▼) / (▲ + ▼ + 10).', 'An article is chosen when at least five participants have judged it within three days, with more ▲ than ▼. Its score is the one used on Opidia\'s front page: (▲ − ▼) / (▲ + ▼ + 10).'],
    why_3: ['L\'ordre est refait tous les quarts d\'heure. Aucun nombre n\'est affiché : dans un petit groupe, il aiderait à deviner qui a réagi.', 'The order is worked out again every quarter of an hour. No number is shown: in a small group, it would help guess who reacted.'],
    why_4: ['On compte des participations, pas des personnes vérifiées : avec deux appareils, une même personne peut en avoir deux. Rien ne vient de la Une générale, et rien n\'y va.', 'We count participations, not verified people: with two devices, one person can have two. Nothing comes from the general front page, and nothing goes there.'],
    this: ['Cette communauté', 'This community'], keep: ['Garder un raccourci', 'Keep a shortcut'], keep_t: ['Dans ce navigateur, et nulle part ailleurs', 'In this browser, and nowhere else'], kept_ok: ['Raccourci gardé dans ce navigateur', 'Shortcut kept in this browser'],
    manage: ['Gérer les invitations', 'Manage invitations'], manage_t: ['Inviter, annuler, confier la gestion', 'Invite, cancel, hand over'], invite: ['Inviter', 'Invite'],
    invite_t: ['Le lien vaut sept jours au plus.', 'The link is valid for seven days at most.'], renew: ['Annuler les invitations et en faire une nouvelle', 'Cancel the invitations and make a new one'], renew_t: ['Les liens déjà envoyés ne marchent plus. Les personnes entrées gardent leur accès.', 'The links already sent stop working. The people who joined keep their access.'],
    revoke: ['Annuler toutes les invitations', 'Cancel all the invitations'], revoked: ['Invitations annulées', 'Invitations cancelled'], n_inv: ['Invitations en cours : {0}', 'Current invitations: {0}'],
    hand: ['Confier la gestion', 'Hand over the management'], hand_t: ['À envoyer à une personne déjà membre. Le lien marche une seule fois ; ensuite, vous ne gérez plus la communauté.', 'To send to someone who is already a member. The link works only once; after that, you no longer manage the community.'],
    take_t: ['Gérer « {0} » ?', 'Manage “{0}”?'], take: ['Devenir responsable des invitations', 'Take care of the invitations'], take_p: ['Une personne vous confie la gestion : inviter, annuler une invitation, choisir l\'article d\'accueil. Cela ne montre pas qui sont les membres et ne donne aucun avantage dans le classement.', 'Someone is handing the management over to you: inviting, cancelling an invitation, choosing the welcome article. It does not show who the members are and gives no advantage in the ranking.'], taken: ['Vous gérez cette communauté', 'You manage this community'],
    idle: ['Un accès sans visite depuis trente jours s\'efface, le vôtre aussi. Sans personne pour gérer, plus personne ne peut inviter.', 'An access with no visit for thirty days is erased, and so is yours. With nobody to manage, nobody can be invited any more.'],
    share: ['Partager', 'Share'], copy: ['Copier le lien', 'Copy the link'], copied: ['Lien copié', 'Link copied'], share_x: ['Une invitation à lire ensemble', 'An invitation to read together'],
    forget: ['Oublier sur cet appareil', 'Forget on this device'], forget_t: ['Vos contributions restent', 'Your contributions stay'], forget_p: ['Le raccourci et votre accès quittent ce navigateur. Vos articles et vos ▲ ▼ suivent leur durée normale. Pour revenir, il faudra une nouvelle invitation, et vous n\'aurez plus la main sur ce que vous avez laissé. Votre clé Opidia ne change pas.', 'The shortcut and your access leave this browser. Your articles and your ▲ ▼ last their normal time. To come back, you will need a new invitation, and you will no longer control what you left. Your Opidia passkey does not change.'], forgot: ['Oubliée dans ce navigateur', 'Forgotten in this browser'],
    leave: ['Quitter et effacer mes contributions', 'Leave and erase my contributions'], leave_s: ['On vous montre d\'abord ce qui s\'efface', 'We first show you what gets erased'], leave_t: ['Quitter « {0} » ?', 'Leave “{0}”?'],
    l_react: ['Vos ▲ et vos ▼ sont effacés.', 'Your ▲ and ▼ are erased.'], l_gone_1: ['Un article que vous avez proposé est effacé.', 'One article you suggested is erased.'], l_gone_n: ['{0} articles que vous avez proposés sont effacés.', '{0} articles you suggested are erased.'],
    l_keep_1: ['Un article reste, parce qu\'une autre personne le soutient en ce moment. Rien ne dira que vous l\'avez proposé.', 'One article stays, because someone else supports it at the moment. Nothing will say that you suggested it.'], l_keep_n: ['{0} articles restent, parce que d\'autres personnes les soutiennent en ce moment. Rien ne dira que vous les avez proposés.', '{0} articles stay, because other people support them at the moment. Nothing will say that you suggested them.'],
    l_ask: ['Demander son retrait à l\'équipe', 'Ask the team to remove it'], l_asked: ['Demande envoyée', 'Request sent'],
    l_man: ['Vous gérez cette communauté. Sans vous, les invitations sont annulées et personne ne peut en faire d\'autres.', 'You manage this community. Without you, the invitations are cancelled and nobody can make new ones.'], l_last: ['Vous êtes la dernière personne : la communauté entière est effacée.', 'You are the last person: the whole community is erased.'],
    l_back: ['Une invitation encore valable permet de revenir, comme à toute personne qui l\'a reçue.', 'An invitation that is still valid lets you come back, like anyone who received it.'], l_rest: ['Votre clé Opidia et vos autres communautés ne changent pas.', 'Your Opidia passkey and your other communities do not change.'], left: ['C\'est effacé', 'It is erased'],
    other: ['Proposer à une autre communauté', 'Suggest to another community'], other_t: ['Seule l\'adresse de l\'article est reprise', 'Only the address of the article is used'], undo: ['Retirer ma proposition', 'Withdraw my suggestion'], undone: ['Proposition retirée', 'Suggestion withdrawn'], undone_k: ['L\'article reste : une autre personne le soutient. Rien ne dit que vous l\'avez proposé.', 'The article stays: someone else supports it. Nothing says that you suggested it.'],
    first: ['En faire l\'article d\'accueil', 'Make it the welcome article'], first_t: ['Le premier que voient les personnes invitées', 'The first one that invited people see'], first_ok: ['Article d\'accueil changé', 'Welcome article changed'], is_first: ['article d\'accueil', 'welcome article'], first_0: ['Aucun article d\'accueil : les personnes invitées voient seulement le nom du groupe. Choisissez-en un avec « ⋯ ».', 'No welcome article: invited people only see the name of the group. Choose one with “⋯”.'],
    report: ['Signaler à l\'équipe d\'Opidia', 'Report to the Opidia team'], report_t: ['Les autres membres ne le voient pas', 'The other members do not see it'], reported: ['Merci, c\'est signalé', 'Thank you, it is reported'],
    to_t: ['Proposer à une communauté', 'Suggest to a community'], to_0: ['Aucune communauté dans ce navigateur. Vous pouvez en créer une avec cet article.', 'No community in this browser. You can create one with this article.'], to_new: ['Créer une communauté avec cet article', 'Create a community with this article'],
    closed: ['Cette communauté n\'est pas ouverte ici', 'This community is not open here'], closed_t: ['Cette adresse n\'est pas une invitation. Si vous êtes déjà membre dans ce navigateur, ouvrez-la avec votre clé Opidia. Sinon, demandez une invitation à votre groupe.', 'This address is not an invitation. If you are already a member in this browser, open it with your Opidia passkey. Otherwise, ask your group for an invitation.'], drop: ['Retirer le raccourci', 'Remove the shortcut'],
    e_invite: ['Cette invitation n\'est plus valable. Demandez-en une nouvelle à votre groupe.', 'This invitation is no longer valid. Ask your group for a new one.'], e_not_listed: ['Ce site n\'est pas dans la liste des médias d\'Opidia.', 'This site is not in Opidia\'s list of media.'], e_not_article: ['Cette adresse mène à un accueil ou à une rubrique, pas à un article.', 'This address leads to a home page or a section, not to an article.'],
    e_url: ['Cette adresse ne semble pas être un article.', 'This address does not look like an article.'], e_link_missing: ['Le journal répond que cette page n\'existe pas.', 'The newspaper says this page does not exist.'], e_link_hidden: ['Cet article a été retiré.', 'This article has been removed.'], e_no_title: ['Le journal ne donne pas le titre de cet article. Essayez un autre lien.', 'The newspaper does not give the title of this article. Try another link.'],
    e_name: ['Donnez un nom au groupe, en 60 signes au plus.', 'Give the group a name, 60 characters at most.'], e_too_many: ['Beaucoup de demandes. Réessayez dans un moment.', 'Many requests. Try again in a while.'], e_gone: ['Cet article n\'est plus dans la communauté.', 'This article is no longer in the community.'], e_no_access: ['Votre accès à cette communauté n\'est plus ouvert ici.', 'Your access to this community is no longer open here.'],
    e_offline: ['Pas de réponse. Vérifiez votre connexion.', 'No answer. Check your connection.'], e_server: ['Quelque chose n\'a pas marché. Réessayez.', 'Something went wrong. Try again.']
  };
  STR.e_locked = STR.shut; STR.e_text = STR.e_name;
  var ICO = { up: 'M12 4l7.5 8H15v8H9v-8H4.5z', down: 'M12 20l-7.5-8H9V4h6v8h4.5z', dots: 'M5.5 12h.01M12 12h.01M18.5 12h.01' };
  var $ = function (id) { return document.getElementById(id); }, main = $('main');
  var LANG, SITE = '', DOOR = '', LIST = '', turn = 0, NOW = null, MARK = '', PICK = null;          /* NOW : la communauté à l'écran ; MARK : l'article à montrer ; PICK : l'article à proposer */

  /* ------------------------------------------------------------ outils */
  function t(key) { var s = STR[key][LANG === 'en' ? 1 : 0], a = arguments; return s.replace(/\{(\d)\}/g, function (m, n) { return a[+n + 1]; }).replace(/ ([?!:;»])/g, '\u00a0$1').replace(/« /g, '«\u00a0'); }
  function esc(s) { return String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  function ico(name) { return '<svg class="ico' + (name === 'dots' ? ' fat' : '') + '" viewBox="0 0 24 24" aria-hidden="true"><path d="' + ICO[name] + '"/></svg>'; }
  /* box : localStorage (ce navigateur) ou sessionStorage (cet onglet). Sans valeur, on lit ; '' efface. */
  function keep(box, name, value) {
    try { if (value === undefined) return window[box].getItem(name) || ''; if (value) window[box].setItem(name, value); else window[box].removeItem(name); } catch (err) {}
    return '';
  }
  function here(name, value) { return keep('localStorage', name, value); }
  function tab(name, value) { return keep('sessionStorage', name, value); }
  function parse(text) { try { return JSON.parse(text) || null; } catch (err) { return null; } }
  function b64(bytes) { var s = '', i; for (i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }
  function random(size) { return crypto.getRandomValues(new Uint8Array(size)); }
  function hash(text) { return crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)).then(function (d) { return b64(new Uint8Array(d)); }); }
  function newId() { return Array.prototype.map.call(random(12), function (b) { return ('0' + b.toString(16)).slice(-2); }).join(''); }
  /* Ce qui part avec une demande : une valeur propre à ce groupe. On ne peut pas remonter à la porte, ni rapprocher deux groupes. */
  function local(group) { return DOOR ? hash(DOOR + '|' + group) : Promise.reject({ error: 'locked' }); }

  function call(method, path, data, group) {
    return (group ? local(group) : Promise.resolve('')).then(function (mine) {
      var headers = {};
      if (data) headers['Content-Type'] = 'application/json';
      if (mine) headers['X-Opidia-Local'] = mine;
      return fetch('/api/' + path, { method: method, headers: headers, body: data ? JSON.stringify(data) : undefined }).then(function (r) {
        return r.json().catch(function () { throw { error: 'offline' }; }).then(function (d) { if (!r.ok) throw d; return d; });
      }, function () { throw { error: 'offline' }; });
    });
  }
  function group(method, path, data) { return call(method, 'g/' + NOW.id + (path || ''), data, NOW.id); }
  function message(err) { return t(err && STR['e_' + err.error] ? 'e_' + err.error : 'e_server'); }
  var toastTimer;
  function toast(text) { var b = $('toast'); b.textContent = text; b.hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(function () { b.hidden = true; }, 3400); }
  function oops(err) { toast(message(err)); }
  function popup(html) { var p = $('pop'); p.innerHTML = html; if (!p.open) p.showModal(); p.scrollTop = 0; }
  function shut() { if ($('pop').open) $('pop').close(); }
  function day(text) {
    var d = new Date(text + 'T12:00:00'), n = Math.round((new Date().setHours(12, 0, 0, 0) - d) / 864e5);
    return n < 1 ? t('today') : n === 1 ? t('yesterday') : d.toLocaleDateString(LANG === 'en' ? 'en-GB' : 'fr', { day: 'numeric', month: 'long' });
  }

  /* ------------------------------------------------------------ la porte et les raccourcis */
  function door() { var d = parse(here('porte')); return d && Date.now() - d.at < HOURS * 36e5 ? d.p : ''; }
  function enter(value) {          /* '' : personne. Les raccourcis d'une autre personne restent introuvables : leur nom dépend de la porte. */
    DOOR = value;
    return value ? hash(value + '|liste').then(function (h) { LIST = 'liste-' + h.slice(0, 16); }) : Promise.resolve(LIST = '');
  }
  function shortcuts() { return LIST && parse(here(LIST)) || []; }
  function remember(id, name) { if (LIST) here(LIST, JSON.stringify([{ id: id, name: name }].concat(shortcuts().filter(function (x) { return x.id !== id; })))); }
  function drop(id) { var left = shortcuts().filter(function (x) { return x.id !== id; }); if (LIST) here(LIST, left.length ? JSON.stringify(left) : ''); }
  /* Demander à Opidia si la personne est connectée. Le geste attend dans cet onglet ; Opidia ne reçoit qu'un numéro sans autre sens. */
  function ask(gesture) {
    var n = b64(random(12));
    if (!SITE) { toast(t('e_offline')); return; }
    tab('demande', n); tab('geste', JSON.stringify(gesture));
    location.href = SITE + '/app.html#groupes/' + n;
  }
  function withDoor(gesture) { if (DOOR) run(gesture); else ask(gesture); }
  function arrive(h) {          /* le retour d'Opidia. Sans demande faite par cet onglet, on n'ouvre rien : un lien envoyé par quelqu'un ne peut pas changer la porte */
    var asked = tab('demande'), gesture = parse(tab('geste'));
    tab('demande', ''); tab('geste', '');
    history.replaceState(null, '', '#');
    if (!asked || asked !== h.n || !/^[\w-]{43}$/.test(h.p)) { route(); return; }
    here('porte', JSON.stringify({ p: h.p, at: Date.now() }));
    enter(h.p).then(function () { run(gesture || { act: 'go', to: '#' }); });
  }
  /* La déconnexion d'Opidia passe par ici : la porte s'efface, et les autres onglets se ferment (storage, en bas). */
  function lock(h) {
    var gone = h.verrou === 'accueil' && /^[\w-]{43}$/.test(h.p) ? enter(h.p).then(function () { here(LIST, ''); }) : Promise.resolve();      /* compte supprimé : ses raccourcis aussi */
    history.replaceState(null, '', '#');
    gone.then(function () {
      here('porte', ''); enter(''); try { sessionStorage.clear(); } catch (err) {}
      location.replace(SITE + (h.verrou === 'app' ? '/app.html' : h.verrou === 'accueil' ? '/index.html' : '/index.html#sign-up'));
    });
  }

  /* ------------------------------------------------------------ les gestes, repris une fois au retour de la connexion */
  function run(g) {
    var seen = parse(tab('invitation')) || {};
    if (g.act === 'go') { go(g.to); return; }
    if (g.act === 'to') { tab('article', g.url); go('#proposer'); return; }
    if (g.act === 'create') {
      main.innerHTML = '<p class="empty">' + t('wait') + '</p>';
      call('PUT', 'g/' + g.id, { name: g.name, url: g.url }, g.id).then(function (d) { if (g.keep) remember(g.id, g.name); history.replaceState(null, '', '#g=' + g.id); made(g, d.invite); }, function (err) { creating({ url: g.url, name: g.name }); oops(err); });
    }
    if (g.act === 'join') {
      call('POST', 'g/' + g.id + '/entrer', { invite: seen.group === g.id ? seen.secret : '' }, g.id).then(function (d) {
        if (g.keep) remember(g.id, d.name);
        if (!g.article) return;
        MARK = g.article;
        return call('PUT', 'g/' + g.id + '/articles/' + g.article, { value: g.value }, g.id).catch(function (err) { if (err.error !== 'own_item') oops(err); });
      }).then(function () { go('#g=' + g.id); }, function (err) { go('#g=' + g.id); oops(err); });
    }
  }
  function go(to) { if ((location.hash || '#') === to) route(); else location.hash = to; }

  /* ------------------------------------------------------------ morceaux d'écran */
  function frame() {
    var list = shortcuts();
    document.documentElement.lang = LANG; document.title = t('title');
    $('all').textContent = t('all') + ' ›'; $('all').href = SITE + '/app.html#news'; $('all').hidden = !SITE;          /* la même adresse pour tous les groupes */
    $('mine').hidden = !NOW || !list.length; $('mine').setAttribute('aria-label', t('mine'));
    $('mine').innerHTML = list.map(function (x) { return '<a href="#g=' + x.id + '"' + (NOW && NOW.id === x.id ? ' aria-current="page"' : '') + '><span dir="auto">' + esc(x.name) + '</span></a>'; }).join('');
    $('foot').innerHTML = '<div class="row"><a href="' + esc(SITE) + '/index.html">' + t('about') + '</a><button type="button" class="lnk" data-act="lang" lang="' + (LANG === 'en' ? 'fr' : 'en') + '">' + (LANG === 'en' ? 'Français' : 'English') + '</button></div>';
  }
  function show(html) { frame(); main.innerHTML = html; var h = main.querySelector('h1'); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } if (!MARK) window.scrollTo(0, 0); }
  function press(x, inside) { return '<a class="press" dir="auto" href="' + esc(x.url) + '" target="_blank" rel="noopener noreferrer nofollow">' + inside + '</a>'; }
  function arrows(x) {
    function one(v, name) { return '<button type="button" data-act="push" data-v="' + v + '" aria-pressed="' + (x.my === v) + '" aria-label="' + t(name) + '" title="' + t(x.own ? 'own_push' : name) + '"' + (x.own ? ' disabled' : '') + '>' + ico(name) + '</button>'; }
    return '<span class="push" data-on="' + (x.my || 0) + '" data-id="' + x.id + '">' + one(1, 'up') + one(-1, 'down') + '</span>';
  }
  function card(x) {
    var member = NOW && NOW.member, notes = [day(x.day)].concat(x.own ? t('own') : [], member && NOW.first === x.id ? t('is_first') : []);
    return '<li class="card' + (x.rank ? ' ranked' : '') + '" data-id="' + x.id + '">' + (x.rank ? '<span class="rank">' + x.rank + '</span>' : '') + '<div>' + press(x, '<small>' + esc(x.source) + ' ↗</small><b>' + esc(x.title) + '</b>') +
      '<p class="meta">' + notes.join(' · ') + '</p><div class="acts">' + arrows(x) + (member ? '<button type="button" class="more" data-act="article" data-v="' + x.id + '" aria-label="⋯ ' + esc(x.title) + '">' + ico('dots') + '</button>' : '') + '</div>' +
      (x.also && x.also.length ? '<p class="meta">' + t('also') + '</p><ul class="also">' + x.also.map(function (o) { return '<li><a href="' + esc(o.url) + '" target="_blank" rel="noopener noreferrer nofollow" title="' + esc(o.title) + '">' + esc(o.source) + ' ↗</a>' + arrows(o) + '</li>'; }).join('') + '</ul>' : '') + '</div></li>';
  }
  /* Les lectures retenues d'un côté, les propositions récentes de l'autre */
  function une(items) {
    var kept = items.filter(function (x) { return x.rank; }), rest = items.filter(function (x) { return !x.rank; });
    function list(title, some) { return some.length ? '<h2 class="sec">' + t(title) + '</h2><ol class="list">' + some.map(card).join('') + '</ol>' : ''; }
    return items.length ? list('kept', kept) + list('recent', rest) + '<button type="button" class="lnk" data-act="why">' + t('why') + '</button>' : '<p class="empty">' + t('none') + '</p>';
  }
  function linkBox(url) { return '<input class="link" readonly value="' + esc(url) + '" aria-label="' + t('copy') + '"><div class="go">' + (navigator.share ? '<button type="button" class="btn" data-act="share" data-v="' + esc(url) + '">' + t('share') + '</button>' : '') + '<button type="button" class="btn' + (navigator.share ? ' quiet' : '') + '" data-act="copy" data-v="' + esc(url) + '">' + t('copy') + '</button></div>'; }
  function inviteUrl(secret) { return location.origin + location.pathname + '#i=' + secret; }

  /* ------------------------------------------------------------ écrans */
  function creating(d) {          /* un article vérifié : il ne manque que le nom */
    show('<h1>' + t('new_t') + '</h1><form data-form="create" data-url="' + esc(d.url) + '">' + (d.title ? '<div class="first"><small>' + esc(d.source) + '</small><h2 dir="auto">' + esc(d.title) + '</h2></div>' : '') +
      '<label class="field">' + t('name') + '<input name="name" required maxlength="60" autocomplete="off" placeholder="' + t('name_ex') + '" value="' + esc(d.name || '') + '"></label><p class="err" role="alert"></p><p class="mut small panel">' + t('new_note') + '</p>' +
      '<div class="go"><button class="btn" name="go" value="1">' + t('create_k') + '</button><button class="btn quiet" name="go" value="0">' + t('create_n') + '</button></div><p class="mut small">' + t('short') + '</p></form><a class="lnk" href="#" data-act="home">' + t('change') + '</a>');
  }
  function made(g, secret) {
    NOW = { id: g.id, name: g.name, member: true };
    show('<h1 dir="auto">' + t('made', esc(g.name)) + '</h1><p class="mut">' + t('made_t') + '</p><div class="panel"><p class="small">' + t('warn') + ' ' + t('invite_t') + '</p>' + linkBox(inviteUrl(secret)) + '</div><div class="go"><button type="button" class="btn quiet" data-act="see">' + t('see') + '</button></div>');
  }
  function home() {
    var list = shortcuts();
    NOW = null;
    show('<h1>' + t('mine') + '</h1><p class="mut">' + t('mine_t') + '</p>' +
      (!DOOR ? '<div class="panel"><p>' + t('shut') + '</p><div class="row"><button type="button" class="btn" data-act="open">' + t('open') + '</button></div></div>' :
        list.length ? '<ul class="opts">' + list.map(function (x) { return '<li><a href="#g=' + x.id + '"><span dir="auto">' + esc(x.name) + '</span><i aria-hidden="true">›</i></a></li>'; }).join('') + '</ul>' : '<p class="empty">' + t('mine_0') + '</p>') +
      '<h2 class="sec">' + t('new_t') + '</h2><form data-form="first"><label class="field">' + t('paste') + '<input name="url" type="text" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="https://" required></label><p class="err" role="alert"></p><div class="row"><button class="btn">' + t('check') + '</button></div></form>');
  }
  function reader(d) {          /* une invitation ouverte : lire d'abord. Rien n'est enregistré. */
    NOW = { id: d.id, name: d.name, member: false };
    show('<p class="over">' + t('inv_t') + '</p><h1 dir="auto">' + esc(d.name) + '</h1>' +
      (d.first ? '<div class="first"><small>' + esc(d.first.source) + '</small><h2 dir="auto">' + esc(d.first.title) + '</h2><div class="row"><a class="btn" href="' + esc(d.first.url) + '" target="_blank" rel="noopener noreferrer nofollow">' + t('read_at', esc(d.first.source)) + ' ↗</a>' + arrows(d.first) + '</div></div>' : '<p class="empty">' + t('first_gone') + '</p>') +
      '<div class="go"><button type="button" class="btn" data-act="join">' + t('join') + '</button>' + (d.items ? '' : '<button type="button" class="btn quiet" data-act="une">' + t('group_une') + '</button>') + '</div><p class="mut small panel">' + t('warn') + '</p>' + (d.items ? une(d.items) : '') +
      '<p><button type="button" class="lnk" data-act="wipe">' + t('wipe') + '</button></p>');
  }
  function board(d) {
    NOW = { id: d.id, name: d.name, member: true, manage: d.manage, first: d.first, invites: d.invites, items: d.items };
    show('<div class="head"><h1 dir="auto">' + esc(d.name) + '</h1><button type="button" class="more" data-act="group" aria-label="' + t('this') + '">' + ico('dots') + '</button></div>' +
      '<div class="row"><button type="button" class="btn" data-act="add">' + t('add') + '</button>' + (d.manage ? '<button type="button" class="btn quiet" data-act="inv">' + t('invite') + '</button>' : '') + '</div>' +
      (d.manage && !d.first ? '<p class="mut small panel">' + t('first_0') + '</p>' : '') + une(d.items));
    if (MARK) { var spot = main.querySelector('[data-id="' + MARK + '"]'); MARK = ''; if (spot) { spot = spot.closest('.card'); spot.classList.add('mark'); spot.scrollIntoView({ block: 'center' }); } }
  }
  function closed(id) {
    NOW = null;
    var known = shortcuts().some(function (x) { return x.id === id; });
    show('<h1>' + t('closed') + '</h1><p class="mut">' + t('closed_t') + '</p><div class="go">' + (DOOR ? '' : '<button type="button" class="btn" data-act="open" data-v="#g=' + id + '">' + t('open') + '</button>') + (known ? '<button type="button" class="btn quiet" data-act="drop" data-v="' + id + '">' + t('drop') + '</button>' : '') + '<a class="btn quiet" href="#">' + t('mine') + '</a></div>');
  }
  function choose() {          /* « Proposer à… » : le choix se fait ici. Opidia n'apprend ni la liste, ni la destination. */
    var url = tab('article'), mine = ++turn;
    if (!DOOR) { ask({ act: 'to', url: url }); return; }
    NOW = null;
    call('POST', 'apercu', { url: url }).then(function (d) {
      if (mine !== turn) return;
      var list = shortcuts();
      show('<h1>' + t('to_t') + '</h1><div class="first"><small>' + esc(d.source) + '</small><h2 dir="auto">' + esc(d.title) + '</h2></div>' +
        (list.length ? '<ul class="opts">' + list.map(function (x) { return '<li><button type="button" data-act="to" data-v="' + x.id + '"><span dir="auto">' + esc(x.name) + '</span><i aria-hidden="true">›</i></button></li>'; }).join('') + '</ul>' : '<p class="empty">' + t('to_0') + '</p>') +
        '<div class="go"><button type="button" class="btn quiet" data-act="to-new">' + t('to_new') + '</button></div>');
      PICK = d;
    }, function (err) { home(); oops(err); });
  }
  function fail(err, again) { NOW = null; show('<p class="empty">' + message(err) + '</p><div class="row"><button type="button" class="btn quiet" data-act="retry">' + t('retry') + '</button></div>'); ACTS.retry = again; }

  /* Une adresse, un écran. « #g=… » montre la communauté si ce navigateur a un accès ; sinon, l'invitation ouverte dans cet onglet ; sinon, rien. */
  function route() {
    var h = {}, mine = ++turn, invitation = parse(tab('invitation'));
    location.hash.slice(1).split('&').forEach(function (part) { var i = part.indexOf('='); if (i > 0) h[part.slice(0, i)] = decodeURIComponent(part.slice(i + 1)); });
    shut();
    if (h.verrou) { lock(h); return; }
    if (h.p) { arrive(h); return; }
    if (h.i) { history.replaceState(null, '', '#'); openInvitation(h.i, false); return; }          /* le secret quitte l'adresse avant la première demande */
    if (h.u) { tab('article', h.u); history.replaceState(null, '', '#proposer'); choose(); return; }
    if (location.hash === '#proposer') { choose(); return; }
    if (location.hash === '#opidia') { history.replaceState(null, '', '#'); if (!DOOR) { ask({ act: 'go', to: '#' }); return; } }
    if (!/^[0-9a-f]{24}$/.test(h.g || '')) { home(); return; }
    if (!DOOR) { if (invitation && invitation.group === h.g) openInvitation(invitation.secret, false); else closed(h.g); return; }
    call('GET', 'g/' + h.g, null, h.g).then(function (d) {
      if (mine !== turn) return;
      board(d);
      if (h.t) { history.replaceState(null, '', '#g=' + h.g); NOW.code = h.t; popup('<h2 id="pop-t">' + t('take_t', esc(d.name)) + '</h2><p>' + t('take_p') + '</p><div class="go"><button type="button" class="btn" data-act="take">' + t('take') + '</button><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div>'); }
    }, function (err) {
      if (mine !== turn) return;
      if (err.error !== 'no_access') fail(err, route);
      else if (invitation && invitation.group === h.g) openInvitation(invitation.secret, false, true);
      else closed(h.g);
    });
  }
  function openInvitation(secret, all, outside) {          /* outside : on sait déjà que ce navigateur n'a pas d'accès */
    var mine = ++turn;
    main.innerHTML = '<p class="empty">' + t('wait') + '</p>';
    call('POST', 'ouvrir', all ? { invite: secret, all: true } : { invite: secret }).then(function (d) {
      if (mine !== turn) return;
      tab('invitation', JSON.stringify({ secret: secret, group: d.id }));
      history.replaceState(null, '', '#g=' + d.id);
      if (DOOR && !outside && !all) call('GET', 'g/' + d.id, null, d.id).then(board, function () { reader(d); }); else reader(d);
    }, function (err) { if (mine === turn) { if (err.error === 'invite') { tab('invitation', ''); home(); $('main').insertAdjacentHTML('afterbegin', '<p class="panel" role="alert">' + message(err) + '</p>'); } else fail(err, function () { openInvitation(secret, all); }); } });
  }
  function refresh() { return group('GET').then(board, oops); }
  function find(id) { return NOW.items.concat.apply(NOW.items, NOW.items.map(function (x) { return x.also; })).filter(function (x) { return x.id === id; })[0]; }
  function joining(more) {          /* avant la première participation : ce que cela veut dire, et le raccourci si on le veut */
    NOW.want = more || {};
    popup('<h2 id="pop-t">' + t('join_t', esc(NOW.name)) + '</h2><p>' + t('key') + '</p><p class="mut small">' + t('warn') + '</p><div class="go"><button type="button" class="btn" data-act="join-yes" data-v="1">' + t('join_k') + '</button><button type="button" class="btn quiet" data-act="join-yes">' + t('join_n') + '</button></div><p class="mut small">' + t('short') + '</p>');
  }
  function managing() {
    popup('<h2 id="pop-t">' + t('manage') + '</h2><p class="mut small">' + t('n_inv', NOW.invites) + '</p><ul class="opts"><li><button type="button" data-act="inv"><span>' + t('invite') + '<small>' + t('invite_t') + '</small></span><i aria-hidden="true">›</i></button></li>' +
      '<li><button type="button" data-act="inv" data-v="1"><span>' + t('renew') + '<small>' + t('renew_t') + '</small></span><i aria-hidden="true">›</i></button></li><li><button type="button" data-act="revoke"><span>' + t('revoke') + '</span></button></li>' +
      '<li><button type="button" data-act="hand"><span>' + t('hand') + '</span><i aria-hidden="true">›</i></button></li></ul><p class="mut small">' + t('idle') + '</p><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>');
  }

  /* ------------------------------------------------------------ ce que font les boutons */
  var ACTS = {
    close: shut, home: function () { go('#'); }, see: function () { refresh(); },
    open: function (v) { ask({ act: 'go', to: v || '#' }); },
    lang: function () { LANG = LANG === 'en' ? 'fr' : 'en'; here('langue', LANG); route(); },
    why: function () { popup('<h2 id="pop-t">' + t('why') + '</h2><p>' + t('why_1') + '</p><p>' + t('why_2') + '</p><p>' + t('why_3') + '</p><p>' + t('why_4') + '</p><div class="go"><button type="button" class="btn" data-act="close">' + t('close') + '</button></div>'); },
    join: function () { joining(); },
    'join-yes': function (v) { var w = NOW.want; shut(); withDoor({ act: 'join', id: NOW.id, keep: v === '1', article: w.article, value: w.value }); },
    une: function () { openInvitation((parse(tab('invitation')) || {}).secret, true); },
    wipe: function () { try { sessionStorage.clear(); } catch (err) {} go('#'); toast(t('wiped')); },
    drop: function (v) { drop(v); go('#'); },
    push: function (v, el) {
      var box = el.closest('.push'), id = box.getAttribute('data-id'), was = +box.getAttribute('data-on'), next = was === +v ? 0 : +v;
      if (!NOW.member) { joining({ article: id, value: +v }); return; }
      function draw(value) { box.setAttribute('data-on', value); box.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', +b.getAttribute('data-v') === value); }); }
      draw(next);
      group('PUT', '/articles/' + id, { value: next }).then(function (d) { var x = find(id); if (x) x.my = d.my; }, function (err) { draw(was); oops(err); });
    },
    add: function () { popup('<h2 id="pop-t">' + t('add') + '</h2><form data-form="add"><label class="field">' + t('add_url') + '<input name="url" type="text" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="https://" required></label><p class="err" role="alert"></p><div class="go"><button class="btn">' + t('add_go') + '</button><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div></form>'); $('pop').querySelector('input').focus(); },
    to: function (v) { send(v, tab('article')); },
    'to-new': function () { creating(PICK); },
    article: function (v) {
      var x = find(v);
      popup('<h2 id="pop-t" dir="auto">' + esc(x.title) + '</h2><ul class="opts"><li><button type="button" data-act="elsewhere" data-v="' + v + '"><span>' + t('other') + '<small>' + t('other_t') + '</small></span><i aria-hidden="true">›</i></button></li>' +
        (NOW.manage && NOW.first !== v ? '<li><button type="button" data-act="first" data-v="' + v + '"><span>' + t('first') + '<small>' + t('first_t') + '</small></span></button></li>' : '') +
        (x.own ? '<li><button type="button" data-act="undo" data-v="' + v + '"><span>' + t('undo') + '</span></button></li>' : '') +
        '<li><button type="button" data-act="report" data-v="' + v + '"><span>' + t('report') + '<small>' + t('report_t') + '</small></span></button></li></ul><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>');
    },
    elsewhere: function (v) { tab('article', find(v).url); go('#proposer'); },
    first: function (v) { shut(); group('PUT', '/accueil', { article: v }).then(function () { toast(t('first_ok')); refresh(); }, oops); },
    undo: function (v) { shut(); group('DELETE', '/articles/' + v).then(function (d) { toast(t(d.removed ? 'undone' : 'undone_k')); refresh(); }, oops); },
    report: function (v) { shut(); group('POST', (v ? '/articles/' + v : '') + '/signaler', {}).then(function () { toast(t('reported')); }, oops); },
    group: function () {
      var saved = shortcuts().some(function (x) { return x.id === NOW.id; });
      function line(act, name, more, cls) { return '<li><button type="button" data-act="' + act + '"' + (cls ? ' class="' + cls + '"' : '') + '><span>' + t(name) + (more ? '<small>' + t(more) + '</small>' : '') + '</span></button></li>'; }
      popup('<h2 id="pop-t" dir="auto">' + esc(NOW.name) + '</h2><ul class="opts">' + (NOW.manage ? line('manage', 'manage', 'manage_t') : '') + (saved ? '' : line('keep', 'keep', 'keep_t')) + line('report', 'report', 'report_t') + line('forget', 'forget', 'forget_t') + line('leave', 'leave', 'leave_s', 'down') + '</ul><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>');
    },
    keep: function () { remember(NOW.id, NOW.name); shut(); frame(); toast(t('kept_ok')); },
    manage: managing,
    inv: function (v) { group('POST', '/invitation', v ? { renew: true } : {}).then(function (d) { NOW.invites = v ? 1 : NOW.invites + 1; popup('<h2 id="pop-t">' + t('invite') + '</h2><p class="small">' + t('warn') + ' ' + t('invite_t') + '</p>' + linkBox(inviteUrl(d.invite)) + '<div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>'); }, oops); },
    revoke: function () { group('DELETE', '/invitation').then(function () { NOW.invites = 0; managing(); toast(t('revoked')); }, oops); },
    hand: function () { group('POST', '/confier').then(function (d) { popup('<h2 id="pop-t">' + t('hand') + '</h2><p>' + t('hand_t') + ' ' + t('invite_t') + '</p>' + linkBox(location.origin + location.pathname + '#g=' + NOW.id + '&t=' + d.code) + '<div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>'); }, oops); },
    take: function () { shut(); group('POST', '/gerer', { code: NOW.code }).then(function () { toast(t('taken')); refresh(); }, oops); },
    share: function (v) { navigator.share({ title: t('share_x'), url: v }).catch(function () {}); },
    copy: function (v, el) { function done() { toast(t('copied')); } if (navigator.clipboard) navigator.clipboard.writeText(v).then(done, function () { el.closest('.pop, .panel').querySelector('.link').select(); }); else el.closest('.pop, .panel').querySelector('.link').select(); },
    forget: function () { popup('<h2 id="pop-t">' + t('forget') + '</h2><p>' + t('forget_p') + '</p><div class="go"><button type="button" class="btn" data-act="forget-yes">' + t('forget') + '</button><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div>'); },
    'forget-yes': function () { group('POST', '/oublier').then(function () { gone('forgot'); }, oops); },
    leave: function () {
      group('GET', '/depart').then(function (d) {
        var n = d.kept.length, points = d.last ? [t('l_last')] : [t('l_react')].concat(d.removed ? (d.removed > 1 ? t('l_gone_n', d.removed) : t('l_gone_1')) : [],
          n ? (n > 1 ? t('l_keep_n', n) : t('l_keep_1')) + '<ul class="kept">' + d.kept.map(function (x) { return '<li><b dir="auto">' + esc(x.title) + '</b><button type="button" class="lnk" data-act="remove" data-v="' + x.id + '">' + t('l_ask') + '</button></li>'; }).join('') + '</ul>' : [], d.manage ? t('l_man') : t('l_back'));
        popup('<h2 id="pop-t">' + t('leave_t', esc(NOW.name)) + '</h2><ul class="pts">' + points.concat(t('l_rest')).map(function (p) { return '<li>' + p + '</li>'; }).join('') + '</ul><div class="go"><button type="button" class="btn danger" data-act="leave-yes">' + t('leave') + '</button>' +
          (d.manage && !d.last ? '<button type="button" class="btn quiet" data-act="hand">' + t('hand') + '</button>' : '') + '<button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div>');
      }, oops);
    },
    remove: function (v, el) { group('POST', '/articles/' + v + '/signaler', { remove: true }).then(function () { el.disabled = true; el.textContent = t('l_asked'); }, oops); },
    'leave-yes': function (v, el) { el.disabled = true; group('DELETE').then(function () { gone('left'); }, function (err) { el.disabled = false; oops(err); }); }          /* le raccourci ne s'en va qu'après la réponse du service */
  };
  function gone(word) {
    var seen = parse(tab('invitation'));
    drop(NOW.id); if (seen && seen.group === NOW.id) tab('invitation', '');
    shut(); go('#'); toast(t(word));
  }
  function send(id, url) {
    return call('POST', 'g/' + id + '/articles', { url: url }, id).then(function (d) { MARK = d.id; tab('article', ''); shut(); go('#g=' + id); toast(t(d.new ? 'added' : 'already')); }, function (err) { oops(err); throw err; });
  }
  var FORMS = {
    first: function (f) { return call('POST', 'apercu', { url: f.url.value }).then(creating); },
    add: function (f) { return send(NOW.id, f.url.value); },
    create: function (f, b) { if (!f.name.value.trim()) return Promise.reject({ error: 'name' }); withDoor({ act: 'create', id: newId(), name: f.name.value.trim(), url: f.getAttribute('data-url'), keep: b.value === '1' }); return Promise.resolve(); }
  };

  document.addEventListener('click', function (e) {
    var el = e.target.closest('[data-act]');
    if (e.target === $('pop')) { shut(); return; }
    if (!el) return;
    if (el.tagName === 'A') e.preventDefault();
    ACTS[el.getAttribute('data-act')](el.getAttribute('data-v'), el);
  });
  document.addEventListener('submit', function (e) {
    var f = e.target, b = e.submitter || f.querySelector('button'), out = f.querySelector('.err');
    e.preventDefault();
    if (b.disabled) return;
    b.disabled = true; out.textContent = '';
    FORMS[f.getAttribute('data-form')](f, b).then(function () { b.disabled = false; }, function (err) { b.disabled = false; out.textContent = message(err); });
  });
  window.addEventListener('hashchange', route);
  /* Une déconnexion, ou une autre personne, dans un autre onglet : ce qui est à l'écran se ferme ici aussi. */
  function check() {
    var now = door();
    if (now === DOOR || !DOOR) return;
    try { sessionStorage.clear(); } catch (err) {}
    NOW = null; main.innerHTML = '';
    enter(now).then(function () { go('#'); });
  }
  window.addEventListener('storage', function (e) { if (e.key === 'porte' || e.key === null) check(); });
  window.addEventListener('pageshow', function (e) { if (e.persisted) check(); });

  LANG = here('langue') || (/^fr/i.test(navigator.language) ? 'fr' : 'en');
  function start() { call('GET', 'site').then(function (d) { SITE = d.site; enter(door()).then(route); }, function (err) { fail(err, start); }); }
  start();
})();
