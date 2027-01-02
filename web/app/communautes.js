/* Les groupes : les écrans. « Notre Une », les articles choisis ensemble ; « Nos avis », ce que le groupe pense d'un sujet. Le serveur est dans server/communautes.py.

   On lit une invitation sans compte. Pour participer, on passe par la connexion habituelle d'Opidia (index.html), puis on revient ici reprendre le
   geste, une fois (ask, start, run). La liste « Mes groupes » vient du serveur : elle suit la personne sur tous ses appareils.

   Ce que garde l'onglet, et lui seul (tab) : l'invitation ouverte, le geste en attente et l'article à proposer. Cela s'efface en se déconnectant. */
(function () {
  'use strict';
  var STR = {
    title: ['Groupes · Opidia', 'Groups · Opidia'], comms: ['Groupes', 'Groups'], new_c: ['Créer un groupe', 'Create a group'], more_a: ['Autre', 'More'], brief: ['En bref', 'TL;DR'], brief_wait: ["L'IA lit l'article…", 'The AI is reading the article…'], brief_by: ["Résumé écrit par une IA à partir de l'article de {0}. Elle peut se tromper : c'est l'article qui fait foi.", 'Summary written by an AI from the article of {0}. It can be wrong: the article is what counts.'], brief_none: ["Pas de résumé : {0} ne laisse pas lire assez de cet article. Lisez-le sur son site.", 'No summary: {0} does not let us read enough of this article. Read it on its site.'],
    data_6: ["« En bref » : quand quelqu'un le demande, le serveur d'Opidia lit l'article chez le journal et envoie son texte à une IA, qui écrit le résumé. Rien sur vous ni sur le groupe ne part avec. Le résumé est gardé 7 jours.", '"TL;DR": when someone asks for it, the Opidia server reads the article at the newspaper and sends its text to an AI, which writes the summary. Nothing about you or the group goes with it. The summary is kept for 7 days.'], t_infos: ['Infos', 'News'], t_rate: ['Popularité', 'Popularity'], t_search: ['Chercher', 'Search'], t_feed: ['Opinions', 'Opinions'], t_reco: ['MyIA', 'MyAI'], all: ['Tout Opidia', 'All of Opidia'], close: ['Fermer', 'Close'], cancel: ['Annuler', 'Cancel'], retry: ['Réessayer', 'Try again'], wait: ['Un instant…', 'One moment…'],
    mine: ['Mes groupes', 'My groups'], mine_t: ['Choisissez ensemble quoi lire, et voyez ce que vous en pensez entre vous.', 'Choose together what to read, and see what you think of it among yourselves.'],
    mine_0: ['Aucun groupe pour le moment. Ouvrez une invitation, ou créez le vôtre.', 'No group for now. Open an invitation, or create your own.'],
    shut: ['Vos groupes s\'ouvrent avec votre clé Opidia, la même pour tous.', 'Your groups open with your Opidia passkey, the same one for all of them.'], open: ['Créer une clé ou me connecter', 'Create a passkey or sign in'],
    off: ['Cette page n\'est pas ouverte pour le moment.', 'This page is not open for now.'],
    new_t: ['Créer un groupe', 'Create a group'],
    name: ['Le nom du groupe', 'The name of the group'], name_ex: ['Les amis, la promo, la famille…', 'Friends, the class, the family…'], create: ['Créer le groupe', 'Create the group'],
    new_s: ['Vous gérerez ce groupe.', 'You will manage this group.'], ai_s: ['Résumé écrit par une IA, qui peut se tromper', 'Summary written by an AI, which can be wrong'], idle_s: ['Un accès sans visite s\'efface après 30 jours.', 'An access with no visit is erased after 30 days.'],
    new_note: ['Vous gérez le groupe que vous créez : inviter, annuler une invitation, choisir l\'article d\'accueil. Cela ne montre pas qui sont les membres.', 'You manage the group you create: inviting, cancelling an invitation, choosing the welcome article. It does not show who the members are.'],
    made: ['« {0} » est prêt', '“{0}” is ready'], made_t: ['Envoyez l\'invitation à votre groupe. Le premier contenu se lit tout de suite, sans inscription.', 'Send the invitation to your group. The first item can be read right away, without signing up.'], see: ['Voir le groupe', 'See the group'],
    inv_t: ['Vous avez reçu une invitation', 'You have received an invitation'], read_at: ['Lire sur {0}', 'Read on {0}'], join: ['Rejoindre', 'Join'], group_une: ['Voir la Une du groupe', 'See the group\'s front page'],
    warn: ['Toute personne qui reçoit cette invitation peut accéder au groupe.', 'Anyone who receives this invitation can enter the group.'],
    first_gone: ['Le contenu d\'accueil n\'est plus là. La personne qui gère le groupe peut en choisir un autre.', 'The welcome item is no longer here. The person who manages the group can choose another one.'],
    wipe: ['Effacer cette invitation de cet onglet', 'Erase this invitation from this tab'], wiped: ['Invitation effacée de cet onglet', 'Invitation erased from this tab'], about: ['Qu\'est-ce qu\'Opidia ?', 'What is Opidia?'],
    join_t: ['Rejoindre « {0} »', 'Join “{0}”'],
    key: ['Votre clé Opidia suffit pour tous vos groupes. Les autres membres ne voient ni qui a réagi, ni qui a donné quel avis. Si vous êtes peu nombreux, ils peuvent le deviner ; à deux, c\'est sûr.', 'Your Opidia passkey is enough for all your groups. The other members see neither who reacted nor who gave which opinion. If there are only a few of you, they can guess; with two people, it is certain.'],
    add: ['Proposer un article', 'Suggest an article'], dest: ['Destination : {0}', 'Destination: {0}'], dest_s: ['L\'article reste dans ce groupe. Il ne va pas à la Une publique.', 'The article stays in this group. It does not go to the public front page.'], add_url: ['Collez le lien de l\'article', 'Paste the link of the article'], add_go: ['Proposer', 'Suggest'], added: ['Proposé au groupe', 'Suggested to the group'], already: ['Déjà proposé : le voici', 'Already suggested: here it is'],
    kept: ['Lectures retenues', 'Chosen by the group'], recent: ['Propositions récentes', 'Recent suggestions'], none: ['Aucun article pour le moment. Proposez le premier.', 'No article for now. Suggest the first one.'], why: ['Pourquoi cet ordre ?', 'Why this order?'],
    une_t: ['La Une du groupe', 'The group\'s front page'], n_top: ['À la Une du groupe', 'The group\'s top story'], up: ['Plus de place', 'More room'], down: ['Moins de place', 'Less room'], on_1: ['▲ Plus de place', '▲ More room'], on_2: ['▼ Moins de place', '▼ Less room'], off_1: ['Réaction annulée', 'Reaction cancelled'], own: ['proposé par vous', 'suggested by you'], own_push: ['Vous avez proposé cet article : ce sont les autres qui réagissent.', 'You suggested this article: it is for the others to react.'], also: ['Le même événement ailleurs', 'The same story elsewhere'],
    today: ['Aujourd\'hui', 'Today'], yesterday: ['Hier', 'Yesterday'],
    why_1: ['▲ veut dire « plus de place », ▼ « moins de place ». Ce n\'est pas un avis sur ce que dit l\'article.', '▲ means “more room”, ▼ “less room”. It is not an opinion on what the article says.'],
    why_2: ['Un article est retenu quand cinq participants au moins l\'ont jugé en trois jours, avec plus de ▲ que de ▼. Son score est celui de la Une d\'Opidia : (▲ − ▼) / (▲ + ▼ + 10).', 'An article is chosen when at least five participants have judged it within three days, with more ▲ than ▼. Its score is the one used on Opidia\'s front page: (▲ − ▼) / (▲ + ▼ + 10).'],
    why_3: ['L\'ordre est refait tous les quarts d\'heure. Aucun nombre n\'est affiché : dans un petit groupe, il aiderait à deviner qui a réagi.', 'The order is worked out again every quarter of an hour. No number is shown: in a small group, it would help guess who reacted.'],
    why_4: ['Chaque membre compte une seule fois, même avec plusieurs appareils. Rien ne vient de la Une générale, et rien n\'y va.', 'Each member counts only once, even with several devices. Nothing comes from the general front page, and nothing goes there.'],
    data: ['Ce qui est gardé', 'What is kept'],
    data_1: ['Chaque groupe vous connaît par un code qui lui est propre : votre compte n\'y est pas écrit. Vos avis y sont rangés sous un autre code pour chaque sujet, et illisibles sans la clé secrète du serveur.', 'Each group knows you by a code of its own: your account is not written there. Your opinions are stored there under another code for each topic, and cannot be read without the server\'s secret key.'],
    data_2: ['Opidia garde les articles proposés pendant 30 jours, les ▲ et les ▼ pendant 3 jours, une invitation pendant 7 jours et un signalement pendant 30 jours. Un accès ou un groupe sans visite depuis 30 jours s\'efface. Les copies de sauvegarde peuvent les garder plus longtemps.', 'Opidia keeps suggested articles for 30 days, ▲ and ▼ for 3 days, an invitation for 7 days and a report for 30 days. An access or a group with no visit for 30 days is erased. Backup copies may keep them longer.'],
    data_3: ['Les autres membres ne voient ni la liste des membres, ni qui a proposé, réagi, noté ou signalé. Si vous êtes peu nombreux, ils peuvent le deviner ; à deux avis, chacun connaît celui de l\'autre.', 'The other members see neither the list of members nor who suggested, reacted, rated or reported. If there are only a few of you, they can guess; with two opinions, each person knows the other\'s.'],
    data_4: ['L\'équipe d\'Opidia lit ce qui est signalé : le titre et l\'adresse de l\'article, ou le nom du groupe.', 'The Opidia team reads what is reported: the title and address of the article, or the name of the group.'],
    data_5: ['Ce n\'est pas un anonymat total. Quand vous êtes connecté, le serveur refait votre code pour retrouver vos groupes. Une personne qui aurait à la fois la base et la clé secrète du serveur pourrait le refaire aussi.', 'This is not total anonymity. When you are signed in, the server works out your code again to find your groups. Someone who had both the database and the server\'s secret key could do it too.'],
    this: ['Ce groupe', 'This group'],
    manage: ['Gérer les invitations', 'Manage invitations'], manage_t: ['Inviter, annuler, confier la gestion', 'Invite, cancel, hand over'], invite: ['Inviter', 'Invite'], invite_l: ['Inviter une personne à participer', 'Invite someone to take part'],
    invite_t: ['Le lien vaut sept jours au plus.', 'The link is valid for seven days at most.'], renew: ['Annuler les invitations et en faire une nouvelle', 'Cancel the invitations and make a new one'], renew_t: ['Les liens déjà envoyés ne marchent plus. Les personnes entrées gardent leur accès.', 'The links already sent stop working. The people who joined keep their access.'],
    revoke: ['Annuler toutes les invitations', 'Cancel all the invitations'], revoked: ['Invitations annulées', 'Invitations cancelled'], n_inv: ['Invitations en cours : {0}', 'Current invitations: {0}'],
    hand: ['Confier la gestion', 'Hand over the management'], hand_t: ['À envoyer à une personne déjà membre. Le lien marche une seule fois ; ensuite, vous ne gérez plus le groupe.', 'To send to someone who is already a member. The link works only once; after that, you no longer manage the group.'],
    take_t: ['Gérer « {0} » ?', 'Manage “{0}”?'], take: ['Devenir responsable des invitations', 'Take care of the invitations'], take_p: ['Une personne vous confie la gestion : inviter, annuler une invitation, choisir l\'article d\'accueil. Cela ne montre pas qui sont les membres et ne donne aucun avantage dans le classement.', 'Someone is handing the management over to you: inviting, cancelling an invitation, choosing the welcome article. It does not show who the members are and gives no advantage in the ranking.'], taken: ['Vous gérez ce groupe', 'You manage this group'],
    idle: ['Un accès sans visite depuis trente jours s\'efface, le vôtre aussi. Sans personne pour gérer, plus personne ne peut inviter.', 'An access with no visit for thirty days is erased, and so is yours. With nobody to manage, nobody can be invited any more.'],
    share: ['Partager', 'Share'], copy: ['Copier le lien', 'Copy the link'], copied: ['Lien copié', 'Link copied'], share_x: ['Une invitation à lire, et à donner son avis', 'An invitation to read, and to give your opinion'],
    leave: ['Quitter et effacer mes contributions', 'Leave and erase my contributions'], leave_s: ['On vous montre d\'abord ce qui s\'efface', 'We first show you what gets erased'], leave_t: ['Quitter « {0} » ?', 'Leave “{0}”?'],
    l_react: ['Vos ▲ et vos ▼ sont effacés.', 'Your ▲ and ▼ are erased.'], l_gone_1: ['Un article que vous avez proposé est effacé.', 'One article you suggested is erased.'], l_gone_n: ['{0} articles que vous avez proposés sont effacés.', '{0} articles you suggested are erased.'],
    l_keep_1: ['Un article reste, parce qu\'une autre personne le soutient en ce moment. Rien ne dira que vous l\'avez proposé.', 'One article stays, because someone else supports it at the moment. Nothing will say that you suggested it.'], l_keep_n: ['{0} articles restent, parce que d\'autres personnes les soutiennent en ce moment. Rien ne dira que vous les avez proposés.', '{0} articles stay, because other people support them at the moment. Nothing will say that you suggested them.'],
    l_ask: ['Demander son retrait à l\'équipe', 'Ask the team to remove it'], l_asked: ['Demande envoyée', 'Request sent'],
    l_man: ['Vous gérez ce groupe. Sans vous, les invitations sont annulées et personne ne peut en faire d\'autres.', 'You manage this group. Without you, the invitations are cancelled and nobody can make new ones.'], l_last: ['Vous êtes la dernière personne : le groupe entier est effacé.', 'You are the last person: the whole group is erased.'],
    l_back: ['Une invitation encore valable permet de revenir, comme à toute personne qui l\'a reçue.', 'An invitation that is still valid lets you come back, like anyone who received it.'], l_rest: ['Vos notes sur Opidia, votre clé et vos autres groupes ne changent pas.', 'Your ratings on Opidia, your passkey and your other groups do not change.'], left: ['C\'est effacé', 'It is erased'],
    other: ['Proposer à un autre groupe', 'Suggest to another group'], other_t: ['Seul l\'article ou le sujet est repris', 'Only the article or the topic is used'], undo: ['Retirer ma proposition', 'Withdraw my suggestion'], undone: ['Proposition retirée', 'Suggestion withdrawn'], undone_k: ['L\'article reste : une autre personne le soutient. Rien ne dit que vous l\'avez proposé.', 'The article stays: someone else supports it. Nothing says that you suggested it.'],
    first: ['En faire le contenu d\'accueil', 'Make it the welcome item'], first_t: ['Le premier que voient les personnes invitées', 'The first one that invited people see'], first_ok: ['Contenu d\'accueil changé', 'Welcome item changed'], is_first: ['article d\'accueil', 'welcome article'], first_0: ['Aucun contenu d\'accueil : les personnes invitées voient seulement le nom du groupe. Choisissez-en un avec « ⋯ ».', 'No welcome item: invited people only see the name of the group. Choose one with “⋯”.'],
    report: ['Signaler à l\'équipe d\'Opidia', 'Report to the Opidia team'], report_t: ['Les autres membres ne le voient pas', 'The other members do not see it'], reported: ['Merci, c\'est signalé', 'Thank you, it is reported'],
    to_t: ['Proposer à un groupe', 'Suggest to a group'], to_0: ['Vous n\'avez pas encore de groupe. Créez-en un : c\'est ce qu\'il verra en premier.', 'You have no group yet. Create one: this is what it will see first.'], to_new: ['Créer un groupe avec ce contenu', 'Create a group with this'],
    closed: ['Ce groupe n\'est pas ouvert pour vous', 'This group is not open to you'], closed_t: ['Si vous êtes membre, entrez avec votre clé Opidia. Sinon, demandez une invitation à votre groupe.', 'If you are a member, enter with your Opidia passkey. Otherwise, ask your group for an invitation.'], closed_in: ['Demandez une invitation à votre groupe. Un accès sans visite depuis trente jours s\'efface.', 'Ask your group for an invitation. An access with no visit for thirty days is erased.'],
    e_invite: ['Cette invitation n\'est plus valable. Demandez-en une nouvelle à votre groupe.', 'This invitation is no longer valid. Ask your group for a new one.'], e_not_listed: ['Ce site n\'est pas dans la liste des médias d\'Opidia.', 'This site is not in Opidia\'s list of media.'], e_not_article: ['Cette adresse mène à un accueil ou à une rubrique, pas à un article.', 'This address leads to a home page or a section, not to an article.'],
    e_url: ['Cette adresse ne semble pas être un article.', 'This address does not look like an article.'], e_link_missing: ['Le journal répond que cette page n\'existe pas.', 'The newspaper says this page does not exist.'], e_link_hidden: ['Cet article a été retiré.', 'This article has been removed.'], e_no_title: ['Le journal ne donne pas le titre de cet article. Essayez un autre lien.', 'The newspaper does not give the title of this article. Try another link.'],
    e_name: ['Donnez un nom au groupe, en 60 signes au plus.', 'Give the group a name, 60 characters at most.'], e_too_many: ['Beaucoup de demandes. Réessayez dans un moment.', 'Many requests. Try again in a while.'], e_gone: ['Cet article n\'est plus dans le groupe.', 'This article is no longer in the group.'], e_no_access: ['Vous n\'avez plus accès à ce groupe.', 'You no longer have access to this group.'],
    t_groups: ['Groupes', 'Groups'], made_0: ['Proposez d\'abord un article ou un sujet : c\'est ce que verront les personnes invitées.', 'First suggest an article or a topic: it is what invited people will see.'], first_none: ['Ce groupe vient d\'être créé. Rejoignez-le pour proposer un premier article ou un premier sujet.', 'This group has just been created. Join it to suggest a first article or a first topic.'], g_mine: ['Mes groupes', 'My groups'],
    g_une: ['Notre Une', 'Our front page'], g_new: ['Articles proposés', 'Suggested articles'], g_avis: ['Nos avis', 'Our opinions'], g_all: ['Tout voir', 'See all'],
    g_say: ['Lire ensemble, et savoir ce que le groupe en pense.', 'Read together, and find out what the group thinks.'], g_none_a: ['Aucun article pour le moment.', 'No article for now.'], g_none_t: ['Sur quoi aimeriez-vous l\'avis du groupe ?', 'What would you like the group\'s opinion on?'], g_set: ['Réglages de ce groupe', 'Settings of this group'],
    g_set_t: ['Invitations, signaler, quitter', 'Invitations, report, leave'], n_avis: ['{0} avis', '{0} opinions'], few: ['Pas encore assez d\'avis', 'Not enough opinions yet'], few_2: ['Résultat dès 2 avis', 'Result from 2 opinions'], rate: ['Noter', 'Rate'],
    rate_2: ['Modifier', 'Change'], by_date: ['Les plus récents d\'abord', 'Most recent first'], by_n: ['Les plus notés d\'abord', 'Most rated first'], lv0: ['Très négatif', 'Very negative'],
    lv1: ['Négatif', 'Negative'], lv2: ['Neutre', 'Neutral'], lv3: ['Positif', 'Positive'], lv4: ['Très positif', 'Very positive'],
    split: ['Avis divisés', 'Divided'], ask: ['Quel est votre avis aujourd\'hui ?', 'What is your opinion today?'], scope: ['Compte dans ce groupe et sur Opidia', 'Counts in this group and on Opidia'], scope_h: ['Une note par personne', 'One rating per person'],
    scope_t: ['Votre avis sera mis à jour sur Opidia et dans les groupes où vous avez choisi de noter ce sujet. Le nouveau remplace l\'ancien. Cette page ne montre jamais votre note, même à vous : on peut vous emprunter votre téléphone.', 'Your opinion will be updated on Opidia and in the groups where you chose to rate this topic. The new one replaces the old one. This page never shows your rating, not even to you: someone may borrow your phone.'], too: ['Noter aussi dans', 'Rate in these too'], sent: ['Avis enregistré', 'Opinion saved'], sent_s: ['Il se verra dans le résultat d\'ici un quart d\'heure.', 'It will show in the result within a quarter of an hour.'],
    res: ['Ce que pense le groupe', 'What the group thinks'], res_s: ['Les membres qui ont répondu', 'The members who answered'], res_t: ['Le mot est celui de la note du milieu : autant de membres ont noté plus haut que plus bas. « Avis divisés » s\'écrit quand au moins 40\u00a0% des notes sont négatives et au moins 40\u00a0% positives.', 'The word is the one of the middle rating: as many members rated higher as lower. “Divided” is written when at least 40% of the ratings are negative and at least 40% positive.'], res_w: ['Le résultat s\'ouvre dès 2 avis. À deux, chacun connaît donc l\'avis de l\'autre. Un avis changé ou retiré se voit d\'ici un quart d\'heure.', 'The result opens from 2 opinions. With two people, each one therefore knows the other\'s opinion. An opinion changed or withdrawn shows within a quarter of an hour.'],
    cmp: ['Comparer mes groupes', 'Compare my groups'], cmp_t: ['Chaque groupe compte ses propres avis. Rien ne s\'additionne.', 'Each group counts its own opinions. Nothing is added up.'], cmp_all: ['Tout Opidia', 'All of Opidia'], on_op: ['Ce sujet sur Opidia', 'This topic on Opidia'],
    out: ['Retirer mon avis de ce groupe', 'Withdraw my opinion from this group'], out_t: ['Il ne change ni sur Opidia ni dans vos autres groupes', 'It does not change on Opidia or in your other groups'], outed: ['Avis retiré de ce groupe', 'Opinion withdrawn from this group'], what: ['Que voulez-vous proposer ?', 'What would you like to suggest?'],
    w_art: ['Un article de presse', 'A press article'], w_art_t: ['Avec son lien', 'With its link'], w_top: ['Un sujet ou une personnalité', 'A topic or a person'], w_top_t: ['Toutes les pages Wikipédia, ou presque', 'Almost every Wikipedia page'],
    find_s: ['Un nom, un sujet…', 'A name, a topic…'], find: ['Chercher un sujet ou une personnalité', 'Search for a topic or a person'], finding: ['Recherche…', 'Searching…'], other_top: ['Choisir un autre sujet', 'Choose another topic'], find_0: ['Rien trouvé. Essayez un autre mot.', 'Nothing found. Try another word.'], find_x: ['Wikipédia ne répond pas. Réessayez.', 'Wikipedia is not answering. Try again.'],
    top_s: ['Le sujet arrive sans aucune note, même pas la vôtre.', 'The topic arrives without any rating, not even yours.'], top_dest: ['Seuls les membres de ce groupe le verront ici.', 'Only the members of this group will see it here.'], linked: ['Proposer un sujet lié', 'Suggest a related topic'], linked_t: ['Pour donner son avis sur ce dont parle l\'article', 'To give an opinion on what the article is about'],
    say: ['Qu\'en pense votre groupe ? Donnez votre avis pour le découvrir.', 'What does your group think? Give your opinion to find out.'], give: ['Donner mon avis', 'Give my opinion'], undone_t: ['Le sujet reste : quelqu\'un l\'a noté. Rien ne dit que vous l\'avez proposé.', 'The topic stays: someone rated it. Nothing says that you suggested it.'], to_1: ['Proposer à un groupe', 'Suggest to one group'],
    to_n: ['Proposer à {0} groupes', 'Suggest to {0} groups'], to_ok: ['Proposé à {0} groupes', 'Suggested to {0} groups'], to_x: ['Pas encore proposé à : {0}. Réessayez.', 'Not yet suggested to: {0}. Try again.'], send: ['Inviter à donner son avis', 'Invite people to give their opinion'],
    send_in: ['Ce lien marche pour les membres du groupe.', 'This link works for the members of the group.'], l_note_1: ['Votre avis dans ce groupe est effacé.', 'Your opinion in this group is erased.'], l_note_n: ['Vos {0} avis dans ce groupe sont effacés.', 'Your {0} opinions in this group are erased.'], data_7: ['Un avis donné dans un groupe est aussi votre note sur Opidia, liée à votre compte. Dans le groupe, il reste jusqu\'à ce que vous le retiriez, que vous quittiez le groupe ou que le groupe s\'efface.', 'An opinion given in a group is also your rating on Opidia, linked to your account. In the group, it stays until you withdraw it, you leave the group or the group is erased.'],
    e_gone_topic: ['Ce sujet n\'est plus dans le groupe.', 'This topic is no longer in the group.'], e_closed: ['Cette page ne se note pas sur Opidia.', 'This page cannot be rated on Opidia.'], e_wiki_down: ['Wikipédia ne répond pas. Réessayez.', 'Wikipedia is not answering. Try again.'],
    e_offline: ['Pas de réponse. Vérifiez votre connexion.', 'No answer. Check your connection.'], e_server: ['Quelque chose n\'a pas marché. Réessayez.', 'Something went wrong. Try again.']
  };
  STR.e_sign_in = STR.shut; STR.e_text = STR.e_name; STR.e_wiki_busy = STR.e_wiki_down;
  var ICO = { x: 'M6 6l12 12M18 6L6 18', invite: 'M10 11.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM3.5 19.5c.6-3.3 3.2-5 6.5-5s5.9 1.7 6.5 5M18.5 8.5v6M15.5 11.5h6', spark: 'M12 3.5l1.7 4.8 4.8 1.7-4.8 1.7L12 16.5l-1.7-4.8L5.5 10l4.8-1.7zM18.5 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z', up: 'M12 4l7.5 8H15v8H9v-8H4.5z', down: 'M12 20l-7.5-8H9V4h6v8h4.5z', dots: 'M5.5 12h.01M12 12h.01M18.5 12h.01', find: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.3 15.3L20.5 20.5', share: 'M12 15V3.5M8 7l4-3.8L16 7M7 10.5H5.5v10h13v-10H17', back: 'M14.5 5.5L8 12l6.5 6.5' };
  var $ = function (id) { return document.getElementById(id); }, main = $('main');
  var LANG, WHO = '', AI = 0, MINE = [], turn = 0, NOW = null, MARK = '', PICK = null;          /* WHO : la personne connectée, ou '' ; MINE : ses groupes ; NOW : celle à l'écran ; MARK : l'article à montrer ; PICK : l'article ou le sujet à proposer */
  var VAL = [-10, -3, 0, 3, 10], LAST = 'opidia-groupe-dernier', SORT = 'date', FOUND = [];          /* LAST : le dernier groupe ouvert sur cet appareil, un numéro sans nom ; FOUND : les pages trouvées par la recherche */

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
  function wipe() { try { sessionStorage.removeItem('opidia-groupe'); localStorage.removeItem(LAST); } catch (err) {} }
  function newId() { return Array.prototype.map.call(crypto.getRandomValues(new Uint8Array(12)), function (b) { return ('0' + b.toString(16)).slice(-2); }).join(''); }

  function call(method, path, data) {
    return fetch('/api/' + path + '?lang=' + LANG, { method: method, headers: { 'Content-Type': 'application/json' }, body: method === 'GET' ? undefined : JSON.stringify(data || {}) }).then(function (r) {
      return r.json().catch(function () { throw { error: 'offline' }; }).then(function (d) {
        if (r.ok) return d;
        if (d.error === 'incomplete') { try { sessionStorage.setItem('opidia-ask', '1'); } catch (err) {} ask({ act: 'go', to: location.hash }); return new Promise(function () {}); }          /* noter demande d'avoir répondu aux trois questions ; au retour, le choix est de nouveau vierge */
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
  function last() { var id = load(LAST); return MINE.length === 1 ? MINE[0].id : MINE.some(function (x) { return x.id === id; }) ? id : ''; }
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
      call('PUT', 'groupes/' + g.id, { name: g.name, url: g.url, topic: g.topic }).then(function (d) { return list().then(function () { history.replaceState(null, '', '#g=' + g.id); made(g, d.invite); }); }).catch(function (err) { creating(g); oops(err); });
    }
    if (g.act === 'join') {
      call('POST', 'groupes/' + g.id + '/entrer', { invite: seen.group === g.id ? seen.secret : '' }).then(list).then(function () {
        if (!g.article) return;
        MARK = g.article;
        return call('PUT', 'groupes/' + g.id + '/articles/' + g.article, { value: g.value }).catch(function (err) { if (err.error !== 'own_item') oops(err); });
      }).then(function () { go('#g=' + g.id + (g.topic ? '&s=' + g.topic : '')); }, function (err) { go('#g=' + g.id); oops(err); });
    }
  }
  function go(to) { if ((location.hash || '#') === to) route(); else location.hash = to; }

  /* ------------------------------------------------------------ morceaux d'écran */
  /* Les onglets de l'application (web/app/app.js, BAR), avec les mêmes dessins : pour une personne connectée, cette page est l'onglet « Groupes ».
     Sans compte (une invitation ouverte), aucun onglet : seulement « Tout Opidia ». */
  var TABS = [['news', 'infos', 'M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7 9h7M7 13h7'], ['rate', 'rate', 'M3 17l6-6 4 4 8-9M15 6h6v6'], ['', 'groups', 'M9 11.2a3.4 3.4 0 1 0 0-6.8 3.4 3.4 0 0 0 0 6.8zM3 19.5a6 6 0 0 1 12 0M15.5 4.8a3.2 3.2 0 0 1 0 6M17.2 14a5.6 5.6 0 0 1 3.8 5.5'],
    ['feed', 'feed', 'M20.5 11.5c0 4.1-3.8 7.5-8.5 7.5-1.3 0-2.6-.3-3.7-.8L3.5 19.5l1.4-3.9A7 7 0 0 1 3.5 11.5C3.5 7.4 7.3 4 12 4s8.5 3.4 8.5 7.5z'], ['reco', 'reco', 'M12 3.5l1.7 4.8 4.8 1.7-4.8 1.7L12 16.5l-1.7-4.8L5.5 10l4.8-1.7zM18.5 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z']];
  function frame() {
    var inside = !!WHO;
    document.documentElement.lang = LANG; document.title = t('title');
    document.body.classList.toggle('inside', inside);
    $('tabs').hidden = $('bal').hidden = $('loupe').hidden = !inside; $('add').hidden = !inside || !NOW || !NOW.member;          /* « Proposer » : dans un groupe dont on est membre */
    $('tabs').setAttribute('aria-label', 'Opidia');
    $('add').innerHTML = '<span aria-hidden="true">+</span>' + t('add_go');
    $('loupe').innerHTML = ico('find'); $('loupe').title = t('t_search'); $('loupe').setAttribute('aria-label', t('t_search'));
    $('bal').innerHTML = ico('dots'); $('bal').setAttribute('aria-label', t('more_a')); $('bal').title = t('more_a');
    $('tabs').innerHTML = TABS.map(function (x) { return '<a href="' + (x[0] ? 'app.html#' + x[0] : '#une') + '"' + (x[0] ? '' : ' aria-current="page"') + '><svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + x[2] + '"/></svg>' + t('t_' + x[1]) + '</a>'; }).join('');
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
  /* ---- « Nos avis » */
  /* Les cinq visages de l'application (app.js, FACES). Aucun n'est mis en avant, et aucun ne reste choisi après le geste. */
  var EYES = '<circle cx="8.4" cy="9.7" r="1.55"/><circle cx="15.6" cy="9.7" r="1.55"/>', FACES = [EYES + '<path d="M7.4 17.5q4.6-4.9 9.2 0M5.7 5.5l4.1 2M18.3 5.5l-4.1 2"/>', EYES + '<path d="M8.1 16.7q3.9-2.9 7.8 0"/>', EYES + '<path d="M8.2 15.7h7.6"/>', EYES + '<path d="M7.9 14.4q4.1 3.3 8.2 0"/>',
    '<path class="full" d="M8.2 12.7C4.1 9.8 6.2 6.3 8.2 8.6C10.2 6.3 12.3 9.8 8.2 12.7zM15.8 12.7C11.7 9.8 13.8 6.3 15.8 8.6C17.8 6.3 19.9 9.8 15.8 12.7z"/><path d="M7.5 15.3q4.5 4.5 9 0"/>'];
  function sign(v) { return (v > 0 ? '+' : v < 0 ? '\u2212' : '') + Math.abs(v); }
  function rate5() { return '<div class="rate5">' + VAL.map(function (v, i) { return '<button type="button" data-act="rate" data-v="' + v + '" data-lv="' + i + '" aria-label="' + sign(v) + ', ' + t('lv' + i) + '" title="' + t('lv' + i) + '"><i><svg class="fc" viewBox="0 0 24 24" aria-hidden="true">' + FACES[i] + '</svg></i><b>' + sign(v) + '</b></button>'; }).join('') + '</div>'; }
  function lvOf(x) { return x.split ? 'split' : VAL.indexOf(x.median); }
  function wordOf(x) { return t(x.split ? 'split' : 'lv' + VAL.indexOf(x.median)); }
  function said(x) { return x.open ? '<i class="dot" data-lv="' + lvOf(x) + '"></i>' + t('n_avis', x.n) + ' · ' + wordOf(x) : t('few_2'); }
  /* La photo d'un sujet vient de Wikipédia, comme dans l'application ; celle d'un article, jamais du journal (shot). */
  function thumb(x, big) { return '<span class="thumb">' + (x.image ? '<img src="' + esc(big ? x.image : x.image.replace(/\/\d+px-/, '/120px-')) + '" alt="" loading="lazy" referrerpolicy="no-referrer">' : '<span aria-hidden="true">' + esc(Array.from(x.title)[0]) + '</span>') + '</span>'; }
  function opinion(x) { var to = '#g=' + NOW.id + '&s=' + x.id; return '<li><a class="g-to" href="' + to + '">' + thumb(x) + '<span><b dir="auto">' + esc(x.title) + '</b><small>' + said(x) + '</small></span></a><a class="g-go" href="' + to + '">' + t(x.done ? 'rate_2' : 'rate') + '<span class="sr"> ' + esc(x.title) + '</span></a></li>'; }
  function opinions(some) { return '<ul class="g-list">' + some.map(opinion).join('') + '</ul>'; }
  /* Un article ou un sujet choisi, avant de le proposer */
  function picked(d) { return d.topic ? '<div class="cover">' + thumb(d, true) + '<div><h2 dir="auto">' + esc(d.title) + '</h2><p dir="auto">' + esc(d.desc) + '</p></div></div>' : '<div class="first"><small>' + esc(d.source) + '</small><h2 dir="auto">' + esc(d.title) + '</h2></div>'; }
  /* La largeur des barres : la page refuse les styles écrits dans le texte (Content-Security-Policy). */
  function widths() { main.querySelectorAll('[data-w]').forEach(function (el) { el.style.setProperty('--w', el.getAttribute('data-w')); }); }
  function linkBox(url) { return '<input class="link" readonly value="' + esc(url) + '" aria-label="' + t('copy') + '"><div class="go">' + (navigator.share ? '<button type="button" class="btn" data-act="share" data-v="' + esc(url) + '">' + t('share') + '</button>' : '') + '<button type="button" class="btn' + (navigator.share ? ' quiet' : '') + '" data-act="copy" data-v="' + esc(url) + '">' + t('copy') + '</button></div>'; }
  function inviteUrl(secret) { return location.origin + location.pathname + '#i=' + secret; }

  /* ------------------------------------------------------------ écrans */
  function nameForm(d) {          /* d : l'article ou le sujet par lequel le groupe commence, s'il y en a un */
    return '<form data-form="create" data-url="' + esc(d.url || '') + '" data-topic="' + esc(d.topic || '') + '"><label class="field">' + t('name') + '<input name="name" required maxlength="60" autocomplete="off" placeholder="' + t('name_ex') + '" value="' + esc(d.name || '') + '"></label><p class="err" role="alert"></p>' + tip('new', t('new_s'), t('manage'), t('new_note')) +
      '<div class="go"><button class="btn">' + t('create') + '</button></div></form>';
  }
  function creating(d) { NOW = null; show('<h1>' + t('new_t') + '</h1>' + (d.title ? picked(d) : '') + nameForm(d)); }
  function made(g, secret) {
    var some = g.url || g.topic;
    NOW = { id: g.id, name: g.name, member: true };
    show('<h1 dir="auto">' + t('made', esc(g.name)) + '</h1>' + (some ? '' : '<p class="mut">' + t('made_0') + '</p>' + starts()) + '<p class="mut' + (some ? '' : ' g-then') + '">' + t('made_t') + '</p><div class="panel"><p class="small">' + t('warn') + ' ' + t('invite_t') + '</p>' + linkBox(inviteUrl(secret)) + '</div><div class="go"><button type="button" class="btn quiet" data-act="see">' + t('see') + '</button></div>');
  }
  function starts(only) { return '<div class="g-start">' + (only === 'topic' ? '' : '<button type="button" class="btn quiet" data-act="add-article">' + t('add') + '</button>') + (only === 'article' ? '' : '<button type="button" class="btn quiet" data-act="add-topic">' + t('w_top') + '</button>') + '</div>'; }
  function home() {
    NOW = null;
    show('<h1>' + t('mine') + '</h1><p class="mut">' + t('mine_t') + '</p>' +
      (!WHO ? '<div class="panel"><p>' + t('shut') + '</p><div class="row"><button type="button" class="btn" data-act="open">' + t('open') + '</button></div></div>' :
        (MINE.length ? '<ul class="opts">' + MINE.map(function (x) { return '<li><a href="#g=' + x.id + '"><span dir="auto">' + esc(x.name) + '</span><i aria-hidden="true">›</i></a></li>'; }).join('') + '</ul>' : '<p class="empty">' + t('mine_0') + '</p>') +
        '<h2 class="sec">' + t('new_t') + '</h2>' + nameForm({})));
  }
  function reader(d) {          /* une invitation ouverte : lire d'abord. Rien n'est enregistré, et aucun résultat n'est montré avant d'entrer. */
    NOW = { id: d.id, name: d.name, member: false };
    show('<p class="over">' + t('inv_t') + '</p><h1 dir="auto">' + esc(d.name) + '</h1>' +
      (d.topic ? '<div class="first">' + picked({ topic: d.topic.id, title: d.topic.title, desc: d.topic.desc, image: d.topic.image }) + '<p>' + t('say') + '</p><div class="row"><button type="button" class="btn" data-act="join" data-v="' + d.topic.id + '">' + t('give') + '</button></div></div>' :
        d.first ? '<div class="first">' + shot(d.first) + '<small>' + esc(d.first.source) + '</small><h2 dir="auto">' + esc(d.first.title) + '</h2><div class="row"><a class="btn" href="' + esc(d.first.url) + '" target="_blank" rel="noopener noreferrer nofollow">' + t('read_at', esc(d.first.source)) + ' ' + OUT + '</a>' + arrows(d.first) + briefButton(d.first) + '</div><div class="n-brief" data-brief="' + d.first.id + '"></div></div>' : '<p class="empty">' + t(d.empty ? 'first_none' : 'first_gone') + '</p>') +
      '<div class="go">' + (d.topic ? '' : '<button type="button" class="btn" data-act="join">' + t('join') + '</button>') + (d.items || d.empty ? '' : '<button type="button" class="btn quiet" data-act="une">' + t('group_une') + '</button>') + '</div><p class="mut small panel">' + t('warn') + '</p>' + (d.items ? une(d.items) + '<button type="button" class="lnk" data-act="why">' + t('why') + '</button>' : '') +
      '<p><button type="button" class="lnk" data-act="wipe">' + t('wipe') + '</button></p>');
  }
  /* Un groupe. view : « une » ou « avis » ouvre la liste entière d'une rubrique ; sinon, un aperçu des deux, la plus garnie d'abord si l'autre est vide. */
  function board(d, view) {
    var items = d.items, tops = d.topics, top = items[0], chosen = top && top.rank, n = 3, un, av;
    NOW = { id: d.id, name: d.name, member: true, manage: d.manage, first: d.first, invites: d.invites, items: items, topics: tops, view: view };
    try { localStorage.setItem(LAST, d.id); } catch (err) {}
    function part(title, tip, all, to) { return '<div class="g-h"><h2>' + t(title) + '</h2><button type="button" class="info" data-act="' + tip + '" aria-label="' + t('why') + '" title="' + t('why') + '">i</button>' + (all ? '<a href="#g=' + d.id + '&v=' + to + '">' + t('g_all') + ' ›</a>' : '') + '</div>'; }
    if (view) {
      show(up('#g=' + d.id, d.name) + (view === 'une' ? '<h1>' + t('g_une') + '</h1><div class="fh-n"><p>' + t(items.some(function (x) { return x.rank; }) ? 'une_t' : 'recent') + '</p><button type="button" class="info" data-act="why" aria-label="' + t('why') + '" title="' + t('why') + '">i</button></div>' + une(items, true) :
        '<h1>' + t('g_avis') + '</h1><div class="fh-n"><p>' + t(SORT === 'n' ? 'by_n' : 'by_date') + '</p>' + (tops.length > 3 ? '<button type="button" class="lnk g-sort" data-act="sort">' + t(SORT === 'n' ? 'by_date' : 'by_n') + '</button>' : '') + '</div>' + (tops.length ? opinions(SORT === 'n' ? tops.slice().sort(function (a, b) { return (b.n || 0) - (a.n || 0); }) : tops) : '<p class="empty">' + t('g_none_t') + '</p>' + starts('topic').replace('btn quiet', 'btn'))));
      if (MARK) { var spot = main.querySelector('[data-id="' + MARK + '"]'); MARK = ''; if (spot) { spot = spot.closest('.ncard'); spot.classList.add('mark'); spot.scrollIntoView({ block: 'center' }); } }
      return;
    }
    un = '<section>' + part(chosen || !top ? 'g_une' : 'g_new', 'why', items.length > 1, 'une') + (top ? '<ol class="nlist">' + card(top) + '</ol>' : '<p class="mut">' + t('g_none_a') + '</p>' + starts('article')) + '</section>';
    av = '<section>' + part('g_avis', 'why-avis', tops.length > n, 'avis') + (tops.length ? opinions(tops.slice(0, n)) : '<p class="mut">' + t('g_none_t') + '</p>' + starts('topic')) + '</section>';
    MARK = '';
    show('<p class="over">' + t('g_mine') + '</p><div class="fh g-top"><h1 class="fh-t"><button type="button" data-act="groups" aria-haspopup="dialog" title="' + t('mine') + '"><span dir="auto">' + esc(d.name) + '</span>' + CHEV + '</button></h1>' + (d.manage ? '<button type="button" class="ib" data-act="inv" aria-label="' + t('invite_l') + '" title="' + t('invite_l') + '">' + ico('invite') + '</button>' : '') + '</div>' +
      (d.manage && !d.first && (top || tops.length) ? '<p class="mut small panel">' + t('first_0') + '</p>' : '') +
      (!top && !tops.length ? '<div class="empty g-0"><p>' + t('g_say') + '</p>' + starts() + '</div>' : !top ? av + un : un + av));
  }
  function up(to, name) { return '<a class="g-back" href="' + to + '">' + ico('back') + '<span dir="auto">' + esc(name) + '</span></a>'; }
  /* Un sujet dans le groupe. Les cinq choix sont toujours vierges. Si la personne a noté ce sujet ailleurs, rien ici ne le dit : l'écran est le même que
     pour quelqu'un qui ne l'a jamais noté. */
  function sheet(d, sent) {
    var n = d.n, mid = d.half ? -1 : VAL.indexOf(d.median);
    NOW = { id: NOW && NOW.id, name: d.group, member: true, manage: d.manage, topic: d };
    show('<div class="g-bar">' + up('#g=' + NOW.id, d.group) + '<span><button type="button" class="ib" data-act="send" aria-label="' + t('send') + '" title="' + t('send') + '">' + ico('share') + '</button><button type="button" class="ib" data-act="topic" aria-haspopup="dialog" aria-label="⋯ ' + esc(d.title) + '">' + ico('dots') + '</button></span></div>' +
      '<div class="cover">' + thumb(d, true) + '<div><h1 dir="auto">' + esc(d.title) + '</h1><p dir="auto">' + esc(d.desc) + '</p><p class="g-src"><a href="' + esc(d.url) + '" target="_blank" rel="noopener noreferrer">Wikipédia ' + OUT + '</a></p></div></div>' +
      '<section class="card">' + (sent ? '<p class="g-sent" id="sent" role="status" tabindex="-1"><b>✓ ' + t('sent') + '.</b> ' + (d.open && d.later ? t('sent_s') : '') + '</p>' : '') + '<h2>' + t('ask') + '</h2>' + rate5() +
      (d.others.length ? '<fieldset class="g-too"><legend>' + t('too') + '</legend>' + d.others.map(function (x) { return '<label><input type="checkbox" value="' + x.id + '"><span dir="auto">' + esc(x.name) + '</span></label>'; }).join('') + '</fieldset>' : '') + tip('scope', t('scope'), t('scope_h'), t('scope_t')) + '</section>' +
      '<section class="card g-res"><div class="g-h"><h2>' + t('res') + '</h2><button type="button" class="info" data-act="why-avis" aria-label="' + t('res') + '" title="' + t('res') + '">i</button>' + (d.open ? '<span>' + t('n_avis', n) + '</span>' : '') + '</div>' +
      (d.open ? '<p class="res-v" data-lv="' + lvOf(d) + '">' + wordOf(d) + '</p><ul class="poll">' + [4, 3, 2, 1, 0].map(function (i) { return '<li data-lv="' + i + '"' + (i === mid ? ' class="mid"' : '') + '><span>' + t('lv' + i) + '</span><i data-w="' + d.dist[i] / n + '"></i><b>' + Math.round(100 * d.dist[i] / n) + (LANG === 'en' ? '%' : '\u00a0%') + '</b><small>' + d.dist[i] + '</small></li>'; }).join('') + '</ul>' : '<p class="mut">' + t('few_2') + '.</p><div class="row"><button type="button" class="btn quiet" data-act="send">' + t('send') + '</button></div>') +
      '</section><div class="fh-end">' + (d.compare ? '<button type="button" data-act="compare">' + t('cmp') + '</button>' : '') + '<a href="app.html#topic/' + d.id + '">' + t('on_op') + '</a></div>');
    widths();
    if (sent) $('sent').focus({ preventScroll: true });          /* le bouton touché ne garde pas la main : il dirait la note */
  }
  function closed(to) {
    NOW = null;
    show('<h1>' + t('closed') + '</h1><p class="mut">' + t(WHO ? 'closed_in' : 'closed_t') + '</p><div class="go">' + (WHO ? '' : '<button type="button" class="btn" data-act="open" data-v="' + esc(to) + '">' + t('open') + '</button>') + '<a class="btn quiet" href="#">' + t('mine') + '</a></div>');
  }
  function choose() {          /* « Proposer à un groupe », depuis Opidia ou depuis un autre groupe */
    var topic = tab('topic'), url = tab('article'), mine = ++turn;
    if (!WHO) { ask({ act: 'go', to: '#proposer' }); return; }
    NOW = null;
    call('POST', 'groupes/apercu', topic ? { topic: topic } : { url: url }).then(function (d) {
      if (mine !== turn) return;
      PICK = topic ? { topic: d.id, title: d.title, desc: d.desc, image: d.image } : d;
      show('<h1>' + t('to_t') + '</h1>' + picked(PICK) +
        (MINE.length ? '<form data-form="to"><ul class="opts g-pick">' + MINE.map(function (x) { return '<li><label><span dir="auto">' + esc(x.name) + '</span><input type="checkbox" name="to" value="' + x.id + '"' + (MINE.length === 1 ? ' checked' : '') + '></label></li>'; }).join('') + '</ul><p class="mut small">' + t(topic ? 'top_s' : 'dest_s') + '</p><p class="err" role="alert"></p><div class="go"><button class="btn"></button></div></form>' : '<p class="empty">' + t('to_0') + '</p>') +
        '<div class="go"><button type="button" class="btn quiet" data-act="to-new">' + t('to_new') + '</button></div>');
      if (MINE.length) ticked();
    }, function (err) { if (mine === turn) { home(); oops(err); } });
  }
  function ticked() {          /* le bouton dit à combien de groupes on propose */
    var f = main.querySelector('[data-form="to"]'), n = f.querySelectorAll(':checked').length, b = f.querySelector('.btn');
    b.disabled = !n; b.textContent = n > 1 ? t('to_n', n) : t('to_1');
  }
  /* Une page Wikipédia, cherchée depuis le navigateur comme dans l'application (app.js, askWikipedia) : les noms qui commencent par ce texte, puis les
     pages qui y répondent. Rien sur le groupe ne part avec. */
  function search(q) {
    function ask(how) {
      return fetch('https://' + LANG + '.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&origin=*&redirects=1' + how + encodeURIComponent(q) + '&prop=pageimages%7Cdescription%7Cpageprops&ppprop=wikibase_item%7Cdisambiguation&piprop=thumbnail&pilicense=free&pithumbsize=120', { credentials: 'omit', referrerPolicy: 'no-referrer' })
        .then(function (r) { if (!r.ok) throw r.status; return r.json(); }).then(function (d) {
          return (d.query && d.query.pages || []).filter(function (p) { return p.pageprops && p.pageprops.wikibase_item && !('disambiguation' in p.pageprops); }).sort(function (a, b) { return a.index - b.index; })
            .map(function (p) { return { page: p.title, title: p.title, desc: p.description || '', image: p.thumbnail && p.thumbnail.source || '' }; });
        }).catch(function () { return null; });
    }
    function bare(x) { return x.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
    return Promise.all([ask('&generator=prefixsearch&gpsnamespace=0&gpslimit=8&gpssearch='), ask('&generator=search&gsrnamespace=0&gsrlimit=8&gsrsearch=')]).then(function (both) {
      var seen = {}, names = both[0] || [], near = names.filter(function (x) { return bare(x.title).indexOf(bare(q)) === 0; });
      if (!both[0] && !both[1]) return null;
      return near.concat(both[1] || [], names).filter(function (x) { return !seen[x.title] && (seen[x.title] = 1); }).slice(0, 7);
    });
  }
  var findTimer, findTurn = 0;
  function finding(q) {
    var mine = ++findTurn, box = $('found');
    clearTimeout(findTimer); q = q.trim();
    if (q.length < 2) { box.innerHTML = ''; return; }
    if (!box.firstChild) box.innerHTML = '<p class="mut small">' + t('finding') + '</p>';
    findTimer = setTimeout(function () {
      search(q).then(function (list) {
        if (mine !== findTurn || !$('found')) return;
        FOUND = list || [];
        $('found').innerHTML = FOUND.length ? '<ul class="g-list">' + FOUND.map(function (x, i) { return '<li><button type="button" class="g-to" data-act="found" data-v="' + i + '">' + thumb(x) + '<span><b dir="auto">' + esc(x.title) + '</b><small dir="auto">' + esc(x.desc) + '</small></span></button></li>'; }).join('') + '</ul>' : '<p class="mut small">' + t(list ? 'find_0' : 'find_x') + '</p>';
      });
    }, 350);
  }
  function fail(err, again) { NOW = null; show('<p class="empty">' + message(err) + '</p><div class="row"><button type="button" class="btn quiet" data-act="retry">' + t('retry') + '</button></div>'); ACTS.retry = again; }

  /* Une adresse, un écran. « #g=… » montre le groupe si la personne en est membre ; sinon, l'invitation ouverte dans cet onglet ; sinon, rien. */
  function route() {
    var h = {}, mine = ++turn, invitation = tab('invitation'), here = location.hash;
    here.slice(1).split('&').forEach(function (part) { var i = part.indexOf('='); if (i > 0) h[part.slice(0, i)] = decodeURIComponent(part.slice(i + 1)); });
    shut();
    if (h.i) { history.replaceState(null, '', '#'); openInvitation(h.i, false, false, h.s); return; }          /* le secret quitte l'adresse avant la première demande */
    if (h.u || h.p) { tab('article', h.u || null); tab('topic', h.p || null); history.replaceState(null, '', '#proposer'); choose(); return; }
    if (here === '#proposer') { choose(); return; }
    if (here === '#une') {          /* l'onglet « Groupes » : le dernier groupe ouvert sur cet appareil, ou le seul ; sinon, la liste */
      history.replaceState(null, '', last() ? '#g=' + last() : '#');
      if (last()) { route(); return; }
    }
    if (!/^[0-9a-f]{24}$/.test(h.g || '')) { home(); return; }
    if (!WHO) { if (invitation && invitation.group === h.g) openInvitation(invitation.secret, false, false, h.s || invitation.topic); else closed(here); return; }
    call('GET', 'groupes/' + h.g + (h.s ? '/sujets/' + h.s : '')).then(function (d) {
      if (mine !== turn) return;
      if (h.s) { NOW = { id: h.g }; sheet(d); return; }
      board(d, h.v === 'une' || h.v === 'avis' ? h.v : '');
      if (h.t) { history.replaceState(null, '', '#g=' + h.g); NOW.code = h.t; popup('<h2 id="pop-t">' + t('take_t', esc(d.name)) + '</h2><p>' + t('take_p') + '</p><div class="go"><button type="button" class="btn" data-act="take">' + t('take') + '</button><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div>'); }
    }, function (err) {
      if (mine !== turn) return;
      if (err.error === 'gone_topic' || err.error === 'closed') { toast(message(err)); go('#g=' + h.g); }
      else if (err.error !== 'no_access') fail(err, route);
      else if (invitation && invitation.group === h.g) openInvitation(invitation.secret, false, true, h.s || invitation.topic);
      else closed(here);
    });
  }
  function openInvitation(secret, all, outside, topic) {          /* outside : on sait déjà que la personne n'est pas membre ; topic : le sujet que le lien désigne */
    var mine = ++turn;
    main.innerHTML = '<p class="empty">' + t('wait') + '</p>';
    call('POST', 'groupes/ouvrir', { invite: secret, all: !!all, topic: topic }).then(function (d) {
      if (mine !== turn) return;
      tab('invitation', { secret: secret, group: d.id, topic: topic });
      history.replaceState(null, '', '#g=' + d.id + (topic && d.topic ? '&s=' + topic : ''));
      if (WHO && MINE.some(function (x) { return x.id === d.id; }) && !outside && !all) route(); else reader(d);
    }, function (err) { if (mine === turn) { if (err.error === 'invite') { tab('invitation', null); home(); $('main').insertAdjacentHTML('afterbegin', '<p class="panel" role="alert">' + message(err) + '</p>'); } else fail(err, function () { openInvitation(secret, all); }); } });
  }
  /* Le nom du groupe ouvre la liste des groupes : passer à une autre, ou en créer une */
  function groups() {
    popup('<h2 id="pop-t">' + t('mine') + '</h2><ul class="opts">' + MINE.map(function (x) { return '<li><button type="button" data-act="to-group" data-v="' + x.id + '"' + (x.id === NOW.id ? ' aria-current="true"' : '') + '><span dir="auto">' + esc(x.name) + '</span><i aria-hidden="true">' + (x.id === NOW.id ? '✓' : '›') + '</i></button></li>'; }).join('') +
      '<li><button type="button" data-act="home"><span>+ ' + t('new_c') + '</span><i aria-hidden="true">›</i></button></li><li class="g-set"><button type="button" data-act="group"><span>' + t('g_set') + '<small>' + t('g_set_t') + '</small></span><i aria-hidden="true">›</i></button></li></ul><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>');
  }
  function refresh() { var view = NOW.view; return group('GET').then(function (d) { board(d, view); }, oops); }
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
    close: shut, home: function () { shut(); go('#'); }, groups: groups, 'to-group': function (v) { shut(); go('#g=' + v); }, see: function () { go('#g=' + NOW.id); },
    sort: function () { SORT = SORT === 'n' ? 'date' : 'n'; refresh(); },
    'why-avis': function () { note(t('res'), '<p><b>' + t('res_s') + '.</b> ' + t('res_t') + '</p><p>' + t('res_w') + '</p>'); },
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
      call('POST', 'groupes/bref/' + v).then(function (d) {
        if (!box.isConnected) return;
        box.innerHTML = '<section class="tldr-box" tabindex="-1"><h3>' + ico('spark') + t('brief') + '</h3>' + (d.text ? '<p dir="auto">' + esc(d.text) + '</p>' + tip('brief-' + v, t('ai_s'), t('brief'), t('brief_by', esc(d.source))) : '<p>' + t('brief_none', esc(d.source)) + '</p>') + '</section>';
        if (!box.hidden) { box.firstChild.focus({ preventScroll: true }); box.scrollIntoView({ block: 'nearest' }); }
      }, function (err) { box.innerHTML = ''; box.hidden = false; el.setAttribute('aria-expanded', 'false'); oops(err); });
    },
    data: function (v) { popup('<h2 id="pop-t">' + t('data') + '</h2>' + [1, 7, 2, 3, 4, 5, 6].map(function (n) { return '<p>' + t('data_' + n) + '</p>'; }).join('') + '<div class="go"><button type="button" class="btn" data-act="' + (v ? 'rejoin' : 'close') + '">' + t('close') + '</button></div>'); },
    rejoin: function () { joining(NOW.want); },
    join: function (v) { joining(v ? { topic: v } : {}); },
    'join-yes': function () { var w = NOW.want; shut(); signed({ act: 'join', id: NOW.id, article: w.article, value: w.value, topic: w.topic }); },
    une: function () { openInvitation((tab('invitation') || {}).secret, true); },
    wipe: function () { wipe(); go('#'); toast(t('wiped')); },
    push: function (v, el) {
      var box = el.closest('.push'), id = box.getAttribute('data-id'), was = +box.getAttribute('data-on'), next = was === +v ? 0 : +v;
      if (!NOW.member) { joining({ article: id, value: +v }); return; }
      function draw(value) { box.setAttribute('data-on', value); box.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', +b.getAttribute('data-v') === value); }); }
      draw(next);
      group('PUT', '/articles/' + id, { value: next }).then(function (d) { var x = find(id); if (x) x.my = d.my; toast(t(!d.my ? 'off_1' : d.my > 0 ? 'on_1' : 'on_2') + ' · ' + NOW.name); }, function (err) { draw(was); oops(err); });
    },
    add: function () {
      function line(act, name) { return '<li><button type="button" data-act="' + act + '"><span>' + t(name) + '<small>' + t(name + '_t') + '</small></span><i aria-hidden="true">›</i></button></li>'; }
      popup('<h2 id="pop-t">' + t('what') + '</h2><p>' + t('dest', '<b dir="auto">' + esc(NOW.name) + '</b>') + '</p><ul class="opts">' + line('add-article', 'w_art') + line('add-topic', 'w_top') + '</ul><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div>');
    },
    'add-article': function () { popup('<h2 id="pop-t">' + t('add') + '</h2><p>' + t('dest', '<b dir="auto">' + esc(NOW.name) + '</b>') + '</p><p class="mut small">' + t('dest_s') + '</p><form data-form="add"><label class="field">' + t('add_url') + '<input name="url" type="text" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="https://" required></label><p class="err" role="alert"></p><div class="go"><button class="btn">' + t('add_go') + '</button><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div></form>'); $('pop').querySelector('input').focus(); },
    'add-topic': function () { popup('<div class="g-find"><h2 id="pop-t">' + t('w_top') + '</h2><p>' + t('dest', '<b dir="auto">' + esc(NOW.name) + '</b>') + '</p><input type="search" id="q" autocomplete="off" enterkeyhint="search" maxlength="80" placeholder="' + t('find_s') + '" aria-label="' + t('find') + '"><div id="found" aria-live="polite"></div><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('cancel') + '</button></div></div>'); $('q').focus(); },
    found: function (v, el) {          /* toucher une page ne publie rien : elle part avec « Proposer » */
      var x = FOUND[v];
      el.disabled = true;
      call('POST', 'topics', { lang: LANG, title: x.page }).then(function (d) {
        PICK = { topic: d.id, title: d.title, desc: d.desc, image: d.image };
        if (d.closed) { el.disabled = false; toast(t('e_closed')); return; }
        popup('<h2 id="pop-t">' + t('w_top') + '</h2>' + picked(PICK) + '<p>' + t('dest', '<b dir="auto">' + esc(NOW.name) + '</b>') + '</p><p class="mut small">' + t('top_s') + '</p><div class="go"><button type="button" class="btn" data-act="propose">' + t('add_go') + '</button><button type="button" class="btn quiet" data-act="add-topic">' + t('other_top') + '</button></div>');
      }, function (err) { el.disabled = false; oops(err); });
    },
    propose: function (v, el) { var id = NOW.id, topic = PICK.topic; el.disabled = true; call('POST', 'groupes/' + id + '/sujets', { topic: topic }).then(function (d) { shut(); go('#g=' + id + '&s=' + topic); toast(t(d.new ? 'added' : 'already')); }, function (err) { el.disabled = false; oops(err); }); },
    rate: function (v, el) {
      var all = main.querySelectorAll('.rate5 button'), also = [].map.call(main.querySelectorAll('.g-too :checked'), function (x) { return x.value; }), id = NOW.id, topic = NOW.topic.id;
      el.blur(); all.forEach(function (b) { b.disabled = true; });
      call('PUT', 'groupes/' + id + '/sujets/' + topic + '/avis', { value: +v, also: also }).then(function (d) { if (NOW && NOW.topic && NOW.topic.id === topic && NOW.id === id) sheet(d, true); }, function (err) { all.forEach(function (b) { b.disabled = false; }); oops(err); });
    },
    topic: function () {
      var d = NOW.topic;
      function line(act, name, more) { return '<li><button type="button" data-act="' + act + '"><span>' + t(name) + (more ? '<small>' + t(more) + '</small>' : '') + '</span></button></li>'; }
      popup('<h2 id="pop-t" dir="auto">' + esc(d.title) + '</h2><ul class="opts">' + line('topic-to', 'other', 'other_t') + (d.manage ? line('topic-first', 'first', 'first_t') : '') + (d.done ? line('topic-out', 'out', 'out_t') : '') + (d.own ? line('topic-undo', 'undo') : '') + '</ul><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>');
    },
    'topic-to': function () { tab('topic', NOW.topic.id); tab('article', null); go('#proposer'); },
    'topic-first': function () { shut(); group('PUT', '/accueil', { topic: NOW.topic.id }).then(function () { toast(t('first_ok')); }, oops); },
    'topic-out': function () { shut(); group('DELETE', '/sujets/' + NOW.topic.id + '/avis').then(function (d) { sheet(d); toast(t('outed')); }, oops); },
    'topic-undo': function () { var id = NOW.id; shut(); group('DELETE', '/sujets/' + NOW.topic.id).then(function (d) { toast(t(d.removed ? 'undone' : 'undone_t')); if (d.removed) go('#g=' + id); else route(); }, oops); },
    send: function () {          /* qui gère le groupe envoie une invitation qui ouvre ce sujet ; les autres, l'adresse du sujet, qui ne sert qu'aux membres */
      var to = '&s=' + NOW.topic.id;
      function box(url, text) { popup('<h2 id="pop-t">' + t('send') + '</h2><p class="small">' + text + '</p>' + linkBox(url) + '<div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>'); }
      if (NOW.manage) group('POST', '/invitation', {}).then(function (d) { box(inviteUrl(d.invite) + to, t('warn') + ' ' + t('invite_t')); }, oops);
      else box(location.origin + location.pathname + '#g=' + NOW.id + to, t('send_in'));
    },
    compare: function () {
      call('GET', 'groupes/comparer/' + NOW.topic.id).then(function (d) {
        function line(name, x, cls) { return '<li' + (cls ? ' class="' + cls + '"' : '') + '><span dir="auto">' + esc(name) + '</span>' + (x.open ? '<i class="vd" data-lv="' + lvOf(x) + '">' + wordOf(x) + '</i><small>' + t('n_avis', x.n) + '</small>' : '<small class="g-few">' + t(cls ? 'few' : 'few_2') + '</small>') + '</li>'; }
        note(t('cmp'), '<p class="g-what" dir="auto">' + esc(d.title) + '</p><ul class="g-cmp">' + d.items.map(function (x) { return line(x.name, x); }).join('') + line(t('cmp_all'), d.all, 'g-whole') + '</ul><p class="mut small">' + t('cmp_t') + '</p>');
      }, oops);
    },
    'to-new': function () { creating(PICK); },
    article: function (v) {
      var x = find(v);
      popup('<h2 id="pop-t" dir="auto">' + esc(x.title) + '</h2>' + (x.own ? '<p class="mut small">' + t('own_push') + '</p>' : '') + '<ul class="opts"><li><button type="button" data-act="add-topic"><span>' + t('linked') + '<small>' + t('linked_t') + '</small></span><i aria-hidden="true">›</i></button></li><li><button type="button" data-act="elsewhere" data-v="' + v + '"><span>' + t('other') + '<small>' + t('other_t') + '</small></span><i aria-hidden="true">›</i></button></li>' +
        (NOW.manage && NOW.first !== v ? '<li><button type="button" data-act="first" data-v="' + v + '"><span>' + t('first') + '<small>' + t('first_t') + '</small></span></button></li>' : '') +
        (x.own ? '<li><button type="button" data-act="undo" data-v="' + v + '"><span>' + t('undo') + '</span></button></li>' : '') +
        '<li><button type="button" data-act="report" data-v="' + v + '"><span>' + t('report') + '<small>' + t('report_t') + '</small></span></button></li></ul><div class="go"><button type="button" class="btn quiet" data-act="close">' + t('close') + '</button></div>');
    },
    elsewhere: function (v) { tab('article', find(v).url); tab('topic', null); go('#proposer'); },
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
        var n = d.kept.length, points = d.last ? [t('l_last')] : [t('l_react')].concat(d.notes ? (d.notes > 1 ? t('l_note_n', d.notes) : t('l_note_1')) : [], d.removed ? (d.removed > 1 ? t('l_gone_n', d.removed) : t('l_gone_1')) : [],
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
    return call('POST', 'groupes/' + id + '/articles', { url: url }).then(function (d) { MARK = d.id; shut(); go('#g=' + id + '&v=une'); toast(t(d.new ? 'added' : 'already')); }, function (err) { oops(err); throw err; });
  }
  var FORMS = {
    add: function (f) { return send(NOW.id, f.url.value); },
    to: function (f) {          /* chaque groupe à part : ce qui a marché reste fait, et on ne recommence que le reste */
      var boxes = [].slice.call(f.querySelectorAll(':checked')), what = PICK, failed = [], why;
      return Promise.all(boxes.map(function (b) {
        return call('POST', 'groupes/' + b.value + (what.topic ? '/sujets' : '/articles'), what.topic ? { topic: what.topic } : { url: what.url }).then(function (d) { b.checked = false; if (!what.topic) MARK = d.id; }, function (err) { why = err; failed.push(b.closest('label').textContent); });
      })).then(function () {
        if (failed.length) { ticked(); if (boxes.length === 1) throw why; f.querySelector('.err').textContent = t('to_x', failed.join(', ')); return; }
        tab('article', null); tab('topic', null);
        go('#g=' + boxes[0].value + (what.topic ? '&s=' + what.topic : '&v=une')); toast(boxes.length > 1 ? t('to_ok', boxes.length) : t('added'));
      });
    },
    create: function (f) { if (!f.name.value.trim()) return Promise.reject({ error: 'name' }); signed({ act: 'create', id: newId(), name: f.name.value.trim(), url: f.getAttribute('data-url'), topic: f.getAttribute('data-topic') }); return Promise.resolve(); }
  };

  document.addEventListener('click', function (e) {
    var el = e.target.closest('[data-act]');
    if (e.target === $('pop')) { shut(); return; }
    if (!el) return;
    if (el.tagName === 'A') e.preventDefault();
    ACTS[el.getAttribute('data-act')](el.getAttribute('data-v'), el);
  });
  document.addEventListener('input', function (e) { if (e.target.id === 'q') finding(e.target.value); });
  document.addEventListener('change', function (e) { if (e.target.name === 'to') ticked(); });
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
