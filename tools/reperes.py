"""Écrit le numéro Wikidata de chaque page nommée dans server/reperes.txt.   Lancer :  python3 tools/reperes.py [--tout]

Les titres sont ceux de Wikipédia en français. L'outil suit les redirections, signale une page absente ou un titre qui a plusieurs sens, et
n'écrit un numéro que si la page existe. --tout : redemande aussi les numéros déjà écrits. Une demande toutes les sept secondes.
"""
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))

from server import wiki          # noqa: E402

PATH = os.path.join(ROOT, "server", "reperes.txt")
PAUSE = 7


def ask(titles: list) -> dict:
    """{titre demandé: numéro, ou la raison de son absence}"""
    found = {}
    for start in range(0, len(titles), 50):
        part = titles[start:start + 50]
        if start:
            time.sleep(PAUSE)
        got = wiki.get_json("https://fr.wikipedia.org/w/api.php", {
            "action": "query", "format": "json", "formatversion": "2", "redirects": "1", "prop": "pageprops",
            "ppprop": "wikibase_item|disambiguation", "titles": "|".join(part)})["query"]
        to = {x["from"]: x["to"] for key in ("normalized", "redirects") for x in got.get(key, [])}
        pages = {p["title"]: p for p in got["pages"]}
        for title in part:
            last, seen = title, set()
            while last in to and last not in seen:
                seen.add(last)
                last = to[last]
            page = pages.get(last) or {}
            props = page.get("pageprops") or {}
            found[title] = "absente" if page.get("missing") or not page else "plusieurs sens" if "disambiguation" in props else props.get("wikibase_item") or "sans numéro"
        print(len(found), "titres sur", len(titles), flush=True)
    return found


def main() -> None:
    lines, part, wanted = open(PATH, encoding="utf-8").read().split("\n"), "", []
    everything = "--tout" in sys.argv

    def cells(line):
        """Les titres d'une ligne : la dernière colonne des goûts, la première des noms."""
        columns = [c.strip() for c in line.split("|")]
        return [t.strip() for t in (columns[-1].split(",") if part == "goûts" else [columns[0]]) if t.strip()]

    def bare(title):
        return re.sub(r"=Q\d+$", "", title)

    for line in lines:
        if line.startswith("== "):
            part = line[3:].strip()
        elif part and line.strip() and not line.startswith("#"):
            wanted += [bare(t) for t in cells(line) if everything or not re.search(r"=Q\d+$", t)]
    wanted = list(dict.fromkeys(wanted))
    known = ask(wanted) if wanted else {}
    for title, answer in known.items():
        if not answer.startswith("Q"):
            print("  à corriger :", title, "->", answer)
    out, part = [], ""
    for line in lines:
        if line.startswith("== "):
            part = line[3:].strip()
        elif part and line.strip() and not line.startswith("#"):
            columns = [c.strip() for c in line.split("|")]
            place = len(columns) - 1 if part == "goûts" else 0
            titles = []
            for title in cells(line):
                name = bare(title)
                number = known.get(name) or title[len(name) + 1:]
                titles.append(name + "=" + number if number.startswith("Q") else name)
            columns[place] = ", ".join(titles)
            line = " | ".join(columns).rstrip()
        out.append(line)
    open(PATH, "w", encoding="utf-8").write("\n".join(out))


if __name__ == "__main__":
    main()
