"""Ce que les œuvres de MyIA ont en commun : un film, un livre, un épisode à écouter.

Une œuvre et ses offres sont deux choses. L'œuvre a un titre, des auteurs, des goûts (near) ; elle est classée une fois. Ses offres disent comment y accéder
(offers) : une séance ce soir, un replay jusqu'au 28 janvier, un exemplaire en bibliothèque. Une limite écarte une offre ; l'œuvre reste tant qu'une offre convient.

    seance         au cinéma : un jour, une heure, une salle, une version, un lien
    replay         en ligne, chez le diffuseur : une durée, une date de fin, un lien
    diffusion_tv   à la télévision : un jour et une heure
    episode_audio  à écouter chez l'éditeur : une durée, un lien
    edition        un livre publié : l'éditeur, l'année, le nombre de pages, et la notice de la bibliothèque
    pret           un exemplaire à emprunter dans les bibliothèques de Paris

« Déjà vu » porte sur l'œuvre (identity) : le film disparaît du cinéma et de la télévision, le roman dont il est tiré reste.

Rien ici ne parle de personne : ces catalogues sont les mêmes pour tous.
"""
from __future__ import annotations

import math
import re

from . import reperes, sorties

# Les genres de Wikidata et le goût du lexique qu'ils disent. Un genre absent d'ici n'est pas lu : aucun ne parle d'opinion, d'origine ou d'orientation.
_GENRES = {
    "comedie": "Q157443 Q5778924 Q859369 Q40831 Q860626 Q2421031 Q663106 Q959583", "drame": "Q130232 Q859369 Q21010853 Q25372", "amour": "Q1054574 Q860626", "western": "Q172980 Q1410171",
    "aventure": "Q319221 Q188473 Q652256 Q1788980 Q1033891 Q2137852", "epouvante": "Q200092 Q853630 Q3072049", "imaginaire": "Q471839 Q24925 Q20656232 Q157394 Q1535153 Q20443008 Q3072039 Q5967378",
    "polar": "Q959790 Q113485322 Q185867 Q7444356 Q2484376 Q2297927 Q496523 Q19367312 Q208505 Q182015 Q622548", "documentaire": "Q93204", "animation": "Q202866 Q581714 Q11425 Q17517379 Q29168811",
    "manga": "Q1107 Q220898", "musical": "Q842256 Q2743", "histoire": "Q17013749", "humains": "Q645928 Q3072043", "litterature": "Q52162262 Q52207399"}
GENRES = {}
for _taste, _ids in _GENRES.items():
    for _q in _ids.split():
        GENRES.setdefault(_q, []).append(_taste)
FAMILY = {"Q2143665", "Q1361932"}                       # pour les enfants, en famille
# Le pays d'un film, quand il dit un goût : le cinéma japonais, le cinéma d'Afrique. Les autres pays ne disent rien.
LANDS = {q: taste for taste, ids in {"japon": "Q17", "asie": "Q884 Q148 Q668 Q865 Q8646 Q869 Q881 Q928 Q252", "mediterranee": "Q1028 Q262 Q948 Q79 Q822 Q43", "afriques": "Q1041 Q912 Q965 Q1009 Q1008 Q1033 Q258 Q1019",
                                     "ameriques": "Q155 Q96 Q414 Q298 Q419 Q739 Q241 Q77 Q750"}.items() for q in ids.split()}
_FILM = {"Q11424", "Q506240", "Q24862", "Q202866", "Q93204", "Q29168811", "Q17517379", "Q18011172", "Q24869", "Q20650540", "Q226730", "Q848512", "Q336144", "Q1361932", "Q52162262", "Q663106", "Q28968511"}
_SERIES = {"Q5398426", "Q1259759", "Q526877", "Q581714", "Q63952888", "Q117467246", "Q21191270", "Q3464665", "Q1366112", "Q15416", "Q21188110", "Q1261214", "Q117467240", "Q113671041"}


def claims(entity: dict, prop: str) -> list:
    """Les numéros que Wikidata donne pour une propriété, les plus sûrs d'abord."""
    rows = [c for c in (entity.get("claims") or {}).get(prop) or () if c.get("rank") != "deprecated" and (c.get("mainsnak") or {}).get("snaktype") == "value"]
    rows.sort(key=lambda c: c.get("rank") != "preferred")
    return [(c["mainsnak"]["datavalue"]["value"] or {}) for c in rows]


def film_facts(entity: dict) -> dict:
    """Ce que Wikidata sait d'un film ou d'une série : {"id", "kind", "year", "minutes", "genres", "real", "cast", "land", "from", "about", "tmdb", "imdb"}. Vide si ce n'en est pas un."""
    ids = lambda prop: [v["id"] for v in claims(entity, prop) if isinstance(v, dict) and v.get("id")]
    kinds = set(ids("P31"))
    kind = "serie" if kinds & _SERIES else "film" if kinds & _FILM else ""
    if not kind:
        return {}
    genres = list(dict.fromkeys(ids("P136") + sorted(k for k in kinds if k in GENRES or k in FAMILY)))
    years = sorted(int(v["time"][1:5]) for v in claims(entity, "P577") + claims(entity, "P580") if isinstance(v, dict) and re.match(r"\+\d{4}", v.get("time") or ""))
    lasts = [round(float(v["amount"])) for v in claims(entity, "P2047") if isinstance(v, dict) and v.get("unit", "").endswith("Q7727")]
    return {"id": entity.get("id"), "kind": kind, "year": years[0] if years else 0, "minutes": lasts[0] if lasts else 0, "genres": genres[:12],
            "real": ids("P57")[:4], "cast": ids("P161")[:12], "land": ids("P495")[:3], "from": ids("P144")[:3], "about": ids("P921")[:4], 
            "tmdb": next((v for v in claims(entity, "P4947") if isinstance(v, str)), ""), "imdb": next((v for v in claims(entity, "P345") if isinstance(v, str)), "")}


def tastes(genres) -> list:
    """Les goûts que disent des genres de Wikidata."""
    return list(dict.fromkeys(t for g in genres for t in GENRES.get(g, ())))


# ---------------------------------------------------------------- les liens d'une œuvre

# D'où vient un lien, en une lettre : c'est ainsi que les grands catalogues les gardent (« peinture:r Q480:n »). (rôle, ce qui le prouve, qui le dit)
CODES = {"r": ("theme", "rayon", "source"), "g": ("theme", "genre", "source"), "t": ("theme", "", "titre"), "s": ("theme", "", "chapeau"), "a": ("createur", "auteur", "source"), "n": ("sujet", "", "titre"),
         "f": ("sujet", "adaptation", "source"), "j": ("joue", "interprétation", "source"), "o": ("oeuvre", "Wikidata", "source"), "b": ("sujet", "sujet", "source"), "p": ("influence", "présentation", "texte"), "e": ("adapte", "adaptation", "source")}
_ACCENTS = str.maketrans("àâäáãåçéèêëíìîïñóòôöõúùûüýÿ’-«»\"", "aaaaaaceeeeiiiinooooouuuuyy'    ")
_SPLIT = re.compile(r"[^a-z0-9]+")


def flat(text: str) -> str:
    """Un texte sans accent ni ponctuation, entre deux espaces : de quoi y chercher un nom entier, vite."""
    return " %s " % _SPLIT.sub(" ", (text or "").lower().replace("œ", "oe").replace("æ", "ae").translate(_ACCENTS)).strip()


def pack(links) -> str:
    """[(goût ou numéro, lettre)] : « peinture:r Q480:n ». Un seul lien par goût, le plus direct."""
    best = {}
    for to, code in links:
        near = reperes.NEAR.get(CODES[code][0], reperes.THEME)
        if to not in best or near > best[to][0]:
            best[to] = (near, code)
    return " ".join("%s:%s" % (to, code) for to, (_, code) in best.items())


def unpack(text: str, title: str) -> dict:
    out = {}
    for piece in text.split():
        to, _, code = piece.partition(":")
        role, why, by = CODES[code]
        out[to] = {"to": to, "role": role, "sure": True, "why": why or title[:140], "by": by}
    return out


# Ce dont parle un documentaire ou une émission, quand le lexique ne le voit pas : ces mots-là ne suffiraient pas pour une sortie (« Restaurant du Loup »).
SUBJECTS = [(taste, re.compile(r"\b(?:%s)\b" % words, re.I)) for taste, words in (
    ("animaux", r"oiseaux?|colibris?|jaguars?|baleines?|requins?|loups?|renardes?|renards?|ours|panth[èe]res?|[ée]l[ée]phants?|abeilles?|insectes?|singes?|f[ée]lins?|manchots?|dauphins?|rapaces?|gorilles?|tigres?|lions?|chevaux|faune"),
    ("nature", r"for[êe]ts?|nature|sauvages?|montagnes?|volcans?|d[ée]serts?|jungles?|savanes?|amazonie|glaciers?|arctique|antarctique|arbres?|jardins?|parcs? nationa(?:l|ux)"),
    ("mer", r"oc[ée]ans?|m[ée]diterran[ée]e|r[ée]cifs?|plong[ée]es?|marins?|[îi]les?|abysses?"), ("cuisine", r"cuisines?|gourmand\w*|terroirs?|recettes?|fromages?|chocolat|saveurs?|gastronomie|banquets?"),
    ("espace", r"galaxies?|cosmos|plan[èe]tes?|big bang|trous? noirs?|astronautes?|syst[èe]me solaire|astrophysique"), ("antique", r"pharaons?|[ée]gypte|rome|(?:empire|[ée]poque|art|arm[ée]e|soldat|monde) romaine?s?|les romains|pomp[ée]i|gladiateurs?|grecs?|gr[èe]ce antique|gaulois|arch[ée]olog\w*|vikings?"),
    ("medieval", r"moyen [âa]ge|cath[ée]drales?|chevaliers?|ch[âa]teau fort|croisades?"), ("sciences", r"scien\w+|physique|math[ée]mati\w+|biologie|cerveau|chimie|quantique|neurones?|[ée]volution des esp[èe]ces|darwin|einstein|marie curie"),
    ("prehistoire", r"dinosaures?|pr[ée]histoire|n[ée]andertal\w*|mammouths?|fossiles?"), ("numerique", r"intelligence artificielle|algorithmes?|robots?|num[ée]rique|internet"),
    ("photo", r"photographes?|photographie"), ("peinture", r"peintres?|peinture|tableaux?|impressionnistes?|mus[ée]e du louvre"), ("architecture", r"architectes?|architecture|b[âa]timents?|gratte[- ]ciel|palais|ch[âa]teaux?|versailles"),
    ("histoire", r"histoire|empires?|roi|reine|si[èe]cles?|renaissance"), ("litterature", r"[ée]crivains?|[ée]crivaines?|romans?|romanciers?|romanci[èe]res?|litt[ée]ra\w+|po[èe]tes?"),
    ("classique", r"orchestre|philharmoni\w+|symphoni\w+|mozart|beethoven|bach|chopin|schubert|ravel|debussy|verdi|wagner|mahler|berliner"), ("danse", r"ballets?|chor[ée]graph\w+|lac des cygnes|casse[- ]noisette"),
    ("opera", r"op[ée]ra|soprano|t[ée]nor"), ("jazz", r"jazz"), ("japon", r"japon\w*|tokyo|kyoto|samoura[ïi]s?"), ("afriques", r"afri\w+|s[ée]n[ée]gal|mali|[ée]thiopie|congo"), ("asie", r"chine|chinois\w*|cor[ée]e|inde|indiens?|vietnam|himalaya|tibet"),
    ("ameriques", r"br[ée]sil|mexique|cuba|argentine|p[ée]rou|colombie|andes|antilles|guyane"), ("cinema", r"cin[ée]ma|cin[ée]astes?|hollywood"), ("theatre", r"th[ée][âa]tre|moli[èe]re|shakespeare"), ("mode", r"haute couture|couturiers?|(?:la|de) mode(?! d.emploi| de )"))]


def subjects(text: str) -> list:
    """Les goûts que dit le titre d'un documentaire ou d'un épisode."""
    return [taste for taste, pattern in SUBJECTS if pattern.search(text)]


def told(title: str, sub: str = "", wide: bool = False, author: str = "") -> list:
    """[(goût ou numéro, lettre)] : ce que disent un titre et un sous-titre. wide : un documentaire, une émission, un essai."""
    out = []
    for code, text in (("t", title), ("s", sub)):
        out += [(taste, code) for taste in reperes.tastes_in(reperes.words(text), code == "t")]
        out += [(taste, code) for taste in subjects(text)] if wide else []
    return out + names(title, sub, wide, author)


def names(title: str, sub: str = "", wide: bool = False, author: str = "") -> list:
    """Les artistes et les œuvres du lexique que nomment un titre et un sous-titre. Un livre sur Nina Simone parle de jazz : un artiste nommé apporte ses goûts."""
    out, there, whole = [], flat(title + " . " + sub), flat(title)
    named = [qid for qid, who in reperes.NAMES.items() for name in _full(qid, who) if name in there and (name == whole or _sure(name, who) or _made(who, there))]
    for qid in dict.fromkeys(named + _surnames(title, author, wide)):
        out.append((qid, "n"))
        if reperes.NAMES[qid]["kind"] != "oeuvre":
            out += [(taste, "t") for n, taste in enumerate(reperes.NAMES[qid]["tastes"]) if not n or taste not in ("opera", "piano", "danse", "jazz")]
    return out


# Des noms de famille qui veulent aussi dire autre chose : seuls, ils ne désignent personne.
_AMBIGUOUS = set("requiem bolero django goldman carmen nadar marley wagner corneille faure".split())
_LONE = {w: q for q, who in reperes.NAMES.items() for w in [reperes.key(who["title"]), *who["words"]] if " " not in w and w not in who["doubt"] and w not in _AMBIGUOUS}
_TOKEN = re.compile(r"[^\W\d_]+")


def _sure(name: str, who: dict) -> bool:
    """« L'odyssée des fourmis », « Les quatre saisons de Léon » : des titres d'œuvres qui sont aussi des mots de tous les jours. Ceux-là, il faut que le titre soit
    exactement le même, ou que l'auteur soit nommé."""
    name = name.strip()
    return who["kind"] != "oeuvre" or name not in who["doubt"] and name != "les quatre saisons" and sum(len(w) > 2 for w in name.split()) > 1


def _made(who: dict, there: str) -> bool:
    """L'auteur de cette œuvre est-il nommé dans ce texte ?"""
    return any(" %s " % flat(reperes.NAMES[m]["title"]).split()[-1] in there for m in who["by"] if m in reperes.NAMES)


def _surnames(title: str, author: str, wide: bool) -> list:
    """« La Cinquième Symphonie de Beethoven », « Un été avec Proust », « Dalida » : un nom de famille seul suffit à désigner un artiste connu. Dans un roman ou un film,
    seulement s'il ouvre le titre et le remplit (« Kafka, le dernier été », pas « Kafka sur le rivage »). Un prénom ou un nom qui n'est pas le sien (« Brecht Evens »), non."""
    out, words, signed = [], list(_TOKEN.finditer(title)), flat(author).split()
    for i, found in enumerate(words):
        word = flat(found.group()).strip()
        qid = _LONE.get(word)
        if word == "darwin" and "cauchemar" in title:               # un film sur un lac, pas sur lui
            continue
        if not qid or not found.group()[0].isupper() or word in signed:
            continue
        first = flat(reperes.NAMES[qid]["title"]).split()
        stranger = lambda other, gap: gap == " " and other.group()[0].isupper() and flat(other.group()).strip() not in first and flat(other.group()).strip() not in _LONE
        if i + 1 < len(words) and stranger(words[i + 1], title[found.end():words[i + 1].start()]) or i > 1 and stranger(words[i - 1], title[words[i - 1].end():found.start()]):
            continue
        after = title[found.end():].lstrip()
        if wide or i == 0 and (not after or after[0] in ",:(-–"):
            out.append(qid)
    return out


def cited(text: str) -> list:
    """Les artistes et les œuvres du lexique que cite une présentation. Un nom d'un seul mot plein (« l'étranger ») peut vouloir dire autre chose : il n'est pas lu."""
    there = flat(text)
    return [qid for qid, who in reperes.NAMES.items() for name in _full(qid, who) if name in there and sum(len(w) > 2 for w in name.split()) > 1]


_full_names = {}


def _full(qid: str, who: dict) -> list:
    """Les noms de plusieurs mots d'un artiste ou d'une œuvre du lexique : un mot seul ne désigne personne à coup sûr."""
    if qid not in _full_names:
        _full_names[qid] = [n for n in {flat(who["title"]), *(flat(w) for w in who.get("words", ()))} if " " in n.strip() and len(n) > 8]
    return _full_names[qid]


def film_links(facts: dict) -> list:
    """[(goût ou numéro, lettre)] : ce que Wikidata dit d'un film : ses genres, ses auteurs, ses acteurs, l'œuvre dont il est tiré."""
    out = [(t, "g") for t in tastes(facts.get("genres") or ())] + ([(facts["id"], "o")] if facts.get("id") else [])
    out += [(q, "a") for q in facts.get("real") or ()] + [(q, "j") for q in (facts.get("cast") or ())[:8]]
    out += [(LANDS[q], "g") for q in facts.get("land") or () if q in LANDS]
    out += [("litterature", "e")] if facts.get("from") else []          # tiré d'un livre, quel qu'il soit : de quoi répondre à une envie de littérature, pas un goût
    for q in facts.get("from") or ():
        out += [(q, "f")] + [(m, "f") for m in (reperes.NAMES.get(q) or {}).get("by", ())]
    return out + [(q, "b") for q in facts.get("about") or () if q in reperes.NAMES or q in reperes.BY_PAGE]


# ---------------------------------------------------------------- composer une fiche

def identity(kind: str, title: str, who: str = "") -> str:
    """Le nom d'une œuvre, le même d'un catalogue à l'autre : son genre (film, livre…), son titre, et le nom de famille de qui l'a faite."""
    last = (reperes.key(who).split() or [""])[-1]
    return sorties._id("%s|%s|%s" % (kind, sorties.title_key(title), last))


def sheet(ref: str, src: str, form: str, title: str, url: str, links: dict, offers: list, **more) -> dict:
    """La forme commune de toutes les fiches qui ne sont pas des sorties. links : {goût ou numéro: lien} (unpack). more : sub, author, by (l'émission), minutes,
    year, tkey, group, names ({nom simplifié: rôle}), quiet (pas proposée d'elle-même)…"""
    near = {to: reperes.NEAR.get(x["role"], reperes.THEME) for to, x in links.items()}
    offer = {"_id": ref, "src": src, "form": form, "title": title, "lead": "", "url": url, "tags": [], "days": {}, "price": {}, "offers": offers, "near": near, "why": links, "names": {}, **more}
    offer.setdefault("tkey", identity(form, title, more.get("author") or ""))
    offer["work"] = "w:" + offer["tkey"]
    offer.setdefault("group", offer["work"])
    offer.setdefault("leave", offer["group"] if offer["group"][:2] == "s:" else offer["work"])          # « autre idée » : un cours ou une série s'en va en entier, pas un auteur
    return offer


RARE = 20               # un goût présent dans une fiche sur vingt, ou moins, compte entièrement


def rarity(count: dict, total: int) -> dict:
    """{goût: ce qu'il vaut dans ce catalogue} : 1 s'il y est rare, de moins en moins quand il est partout, 0 s'il est dans plus de la moitié des fiches.
    « Littérature » ne distingue rien parmi des romans, « polar » si. Un nom compte toujours entièrement."""
    return {to: 0.0 if n * 2 > total else min(1.0, math.log(total / n) / math.log(RARE)) for to, n in count.items() if to in reperes.TASTES and n}


def attach(offers: list, names: list) -> list:
    """Relie des fiches aux pages que la personne a citées, par leur nom entier. names : [(numéro, nom simplifié, genre)]. La fiche partagée n'est pas touchée :
    c'est une copie qui reçoit le lien."""
    if not names:
        return offers
    out = []
    for o in offers:
        more = {}
        for qid, name, kind in names:
            if qid not in o["near"]:
                role = o["names"].get(name) or named_in(o, name, kind)
                if role:
                    more[qid] = role
        out.append(with_links(o, more) if more else o)
    return out


def named_in(o: dict, name: str, kind: str) -> str:
    """« oeuvre » : c'est elle ; « sujet » : son titre la nomme, ou c'est un film tiré d'un livre du même titre."""
    if "_said" not in o:
        o["_said"], o["_name"] = flat(o["title"] + " . " + (o.get("sub") or "")), flat(o["title"])
    if o["_name"] == name:
        return "oeuvre" if kind == KIND.get(o["form"], o["form"]) else "sujet"
    return "sujet" if " " in name.strip() and len(name) > 8 and name in o["_said"] else ""


# Le genre d'une page d'Opidia et celui d'une fiche : un roman noté est le même livre, pas le même film.
KIND = {"roman": "livre", "lettres": "livre", "nouvelles": "livre", "poemes": "livre", "piece": "livre", "essai": "livre", "album": "livre", "manga": "livre", "nouveau": "film", "affiche": "film", "reprise": "film", "audio": "livre"}


def with_links(o: dict, more: dict) -> dict:
    fresh = {k: v for k, v in o.items() if k not in ("_near", "_set", "_full", "_proof", "_core")}
    fresh["near"] = {**o["near"], **{to: reperes.NEAR[role] for to, role in more.items()}}
    fresh["why"] = {**o["why"], **{to: {"to": to, "role": role, "sure": True, "why": o["title"][:140] if role in ("sujet", "oeuvre") else "nom", "by": "titre" if role in ("sujet", "oeuvre") else "source"} for to, role in more.items()}}
    return fresh


# ---------------------------------------------------------------- ce qui n'est pas proposé de soi-même

_TENDER = re.compile(
    r"\b(?:politi\w*|[ée]lection\w*|pr[ée]sidentielle\w*|pr[ée]sident\w*|gouvernement\w*|ministre\w*|parlement\w*|d[ée]put[ée]\w*|s[ée]nat\w*|macron\w*|le pen|m[ée]lenchon|trump\w*|poutine|netanyahou|"
    r"droite|gauche|fascis\w*|nazi\w*|hitler\w*|commun(?:isme|iste)\w*|capitalis\w*|lib[ée]ralisme|populis\w*|extr[êe]m\w*|r[ée]volution\w*|dictat\w*|d[ée]mocrati\w*|souverain\w*|colon(?:ial|is)\w*|"
    r"guerre\w*|g[ée]nocid\w*|shoah|auschwitz|holocauste|terroris\w*|attentat\w*|jihad\w*|djihad\w*|massacre\w*|ukrain\w*|russie|gaza|palestin\w*|isra[ëe]l\w*|syrie\w*|iran\w*|afghan\w*|"
    r"religi\w*|dieu\w*|islam\w*|musulman\w*|coran\w*|chr[ée]tien\w*|catholi\w*|protestant\w*|juda[ïi]\w*|juifs?|juives?|antis[ée]mit\w*|bible|[ée]vangile\w*|[ée]glise\w*|pape|pri[èe]re\w*|sect(?:e|es|aire)|la[ïi]cit[ée]\w*|spirituel\w*|"
    r"sex\w*|porno\w*|prostitu\w*|viols?|viol[ée]e?s?|incest\w*|p[ée]docrimin\w*|[ée]roti\w*|f[ée]mini\w*|genre|homosexu\w*|lesbien\w*|gays?|trans(?:genre|sexu\w*|identit\w*)|lgbt\w*|"
    r"cancer\w*|suicid\w*|d[ée]pressi\w*|autis\w*|hyperacti\w*|tdah|schizophr\w*|maladi\w*|m[ée]dical\w*|m[ée]decin\w*|sant[ée]|psychiatr\w*|psychanaly\w*|psycho\w*|drogu\w*|alcool\w*|addict\w*|vaccin\w*|covid|pand[ée]mi\w*|avortement|euthanasi\w*|"
    r"raci\w*|migra\w*|immigr\w*|r[ée]fugi[ée]\w*|exil\w*|esclav\w*|banlieue\w*|ch[ôo]m\w*|pauvret[ée]|syndica\w*|gr[èe]ve\w*|police|polici[eè]res? (?:viol|brutal)\w*|prison\w*|crime de|empoisonn\w*|meurtre\w*|assassin\w*|f[ée]minicide\w*|mort(?:s|e|es)?|pens[ée]e blanche|privil[èe]ge blanc)(?!\w)", re.I)


def tender(text: str) -> bool:
    """Ce titre parle-t-il de politique, de religion, de santé, de sexualité ou de violence ? MyIA ne propose pas d'elle-même ce qui en parle ; un livre reste
    trouvable par qui cherche ce sujet."""
    return bool(_TENDER.search(text or ""))
