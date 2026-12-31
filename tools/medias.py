"""Fabrique server/medias.txt, la liste des médias dont on peut partager un article, à partir d'un tableau .xlsx.

    python3 tools/medias.py tableau.xlsx

Le tableau a une feuille « Médias » (colonnes Pays ou territoire, Média ou édition, Site web) et une feuille « Pays » (colonnes Pays ou
territoire, Code). Seuls ces trois renseignements sont repris. Plusieurs éditions du même site ne font qu'une ligne. Un tableau plus récent
remplace toute la liste, sauf les médias de tools/medias_ajouts.txt : ils sont ajoutés à chaque fois, s'ils ne sont pas déjà dans le tableau.
Les sites de LEFT_OUT ne sont pas repris.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from server.countries import COUNTRIES  # noqa: E402

LANDS = set(COUNTRIES) | {"AS", "BM", "CK", "PR", "SX", "VG"}       # des territoires qui ont leur presse et ne sont pas des nationalités
LEFT_OUT = {"iz.ru"}

OUT = os.path.join(ROOT, "server", "medias.txt")
MORE = os.path.join(ROOT, "tools", "medias_ajouts.txt")
M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
# Le même média à une autre adresse : une ancienne, une nouvelle, ou celle d'un pays.
ALSO = {"fr.hibapress.com": "fr.hibapress.ma", "thecity.nyc": "thecityreporter.nyc", "bbc.com": "bbc.co.uk", "thetimes.com": "thetimes.co.uk",
        "franceinfo.fr": "francetvinfo.fr", "ici.fr": "francebleu.fr", "lequotidien.re": "lequotidiendelareunion.re", "spectator.co.uk": "spectator.com",
        "dailymail.co.uk": "dailymail.com", "baz.ch": "bazonline.ch", "la-razon.com": "larazon.bo", "euractiv.com": "rapporteur.com",
        "kronikaonline.ro": "kronika.ro", "higashiaichi.co.jp": "higashiaichi.jp", "sol.pt": "sol.iol.pt"}
HEAD = """# Les médias dont on peut partager un article sur Opidia : pays | nom | adresses du site.
# Fabriqué par tools/medias.py. Lu par server/medias.py.
"""


def sheets(path: str) -> dict:
    """{feuille: [{colonne: texte}]} et, sous « A_url », l'adresse derrière une cellule de la colonne A."""
    book = zipfile.ZipFile(path)
    said = ["".join(t.text or "" for t in si.iter(M + "t")) for si in ET.fromstring(book.read("xl/sharedStrings.xml")).findall(M + "si")]
    files = {r.get("Id"): r.get("Target").lstrip("/") for r in ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for sheet in ET.fromstring(book.read("xl/workbook.xml")).find(M + "sheets"):
        name = files[sheet.get(RID)]
        name = name if name.startswith("xl/") else "xl/" + name
        rels = name.replace("worksheets/", "worksheets/_rels/") + ".rels"
        to = {r.get("Id"): r.get("Target") for r in ET.fromstring(book.read(rels))} if rels in book.namelist() else {}
        page, rows = ET.fromstring(book.read(name)), []
        links = {h.get("ref"): to.get(h.get(RID)) for h in page.iter(M + "hyperlink")}
        for row in page.iter(M + "row"):
            cells = {}
            for c in row.findall(M + "c"):
                v, column = c.find(M + "v"), re.sub(r"\d", "", c.get("r"))
                text = said[int(v.text)] if c.get("t") == "s" else "".join(t.text or "" for t in c.iter(M + "t")) or (v.text if v is not None else "")
                if text:
                    cells[column] = " ".join(text.split())
                    formula = re.match(r'HYPERLINK\("([^"]+)"', c.findtext(M + "f") or "")
                    cells[column + "_url"] = formula[1] if formula else links.get(c.get("r"))
            rows.append(cells)
        out[sheet.get("name")] = rows
    return out


def table(rows: list, *titles) -> list:
    """Les lignes sous l'en-tête qui porte ces titres : [(texte de chaque colonne…, adresse derrière la deuxième)]. « Pays » trouve aussi
    « Pays ou territoire »."""
    for i, row in enumerate(rows):
        where = {text: column for column, text in row.items() if text and not column.endswith("_url")}
        columns = [next((column for text, column in where.items() if text == t or text.startswith(t + " ou ")), None) for t in titles]
        if all(columns):
            return [tuple(r.get(c, "") for c in columns) + (r.get(columns[1] + "_url") or "",) for r in rows[i + 1:] if r.get(columns[0])]
    sys.exit("Colonnes introuvables : " + ", ".join(titles))


def main(path: str) -> None:
    book = sheets(path)

    def line(code, name, sites):
        sites = sites.split()
        if code not in LANDS or not name or "|" in name or not all(re.fullmatch(r"([a-z0-9-]+\.)+[a-z][a-z0-9-]+", s) for s in sites):
            sys.exit("Ligne illisible : %s | %s | %s" % (code, name, " ".join(sites)))
        return "%s | %s | %s" % (code, name, " ".join(sites + [ALSO[s] for s in sites if s in ALSO]))
    codes = {name: code for name, code, _ in table(book["Pays"], "Pays", "Code")}
    kept = {}                               # {adresse: [(pays, nom, est-ce l'accueil du site ?)]}
    for land, name, site, page in table(book["Médias"], "Pays", "Média ou édition", "Site web"):
        site = re.sub(r"^www\d*\.", "", site.lower().strip("/"))
        if site not in LEFT_OUT:
            kept.setdefault(site, []).append((codes.get(land), name, bool(re.fullmatch(r"https?://[^/]+/?", page))))
    lines = []
    for site, found in kept.items():        # plusieurs éditions : le nom de celle qui est à l'accueil du site, sinon l'adresse
        code, name, _ = found[0] if len(found) == 1 else next((x for x in found if x[2]), (found[0][0], site, False))
        lines.append(line(code, name, site))
    with open(MORE, encoding="utf-8") as more:
        for text in map(str.strip, more):
            if text and not text.startswith("#"):
                code, name, where = (part.strip() for part in text.split("|"))
                if where.split()[0] not in kept:
                    lines.append(line(code, name, where))
    lines.sort()
    with open(OUT, "w", encoding="utf-8") as out:
        out.write(HEAD + "\n".join(lines) + "\n")
    print("%d médias, %d pays" % (len(lines), len({x[:2] for x in lines})))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
