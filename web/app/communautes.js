/* La Une des communautés : les écrans. Le serveur est dans server/communautes.py.

   On lit une invitation sans compte. Pour participer, on passe par la connexion habituelle d'Opidia (index.html), puis on revient ici reprendre le
   geste, une fois (ask, start, run). La liste « Mes communautés » vient du serveur : elle suit la personne sur tous ses appareils.

   Ce que garde l'onglet, et lui seul (tab) : l'invitation ouverte, le geste en attente et l'article à proposer. Cela s'efface en se déconnectant. */
(function () {
  'use strict';
  var STR = {
    title: ['Communautés · Opidia', 'Communities · Opidia'], comms: ['Communautés', 'Communities'], t_mine: ['Pour vous', 'For you'], new_c: ['Créer une communauté', 'Create a community'], more_a: ['Autre', 'More'], brief: ['En bref', 'TL;DR'], brief_wait: ["L'IA lit l'article…", 'The AI is reading the article…'], brief_by: ["Résumé écrit par une IA à partir de l'article de {0}. Elle peut se tromper : c'est l'article qui fait foi.", 'Summary written by an AI from the article of {0}. It can be wrong: the article is what counts.'], brief_none: ["Pas de résumé : {0} ne laisse pas lire assez de cet article. Lisez-le sur son site.", 'No summary: {0} does not let us read enough of this article. Read it on its site.'],
    data_6: ["« En bref » : quand quelqu'un le demande, le serveur d'Opidia lit l'article chez le journal et envoie son texte à une IA, qui écrit le résumé. Rien sur vous ni sur la communauté ne part avec. Le résumé est gardé 7 jours.", '"TL;DR": when someone asks for it, the Opidia server reads the article at the newspaper and sends its text to an AI, which writes the summary. Nothing about you or the community goes with it. The summary is kept for 7 days.'], t_infos: ['Infos', 'News'], t_news: ['La Une', 'Front page'], t_rate: ['Popularité', 'Popularity'], t_search: ['Chercher', 'Search'], t_feed: ['Opinions', 'Opinions'], t_reco: ['MyIA', 'MyAI'], all: ['Tout Opidia', 'All of Opidia'], close: ['Fermer', 'Close'], cancel: ['Annuler', 'Cancel'], retry: ['Réessayer', 'Try again'], wait: ['Un instant…', 'One moment…'],
    mine: ['Mes communautés', 'My communities'], mine_t: ['La Une d\'un groupe, choisie par celles et ceux qui la lisent.', 'A group\'s front page, chosen by the people who read it.'],
    mine_0: ['Aucune communauté pour le moment. Ouvrez une invitation, ou créez la vôtre.', 'No community for now. Open an invitation, or create your own.'],
    shut: ['Vos communautés s\'ouvrent avec votre clé Opidia, la même pour toutes.', 'Your communities open with your Opidia passkey, the same one for all of them.'], open: ['Créer une clé ou me connecter', 'Create a passkey or sign in'],
    off: ['Cette page n\'est pas ouverte pour le moment.', 'This page is not open for now.'],
    new_t: ['Créer la Une d\'un groupe', 'Create a group\'s front page'], paste: ['Collez le lien du premier article', 'Paste the link of the first article'], check: ['Continuer', 'Continue'],
    name: ['Le nom du groupe', 'The name of the group'], name_ex: ['La promo, la famille, le quartier…', 'The class, the family, the neighbourhood…'], create: ['Créer la communauté', 'Create the community'], change: ['Changer d\'article', 'Change the article'],
    new_s: ['Vous gérerez cette communauté.', 'You will manage this community.'], ai_s: ['Résumé écrit par une IA, qui peut se tromper', 'Summary written by an AI, which can be wrong'], idle_s: ['Un accès sans visite s\'efface après 30 jours.', 'An access with no visit is erased after 30 days.'],
    new_note: ['Vous gérez la communauté que vous créez : inviter, annuler une invitation, choisir l\'article d\'accueil. Cela ne montre pas qui sont les membres.', 'You manage the community you create: inviting, cancelling an invitation, choosing the welcome article. It does not show who the members are.'],
    made: ['« {0} » est prête', '“{0}” is ready'], made_t: ['Envoyez l\'invitation à votre groupe. Le premier article se lit tout de suite, sans inscription.', 'Send the invitation to your group. The first article can be read right away, without signing up.'], see: ['Voir la Une', 'See the front page'],
    inv_t: ['Vous avez reçu une invitation', 'You have received an invitation'], read_at: ['Lire sur {0}', 'Read on {0}'], join: ['Rejoindre', 'Join'], group_une: ['Voir la Une du groupe', 'See the group\'s front page'],
    warn: ['Toute personne qui reçoit cette invitation peut accéder au groupe.', 'Anyone who receives this invitation can enter the group.'],
    first_gone: ['L\'article d\'accueil n\'est plus là. La personne qui gère la communauté peut en choisir un autre.', 'The welcome article is no longer here. The person who manages the community can choose another one.'],
    wipe: ['Effacer cette invitation de cet onglet', 'Erase this invitation from this tab'], wiped: ['Invitation effacée de cet onglet', 'Invitation erased from this tab'], about: ['Qu\'est-ce qu\'Opidia ?', 'What is Opidia?'],
    join_t: ['Rejoindre « {0} »', 'Join “{0}”'],
    key: ['Votre clé Opidia suffit pour toutes vos communautés. Les autres membres ne voient pas qui a réagi. Dans un petit groupe, le contexte peut parfois permettre de le deviner.', 'Your Opidia passkey is enough for all your communities. The other members do not see who reacted. In a small group, the context can sometimes let them guess.'],
    add: ['Proposer un article', 'Suggest an article'], dest: ['Destination : {0}', 'Destination: {0}'], dest_s: ['L\'article reste dans ce groupe. Il ne va pas à la Une publique.', 'The article stays in this group. It does not go to the public front page.'], add_url: ['Collez le lien de l\'article', 'Paste the link of the article'], add_go: ['Proposer', 'Suggest'], added: ['Proposé à la communauté', 'Suggested to the community'], already: ['Déjà proposé : le voici', 'Already suggested: here it is'],
    kept: ['Lectures retenues', 'Chosen by the group'], recent: ['Propositions récentes', 'Recent suggestions'], none: ['Aucun article pour le moment. Proposez le premier.', 'No article for now. Suggest the first one.'], why: ['Pourquoi cet ordre ?', 'Why this order?'],
    une_t: ['La Une du groupe', 'The group\'s front page'], n_top: ['À la Une du groupe', 'The group\'s top story'], up: ['Plus de place', 'More room'], down: ['Moins de place', 'Less room'], on_1: ['▲ Plus de place', '▲ More room'], on_2: ['▼ Moins de place', '▼ Less room'], off_1: ['Réaction annulée', 'Reaction cancelled'], own: ['proposé par vous', 'suggested by you'], own_push: ['Vous avez proposé cet article : ce sont les autres qui réagissent.', 'You suggested this article: it is for the others to react.'], also: ['Le même événement ailleurs', 'The same story elsewhere'],
    today: ['Aujourd\'hui', 'Today'], yesterday: ['Hier', 'Yesterday'],
    why_1: ['▲ veut dire « plus de place », ▼ « moins de place ». Ce n\'est pas un avis sur ce que dit l\'article.', '▲ means “more room”, ▼ “less room”. It is not an opinion on what the article says.'],
    why_2: ['Un article est retenu quand cinq participants au moins l\'ont jugé en trois jours, avec plus de ▲ que de ▼. Son score est celui de la Une d\'Opidia : (▲ − ▼) / (▲ + ▼ + 10).', 'An article is chosen when at least five participants have judged it within three days, with more ▲ than ▼. Its score is the one used on Opidia\'s front page: (▲ − ▼) / (▲ + ▼ + 10).'],
    why_3: ['L\'ordre est refait tous les quarts d\'heure. Aucun nombre n\'est affiché : dans un petit groupe, il aiderait à deviner qui a réagi.', 'The order is worked out again every quarter of an hour. No number is shown: in a small group, it would help guess who reacted.'],
    why_4: ['Chaque membre compte une seule fois, même avec plusieurs appareils. Rien ne vient de la Une générale, et rien n\'y va.', 'Each member counts only once, even with several devices. Nothing comes from the general front page, and nothing goes there.'],
    data: ['Ce qui est gardé', 'What is kept'],
    data_1: ['Chaque communauté vous connaît par un code qui lui est propre. Votre compte n\'y est pas écrit, et rien n\'y mène à vos notes.', 'Each community knows you by a code of its own. Your account is not written there, and nothing there leads to your ratings.'],
    data_2: ['Opidia garde les articles proposés pendant 30 jours, les ▲ et les ▼ pendant 3 jours, une invitation pendant 7 jours et un signalement pendant 30 jours. Un accès ou une communauté sans visite depuis 30 jours s\'efface. Les copies de sauvegarde peuvent les garder plus longtemps.', 'Opidia keeps suggested articles for 30 days, ▲ and ▼ for 3 days, an invitation for 7 days and a report for 30 days. An access or a community with no visit for 30 days is erased. Backup copies may keep them longer.'],
    data_3: ['Les autres membres ne voient ni la liste des membres, ni qui a proposé, réagi ou signalé. Dans un petit groupe, le contexte peut parfois permettre de le deviner.', 'The other members see neither the list of members nor who suggested, reacted or reported. In a small group, the context can sometimes let them guess.'],
    data_4: ['L\'équipe d\'Opidia lit ce qui est signalé : le titre et l\'adresse de l\'article, ou le nom de la communauté.', 'The Opidia team reads what is reported: the title and address of the article, or the name of the community.'],
    data_5: ['Ce n\'est pas un anonymat total. Quand vous êtes connecté, le serveur refait votre code pour retrouver vos communautés. Une personne qui aurait à la fois la base et la clé secrète du serveur pourrait le refaire aussi.', 'This is not total anonymity. When you are signed in, the server works out your code again to find your communities. Someone who had both the database and the server\'s secret key could do it too.'],
    this: ['Cette communauté', 'This community'],
    manage: ['Gérer les invitations', 'Manage invitations'], manage_t: ['Inviter, annuler, confier la gestion', 'Invite, cancel, hand over'], invite: ['Inviter', 'Invite'], invite_l: ['Inviter une personne à participer', 'Invite someone to take part'],
    invite_t: ['Le lien vaut sept jours au plus.', 'The link is valid for seven days at most.'], renew: ['Annuler les invitations et en faire une nouvelle', 'Cancel the invitations and make a new one'], renew_t: ['Les liens déjà envoyés ne marchent plus. Les personnes entrées gardent leur accès.', 'The links already sent stop working. The people who joined keep their access.'],
    revoke: ['Annuler toutes les invitations', 'Cancel all the invitations'], revoked: ['Invitations annulées', 'Invitations cancelled'], n_inv: ['Invitations en cours : {0}', 'Current invitations: {0}'],
    hand: ['Confier la gestion', 'Hand over the management'], hand_t: ['À envoyer à une personne déjà membre. Le lien marche une seule fois ; ensuite, vous ne gérez plus la communauté.', 'To send to someone who is already a member. The link works only once; after that, you no longer manage the community.'],
    take_t: ['Gérer « {0} » ?', 'Manage “{0}”?'], take: ['Devenir responsable des invitations', 'Take care of the invitations'], take_p: ['Une personne vous confie la gestion : inviter, annuler une invitation, choisir l\'article d\'accueil. Cela ne montre pas qui sont les membres et ne donne aucun avantage dans le classement.', 'Someone is handing the management over to you: inviting, cancelling an invitation, choosing the welcome article. It does not show who the members are and gives no advantage in the ranking.'], taken: ['Vous gérez cette communauté', 'You manage this community'],
    idle: ['Un accès sans visite depuis trente jours s\'efface, le vôtre aussi. Sans personne pour gérer, plus personne ne peut inviter.', 'An access with no visit for thirty days is erased, and so is yours. With nobody to manage, nobody can be invited any more.'],
    share: ['Partager', 'Share'], copy: ['Copier le lien', 'Copy the link'], copied: ['Lien copié', 'Link copied'], share_x: ['Une invitation à lire ensemble', 'An invitation to read together'],
    leave: ['Quitter et effacer mes contributions', 'Leave and erase my contributions'], leave_s: ['On vous montre d\'abord ce qui s\'efface', 'We first show you what gets erased'], leave_t: ['Quitter « {0} » ?', 'Leave “{0}”?'],
    l_react: ['Vos ▲ et vos ▼ sont effacés.', 'Your ▲ and ▼ are erased.'], l_gone_1: ['Un article que vous avez proposé est effacé.', 'One article you suggested is erased.'], l_gone_n: ['{0} articles que vous avez proposés sont effacés.', '{0} articles you suggested are erased.'],
    l_keep_1: ['Un article reste, parce qu\'une autre personne le soutient en ce moment. Rien ne dira que vous l\'avez proposé.', 'One article stays, because someone else supports it at the moment. Nothing will say that you suggested it.'], l_keep_n: ['{0} articles restent, parce que d\'autres personnes les soutiennent en ce moment. Rien ne dira que vous les avez proposés.', '{0} articles stay, because other people support them at the moment. Nothing will say that you suggested them.'],
    l_ask: ['Demander son retrait à l\'équipe', 'Ask the team to remove it'], l_asked: ['Demande envoyée', 'Request sent'],
    l_man: ['Vous gérez cette communauté. Sans vous, les invitations sont annulées et personne ne peut en faire d\'autres.', 'You manage this community. Without you, the invitations are cancelled and nobody can make new ones.'], l_last: ['Vous êtes la dernière personne : la communauté entière est effacée.', 'You are the last person: the whole community is erased.'],
    l_back: ['Une invitation encore valable permet de revenir, comme à toute personne qui l\'a reçue.', 'An invitation that is still valid lets you come back, like anyone who received it.'], l_rest: ['Votre clé Opidia et vos autres communautés ne changent pas.', 'Your Opidia passkey and your other communities do not change.'], left: ['C\'est effacé', 'It is erased'],
    other: ['Proposer à une autre communauté', 'Suggest to another community'], other_t: ['Seule l\'adresse de l\'article est reprise', 'Only the address of the article is used'], undo: ['Retirer ma proposition', 'Withdraw my suggestion'], undone: ['Proposition retirée', 'Suggestion withdrawn'], undone_k: ['L\'article reste : une autre personne le soutient. Rien ne dit que vous l\'avez proposé.', 'The article stays: someone else supports it. Nothing says that you suggested it.'],
    first: ['En faire l\'article d\'accueil', 'Make it the welcome article'], first_t: ['Le premier que voient les personnes invitées', 'The first one that invited people see'], first_ok: ['Article d\'accueil changé', 'Welcome article changed'], is_first: ['article d\'accueil', 'welcome article'], first_0: ['Aucun article d\'accueil : les personnes invitées voient seulement le nom du groupe. Choisissez-en un avec « ⋯ ».', 'No welcome article: invited people only see the name of the group. Choose one with “⋯”.'],
    report: ['Signaler à l\'équipe d\'Opidia', 'Report to the Opidia team'], report_t: ['Les autres membres ne le voient pas', 'The other members do not see it'], reported: ['Merci, c\'est signalé', 'Thank you, it is reported'],
    to_t: ['Proposer à une communauté', 'Suggest to a community'], to_0: ['Vous n\'avez pas encore de communauté. Vous pouvez en créer une avec cet article.', 'You have no community yet. You can create one with this article.'], to_new: ['Créer une communauté avec cet article', 'Create a community with this article'],
    closed: ['Cette communauté n\'est pas ouverte pour vous', 'This community is not open to you'], closed_t: ['Si vous êtes membre, entrez avec votre clé Opidia. Sinon, demandez une invitation à votre groupe.', 'If you are a member, enter with your Opidia passkey. Otherwise, ask your group for an invitation.'], closed_in: ['Demandez une invitation à votre groupe. Un accès sans visite depuis trente jours s\'efface.', 'Ask your group for an invitation. An access with no visit for thirty days is erased.'],
    e_invite: ['Cette invitation n\'est plus valable. Demandez-en une nouvelle à votre groupe.', 'This invitation is no longer valid. Ask your group for a new one.'], e_not_listed: ['Ce site n\'est pas dans la liste des médias d\'Opidia.', 'This site is not in Opidia\'s list of media.'], e_not_article: ['Cette adresse mène à un accueil ou à une rubrique, pas à un article.', 'This address leads to a home page or a section, not to an article.'],
    e_url: ['Cette adresse ne semble pas être un article.', 'This address does not look like an article.'], e_link_missing: ['Le journal répond que cette page n\'existe pas.', 'The newspaper says this page does not exist.'], e_link_hidden: ['Cet article a été retiré.', 'This article has been removed.'], e_no_title: ['Le journal ne donne pas le titre de cet article. Essayez un autre lien.', 'The newspaper does not give the title of this article. Try another link.'],
    e_name: ['Donnez un nom au groupe, en 60 signes au plus.', 'Give the group a name, 60 characters at most.'], e_too_many: ['Beaucoup de demandes. Réessayez dans un moment.', 'Many requests. Try again in a while.'], e_gone: ['Cet article n\'est plus dans la communauté.', 'This article is no longer in the community.'], e_no_access: ['Vous n\'avez plus accès à cette communauté.', 'You no longer have access to this community.'],
    e_offline: ['Pas de réponse. Vérifiez votre connexion.', 'No answer. Check your connection.'], e_server: ['Quelque chose n\'a pas marché. Réessayez.', 'Something went wrong. Try again.']
  };
  STR.e_sign_in = STR.shut; STR.e_text = STR.e_name;
  var ICO = { x: 'M6 6l12 12M18 6L6 18', invite: 'M10 11.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM3.5 19.5c.6-3.3 3.2-5 6.5-5s5.9 1.7 6.5 5M18.5 8.5v6M15.5 11.5h6', spark: 'M12 3.5l1.7 4.8 4.8 1.7-4.8 1.7L12 16.5l-1.7-4.8L5.5 10l4.8-1.7zM18.5 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z', up: 'M12 4l7.5 8H15v8H9v-8H4.5z', down: 'M12 20l-7.5-8H9V4h6v8h4.5z', dots: 'M5.5 12h.01M12 12h.01M18.5 12h.01' };
  var $ = function (id) { return document.getElementById(id); }, main = $('main');
  var LANG, WHO = '', AI = 0, MINE = [], turn = 0, NOW = null, MARK = '', PICK = null;          /* WHO : la personne connectée, ou '' ; MINE : ses communautés ; NOW : celle à l'écran ; MARK : l'article à montrer ; PICK : l'article à proposer */

  /* ------------------------------------------------------------ outils */
  function t(key) { var s = STR[key][LANG === 'en' ? 1 : 0], a = arguments; return s.replace(/\{(\d)\}/g, function (m, n) { return a[+n + 1]; }).replace(/ ([?!:;»])/g, '\u00a0$1').replace(/« /g, '«\u00a0'); }
  function esc(s) { return String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  var OUT = '<svg class="out" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17L17 7M8.5 7H17v8.5"/></svg>';          /* « ↗ » dessiné : écrit en caractère, l'iPhone le remplace par un carré bleu */
  var CHEV = '\u2060<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9.5l6 6 6-6"/></svg>';
  function ico(name) { return '<svg class="ico' + (name === 'dots' ? ' fat' : '') + '" viewBox="0 0 24 24" aria-hidden="true"><path d="' + ICO[name] + '"/></svg>'; }
  function load(name) { try { return localStorage.getItem(name) || ''; } catch (err) { return ''; } }
  function parse(text) { try { return JSON.parse(text) || null; } catch (err) { return null; } }
  /* Ce que garde cet onglet. Sans valeur, on lit ; null efface. */
  function tab(name, value) {
    try {
      var all = parse(sessionStorage.getItem('opidia-groupe')) || {};
      if (value === undefined) return all[name] || null;
      if (value) all[name] = value; else delete all[name];
      sessionStorage.setItem('opidia-groupe', JSON.stringify(all));
    } catch (err) {}
    return null;
  }
  function wipe() { try { sessionStorage.removeItem('opidia-groupe'); } catch (err) {} }
  function newId() { return Array.prototype.map.call(crypto.getRandomValues(new Uint8Array(12)), function (b) { return ('0' + b.toString(16)).slice(-2); }).join(''); }

  function call(method, path, data) {
    return fetch('/api/' + path, { method: method, headers: { 'Content-Type': 'application/json' }, body: method === 'GET' ? undefined : JSON.stringify(data || {}) }).then(function (r) {
      return r.json().catch(function () { throw { error: 'offline' }; }).then(function (d) {
        if (r.ok) return d;
        if (d.error === 'sign_in' && WHO) { WHO = ''; MINE = []; wipe(); go('#'); }          /* déconnectée ailleurs : rien ne reste à l'écran */
        throw d;
      });
    }, function () { throw { error: 'offline' }; });
  }
  function group(method, path, data) { return call(method, 'groupes/' + NOW.id + (path || ''), data); }
  function message(err) { return t(err && STR['e_' + err.error] ? 'e_' + err.error : 'e_server'); }
  var toastTimer;
  function toast(text) { var b = $('toast'); b.textContent = text; b.hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(function () { b.hidden = true; }, 3400); }
  function oops(err) { toast(message(err)); }
  function popup(html) { var p = $('pop'); p.innerHTML = html; if (!p.open) p.showModal(); p.scrollTop = 0; }
  /* Une explication : son titre, une croix, le texte. Une ligne courte et son « i » : le texte attend dans TIPS que quelqu'un le demande (les mêmes que dans app.js). */
  function note(title, html) { popup('<div class="pop-hd"><h2 id="pop-t">' + title + '</h2><button type="button" class="pop-x" data-act="close" aria-label="' + t('close') + '">' + ico('x') + '</button></div>' + html); }
  var TIPS = {};
  function tip(key, short, title, text) { TIPS[key] = [title, '<p>' + text + '</p>']; return '<div class="tip"><p>' + short + '</p><button type="button" class="info" data-act="info" data-v="' + key + '" aria-label="' + title + '" title="' + title + '">i</button></div>'; }
  function shut() { if ($('pop').open) $('pop').close(); }
  function day(text) {
    var d = new Date(text + 'T12:00:00'), n = Math.round((new Date().setHours(12, 0, 0, 0) - d) / 864e5);
    return n < 1 ? t('today') : n === 1 ? t('yesterday') : d.toLocaleDateString(LANG === 'en' ? 'en-GB' : 'fr', { day: 'numeric', month: 'long' });
  }

  /* ------------------------------------------------------------ la connexion */
  function list() { return (WHO ? call('GET', 'groupes') : Promise.resolve({ items: [] })).then(function (d) { MINE = d.items; }); }
  function ask(gesture) {          /* passer par la connexion d'Opidia : le geste attend dans cet onglet */
    tab('todo', gesture);
    try { sessionStorage.setItem('opidia-back', '#groupes'); } catch (err) {}
    location.href = 'index.html#sign-up';
  }
  function signed(gesture) { if (WHO) run(gesture); else ask(gesture); }

  /* ------------------------------------------------------------ les gestes, repris une fois au retour de la connexion */
  function run(g) {
    var seen = tab('invitation') || {};
    if (g.act === 'go') { go(g.to); return; }
    if (g.act === 'create') {
      main.innerHTML = '<p class="empty">' + t('wait') + '</p>';
      call('PUT', 'groupes/' + g.id, { name: g.name, url: g.url }).then(function (d) { return list().then(function () { history.replaceState(null, '', '#g=' + g.id); made(g, d.invite); }); }).catch(function (err) { creating({ url: g.url, name: g.name }); oops(err); });
    }
    if (g.act === 'join') {
      call('POST', 'groupes/' + g.id + '/entrer', { invite: seen.group === g.id ? seen.secret : '' }).then(list).then(function () {
        if (!g.article) return;
        MARK = g.article;
        return call('PUT', 'groupes/' + g.id + '/articles/' + g.article, { value: g.value }).catch(function (err) { if (err.error !== 'own_item') oops(err); });
      }).then(function () { go('#g=' + g.id); }, function (err) { go('#g=' + g.id); oops(err); });
    }
  }
  function go(to) { if ((location.hash || '#') === to) route(); else location.hash = to; }

  /* ------------------------------------------------------------ morceaux d'écran */
  /* Les onglets de l'application (web/app/app.js, BAR), avec les mêmes dessins : pour une personne connectée, cette page est le troisième écran de
     l'onglet « Infos ». Sans compte (une invitation ouverte), aucun onglet : seulement « Tout Opidia ». */
  var TABS = [['news', 'M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7 9h7M7 13h7'], ['rate', 'M3 17l6-6 4 4 8-9M15 6h6v6'], ['search', 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.3 15.3L20.5 20.5'],
    ['feed', 'M20.5 11.5c0 4.1-3.8 7.5-8.5 7.5-1.3 0-2.6-.3-3.7-.8L3.5 19.5l1.4-3.9A7 7 0 0 1 3.5 11.5C3.5 7.4 7.3 4 12 4s8.5 3.4 8.5 7.5z'], ['reco', 'M12 3.5l1.7 4.8 4.8 1.7-4.8 1.7L12 16.5l-1.7-4.8L5.5 10l4.8-1.7zM18.5 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z']];
  function frame() {
    var inside = !!WHO;
    document.documentElement.lang = LANG; document.title = t('title');
    document.body.classList.toggle('inside', inside);
    $('feeds').hidden = $('tabs').hidden = $('bal').hidden = !inside; $('add').hidden = !inside || !NOW || !NOW.member;          /* « Proposer » : dans une communauté dont on est membre */
    $('feeds').setAttribute('aria-label', t('t_infos')); $('tabs').setAttribute('aria-label', 'Opidia');
    $('feeds').innerHTML = '<a href="app.html#news">' + t('t_news') + '</a><a href="app.html#news/mine">' + t('t_mine') + '</a><a href="#une" aria-current="page">' + t('comms') + '</a>';
    $('add').innerHTML = '<span aria-hidden="true">+</span>' + t('add_go'); $('add').setAttribute('aria-label', t('add'));
    $('bal').innerHTML = ico('dots'); $('bal').setAttribute('aria-label', t('more_a')); $('bal').title = t('more_a'); $('bal').href = 'app.html#more';
    $('tabs').innerHTML = TABS.map(function (x, i) { return '<a href="app.html#' + x[0] + '"' + (i ? '' : ' aria-current="page"') + '><svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + x[1] + '"/></svg>' + t('t_' + (i ? x[0] : 'infos')) + '</a>'; }).join('');
    $('all').textContent = t('all') + ' ›'; $('all').href = 'index.html'; $('all').hidden = inside;
    $('foot').innerHTML = '<div class="row"><a href="index.html">' + t('about') + '</a><button type="button" class="lnk" data-act="data">' + t('data') + '</button><button type="button" class="lnk" data-act="lang" lang="' + (LANG === 'en' ? 'fr' : 'en') + '">' + (LANG === 'en' ? 'Français' : 'English') + '</button></div>';
  }
  function show(html) { frame(); main.innerHTML = html; var h = main.querySelector('h1'); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } if (!MARK) window.scrollTo(0, 0); }
  /* La photo passe par le serveur d'Opidia (server/communautes.py, photo) : le journal ne voit pas qui lit. Si elle ne vient pas, sa place se ferme. */
  function shot(x) { return x.photo ? '<img class="shot" src="/api/groupes/photo/' + x.id + '" alt="" loading="lazy">' : ''; }
  function away(x, cls, more, inside) { return '<a class="' + cls + '" href="' + esc(x.url) + '" target="_blank" rel="noopener noreferrer nofollow"' + more + '>' + inside + '</a>'; }
  function arrows(x) {
    function one(v, name) { return '<button type="button" data-act="push" data-v="' + v + '" aria-pressed="' + (x.my === v) + '" aria-label="' + t(name) + '" title="' + t(x.own ? 'own_push' : name) + '"' + (x.own ? ' disabled' : '') + '>' + ico(name) + '</button>'; }
    return '<span class="push" data-on="' + (x.my || 0) + '" data-id="' + x.id + '">' + one(1, 'up') + one(-1, 'down') + '</span>';
  }
  /* « En bref » : le résumé de l'article, écrit par l'IA quand on le demande (server/bref.py), si le journal laisse lire l'article. Rien n'est demandé
     à l'IA avant ce geste. */
  function briefButton(x) { return AI && x.tldr ? '<button type="button" class="pill tldr" data-act="brief" data-v="' + x.id + '" aria-expanded="false">' + ico('spark') + '<span>' + t('brief') + '</span></button>' : ''; }
  /* La même carte que dans l'application (web/app/fil.css), sans ce qu'un groupe ne montre pas : ni nombre entre les flèches, ni commentaires, ni qui a proposé. */
  function card(x) {
    var member = NOW && NOW.member, notes = [day(x.day)].concat(x.own ? t('own') : [], member && NOW.first === x.id ? t('is_first') : []);
    return '<li class="ncard' + (x.rank === 1 ? ' n-top' : '') + (x.photo ? '' : ' nopic') + '" data-id="' + x.id + '"><div class="n-body">' + (x.rank === 1 ? '<p class="n-mark">' + t('n_top') + '</p>' : '') +
      away(x, 'press', '', '<span class="n-src"><strong>' + esc(x.source) + '</strong> ' + OUT + '\u00a0· <span class="nb">' + notes.join('</span>\u00a0· <span class="nb">') + '</span></span><b dir="auto">' + esc(x.title) + '</b>') + '</div>' + (x.photo ? away(x, 'n-pic', ' tabindex="-1" aria-hidden="true"', shot(x)) : '') +
      '<div class="acts">' + arrows(x) + briefButton(x) + (member ? '<span class="dots"><button type="button" class="ib" data-act="article" data-v="' + x.id + '" aria-haspopup="dialog" aria-label="⋯ ' + esc(x.title) + '">' + ico('dots') + '</button></span>' : '') + '</div><div class="n-brief" data-brief="' + x.id + '"></div>' +
      (x.also && x.also.length ? '<div class="also"><p class="mut small">' + t('also') + '</p><ul>' + x.also.map(function (o) { return '<li><a href="' + esc(o.url) + '" target="_blank" rel="noopener noreferrer nofollow" title="' + esc(o.title) + '">' + esc(o.source) + ' ' + OUT + '</a>' + arrows(o) + '</li>'; }).join('') + '</ul></div>' : '') + '</li>';
  }
  /* Les lectures retenues d'un côté, les propositions récentes de l'autre. `named` : l'en-tête de l'écran dit déjà ce que sont les premières. */
  function une(items, named) {
    var kept = items.filter(function (x) { return x.rank; }), rest = items.filter(function (x) { return !x.rank; });
    function list(title, some) { return some.length ? (title ? '<h2 class="n-sep">' + t(title) + '</h2>' : '') + '<ol class="nlist">' + some.map(card).join('') + '</ol>' : ''; }
    return items.length ? list(named ? '' : 'kept', kept) + list(named && !kept.length ? '' : 'recent', rest) : '<p class="empty">' + t('none') + '</p>';
  }
  function linkBox(url) { return '<input class="link" readonly value="' + esc(url) + '" aria-label="' + t('copy') + '"><div class="go">' + (navigator.share ? '<button type="button" class="btn" data-act="share" data-v="' + esc(url) + '">' + t('share') + '</button>' : '') + '<button type="button" class="btn' + (navigator.share ? ' quiet' : '') + '" data-act="copy" data-v="' + esc(url) + '">' + t('copy') + '</button></div>'; }
  function inviteUrl(secret) { return location.origin + location.pathname + '#i=' + secret; }

  /* ------------------------------------------------------------ écrans */
  function creating(d) {          /* un article vérifié : il ne manque que le nom */
    show('<h1>' + t('new_t') + '</h1><form data-form="create" data-url="' + esc(d.url) + '">' + (d.title ? '<div class="first"><small>' + esc(d.source) + '</small><h2 dir="auto">' + esc(d.title) + '</h2></div>' : '') +
      '<label class="field">' + t('name') + '<input name="name" required maxlength="60" autocomplete="off" placeholder="' + t('name_ex') + '" value="' + esc(d.name || '') + '"></label><p class="err" role="alert"></p>' + tip('new', t('new_s'), t('manage'), t('new_note')) +
      '<div class="go"><button class="btn">' + t('create') + '</button></div></form><a class="lnk" href="#" data-act="home">' + t('change') + '</a>');
  }
  function made(g, secret) {
    NOW = { id: g.id, name: g.name, member: true };
    show('<h1 dir="auto">' + t('made', esc(g.name)) + '</h1><p class="mut">' + t('made_t') + '</p><div class="panel"><p class="small">' + t('warn') + ' ' + t('invite_t') + '</p>' + linkBox(inviteUrl(secret)) + '</div><div class="go"><button type="button" class="btn quiet" data-act="see">' + t('see') + '</button></div>');
  }
  function home() {
    NOW = null;
    show('<h1>' + t('mine') + '</h1><p class="mut">' + t('mine_t') + '</p>' +
      (!WHO ? '<div class="panel"><p>' + t('shut') + '</p><div class="row"><button type="button" class="btn" data-act="open">' + t('open') + '</button></div></div>' :
        (MINE.length ? '<ul class="opts">' + MINE.map(function (x) { return '<li><a href="#g=' + x.id + '"><span dir="auto">' + esc(x.name) + '</span><i aria-hidden="true">›</i></a></li>'; }).join('') + '</ul>' : '<p class="empty">' + t('mine_0') + '</p>') +
        '<h2 class="sec">' + t('new_t') + '</h2><form data-form="first"><label class="field">' + t('paste') + '<input name="url" type="text" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="https://" required></label><p class="err" role="alert"></p><div class="row"><button class="btn">' + t('check') + '</button></div></form>'));
  }
  function reader(d) {          /* une invitation ouverte : lire d'abord. Rien n'est enregistré. */
    NOW = { id: d.id, name: d.name, member: false };
    show('<p class="over">' + t('inv_t') + '</p><h1 dir="auto">' + esc(d.name) + '</h1>' +
      (d.first ? '<div class="first">' + shot(d.first) + '<small>' + esc(d.first.source) + '</small><h2 dir="auto">' + esc(d.first.title) + '</h2><div class="row"><a class="btn" href="' + esc(d.first.url) + '" target="_blank" rel="noopener noreferrer nofollow">' + t('read_at', esc(d.first.source)) + ' ' + OUT + '</a>' + arrows(d.first) + briefButton(d.first) + '</div><div class="n-brief" data-brief="' + d.first.id + '"></div></div>' : '<p class="empty">' + t('first_gone') + '</p>') +
      '<div class="go"><button type="button" class="btn" data-act="join">' + t('join') + '</button>' + (d.items ? '' : '<button type="button" class="btn quiet" data-act="une">' + t('group_une') + '</button>') + '</div><p class="mut small panel">' + t('warn') + '</p>' + (d.items ? une(d.items) + '<button type="button" class="lnk" data-act="why">' + t('why') + '</button>' : '') +
      '<p><button type="button" class="lnk" data-act="wipe">' + t('wipe') + '</button></p>');
  }
  function board(d) {
    NOW = { id: d.id, name: d.name, member: true, manage: d.manage, first: d.first, invites: d.invites, items: d.items };
    show('<div class="fh"><h1 class="fh-t"><button type="button" data-act="groups" aria-haspopup="dialog" title="' + t('mine') + '"><span dir="auto">' + esc(d.name) + '</span>' + CHEV + '</button></h1>' + (d.manage ? '<button type="button" class="fh-b" data-act="inv">' + ico('invite') + '<span>' + t('invite') + '</span></button>' : '') + '</div>' +
      '<div class="fh-n"><p>' + t(d.items.some(function (x) { return x.rank; }) ? 'une_t' : 'recent') + '</p><button type="button" class="info" data-act="why" aria-label="' + t('why') + '" title="' + t('why') + '">i</button><button type="button" class="more" data-act="group" aria-haspopup="dialog" aria-label="' + t('this') + '" title="' + t('this') + '">' + ico('dots') + '</button></div>' +
      (d.manage && !d.first ? '<p class="mut small panel">' + t('first_0') + '</p>' : '') + une(d.items, true) + (d.manage ? '<div class="fh-end"><button type="button" data-act="inv">' + t('invite_l') + '</button></div>' : ''));
    if (MARK) { var spot = main.querySelector('[data-id="' + MARK + '"]'); MARK = ''; if (spot) { spot = spot.closest('.ncard'); spot.classList.add('mark'); spot.scrollIntoView({ block: 'center' }); } }
  }
  function closed(to) {
    NOW = null;
    show('<h1>' + t('closed') + '</h1><p class="mut">' + t(WHO ? 'closed_in' : 'closed_t') + '</p><div class="go">' + (WHO ? '' : '<button type="button" class="btn" data-act="open" data-v="' + esc(to) + '">' + t('open') + '</button>') + '<a class="btn quiet" href="#">' + t('mine') + '</a></div>');
  }
  function choose() {          /* « Proposer à… » */
    var url = tab('article'), mine = ++turn;
    if (!WHO) { ask({ act: 'go', to: '#proposer' }); return; }
    NOW = null;
    call('POST', 'groupes/apercu', { url: url }).then(function (d) {
      if (mine !== turn) return;
      show('<h1>' + t('to_t') + '</h1><div class="first"><small>' + esc(d.source) + '</small><h2 dir="auto">' + esc(d.title) + '</h2></div>' +
        (MINE.length ? '<ul class="opts">' + MINE.map(function (x) { return '<li><button type="button" data-act="to" data-v="' + x.id + '"><span dir="auto">' + esc(x.name) + '</span><i aria-hidden="true">›</i></button></li>'; }).join('') + '</ul>' : '<p class="empty">' + t('to_0') + '</p>') +
        '<div class="go"><button type="button" class="btn quiet" data-act="to-new">' + t('to_new') + '</button></div>');
      PICK = d;
    }, function (err) { if (mine === turn) { home(); oops(err); } });
  }
  function fail(err, again) { NOW = null; show('<p class="empty">' + message(err) + '</p><div class="row"><button type="button" class="btn quiet" data-act="retry">' + t('retry') + '</button></div>'); ACTS.retry = again; }

  /* Une adresse, un écran. « #g=… » montre la communauté si la personne en est membre ; sinon, l'invitation ouverte dans cet onglet ; sinon, rien. */
  function route() {
    var h = {}, mine = ++turn, invitation = tab('invitation'), here = location.hash;
    here.slice(1).split('&').forEach(function (part) { var i = part.indexOf('='); if (i > 0) h[part.slice(0, i)] = decodeURIComponent(part.slice(i + 1)); });
    shut();
    if (h.i) { history.replaceState(null, '', '#'); openInvitation(h.i, false); return; }          /* le secret quitte l'adresse avant la première demande */
    if (h.u) { tab('article', h.u); history.replaceState(null, '', '#proposer'); choose(); return; }
    if (here === '#proposer') { choose(); return; }
    if (here === '#une') {          /* « Communautés », dans l'en-tête : qui n'a qu'une communauté arrive droit sur sa Une */
      history.replaceState(null, '', MINE.length === 1 ? '#g=' + MINE[0].id : '#');
      if (MINE.length === 1) { route(); return; }
    }
    if (!/^[0-9a-f]{24}$/.test(h.g || '')) { home(); return; }
    if (!WHO) { if (invitation && invitation.group === h.g) openInvitation(invitation.secret, false); else closed(here); return; }
    call('GET', 'groupes/' + h.g).then(function (d) {
      if (mine !== turn) return;
      board(d);
      if (h.t) { history.replaceState(null, '', '#g=' + h.g); NOW.code = h.t; popup('<h2 id="pop-t">' + t('take_t', esc(d.name)) + '</h2><p>' + t('take_p') + '</p><div class="go"><button type="button" class="btn" data-act="take">' + t('take') + '</button><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div>'); }
    }, function (err) {
      if (mine !== turn) return;
      if (err.error !== 'no_access') fail(err, route);
      else if (invitation && invitation.group === h.g) openInvitation(invitation.secret, false, true);
      else closed(here);
    });
  }
  function openInvitation(secret, all, outside) {          /* outside : on sait déjà que la personne n'est pas membre */
    var mine = ++turn;
    main.innerHTML = '<p class="empty">' + t('wait') + '</p>';
    call('POST', 'groupes/ouvrir', all ? { invite: secret, all: true } : { invite: secret }).then(function (d) {
      if (mine !== turn) return;
      tab('invitation', { secret: secret, group: d.id });
      history.replaceState(null, '', '#g=' + d.id);
      if (WHO && !outside && !all) call('GET', 'groupes/' + d.id).then(board, function () { reader(d); }); else reader(d);
    }, function (err) { if (mine === turn) { if (err.error === 'invite') { tab('invitation', null); home(); $('main').insertAdjacentHTML('afterbegin', '<p class="panel" role="alert">' + message(err) + '</p>'); } else fail(err, function () { openInvitation(secret, all); }); } });
  }
  /* Le nom du groupe ouvre la liste des communautés : passer à une autre, ou en créer une */
  function groups() {
    popup('<h2 id="pop-t">' + t('mine') + '</h2><ul class="opts">' + MINE.map(function (x) { return '<li><button type="button" data-act="to-group" data-v="' + x.id + '"' + (x.id === NOW.id ? ' aria-current="true"' : '') + '><span dir="auto">' + esc(x.name) + '</span><i aria-hidden="true">' + (x.id === NOW.id ? '✓' : '›') + '</i></button></li>'; }).join('') +
      '<li><button type="button" data-act="home"><span>+ ' + t('new_c') + '</span><i aria-hidden="true">›</i></button></li></ul><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>');
  }
  function refresh() { return group('GET').then(board, oops); }
  function find(id) { return NOW.items.concat.apply(NOW.items, NOW.items.map(function (x) { return x.also; })).filter(function (x) { return x.id === id; })[0]; }
  function joining(more) {          /* avant la première participation : ce que cela veut dire */
    NOW.want = more || {};
    popup('<h2 id="pop-t">' + t('join_t', esc(NOW.name)) + '</h2><p>' + t('key') + '</p><p class="mut small">' + t('warn') + '</p><p><button type="button" class="lnk" data-act="data" data-v="join">' + t('data') + '</button></p><div class="go"><button type="button" class="btn" data-act="join-yes">' + t('join') + '</button><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div>');
  }
  function managing() {
    popup('<h2 id="pop-t">' + t('manage') + '</h2><p class="mut small">' + t('n_inv', NOW.invites) + '</p><ul class="opts"><li><button type="button" data-act="inv"><span>' + t('invite') + '<small>' + t('invite_t') + '</small></span><i aria-hidden="true">›</i></button></li>' +
      '<li><button type="button" data-act="inv" data-v="1"><span>' + t('renew') + '<small>' + t('renew_t') + '</small></span><i aria-hidden="true">›</i></button></li><li><button type="button" data-act="revoke"><span>' + t('revoke') + '</span></button></li>' +
      '<li><button type="button" data-act="hand"><span>' + t('hand') + '</span><i aria-hidden="true">›</i></button></li></ul>' + tip('idle', t('idle_s'), t('manage'), t('idle')) + '<div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>');
  }

  /* ------------------------------------------------------------ ce que font les boutons */
  var ACTS = {
    close: shut, home: function () { shut(); go('#'); }, groups: groups, 'to-group': function (v) { shut(); go('#g=' + v); }, see: function () { refresh(); },
    open: function (v) { ask({ act: 'go', to: v || '#' }); },
    lang: function () { LANG = LANG === 'en' ? 'fr' : 'en'; try { localStorage.setItem('opidia-lang', LANG); } catch (err) {} route(); },
    info: function (v, el) {          /* dans une fenêtre déjà ouverte, le texte se déplie sous sa ligne */
      var line = el.parentNode, old = line.nextSibling;
      if (!el.closest('#pop')) { note(TIPS[v][0], TIPS[v][1]); return; }
      if (old && old.className === 'tip-in') { old.remove(); el.setAttribute('aria-expanded', 'false'); return; }
      line.insertAdjacentHTML('afterend', '<div class="tip-in">' + TIPS[v][1] + '</div>'); el.setAttribute('aria-expanded', 'true');
    },
    why: function () { note(t('why'), '<p>' + t('why_1') + '</p><p>' + t('why_2') + '</p><p>' + t('why_3') + '</p><p>' + t('why_4') + '</p>'); },
    brief: function (v, el) {          /* chaque article a sa zone : une réponse lente s'écrit dans la sienne ; le bouton referme le résumé, et le rouvre sans le redemander */
      var box = el.closest('.ncard, .first').querySelector('[data-brief="' + v + '"]');
      if (box.firstChild) { box.hidden = !box.hidden; el.setAttribute('aria-expanded', String(!box.hidden)); return; }
      el.setAttribute('aria-expanded', 'true'); box.innerHTML = '<p class="mut small" role="status">' + t('brief_wait') + '</p>';
      call('POST', 'groupes/bref/' + v + '?lang=' + LANG).then(function (d) {
        if (!box.isConnected) return;
        box.innerHTML = '<section class="tldr-box" tabindex="-1"><h3>' + ico('spark') + t('brief') + '</h3>' + (d.text ? '<p dir="auto">' + esc(d.text) + '</p>' + tip('brief-' + v, t('ai_s'), t('brief'), t('brief_by', esc(d.source))) : '<p>' + t('brief_none', esc(d.source)) + '</p>') + '</section>';
        if (!box.hidden) { box.firstChild.focus({ preventScroll: true }); box.scrollIntoView({ block: 'nearest' }); }
      }, function (err) { box.innerHTML = ''; box.hidden = false; el.setAttribute('aria-expanded', 'false'); oops(err); });
    },
    data: function (v) { popup('<h2 id="pop-t">' + t('data') + '</h2>' + [1, 2, 3, 4, 5, 6].map(function (n) { return '<p>' + t('data_' + n) + '</p>'; }).join('') + '<div class="go"><button type="button" class="btn" data-act="' + (v ? 'rejoin' : 'close') + '">' + t('close') + '</button></div>'); },
    rejoin: function () { joining(NOW.want); },
    join: function () { joining(); },
    'join-yes': function () { var w = NOW.want; shut(); signed({ act: 'join', id: NOW.id, article: w.article, value: w.value }); },
    une: function () { openInvitation((tab('invitation') || {}).secret, true); },
    wipe: function () { wipe(); go('#'); toast(t('wiped')); },
    push: function (v, el) {
      var box = el.closest('.push'), id = box.getAttribute('data-id'), was = +box.getAttribute('data-on'), next = was === +v ? 0 : +v;
      if (!NOW.member) { joining({ article: id, value: +v }); return; }
      function draw(value) { box.setAttribute('data-on', value); box.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', +b.getAttribute('data-v') === value); }); }
      draw(next);
      group('PUT', '/articles/' + id, { value: next }).then(function (d) { var x = find(id); if (x) x.my = d.my; toast(t(!d.my ? 'off_1' : d.my > 0 ? 'on_1' : 'on_2') + ' · ' + NOW.name); }, function (err) { draw(was); oops(err); });
    },
    add: function () { popup('<h2 id="pop-t">' + t('add') + '</h2><p>' + t('dest', '<b dir="auto">' + esc(NOW.name) + '</b>') + '</p><p class="mut small">' + t('dest_s') + '</p><form data-form="add"><label class="field">' + t('add_url') + '<input name="url" type="text" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="https://" required></label><p class="err" role="alert"></p><div class="go"><button class="btn">' + t('add_go') + '</button><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div></form>'); $('pop').querySelector('input').focus(); },
    to: function (v) {          /* toucher une communauté ne publie rien : l'article part avec « Proposer » */
      var x = MINE.filter(function (m) { return m.id === v; })[0];
      popup('<h2 id="pop-t">' + t('add') + '</h2><p><b dir="auto">' + esc(PICK.title) + '</b></p><p>' + t('dest', '<b dir="auto">' + esc(x.name) + '</b>') + '</p><p class="mut small">' + t('dest_s') + '</p><div class="go"><button type="button" class="btn" data-act="to-yes" data-v="' + v + '">' + t('add_go') + '</button><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div>');
    },
    'to-yes': function (v, el) { el.disabled = true; send(v, tab('article')).catch(function () { el.disabled = false; }); },
    'to-new': function () { creating(PICK); },
    article: function (v) {
      var x = find(v);
      popup('<h2 id="pop-t" dir="auto">' + esc(x.title) + '</h2>' + (x.own ? '<p class="mut small">' + t('own_push') + '</p>' : '') + '<ul class="opts"><li><button type="button" data-act="elsewhere" data-v="' + v + '"><span>' + t('other') + '<small>' + t('other_t') + '</small></span><i aria-hidden="true">›</i></button></li>' +
        (NOW.manage && NOW.first !== v ? '<li><button type="button" data-act="first" data-v="' + v + '"><span>' + t('first') + '<small>' + t('first_t') + '</small></span></button></li>' : '') +
        (x.own ? '<li><button type="button" data-act="undo" data-v="' + v + '"><span>' + t('undo') + '</span></button></li>' : '') +
        '<li><button type="button" data-act="report" data-v="' + v + '"><span>' + t('report') + '<small>' + t('report_t') + '</small></span></button></li></ul><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>');
    },
    elsewhere: function (v) { tab('article', find(v).url); go('#proposer'); },
    first: function (v) { shut(); group('PUT', '/accueil', { article: v }).then(function () { toast(t('first_ok')); refresh(); }, oops); },
    undo: function (v) { shut(); group('DELETE', '/articles/' + v).then(function (d) { toast(t(d.removed ? 'undone' : 'undone_k')); refresh(); }, oops); },
    report: function (v) { shut(); group('POST', (v ? '/articles/' + v : '') + '/signaler', {}).then(function () { toast(t('reported')); }, oops); },
    group: function () {
      function line(act, name, more, cls) { return '<li><button type="button" data-act="' + act + '"' + (cls ? ' class="' + cls + '"' : '') + '><span>' + t(name) + (more ? '<small>' + t(more) + '</small>' : '') + '</span></button></li>'; }
      popup('<h2 id="pop-t" dir="auto">' + esc(NOW.name) + '</h2><ul class="opts">' + (NOW.manage ? line('manage', 'manage', 'manage_t') : '') + line('report', 'report', 'report_t') + line('leave', 'leave', 'leave_s', 'down') + '</ul><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>');
    },
    manage: managing,
    inv: function (v) { group('POST', '/invitation', v ? { renew: true } : {}).then(function (d) { NOW.invites = v ? 1 : NOW.invites + 1; popup('<h2 id="pop-t">' + t('invite') + '</h2><p class="small">' + t('warn') + ' ' + t('invite_t') + '</p>' + linkBox(inviteUrl(d.invite)) + '<div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>'); }, oops); },
    revoke: function () { group('DELETE', '/invitation').then(function () { NOW.invites = 0; managing(); toast(t('revoked')); }, oops); },
    hand: function () { group('POST', '/confier').then(function (d) { popup('<h2 id="pop-t">' + t('hand') + '</h2><p>' + t('hand_t') + ' ' + t('invite_t') + '</p>' + linkBox(location.origin + location.pathname + '#g=' + NOW.id + '&t=' + d.code) + '<div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>'); }, oops); },
    take: function () { shut(); group('POST', '/gerer', { code: NOW.code }).then(function () { toast(t('taken')); refresh(); }, oops); },
    share: function (v) { navigator.share({ title: t('share_x'), url: v }).catch(function () {}); },
    copy: function (v, el) { function done() { toast(t('copied')); } if (navigator.clipboard) navigator.clipboard.writeText(v).then(done, function () { el.closest('.pop, .panel').querySelector('.link').select(); }); else el.closest('.pop, .panel').querySelector('.link').select(); },
    leave: function () {
      group('GET', '/depart').then(function (d) {
        var n = d.kept.length, points = d.last ? [t('l_last')] : [t('l_react')].concat(d.removed ? (d.removed > 1 ? t('l_gone_n', d.removed) : t('l_gone_1')) : [],
          n ? (n > 1 ? t('l_keep_n', n) : t('l_keep_1')) + '<ul class="kept">' + d.kept.map(function (x) { return '<li><b dir="auto">' + esc(x.title) + '</b><button type="button" class="lnk" data-act="remove" data-v="' + x.id + '">' + t('l_ask') + '</button></li>'; }).join('') + '</ul>' : [], d.manage ? t('l_man') : t('l_back'));
        popup('<h2 id="pop-t">' + t('leave_t', esc(NOW.name)) + '</h2><ul class="pts">' + points.concat(t('l_rest')).map(function (p) { return '<li>' + p + '</li>'; }).join('') + '</ul><div class="go"><button type="button" class="btn danger" data-act="leave-yes">' + t('leave') + '</button>' +
          (d.manage && !d.last ? '<button type="button" class="btn quiet" data-act="hand">' + t('hand') + '</button>' : '') + '<button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div>');
      }, oops);
    },
    remove: function (v, el) { group('POST', '/articles/' + v + '/signaler', { remove: true }).then(function () { el.disabled = true; el.textContent = t('l_asked'); }, oops); },
    'leave-yes': function (v, el) { el.disabled = true; group('DELETE').then(gone, function (err) { el.disabled = false; oops(err); }); }
  };
  function gone() {
    var seen = tab('invitation'), id = NOW.id;
    MINE = MINE.filter(function (x) { return x.id !== id; }); if (seen && seen.group === id) tab('invitation', null);
    shut(); go('#'); toast(t('left'));
  }
  function send(id, url) {
    return call('POST', 'groupes/' + id + '/articles', { url: url }).then(function (d) { MARK = d.id; tab('article', null); shut(); go('#g=' + id); toast(t(d.new ? 'added' : 'already')); }, function (err) { oops(err); throw err; });
  }
  var FORMS = {
    first: function (f) { return call('POST', 'groupes/apercu', { url: f.url.value }).then(creating); },
    add: function (f) { return send(NOW.id, f.url.value); },
    create: function (f) { if (!f.name.value.trim()) return Promise.reject({ error: 'name' }); signed({ act: 'create', id: newId(), name: f.name.value.trim(), url: f.getAttribute('data-url') }); return Promise.resolve(); }
  };

  document.addEventListener('click', function (e) {
    var el = e.target.closest('[data-act]');
    if (e.target === $('pop')) { shut(); return; }
    if (!el) return;
    if (el.tagName === 'A') e.preventDefault();
    ACTS[el.getAttribute('data-act')](el.getAttribute('data-v'), el);
  });
  document.addEventListener('error', function (e) {
    var img = e.target, box = img.className === 'shot' && img.closest('.ncard');
    if (box) box.classList.add('nopic');
    if (img.className === 'shot') (img.closest('.n-pic') || img).remove();
  }, true);
  document.addEventListener('submit', function (e) {
    var f = e.target, b = e.submitter || f.querySelector('button'), out = f.querySelector('.err');
    e.preventDefault();
    if (b.disabled) return;
    b.disabled = true; out.textContent = '';
    FORMS[f.getAttribute('data-form')](f).then(function () { b.disabled = false; }, function (err) { b.disabled = false; out.textContent = message(err); });
  });
  window.addEventListener('hashchange', route);
  /* Glisser le doigt de côté ouvre l'onglet d'à côté, comme dans l'application : même geste net, mêmes endroits laissés tranquilles. */
  (function () {
    var from = null;
    function aside(el) { for (; el && el !== document.body; el = el.parentElement) if (el.scrollWidth > el.clientWidth + 4 && /auto|scroll/.test(getComputedStyle(el).overflowX)) return true; return false; }
    document.addEventListener('touchstart', function (e) {
      var p = e.touches[0], el = e.target;
      from = null;
      if (e.touches.length !== 1 || $('feeds').hidden || $('pop').open) return;
      if (p.clientX < 24 || p.clientX > innerWidth - 24 || !el.closest || el.closest('input, textarea, select, [contenteditable]') || aside(el)) return;
      if ([].some.call(main.querySelectorAll('input:not([readonly]), textarea'), function (i) { return i.value; })) return;          /* un lien ou un nom est en train d'être écrit : il ne se perd pas */
      from = { x: p.clientX, y: p.clientY, at: Date.now() };
    }, { passive: true });
    document.addEventListener('touchmove', function (e) { if (e.touches.length > 1) from = null; }, { passive: true });
    document.addEventListener('touchcancel', function () { from = null; }, { passive: true });
    document.addEventListener('touchend', function (e) {
      var p = e.changedTouches[0], dx, dy, was = from, all = [].slice.call($('feeds').querySelectorAll('a')), to;
      from = null;
      if (!was) return;
      dx = p.clientX - was.x; dy = p.clientY - was.y;
      to = all[all.indexOf($('feeds').querySelector('[aria-current]')) + (dx < 0 ? 1 : -1)];
      if (to && Math.abs(dx) >= 64 && Math.abs(dx) > 2.2 * Math.abs(dy) && Date.now() - was.at < 700) to.click();
    }, { passive: true });
  })();
  /* Une déconnexion, ou une autre personne, dans un autre onglet : ce qui est à l'écran se ferme ici aussi. */
  function check() {
    if (document.hidden || !WHO) return;
    call('GET', 'me').then(function (d) { if ((d.account ? d.account.shelf : '') === WHO) return; wipe(); main.innerHTML = ''; history.replaceState(null, '', '#'); start(); }, function () {});
  }
  document.addEventListener('visibilitychange', check);
  window.addEventListener('pageshow', function (e) { if (e.persisted) check(); });

  LANG = load('opidia-lang') || 'fr';
  function start() {
    call('GET', 'me').then(function (d) {
      if (!d.communautes) { show('<p class="empty">' + t('off') + '</p>'); return; }
      WHO = d.account ? d.account.shelf : ''; AI = +d.ai || 0;          /* AI : l'IA est branchée, « En bref » se montre */
      return list().then(function () {
        var todo = tab('todo');
        tab('todo', null);          /* une seule fois, et seulement au retour de la connexion */
        if (todo && WHO) run(todo); else route();
      });
    }).catch(function (err) { fail(err, start); });
  }
  start();
})();
