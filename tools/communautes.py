"""La Une des communautés, côté équipe :

  python3 tools/communautes.py                 les signalements à lire
  python3 tools/communautes.py retirer <article>   retire un article de toutes les communautés, et ne l'accepte plus
  python3 tools/communautes.py fermer <groupe>     ferme une communauté et efface tout ce qu'elle contient
  python3 tools/communautes.py menage              termine les départs et efface les membres sans visite

Il se lance avec MONGODB_URI et OPIDIA_DB_NAME, ceux d'Opidia. Il ne montre ni les membres, ni qui a proposé, réagi ou signalé : la base ne
connaît que des codes (code, dans server/communautes.py).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import communautes  # noqa: E402
from server.db import database  # noqa: E402


def reports(db) -> list:
    """Ce qui est signalé, avec le nombre de signalements. Une demande de retrait passe devant."""
    seen = {}
    for x in db.groupes_signalements.find():
        item = seen.setdefault(x["article"], {"id": x["article"], "group": x["group"], "n": 0, "remove": False})
        item["n"] += 1
        item["remove"] |= bool(x.get("remove"))
    for item in seen.values():
        found = db.groupes_articles.find_one({"_id": item["id"]}) or db.groupes.find_one({"_id": item["id"]}) or {}
        item["what"] = found.get("title") or found.get("name") or "déjà parti"
        item["url"] = found.get("url") or "la communauté elle-même"
    return sorted(seen.values(), key=lambda x: (not x["remove"], -x["n"]))


def remove(db, article: str) -> int:
    """Retire cet article partout où il est, et refuse son adresse à l'avenir."""
    found = db.groupes_articles.find_one({"_id": article})
    if found is None:
        return 0
    db.groupes_bloques.replace_one({"_id": found["key"]}, {}, upsert=True)
    ids = [x["_id"] for x in db.groupes_articles.find({"key": found["key"]}, {"_id": 1})]
    for name in ("groupes_reactions", "groupes_signalements"):
        db[name].delete_many({"article": {"$in": ids}})
    return db.groupes_articles.delete_many({"_id": {"$in": ids}}).deleted_count


def close(db, group: str) -> bool:
    """Ferme une communauté, avec tout ce qu'elle contient. Faux si elle n'existe pas."""
    if db.groupes.find_one({"_id": group}) is None:
        return False
    communautes._close(db, group)
    return True


def main(words) -> None:
    db = database()
    if words[:1] == ["retirer"] and len(words) == 2:
        print("Retiré de %d communauté(s)." % remove(db, words[1]))
    elif words[:1] == ["fermer"] and len(words) == 2:
        print("Communauté fermée." if close(db, words[1]) else "Cette communauté n'existe pas.")
    elif words == ["menage"]:
        communautes._sweep(db)
        print("Ménage fait.")
    elif not words:
        for x in reports(db) or [None]:
            print("Aucun signalement." if x is None else "%s%d signalement(s) · %s\n  %s\n  article %s · groupe %s" % (
                "RETRAIT DEMANDÉ · " if x["remove"] else "", x["n"], x["what"], x["url"], x["id"], x["group"]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
