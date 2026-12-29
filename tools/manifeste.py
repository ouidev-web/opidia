"""Met en place les quatre textes fondateurs du site :  python3 tools/manifeste.py textes/fondateurs

Le dossier contient quatre documents complets, fournis tels quels, qui mènent l'un à l'autre :
manifeste.html (le manifeste), piliers.html (les sept piliers), charte.html (la charte fondatrice) et
transparence.html (transparence et vérification). Ils deviennent web/manifeste.html, web/piliers.html,
web/charte.html et web/transparence.html. Leur texte, leur mise en page et leur script ne sont pas touchés.

Trois raccords seulement avec le site (fonction raccords, reprise par tools/conditions.py) :
  - le logo de l'en-tête est celui du site (tools/logotype.py) et ramène à l'accueil ;
  - l'icône de l'onglet, l'adresse de référence et l'aperçu du lien partagé (titre, description, image) ;
  - le mode clair ou sombre choisi avec le bouton du site est repris (sinon : le réglage de l'appareil).
Le manifeste porte le nom de son auteur sous le dernier mot, puis sa dédicace (AUTHOR, DEDICATION) : ajoutés s'ils manquent.
Le manifeste a un raccord de plus : sa traduction anglaise (textes/traductions/manifeste.en.txt). Le texte français
n'est pas touché ; quand l'anglais est la langue choisie sur le site, chaque passage est remplacé à l'écran par sa
traduction. L'outil dit quel passage n'a pas, ou n'a plus, de traduction : il reste alors en français.
Quatre tables, vides tant que les documents se suffisent : un lien mort réparé (REPAIRS), ce qui est retiré
(REMOVED, le paragraphe part), ce qui est changé (CHANGED, le passage exact est remplacé) et ce qui est ajouté
(ADDED, juste avant un repère du document).

Un document repris d'une page déjà mise en place porte encore les raccords du site. Ils sont d'abord retirés
(fonction bare) : le contrôle voit le document seul, et les raccords sont reposés, à jour.

Avant d'écrire, les quatre fichiers sont contrôlés. L'outil s'arrête, sans rien écrire, si un document charge
quelque chose depuis un autre site, si son script fait autre chose qu'animer la page, si un élément
que le script cherche n'existe pas, ou si un lien, dans la page ou vers l'une des trois autres, ne mène nulle part.

À relancer à chaque nouvelle version d'un des quatre textes. Le site y mène par des liens vers ces quatre pages.
"""
import json
import os
import re
import sys
from html import unescape
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logotype  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
# Les quatre textes fondateurs : le nom du fichier fourni est celui de la page du site. Le manifeste est le seul signé.
PAGES = ("manifeste.html", "piliers.html", "charte.html", "transparence.html")
SIGNED_PAGE = "manifeste.html"
SITE = "https://opidia.org"

# Les liens morts connus du document fourni -> l'adresse de la même source qui répond. Le texte de la référence ne change pas.
# À retirer quand le document d'origine est corrigé : l'outil dit alors que la réparation ne sert plus.
REPAIRS = {}
# Ce qui est retiré du document à chaque mise en place : des paragraphes entiers, chacun une seule fois dans le document.
# Le document d'origine n'est pas modifié. Quand une nouvelle version n'a plus un paragraphe, l'outil le dit.
REMOVED = ()
# Ce qui est changé : (le passage d'origine, le nouveau) ou (le passage, le nouveau, le nombre de fois attendu).
CHANGED = ()
# Ce qui est ajouté : (un mot du passage : s'il est déjà dans le document, on n'ajoute rien ; ce dont il parle ;
# le passage ; les repères devant lesquels le mettre, chacun une seule fois dans le document).
ADDED = ()
# Sur Opidia on « note », on ne « vote » pas. Le document le fait déjà : aucune table de corrections.
# L'outil affiche chaque emploi de « vote » et « voter », pour qu'on les relise : « voter » reste juste
# pour une élection ou une étude faite ailleurs.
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
# Ce que raccords() pose dans un document. bare() s'en sert pour le retirer d'un document qui le porte déjà.
THEME_JS = ("<script>/* Le mode clair ou sombre choisi avec le bouton du site ; sinon, le réglage de l'appareil */"
            "(function(){var t=null;try{t=localStorage.getItem('opidia-theme')}catch(e){}"
            "if(t==='light'||t==='dark')document.documentElement.setAttribute('data-theme',t)})();</script>")
THEME_CSS = ("\n/* Raccord avec le site : le mode choisi avec son bouton passe avant le réglage de l'appareil */\n"
             "@media screen{%s\n%s}\n")
THEME_RULE = ':root[data-theme="%s"]{color-scheme:%s;%s}'
POSED = re.compile(r'<link rel="canonical" href="[^"]*">|<link rel="(?:icon|apple-touch-icon)" href="[^"]*"[^>]*>'
                   r'|<meta property="og:[\w:]+" content="[^"]*">|<meta name="twitter:card" content="[^"]*">')
POSED_CSS = re.compile(re.escape(THEME_CSS) % ((re.escape(THEME_RULE) % (r"\w+", r"\w+", r"[^}]*"),) * 2))
POSED_LOGO = re.compile(r'<a href="(?:\./|%s/?)" class="brand" aria-label="Opidia, accueil du site">' % re.escape(SITE))
# Le manifeste en anglais. EN_FILE : la traduction, passage par passage. EN_BLOCKS : les éléments dont le texte est un passage.
# EN_ATTRS : les mots qui ne se lisent pas dans la page (titre de l'onglet, étiquettes lues à voix haute). EN_SAME : ce qui ne se traduit pas.
EN_PAGE = "manifeste.html"
EN_FILE = os.path.join(ROOT, "textes", "traductions", "manifeste.en.txt")
EN_BLOCKS = ("p,h1,h2,h3,blockquote,figcaption,summary,button,.micro,.to,.skip,#up,.booknav a,#outline a,.hero a,"
             ".links-small a,.data-columns b,.data-columns span,.outcome span,.signature span")
EN_ATTRS = {"Opidia, accueil du site": "Opidia, home page", "Les quatre textes": "The four texts", "Sommaire": "Contents",
            "Badr EL MOUJTAHID sur LinkedIn": "Badr EL MOUJTAHID on LinkedIn",
            "Profil LinkedIn de Badr EL MOUJTAHID": "LinkedIn profile of Badr EL MOUJTAHID",
            "La souveraineté du jugement": "The sovereignty of judgment", "Manifeste": "Manifesto"}
EN_SAME = ("You can see the future first in France.", "Sources", "Opidia.org ↗", "Badr EL MOUJTAHID", "pidia")
EN_NOTE = 'English translation. <a href="?lang=fr">Read the French original</a>'
LANG_JS = ("<script>/* La langue choisie sur le site (ou demandée dans l'adresse : ?lang=en), sinon celle de l'appareil. "
           "En anglais, la page attend sa traduction avant de se montrer */"
           "(function(){var l=null,h=document.documentElement,m=/[?&]lang=(fr|en)\\b/.exec(location.search);"
           "try{l=localStorage.getItem('opidia-lang')}catch(e){}if(m)l=m[1];"
           "if(l!=='fr'&&l!=='en')l=/^fr\\b/i.test(navigator.language||'')?'fr':'en';"
           "if(l==='en'){h.lang='en';h.className+=' en-wait'}})();</script>")
LANG_CSS = "<style>/* En anglais : la page se montre une fois sa traduction posée */html.en-wait body{visibility:hidden}</style>"
EN_JS = ("<script>/* Le manifeste en anglais : chaque passage est remplacé par sa traduction, avant que le script du document démarre */"
         "(function(){var h=document.documentElement;if(h.lang!=='en')return;try{var T=%s,A=%s,"
         "n=function(s){return s.replace(/[ \\t\\r\\n\\f\\u00a0]+/g,' ').replace(/^ | $/g,'')},"
         "e=document.querySelectorAll(%s),i,j,k,a=['aria-label','title','data-title','data-short'],d;"
         "for(i=0;i<e.length;i++){k=n(e[i].textContent);if(e[i].isConnected&&T.hasOwnProperty(k))e[i].innerHTML=T[k]}"
         "e=document.querySelectorAll('[aria-label],[title],[data-title],[data-short]');"
         "for(i=0;i<e.length;i++)for(j=0;j<a.length;j++){d=e[i].getAttribute(a[j]);if(d&&A.hasOwnProperty(d))e[i].setAttribute(a[j],A[d])}"
         "d=document.getElementById('debut');if(d){k=document.createElement('span');k.className='micro';k.innerHTML=%s;d.appendChild(k)}"
         "}finally{h.className=h.className.replace(' en-wait','')}})();</script>")
POSED_EN = re.compile(r"<script>/\* Le manifeste en anglais :.*?</script>", re.S)
STAMP = "<!-- Document d'origine : %s, mis en place par %s.\n     Ne pas le corriger ici : modifier le document d'origine, puis relancer l'outil. -->\n"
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


def bare(source):
    """Le document sans les raccords du site, s'il les porte déjà : il vient alors d'une page mise en place."""
    source = POSED_EN.sub("", source.replace(LANG_JS, "").replace(LANG_CSS, ""))                 # la traduction se repose avec le reste
    if THEME_JS not in source and not POSED_LOGO.search(source):
        return source
    if len(POSED_LOGO.findall(source)) != 1:
        stop("le document porte les raccords du site, mais son logo n'est pas celui qu'on attend. Adapter l'outil.")
    out = re.sub(re.escape(STAMP) % (r"[^\n]*?", r"[^\n]*?"), "", source, 1)
    out = POSED_CSS.sub("", POSED.sub("", out).replace(THEME_JS, "")).replace(logotype.CSS, "").replace("<style></style>", "")
    out = out.replace(logotype.MARK, logotype.WRITTEN)
    print("  (le document portait déjà les raccords du site : retirés, puis reposés)")
    return POSED_LOGO.sub(LOGO, out)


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
    out = one(out, logotype.WRITTEN, logotype.MARK, "dessin du logo")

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
        head += THEME_JS
        rule = lambda mode, block: THEME_RULE % (mode, mode, ";".join("%s:%s" % pair for pair in variables(block.group(1))))
        theme_css = THEME_CSS % (rule("light", light), rule("dark", dark))
    else:
        print("  (couleurs du mode sombre non trouvées : la page suivra seulement le réglage de l'appareil)")
    # À la fin de l'en-tête, après les styles du document : le choix du site passe avant le réglage de l'appareil
    style = "<style>%s</style>" % (theme_css + logotype.CSS + extra_css)
    return one(out, "</head>", head + style + "</head>", "fin de l'en-tête")


def text_of(passage):
    """Le texte d'un passage tel que le navigateur le lit, les espaces réduits : ce qui sert à le reconnaître dans la page."""
    return re.sub(r"[ \t\r\n\f\u00a0]+", " ", unescape(re.sub(r"<[^>]+>", "", passage))).strip()


def english(source):
    """Le manifeste en anglais : le script à poser avant celui du document, ou rien si la traduction manque."""
    if not os.path.isfile(EN_FILE):
        print("  (pas de traduction anglaise : la page reste en français quelle que soit la langue choisie)")
        return ""
    with open(EN_FILE, encoding="utf-8") as handle:
        pairs = re.findall(r"^FR (.*)\nEN (.*)$", handle.read(), re.M)
    table, rest = {}, source[source.index("<body"):]
    rest = re.sub(r"<(script|style)\b.*?</\1>", "", rest, flags=re.S | re.I)
    for french, text in pairs:
        if ">%s</" % french not in source:
            print("  traduction sans passage (le texte a changé : à refaire ou à retirer) : « %s »" % text_of(french)[:90])
            continue
        if sorted(re.findall(r"<[^>]+>", french)) != sorted(re.findall(r"<[^>]+>", text)):
            stop("la traduction de « %s » n'a pas les mêmes liens, notes ou mises en valeur que le passage." % text_of(french)[:90])
        table[text_of(french)] = text
    for french in sorted((french for french, _ in pairs), key=len, reverse=True):   # les plus longs d'abord : un passage peut en contenir un autre
        rest = rest.replace(">%s</" % french, "></")
    for left in dict.fromkeys(text_of(piece) for piece in re.split(r"<[^>]+>", rest)):
        if re.search(r"[A-Za-zÀ-ÿ]{2}", left) and left not in EN_SAME:
            print("  passage sans traduction (il reste en français dans la page anglaise) : « %s »" % left[:90])
    code = lambda value: json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    print("  traduction anglaise : %d passages" % len(table))
    return EN_JS % (code(table), code(EN_ATTRS), code(EN_BLOCKS), code(EN_NOTE))


def stamp(out, origin, tool):
    doctype = re.match(r"<!doctype html>", out, re.I)
    if not doctype:
        stop("le document ne commence pas par <!doctype html>.")
    return out[:doctype.end()] + "\n" + STAMP % (origin, tool) + out[doctype.end():].lstrip("\n")


def build(source, name, origin):
    """Un des quatre documents, prêt à être écrit dans web/ sous son nom. origin : d'où il vient, pour le dire en tête."""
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
    for before, after, *times in CHANGED:             # times : combien de fois le passage est attendu (une, si rien n'est dit)
        words = " ".join(re.sub(r"<[^>]+>", " ", before).split())
        if source.count(before) not in (0, *(times or [1])):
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

    # 0 bis. « Vote » et « voter » : à relire, pas à corriger d'office
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", "", source, flags=re.S)))
    for found in dict.fromkeys(text[max(0, m.start() - 50):m.end() + 30].strip() for m in VOTE.finditer(text)):
        print("  à relire, « vote » : …%s…" % found)

    # 0 ter. Le manifeste : le nom de l'auteur sous le dernier mot, puis sa dédicace, s'ils manquent
    extra_css = ""
    if name != SIGNED_PAGE:
        pass
    elif source.count(UNSIGNED) == 1:
        source, extra_css = source.replace(UNSIGNED, SIGNED), DEDICATION_CSS
        print("  signé : %s. Dédicace : %s" % (AUTHOR, DEDICATION))
    elif AUTHOR in source and DEDICATION in source:
        print("  (le document porte déjà le nom de l'auteur et sa dédicace)")
    else:
        stop("la signature a changé dans le document : ni « Le fondateur d’Opidia » à signer, ni le nom et la "
             "dédicace déjà là. Revoir AUTHOR et DEDICATION.")

    out = raccords(source, name, "article", LOGO, extra_css)
    script = english(source) if name == EN_PAGE else ""
    if script:                                        # la langue se décide dans l'en-tête ; la traduction se pose juste avant le script du document
        out = one(out, "</head>", LANG_CSS + LANG_JS + "</head>", "fin de l'en-tête")
        last = out.rindex("<script")
        out = out[:last] + script + out[last:]
    return stamp(out, origin, "tools/manifeste.py")


def neighbours(pages):
    """Les liens d'un document vers les trois autres : le fichier est l'un des quatre, et le passage visé y existe."""
    problems = []
    for name, page in pages.items():
        for href in sorted(set(page.links)):
            if href.startswith(("#", "http://", "https://", "mailto:")):
                continue
            other, _, anchor = href.partition("#")
            if other not in pages:
                problems.append("%s mène vers un fichier inconnu : %s" % (name, href))
            elif anchor and anchor not in pages[other].ids:
                problems.append("%s mène vers un passage absent : %s" % (name, href))
    if problems:
        stop("les quatre documents ne se tiennent pas.\n  - " + "\n  - ".join(problems))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = os.path.expanduser(sys.argv[1])
    missing = [name for name in PAGES if not os.path.isfile(os.path.join(folder, name))]
    if missing:
        stop("dans %s, il manque : %s." % (folder, ", ".join(missing)))
    sources, pages = {}, {}
    for name in PAGES:
        with open(os.path.join(folder, name), encoding="utf-8") as handle:
            source = handle.read()
        print(name)
        if 'lang="fr"' not in source[:300]:
            print("  (le document ne se déclare pas en français : vérifier la langue)")
        sources[name] = bare(source)
        pages[name] = check(sources[name])
    neighbours(pages)
    inside = os.path.abspath(folder).startswith(ROOT + os.sep)
    origin = os.path.relpath(os.path.abspath(folder), ROOT).replace(os.sep, "/") if inside else os.path.basename(os.path.abspath(folder))
    written = {name: build(sources[name], name, origin + "/" + name) for name in PAGES}   # tout est contrôlé avant d'écrire
    for name, out in written.items():
        with open(os.path.join(WEB, name), "w", encoding="utf-8") as handle:
            handle.write(out)
        outside = {href for href in pages[name].links if re.match(r"https?://", href)}
        print("web/%s écrit (%d Ko) : %d mots, %d liens vers d'autres sites."
              % (name, len(out.encode("utf-8")) // 1024, pages[name].words, len(outside)))


if __name__ == "__main__":
    main()
