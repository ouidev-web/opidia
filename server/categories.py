"""Catégories d'Opidia, et règles pour y ranger une page Wikipedia.

Point de départ : la classification de 2021 — deux familles, « Activités » et
« Célébrités », la seconde dédoublée pour les personnes décédées, rangées
d'après la nature de la page dans Wikidata (P31) et, pour une personne, son
occupation (P106). On garde ces listes et ce principe, avec deux ajouts :

- une troisième famille, « Société et idées », parce qu'en 2026 on note
  aussi d'autres pages que les loisirs et les célébrités ;
- on ne s'arrête plus à la nature exacte de la page : on remonte l'arbre des
  classes de Wikidata (« commune française » → « commune » → « lieu »).

Ce fichier ne fait aucune requête : il reçoit ce que Wikidata a répondu et
rend une catégorie. Changer une règle ? Augmenter VERSION : tous les sujets
seront reclassés au prochain lancement, sans rien redemander à Wikidata.
"""
from __future__ import annotations

import re

VERSION = 3          # 2 : les jeux ont leur catégorie, à part des applis et des sites ; 3 : les pages fermées (23 décembre 2026)

# Nombre de niveaux remontés dans l'arbre des classes de Wikidata. Plus haut,
# les classes deviennent si générales (« entité », « objet ») qu'elles trompent.
MAX_DEPTH = 3

HUMAN = "Q5"

FAMILIES = (
    {"id": "culture", "label": "Loisirs et culture"},
    {"id": "people", "label": "Personnalités"},
    {"id": "people_past", "label": "Personnalités historiques"},
    {"id": "society", "label": "Société et idées"},
)

# (identifiant, famille, libellé). L'ordre est celui de l'affichage.
_CATEGORIES = (
    # --- 2021 : « Activities »
    ("apps-games", "culture", "Applis et sites"),
    ("games", "culture", "Jeux"),                 # 2026 : sortis de « Applis et jeux »
    ("books", "culture", "Livres"),
    ("movies", "culture", "Films"),
    ("music", "culture", "Musique"),
    ("tv-shows", "culture", "Séries et émissions"),
    ("travels", "culture", "Voyages et lieux"),
    # ajoutées en 2026
    ("arts", "culture", "Arts et spectacles"),
    ("sport", "culture", "Sport"),
    ("food", "culture", "Cuisine et boissons"),
    ("culture-other", "culture", "Autres loisirs"),
    # --- 2021 : « Celebrities » (et « Historical celebrities » si décédée)
    ("p-art", "people", "Art et culture"),
    ("p-business", "people", "Business"),
    ("p-fashion", "people", "Mode"),
    ("p-media", "people", "Médias"),
    ("p-music", "people", "Musique"),
    ("p-politics", "people", "Politique et société"),
    ("p-science", "people", "Sciences"),
    ("p-spiritual", "people", "Spiritualité"),
    ("p-sport", "people", "Sport"),
    ("p-other", "people", "Autres personnalités"),
    # --- ajoutée en 2026
    ("politics", "society", "Politique"),
    ("economy", "society", "Économie et entreprises"),
    ("science", "society", "Sciences et technologies"),
    ("health", "society", "Santé"),
    ("nature", "society", "Nature et environnement"),
    ("media", "society", "Médias"),
    ("history", "society", "Histoire"),
    ("ideas", "society", "Idées et société"),
    ("other", "society", "Autres sujets"),
)

CATEGORIES = tuple({"id": c, "family": f, "label": l} for c, f, l in _CATEGORIES)
_BY_ID = {c["id"]: c for c in CATEGORIES}
_FAMILY_BY_ID = {f["id"]: f for f in FAMILIES}
FALLBACK = "other"


# ------------------------------------------------------- lecture / affichage

def family(family_id):
    return _FAMILY_BY_ID.get(family_id)


def is_historical_family(family_id) -> bool:
    return family_id == "people_past"


def describe(category_id, historical: bool = False):
    """Ce que l'interface affiche pour une catégorie (ou None si pas classé)."""
    category = _BY_ID.get(category_id)
    if category is None:
        return None
    family_id = category["family"]
    if family_id == "people" and historical:
        family_id = "people_past"
    return {
        "id": category["id"],
        "label": category["label"],
        "family": family_id,
        "family_label": _FAMILY_BY_ID[family_id]["label"],
    }


def category_ids(family_id, category_id=None) -> list:
    """Catégories d'une famille (ou la seule demandée, si elle en fait partie)."""
    base = "people" if family_id == "people_past" else family_id
    ids = [c["id"] for c in CATEGORIES if c["family"] == base]
    if family_id not in _FAMILY_BY_ID:
        return []
    if category_id is None:
        return ids
    return [category_id] if category_id in ids else []


def tree(counts=None) -> list:
    """Familles et catégories, avec le nombre de sujets classés dans chacune."""
    counts = counts or {}
    out = []
    for fam in FAMILIES:
        historical = is_historical_family(fam["id"])
        items = []
        for category_id in category_ids(fam["id"]):
            items.append({
                "id": category_id,
                "label": _BY_ID[category_id]["label"],
                "count": counts.get((category_id, historical), 0),
            })
        out.append({"id": fam["id"], "label": fam["label"],
                    "count": sum(i["count"] for i in items), "categories": items})
    return out


# ------------------------------------------------- règles : sujets non humains
#
# Chaque ligne : (rang, catégorie, profondeur maximale, classes Wikidata).
# - rang 1 : classes précises (un film, une maladie, un parti…) ;
# - rang 2 : entités (une entreprise, un lieu, un logiciel, un appareil…) ;
# - rang 3 : notions (une technologie, une idéologie, un mode de vie…) ;
# - rang 4 : classes très générales, en dernier recours.
# Le rang le plus petit l'emporte ; à rang égal, la classe la plus proche du
# sujet dans l'arbre ; à distance égale, la première ligne de la liste.
# La profondeur maximale évite les rapprochements trompeurs de Wikidata
# (un logiciel y est, de loin, une « œuvre écrite »).

_RULES = (
    # rang 1 — œuvres et jeux
    (1, "games", 3, "Q7889 Q131436 Q142714 Q7058673 Q11410:0"),  # jeu vidéo, de société, de cartes
    (1, "movies", 2, "Q11424 Q130371093 Q24856 Q220505"),     # film, franchise, festival de cinéma
    (1, "tv-shows", 2, "Q5398426 Q15416 Q24634210 Q1555508 Q11578774:1"),  # série, émission, podcast
    (1, "arts", 2, "Q3305213 Q15079786 Q7777570 Q110013395 Q860861 Q4801521 Q132241 Q4502142"),
    (1, "music", 2, "Q482994 Q105543609 Q2188189:1 Q188451 Q110295396 Q34379 Q7366 Q134556 "
                    "Q182832 Q868557"),                               # album, œuvre musicale, genre, instrument
    (1, "p-music", 1, "Q215380"),                                     # groupe de musique
    (1, "books", 2, "Q7725634:1 Q14406742 Q1004 Q21198342 Q8274 Q277759 Q1667921 Q571 "
                    "Q47461344:0 Q3658341"),                          # œuvre littéraire, BD, manga, série de livres
    (1, "culture-other", 1, "Q196600 Q95074:2 Q15632617 Q115537581"),  # franchise, personnage de fiction
    # rang 1 — sport, cuisine
    (1, "sport", 2, "Q31629 Q349 Q847017 Q476028 Q12973014 Q16510064 Q13406554 Q623109 "
                    "Q4438121 Q15091377"),
    (1, "food", 2, "Q2095 Q40050 Q746549 Q951964 Q8195619 Q19861951 Q1778821"),
    # rang 1 — société
    (1, "health", 2, "Q12136 Q112193867 Q12140 Q134808 Q11190:1 Q189603 Q796194 Q8386 Q8452"),
    (1, "nature", 2, "Q16521 Q7239 Q729 Q622852 Q574376 Q16934857"),
    (1, "politics", 2, "Q7278 Q7210356 Q820655 Q40231 Q858439 Q484652 Q12909644 Q2738074 "
                       "Q43109 Q7188 Q327333 Q687031 Q3123616 Q33104069"),
    (1, "history", 2, "Q198 Q11514315 Q13418847 Q10931 Q41397 Q350604 Q178561"),
    (1, "media", 2, "Q11032 Q1002697 Q1616075 Q15265344 Q1193236 Q11033:1 Q14350 Q41298"),
    (1, "ideas", 2, "Q9174 Q5390013"),                                # religion
    # rang 2 — entités
    (2, "economy", 1, "Q4830453:2 Q6881511:2 Q783794 Q8142 Q13479982 Q167270 Q431289 "
                      "Q273005 Q186228 Q1527264"),
    (2, "travels", 2, "Q2221906:3 Q618123 Q82794 Q17334923 Q515 Q6256 Q3624078 Q486972 "
                      "Q570116 Q1200957 Q2319498 Q811979 Q41176 Q56061 Q8502 Q33506 "
                      "Q194195 Q35145263"),
    (2, "apps-games", 1, "Q7397:2 Q620615 Q3220391 Q35127 Q19967801 Q202833 Q166142"),
    (2, "science", 2, "Q42889 Q106839123:3 Q2858615 Q22645 Q17517 Q68 Q6999 Q634 Q197 "
                      "Q11897515 Q17444909"),
    # rang 3 — notions
    (3, "science", 1, "Q11016 Q2465832 Q11862829 Q336:2 Q11379 Q12705"),
    (3, "economy", 1, "Q268592 Q8187769 Q8148"),
    (3, "ideas", 1, "Q7257 Q49773 Q32090 Q12558574 Q34394 Q1920219 Q1156854 Q656365 "
                    "Q192581 Q2992308 Q186361 Q1763090 Q8445 Q177626 Q273120 Q203764 "
                    "Q2250795 Q189533 Q12331437"),
    # rang 4 — dernier recours
    (4, "arts", 1, "Q838948"),                                        # œuvre d'art
    (4, "culture-other", 1, "Q47728:0 Q17537576 Q386724:0"),          # hobby, œuvre
)


def _compile(rules):
    index = {}
    for order, (rank, category, depth, text) in enumerate(rules):
        for token in text.split():
            qid, _, own = token.partition(":")
            index.setdefault(qid, (rank, order, category, int(own) if own else depth))
    return index


_ANCHORS = _compile(_RULES)

# ----------------------------------------------------- règles : personnalités
#
# Occupation (P106) → catégorie de 2021. On cherche l'occupation elle-même,
# puis ce dont elle est une sous-classe (« footballeur » → « sportif »).

_OCCUPATIONS = (
    ("p-sport", "Q2066131 Q937857 Q628099 Q41583 Q6665249 Q10833314 Q15982795 Q13218361 "
                "Q23845879 Q3665646 Q18437198 Q10873124"),
    ("p-music", "Q639669 Q177220 Q36834 Q488205 Q753110 Q822146 Q2252262 Q183945 Q55960555 "
                "Q12374149 Q158852 Q130857 Q486748"),
    ("p-spiritual", "Q2259532 Q250867 Q42857 Q432386 Q29182 Q15995642 Q854997 Q191421 "
                    "Q152002 Q955464 Q2142783 Q1234713 Q42603 Q133485 Q125482 Q219477"),
    ("p-fashion", "Q3501317 Q4610556 Q3357567 Q4845479 Q2034021 Q18199649 Q18611810 "
                  "Q19698265 Q3286043"),
    ("p-media", "Q1930187 Q947873 Q2722764 Q13590141 Q17125263 Q4110598 Q57414145 Q2906862 "
                "Q8246794 Q15077007 Q578109 Q18668527 Q22662561 Q512314 Q211236 Q6051619 "
                "Q662729"),
    ("p-politics", "Q82955 Q372436 Q486839 Q39018 Q2304859 Q132050 Q15253558 Q17010072 "
                   "Q11499147 Q1021386 Q16003550 Q16323111 Q3578589 Q193391 Q47064 Q1402561 "
                   "Q38239859 Q40348 Q185351 Q16533 Q4594605 Q599151 Q212238 Q23833535 "
                   "Q2478141 Q30242234 Q392651 Q9352089 Q116 Q189290 Q15627169 Q11966252"),
    ("p-business", "Q43845 Q131524 Q557880 Q911554 Q484876 Q2961975 Q806798 Q1979607 "
                   "Q215536 Q1210069 Q133253419 Q2883465 Q7301138 Q2462658"),
    ("p-science", "Q901 Q169470 Q593644 Q170790 Q81096 Q205375 Q11631 Q1622272 Q121594 "
                  "Q3400985 Q82594 Q5482740 Q11063 Q39631 Q1238570 Q4964182 Q15839134 "
                  "Q201788 Q188094 Q1231865 Q864503 Q2374149 Q10872101 Q2055046 Q37226 "
                  "Q2306091 Q212980 Q4773904 Q14467526"),
    ("p-art", "Q33999 Q483501 Q36180 Q482980 Q1028181 Q1281618 Q2526255 Q3455803 Q28389 "
              "Q3282637 Q245068 Q5716684 Q33231 Q42973 Q5322166 Q644687 Q49757 Q214917 "
              "Q3499072 Q156839 Q1414443 Q15296811 Q138858 Q2490358 Q1925963 Q10800557 "
              "Q10798782 Q2405480 Q11481802 Q6625963 Q18814623 Q2259451 Q1053574"),
)
_OCCUPATION_DEPTH = 2

_OCCUPATION_ANCHORS = {}
for _order, (_category, _text) in enumerate(_OCCUPATIONS):
    for _qid in _text.split():
        _OCCUPATION_ANCHORS.setdefault(_qid, (_order, _category))

# Fonctions exercées (P39) : elles départagent quand les occupations hésitent
# (un acteur devenu chef d'État est rangé en politique).
_HEAD_OF_STATE = frozenset("Q48352 Q2285706 Q116 Q248577".split())
_POLITICAL_OFFICE = frozenset("Q4175034 Q486839 Q83307 Q1055894 Q15686806 Q24931583 "
                              "Q1553195 Q30185 Q132050 Q294414".split())
_RELIGIOUS_OFFICE = frozenset("Q15995642 Q4504549 Q29182 Q19546 Q2259532 Q37349 "
                              "Q3315492 Q103163".split())
_BUSINESS_OFFICE = frozenset("Q107100767 Q978044 Q484876 Q428322".split())

# Premier mot marquant de la description Wikipedia (« footballeur français »,
# « homme d'État », « physicienne et chimiste »). Français uniquement.
_PEOPLE_WORDS = (
    ("p-business", r"présidente?-directrice générale|président-directeur général|pdg|"
                   r"(?:homme|femme) d'affaires|entrepreneu(?:r|se)|chef(?:fe)? d'entreprise|"
                   r"milliardaire|industriel(?:le)?|banqui(?:er|ère)|investisseu(?:r|se)"),
    ("p-music", r"aut(?:eur|rice|eure)-composit(?:eur|rice)(?:-interprète)?|chanteu(?:r|se)|"
                r"rappeu(?:r|se)|musicien(?:ne)?|composit(?:eur|rice)|dj|disc-jockey|pianiste|"
                r"guitariste|violoniste|chef(?:fe)? d'orchestre|groupe (?:de )?(?:musique|rock|"
                r"pop|rap|metal)|duo (?:de )?musique"),
    ("p-politics", r"présidente?|(?:homme|femme) d'état|(?:homme|femme|personnalité) politique|"
                   r"(?:premi(?:er|ère) )?ministre|députée?|sénat(?:eur|rice)|maire|roi|reine|"
                   r"empereur|impératrice|prince(?:sse)?|chanceli(?:er|ère)|dictateur|monarque|"
                   r"militante?|syndicaliste|diplomate|militaire|maréchal|avocate?|magistrate?|"
                   r"juge|résistante?|révolutionnaire|chef d'état"),
    ("p-sport", r"footballeu(?:r|se)|joueu(?:r|se)|athlète|pilote|cycliste|coureu(?:r|se)|"
                r"nageu(?:r|se)|judoka|boxeu(?:r|se)|basketteu(?:r|se)|rugbyman|sporti(?:f|ve)|"
                r"entraîneu(?:r|se)|skieu(?:r|se)|golfeu(?:r|se)|handballeu(?:r|se)|gymnaste|"
                r"champion(?:ne)?|tenniswoman|tennisman|navigat(?:eur|rice)|culturiste"),
    ("p-spiritual", r"pape|prêtre|archevêque|évêque|cardinal|moine|religieu(?:x|se)|prophète|"
                    r"théologien(?:ne)?|rabbin|imam|pasteure?|sainte?|dalaï-lama|"
                    r"chef spirituel|gourou|apôtre|fondat(?:eur|rice) de l'islam"),
    ("p-fashion", r"mannequin|styliste|couturi(?:er|ère)|créat(?:eur|rice) de mode|top model|"
                  r"modéliste"),
    ("p-media", r"journaliste|animat(?:eur|rice)|présentat(?:eur|rice)|vidéaste|"
                r"youtubeu(?:r|se)|streameu(?:r|se)|streamer|influenceu(?:r|se)|"
                r"personnalité médiatique|chroniqueu(?:r|se)|blogueu(?:r|se)"),
    ("p-science", r"physicien(?:ne)?|chimiste|mathématicien(?:ne)?|scientifique|biologiste|"
                  r"médecin|astronaute|spationaute|ingénieure?|informaticien(?:ne)?|économiste|"
                  r"historien(?:ne)?|philosophe|sociologue|psychanalyste|psychologue|astronome|"
                  r"naturaliste|chercheu(?:r|se)|invent(?:eur|rice)|professeure?|universitaire|"
                  r"géographe|anthropologue|linguiste"),
    ("p-art", r"act(?:eur|rice)|comédien(?:ne)?|réalisat(?:eur|rice)|écrivaine?|"
              r"romanci(?:er|ère)|poète|poétesse|peintre|sculpt(?:eur|rice)|dramaturge|"
              r"humoriste|scénariste|cinéaste|aut(?:eur|rice|eure)|artiste|photographe|"
              r"architecte|danseu(?:r|se)|dessinat(?:eur|rice)|cuisini(?:er|ère)|"
              r"metteu(?:r|se) en scène"),
)

# Pour les autres sujets, seulement quand Wikidata ne permet pas de trancher.
_TOPIC_WORDS = (
    ("sport", r"football|rugby|tennis|sports?|sporti(?:f|ve)s?|arbitrage|olympiques?|"
              r"championnat|cyclisme|basket-ball|compétition"),
    ("health", r"maladie|médicale?|médecine|santé|médicament|thérapie|virus|vaccin|"
               r"grossesse|chirurgi\w+"),
    ("nature", r"animal|animaux|plante|espèce|environnement\w*|climat\w*|écologi\w+|"
               r"mammifère|oiseau|insecte|chasse"),
    ("history", r"guerre|bataille|historique|révolution|empire|génocide"),
    ("politics", r"politiques?|élections?|loi|parlement\w*|gouvernement\w*|réforme|"
                 r"référendum|traité|parti|retrait"),
    ("economy", r"économi\w+|entreprise|monnaie|financ\w+|salaires?|impôts?|commerce|"
                r"marché|industri\w+|revenu"),
    ("science", r"technologi\w+|scientifiques?|science|physique|chimi\w+|mathématiques?|"
                r"informatique|astronomi\w+|énergie|réseaux?|télécommunications?|norme"),
    ("food", r"plat|boisson|cuisine|aliment\w*|fromage|dessert|gastronomi\w+"),
    ("ideas", r"religion|philosophi\w+|idéologie|mouvement|société|socia(?:l|le|ux)|droits?|"
              r"pratique|croyance|doctrine|travail|éducation|mariage|diplôme|examen|migration"),
)


def _word_rules(table):
    return tuple((category, re.compile(r"(?<![\w-])(?:%s)(?![\w-])" % pattern, re.IGNORECASE))
                 for category, pattern in table)


_PEOPLE_RE = _word_rules(_PEOPLE_WORDS)
_TOPIC_RE = _word_rules(_TOPIC_WORDS)


def _first_word(description, rules):
    """Catégorie du premier mot reconnu dans la description, ou None."""
    best = None
    for order, (category, pattern) in enumerate(rules):
        match = pattern.search((description or "").replace("\u2019", "'"))
        if match and (best is None or (match.start(), order) < best[:2]):
            best = (match.start(), order, category)
    return best[2] if best else None


# --------------------------------------------------------- les pages fermées
#
# Des pages qu'on trouve et qu'on lit, mais qu'on ne note pas, par respect des personnes et de ce qu'elles tiennent
# pour sacré. Trois motifs, et la même règle pour toutes les traditions :
#   foi      une religion, une Église, un livre saint, une divinité, un prophète, un apôtre, un pape, un dalaï-lama ;
#   groupe   des personnes définies par leur origine, leur religion, leur orientation sexuelle, leur genre, un handicap ;
#   royaute  les membres d'une famille régnante tenue pour sacrée dans son pays (liste ci-dessous). Les souverains
#            d'autrefois (Louis XIV, Victoria) et les autres familles régnantes (Espagne, Monaco…) restent ouverts.
# On lit ici les faits de Wikidata ; la liste à la main (roles.CLOSED_BY_HAND) passe avant, et l'IA ferme ce que
# Wikidata n'a pas su dire (roles.CLOSED_RUBRICS).
# Le manifeste n'en dit rien : la règle est écrite dans les conditions d'utilisation et dans les questions du site. Elle ferme
# les religions et leurs prophètes, les papes, les groupes de personnes et ces familles régnantes.

FAITH, GROUP, ROYALTY = "foi", "groupe", "royaute"
CLOSED = (FAITH, GROUP, ROYALTY)
_CLOSED_DEPTH = 2
_CLOSED_CLASSES = dict(
    # religion, grande religion, confession, dénomination, Église, texte sacré, divinité, figure biblique, figure religieuse
    [(q, FAITH) for q in "Q9174 Q6957341 Q13414953 Q879146 Q34651 Q179461 Q178885 Q20643955 Q18563354".split()]
    # groupe ethnique, peuple, nationalité, « race », groupe religieux, orientation sexuelle ou amoureuse, identité de
    # genre, minorité sexuelle ou de genre, handicap
    + [(q, GROUP) for q in "Q41710 Q2472587 Q231002 Q3254959 Q111252415 Q17888 Q4688879 Q48264 Q589656 Q11894636 Q12131".split()])
# prophète, pape, dalaï-lama, apôtre, calife bien guidé, imam du chiisme duodécimain, gourou du sikhisme
_SACRED_OFFICES = frozenset("Q42857 Q19546 Q37349 Q43412 Q180465 Q130427405 Q2719071".split())
_COUNTRIES = frozenset(("Q6256", "Q3624078"))        # pays, État souverain
_ROYAL_FAMILIES = frozenset((
    "Q81589", "Q645968",                # Royaume-Uni : Windsor
    "Q909452",                          # Japon : maison impériale
    "Q1129036",                         # Maroc : Alaouites
    "Q1774915",                         # Jordanie : Hachémites
    "Q31711",                           # Arabie saoudite : Saoud
    "Q691928", "Q25539146",             # Thaïlande : Chakri, Mahidol
    "Q15955153",                        # Cambodge : Norodom
    "Q796782",                          # Bhoutan : Wangchuck
    "Q11812682",                        # Brunei : Bolkiah
    "Q2502270",                         # Qatar : Al Thani
    "Q291639",                          # Koweït : Al Sabah
    "Q1158126",                         # Bahreïn : Al Khalifa
    "Q879855",                          # Oman : Al Bu Said
    "Q2615540", "Q1963822", "Q2422081",  # Émirats arabes unis : Al Nahyane, Al Maktoum
    "Q5914897",                         # Eswatini : Dlamini
))


def closed(qid: str, facts: dict, parents: dict):
    """Le motif qui ferme cette page à la note (CLOSED), ou None. La page d'une famille est fermée comme celles de ses
    membres, et la page « Pape » comme celles des papes."""
    facts = facts or {}
    if ({qid} | set(facts.get("family") or ())) & _ROYAL_FAMILIES:
        return ROYALTY
    if ({qid} | set(facts.get("positions") or ()) | set(facts.get("occupations") or ())) & _SACRED_OFFICES:
        return FAITH
    kinds = set(facts.get("instance_of") or ()) - {HUMAN}
    if kinds & _COUNTRIES:          # un pays reste ouvert à la note, même quand une religion ou une famille y règne
        return None
    if HUMAN in (facts.get("instance_of") or ()):       # d'une personne, sa nature seule : pas ce qu'est son métier
        found = {q: 0 for q in kinds}
    else:
        found = _ancestors(kinds | set(facts.get("subclass_of") or ()) | {qid}, parents, _CLOSED_DEPTH)
    reached = sorted((depth, CLOSED.index(_CLOSED_CLASSES[q])) for q, depth in found.items() if q in _CLOSED_CLASSES)
    return CLOSED[reached[0][1]] if reached else None


# ------------------------------------------------------------- le classement

def start_classes(qid: str, facts: dict) -> set:
    """Classes de départ pour remonter l'arbre : tout ce dont on voudra les parents."""
    starts = set(facts.get("instance_of") or ()) | set(facts.get("subclass_of") or ())
    starts.add(qid)
    if HUMAN in starts:
        starts = set(facts.get("occupations") or ()) | set(facts.get("positions") or ())
    starts.discard(HUMAN)
    return starts


def _ancestors(starts, parents: dict, max_depth: int) -> dict:
    """{classe: distance} en remontant `parents` depuis `starts` (distance 0)."""
    depth = {qid: 0 for qid in starts}
    frontier = list(depth)
    for level in range(1, max_depth + 1):
        following = []
        for qid in frontier:
            for parent in parents.get(qid) or ():
                if parent not in depth:
                    depth[parent] = level
                    following.append(parent)
        frontier = following
    return depth


def _classify_person(facts: dict, parents: dict, description) -> dict:
    scores = {}
    first_seen = {}
    occupations = list(facts.get("occupations") or ())
    for position, occupation in enumerate(occupations):
        best = None
        for qid, depth in _ancestors([occupation], parents, _OCCUPATION_DEPTH).items():
            anchor = _OCCUPATION_ANCHORS.get(qid)
            if anchor and (best is None or (depth, anchor[0]) < best[:2]):
                best = (depth, anchor[0], anchor[1])
        if best:
            scores[best[2]] = min(4, scores.get(best[2], 0) + 1)
            first_seen.setdefault(best[2], position)

    head = political = religious = business = 0
    for office in facts.get("positions") or ():
        reached = _ancestors([office], parents, MAX_DEPTH)
        if any(reached.get(q, 9) <= 1 for q in _HEAD_OF_STATE):
            head = 1
        if any(q in reached for q in _HEAD_OF_STATE | _POLITICAL_OFFICE):
            political += 1
        if any(q in reached for q in _RELIGIOUS_OFFICE):
            religious += 1
        if any(q in reached for q in _BUSINESS_OFFICE):
            business += 1
    if scores.get("p-spiritual", 0) >= 2:
        head = 0            # un pape ou un prophète reste une figure spirituelle
    if political:
        scores["p-politics"] = scores.get("p-politics", 0) + min(2, political)
    if religious:
        scores["p-spiritual"] = scores.get("p-spiritual", 0) + min(3, religious)
    if business:
        scores["p-business"] = scores.get("p-business", 0) + min(2, business)

    described = _first_word(description, _PEOPLE_RE)
    if described:
        scores[described] = scores.get(described, 0) + 2

    if head:
        category, via = "p-politics", "P39"
    elif scores:
        top = max(scores.values())
        tied = [c for c, s in scores.items() if s == top]
        if described in tied:
            category = described
        else:
            category = min(tied, key=lambda c: first_seen.get(c, 99))
        via = "description" if described == category and category not in first_seen else "P106"
    else:
        category, via = "p-other", None
    return {"category": category, "historical": bool(facts.get("dead")), "via": via}


def classify(qid: str, facts: dict, parents: dict, description=None) -> dict:
    """Range un sujet. Renvoie {"category", "historical", "via"}, et "human" pour une personne.

    `facts` : réponse de wiki.entity_facts ; `parents` : {classe: classes
    parentes} ; `description` : la courte description Wikipedia, si connue.
    `via` dit ce qui a décidé (une classe Wikidata, « P106 », « description »).
    """
    facts = facts or {}
    instance_of = list(facts.get("instance_of") or ())
    if HUMAN in instance_of:
        return dict(_classify_person(facts, parents, description), human=True)

    starts = [qid] + instance_of + list(facts.get("subclass_of") or ())
    best = None
    for reached, depth in _ancestors(starts, parents, MAX_DEPTH).items():
        anchor = _ANCHORS.get(reached)
        if anchor and depth <= anchor[3]:
            key = (anchor[0], depth, anchor[1])
            if best is None or key < best[0]:
                best = (key, anchor[2], reached)
    if best and best[0][0] < 4:
        return {"category": best[1], "historical": False, "via": best[2]}
    described = _first_word(description, _TOPIC_RE)
    if described:
        return {"category": described, "historical": False, "via": "description"}
    if best:
        return {"category": best[1], "historical": False, "via": best[2]}
    return {"category": FALLBACK, "historical": False, "via": None}
