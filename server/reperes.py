"""Les repères de MyIA : ce qui relie un goût à une sortie, et ce qui le prouve.

reperes.txt nomme des goûts (la photo, le jazz, les jardins) et des créateurs ou des œuvres (Vivaldi, Cyrano). Ce module lit deux sortes de
textes publics avec cette liste, et rien d'autre :
  - la fiche d'une sortie (read) : de quoi elle parle, et quel rôle y tient un nom ;
  - la page Wikipédia d'un sujet d'Opidia (of_topic) : à quels goûts elle se rattache.

Le rôle d'un nom compte autant que le nom. « Hommage à Nina Simone », « influencé par Nina Simone » et « place Nina-Simone » sont trois choses
différentes, et aucune n'annonce qu'elle est sur scène :
  affiche     la personne est là (vivante, nommée dans le titre ou le chapeau d'un spectacle ou d'une rencontre)
  oeuvre      l'œuvre elle-même est jouée ou montrée
  createur    on joue ou on montre ses œuvres
  joue        la personne joue dans ce film (cinema.py, ecrans.py)
  sujet       la sortie parle de cette personne ou de cette œuvre
  hommage     quelqu'un d'autre reprend son répertoire
  influence   son nom sert à décrire un style
  lieu        c'est le nom d'une salle, d'une rue, d'une école : ce lien ne compte jamais

Un lien est « sûr » quand une étiquette de l'agenda, le titre ou le chapeau le disent, ou quand la description le répète. Sinon il est « à revoir » :
gardé, jamais utilisé, jusqu'à ce qu'une preuve le confirme (myia_ia.py). Chaque lien garde les mots qui le prouvent.

Aucun goût de cette liste n'est une opinion, une religion, une origine, une orientation ou un état de santé : MyIA n'en cherche pas.
"""
from __future__ import annotations

import hashlib
import os
import re
import unicodedata
from collections import defaultdict

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reperes.txt")
CODE = 1                # à augmenter quand les règles de ce fichier changent : les fiches gardées sont relues
_WORD = re.compile(r"[^\W_]+")

# Le lien entre un geste et une sortie, du plus direct au plus lointain.
NEAR = {"affiche": 1.0, "oeuvre": 1.0, "createur": 0.60, "joue": 0.50, "sujet": 0.40, "hommage": 0.40, "influence": 0.25, "adapte": 0.10, "lieu": 0.0}
THEME, GENRE = 0.40, 0.25       # un goût nommé tel quel ; un goût déduit d'une personne ou d'une œuvre (Daft Punk : la musique électronique)


def fold(word: str) -> str:
    """Un mot sans accent, en minuscules."""
    word = unicodedata.normalize("NFKD", word.replace("œ", "oe").replace("Œ", "oe").replace("æ", "ae"))
    return "".join(c for c in word if not unicodedata.combining(c)).lower()


def words(text: str) -> list:
    """[(mot simplifié, début, fin)] : de quoi chercher sans buter sur un accent, et retrouver les mots tels qu'ils sont écrits."""
    return [(fold(m.group()), m.start(), m.end()) for m in _WORD.finditer(text or "")]


def key(text: str) -> str:
    return " ".join(w for w, _, _ in words(text))


# ---------------------------------------------------------------- la liste

def _titles(cell: str) -> dict:
    """« Peinture=Q11629, Portrait » : {titre: numéro ou ''}"""
    out = {}
    for piece in cell.split(","):
        name, _, number = piece.strip().rpartition("=") if re.search(r"=Q\d+$", piece.strip()) else (piece.strip(), "", "")
        if name:
            out[name] = number
    return out


def _load():
    tastes, names, part = {}, {}, ""
    with open(PATH, encoding="utf-8") as file:
        for line in file.read().split("\n"):
            if line.startswith("== "):
                part = line[3:].strip()
            elif part and line.strip() and not line.startswith("#"):
                cells = [c.strip() for c in line.split("|")] + [""] * 7
                if part == "goûts":
                    found = [w.strip() for w in cells[5].split(",") if w.strip()]
                    tastes[cells[0]] = {"fr": cells[1], "en": cells[2], "theme": cells[3], "tags": [t.strip() for t in cells[4].split(",") if t.strip()],
                                        "words": [w for w in found if w[0] not in "!~"], "but": [w[1:] for w in found if w[0] == "!"], "title": [w[1:] for w in found if w[0] == "~"],
                                        "pages": _titles(cells[6])}
                else:
                    (title, number), = _titles(cells[0]).items()
                    also = [w.strip() for w in cells[3].split(",") if w.strip()]
                    names[number or title] = {"title": re.sub(r" \([^)]*\)$", "", title), "page": title, "kind": cells[1].split()[0], "alive": "vivant" in cells[1],
                                              "tastes": [t.strip() for t in cells[2].split(",") if t.strip()],
                                              "words": [w for w in also if w[0] != "-"], "doubt": [w[1:] for w in also if w[0] == "-"], "by": cells[4]}
    by_page = {n["page"]: qid for qid, n in names.items()}
    for name in names.values():
        name["by"] = [by_page[t.strip()] for t in name["by"].split(",") if t.strip() in by_page]
    return tastes, names


TASTES, NAMES = _load()
with open(PATH, "rb") as _file:
    VERSION = "%d.%s" % (CODE, hashlib.sha256(_file.read()).hexdigest()[:8])
BY_TAG, BY_PAGE = defaultdict(list), defaultdict(list)
for _id, _taste in TASTES.items():
    for _tag in _taste["tags"]:
        BY_TAG[_tag].append(_id)
    for _number in _taste["pages"].values():
        if _number:
            BY_PAGE[_number].append(_id)


def _index(pairs) -> tuple:
    """Des expressions rangées par premier mot, pour ne regarder que celles qui peuvent commencer là."""
    exact, starts = defaultdict(list), defaultdict(list)
    for text, what in pairs:
        cut = text.endswith("*")
        parts = tuple(text.rstrip("*").split())
        if parts:
            (starts[parts[0][:3]] if cut and len(parts) == 1 else exact[parts[0]]).append((parts, cut, what))
    return dict(exact), dict(starts)


def _spot(found: list, index: tuple):
    """[(premier mot, dernier mot exclu, ce qu'on a reconnu)] dans une suite de mots."""
    exact, starts = index
    flat = [w for w, _, _ in found]
    for i, word in enumerate(flat):
        for parts, cut, what in exact.get(word, ()):
            end = i + len(parts)
            if tuple(flat[i:end - 1]) == parts[:-1] and end <= len(flat) and (flat[end - 1] == parts[-1] or cut and flat[end - 1].startswith(parts[-1])):
                yield i, end, what
        for parts, _, what in starts.get(word[:3], ()):
            if word.startswith(parts[0]):
                yield i, i + 1, what


_TASTE_WORDS = _index([(w, t) for t, v in TASTES.items() for w in v["words"]])
_TASTE_BUT = _index([(w, t) for t, v in TASTES.items() for w in v["but"]])
_TASTE_TITLE = _index([(w, t) for t, v in TASTES.items() for w in v["title"]])


def tastes_in(found: list, title: bool = False) -> dict:
    """{goût: [(début, fin), …]} pour un texte déjà coupé en mots. title : un titre dit plus qu'un texte, quelques mots de plus y comptent."""
    out, but = defaultdict(list), defaultdict(list)
    for i, end, taste in _spot(found, _TASTE_BUT):
        but[taste].append((i, end))
    for i, end, taste in list(_spot(found, _TASTE_WORDS)) + (list(_spot(found, _TASTE_TITLE)) if title else []):
        if not any(a < end and i < b for a, b in but[taste]):
            out[taste].append((i, end))
    return dict(out)


# ---------------------------------------------------------------- les noms

_PLACES = set("""rue avenue boulevard place square jardin jardins parc musee maison bibliotheque mediatheque conservatoire theatre salle centre ecole college
lycee gymnase stade hopital fondation espace studio metro station auditorium amphitheatre institut prix bourse cinema eglise galerie hotel pont quai villa cour
passage cite piscine creche ludotheque kiosque porte mairie pavillon palais chapelle basilique cathedrale port impasse allee residence foyer halle atelier
crr cma arrondissement universite bibliotheques mediatheques conservatoires theatres ecoles anim""".split())
_PLURAL = {"bibliotheques", "mediatheques", "conservatoires", "theatres", "ecoles", "gymnases"}
_SMALL = set("de du des d la le les l a au aux et en saint sainte municipal municipale national nationale regional departemental communal public".split())
_HOMAGE = set("hommage hommages tribute tributes reprend reprennent reprise reprises revisite revisitent revisitee chante chantent autour celebrent repertoire".split())
_AFTER_HOMAGE = set("tribute reloaded cover covers legacy experience revisited revisite project".split())
_LIKE = set("""influence influences influencee influencees inspire inspiree inspires inspirees inspirations lignee croisee heritier heritiere heritage evoque evoquant rappelle
rappelant admirateur admiratrice fan fans entre comme compare comparable digne collabore collaboration collaborations cotes accompagne accompagner accompagnateur eleve disciple
partage references reference ecoute""".split())
_COMPARED = {"compare", "comparee", "comparer", "influence", "inspiration"}
_MEET = set("rencontre conversation masterclass dedicace entretien invite invitee avec".split())
LIVE = {"concert", "theatre", "musical", "danse", "humour", "cirque", "festival", "fete"}
_AUTHOR_OF = {"compositeur": {"concert", "musical", "danse", "festival"}, "musicien": set(), "peintre": {"expo"}, "photographe": {"expo", "projection"},
              "sculpteur": {"expo"}, "createur": {"expo"}, "auteur": {"theatre", "lecture", "musical", "danse"}, "cineaste": {"projection", "expo"}, "savant": set()}


def _role(found: list, i: int, end: int, where: str, who: dict, shape: str, home: str, homage: bool) -> str:
    """Le rôle d'un nom à cet endroit du texte. where : « titre », « chapeau » ou « texte ». home : le nom du lieu, simplifié. homage : le titre ou le chapeau
    annoncent un hommage. Chaîne vide : ce n'est sans doute pas cette personne."""
    before, after = [w for w, _, _ in found[max(0, i - 8):i]], [w for w, _, _ in found[end:end + 7]]
    near = [w for w in before[-4:] if w not in _SMALL]
    name = " ".join(w for w, _, _ in found[i:end])
    if near and near[-1] in _PLACES or _PLURAL & set(before) or after[:1] in (["museum"], ["foundation"]) or where != "titre" and " %s " % name in " %s " % home:
        return "lieu"
    if _LIKE & set(before[-7:]) or _COMPARED & set(after):
        return "influence"
    if who["kind"] == "oeuvre":
        return "oeuvre" if shape in ("concert", "musical", "danse", "projection") or shape in LIVE | {"lecture"} and where == "titre" else "sujet"
    if shape in _AUTHOR_OF.get(who["kind"], ()):
        return "createur"
    if homage and shape in LIVE or _HOMAGE & set(before[-6:]) or _AFTER_HOMAGE & set(after[:2]):
        return "hommage"
    if who["alive"]:
        if where != "texte" and (shape in LIVE or shape in ("conference", "lecture") and _MEET & set(before)):
            return "affiche"
        return "sujet" if where != "texte" else "influence"
    return "hommage" if who["kind"] == "musicien" and shape in LIVE else "sujet"


def _people(extra: dict) -> tuple:
    """La liste des noms à chercher : ceux de reperes.txt, et les personnalités d'Opidia (extra), sous leur nom entier."""
    pairs = []
    for qid, who in list(NAMES.items()) + [x for x in extra.items() if x[0] not in NAMES]:
        full, doubt = key(who["title"]), who.get("doubt", ())
        if full:
            pairs.append((full, (qid, full not in doubt and (" " in full or qid in NAMES))))
        pairs += [(w, (qid, True)) for w in who.get("words", ()) if w != full] + [(w, (qid, False)) for w in doubt if w != full]
    return _index(pairs)


_PEOPLE_ROLES = {"chanteur": "musicien", "rappeur": "musicien", "musicien": "musicien", "groupe": "musicien", "humoriste": "scene", "acteur": "scene", "danseur": "scene",
                 "ecrivain": "auteur", "artiste_visuel": "peintre", "realisateur": "cineaste", "mode": "createur"}


def people(pages) -> dict:
    """Les personnalités d'Opidia qu'on peut reconnaître dans une fiche : celles qui font de la musique, de la scène, des livres, des films ou de l'art.
    Une page dont le nom n'a qu'un mot (« Zaz ») n'est jamais sûre toute seule."""
    out = {}
    for page in pages:
        kinds = [_PEOPLE_ROLES[r] for r in page.get("roles") or () if r in _PEOPLE_ROLES]
        title = page.get("title") or (page.get("titles") or {}).get("fr") or (page.get("titles") or {}).get("en") or ""
        if kinds and title and not page.get("closed"):
            out[page["_id"]] = {"title": re.sub(r" \([^)]*\)$", "", title), "kind": kinds[0], "alive": not page.get("died"), "tastes": [t for t, how, _ in of_topic(page) if how == "genre"],
                                "words": [], "doubt": [], "by": []}
    return out


# ---------------------------------------------------------------- lire une fiche

FIELDS = (("titre", "title"), ("chapeau", "lead"), ("texte", "text"))


def _cite(text: str, found: list, i: int, end: int) -> str:
    """Les mots qui prouvent un lien, avec un peu de ce qui les entoure, tels qu'ils sont écrits."""
    return " ".join(text[found[max(0, i - 4)][1]:found[min(len(found), end + 4) - 1][2]].split())[:140]


_CREDIT = {"credit", "credits", "copyright", "adagp", "courtesy"}          # « Crédits : Marie Photographie » ne dit rien du sujet


def _apart(spots: list, words_between: int = 12) -> int:
    """Combien de fois un goût est vraiment dit : deux mots de la même énumération (« peintures sur céramique, peintures sur soie ») comptent pour un."""
    count, last = 0, -10 ** 6
    for i, _ in sorted(spots):
        if i - last > words_between:
            count, last = count + 1, i
    return count


_BESIDE = _SMALL | _HOMAGE | {"soiree", "nuit", "concert", "spectacle", "show", "projet", "special", "groupe", "chanteur", "chanteuse"}


def alone(name: str, text: str) -> bool:
    """Ce nom est-il dit pour lui-même ? D'un seul mot, il doit porter sa majuscule et ne pas être collé à un autre : « Barbara Kruger » n'est pas Barbara, et
    « un petit prince » n'est pas Prince. Un nom de plusieurs mots ne se confond pas ainsi."""
    wanted, found = key(name), words(text)
    if " " in wanted:
        return True

    def stuck(one: tuple, other: tuple) -> bool:            # deux mots qui se suivent, une espace ou un trait d'union entre les deux
        return not text[one[2]:other[1]].strip(" \u00a0\u202f-")
    for i, spot in enumerate(found):
        if spot[0] == wanted and text[spot[1]].isupper():
            before, after = found[i - 1] if i else None, found[i + 1] if i + 1 < len(found) else None
            if not (after and stuck(spot, after) and text[after[1]].isupper()) and not (before and stuck(before, spot) and text[before[1]].isupper() and before[0] not in _BESIDE):
                return True
    return False


class Reader:
    """Lit des fiches avec la liste des noms du moment. Un seul par relecture : préparer la liste prend plus de temps que lire une fiche."""

    def __init__(self, pages=()):
        """pages : les pages d'Opidia, dont on reconnaît les artistes et dont on tire les prénoms (« Anne Godard » n'est pas Jean-Luc Godard)."""
        pages = list(pages)
        self.extra = {q: w for q, w in people(pages).items() if q not in NAMES}
        self.index = _people(self.extra)
        titles = [w["title"] for w in NAMES.values() if w["kind"] != "oeuvre"] + [(p.get("titles") or {}).get("fr") or p.get("title") or "" for p in pages if p.get("human")]
        self.first = {fold(t.split()[0].split("-")[0]) for t in titles if " " in t} - _SMALL - {"the", "les", "le", "la"}

    def who(self, qid: str) -> dict:
        return NAMES.get(qid) or self.extra[qid]

    def _names(self, text: str, found: list):
        """[(début, fin, numéro, sûr)] : le nom le plus long l'emporte, et un nom de famille précédé d'un autre prénom n'est pas la même personne."""
        spots = defaultdict(list)
        for i, end, (qid, plain) in _spot(found, self.index):
            spots[qid].append((i, end, plain))
        for qid, all_ in spots.items():
            own = set(key(self.who(qid)["title"]).split())
            for i, end, plain in all_:
                if any((a < i and end <= b) or (a <= i and end < b) for a, b, _ in all_):
                    continue
                back = i - 1
                while back >= 0 and found[back][0] in ("de", "du", "d", "la", "le", "van", "von"):
                    back -= 1
                other = found[back] if back >= 0 and i - back <= 3 else None
                if other and not {w for w, _, _ in found[i:end]} & self.first & own and other[0] in self.first - own and text[other[1]].isupper():
                    continue
                yield i, end, qid, plain

    def read(self, sheet: dict) -> list:
        """[{"to": goût ou numéro Wikidata, "role", "sure", "why", "by"}] pour une fiche {"title", "lead", "text", "tags", "shape", "home"}."""
        links, home, shape = {}, key(sheet.get("home")), sheet.get("shape") or ""
        homage = bool(_HOMAGE & {w for f in ("title", "lead") for w, _, _ in words(sheet.get(f) or "")})

        def add(to, role, sure, why, by):
            """Un seul lien par goût ou par nom : le plus sûr, puis le plus direct."""
            now, old = (sure, NEAR.get(role, THEME)), links.get(to)
            if not old or now > (old["sure"], NEAR.get(old["role"], THEME)):
                links[to] = {"to": to, "role": role, "sure": sure, "why": why, "by": by}

        for tag in sheet.get("tags") or ():
            for taste in BY_TAG.get(tag, ()):
                add(taste, "theme", True, tag, "ville")
        for where, field in FIELDS:
            text = sheet.get(field) or ""
            found = words(text)
            for taste, spots in tastes_in(found, where == "titre").items():
                spots = [s for s in spots if not _CREDIT & {w for w, _, _ in found[max(0, s[0] - 6):s[1] + 1]}]
                if spots:
                    add(taste, "theme", where != "texte" or _apart(spots) > 1, _cite(text, found, *spots[0]), where)
            for i, end, qid, plain in self._names(text, found):
                who = self.who(qid)
                role = _role(found, i, end, where, who, shape, home, homage)
                if role in ("", "lieu"):
                    continue
                known = shape in _AUTHOR_OF.get(who["kind"], ()) or who["kind"] in ("oeuvre", "musicien") or end - i > 1 or shape in ("expo", "conference", "lecture", "projection", "visite")
                sure = plain and known and (where != "texte" or role == "createur" and who["kind"] == "compositeur")
                add(qid, role, sure, _cite(text, found, i, end), where)
        for link in [x for x in links.values() if x["to"][0] == "Q" and x["to"][1:].isdigit()]:
            who = self.who(link["to"])
            if link["sure"] and link["role"] in ("affiche", "oeuvre", "createur", "hommage"):
                for n, taste in enumerate(who["tastes"]):       # un concert Vivaldi est un concert de musique classique, même si la fiche ne l'écrit pas
                    if not n or taste not in ("opera", "piano", "danse", "jazz"):
                        add(taste, "theme", True, link["why"], link["by"])
                for maker in who["by"]:             # « Le Misanthrope » : une pièce de Molière, même s'il n'est pas nommé
                    add(maker, "createur", True, link["why"], link["by"])
        return sorted(links.values(), key=lambda x: (not x["sure"], x["to"]))


# ---------------------------------------------------------------- lire un sujet d'Opidia

# Les rôles (roles.py) qui disent un goût : (les goûts qu'ils disent toujours, les goûts qu'on peut lire en plus dans la fiche). Un rôle absent n'en dit pas :
# ni la politique, ni les médias, ni la société, ni la religion, ni la santé, ni l'histoire récente. Une note y est une opinion, et MyIA ne la lit pas.
# Ce qu'on peut lire en plus est fermé exprès : la fiche d'un footballeur dit sa nationalité, et une nationalité n'est jamais un goût.
_MUSIC = {t for t, v in TASTES.items() if v["theme"] == "musique"}
_SPORT = {t for t, v in TASTES.items() if v["theme"] in ("sport", "foot")}
_BOOKS = {"litterature", "poesie", "polar", "contes", "bd", "manga", "imaginaire", "theatre", "philosophie"}
_FILMS = {"cinema", "documentaire", "animation", "imaginaire", "musical", "bandes", "polar", "manga"}
_ARTS = {t for t, v in TASTES.items() if v["theme"] == "arts"}
_OF_ROLE = {
    "acteur": (("cinema",), {"theatre", "humour", "musical"}), "realisateur": (("cinema",), {"documentaire", "animation", "theatre"}), "humoriste": (("humour",), {"theatre", "impro", "magie"}),
    "ecrivain": (("litterature",), _BOOKS), "artiste_visuel": ((), _ARTS | {"bd"}), "danseur": (("danse",), {"latines", "cabaret"}), "cuisinier": (("cuisine",), {"vin"}),
    "chanteur": ((), _MUSIC), "rappeur": (("rap",), _MUSIC), "musicien": ((), _MUSIC), "groupe": ((), _MUSIC), "mode": (("mode",), {"design", "photo"}),
    "footballeur": (("foot",), set()), "entraineur": ((), _SPORT), "tennis": (("raquettes",), set()), "rugby": (("ballons",), set()), "basket": (("ballons",), set()),
    "cyclisme": (("velo",), set()), "athletisme": (("course",), set()), "sport_combat": (("combat",), set()), "autre_sportif": ((), _SPORT),
    "scientifique": (("sciences",), {"espace", "prehistoire", "animaux", "numerique", "nature"}), "film": (("cinema",), _FILMS), "serie": (("series",), _FILMS - {"cinema"}),
    "livre": (("litterature",), _BOOKS), "bd": (("bd",), {"manga", "imaginaire"}), "univers": ((), _BOOKS | _FILMS | {"gaming"}), "musique": ((), _MUSIC | {"danse"}), "art": ((), _ARTS),
    "evenement_culturel": ((), _MUSIC | {"cinema", "humour"}), "jeu_video": (("gaming",), {"imaginaire"}), "jeu": (("jeux",), set()), "plat": (("cuisine",), set()), "dessert": (("cuisine",), set()),
    "boisson": ((), {"vin", "cafe"}), "aliment": (("cuisine",), set()), "cuisine": (("cuisine",), set()), "discipline": ((), _SPORT), "club": ((), _SPORT), "equipe": ((), _SPORT),
    "competition": ((), _SPORT), "monument": (("architecture",), {"antique", "medieval"}), "site_naturel": (("nature",), {"mer", "plein"}), "animal": (("animaux",), set()), "espace": (("espace",), set()),
}
# Une page de ces rôles n'est jamais lue, même citée dans reperes.txt : aimer ou ne pas aimer un pays est une opinion, ou dit d'où l'on vient.
_TENDER = {"chef_etat", "souverain", "responsable_politique", "militant", "parti", "mesure", "religion", "religieux", "communaute", "sante", "substance", "fait_divers", "courant", "election",
           "institution", "juriste", "militaire", "journaliste", "commentateur", "intellectuel", "pays", "region", "ville"}
_MADE_BY = set("de d par du realise realisee ecrit ecrite compose composee cree creee coecrit".split())


def eligible(page: dict) -> bool:
    """Cette page dit-elle un goût ? Une page fermée, politique, de santé ou de religion n'en dit jamais un, même citée dans la liste des goûts."""
    kinds = set(page.get("roles") or ())
    if page.get("closed") or page.get("section") in ("politics", "health") or page.get("category") == "p-spiritual" or kinds & _TENDER:
        return False
    return page["_id"] in BY_PAGE or page["_id"] in NAMES or bool(kinds & _OF_ROLE.keys())


def sheet(page: dict) -> str:
    """La description et le début de l'article, en français ou en anglais."""
    pages = page.get("pages") or {}
    one = pages.get("fr") or pages.get("en") or {}
    return ". ".join(x for x in (one.get("desc") or page.get("desc"), (one.get("extract") or page.get("extract") or "")[:420]) if x)


# Le genre d'un film ou d'une série : il est dit entre « est un » et ce qui dit qui l'a fait, ou dans la description. L'histoire racontée ne compte pas.
_KIND = [(taste, re.compile(r"(?<![\w-])(?:%s)" % words, re.I)) for taste, words in (
    ("imaginaire", "science[- ]fiction|fantasy|fantastique|super[- ]?h[ée]ros|superhero|dystopi"), ("epouvante", "horreur|horrifique|[ée]pouvante|horror|slasher"), ("animation", "animation|animated|anime\\b"),
    ("musical", "com[ée]die musicale|musical"), ("comedie", "com[ée]die(?! musicale)|comique|comedy|sitcom"), ("drame", "drame|dramatique|drama\\b"), ("amour", "romantique|romance|romantic|amour"),
    ("aventure", "action\\b|aventure|adventure|espionnage|spy\\b"), ("polar", "polici[eè]re?|thriller|polar\\b|crime\\b|gangster|mafi|suspense|mystery"), ("western", "western"), ("histoire", "historique|p[ée]plum|historical"),
    ("documentaire", "documentaire|documentary"))]
_IS_A = re.compile(r"\b(?:est|sont|is|are|was) (?:une?|des|l[ae]|an?|the)\b(.{3,140})", re.I | re.S)
_MADE = re.compile(r"\b(?:co-?)?(?:r[ée]alis|[ée]cri|cr[ée][ée]|produi|sorti|diffus|tourn|direct|writ|creat|releas|bas[ée]|based|adapt|consacr)|\b(?:dont|qui|by|that|which|starring)\b|[,;:.(]", re.I)


def of_film(page: dict) -> list:
    """Les goûts que dit le genre d'un film ou d'une série, lus dans sa description et dans la première phrase de son article."""
    pages = page.get("pages") or {}
    one = pages.get("fr") or pages.get("en") or {}
    opens = _IS_A.search((one.get("extract") or page.get("extract") or "")[:420])
    said = " / ".join(_MADE.split(x, maxsplit=1)[0] for x in (one.get("desc") or page.get("desc") or "", opens[1] if opens else ""))
    return [taste for taste, words in _KIND if words.search(said)]


def of_topic(page: dict) -> list:
    """[(goût ou numéro, comment, preuve)]. comment : « direct » (la page elle-même), « theme » (la page est ce goût), « createur » (qui l'a faite), « genre »
    (le goût qu'on en déduit). Une page qui n'est pas un goût ne donne rien."""
    if not eligible(page):
        return []
    qid, out = page["_id"], [(page["_id"], "direct", "")]
    named = BY_PAGE.get(qid, [])
    out += [(t, "theme", "") for t in named]
    if qid in NAMES:
        out += [(m, "createur", "") for m in NAMES[qid]["by"]] + [(t, "genre", "") for t in NAMES[qid]["tastes"] if t not in named]
    if named or qid in NAMES:
        return out
    text, kinds = sheet(page), [r for r in page.get("roles") or () if r in _OF_ROLE]
    found, more = words(text), set().union(*(_OF_ROLE[r][1] for r in kinds))
    known = dict.fromkeys([t for r in kinds for t in _OF_ROLE[r][0]] + (GENRES.get(qid) or []) + (of_film(page) if {"film", "serie"} & set(kinds) else []))
    out += [(t, "genre", "") for t in known]
    first = words(text.split(". ")[0])
    for taste, places in sorted(tastes_in(found).items(), key=lambda x: x[1][0]):
        # Dans la fiche d'un film ou d'un acteur, « rap » dit souvent l'histoire racontée, pas un goût : seule la première phrase compte.
        if taste in more and taste not in known and (not _FILMS & more or places[0][1] <= len(first)) and len(out) < 7:
            out.append((taste, "genre", _cite(text, found, *places[0])))
    if kinds and kinds[0] in ("film", "livre", "bd", "musique", "art", "serie"):
        makers = {}
        for i, end, (maker, plain) in _spot(found, _MAKERS):
            if plain and maker != qid and {w for w, _, _ in found[max(0, i - 3):i]} & _MADE_BY:
                makers.setdefault(maker, _cite(text, found, i, end))
        out += [(m, "createur", why) for m, why in makers.items()]
    return out


_MAKERS = _people({})
GENRES = {}             # {numéro d'un artiste : [goûts]}, d'après Wikidata (affinites.py le remplit en lisant musique.json)


def tastes_of(one: str) -> list:
    """Les goûts d'une page du lexique, d'un artiste ou d'un goût. Le reste n'en a pas."""
    return (NAMES.get(one) or {}).get("tastes") or GENRES.get(one) or ([one] if one in TASTES else [])
