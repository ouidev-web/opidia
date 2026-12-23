"""Sort le manifeste du site dans des fichiers qu'on peut modifier :  python3 tools/manifeste_word.py

Lit web/manifeste.html, la page installée par tools/manifeste.py, et écrit dans manifeste-modifiable/ :
  - Manifeste-Opidia-AAAA-MM-JJ.docx : pour Word, Pages, Google Docs ou TextEdit ;
  - Manifeste-Opidia-AAAA-MM-JJ.md   : le même texte, brut, pour une IA ou n'importe quel éditeur de texte.
La date est celle du fichier web/manifeste.html.

Tout le texte y est, dans l'ordre de la page, avec les deux longueurs de chaque passage : sous son titre,
« Lecture courte » puis « Lecture intégrale ». Ces deux repères viennent des boutons de la page. Avec
« À chacun sa voix » au-dessus du dernier mot (son nom dans le sommaire), ce sont les seuls mots ajoutés.
Ce qui ne sert qu'à l'écran n'y est pas : le sommaire, les boutons, « Lire le manifeste », la ligne qui dit
comment déplier, « Retour au texte », le compteur des références.

Ces fichiers sont des copies. Les modifier ne change pas le site : la page se réinstalle toujours avec
tools/manifeste.py, à partir du document du fondateur.

À la fin, l'outil relit ce qu'il vient d'écrire et le compare à la page, caractère par caractère. Il s'arrête
s'il manque quelque chose ou s'il y a quelque chose en trop.

Aucune dépendance : un .docx est un zip de fichiers XML, écrits ici à la main.
"""
import datetime
import html
import os
import re
import sys
import zipfile
from collections import Counter, namedtuple
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "web", "manifeste.html")
FOLDER = os.path.join(ROOT, "manifeste-modifiable")
SHORT, LONG = "Lecture courte", "Lecture intégrale"

# Les couleurs de la page (mode clair) et ses deux familles de caractères, dans des polices que tout le monde a.
INK, SAGE, SUB, RULE, TINT = "1C211E", "305C4A", "5E675F", "D8D9D2", "C9DDD1"
BOOK, SANS = "Georgia", "Arial"
WIDTH = 9072          # largeur du texte sur une page A4 avec 2,5 cm de marge, en vingtièmes de point


def stop(message):
    sys.exit("Arrêt, rien n'est écrit. " + message)


# ---------------------------------------------------------------- lire la page

VOID = {"br", "hr", "img", "input", "meta", "link", "wbr"}


class Node:
    def __init__(self, tag, attrs=()):
        self.tag, self.attrs, self.kids = tag, dict(attrs), []

    @property
    def cls(self):
        return (self.attrs.get("class") or "").split()

    def elements(self):
        for kid in self.kids:
            if isinstance(kid, Node):
                yield kid
            elif kid.strip():
                stop("Du texte est posé hors de tout paragraphe : « %s »." % kid.strip()[:60])

    def find(self, tag, cls=None):
        for kid in self.kids:
            if isinstance(kid, Node):
                if kid.tag == tag and (cls is None or cls in kid.cls):
                    yield kid
                yield from kid.find(tag, cls)

    def one(self, tag, cls=None):
        found = list(self.find(tag, cls))
        if len(found) != 1:
            stop("J'attendais un seul <%s%s> ici, il y en a %d." % (tag, " ." + cls if cls else "", len(found)))
        return found[0]


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].kids.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self.stack[-1].tag != tag:
            stop("La page ferme </%s> alors que <%s> est ouvert." % (tag, self.stack[-1].tag))
        self.stack.pop()

    def handle_data(self, data):
        self.stack[-1].kids.append(data)


def read(page):
    start, end = page.index("<main"), page.index("</footer>") + len("</footer>")
    tree = Tree()
    tree.feed(re.sub(r"<svg[\s\S]*?</svg>", "", page[start:end]))
    tree.close()
    if len(tree.stack) != 1:
        stop("La page laisse <%s> ouvert." % tree.stack[-1].tag)
    return tree.root


# ---------------------------------------------------------------- du HTML aux blocs de texte

# Un morceau de phrase : son texte, gras, italique, appel de note, lien vers un site, renvoi vers une note, couleur.
Run = namedtuple("Run", "text b i sup url anchor tone", defaults=(False, False, False, None, None, ""))


def mark(name):
    """Le nom d'un signet : Word n'accepte ni tiret ni espace."""
    return re.sub(r"\W", "_", name)


def inline(node, b=False, i=False, sup=False, url=None, anchor=None):
    runs = []
    for kid in node.kids:
        if isinstance(kid, str):
            runs.append(Run(kid, b, i, sup, url, anchor))
        elif kid.tag == "button" or "retour" in kid.cls:
            continue
        elif kid.tag in ("em", "i"):
            runs += inline(kid, b, True, sup, url, anchor)
        elif kid.tag in ("strong", "b"):
            runs += inline(kid, True, i, sup, url, anchor)
        elif kid.tag == "sup":
            runs += inline(kid, b, i, True, url, anchor)
        elif kid.tag in ("span", "small"):
            runs += inline(kid, b, i, sup, url, anchor)
        elif kid.tag == "a":
            href = kid.attrs.get("href", "")
            if href.startswith(("https://", "http://")):
                runs += inline(kid, b, i, sup, href, None)
            elif href.startswith("#") and sup:
                runs += inline(kid, b, i, sup, None, mark(href[1:]))
            else:
                stop("Un lien que je ne sais pas ranger : %s" % href)
        else:
            stop("Une balise que je n'attendais pas dans une phrase : <%s>." % kid.tag)
    return runs


def tidy(runs):
    """Comme le navigateur : plusieurs espaces ou retours à la ligne n'en font qu'une, aucune au début ni à la fin.
    Les espaces insécables, elles, ne sont pas touchées."""
    out, spaced = [], True
    for run in runs:
        text = ""
        for part in re.split(r"([ \t\n\r\f]+)", run.text):
            if not part:
                continue
            if not part.strip(" \t\n\r\f"):
                if not spaced:
                    text, spaced = text + " ", True
            else:
                text, spaced = text + part, False
        if not text:
            continue
        if out and out[-1][1:] == run[1:]:
            out[-1] = out[-1]._replace(text=out[-1].text + text)
        else:
            out.append(run._replace(text=text))
    if out and out[-1].text.endswith(" "):
        out[-1] = out[-1]._replace(text=out[-1].text[:-1])
        if not out[-1].text:
            out.pop()
    return out


def para(kind, node, **more):
    runs = tidy(inline(node))
    if not runs:
        stop("Un paragraphe vide (%s)." % kind)
    return dict(kind=kind, runs=runs, **more)


def label(text, **more):
    return dict(kind="label", runs=[Run(text)], **more)


def figure(node, out):
    tables = list(node.find("table"))
    if tables:
        table = tables[0]
        head = [tidy(inline(cell)) for cell in table.one("thead").find("th")]
        rows = [[(cell.tag == "th", tidy(inline(cell))) for cell in row.elements()]
                for row in table.one("tbody").find("tr")]
        if not head or any(len(row) != len(head) for row in rows):
            stop("Un tableau dont les lignes n'ont pas toutes le même nombre de cases.")
        out.append(dict(kind="table", head=head, rows=rows))
    elif "ratings" in node.cls:
        caption = node.one("figcaption")
        tag = caption.one("span")
        title = tidy([Run(kid) for kid in caption.kids if isinstance(kid, str)])
        parts = [tidy(inline(span)) for span in node.one("div", "legend").elements()]
        if len(parts) != 2:
            stop("Le dessin des avis n'a plus deux parts.")
        out.append(dict(kind="ratings", title=title, tag=tidy(inline(tag)), parts=parts))
    else:
        stop("Une figure que je ne sais pas reproduire.")


def flow(node, out, heading="h3"):
    """Un passage de texte : paragraphes, phrases fortes, citations, intertitres, tableaux."""
    for kid in node.elements():
        cls = kid.cls
        if kid.tag == "button" or "retour" in cls:
            continue
        if kid.tag == "p":
            out.append(para(next((k for k in ("callout", "author", "dedicace") if k in cls), "p"), kid))
        elif kid.tag == "blockquote":
            out.append(para("quote", kid))
        elif kid.tag == "h3":
            # Les intertitres que le sommaire de la page reprend (ils ont une ancre) sont un cran au-dessus des autres.
            out.append(para(heading if heading != "h3" or kid.attrs.get("id") else "h4", kid))
        elif kid.tag == "figure":
            figure(kid, out)
        else:
            stop("Un élément que je n'attendais pas dans le texte : <%s class=\"%s\">." % (kid.tag, " ".join(cls)))


def manifesto(root):
    out = []
    main, footer = root.one("main"), root.one("footer")
    for part in main.elements():
        cls = part.cls
        if "hero" in cls:
            for kid in part.elements():
                if kid.tag == "span" and "micro" in kid.cls:
                    out.append(para("micro", kid, cover=True))
                elif kid.tag == "h1":
                    out.append(para("title", kid))
                elif kid.tag == "p":
                    out.append(para("promise" if "promesse" in kid.cls else "subtitle", kid))
                elif kid.tag == "a" and kid.attrs.get("href", "").startswith("#"):
                    continue          # « Lire le manifeste ↓ »
                else:
                    stop("La couverture a changé : <%s>." % kid.tag)
        elif part.tag == "section" and "initial" in cls:
            first = True
            for kid in part.elements():
                if kid.tag == "span" and "micro" in kid.cls:
                    out.append(para("micro", kid, page=first))
                elif kid.tag == "h2":
                    out.append(para("h1", kid, page=first))
                else:
                    holder = Node("section")
                    holder.kids = [kid]
                    flow(holder, out)
                first = False
        elif "more" in cls:
            for kid in part.elements():
                kcls = kid.cls
                if kid.tag == "section" and "thesis" in kcls:
                    flow(kid, out, heading="h2")
                elif kid.tag == "div" and "divider" in kcls:
                    out.append(para("h1", kid.one("span", "kicker"), page=True))
                elif kid.tag == "p" and "guide" in kcls:
                    continue          # la ligne qui dit comment déplier les passages
                elif kid.tag == "h2":
                    number = kid.one("span")
                    title = tidy([Run(k) for k in kid.kids if isinstance(k, str)])
                    out.append(dict(kind="h1", page=True,
                                    runs=[Run(number.kids[0].strip() + "\u2002", tone="sage")] + title))
                elif kid.tag == "article" and "passage" in kcls:
                    entry = kid.one("details", "entry")
                    out.append(para("h2", entry.one("span", "headline")))
                    out.append(label(SHORT))
                    flow(kid.one("section", "digest"), out)
                    out.append(label(LONG))
                    flow(entry.one("section", "full"), out)
                elif kid.tag == "section" and "finale" in kcls:
                    out.append(dict(kind="micro", page=True, runs=[Run(kid.attrs["aria-label"])], added=True))
                    flow(kid, out)
                else:
                    stop("Une partie que je n'attendais pas : <%s class=\"%s\">." % (kid.tag, " ".join(kcls)))
        else:
            stop("Une partie que je n'attendais pas : <%s class=\"%s\">." % (part.tag, " ".join(cls)))

    notes = footer.one("details", "ref")
    headline = notes.one("summary").one("span", "headline")
    out.append(dict(kind="h1", page=True, runs=tidy([Run(k) for k in headline.kids if isinstance(k, str)])))
    for kid in notes.elements():
        if kid.tag == "summary":
            continue
        if kid.tag == "p" and "notice" in kid.cls:
            out.append(para("notice", kid, mark=mark(kid.attrs["id"])))
        elif kid.tag == "div" and "source" in kid.cls:
            link = [a for a in kid.find("a") if "retour" not in a.cls]
            if len(link) != 1:
                stop("Une référence sans son lien, ou avec plusieurs.")
            out.append(dict(kind="source", mark=mark(kid.attrs["id"]), head=tidy(inline(kid.one("small"))),
                            title=tidy(inline(link[0], url=link[0].attrs["href"])), note=tidy(inline(kid.one("p")))))
        else:
            stop("Les références ont changé de forme : <%s>." % kid.tag)
    out.append(para("micro", footer.one("div", "end").one("span"), center=True))

    marks = {block.get("mark") for block in out}
    for block in out:
        for run in everything(block):
            if run.anchor and run.anchor not in marks:
                stop("Un appel de note renvoie à « %s », qui n'existe pas." % run.anchor)
    return out


def everything(block):
    """Tous les morceaux de phrase d'un bloc, dans l'ordre où on les lit."""
    kind = block["kind"]
    if kind == "table":
        return [run for cell in block["head"] for run in cell] + \
               [run for row in block["rows"] for _, cell in row for run in cell]
    if kind == "ratings":
        return block["title"] + block["tag"] + [run for part in block["parts"] for run in part]
    if kind == "source":
        return block["head"] + block["title"] + block["note"]
    return block["runs"]


# ---------------------------------------------------------------- écrire le .docx

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'

# Le style de chaque sorte de bloc. Dans Word : onglet Accueil, galerie des styles.
STYLE = {"micro": "Surtitre", "title": "Title", "subtitle": "Subtitle", "promise": "Promesse", "h1": "Heading1",
         "h2": "Heading2", "h3": "Heading3", "h4": "Heading4", "label": "Repere", "p": "Normal",
         "callout": "PhraseForte", "quote": "Quote", "author": "Signature", "dedicace": "Dedicace", "notice": "Notice"}

# Les réglages de chaque style : son nom dans Word, la taille (en demi-points), la couleur, les espaces avant et
# après (en vingtièmes de point), l'interligne (240 = simple). Ils sont écrits deux fois : dans la feuille de styles,
# que lisent Word, Pages et Google Docs, et sur chaque paragraphe, parce que TextEdit ne lit pas la feuille de styles.
LOOK = {
    "Normal": dict(name="Normal", size=24, after=170, line=336),
    "Title": dict(name="Title", size=64, color=INK, before=0, after=320, line=260, center=True),
    "Subtitle": dict(name="Subtitle", size=30, color=INK, before=240, after=240, line=300, center=True),
    "Promesse": dict(name="Promesse", size=27, italic=True, color=SAGE, before=120, after=480, line=300, center=True),
    "Heading1": dict(name="heading 1", size=44, color=INK, before=0, after=320, line=264, keep=True, level=0),
    "Heading2": dict(name="heading 2", size=34, color=SAGE, before=560, after=140, line=270, keep=True, level=1),
    "Heading3": dict(name="heading 3", size=30, italic=True, color=SAGE, before=420, after=140, line=280, keep=True,
                     level=2),
    "Heading4": dict(name="heading 4", size=26, italic=True, color=SAGE, before=320, after=120, line=280, keep=True,
                     level=3),
    "Surtitre": dict(name="Surtitre", font=SANS, size=17, caps=True, color=SUB, track=22, before=0, after=160,
                     line=280, keep=True),
    "Repere": dict(name="Repère de lecture", font=SANS, size=16, caps=True, color=SAGE, track=22, before=220,
                   after=100, line=280, keep=True),
    "PhraseForte": dict(name="Phrase forte", size=27, bold=True, color=INK, before=260, after=260, line=312),
    "Quote": dict(name="Quote", size=28, italic=True, color=SAGE, before=260, after=260, line=320),
    "Signature": dict(name="Signature du manifeste", font=SANS, size=18, color=SUB, before=0, after=0, line=336),
    "Dedicace": dict(name="Dédicace", size=23, italic=True, before=480, after=0, line=336),
    "Notice": dict(name="Notice", font=SANS, size=20, color=SUB, before=0, after=480, line=310),
    "SourceTete": dict(name="Référence, source", font=SANS, size=17, color=SUB, before=0, after=40, line=260,
                       keep=True),
    "SourceTitre": dict(name="Référence, titre", size=25, italic=True, before=0, after=40, line=290, keep=True),
    "SourceNote": dict(name="Référence, précision", size=22, before=0, after=360, line=310),
    "Legende": dict(name="Légende", font=SANS, size=18, color=SUB, before=120, after=80, line=280, keep=True),
    "Cellule": dict(name="Case de tableau", size=21, before=0, after=0, line=280),
    "Footer": dict(name="footer", font=SANS, size=17, color=SUB, before=0, after=0, line=240, center=True),
}


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def ppr(look, page=False, tabs=False, before=None, center=False, level=False):
    """Les réglages d'un paragraphe, dans l'ordre que la norme impose."""
    out = "<w:keepNext/><w:keepLines/>" if look.get("keep") else ""
    out += "<w:pageBreakBefore/>" if page else ""
    out += '<w:tabs><w:tab w:val="right" w:pos="%d"/></w:tabs>' % WIDTH if tabs else ""
    space = {key: look[key] for key in ("before", "after", "line") if key in look}
    if before is not None:
        space["before"] = before
    out += "<w:spacing%s%s%s/>" % (
        ' w:before="%d"' % space["before"] if "before" in space else "",
        ' w:after="%d"' % space["after"] if "after" in space else "",
        ' w:line="%d" w:lineRule="auto"' % space["line"] if "line" in space else "")
    out += '<w:jc w:val="center"/>' if center or look.get("center") else ""
    out += '<w:outlineLvl w:val="%d"/>' % look["level"] if level and "level" in look else ""
    return out


def rpr(look, bold=False, italic=False, color=None, sup=False, link=False):
    """Les réglages d'un morceau de phrase, dans l'ordre que la norme impose."""
    font = look.get("font", BOOK)
    color = color or (SAGE if link else look.get("color"))
    out = '<w:rStyle w:val="Hyperlink"/>' if link else ""
    out += '<w:rFonts w:ascii="%s" w:hAnsi="%s" w:cs="%s"/>' % (font, font, font)
    out += "<w:b/><w:bCs/>" if bold or look.get("bold") else ""
    out += "<w:i/><w:iCs/>" if italic or look.get("italic") else ""
    out += "<w:caps/>" if look.get("caps") else ""
    out += '<w:color w:val="%s"/>' % color if color else ""
    out += '<w:spacing w:val="%d"/>' % look["track"] if look.get("track") else ""
    out += '<w:sz w:val="%d"/><w:szCs w:val="%d"/>' % (look["size"], look["size"])
    out += '<w:u w:val="single"/>' if link else ""
    out += '<w:vertAlign w:val="superscript"/>' if sup else ""
    return out


def styles():
    out = HEAD + "<w:styles %s>" % NS
    out += ('<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="%s" w:hAnsi="%s" w:cs="%s" w:eastAsia="%s"/>'
            '<w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="fr-FR" w:eastAsia="fr-FR" w:bidi="ar-SA"/></w:rPr>'
            '</w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="170" w:line="336" w:lineRule="auto"/></w:pPr>'
            '</w:pPrDefault></w:docDefaults>' % (BOOK, BOOK, BOOK, BOOK))
    out += ('<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/>'
            '</w:style>')
    out += ('<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont">'
            '<w:name w:val="Default Paragraph Font"/><w:uiPriority w:val="1"/><w:semiHidden/></w:style>')
    out += ('<w:style w:type="character" w:styleId="Hyperlink"><w:name w:val="Hyperlink"/>'
            '<w:basedOn w:val="DefaultParagraphFont"/><w:rPr><w:color w:val="%s"/><w:u w:val="single"/></w:rPr>'
            '</w:style>' % SAGE)
    for ident, look in LOOK.items():
        if ident != "Normal":
            out += ('<w:style w:type="paragraph" w:styleId="%s"><w:name w:val="%s"/><w:basedOn w:val="Normal"/>'
                    '<w:next w:val="Normal"/><w:qFormat/><w:pPr>%s</w:pPr><w:rPr>%s</w:rPr></w:style>'
                    % (ident, look["name"], ppr(look, level=True), rpr(look)))
    return out + "</w:styles>"


class Docx:
    def __init__(self):
        self.body, self.links, self.marks = [], [], 0

    def link(self, url):
        if url not in self.links:
            self.links.append(url)
        return "rId%d" % (self.links.index(url) + 4)

    def runs(self, runs, ident, title=False):
        out, look = "", LOOK[ident]
        for index, run in enumerate(runs):
            props = rpr(look, bold=run.b, italic=run.i, sup=run.sup, link=bool(run.url),
                        color=SAGE if run.tone or (title and run.i) else None)
            piece = '<w:r><w:rPr>%s</w:rPr><w:t xml:space="preserve">%s</w:t></w:r>' % (props, esc(run.text))
            if title and run.i and index:
                piece = "<w:r><w:br/></w:r>" + piece       # sur la page, « du jugement » passe à la ligne
            if run.url:
                piece = '<w:hyperlink r:id="%s" w:history="1">%s</w:hyperlink>' % (self.link(run.url), piece)
            elif run.anchor:
                piece = '<w:hyperlink w:anchor="%s" w:history="1">%s</w:hyperlink>' % (run.anchor, piece)
            out += piece
        return out

    def p(self, ident, inner, mark=None, **more):
        if mark:
            self.marks += 1
            inner = '<w:bookmarkStart w:id="%d" w:name="%s"/><w:bookmarkEnd w:id="%d"/>' % (
                self.marks, mark, self.marks) + inner
        name = '<w:pStyle w:val="%s"/>' % ident if ident != "Normal" else ""
        self.body.append("<w:p><w:pPr>%s%s</w:pPr>%s</w:p>" % (name, ppr(LOOK[ident], **more), inner))

    def table(self, block):
        count = len(block["head"])
        wide = count == 3 and any(len("".join(run.text for run in row[1][1])) > 30 for row in block["rows"])
        first = WIDTH * 22 // 100 if wide else WIDTH // count
        widths = [first] + [(WIDTH - first) // (count - 1)] * (count - 1)
        widths[-1] = WIDTH - sum(widths[:-1])
        line = '<w:%s w:val="single" w:sz="4" w:space="0" w:color="' + RULE + '"/>'
        out = ('<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:tblBorders>%s%s%s</w:tblBorders>'
               '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="90" w:type="dxa"/><w:left w:w="100" w:type="dxa"/>'
               '<w:bottom w:w="90" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr>'
               % (WIDTH, line % "top", line % "bottom", line % "insideH"))
        out += "<w:tblGrid>%s</w:tblGrid>" % "".join('<w:gridCol w:w="%d"/>' % w for w in widths)

        def cell(width, runs, strong):
            runs = [run._replace(b=run.b or strong) for run in runs]
            return ('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:pStyle w:val="Cellule"/>%s'
                    '</w:pPr>%s</w:p></w:tc>' % (width, ppr(LOOK["Cellule"]), self.runs(runs, "Cellule")))

        out += "<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>%s</w:tr>" % "".join(
            cell(w, runs, True) for w, runs in zip(widths, block["head"]))
        for row in block["rows"]:
            out += "<w:tr><w:trPr><w:cantSplit/></w:trPr>%s</w:tr>" % "".join(
                cell(w, runs, strong) for w, (strong, runs) in zip(widths, row))
        self.body.append(out + "</w:tbl>")
        self.body.append('<w:p><w:pPr><w:spacing w:after="120" w:line="120" w:lineRule="auto"/></w:pPr></w:p>')

    def ratings(self, block):
        tab = "<w:r><w:tab/></w:r>"
        self.p("Legende", self.runs(block["title"], "Legende") + tab + self.runs(block["tag"], "Legende"), tabs=True)
        left = WIDTH * 60 // 100
        empty = '<w:p><w:pPr><w:spacing w:after="0" w:line="120" w:lineRule="auto"/></w:pPr></w:p>'
        bar = "".join('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="%s"/>'
                      '</w:tcPr>%s</w:tc>' % (w, fill, empty) for w, fill in ((left, SAGE), (WIDTH - left, TINT)))
        self.body.append('<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:tblLayout w:type="fixed"/></w:tblPr>'
                         '<w:tblGrid><w:gridCol w:w="%d"/><w:gridCol w:w="%d"/></w:tblGrid><w:tr>%s</w:tr></w:tbl>'
                         % (WIDTH, left, WIDTH - left, bar))
        self.p("Legende", self.runs(block["parts"][0], "Legende") + tab + self.runs(block["parts"][1], "Legende"),
               tabs=True)

    def add(self, block):
        kind = block["kind"]
        if kind == "table":
            self.table(block)
        elif kind == "ratings":
            self.ratings(block)
        elif kind == "source":
            self.p("SourceTete", self.runs(block["head"], "SourceTete"), mark=block["mark"])
            self.p("SourceTitre", self.runs(block["title"], "SourceTitre"))
            self.p("SourceNote", self.runs(block["note"], "SourceNote"))
        else:
            ident = STYLE[kind]
            self.p(ident, self.runs(block["runs"], ident, title=kind == "title"), mark=block.get("mark"),
                   page=block.get("page", False), center=block.get("center", False) or block.get("cover", False),
                   before=3200 if block.get("cover") else None)

    def save(self, path, title, author, day):
        footer = (HEAD + '<w:ftr %s><w:p><w:pPr><w:pStyle w:val="Footer"/>%s</w:pPr><w:r><w:fldChar '
                  'w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r>'
                  '<w:fldChar w:fldCharType="separate"/></w:r><w:r><w:rPr>%s</w:rPr><w:t>1</w:t></w:r><w:r>'
                  '<w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'
                  % (NS, ppr(LOOK["Footer"]), rpr(LOOK["Footer"])))
        document = (HEAD + "<w:document %s><w:body>%s<w:sectPr><w:footerReference w:type=\"default\" r:id=\"rId3\"/>"
                    '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417" '
                    'w:header="708" w:footer="708" w:gutter="0"/><w:titlePg/></w:sectPr></w:body></w:document>'
                    % (NS, "".join(self.body)))
        settings = (HEAD + '<w:settings %s><w:defaultTabStop w:val="709"/><w:compat><w:compatSetting '
                    'w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>'
                    '<w:themeFontLang w:val="fr-FR"/></w:settings>' % NS)
        kinds = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
        rels = (HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="%sstyles" Target="styles.xml"/>'
                '<Relationship Id="rId2" Type="%ssettings" Target="settings.xml"/>'
                '<Relationship Id="rId3" Type="%sfooter" Target="footer1.xml"/>%s</Relationships>'
                % (kinds, kinds, kinds, "".join(
                    '<Relationship Id="rId%d" Type="%shyperlink" Target="%s" TargetMode="External"/>'
                    % (n + 4, kinds, esc(url)) for n, url in enumerate(self.links))))
        package = (HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="%sofficeDocument" Target="word/document.xml"/><Relationship Id="rId2" '
                   'Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" '
                   'Target="docProps/core.xml"/></Relationships>' % kinds)
        word = "application/vnd.openxmlformats-officedocument.wordprocessingml."
        types = (HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                 '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                 '<Default Extension="xml" ContentType="application/xml"/>'
                 '<Override PartName="/word/document.xml" ContentType="%sdocument.main+xml"/>'
                 '<Override PartName="/word/styles.xml" ContentType="%sstyles+xml"/>'
                 '<Override PartName="/word/settings.xml" ContentType="%ssettings+xml"/>'
                 '<Override PartName="/word/footer1.xml" ContentType="%sfooter+xml"/>'
                 '<Override PartName="/docProps/core.xml" '
                 'ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>'
                 % (word, word, word, word))
        stamp = day.strftime("%Y-%m-%dT00:00:00Z")
        core = (HEAD + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
                'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>%s</dc:title><dc:creator>%s</dc:creator>'
                '<dc:language>fr-FR</dc:language><dcterms:created xsi:type="dcterms:W3CDTF">%s</dcterms:created>'
                '<dcterms:modified xsi:type="dcterms:W3CDTF">%s</dcterms:modified></cp:coreProperties>'
                % (esc(title), esc(author), stamp, stamp))
        files = (("[Content_Types].xml", types), ("_rels/.rels", package), ("word/document.xml", document),
                 ("word/styles.xml", styles()), ("word/settings.xml", settings), ("word/footer1.xml", footer),
                 ("word/_rels/document.xml.rels", rels), ("docProps/core.xml", core))
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in files:
                # Une date fixe : le même manifeste donne exactement le même fichier.
                info = zipfile.ZipInfo(name, (day.year, day.month, day.day, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                archive.writestr(info, data.encode("utf-8"))


# ---------------------------------------------------------------- écrire le .md

def md_esc(text, cell=False):
    text = re.sub(r"([\\*_\[\]`<])", r"\\\1", text)
    return text.replace("|", "\\|") if cell else text


def md_runs(runs, bold=True, cell=False):
    out, index = "", 0
    while index < len(runs):
        run = runs[index]
        if run.sup:                    # un appel de note, ou plusieurs à la suite : [2, 3]
            call = ""
            while index < len(runs) and runs[index].sup:
                call, index = call + runs[index].text, index + 1
            out += "[%s]" % call.strip()
            continue
        text = md_esc(run.text, cell)
        core = text.strip(" ")
        sign = ("**" if run.b and bold else "") + ("*" if run.i else "")
        if sign and core:
            lead, trail = text[:len(text) - len(text.lstrip(" "))], text[len(text.rstrip(" ")):]
            text = lead + sign + core + sign[::-1] + trail
        out += "[%s](%s)" % (text, run.url) if run.url else text
        index += 1
    return out


def md_start(text):
    """Un paragraphe qui commence comme une liste ou un titre resterait un paragraphe."""
    return re.sub(r"^(\d+)([.)]) ", r"\1\\\2 ", re.sub(r"^([#>+\-]) ", r"\\\1 ", text))


def markdown(blocks):
    out = []
    for block in blocks:
        kind = block["kind"]
        if kind == "table":
            lines = ["| " + " | ".join(md_runs(cell, cell=True) for cell in block["head"]) + " |",
                     "|" + " --- |" * len(block["head"])]
            lines += ["| " + " | ".join(md_runs(cell, cell=True) for _, cell in row) + " |" for row in block["rows"]]
            out.append("\n".join(lines))
        elif kind == "ratings":
            out.append(md_runs(block["title"]) + " · " + md_runs(block["tag"]) + "  \n"
                       + " · ".join(md_runs(part) for part in block["parts"]))
        elif kind == "source":
            out.append("**" + md_runs(block["head"]) + "**  \n" + md_runs(block["title"]) + "  \n"
                       + md_runs(block["note"]))
        else:
            runs = block["runs"]
            whole = kind == "callout" and all(run.b for run in runs)
            text = md_start(md_runs(runs, bold=not whole))
            if kind == "title":
                text = "# " + text
            elif kind in ("h1", "h2", "h3", "h4"):
                text = "#" * (int(kind[1]) + 1) + " " + text
            elif kind == "label":
                text = "[%s]" % block["runs"][0].text
            elif kind == "quote":
                text = "> " + text
            elif kind in ("promise", "dedicace"):
                text = "*" + text + "*"
            elif whole:
                text = "**" + text + "**"
            out.append(text)
    return "\n\n".join(out) + "\n"


# ---------------------------------------------------------------- relire et comparer

def signs(text):
    """Tous les caractères d'un texte, espaces ordinaires mises à part : de quoi voir un mot perdu ou doublé."""
    return Counter(re.sub(r"[ \t\n\r\f\u2002]", "", text))


def reference(page):
    """Le texte de la page, pris d'une autre façon que plus haut : on retire ce qui ne sert qu'à l'écran, puis les balises."""
    body = page[page.index("<main"):page.index("</footer>")]
    for cut in (r"<svg[\s\S]*?</svg>", r"<button[\s\S]*?</button>", r'<a class="retour"[\s\S]*?</a>',
                r'<p class="guide">[\s\S]*?</p>', r'<a href="#(?:chapitre-1|haut)">[\s\S]*?</a>',
                r"(?<=Références et précisions) <small>\d+</small>"):
        body, found = re.subn(cut, "", body)
        if not found and "svg" not in cut:
            stop("La page n'a plus ce que je retire d'habitude (%s) : revoir l'outil." % cut)
    return html.unescape(re.sub(r"<[^>]+>", "", body))


def compare(name, wanted, written, added):
    got = signs(written)
    got.subtract(signs(added))
    missing, extra = wanted - got, got - wanted
    if missing or extra:
        stop("%s ne dit pas exactement ce que dit la page. Il manque : %s. En trop : %s."
             % (name, dict(missing) or "rien", dict(extra) or "rien"))


def main():
    page = open(SOURCE, encoding="utf-8").read()
    blocks = manifesto(read(page))
    day = datetime.date.fromtimestamp(os.path.getmtime(SOURCE))
    title = "".join(run.text for run in next(b for b in blocks if b["kind"] == "title")["runs"])
    author = re.search(r'<meta name="author" content="([^"]*)"', page)

    docx = Docx()
    for block in blocks:
        docx.add(block)
    text = markdown(blocks)

    added = "".join(run.text for b in blocks if b["kind"] == "label" or b.get("added") for run in b["runs"])
    wanted = signs(reference(page))
    words = re.sub(r"<w:t(?: [^>]*)?>([^<]*)</w:t>|<[^>]+>", lambda m: m.group(1) or "", "".join(docx.body))
    compare("Le fichier Word", wanted, html.unescape(words), added)
    plain = re.sub(r"\]\(https?://[^)\s]*\)", "", text)                       # les adresses des liens
    plain = re.sub(r"(?m)^\|( --- \|)+$", "", plain)                          # la ligne sous l'en-tête d'un tableau
    plain = re.sub(r"\\([\\*_\[\]`<|#>+\-.)])", "\x00\\1", plain)             # ce qui est protégé reste du texte
    plain = re.sub(r"(?m)^(#+ |> )", "", plain)
    plain = re.sub(r"(?<!\x00)[*\[\]|]", "", plain).replace("\x00", "")
    separators = " · " * sum(2 for b in blocks if b["kind"] == "ratings")     # entre les deux moitiés du dessin
    compare("Le fichier texte", wanted, plain, added + separators)

    os.makedirs(FOLDER, exist_ok=True)
    base = os.path.join(FOLDER, "Manifeste-Opidia-%s" % day.isoformat())
    docx.save(base + ".docx", title, author.group(1) if author else "", day)
    with open(base + ".md", "w", encoding="utf-8") as out:
        out.write(text)

    count = Counter(block["kind"] for block in blocks)
    print("Écrit : %s.docx et .md" % os.path.relpath(base, ROOT))
    print("  %d passages, chacun en lecture courte et en lecture intégrale ; %d tableaux ; %d références ; %d liens."
          % (count["label"] // 2, count["table"], count["source"], len(docx.links)))
    print("  Comparé à la page, caractère par caractère : rien ne manque, rien en trop (%d caractères)."
          % sum(wanted.values()))


if __name__ == "__main__":
    main()
