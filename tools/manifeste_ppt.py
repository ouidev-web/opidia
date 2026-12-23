"""Met le manifeste du site en diapositives :  python3 tools/manifeste_ppt.py

Lit web/manifeste.html, avec la même lecture que tools/manifeste_word.py, et écrit
manifeste-modifiable/Manifeste-Opidia-AAAA-MM-JJ.pptx (PowerPoint, Keynote, Google Slides).

Pour chaque passage : une diapositive avec le titre et le texte court, puis, juste après, le texte long.
Le texte long est sur deux colonnes et sur une seule diapositive quand c'est possible, en 14 points ou un peu
moins. On ne descend pas sous 11 points : les textes les plus longs continuent sur la diapositive suivante, avec le
même titre et un repère (« Lecture intégrale · 2/2 »). Un petit tableau reste dans le texte, un grand a sa
diapositive. Aucun paragraphe n'est coupé entre deux colonnes ou deux diapositives.

Autour des passages : la couverture, l'ouverture, une diapositive par grande partie, le dernier mot, les
références. Tout le texte du manifeste y est. Ce qui est ajouté pour s'y retrouver : le nom de la partie en haut
à gauche, le repère en haut à droite, le titre répété sur les diapositives de suite, le numéro en bas.

Pour savoir ce qui tient sur une diapositive, l'outil compte les lignes lui-même, avec la largeur de chaque
lettre de la police Georgia (table plus bas), et garde une marge. À la fin, il relit le fichier et le compare à
la page, caractère par caractère.

Aucune dépendance : un .pptx est un zip de fichiers XML, écrits ici à la main.
"""
import datetime
import html
import os
import re
import uuid
import zipfile

from manifeste_word import (FOLDER, LONG, ROOT, SHORT, SOURCE, Run, compare, esc, manifesto, read, reference,
                            signs, stop)

IN, PT = 914400, 72.0                 # une diapositive se mesure en EMU : 914 400 par pouce, 72 points par pouce
WIDE, HIGH = 13.333, 7.5              # 16:9
X0, FULL = 0.75, 11.833               # la marge de gauche et la largeur utile, en pouces
BOOK, HEADING, SANS = "+mn-lt", "+mj-lt", "Arial"     # les deux premières sont les polices du thème (Georgia)

# Les cadres de chaque sorte de diapositive : x, y, largeur, hauteur, en pouces.
COVER_TITLE, COVER_BODY = (1.0, 1.8, 11.333, 2.3), (1.667, 4.35, 10.0, 2.2)
PART_TITLE = (0.75, 3.3, 10.5, 2.4)
SHORT_TITLE, SHORT_BODY = (0.75, 0.8, 11.833, 0.9), (0.75, 2.05, 10.6, 4.65)
LONG_TITLE = (0.75, 0.72, 11.833, 0.5)
COLUMN, GAP, LONG_Y, LONG_H = 5.7, 0.433, 1.42, 5.35
LONG_BODY = ((X0, LONG_Y, COLUMN, LONG_H), (X0 + COLUMN + GAP, LONG_Y, COLUMN, LONG_H))
SHORT_SIZES = (20, 18, 16)                            # en points ; le texte court prend la plus grande qui tient
LONG_SIZES = (14, 13, 12, 11)                         # le texte long : une seule diapositive si possible, puis la plus grande
TABLE_SIZE, FIGURE_BEFORE, FIGURE_AFTER, RATINGS_H = 12, 6.0, 14.0, 84.0     # tableaux et dessin : points

# La largeur de chaque caractère de Georgia, en millièmes de la taille du texte (mesurée avec CoreText).
def table(text):
    return {int(code): int(width) for code, width in (pair.split(":") for pair in text.split())}


REGULAR = table(
    "32:241 33:331 37:817 39:215 40:375 41:375 43:643 44:270 45:374 46:270 47:469 48:614 49:430 50:559 51:552 "
    "52:565 53:528 54:566 55:502 56:596 57:566 58:313 59:313 61:643 63:479 65:671 66:654 67:642 68:749 69:653 "
    "70:599 71:725 72:815 73:390 74:518 75:694 76:604 77:927 78:767 79:744 80:610 81:744 82:702 83:561 84:619 "
    "85:756 86:667 87:976 88:710 89:615 90:602 97:504 98:560 99:454 100:574 101:483 102:325 103:509 104:582 "
    "105:293 106:292 107:536 108:286 109:881 110:591 111:539 112:571 113:560 114:410 115:432 116:345 117:575 "
    "118:497 119:737 120:505 121:492 122:444 160:241 171:581 176:419 183:279 186:500 187:581 192:671 199:642 "
    "201:653 224:504 226:504 230:737 231:454 232:483 233:483 234:483 235:483 238:293 244:539 249:575 251:575 "
    "252:575 339:816 8211:643 8217:227 8722:643")
BOLD = table(
    "32:254 33:376 37:879 39:269 40:447 41:447 43:703 44:328 45:379 46:328 47:472 48:701 49:490 50:626 51:625 "
    "52:649 53:599 54:648 55:554 56:676 57:648 58:367 59:367 61:703 63:548 65:758 66:757 67:715 68:834 69:721 "
    "70:671 71:807 72:913 73:446 74:595 75:817 76:686 77:1023 78:839 79:820 80:701 81:820 82:797 83:649 84:684 "
    "85:833 86:762 87:1126 88:809 89:732 90:689 97:596 98:646 99:531 100:663 101:572 102:393 103:577 104:680 "
    "105:354 106:346 107:632 108:344 109:1016 110:690 111:636 112:658 113:648 114:520 115:513 116:397 117:677 "
    "118:567 119:863 120:588 121:562 122:525 160:254 171:610 176:420 183:338 186:552 187:610 192:758 199:715 "
    "201:721 224:596 226:596 230:857 231:531 232:572 233:572 234:572 235:572 238:354 244:636 249:677 251:677 "
    "252:677 339:938 8211:703 8217:269 8722:703")


# ---------------------------------------------------------------- mesurer

def plain(runs):
    return "".join(run.text for run in runs)


def wide(text, size, bold=False):
    widths = BOLD if bold else REGULAR
    return sum(widths.get(ord(char), 620) for char in text) * size / 1000.0


def lines(text, size, room, bold=False):
    """Le nombre de lignes d'un paragraphe dans une largeur donnée (en points). Ce calcul tombe juste avec le rendu
    d'Apple ; une petite marge reste, parce que PowerPoint ne coupe pas forcément au même mot."""
    room, count, used, gap = room * 0.985, 1, 0.0, wide(" ", size, bold)
    for word in text.split(" "):
        length = wide(word, size, bold)
        if used and used + gap + length > room:
            count, used = count + 1, length
        else:
            used += (gap if used else 0) + length
    return count


def form(kind, base):
    """La forme d'un paragraphe quand le texte courant est en `base` points."""
    look = dict(size=base, bold=False, italic=False, color="tx1", font=BOOK, before=0.0, after=base * 0.5)
    if kind == "callout":
        look.update(size=base + 1, bold=True)
    elif kind == "quote":
        look.update(size=base + 1, italic=True, color="tx2")
    elif kind == "h3":
        look.update(size=base + 4, italic=True, color="tx2", before=base * 0.5, after=base * 0.35)
    elif kind == "h4":
        look.update(size=base + 2, italic=True, color="tx2", before=base * 0.35, after=base * 0.3)
    elif kind == "author":
        look.update(size=max(11, base - 5), color="accent2", font=SANS, before=base * 0.3, after=0)
    elif kind == "dedicace":
        look.update(size=base - 1, italic=True, before=base * 0.9, after=0)
    look["pitch"] = round(look["size"] * 1.27, 1)          # l'interligne, fixe : la hauteur d'un texte se calcule
    return look


def measure(block, width, size, pad=8):
    """Un tableau dans une largeur donnée (en points) : ses lignes, la largeur de ses colonnes, la hauteur de ses
    lignes. Une colonne courte garde sa largeur naturelle, les autres se partagent le reste."""
    rows = [[(True, cell) for cell in block["head"]]] + block["rows"]
    count = len(block["head"])
    needs = [max(wide(plain(row[i][1]), size, row[i][0]) for row in rows) + 18 for i in range(count)]
    widths, left, todo = [0.0] * count, width, list(range(count))
    while todo:
        share = left / len(todo)
        fits = [i for i in todo if needs[i] <= share]
        for i in fits or todo:
            widths[i] = needs[i] if fits else share
        left -= sum(needs[i] for i in fits)
        todo = [i for i in todo if i not in fits] if fits else []
    widths = [w * width / sum(widths) for w in widths]
    pitch = round(size * 1.3, 1)
    heights = [max(lines(plain(cell), size, w - 16, strong) for (strong, cell), w in zip(row, widths)) * pitch + 2 * pad
               for row in rows]
    return rows, widths, heights


def tall(block, base, room):
    """La hauteur d'un bloc dans une colonne, en points."""
    kind = block["kind"]
    if kind == "table":
        return FIGURE_BEFORE + sum(measure(block, room, TABLE_SIZE)[2]) + FIGURE_AFTER
    if kind == "ratings":
        return FIGURE_BEFORE + RATINGS_H + FIGURE_AFTER
    look = form(kind, base)
    return look["before"] + lines(plain(block["runs"]), look["size"], room, look["bold"]) * look["pitch"] + look["after"]


def pack(blocks, base, room, height, strict=True):
    """Range des paragraphes en colonnes, sans en couper un, et sans laisser un intertitre seul en bas."""
    columns, column, used = [], [], 0.0
    for index, block in enumerate(blocks):
        size = need = tall(block, base, room)
        if block["kind"] in ("h3", "h4") and index + 1 < len(blocks):
            need += tall(blocks[index + 1], base, room)
        if column and used + need > height:
            columns.append(column)
            column, used = [], 0.0
        if strict and size > height:
            stop("Un paragraphe est trop long pour une colonne : « %s… »." % plain(block["runs"])[:50])
        column.append(block)
        used += size
    return columns + ([column] if column else [])


def spread(blocks, base, room, height):
    """Les mêmes paragraphes sur le même nombre de diapositives, mais en colonnes de hauteur voisine : pas de
    diapositive pleine suivie d'une phrase seule. On cherche la plus petite hauteur de colonne qui suffit."""
    most = len(pack(blocks, base, room, height))
    most += most % 2                                  # deux colonnes par diapositive
    low, high = 0.0, height
    for _ in range(14):
        middle = (low + high) / 2
        if len(pack(blocks, base, room, middle, strict=False)) <= most:
            high = middle
        else:
            low = middle
    return pack(blocks, base, room, high, strict=False)       # le premier rangement a déjà vérifié que tout tient


# ---------------------------------------------------------------- le XML d'une diapositive

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS = ('xmlns:a="%s" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"' % A)
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
GROUP = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm>'
         '<a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>')


def emu(inches):
    return int(round(inches * IN))


def frame(box):
    return '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>' % tuple(emu(value) for value in box)


def fill(color):
    return '<a:solidFill><a:schemeClr val="%s"/></a:solidFill>' % color


def body_pr(anchor="t", fit=False):
    return ('<a:bodyPr vert="horz" wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="%s">%s'
            '</a:bodyPr>' % (anchor, "<a:normAutofit/>" if fit else "<a:noAutofit/>"))


class Slide:
    def __init__(self, layout, dark=False):
        self.layout, self.dark, self.shapes, self.links, self.count = layout, dark, [], [], 1

    def ident(self):
        self.count += 1
        return self.count

    def link(self, url):
        if url not in self.links:
            self.links.append(url)
        return "rId%d" % (self.links.index(url) + 2)

    def para(self, runs, size, color="tx1", font=BOOK, bold=False, italic=False, caps=False, before=0.0, after=0.0,
             pitch=None, align="l", breaks=False):
        """Un paragraphe. `breaks` : sur la couverture, l'italique du titre passe à la ligne, comme sur la page."""
        inner = ""
        for index, run in enumerate(runs):
            attrs = ' lang="fr-FR" sz="%d"' % round(size * 100)
            attrs += ' b="1"' if bold or run.b else ""
            attrs += ' i="1"' if italic or run.i else ""
            attrs += ' u="sng"' if run.url else ""
            attrs += ' baseline="30000"' if run.sup else ""
            attrs += ' cap="all" spc="120"' if caps else ""
            tone = "tx2" if run.tone or run.url or (breaks and run.i) else color
            link = '<a:hlinkClick r:id="%s"/>' % self.link(run.url) if run.url else ""
            if breaks and run.i and index:
                inner += '<a:br><a:rPr lang="fr-FR" sz="%d" dirty="0"/></a:br>' % round(size * 100)
            inner += ('<a:r><a:rPr%s dirty="0">%s<a:latin typeface="%s"/><a:cs typeface="%s"/>%s</a:rPr>'
                      '<a:t>%s</a:t></a:r>' % (attrs, fill(tone), font, font, link, esc(run.text)))
        return ('<a:p><a:pPr marL="0" indent="0" algn="%s"><a:lnSpc><a:spcPts val="%d"/></a:lnSpc><a:spcBef>'
                '<a:spcPts val="%d"/></a:spcBef><a:spcAft><a:spcPts val="%d"/></a:spcAft><a:buNone/></a:pPr>%s'
                '<a:endParaRPr lang="fr-FR" sz="%d" dirty="0"/></a:p>'
                % (align, round((pitch or size * 1.3) * 100), round(before * 100), round(after * 100), inner,
                   round(size * 100)))

    def block(self, block, base, color=None):
        look = form(block["kind"], base)
        return self.para(block["runs"], look["size"], color or look["color"], look["font"], look["bold"],
                         look["italic"], before=look["before"], after=look["after"], pitch=look["pitch"])

    def text(self, name, box, paragraphs, holder=None, anchor="t", fit=False):
        """Un cadre de texte. `holder` : c'est un emplacement prévu par le modèle de la diapositive (titre, texte)."""
        if holder:
            kind, shape = '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph %s/></p:nvPr>' % holder, ""
        else:
            kind, shape = '<p:cNvSpPr txBox="1"/><p:nvPr/>', '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/>'
        self.shapes.append(
            '<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/>%s</p:nvSpPr><p:spPr>%s%s</p:spPr><p:txBody>%s<a:lstStyle/>'
            '%s</p:txBody></p:sp>' % (self.ident(), esc(name), kind, frame(box), shape, body_pr(anchor, fit),
                                      "".join(paragraphs)))

    def rect(self, name, box, color):
        self.shapes.append(
            '<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>%s<a:prstGeom '
            'prst="rect"><a:avLst/></a:prstGeom>%s<a:ln><a:noFill/></a:ln></p:spPr></p:sp>'
            % (self.ident(), esc(name), frame(box), fill(color)))

    def grid(self, block, x, y, width, size, pad=8):
        """Un tableau : des filets horizontaux seulement, comme sur la page. Rend sa hauteur, en pouces."""
        rows, widths, heights = measure(block, width * PT, size, pad)
        rule = '<a:ln%s w="9525" cap="flat" cmpd="sng" algn="ctr">' + fill("accent4") + '<a:prstDash val="solid"/></a:ln%s>'
        none = '<a:ln%s w="0"><a:noFill/></a:ln%s>'
        inner = ""
        for row, height in zip(rows, heights):
            inner += '<a:tr h="%d">' % emu(height / PT)
            for strong, cell in row:
                inner += ('<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>%s</a:txBody><a:tcPr marL="%d" marR="%d" marT="%d" '
                          'marB="%d" anchor="ctr">%s%s%s%s<a:noFill/></a:tcPr></a:tc>'
                          % (self.para(cell, size, bold=strong), emu(8 / PT), emu(8 / PT), emu(pad / PT),
                             emu(pad / PT), none % ("L", "L"), none % ("R", "R"), rule % ("T", "T"), rule % ("B", "B")))
            inner += "</a:tr>"
        self.shapes.append(
            '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="%d" name="Tableau"/><p:cNvGraphicFramePr>'
            '<a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr><p:xfrm>'
            '<a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></p:xfrm><a:graphic><a:graphicData '
            'uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr firstRow="1"/><a:tblGrid>%s'
            '</a:tblGrid>%s</a:tbl></a:graphicData></a:graphic></p:graphicFrame>'
            % (self.ident(), emu(x), emu(y), emu(width), emu(sum(heights) / PT),
               "".join('<a:gridCol w="%d"/>' % emu(w / PT) for w in widths), inner))
        return sum(heights) / PT

    def xml(self):
        back = '<p:bg><p:bgPr>%s<a:effectLst/></p:bgPr></p:bg>' % fill("tx2") if self.dark else ""
        return (HEAD + '<p:sld %s><p:cSld>%s<p:spTree>%s%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/>'
                '</p:clrMapOvr></p:sld>' % (NS, back, GROUP, "".join(self.shapes)))


# ---------------------------------------------------------------- composer les diapositives

class Deck:
    def __init__(self):
        self.slides, self.sections, self.chrome = [], [], []

    def section(self, name):
        self.sections.append((name, []))

    def new(self, layout, over=None, tag=None, dark=False, own=False):
        """Une diapositive, avec ce qui aide à s'y retrouver : en haut à gauche `over` (le nom de la partie), en haut à
        droite `tag` (le repère), en bas le numéro. `own` : `over` est du texte du manifeste, pas un ajout."""
        slide = Slide(layout, dark)
        self.slides.append(slide)
        self.sections[-1][1].append(len(self.slides))
        quiet = "accent3" if dark else "accent2"
        if over:
            slide.text("Partie", (X0, 0.42, 8.0, 0.3), [slide.para(over, 10, quiet, SANS, caps=True)])
            if not own:
                self.chrome.append(plain(over))
        if tag:
            slide.text("Repère", (X0 + FULL - 4.0, 0.42, 4.0, 0.3),
                       [slide.para([Run(tag)], 10, "tx2", SANS, caps=True, align="r")])
            self.chrome.append(tag)
        number = str(len(self.slides))
        slide.text("Numéro", (X0 + FULL - 1.0, 6.95, 1.0, 0.25), [
            '<a:p><a:pPr algn="r"/><a:fld id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}" type="slidenum"><a:rPr '
            'lang="fr-FR" sz="900" dirty="0">%s<a:latin typeface="%s"/></a:rPr><a:t>%s</a:t></a:fld></a:p>'
            % (fill(quiet), SANS, number)])
        self.chrome.append(number)
        return slide

    def title(self, slide, box, runs, size, color="tx2", repeated=False, anchor="b"):
        if wide(plain(runs), size) > box[2] * PT * 0.97:
            stop("Le titre « %s » ne tient pas sur une ligne." % plain(runs))
        slide.text("Titre", box, [slide.para(runs, size, color, HEADING, pitch=size * 1.12)], 'type="title"', anchor)
        if repeated:
            self.chrome.append(plain(runs))

    def short(self, title, blocks, over=None, tag=None, added=False):
        """Un titre et un texte court, dans la plus grande taille qui tient."""
        room, height = SHORT_BODY[2] * PT, SHORT_BODY[3] * PT - 6
        base = next((size for size in SHORT_SIZES if sum(tall(b, size, room) for b in blocks) <= height), None)
        if base is None:
            stop("Le texte court de « %s » ne tient pas sur une diapositive en %d points." % (plain(title), SHORT_SIZES[-1]))
        slide = self.new(3, over, tag)
        self.title(slide, SHORT_TITLE, title, 32, repeated=added)
        slide.text("Texte", SHORT_BODY, [slide.block(block, base) for block in blocks], 'type="body" idx="1"', fit=True)
        return slide

    @staticmethod
    def pages(blocks, base):
        """La répartition d'un texte long en diapositives, pour une taille de texte donnée."""
        room, height = COLUMN * PT, LONG_H * PT - 6
        pages, run = [], []
        for block in blocks + [None]:
            big = block is not None and block["kind"] == "table" and len(block["rows"]) > 4
            if block is not None and not big:
                run.append(block)
                continue
            lead = []
            if big and run and sum(tall(b, base, FULL * PT) for b in run) <= 70:
                lead, run = run, []
            columns = spread(run, base, room, height)
            pages += [("text", columns[i:i + 2]) for i in range(0, len(columns), 2)]
            pages += [("table", (lead, block))] if big else []
            run = []
        return pages

    def long(self, title, blocks, over=None, label=None, own=False):
        """Un texte long : le moins de diapositives possible (une, le plus souvent), dans la plus grande taille qui le
        permet. Un petit tableau reste dans le fil du texte ; un grand a sa diapositive, avec les phrases qui l'annoncent."""
        base = min(LONG_SIZES, key=lambda size: (len(self.pages(blocks, size)), -size))
        pages = self.pages(blocks, base)
        for index, (kind, content) in enumerate(pages):
            count = "%d/%d" % (index + 1, len(pages)) if len(pages) > 1 else ""
            tag = " · ".join(part for part in (label, count) if part)
            slide = self.new(4 if kind == "text" else 5, over, tag or None, own=own and not index)
            self.title(slide, LONG_TITLE, title, 22, repeated=bool(index) or not own)
            if kind == "text":
                for place, column in enumerate(content):
                    self.column(slide, place, column, base)
            else:
                lead, block = content
                y = 1.75
                if lead:
                    size = sum(tall(b, base, FULL * PT) for b in lead) / PT
                    slide.text("Texte", (X0, LONG_Y, FULL, size), [slide.block(b, base) for b in lead])
                    y = LONG_Y + size + 0.1
                slide.grid(block, X0, y, FULL, TABLE_SIZE, pad=6)

    def column(self, slide, place, blocks, base):
        """Une colonne : du texte, et à leur place les petits tableaux et le dessin, posés d'après la hauteur du texte."""
        x, y, room, groups = LONG_BODY[place][0], LONG_Y, COLUMN * PT, []
        for block in blocks:
            if block["kind"] in ("table", "ratings"):
                groups.append(block)
            elif groups and isinstance(groups[-1], list):
                groups[-1].append(block)
            else:
                groups.append([block])
        holder = 'type="body" %sidx="%d"' % ('sz="half" ' if place else "", place + 1)
        for index, group in enumerate(groups):
            last = index == len(groups) - 1
            if isinstance(group, list):
                size = LONG_Y + LONG_H - y if last else sum(tall(b, base, room) for b in group) / PT
                slide.text("Texte, colonne %d" % (place + 1), (x, y, COLUMN, size),
                           [slide.block(b, base) for b in group], holder, fit=last)
                holder, y = None, y + size
            elif group["kind"] == "table":
                y += FIGURE_BEFORE / PT
                y += slide.grid(group, x, y, COLUMN, TABLE_SIZE) + FIGURE_AFTER / PT
            else:
                y += FIGURE_BEFORE / PT
                self.ratings(slide, group, x, y)
                y += (RATINGS_H + FIGURE_AFTER) / PT

    def ratings(self, slide, block, x, y):
        """Le dessin des avis : deux parts, 60 % et 40 %, et leur légende."""
        left = COLUMN * 0.6
        slide.text("Légende", (x, y, COLUMN - 1.6, 0.25), [slide.para(block["title"], 11, "accent2", SANS)])
        slide.text("Mention", (x + COLUMN - 1.6, y, 1.6, 0.25), [slide.para(block["tag"], 11, "accent2", SANS, align="r")])
        slide.rect("Part de gauche", (x, y + 0.32, left, 0.4), "tx2")
        slide.rect("Part de droite", (x + left, y + 0.32, COLUMN - left, 0.4), "accent6")
        slide.text("Part de gauche, texte", (x, y + 0.84, left, 0.3), [slide.para(block["parts"][0], 14)])
        slide.text("Part de droite, texte", (x + left, y + 0.84, COLUMN - left, 0.3),
                   [slide.para(block["parts"][1], 14, align="r")])


def chapters(blocks):
    """Regroupe les blocs du manifeste : la couverture, l'ouverture, les parties, les textes, le dernier mot, les notes."""
    out, current, mode = [], None, "body"
    for index, block in enumerate(blocks):
        kind = block["kind"]
        following = blocks[index + 1]["kind"] if index + 1 < len(blocks) else None
        if block.get("cover") or (current and current["type"] == "cover" and kind in ("title", "subtitle", "promise")):
            if not current:
                current = dict(type="cover", blocks=[])
                out.append(current)
            current["blocks"].append(block)
        elif kind == "micro" and block.get("added"):
            current, mode = dict(type="finale", title=block, body=[]), "body"
            out.append(current)
        elif kind == "micro" and block.get("center"):
            out.append(dict(type="end", block=block))
        elif kind == "micro":
            current, mode = dict(type="opening", over=block, title=None, body=[]), "body"
            out.append(current)
        elif kind == "h1" and current["type"] == "opening" and current["title"] is None:
            current["title"] = block
        elif kind == "h1":
            current = dict(type="notes", title=block, sources=[]) if following == "notice" else dict(type="part", title=block)
            out.append(current)
        elif kind == "h2":
            current, mode = dict(type="text", title=block, body=[], short=[], long=[]), "body"
            out.append(current)
        elif kind == "label":
            mode = "short" if block["runs"][0].text == SHORT else "long"
        elif kind == "notice":
            current["notice"] = block
        elif kind == "source":
            current["sources"].append(block)
        else:
            current[mode].append(block)
    return out


def build(blocks):
    deck, part = Deck(), None
    for chapter in chapters(blocks):
        kind = chapter["type"]
        if kind == "cover":
            deck.section("Ouverture")
            micro, title, axe, promise, sign = chapter["blocks"]
            slide = deck.new(1)
            slide.text("Surtitre", (X0, 1.3, FULL, 0.3), [slide.para(micro["runs"], 12, "accent2", SANS, caps=True, align="ctr")])
            slide.text("Titre", COVER_TITLE, [slide.para(title["runs"], 60, "tx1", HEADING, pitch=66, align="ctr", breaks=True)],
                       'type="ctrTitle"', anchor="ctr")
            slide.text("Sous-titre", COVER_BODY, [
                slide.para(axe["runs"], 22, after=16, align="ctr"),
                slide.para(promise["runs"], 18, "tx2", italic=True, after=22, align="ctr"),
                slide.para(sign["runs"], 16, "accent5", align="ctr")], 'type="subTitle" idx="1"')
        elif kind == "opening":
            part = chapter["over"]["runs"]
            deck.long(chapter["title"]["runs"], chapter["body"], part, own=True)
        elif kind == "part":
            runs = chapter["title"]["runs"]
            number, title = (runs[0].text.strip(), runs[1:]) if runs[0].tone else ("", runs)
            deck.section(" ".join(piece for piece in (number, plain(title)) if piece))
            slide = deck.new(2, dark=True)
            if number:
                slide.text("Numéro de la partie", (X0, 1.7, 4.0, 1.5),
                           [slide.para([Run(number)], 88, "accent3", HEADING, italic=True, pitch=100)])
            slide.text("Titre", PART_TITLE, [slide.para(title, 44, "bg1", HEADING, pitch=52)], 'type="title"')
            part = ([Run(number + " · ")] if number else []) + title
        elif kind == "text" and chapter["short"]:
            deck.short(chapter["title"]["runs"], chapter["short"], part, SHORT)
            deck.long(chapter["title"]["runs"], chapter["long"], part, LONG)
        elif kind == "text":
            deck.short(chapter["title"]["runs"], chapter["body"], part)
        elif kind == "finale":
            deck.section(plain(chapter["title"]["runs"]))
            deck.short(chapter["title"]["runs"], chapter["body"], added=True)
        elif kind == "notes":
            title = chapter["title"]["runs"]
            deck.section(plain(title))
            notice = dict(chapter["notice"], kind="p")
            deck.short(title, [notice])
            sources(deck, title, chapter["sources"])
        elif kind == "end":
            slide = deck.slides[-1]
            slide.text("Opidia", (X0, 6.95, 6.0, 0.25), [slide.para(chapter["block"]["runs"], 9, "accent2", SANS)])
    return deck


def sources(deck, title, entries):
    """Les références : la source, le titre (un lien) et la précision, sur deux colonnes."""
    room, height = COLUMN * PT, LONG_H * PT - 6
    looks = (("head", 10, "accent2", SANS, False, 2), ("title", 13, "tx2", BOOK, True, 2), ("note", 11, "tx1", BOOK, False, 12))

    def tall_entry(entry):
        return sum(lines(plain(entry[key]), size, room) * round(size * 1.3, 1) + after for key, size, _, _, _, after in looks)

    columns, column, used = [], [], 0.0
    for entry in entries:
        size = tall_entry(entry)
        if column and used + size > height:
            columns.append(column)
            column, used = [], 0.0
        column.append(entry)
        used += size
    columns.append(column)
    pairs = [columns[i:i + 2] for i in range(0, len(columns), 2)]
    for index, pair in enumerate(pairs):
        slide = deck.new(4, tag="%d/%d" % (index + 1, len(pairs)))
        deck.title(slide, LONG_TITLE, title, 22, repeated=True)
        for place, column in enumerate(pair):
            slide.text("Références, colonne %d" % (place + 1), LONG_BODY[place], [
                slide.para(entry[key], size, color, font, italic=italic, after=after)
                for entry in column for key, size, color, font, italic, after in looks],
                'type="body" %sidx="%d"' % ('sz="half" ' if place else "", place + 1), fit=True)


# ---------------------------------------------------------------- le thème, le masque, les modèles de diapositive

THEME = (HEAD + '<a:theme xmlns:a="%s" name="Opidia"><a:themeElements><a:clrScheme name="Opidia">'
         '<a:dk1><a:srgbClr val="1C211E"/></a:dk1><a:lt1><a:srgbClr val="FBFAF7"/></a:lt1>'
         '<a:dk2><a:srgbClr val="305C4A"/></a:dk2><a:lt2><a:srgbClr val="EEF0E9"/></a:lt2>'
         '<a:accent1><a:srgbClr val="305C4A"/></a:accent1><a:accent2><a:srgbClr val="5E675F"/></a:accent2>'
         '<a:accent3><a:srgbClr val="B1D6BE"/></a:accent3><a:accent4><a:srgbClr val="D8D9D2"/></a:accent4>'
         '<a:accent5><a:srgbClr val="2E342F"/></a:accent5><a:accent6><a:srgbClr val="C9DDD1"/></a:accent6>'
         '<a:hlink><a:srgbClr val="305C4A"/></a:hlink><a:folHlink><a:srgbClr val="5E675F"/></a:folHlink></a:clrScheme>'
         '<a:fontScheme name="Opidia"><a:majorFont><a:latin typeface="Georgia"/><a:ea typeface=""/><a:cs typeface=""/>'
         '</a:majorFont><a:minorFont><a:latin typeface="Georgia"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>'
         '</a:fontScheme><a:fmtScheme name="Opidia"><a:fillStyleLst>{fill}{fill}{fill}</a:fillStyleLst><a:lnStyleLst>'
         '<a:ln w="6350">{fill}</a:ln><a:ln w="12700">{fill}</a:ln><a:ln w="19050">{fill}</a:ln></a:lnStyleLst>'
         '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle>'
         '<a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst>{fill}{fill}{fill}'
         '</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>'
         ).replace("{fill}", '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>') % A

LEVEL = 'defTabSz="914400" rtl="0" eaLnBrk="1" latinLnBrk="0" hangingPunct="1"'


def fonts(kind):
    return '<a:latin typeface="+%s-lt"/><a:ea typeface="+%s-ea"/><a:cs typeface="+%s-cs"/>' % (kind, kind, kind)


def holder(ident, name, kind, box, size, color="tx1", anchor="t", align="l", sample="Texte"):
    """Un emplacement dans un modèle : sa place, sa taille de texte, sa couleur."""
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr>'
            '<p:ph %s/></p:nvPr></p:nvSpPr><p:spPr>%s</p:spPr><p:txBody>%s<a:lstStyle><a:lvl1pPr marL="0" indent="0" '
            'algn="%s"><a:buNone/><a:defRPr sz="%d">%s</a:defRPr></a:lvl1pPr></a:lstStyle><a:p><a:r><a:rPr lang="fr-FR" '
            'dirty="0"/><a:t>%s</a:t></a:r></a:p></p:txBody></p:sp>'
            % (ident, name, kind, frame(box), body_pr(anchor, True), align, size * 100, fill(color), sample))


TITLE, TEXT = 'type="title"', 'type="body" idx="1"'
LAYOUTS = (
    ("Couverture", "title", False, holder(2, "Titre", 'type="ctrTitle"', COVER_TITLE, 60, "tx1", "ctr", "ctr", "Titre")
     + holder(3, "Sous-titre", 'type="subTitle" idx="1"', COVER_BODY, 22, align="ctr")),
    ("Partie", "secHead", True, holder(2, "Titre", TITLE, PART_TITLE, 44, "bg1", sample="Titre")),
    ("Titre et texte court", "obj", False, holder(2, "Titre", TITLE, SHORT_TITLE, 32, "tx2", "b", sample="Titre")
     + holder(3, "Texte", TEXT, SHORT_BODY, 18)),
    ("Titre et texte long", "twoObj", False, holder(2, "Titre", TITLE, LONG_TITLE, 22, "tx2", "b", sample="Titre")
     + holder(3, "Texte, colonne 1", TEXT, LONG_BODY[0], 14)
     + holder(4, "Texte, colonne 2", 'type="body" sz="half" idx="2"', LONG_BODY[1], 14)),
    ("Titre et tableau", "titleOnly", False, holder(2, "Titre", TITLE, LONG_TITLE, 22, "tx2", "b", sample="Titre")),
)


def layout(name, kind, dark, shapes):
    back = '<p:bg><p:bgPr>%s<a:effectLst/></p:bgPr></p:bg>' % fill("tx2") if dark else ""
    return (HEAD + '<p:sldLayout %s type="%s" preserve="1"><p:cSld name="%s">%s<p:spTree>%s%s</p:spTree></p:cSld>'
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>' % (NS, kind, name, back, GROUP, shapes))


def master():
    def level(kind, size, color, spacing):
        return ('<a:lvl1pPr marL="0" indent="0" algn="l" %s><a:lnSpc><a:spcPct val="%d"/></a:lnSpc><a:spcBef>'
                '<a:spcPts val="0"/></a:spcBef><a:buNone/><a:defRPr sz="%d" kern="1200">%s%s</a:defRPr></a:lvl1pPr>'
                % (LEVEL, spacing, size, fill(color), fonts(kind)))

    return (HEAD + '<p:sldMaster %s><p:cSld><p:bg><p:bgPr>%s<a:effectLst/></p:bgPr></p:bg><p:spTree>%s%s%s</p:spTree>'
            '</p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
            'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
            '<p:sldLayoutIdLst>%s</p:sldLayoutIdLst><p:txStyles><p:titleStyle>%s</p:titleStyle><p:bodyStyle>%s'
            '</p:bodyStyle><p:otherStyle><a:defPPr><a:defRPr lang="fr-FR"/></a:defPPr>%s</p:otherStyle></p:txStyles>'
            '</p:sldMaster>'
            % (NS, fill("bg1"), GROUP, holder(2, "Titre", TITLE, SHORT_TITLE, 32, "tx2", "b", sample="Titre"),
               holder(3, "Texte", TEXT, SHORT_BODY, 18),
               "".join('<p:sldLayoutId id="%d" r:id="rId%d"/>' % (2147483649 + n, n + 1) for n in range(len(LAYOUTS))),
               level("mj", 3200, "tx2", 100000), level("mn", 1800, "tx1", 110000), level("mn", 1800, "tx1", 100000)))


# ---------------------------------------------------------------- écrire le fichier

def rels(*items):
    kinds = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    return (HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>'
            % "".join('<Relationship Id="rId%d" Type="%s%s" Target="%s"%s/>'
                      % (n + 1, "" if kind.startswith("http") else kinds, kind, esc(target),
                         ' TargetMode="External"' if kind == "hyperlink" else "")
                      for n, (kind, target) in enumerate(items)))


def save(path, deck, title, author, day):
    count, models = len(deck.slides), len(LAYOUTS)
    files = {}
    sections = "".join(
        '<p14:section name="%s" id="{%s}"><p14:sldIdLst>%s</p14:sldIdLst></p14:section>'
        % (esc(name), str(uuid.uuid5(uuid.NAMESPACE_URL, "opidia/manifeste/" + name)).upper(),
           "".join('<p14:sldId id="%d"/>' % (255 + number) for number in numbers)) for name, numbers in deck.sections)
    files["ppt/presentation.xml"] = (
        HEAD + '<p:presentation %s saveSubsetFonts="1"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/>'
        '</p:sldMasterIdLst><p:sldIdLst>%s</p:sldIdLst><p:sldSz cx="%d" cy="%d"/><p:notesSz cx="6858000" cy="9144000"/>'
        '<p:defaultTextStyle><a:defPPr><a:defRPr lang="fr-FR"/></a:defPPr><a:lvl1pPr marL="0" algn="l" %s><a:defRPr '
        'sz="1800" kern="1200">%s%s</a:defRPr></a:lvl1pPr></p:defaultTextStyle><p:extLst><p:ext '
        'uri="{521415D9-36F7-43E2-AB2F-B90AF26B5E84}"><p14:sectionLst '
        'xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main">%s</p14:sectionLst></p:ext></p:extLst>'
        '</p:presentation>'
        % (NS, "".join('<p:sldId id="%d" r:id="rId%d"/>' % (256 + n, n + 4) for n in range(count)),
           emu(WIDE), emu(HIGH), LEVEL, fill("tx1"), fonts("mn"), sections))
    files["ppt/_rels/presentation.xml.rels"] = rels(
        ("slideMaster", "slideMasters/slideMaster1.xml"), ("theme", "theme/theme1.xml"),
        ("tableStyles", "tableStyles.xml"), *(("slide", "slides/slide%d.xml" % (n + 1)) for n in range(count)))
    files["ppt/tableStyles.xml"] = HEAD + '<a:tblStyleLst xmlns:a="%s" def="{5C22544A-7EE6-4342-B048-85BB5CBF62A6}"/>' % A
    files["ppt/theme/theme1.xml"] = THEME
    files["ppt/slideMasters/slideMaster1.xml"] = master()
    files["ppt/slideMasters/_rels/slideMaster1.xml.rels"] = rels(
        *(("slideLayout", "../slideLayouts/slideLayout%d.xml" % (n + 1)) for n in range(models)),
        ("theme", "../theme/theme1.xml"))
    for n, model in enumerate(LAYOUTS):
        files["ppt/slideLayouts/slideLayout%d.xml" % (n + 1)] = layout(*model)
        files["ppt/slideLayouts/_rels/slideLayout%d.xml.rels" % (n + 1)] = rels(("slideMaster", "../slideMasters/slideMaster1.xml"))
    for n, slide in enumerate(deck.slides):
        files["ppt/slides/slide%d.xml" % (n + 1)] = slide.xml()
        files["ppt/slides/_rels/slide%d.xml.rels" % (n + 1)] = rels(
            ("slideLayout", "../slideLayouts/slideLayout%d.xml" % slide.layout), *(("hyperlink", url) for url in slide.links))
    stamp = day.strftime("%Y-%m-%dT00:00:00Z")
    files["docProps/core.xml"] = (
        HEAD + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>%s</dc:title><dc:creator>%s</dc:creator>'
        '<dc:language>fr-FR</dc:language><dcterms:created xsi:type="dcterms:W3CDTF">%s</dcterms:created>'
        '<dcterms:modified xsi:type="dcterms:W3CDTF">%s</dcterms:modified></cp:coreProperties>'
        % (esc(title), esc(author), stamp, stamp))
    files["_rels/.rels"] = rels(
        ("officeDocument", "ppt/presentation.xml"),
        ("http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml"))
    kind = "application/vnd.openxmlformats-officedocument.presentationml."
    files["[Content_Types].xml"] = (
        HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/ppt/presentation.xml" ContentType="%spresentation.main+xml"/>'
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="%sslideMaster+xml"/>%s%s'
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        '<Override PartName="/ppt/tableStyles.xml" ContentType="%stableStyles+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '</Types>'
        % (kind, kind,
           "".join('<Override PartName="/ppt/slideLayouts/slideLayout%d.xml" ContentType="%sslideLayout+xml"/>'
                   % (n + 1, kind) for n in range(models)),
           "".join('<Override PartName="/ppt/slides/slide%d.xml" ContentType="%sslide+xml"/>' % (n + 1, kind)
                   for n in range(count)), kind))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ["[Content_Types].xml"] + sorted(name for name in files if name != "[Content_Types].xml"):
            info = zipfile.ZipInfo(name, (day.year, day.month, day.day, 0, 0, 0))     # une date fixe : même manifeste, même fichier
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, files[name].encode("utf-8"))


def main(only=None):
    page = open(SOURCE, encoding="utf-8").read()
    blocks = manifesto(read(page))
    day = datetime.date.fromtimestamp(os.path.getmtime(SOURCE))
    title = "".join(run.text for run in next(b for b in blocks if b["kind"] == "title")["runs"])
    author = re.search(r'<meta name="author" content="([^"]*)"', page)
    deck = build(blocks)

    written = html.unescape("".join(
        "".join(re.findall(r"<a:t>([^<]*)</a:t>", slide.xml())) for slide in deck.slides))
    compare("Le PowerPoint", signs(reference(page)), written, "".join(deck.chrome))

    os.makedirs(FOLDER, exist_ok=True)
    path = os.path.join(FOLDER, "Manifeste-Opidia-%s.pptx" % day.isoformat())
    save(path, deck, title, author.group(1) if author else "", day)
    print("Écrit : %s" % os.path.relpath(path, ROOT))
    print("  %d diapositives. Par partie : %s." % (len(deck.slides), ", ".join(
        "%s (%d)" % (name, len(numbers)) for name, numbers in deck.sections)))
    print("  Comparé à la page, caractère par caractère : tout le texte du manifeste y est, une fois.")
    return deck


if __name__ == "__main__":
    main()
