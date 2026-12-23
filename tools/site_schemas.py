#!/usr/bin/env python3
"""Dessine les sept schémas des pages de pilier et les place dans web/index.html.

Chaque page de pilier commence par un dessin au trait : une fonction par dessin
(personal_ai, no_bots, custom_feed, structured_data, open_source, anonymous, wikipedia).
Pour changer un dessin, modifier sa fonction puis relancer l'outil : il remplace
les schémas déjà présents dans la page, leurs styles et leur description en français.

    python3 tools/site_schemas.py

Aucun appel réseau, aucune dépendance.
"""
import math
import os
import re
import sys

W, H, CX, CY = 880, 320, 440, 160


def f(v):
    s = ('%.1f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def cls(c):
    return ' class="%s"' % c if c else ''


def line(x1, y1, x2, y2, c=''):
    return '<path%s d="M%s %sL%s %s"/>' % (cls(c), f(x1), f(y1), f(x2), f(y2))


def path(d, c=''):
    return '<path%s d="%s"/>' % (cls(c), d)


def circle(cx, cy, r, c=''):
    return '<circle%s cx="%s" cy="%s" r="%s"/>' % (cls(c), f(cx), f(cy), f(r))


def ellipse(cx, cy, rx, ry, c=''):
    return '<ellipse%s cx="%s" cy="%s" rx="%s" ry="%s"/>' % (cls(c), f(cx), f(cy), f(rx), f(ry))


def rect(x, y, w, h, rx=0, c=''):
    return '<rect%s x="%s" y="%s" width="%s" height="%s"%s/>' % (
        cls(c), f(x), f(y), f(w), f(h), ' rx="%s"' % f(rx) if rx else '')


def diamond(x, y, s=5, c='k'):
    return path('M%s %sL%s %sL%s %sL%s %sz' % (f(x - s), f(y), f(x), f(y - s), f(x + s), f(y), f(x), f(y + s)), c)


def text(x, y, s):
    return '<text x="%s" y="%s">%s</text>' % (f(x), f(y), s)


def pt(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def half(r, dy):
    """Half-width of the circle of radius r at the height dy from its centre."""
    return math.sqrt(r * r - dy * dy)


def arc(cx, cy, r, a0, a1, c=''):
    """Arc drawn clockwise on screen, from the angle a0 to the angle a1 (degrees)."""
    x0, y0 = pt(cx, cy, r, a0)
    x1, y1 = pt(cx, cy, r, a1)
    big = 1 if (a1 - a0) % 360 > 180 else 0
    return path('M%s %sA%s %s 0 %d 1 %s %s' % (f(x0), f(y0), f(r), f(r), big, f(x1), f(y1)), c)


def ticks(cx, cy, r1, r2, n, c='', every=0, r0=None):
    d = ''
    for i in range(n):
        ra = r0 if (every and i % every == 0) else r1
        x0, y0 = pt(cx, cy, ra, 360.0 * i / n)
        x1, y1 = pt(cx, cy, r2, 360.0 * i / n)
        d += 'M%s %sL%s %s' % (f(x0), f(y0), f(x1), f(y1))
    return path(d, c)


def group(c, inner):
    return '<g class="%s">%s</g>' % (c, inner)


def person(x, y, c='k'):
    """Small head and shoulders."""
    return circle(x, y - 6, 4.2, c) + path('M%s %sA7.5 7.5 0 0 1 %s %sz' % (f(x - 7.5), f(y + 8.5), f(x + 7.5), f(y + 8.5)), c)


def bot(x, y):
    """Small robot head: box, two eyes, antenna."""
    return (line(x, y - 7, x, y - 12) + circle(x, y - 13.2, 1.7, 'k') + rect(x - 9, y - 7, 18, 14, 2.5, 'w')
            + circle(x - 3.8, y, 1.6, 'k') + circle(x + 3.8, y, 1.6, 'k'))


def cross(x, y, s=5):
    return path('M%s %sL%s %sM%s %sL%s %s' % (f(x - s), f(y - s), f(x + s), f(y + s), f(x - s), f(y + s), f(x + s), f(y - s)), 'b')


def sparkle(cx, cy, r, c='k'):
    k = r * 0.16
    return path('M%s %sQ%s %s %s %sQ%s %s %s %sQ%s %s %s %sQ%s %s %s %sz' % (
        f(cx), f(cy - r), f(cx + k), f(cy - k), f(cx + r), f(cy), f(cx + k), f(cy + k), f(cx), f(cy + r),
        f(cx - k), f(cy + k), f(cx - r), f(cy), f(cx - k), f(cy - k), f(cx), f(cy - r)), c)


# ---------------------------------------------------------------- the seven drawings

def personal_ai():
    """Your votes come in on the left, turn around a personal core, one suggestion comes out."""
    o, R = [], 124
    o.append(circle(CX, CY, R, 'q'))
    for r, angles, spin in [(46, [20, 200], 's1'), (74, [80, 195, 310], 's2'), (102, [10, 130, 250, 305], 's3')]:
        g = circle(CX, CY, r, 'd')
        for i, a in enumerate(angles):
            x, y = pt(CX, CY, r, a)
            g += circle(x, y, 5, 'k' if i % 2 == 0 else 'w')
        o.append(group(spin, g))
    o.append(circle(CX, CY, 26, 'p'))
    o.append(sparkle(CX, CY, 16))
    for y, mx in zip([64, 112, 160, 208, 256], [214, 268, 196, 290, 240]):
        xe = CX - half(R, y - CY)
        o.append(line(0, y, xe, y, 'd fl'))
        o.append(diamond(mx, y))
        o.append(diamond(xe, y, 4, 'w'))
    for y in (224, 160):
        xs = CX + half(R, y - CY)
        o.append(line(xs, y, W, y, 'd q'))
        o.append(diamond(xs, y, 4, 'w'))
    xs = CX + half(R, 96 - CY)
    o.append(line(xs, 96, W, 96))
    o.append(diamond(xs, 96, 4, 'w'))
    o.append(circle(664, 96, 16, 'p'))
    o.append(sparkle(664, 96, 9))
    return ''.join(o)


def no_bots():
    """People pass the gate, bots stop at it."""
    o, R = [], 124
    o.append(circle(CX, CY, R, 'd'))
    o.append(group('s1', ticks(CX, CY, 104, 112, 72, 'q', 6, 100)))
    o.append(circle(CX, CY, 92))
    o.append(circle(CX, CY, 76, 'p'))
    o.append(circle(CX, 138, 17))
    o.append(path('M402 206C402 178 419 166 440 166S478 178 478 206'))
    lanes = [(64, 'p', 226, 642), (112, 'b', 268, 0), (160, 'p', 200, 700), (208, 'b', 244, 0), (256, 'p', 282, 626)]
    for y, kind, xl, xr in lanes:
        dx = half(R, y - CY)
        if kind == 'p':
            o.append(line(0, y, CX - dx, y, 'd fl'))
            o.append(line(CX + dx, y, W, y, 'd fl'))
            o.append(diamond(CX - dx, y))
            o.append(diamond(CX + dx, y))
            o.append(person(xl, y))
            o.append(person(xr, y))
        else:
            o.append(line(0, y, CX - dx, y, 'd fl'))
            o.append(line(CX + dx, y, W, y, 'd q'))
            o.append(bot(xl, y))
            o.append(circle(CX - dx, y, 10, 'w'))
            o.append(cross(CX - dx, y, 4.5))
    o.append(person(96, 64))
    o.append(bot(124, 208))
    o.append(person(790, 256))
    return ''.join(o)


def custom_feed():
    """Three settings, drawn as round sliders, mix the posts that go through."""
    o, R = [], 124
    o.append(circle(CX, CY, R, 'q'))
    for y, left, right in [
        (92, [(204, 0), (270, 1), (110, 0)], [(598, 0), (664, 0), (752, 1)]),
        (160, [(184, 1), (238, 0), (292, 0), (84, 0)], [(590, 1), (654, 0), (718, 0), (806, 1)]),
        (228, [(216, 0), (280, 1), (132, 1)], [(608, 0), (672, 1), (764, 0)]),
    ]:
        dx = half(R, y - CY)
        o.append(line(0, y, CX - dx, y, 'd fl'))
        o.append(line(CX + dx, y, W, y, 'd fl'))
        for x, full in left + right:
            o.append(rect(x - 10, y - 7, 20, 14, 2.5, 'ki' if full else 'w'))
    for r, sweep in [(102, 250), (74, 130), (46, 300)]:
        o.append(arc(CX, CY, r, -90 + sweep, 270, 'd q'))
        o.append(arc(CX, CY, r, -90, -90 + sweep))
        o.append(line(CX, CY - r - 6, CX, CY - r + 6))
        x, y = pt(CX, CY, r, -90 + sweep)
        o.append(circle(x, y, 8, 'w'))
        o.append(circle(x, y, 3, 'k'))
    o.append(circle(CX, CY, 20, 'p'))
    o.append(circle(CX, CY, 4.5, 'k'))
    return ''.join(o)


def structured_data():
    """The votes counted on each of the five values."""
    o, base, bw = [], 244, 48
    xs, hs = [276, 358, 440, 522, 604], [146, 64, 36, 90, 180]
    labels = ['−10', '−3', '0', '+3', '+10']
    o.append(line(CX, 30, CX, base, 'd q'))
    o.append(line(0, base, W, base, 'q'))
    for i, (x, h) in enumerate(zip(xs, hs)):
        top = base - h
        if i < 2:
            o.append(line(0, top, x - bw / 2, top, 'd fl'))
        elif i > 2:
            o.append(line(x + bw / 2, top, W, top, 'd fl'))
        o.append(rect(x - bw / 2, top, bw, h, 0, 'p'))
        o.append(diamond(x, top))
        o.append(text(x, base + 27, labels[i]))
    o.append(line(236, base, 644, base))
    for x in (84, 150, 730, 796):
        o.append(line(x, base - 5, x, base + 5, 'q'))
    return ''.join(o)


def cube(cx, cy, r, fill=''):
    v = [pt(cx, cy, r, a) for a in (-90, -30, 30, 90, 150, 210)]
    out = path('M' + 'L'.join('%s %s' % (f(x), f(y)) for x, y in v) + 'z', fill)
    for i in (0, 2, 4):
        out += line(cx, cy, v[i][0], v[i][1], 'd q')
    for i in (5, 1, 3):
        out += line(cx, cy, v[i][0], v[i][1])
    return out


def open_source():
    """A transparent box, its core visible, and the history of its changes."""
    o, R = [], 124
    o.append(circle(CX, CY, R, 'q'))
    dx = half(R, 68)
    o.append(line(0, 160, CX - R, 160, 'd fl'))
    o.append(path('M96 160C126 160 126 92 156 92L236 92C266 92 266 160 296 160', 'd'))
    o.append(path('M176 160C206 160 206 228 236 228L%s 228' % f(CX - dx), 'd fl'))
    o.append(circle(96, 160, 5.5, 'w'))
    o.append(circle(176, 160, 5.5, 'w'))
    o.append(circle(296, 160, 5.5, 'k'))
    o.append(diamond(196, 92))
    o.append(circle(286, 228, 5.5, 'w'))
    o.append(line(CX + R, 160, W, 160, 'd fl'))
    o.append(path('M704 160C734 160 734 92 764 92L880 92', 'd fl'))
    o.append(path('M%s 228L604 228C634 228 634 160 664 160' % f(CX + dx), 'd'))
    o.append(circle(612, 160, 5.5, 'k'))
    o.append(circle(704, 160, 5.5, 'w'))
    o.append(circle(800, 160, 5.5, 'w'))
    o.append(diamond(806, 92))
    o.append(circle(576, 228, 5.5, 'w'))
    o.append(diamond(CX - R, 160, 4, 'w'))
    o.append(diamond(CX + R, 160, 4, 'w'))
    o.append(cube(CX, CY, 92))
    o.append(cube(CX, CY, 38, 'p'))
    return ''.join(o)


def anonymous():
    """An identity document, checked once; the link to the account is cut."""
    o = []
    o.append(line(0, 160, 180, 160, 'd q'))
    o.append(rect(180, 104, 140, 112, 10, 'p'))
    o.append(rect(196, 122, 46, 58, 4, 'w'))
    o.append(circle(219, 143, 9))
    o.append(path('M203 180A16 15 0 0 1 235 180'))
    o.append(line(256, 132, 304, 132))
    o.append(line(256, 150, 292, 150, 'q'))
    o.append(line(256, 168, 304, 168, 'q'))
    o.append(line(196, 198, 304, 198, 'q'))
    o.append(line(320, 160, 350, 160, 'd fl'))
    o.append(circle(CX, CY, 90, 'q'))
    o.append(group('s1', ticks(CX, CY, 76, 84, 60, 'q', 5, 72)))
    o.append(circle(CX, CY, 64, 'p'))
    o.append(path('M412 162L432 182L468 140', 'b'))
    o.append(diamond(350, 160, 4, 'w'))
    o.append(diamond(530, 160, 4, 'w'))
    o.append(text(CX, 56, '1×'))
    o.append(line(534, 160, 550, 160))
    o.append(line(560, 147, 552, 173, 'b'))
    o.append(line(574, 147, 566, 173, 'b'))
    o.append(line(578, 160, 592, 160, 'd q'))
    ax = 630
    for a in (-44, 0, 44):
        x0, y0 = pt(ax, 160, 38, a)
        x1, y1 = pt(ax, 160, 54, a)
        o.append(line(x0, y0, x1, y1))
        o.append(line(x1, y1, W, y1, 'd q'))
        o.append(diamond(x1, y1))
    o.append(circle(ax, 160, 38, 'p'))
    o.append(circle(ax, 151, 9, 'd'))
    o.append(path('M%s 180A17 15 0 0 1 %s 180' % (f(ax - 17), f(ax + 17)), 'd'))
    return ''.join(o)


def page_icon(x, y):
    return (rect(x - 17, y - 22, 34, 44, 3, 'w') + line(x - 10, y - 11, x + 10, y - 11)
            + line(x - 10, y - 3, x + 10, y - 3, 'q') + line(x - 10, y + 5, x + 3, y + 5, 'q'))


def wikipedia():
    """Pages around a globe that stands on a base."""
    o, gx, gy, gr = [], CX, 128, 80
    o.append(line(0, 284, W, 284, 'q'))
    pages = [(238, 62), (202, 136), (250, 212), (642, 62), (678, 136), (630, 212)]
    for x, y in pages:
        side = -1 if x < gx else 1
        ang = math.degrees(math.atan2(y - gy, x - gx))
        px, py = pt(gx, gy, gr + 12, ang)
        o.append(line(px, py, x - side * 17, y, 'd fl'))
        o.append(line(x + side * 17, y, 0 if side < 0 else W, y, 'd q'))
        o.append(diamond(px, py))
    o.append(circle(gx, gy, gr + 12, 'q'))
    o.append(circle(gx, gy, gr, 'p'))
    o.append(ellipse(gx, gy, 30, gr, 'q'))
    o.append(ellipse(gx, gy, 58, gr, 'q'))
    o.append(line(gx - gr, gy, gx + gr, gy))
    for dy in (-40, 40):
        o.append(line(gx - half(gr, dy), gy + dy, gx + half(gr, dy), gy + dy, 'q'))
    o.append(line(gx, gy - gr, gx, gy + gr, 'q'))
    o.append(line(gx, gy + gr, gx, 246))
    o.append(rect(354, 246, 172, 16, 0, 'p'))
    o.append(rect(318, 262, 244, 22, 0, 'p'))
    for x, y in pages:
        o.append(page_icon(x, y))
    return ''.join(o)


FIGURES = [
    ('personal-ai', personal_ai, 'Diagram: your ratings feed a personal AI, which returns suggestions made for you.',
     'Schéma : vos notes alimentent une IA personnelle, qui renvoie des suggestions faites pour vous.'),
    ('no-bots', no_bots, 'Diagram: people pass the check, bots are stopped.',
     'Schéma : les personnes passent le contrôle, les bots sont arrêtés.'),
    ('custom-feed', custom_feed, 'Diagram: three settings decide the mix of posts in your feed.',
     'Schéma : trois réglages décident du mélange des publications de votre fil.'),
    ('structured-data', structured_data, 'Diagram: the ratings counted on each of the five values, from −10 to +10.',
     'Schéma : les notes comptées sur chacune des cinq valeurs, de −10 à +10.'),
    ('open-source', open_source, 'Diagram: a transparent box whose inside is visible, with the history of its changes.',
     'Schéma : une boîte transparente dont l\'intérieur est visible, avec l\'historique de ses modifications.'),
    ('anonymous', anonymous, 'Diagram: an identity document is checked once, and the link to the account is cut.',
     'Schéma : une pièce d\'identité est vérifiée une fois, et le lien avec le compte est coupé.'),
    ('wikipedia', wikipedia, 'Diagram: Wikipedia pages around a globe that stands on a base.',
     'Schéma : des pages Wikipédia autour d\'un globe posé sur un socle.'),
]

CSS = """/* SCHEMA:START  Line drawing at the top of each pillar page. Written by a script: see SITE-HANDOFF.md, "Diagrams". */
.schema{margin:0 0 30px;padding:4px 0 26px;border-bottom:1px solid var(--rule)}
.schema svg{display:block;width:100%;height:auto;color:var(--ink);fill:none;stroke:currentColor;stroke-width:1.3;stroke-linejoin:round}
.schema .d{stroke-dasharray:4 6}
.schema .q{stroke-opacity:.36}
.schema .b{stroke-width:2.4;stroke-linecap:round}
.schema .k{fill:currentColor;stroke:none}
.schema .ki{fill:currentColor}
.schema .p{fill:var(--panel)}
.schema .w{fill:var(--paper)}
.schema text{fill:currentColor;stroke:none;font:600 14px var(--sans);text-anchor:middle;font-variant-numeric:tabular-nums}
@keyframes schema-spin{to{transform:rotate(360deg)}}
@keyframes schema-flow{to{stroke-dashoffset:-10}}
@media (prefers-reduced-motion:no-preference){
  .schema .s1,.schema .s2,.schema .s3{transform-box:view-box;transform-origin:440px 160px;animation:schema-spin 140s linear infinite}
  .schema .s2{animation-duration:100s;animation-direction:reverse}
  .schema .s3{animation-duration:180s}
  .schema .fl{animation:schema-flow 2.6s linear infinite}
}
@media (max-width:560px){.schema{margin-bottom:22px;padding-bottom:18px} .schema svg{height:200px}}
/* SCHEMA:END */
"""


def main(target):
    src = before = open(target, encoding='utf-8').read()

    if '/* SCHEMA:START' in src:
        src = re.sub(r'/\* SCHEMA:START.*?/\* SCHEMA:END \*/\n', lambda m: CSS, src, flags=re.S)
    else:
        anchor = '.from{margin:.6em 0 0;color:var(--muted);font-size:.9rem}\n'
        assert src.count(anchor) == 1
        src = src.replace(anchor, anchor + CSS)

    for pid, draw, en, fr in FIGURES:
        fig = ('  <figure class="schema" role="img" aria-label="%s"><svg viewBox="0 0 %d %d" '
               'preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">%s</svg></figure>\n'
               % (en, W, H, draw()))
        pat = re.compile(r'(<article id="%s" class="view page" hidden>\n  <header class="page-head">.*?</header>\n)'
                         r'(?:  <figure class="schema".*?</figure>\n)?' % re.escape(pid), re.S)
        assert len(pat.findall(src)) == 1, pid
        src = pat.sub(lambda m: m.group(1) + fig, src, count=1)
        if ('    "%s": "' % en) not in src:
            anchor = '    "One of the seven pillars of Opidia": "L\'un des sept piliers d\'Opidia",\n'
            assert src.count(anchor) == 1
            src = src.replace(anchor, anchor + '    "%s": "%s",\n' % (en, fr.replace('"', '\\"')))

    if src == before:
        print('%d schémas, rien à changer.' % len(FIGURES))
        return
    open(target, 'w', encoding='utf-8').write(src)
    print('%d schémas écrits dans %s' % (len(FIGURES), os.path.relpath(target)))


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', 'web', 'index.html'))
