"""Met en place les conditions d'utilisation et la politique de confidentialité :

    python3 tools/conditions.py textes/Opidia_CGU.html textes/Opidia_Confidentialite.html

Ce sont deux documents du fondateur (22 décembre 2026 : « l'objectif est que les engagements du manifeste
deviennent de véritables droits pour les utilisateurs »), en projet pour relecture. Ils deviennent
web/cgu.html et web/confidentialite.html. L'outil ne touche pas à leur texte.

Leurs sources sont dans textes/ : ses fichiers, écrits avec une autre IA, puis corrigés le même jour à sa
demande pour dire ce qui a été décidé ici (« cette IA n'a pas l'historique qu'on a ici ») : l'année de naissance
seule, la clé d'accès et les deux phases, pas de masquage après un signalement pour le moment, le code postal,
NFGO SAS. C'est là qu'on les modifie, puis on relance l'outil. Ses fichiers d'origine, dans ses
téléchargements, ne sont pas modifiés.

Les raccords avec le site sont ceux du manifeste (tools/manifeste.py) : le logo ramène à l'accueil, l'onglet
et l'aperçu de partage, le mode clair ou sombre du site. Et leurs liens entre eux prennent les noms du site :
Opidia_CGU.html -> cgu.html, Opidia_Confidentialite.html -> confidentialite.html, Opidia_Trois_Lectures.html
(le manifeste) -> manifeste.html.

L'outil s'arrête sans rien écrire si un document a un script, charge quelque chose depuis un autre site,
mène vers un fichier inconnu ou a un lien interne sans cible.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import manifeste  # noqa: E402

WEB = os.path.join(manifeste.ROOT, "web")
NAMES = {"Opidia_CGU.html": "cgu.html", "Opidia_Confidentialite.html": "confidentialite.html",
         "Opidia_Trois_Lectures.html": "manifeste.html"}
LOGO = '<a class="brand" href="#haut" aria-label="Opidia, haut de page">'


def install(path):
    origin = os.path.basename(path)
    if origin not in NAMES or NAMES[origin] == "manifeste.html":
        manifeste.stop("%s : attendu Opidia_CGU.html ou Opidia_Confidentialite.html." % origin)
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    page = manifeste.check(source, scripts_allowed=0)
    for href in sorted(set(page.links)):
        if href.startswith(("#", "https://", "http://", "mailto:")):
            continue
        name = href.split("#")[0]
        if name not in NAMES:
            manifeste.stop("%s mène vers un fichier inconnu du site : %s" % (origin, href))
    source = re.sub(r'href="(%s)(#[^"]*)?"' % "|".join(map(re.escape, NAMES)),
                    lambda m: 'href="%s%s"' % (NAMES[m.group(1)], m.group(2) or ""), source)
    out = manifeste.stamp(manifeste.raccords(source, NAMES[origin], "website", LOGO, author=False),
                          origin, "tools/conditions.py")
    with open(os.path.join(WEB, NAMES[origin]), "w", encoding="utf-8") as handle:
        handle.write(out)
    print("web/%s écrit (%d Ko, %d mots)." % (NAMES[origin], len(out.encode("utf-8")) // 1024, page.words))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for path in sys.argv[1:]:
        path = os.path.expanduser(path)
        if not os.path.isfile(path):
            manifeste.stop("fichier introuvable : " + path)
    for path in sys.argv[1:]:
        install(os.path.expanduser(path))


if __name__ == "__main__":
    main()
