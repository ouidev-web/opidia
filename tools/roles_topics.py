"""Range les sujets de départ (server/seed.json) : le rôle et le pays d'une personnalité, la rubrique d'un sujet.

    python3 tools/roles_topics.py lire DOSSIER      demande les faits à Wikidata, puis le rôle à l'IA (dix minutes)
    python3 tools/roles_topics.py ecrire DOSSIER    vérifie, corrige à la main, puis écrit server/seed.json

« lire » demande à Wikidata, pour chaque page, si c'est une personne et l'année de son décès ; puis, pour chaque
personne, fait lire sa fiche Wikipédia à l'IA (server/ia.py : la même demande que le serveur en ligne), une fois
pour son rôle (DOSSIER/roles), une fois pour son pays (DOSSIER/pays : les rôles, déjà relus, ne sont pas
redemandés). Tout ce qui n'est pas une personne est lu une fois pour sa rubrique (DOSSIER/sujets). Tout est gardé
dans DOSSIER au fur et à mesure : on peut arrêter et reprendre. La clé du fournisseur se lit dans la variable
OPIDIA_AI_KEY ou, sur l'ordinateur de travail, dans data/cle-openai.txt ; elle n'est jamais affichée ni écrite ailleurs.

« ecrire » ne garde un rôle ou un pays que si ses mots sont dans la fiche (ia.check, ia.check_country), applique
les listes à la main (roles.BY_HAND, roles.COUNTRIES_BY_HAND), donne le rôle « groupe » aux groupes de musique,
puis fixe la grande catégorie : pour un sujet, celle de sa rubrique ; pour une personnalité, celle écrite à la main
dans tools/pile_rangement.txt si la page y est, sinon celle du premier rôle. Les notes ne sont pas touchées :
ce fichier n'en contient aucune.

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


def _kept(folder, name):
    path = os.path.join(folder, name)
    return path, json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}


def closings(known) -> dict:
    """{identifiant: motif} : les pages fermées à la note d'après la liste à la main et Wikidata (categories.closed),
    sans rien demander de plus. L'IA a lu tous les sujets de la liste : elle ferme le reste (roles.CLOSED_RUBRICS)."""
    out = {}
    for qid, fact in known.items():
        shut = roles.CLOSED_BY_HAND[qid] if qid in roles.CLOSED_BY_HAND \
            else categories.closed(qid, fact["facts"], rules._known_classes())
        if shut:
            out[qid] = shut
    return out


def facts(folder, wanted) -> dict:
    """{identifiant: {"human", "died", "facts"}} ; ce qui manque est demandé à Wikidata, cinquante pages à la fois."""
    path, known = _kept(folder, "faits.json")
    todo = [q for q in wanted if "facts" not in known.get(q, {})]
    for start in range(0, len(todo), wiki.BATCH):
        batch = todo[start:start + wiki.BATCH]
        for qid, entity in wiki.entities(batch).items():
            known[qid] = {"human": categories.HUMAN in entity["facts"]["instance_of"],
                          "died": entity["facts"]["died"], "facts": entity["facts"]}
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(known, handle)
        print("Wikidata : %d pages sur %d" % (min(len(todo), start + wiki.BATCH), len(todo)), flush=True)
        time.sleep(PAUSE)
    return known


def read(folder):
    topics = seed()["topics"]
    known = facts(folder, [t["_id"] for t in topics])
    shut = closings(known)
    people = [t for t in topics if known[t["_id"]]["human"] and (t["pages"].get("fr") or t["pages"].get("en"))
              and t["_id"] not in shut]            # une page fermée n'est pas envoyée à l'IA
    things = [t for t in topics if not known[t["_id"]]["human"] and rules._ai_page(t) and t["_id"] not in shut
              and t["category"] not in rules.PEOPLE]      # un groupe de musique, un duo : pas une rubrique
    for name, question, wanted in (("roles", ia.answer, people), ("pays", ia.country_answer, people),
                                   ("sujets", ia.topic_answer, things)):
        answers = os.path.join(folder, name)
        os.makedirs(answers, exist_ok=True)
        todo = [t for t in wanted if not os.path.exists(os.path.join(answers, t["_id"] + ".json"))]
        print("%s : %d pages à faire lire à l'IA (%s)" % (name, len(todo), ia.MODEL), flush=True)

        def one(topic):
            for attempt in range(4):
                try:
                    found = question(rules._ai_page(topic))
                    break
                except Exception as error:      # pas de réponse : on attend, on réessaie
                    if attempt == 3:
                        return "%s : %s" % (topic["_id"], type(error).__name__)
                    time.sleep(5 * (attempt + 1))
            with open(os.path.join(answers, topic["_id"] + ".json"), "w", encoding="utf-8") as handle:
                json.dump(found, handle, ensure_ascii=False)

        with concurrent.futures.ThreadPoolExecutor(12) as pool:
            failed = [f for f in pool.map(one, todo) if f]
        print("%s, sans réponse : %d %s" % (name, len(failed), failed[:5]), flush=True)


def write(folder):
    data = seed()
    known = json.load(open(os.path.join(folder, "faits.json"), encoding="utf-8"))
    shut = closings(known)
    by_hand = pile_topics.places()            # {titre: catégorie}, tools/pile_rangement.txt
    counts = {"ia": 0, "main": 0, "regle": 0, "sans rôle": 0, "refusé": 0, "catégorie changée": 0, "avec un pays": 0, "fermée": len([t for t in data["topics"] if t["_id"] in shut])}
    for topic in data["topics"]:
        qid, fact = topic["_id"], known[topic["_id"]]
        title = (topic["pages"].get("fr") or {}).get("title") or topic["titles"].get("fr")
        topic.update(human=fact["human"], died=fact["died"] if fact["human"] else None, closed=shut.get(qid),
                     roles=[], why=[], role_by=None, role_version=roles.VERSION, class_version=categories.VERSION,
                     countries=[], where="")
        topic.pop("quiet", None)                    # l'ancien nom, jusqu'à la version 9
        before = topic["category"]
        if title in by_hand:
            topic["category"] = by_hand[title]
        path = os.path.join(folder, "roles", qid + ".json")
        if qid in shut:                             # une page fermée n'est pas classée
            pass
        elif qid in roles.BY_HAND:
            topic.update(roles=roles.clean(roles.BY_HAND[qid]), role_by="main")
        elif not fact["human"] and topic["category"] in rules.PEOPLE:
            if topic["category"] == "p-music":          # un groupe de musique
                topic.update(roles=[roles.GROUP], role_by="regle")
        elif not fact["human"]:
            thing = os.path.join(folder, "sujets", qid + ".json")
            if os.path.exists(thing):
                checked = ia.check_topic(json.load(open(thing, encoding="utf-8")), ia.card(rules._ai_page(topic)))
                if checked is None:
                    counts["refusé"] += 1
                    print("refusé :", title, json.load(open(thing, encoding="utf-8")))
                else:
                    topic.update(roles=checked["roles"], why=checked["why"], role_by="ia" if checked["roles"] else None)
        elif os.path.exists(path):
            page = rules._ai_page(topic)
            checked = ia.check(json.load(open(path, encoding="utf-8")), ia.card(page))
            if checked is None:
                counts["refusé"] += 1
            else:
                topic.update(roles=roles.clean(checked["roles"]), why=checked["why"], role_by="ia")
        place = os.path.join(folder, "pays", qid + ".json")
        if qid in roles.COUNTRIES_BY_HAND:
            topic.update(countries=list(roles.COUNTRIES_BY_HAND[qid]))
        elif fact["human"] and qid not in shut and os.path.exists(place):
            topic.update(ia.check_country(json.load(open(place, encoding="utf-8")), ia.card(rules._ai_page(topic))))
        counts["avec un pays"] += bool(topic["countries"])
        if topic["roles"] and topic["role_by"] in ("ia", "main") and (title not in by_hand or topic["roles"][0] in roles.RUBRICS):
            topic["category"] = roles.CATEGORY[topic["roles"][0]]       # pour un sujet, la rubrique décide toujours
            topic["closed"] = roles.CLOSED_RUBRICS.get(topic["roles"][0]) if qid not in roles.CLOSED_BY_HAND else None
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
