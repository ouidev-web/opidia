"""Met en place le manifeste du site :  python3 tools/manifeste.py chemin/vers/Manifeste.html

Le manifeste est un document complet, fourni tel quel : un seul fichier HTML, avec
son sommaire, ses longueurs de lecture, ses références et son script. Il devient web/manifeste.html.
Son texte, sa mise en page et son script ne sont pas touchés.

Trois raccords seulement avec le site (fonction raccords, reprise par tools/conditions.py) :
  - le logo de l'en-tête ramène à l'accueil du site (il remontait en haut du document) ;
  - l'icône de l'onglet, l'adresse de référence et l'aperçu du lien partagé (titre, description, image) ;
  - le mode clair ou sombre choisi avec le bouton du site est repris (sinon : le réglage de l'appareil).
Et une réparation : un lien de référence mort est remplacé par l'adresse de la même source qui répond
(table REPAIRS). Le texte de la référence, lui, ne change pas.
Et, si le document ne les a pas encore, son nom sous le dernier mot puis sa dédicace (AUTHOR, DEDICATION).
Et ce qui est retiré (table REMOVED) : le paragraphe part, rien d'autre ne bouge.
Et ce qui est changé (table CHANGED) : le passage exact est remplacé, rien d'autre ne bouge.
Et ce qui est ajouté (ADDED) : des passages, chacun une fois par lecture, juste avant un repère du document.
Et les numéros des lignes du code que le manifeste cite : ceux du code d'aujourd'hui (CITED, CITED_CODE).

Avant d'écrire, le fichier est contrôlé. L'outil s'arrête, sans rien écrire, si le document charge
quelque chose depuis un autre site, si son script fait autre chose qu'animer la page, si un élément
que le script cherche n'existe pas ou si un lien interne ne mène nulle part.

À relancer à chaque nouvelle version du manifeste. Le site y mène par des liens vers manifeste.html.
"""
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, "web", "manifeste.html")
SITE = "https://opidia.org"

# Liens morts trouvés dans le document fourni (contrôle du 20 décembre 2026) -> l'adresse de la même source qui répond.
# À retirer quand le document d'origine est corrigé : l'outil dit alors que la réparation ne sert plus.
REPAIRS = {
    # note 15 : Jack Dorsey, « The Birth of Twitter », Stanford (Entrepreneurial Thought Leaders), 9 février 2011
    "https://stvp.stanford.edu/wp-content/uploads/sites/3/2024/09/the-birth-of-twitter-transcript.pdf":
        "https://stvp.stanford.edu/av/birth-twitter",
}
# Retiré le 22 décembre 2026. La web app montre la répartition à qui ouvre un sujet, même avant sa note :
# la promesse n'était pas tenue. Le paragraphe entier part, dans la lecture de 45 minutes, la seule qui l'a.
# Le document d'origine n'est pas modifié : le retrait est refait à chaque mise en place. Quand une nouvelle
# version du document n'a plus ce paragraphe, l'outil le dit, et la ligne peut partir d'ici.
REMOVED = (
    "<p>Voilà pourquoi nous voulons que chacun puisse se prononcer avant de voir la répartition des avis.</p>",
)
# Changé le 24 décembre 2026, dans les trois lectures. Le passage d'origine, puis le nouveau, du plus
# long au plus court. Le document d'origine n'est pas modifié. Quand une nouvelle version n'a plus un passage, l'outil le dit.
_TIKTOK = "<p>Bien sûr, j’aimerais qu’un jour on associe Opidia à la France comme on associe TikTok à la Chine ou Telegram à la Russie.</p>\n"
_CINEMA = "i nous avions un milliard d’utilisateurs et qu’un cinéma pouvait acheter le conseil que vous donne MyIA, j’aurais échoué."
_BET = " Car notre pari, c’est aussi\u00a0: autant de mondes que de personnes. Des mondes qui peuvent s’unir comme se séparer, selon les sujets.</p>"
_DOOR = "Votre avis lui a ouvert la porte du mien."
CHANGED = (
    (_TIKTOK + "<p>Mais s" + _CINEMA + "</p>", "<p>S" + _CINEMA + _BET),                                   # 15 minutes
    (_TIKTOK + "<p>Mais je sais aussi à quoi ressemblerait un échec.", "<p>Je sais aussi à quoi ressemblerait un échec."),   # 45 minutes
    (_TIKTOK, "<p>S" + _CINEMA + _BET + "\n"),                                                             # 6 minutes
    (_DOOR + "</p>", _DOOR + " Ces mondes peuvent s’unir comme se séparer, selon les sujets.</p>"),          # 45 minutes, « Huit mondes, une chanson »
)
# Ajoutés le 24 décembre 2026. Pour chacun : un mot du passage (s'il est déjà dans le document, on n'ajoute rien), ce dont il parle,
# le passage, puis les trois repères. Le premier est au futur : l'évolution des avis est dans server/topics.py (history). Le second
# cite un post public, traduit de l'anglais, avec sa date en France et son adresse.
ADDED = ((
    "Will Smith", "l'évolution des avis",
    "<p>En mars 2022, Will Smith gifle Chris Rock en pleine cérémonie des Oscars. Que pensaient les gens des deux, avant et après\u00a0? "
    "Le lendemain\u00a0? Et un mois plus tard\u00a0? Sur Opidia, vous pourrez retrouver l’avis des participants à un instant T et suivre son "
    "évolution sur un jour, une semaine, un mois ou une année.</p>\n"
    "<p>Pas besoin d’un commentateur pour se faire un avis. <strong>Il faut se fier à son jugement, sans refuser de le questionner.</strong></p>\n",
    ("<p>Ensemble, vous choisirez les articles de presse qui méritent la Une. C’est ainsi",      # 6 minutes, « L'avis que je viens d'effacer »
     '<h3 id="v15-compter-2">Le dernier bus</h3>',                                 # 15 minutes, « Du jugement individuel au jugement majoritaire »
     '<h3 id="v45-voix-6">La phrase qu’on a coupée</h3>'),                         # 45 minutes, après « Une opinion peut évoluer »
), (
    "Brian Chesky", "l'IA et le jugement",
    "<p>Le 23 décembre 2026, Brian Chesky, cofondateur d’Airbnb, s’est demandé "
    '<a href="https://x.com/bchesky/status/2135588348307853579" target="_blank" rel="noopener noreferrer">sur X</a> '
    "ce qui se passerait si l’IA devenait «\u00a0meilleure que les humains, pas seulement pour exécuter, mais aussi pour juger\u00a0». "
    "Il ne sait pas, écrit-il, si cela arrivera, ni quand.</p>\n"
    "<p>Nous pensons que l’IA dépassera un jour l’humain en jugement. <strong>L’humain, lui, doit garder la souveraineté du sien.</strong> "
    "Une IA pourra juger mieux que moi. Cela ne lui donnera pas le droit de juger à ma place.</p>\n",
    ('<h3 id="v5-faire">', '<h3 id="v15-faire">',                                   # 6 et 15 minutes, avant « Que faire ? »
     "<p>Vous avez été 28 à aimer cette publication. Merci. Ce chiffre ne me dit pas"),   # 45 minutes, après « pourquoi j'en ai changé »
))
# Les lignes du code que le manifeste cite, dans la note « La délégation et les budgets de publication… ». Le document
# donne les numéros d'une version passée ; or le code bouge à chaque version.
# L'outil remet à chaque mise en place les numéros du code
# d'aujourd'hui. Seuls les chiffres changent, pas un mot de la note. Chaque passage du code est retrouvé par le début
# de sa première et de sa dernière ligne ; s'il manque, l'outil s'arrête. Un test (Delivery, dans tests/test_api.py)
# vérifie que la page installée cite les bonnes lignes : s'il échoue, le code a bougé, relancer l'outil.
SPACE = "[ \u00a0\u202f]"
CITED = re.compile((r"\(server/standing\.py, lignes (\d+) à (\d+) et (\d+) à (\d+)\)\. "
                    r"Le calcul du score figure dans server/posts\.py, lignes (\d+) à (\d+)\.").replace(" ", SPACE))
CITED_CODE = (      # le fichier, le début de la première ligne du passage, le début de la dernière
    ("server/standing.py", "# statut :", "REPLIES ="),                              # ce que chaque statut peut écrire, ce que coûte une voix donnée
    ("server/standing.py", "line = lines.get(section) or {}", '"blogs": _left('),  # le solde de la semaine (balance)
    ("server/posts.py", "def _refresh_score(", "return recount("),                 # le score d'un article : les ▲ moins les ▼
)
# Sur Opidia on « note », on ne « vote » pas. La version du 22 décembre
# (« La souveraineté du jugement », trois lectures) le fait déjà : la table de corrections n'a plus servi.
# L'outil affiche à la place chaque emploi de « vote » et « voter », pour qu'on les relise : « voter » reste juste
# pour une élection, une étude faite ailleurs, le « vote stratégique » et « La vérité, elle, ne se vote pas ».
VOTE = re.compile(r"\b[Vv]ot(?:e|es|er|é|ée|és|ées|ant|ants|ent|ons|ez|ait|aient)\b")
# Le nom de l'auteur sous le dernier mot, puis sa dédicace. Ajoutés seulement si le document ne les a pas déjà ; le nom va
# aussi dans l'en-tête de la page (<meta name="author">), là où les moteurs de recherche et les IA le cherchent.
AUTHOR = "Badr EL MOUJTAHID"
DEDICATION = "À l’enfant que j’étais, à mes neveux et à tous les enfants du monde."
UNSIGNED = '<p class="author">Le fondateur d’Opidia</p>'
SIGNED = '<p class="author">%s, fondateur d’Opidia</p><p class="dedicace">%s</p>' % (AUTHOR, DEDICATION)
DEDICATION_CSS = ("\n/* La dédicace : sous la signature, dans le caractère du texte */\n"
                  ".finale p.dedicace,.more .finale p.dedicace{font:italic 400 1.14rem/1.5 var(--book);"
                  "color:var(--body);margin:1.9em 0 0;text-wrap:balance}\n")
LOGO = '<a href="#haut" class="brand" aria-label="Opidia, début du manifeste">'
# Ce qu'un script qui ne fait qu'animer la page n'utilise pas
FORBIDDEN_JS = ("fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource", "eval(",
                "new Function", "import(", "document.cookie", "localStorage", "sessionStorage",
                "indexedDB", "postMessage", "document.write", ".src=", ".src =", "location.href=",
                "location.assign", "window.open")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
        "track", "wbr"}


class Page(HTMLParser):
    """Relève les identifiants, les liens, ce qui est chargé et le nombre de mots."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.links, self.loaded, self.problems = [], [], [], []
        self.words, self.skip = 0, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "a" and a.get("href") is not None:
            self.links.append(a["href"])
        for name in ("src", "srcset", "data", "poster", "action", "formaction"):
            if a.get(name):
                self.loaded.append("<%s %s=%r>" % (tag, name, a[name]))
        if tag == "link":
            self.loaded.append("<link rel=%r href=%r>" % (a.get("rel"), a.get("href")))
        if tag in ("iframe", "object", "embed", "form", "base", "frame"):
            self.problems.append("balise <%s>" % tag)
        if tag == "meta" and (a.get("http-equiv") or "").lower() == "refresh":
            self.problems.append("redirection automatique (<meta http-equiv=refresh>)")
        for name in a:
            if name.startswith("on"):
                self.problems.append("attribut %s sur <%s>" % (name, tag))
        if (a.get("href") or "").strip().lower().startswith(("javascript:", "data:")):
            self.problems.append("lien %r" % a["href"][:40])
        if tag in ("script", "style"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)

    def handle_data(self, data):
        if not self.skip:
            self.words += len(data.split())


def stop(message):
    sys.exit("Document non mis en place : " + message)


def one(text, old, new, what):
    """Un raccord : le texte à remplacer doit exister une fois, sinon le document a changé de forme."""
    if text.count(old) != 1:
        stop("raccord « %s » impossible (%d fois dans le document, attendu 1). "
             "Le document a changé de forme : adapter l'outil." % (what, text.count(old)))
    return text.replace(old, new)


def check(source, scripts_allowed=1):
    """Contrôle un document fourni. Rend la page analysée ; s'arrête au moindre problème."""
    page = Page()
    page.feed(source)
    page.close()
    problems = list(page.problems)

    # Rien de chargé depuis ailleurs : pas d'image, de feuille de style, de police ni de script extérieurs
    problems += ["charge " + item for item in page.loaded]
    for css in re.findall(r"<style[^>]*>(.*?)</style>", source, re.S | re.I):
        if re.search(r"@import|url\s*\(", css, re.I):
            problems.append("la feuille de style charge un fichier (@import ou url())")
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", source, re.S | re.I)
    if len(scripts) > scripts_allowed:
        problems.append("%d scripts (au plus %d, dans la page)" % (len(scripts), scripts_allowed))
    ids = set(page.ids)
    for attrs, code in scripts:
        if "src" in attrs.lower():
            problems.append("script chargé depuis un fichier")
        problems += ["le script utilise %s" % word.strip() for word in FORBIDDEN_JS if word in code]
        # Ce que le script va chercher dans la page doit y être
        wanted = {a or b for a, b in re.findall(
            r"""getElementById\(\s*['"]([\w-]+)['"]|(?:one|querySelector)\(\s*['"]#([\w-]+)['"]""", code)}
        problems += ["le script cherche #%s, absent de la page" % w for w in sorted(wanted) if w not in ids]

    # Les liens internes mènent quelque part, et aucun identifiant n'est en double
    problems += ["identifiant en double : " + i for i in sorted(ids) if page.ids.count(i) > 1]
    problems += ["lien interne sans cible : " + href for href in sorted(set(page.links))
                 if href.startswith("#") and len(href) > 1 and href[1:] not in ids]
    if problems:
        stop("le document ne passe pas le contrôle.\n  - " + "\n  - ".join(problems))
    return page


def meta(source, name):
    found = re.search(r'<meta name="%s" content="([^"]*)"' % name, source)
    return found.group(1) if found else ""


def variables(block):
    """Les couleurs (--nom:#valeur) d'une règle CSS, dans l'ordre."""
    return re.findall(r"(--[a-z-]+)\s*:\s*(#[0-9a-fA-F]{3,8})", block)


def raccords(source, name, kind, logo, extra_css="", author=True):
    """Les raccords avec le site, communs aux documents : logo, onglet, partage, mode clair ou sombre."""
    title = re.search(r"<title>(.*?)</title>", source, re.S)
    if not title:
        stop("le document n'a pas de titre (<title>).")
    title, about = title.group(1).strip(), meta(source, "description")

    # 1. Le logo ramène à l'accueil du site
    out = one(source, logo, re.sub(r'href="[^"]*"', 'href="./"', logo, 1)
              .replace(re.search(r'aria-label="[^"]*"', logo).group(0), 'aria-label="Opidia, accueil du site"'),
              "logo de l'en-tête")

    # 2. Onglet, adresse de référence, aperçu du lien partagé ; 3. le mode clair ou sombre du site
    head = "".join((
        '<meta name="author" content="%s">' % AUTHOR if author and '<meta name="author"' not in source else "",
        '<link rel="canonical" href="%s/%s">' % (SITE, name),
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">',
        '<meta property="og:type" content="%s">' % kind,
        '<meta property="og:site_name" content="Opidia">',
        '<meta property="og:url" content="%s/%s">' % (SITE, name),
        '<meta property="og:title" content="%s">' % title,
        '<meta property="og:description" content="%s">' % about if about else "",
        '<meta property="og:image" content="%s/partage.png">' % SITE,
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:locale" content="fr_FR">',
        '<meta name="twitter:card" content="summary_large_image">',
    ))
    theme_css = ""
    light = re.search(r":root\{([^}]*)\}", source)
    dark = re.search(r"@media\s*\(prefers-color-scheme:\s*dark\)\s*\{\s*:root\{([^}]*)\}", source)
    if light and dark and variables(light.group(1)) and variables(dark.group(1)):
        head += ("<script>/* Le mode clair ou sombre choisi avec le bouton du site ; sinon, le réglage de l'appareil */"
                 "(function(){var t=null;try{t=localStorage.getItem('opidia-theme')}catch(e){}"
                 "if(t==='light'||t==='dark')document.documentElement.setAttribute('data-theme',t)})();</script>")
        rule = lambda mode, block: ':root[data-theme="%s"]{color-scheme:%s;%s}' % (
            mode, mode, ";".join("%s:%s" % pair for pair in variables(block.group(1))))
        theme_css = ("\n/* Raccord avec le site : le mode choisi avec son bouton passe avant le réglage de l'appareil */\n"
                     "@media screen{%s\n%s}\n" % (rule("light", light), rule("dark", dark)))
    else:
        print("  (couleurs du mode sombre non trouvées : la page suivra seulement le réglage de l'appareil)")
    # À la fin de l'en-tête, après les styles du document : le choix du site passe avant le réglage de l'appareil
    style = "<style>%s</style>" % (theme_css + extra_css) if theme_css or extra_css else ""
    return one(out, "</head>", head + style + "</head>", "fin de l'en-tête")


def stamp(out, origin, tool):
    note = ("<!-- Document d'origine : %s, mis en place par %s.\n"
            "     Ne pas le corriger ici : modifier le document d'origine, puis relancer l'outil. -->\n")
    doctype = re.match(r"<!doctype html>", out, re.I)
    if not doctype:
        stop("le document ne commence pas par <!doctype html>.")
    return out[:doctype.end()] + "\n" + note % (origin, tool) + out[doctype.end():].lstrip("\n")


def cited_lines():
    """Où sont aujourd'hui, dans le code, les passages que le manifeste cite : six numéros, dans l'ordre de la note."""
    numbers = []
    for path, first, last in CITED_CODE:
        with open(os.path.join(ROOT, *path.split("/")), encoding="utf-8") as handle:
            lines = [line.strip() for line in handle.read().split("\n")]
        starts = [i for i, line in enumerate(lines, 1) if line.startswith(first)]
        ends = [i for i, line in enumerate(lines, 1) if starts and i >= starts[0] and line.startswith(last)]
        if len(starts) != 1 or not ends:
            stop("un passage du code que le manifeste cite est introuvable dans %s (de « %s » à « %s »). "
                 "Le code a changé : revoir CITED_CODE." % (path, first, last))
        numbers += [starts[0], ends[0]]
    return tuple(numbers)


def cite(source):
    """Remet dans la note les numéros de lignes du code d'aujourd'hui. Rend le document et ce qu'il disait."""
    said = sorted({tuple(int(n) for n in found) for found in CITED.findall(source)})
    if not said:
        return source, said
    now = cited_lines()

    def right(match):
        text = match.group(0)
        for group in range(6, 0, -1):                 # de la fin vers le début : les positions d'avant ne bougent pas
            start, end = match.start(group) - match.start(), match.end(group) - match.start()
            text = text[:start] + str(now[group - 1]) + text[end:]
        return text
    return CITED.sub(right, source), said


def build(source, origin):
    # Ce qui est retiré : le paragraphe exact, une seule fois dans le document
    for passage in REMOVED:
        words = re.sub(r"<[^>]+>", "", passage)
        if source.count(passage) > 1:
            stop("le paragraphe à retirer est %d fois dans le document : « %s ». Revoir REMOVED."
                 % (source.count(passage), words))
        if passage in source:
            source = source.replace(passage + "\n", "") if passage + "\n" in source else source.replace(passage, "")
            print("  retiré : « %s »" % words)
        else:
            print("  (retrait devenu inutile, à enlever de REMOVED : « %s »)" % words)

    # Ce qui est changé : le passage exact, une seule fois lui aussi
    for before, after in CHANGED:
        words = " ".join(re.sub(r"<[^>]+>", " ", before).split())
        if source.count(before) > 1:
            stop("le passage à changer est %d fois dans le document : « %s ». Revoir CHANGED." % (source.count(before), words))
        if before in source:
            source = source.replace(before, after)
            print("  changé : « %s »" % words)
        else:
            print("  (changement devenu inutile, à enlever de CHANGED : « %s »)" % words)

    # Ce qui est ajouté : devant chaque repère, qui doit être une seule fois dans le document
    for sign, about, passage, marks in ADDED:
        if sign in source:
            print("  (le document parle déjà de %s : ce passage d'ADDED peut partir, si c'est bien le même)" % sign)
            continue
        for mark in marks:
            words = re.sub(r"<[^>]+>", "", mark)
            if source.count(mark) != 1:
                stop("le repère « %s » est %d fois dans le document. Revoir ADDED." % (words, source.count(mark)))
            source = source.replace(mark, passage + mark)
            print("  ajouté, avant « %s » : %s" % (words or mark, about))

    # 0. Les liens morts connus
    for dead, alive in REPAIRS.items():
        if 'href="%s"' % dead in source:
            source = source.replace('href="%s"' % dead, 'href="%s"' % alive)
            print("  lien réparé : %s" % alive)
        else:
            print("  (réparation devenue inutile, à retirer de REPAIRS : %s)" % dead)

    # 0 bis a. Les lignes du code citées : celles du code d'aujourd'hui
    source, said = cite(source)
    if not said:
        print("  (le document ne cite plus de lignes du code : CITED et CITED_CODE peuvent partir)")
    else:
        now = cited_lines()
        label = "server/standing.py, lignes %d à %d et %d à %d ; server/posts.py, lignes %d à %d"
        if said == [now]:
            print("  (lignes du code citées : déjà celles du code d'aujourd'hui, %s)" % (label % now))
        else:
            print("  lignes du code citées, remises à celles du code d'aujourd'hui : %s" % (label % now))
            for old in said:
                if old != now:
                    print("    le document disait : %s" % (label % old))

    # 0 bis. « Vote » et « voter » : à relire, pas à corriger d'office
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", "", source, flags=re.S)))
    for found in dict.fromkeys(text[max(0, m.start() - 50):m.end() + 30].strip() for m in VOTE.finditer(text)):
        print("  à relire, « vote » : …%s…" % found)

    # 0 ter. Le nom de l'auteur sous le dernier mot, puis sa dédicace, s'ils manquent
    extra_css = ""
    if source.count(UNSIGNED) == 1:
        source, extra_css = source.replace(UNSIGNED, SIGNED), DEDICATION_CSS
        print("  signé : %s. Dédicace : %s" % (AUTHOR, DEDICATION))
    elif AUTHOR in source and DEDICATION in source:
        print("  (le document porte déjà le nom de l'auteur et sa dédicace)")
    else:
        stop("la signature a changé dans le document : ni « Le fondateur d’Opidia » à signer, ni le nom et la "
             "dédicace déjà là. Revoir AUTHOR et DEDICATION.")

    return stamp(raccords(source, "manifeste.html", "article", LOGO, extra_css), origin, "tools/manifeste.py")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = os.path.expanduser(sys.argv[1])
    if not os.path.isfile(path):
        stop("fichier introuvable : " + path)
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    if 'lang="fr"' not in source[:300]:
        print("  (le document ne se déclare pas en français : vérifier la langue)")
    page = check(source)
    out = build(source, os.path.basename(path))
    with open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(out)
    print("web/manifeste.html écrit (%d Ko)." % (len(out.encode("utf-8")) // 1024))
    outside = {href for href in page.links if re.match(r"https?://", href)}
    print("  mots : %d ; lectures : %d ; liens vers d'autres sites : %d"
          % (page.words, len(re.findall(r'<article[^>]*data-time=', source)), len(outside)))


if __name__ == "__main__":
    main()
