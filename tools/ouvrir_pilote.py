"""Le jour où le pilote ouvre : efface tout ce que la version de test a laissé.

    python3 tools/ouvrir_pilote.py              montre ce qui serait effacé, sans rien toucher
    python3 tools/ouvrir_pilote.py --effacer    efface, après avoir demandé de taper le nom de la base

Effacés : les comptes de test et leurs connexions, les notes et leur journal, les commentaires, les
articles partagés, les textes longs, les ▲ et ▼, les signalements, les voix et le comptage.
Gardés : les sujets (les pages Wikipédia déjà rangées), remis à zéro note.

L'outil refuse d'effacer si un compte a déjà une clé d'accès : le pilote a commencé, et ce qui est
dans la base n'est plus « de test ».

La base visée est celle que lit le serveur : les variables MONGODB_URI et OPIDIA_DB_NAME.
Ensuite, sur le serveur : OPIDIA_SITE=https://opidia.org, et OPIDIA_PHASE retirée ou mise à pilote (sans
réglage, c'est le pilote : voir LISEZ-MOI.md).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))

# Tout ce que les personnes ont fait ou laissé. Les sujets (topics) et les réglages (meta, classes) restent.
EMPTIED = ("accounts", "sessions", "challenges", "ratings", "events", "comments", "links", "blogs",
           "pushes", "reports", "voices", "standings", "limits", "summaries", "interests")      # les avis reçus sur Opidia (feedback) restent aussi


def counts(db) -> dict:
    return {name: db[name].count_documents({}) for name in EMPTIED}


def started(db) -> bool:
    """Le pilote a commencé dès qu'un compte a une clé d'accès."""
    return db.accounts.count_documents({"key": {"$exists": True}}) > 0


def empty(db) -> dict:
    """Efface ce que la version de test a laissé et remet les sujets à zéro note. Rend ce qui a été effacé."""
    from server import topics
    if started(db):
        raise RuntimeError("Un compte a déjà une clé d'accès : le pilote a commencé, rien n'est effacé.")
    before = counts(db)
    rated = [t["_id"] for t in db.topics.find(
        {"$or": [{"stats.n": {"$gt": 0}}, {"stats.none": {"$gt": 0}}]}, {"_id": 1})]
    for name in EMPTIED:
        db[name].delete_many({})
    for qid in rated:
        topics._refresh(db, qid)
    return before


def main() -> None:
    from server import db as base
    db = base.database()
    print("Base : %s" % db.name)
    for name, n in counts(db).items():
        print("  %-10s %d" % (name, n))
    if started(db):
        sys.exit("Un compte a déjà une clé d'accès : le pilote a commencé. Rien n'est effacé.")
    if "--effacer" not in sys.argv[1:]:
        print("Rien n'a été touché. Pour effacer : python3 tools/ouvrir_pilote.py --effacer")
        return
    if input("Tout ce qui est compté ci-dessus va être effacé, sans retour possible.\n"
             "Pour confirmer, tapez le nom de la base : ").strip() != db.name:
        sys.exit("Ce n'est pas le nom de la base. Rien n'est effacé.")
    empty(db)
    print("Effacé. Il reste %d sujets, à zéro note." % db.topics.count_documents({}))
    print("Sur le serveur, mettre maintenant OPIDIA_SITE (l'adresse du site, par exemple https://opidia.org),\n"
          "et retirer OPIDIA_PHASE si elle vaut test : sans réglage, c'est le pilote.")


if __name__ == "__main__":
    main()
