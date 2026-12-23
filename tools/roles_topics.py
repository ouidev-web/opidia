"""Donne leurs rôles aux sujets de départ (server/seed.json) : ce pour quoi le public connaît chaque personnalité.

    python3 tools/roles_topics.py lire DOSSIER      demande les faits à Wikidata, puis le rôle à l'IA (dix minutes)
    python3 tools/roles_topics.py ecrire DOSSIER    vérifie, corrige à la main, puis écrit server/seed.json

« lire » demande à Wikidata, pour chaque page, si c'est une personne et l'année de son décès ; puis, pour chaque
personne, fait lire sa fiche Wikipédia à l'IA (server/ia.py : la même demande que le serveur en ligne). Tout est
gardé dans DOSSIER au fur et à mesure : on peut arrêter et reprendre. La clé du fournisseur se lit dans la variable
OPIDIA_AI_KEY ou, sur ce Mac, dans data/cle-openai.txt ; elle n'est jamais affichée ni écrite ailleurs.

« ecrire » ne garde un rôle que si ses mots sont dans la fiche (ia.check), applique la liste à la main
(roles.BY_HAND), donne le rôle « groupe » aux groupes de musique, puis fixe la grande catégorie : celle écrite à la
main dans tools/pile_rangement.txt si la page y est, sinon celle du premier rôle. Les notes ne sont pas touchées :
ce fichier ne contient aucune note.

Après « tools/pile_topics.py ecrire », qui refait la liste des pages, relancer « lire » puis « ecrire » ici.
"""
import concurrent.futures
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
KEY_FILE = os.path.join(ROOT, "data", "cle-openai.txt")
if not os.environ.get("OPIDIA_AI_KEY") and os.path.exists(KEY_FILE):
    os.environ["OPIDIA_AI_KEY"] = open(KEY_FILE, encoding="utf-8").read().strip()
from server import categories, ia, roles, topics as rules, wiki  # noqa: E402
from tools import pile_topics  # noqa: E402

SEED = pile_topics.SEED
PAUSE = 7               # secondes entre deux requêtes à Wikidata : dix par minute au plus


def seed():
    with open(SEED, encoding="utf-8") as handle:
        return json.load(handle)


def facts(folder, wanted) -> dict:
    """{identifiant: {"human", "died"}} ; ce qui manque est demandé à Wikidata, cinquante pages à la fois."""
    path = os.path.join(folder, "faits.json")
    known = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    todo = [q for q in wanted if q not in known]
    for start in range(0, len(todo), wiki.BATCH):
        batch = todo[start:start + wiki.BATCH]
        for qid, entity in wiki.entities(batch).items():
            known[qid] = {"human": categories.HUMAN in entity["facts"]["instance_of"],
                          "died": entity["facts"]["died"]}
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(known, handle)
        print("Wikidata : %d pages sur %d" % (len(known), len(wanted)), flush=True)
        time.sleep(PAUSE)
    return known


def read(folder):
    topics = seed()["topics"]
    known = facts(folder, [t["_id"] for t in topics])
    answers = os.path.join(folder, "roles")
    os.makedirs(answers, exist_ok=True)
    todo = [t for t in topics if known[t["_id"]]["human"] and (t["pages"].get("fr") or t["pages"].get("en"))
            and not os.path.exists(os.path.join(answers, t["_id"] + ".json"))]
    print("%d personnes à faire lire à l'IA (%s)" % (len(todo), ia.MODEL), flush=True)

    def one(topic):
        for attempt in range(4):
            try:
                found = ia.answer(rules._ai_page(topic))
                break
            except Exception as error:      # pas de réponse : on attend, on réessaie
                if attempt == 3:
                    return "%s : %s" % (topic["_id"], type(error).__name__)
                time.sleep(5 * (attempt + 1))
        with open(os.path.join(answers, topic["_id"] + ".json"), "w", encoding="utf-8") as handle:
            json.dump(found, handle, ensure_ascii=False)

    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        failed = [f for f in pool.map(one, todo) if f]
    print("sans réponse : %d %s" % (len(failed), failed[:5]), flush=True)


def write(folder):
    data = seed()
    known = json.load(open(os.path.join(folder, "faits.json"), encoding="utf-8"))
    by_hand = pile_topics.places()            # {titre: catégorie}, tools/pile_rangement.txt
    counts = {"ia": 0, "main": 0, "regle": 0, "sans rôle": 0, "refusé": 0, "catégorie changée": 0}
    for topic in data["topics"]:
        qid, fact = topic["_id"], known[topic["_id"]]
        title = (topic["pages"].get("fr") or {}).get("title") or topic["titles"].get("fr")
        topic.update(human=fact["human"], died=fact["died"] if fact["human"] else None, quiet=qid in roles.QUIET,
                     roles=[], why=[], role_by=None, role_version=roles.VERSION, class_version=categories.VERSION)
        before = topic["category"]
        if title in by_hand:
            topic["category"] = by_hand[title]
        path = os.path.join(folder, "roles", qid + ".json")
        if qid in roles.BY_HAND:
            topic.update(roles=roles.clean(roles.BY_HAND[qid]), role_by="main")
        elif not fact["human"]:
            if topic["category"] == "p-music":          # un groupe de musique
                topic.update(roles=[roles.GROUP], role_by="regle")
        elif os.path.exists(path):
            page = rules._ai_page(topic)
            checked = ia.check(json.load(open(path, encoding="utf-8")), ia.card(page))
            if checked is None:
                counts["refusé"] += 1
            else:
                topic.update(roles=roles.clean(checked["roles"]), why=checked["why"], role_by="ia")
        if topic["roles"] and topic["role_by"] in ("ia", "main") and title not in by_hand:
            topic["category"] = roles.CATEGORY[topic["roles"][0]]
        topic["section"] = rules._SECTION_OF[topic["category"]]
        counts[topic["role_by"] if topic["roles"] else "sans rôle"] += 1
        counts["catégorie changée"] += topic["category"] != before
    data["version"] += 1
    with open(SEED, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, separators=(",", ": "))
    print("écrit : %d sujets, version %d ; %s" % (len(data["topics"]), data["version"], counts))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("lire", "ecrire") or not os.path.isdir(sys.argv[2]):
        sys.exit(__doc__)
    read(sys.argv[2]) if sys.argv[1] == "lire" else write(sys.argv[2])
