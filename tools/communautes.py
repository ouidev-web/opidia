"""La Une des communautés, côté équipe :

  python3 tools/communautes.py                 les signalements à lire
  python3 tools/communautes.py retirer <article>   retire un article de toutes les communautés, et ne l'accepte plus
  python3 tools/communautes.py fermer <groupe>     ferme une communauté et efface tout ce qu'elle contient
  python3 tools/communautes.py menage              termine les départs et efface les membres sans visite

La même chose se fait dans admin.html. Il se lance avec MONGODB_URI et OPIDIA_DB_NAME, ceux d'Opidia. Il ne montre ni les membres, ni qui a proposé, réagi ou signalé : la base ne
connaît que des codes (code, dans server/communautes.py).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
from server import communautes  # noqa: E402
from server.db import database  # noqa: E402


def main(words) -> None:
    db = database()
    if words[:1] == ["retirer"] and len(words) == 2:
        print("Retiré de %d communauté(s)." % communautes.remove(db, words[1]))
    elif words[:1] == ["fermer"] and len(words) == 2:
        print("Communauté fermée." if communautes.close(db, words[1]) else "Cette communauté n'existe pas.")
    elif words == ["menage"]:
        communautes._sweep(db)
        print("Ménage fait.")
    elif not words:
        for x in communautes.reported(db) or [None]:
            print("Aucun signalement." if x is None else "%s%d signalement(s) · %s\n  %s\n  article %s · groupe %s" % (
                "RETRAIT DEMANDÉ · " if x["remove"] else "", x["n"], x["what"] or "déjà parti", x["url"] or "la communauté elle-même", x["id"], x["group"]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
