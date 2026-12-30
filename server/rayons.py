"""Un grand catalogue fixe, rangé en rayons : dix mille livres, sept mille films, deux mille épisodes. Le classement (conseil.py) ne regarde pas tout à chaque demande.

Deux temps, avec la même règle pour tous :
  1. on rassemble ce que la demande peut concerner (pick) : pour chaque goût et chaque nom de la personne, EACH fiches au plus de ce rayon, tirées au sort ;
     puis SOME fiches tirées au sort dans tout ce qui respecte ses limites, pour que la découverte ait sa place ;
  2. le barème de conseil.py classe ces fiches-là.
Le tirage dépend de la séance, pas de la personne ; il reste le même du début à la fin. Le nombre d'exemplaires n'y change rien.

Les fichiers (livres.json, films.json, ecoute.json) sont fabriqués par tools/bibliotheques.py et tools/ecoute.py. Leurs huit premières colonnes sont les mêmes :
  numéro, titre, sous-titre, auteurs (séparés par « ; »), format, liens (oeuvres.pack), 1 si la fiche n'est pas proposée d'elle-même, bibliothèques
  (d'une leçon, son rang dans le cours)
"""
from __future__ import annotations

import json
import os
import random
import re
from collections import Counter, defaultdict

from . import oeuvres, reperes

HERE = os.path.dirname(os.path.abspath(__file__))
REF, TITLE, SUB, WHO, FORM, LINKS, QUIET, N = range(8)
EACH, SOME, FOUND = 200, 420, 400
SAME = {"ia": "intelligence artificielle", "ai": "intelligence artificielle", "ww2": "seconde guerre mondiale", "bd": "bande dessinee"}
_EMPTY = set("le la les l un une des de du d et en a au aux sur dans pour par que qui quoi quel quelle est ce cette ces son sa ses leur nos vos the of and".split())


def read(name: str) -> dict:
    path = os.path.join(HERE, name)
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as file:
        return json.load(file)


class Shelf:
    def __init__(self, name: str, make, prefix: str, others=(), allowed=None):
        """make(ligne, liens) : la fiche complète. others : [(colonne de noms, rôle)] en plus des auteurs. allowed(ligne) : sa source permet-elle de la montrer ?"""
        data = read(name)
        self.rows, self.date, self.make, self.prefix = [r for r in data.get("rows") or [] if not allowed or allowed(r)], data.get("read") or "", make, prefix
        self.columns = [(WHO, "createur"), *others]
        self.index, self.at, self._made, self._names, self._flat, self._titles = defaultdict(list), {}, {}, None, None, None
        for i, r in enumerate(self.rows):
            self.at[str(r[REF])] = i
            for piece in r[LINKS].split():
                self.index[piece[:piece.index(":")]].append(i)
        self.rare = oeuvres.rarity({to: len(there) for to, there in self.index.items()}, len(self.rows))
        self.forms = Counter(r[FORM] for r in self.rows)

    def sheet(self, i: int, more=None) -> dict:
        """La fiche d'une ligne, gardée une fois composée. more : {numéro: rôle} que cette demande ajoute."""
        if i not in self._made:
            if len(self._made) > 5000:
                self._made.clear()
            r = self.rows[i]
            self._made[i] = {**self.make(r, oeuvres.unpack(r[LINKS], r[TITLE])), "rare": self.rare}
        return oeuvres.with_links(self._made[i], {q: role for q, role in more.items() if q not in self._made[i]["near"]}) if more else self._made[i]

    def one(self, ref: str):
        """La fiche d'un numéro (« livre:1412867 »), ou None."""
        head, _, number = ref.partition(":")
        return self.sheet(self.at[number]) if head == self.prefix and number in self.at else None

    def named(self, name: str, kind: str) -> dict:
        """{rang: rôle} : les lignes signées de ce nom, ou dont le titre le porte. name : simplifié (oeuvres.flat)."""
        if self._names is None:
            self._names, self._titles = defaultdict(list), defaultdict(list)
            self._flat = [oeuvres.flat(r[TITLE] + " . " + r[SUB]) for r in self.rows]
            for i, r in enumerate(self.rows):
                self._titles[oeuvres.flat(r[TITLE])].append(i)
                for column, role in self.columns:
                    for who in r[column].split(";") if r[column] else ():
                        self._names[oeuvres.flat(who)].append((i, role))
        out = {i: "sujet" for i, text in enumerate(self._flat) if name in text} if " " in name.strip() and len(name) > 8 else {}
        out.update({i: "oeuvre" if kind == oeuvres.KIND.get(self.rows[i][FORM], self.rows[i][FORM]) else "sujet" for i in self._titles.get(name, ())})
        out.update({i: role for i, role in self._names.get(name, ())})
        return out

    def titled(self, title: str) -> list:
        self.named("  ", "")
        return self._titles.get(oeuvres.flat(title), [])

    def pick(self, keys, names, must, keep, seed: str) -> list:
        """Les fiches à classer pour cette demande. keep(ligne) : les limites qu'on peut vérifier sans composer la fiche."""
        luck = lambda what, pool, most: pool if len(pool) <= most else random.Random(seed + "|" + what).sample(pool, most)
        fine = [i for i, r in enumerate(self.rows) if not r[QUIET] and keep(r)]
        allowed, more, chosen = set(fine), defaultdict(dict), dict.fromkeys(self.at[m.partition(":")[2]] for m in must if m.partition(":")[0] == self.prefix and m.partition(":")[2] in self.at)
        for qid, name, kind in names:
            for i, role in self.named(name, kind).items():
                if i in allowed:
                    more[i][qid] = role
        chosen.update(dict.fromkeys(luck("noms", sorted(more), EACH)))
        for key in keys:
            if self.rare.get(key, 1):
                chosen.update(dict.fromkeys(luck(key, [i for i in self.index.get(key, ()) if i in allowed], EACH)))
        chosen.update(dict.fromkeys(luck("tout", fine, SOME)))
        return [self.sheet(i, more.get(i)) for i in chosen]

    def search(self, words: str, keep, seed: str) -> list:
        """Les fiches dont le titre ou le sous-titre parlent de ces mots, y compris celles que MyIA ne propose pas d'elle-même."""
        self.named("  ", "")
        text = " ".join(SAME.get(w, w) for w in oeuvres.flat(words).split())
        terms = [w[:-1] if len(w) > 4 and w[-1] in "sx" else w for w in text.split() if w not in _EMPTY][:6]
        if not terms:
            return []
        tests = [re.compile(r"\b" + re.escape(w)) for w in terms]
        found = [i for i, there in enumerate(self._flat) if all(t.search(there) for t in tests) and keep(self.rows[i])]
        found = found if len(found) <= FOUND else random.Random(seed).sample(found, FOUND)
        first = lambda i: all(t.search(oeuvres.flat(self.rows[i][TITLE])) for t in tests)
        return [{**self.sheet(i), "match": "titre" if first(i) else "chapeau"} for i in found]


def names_of(refs) -> list:
    """[(numéro, nom simplifié, genre)] des pages citées. refs : [(numéro, nom, rôles de la page)]."""
    out = []
    for qid, name, roles in refs:
        kinds = [{"bd": "livre"}.get(r, r) for r in roles if r in ("livre", "bd", "film", "serie")]
        known = reperes.NAMES.get(qid) or {}
        kind = kinds[0] if kinds else "livre" if known.get("kind") == "oeuvre" and "litterature" in known.get("tastes", ()) else ""
        flat = oeuvres.flat(name)
        if len(flat) > 4:
            out.append((qid, flat, kind))
    return out
