"""La version du code, et l'adresse où il est publié.

VERSION est le numéro que le site affiche en bas de page et sur « Architecture et preuves », celui que
le serveur annonce à l'adresse /api/version, et celui de l'étiquette posée sur le code publié. Les trois
doivent être les mêmes : tools/publier.py refuse de fabriquer le zip si une page affiche un autre numéro.
Transparence : « Ouvrez le code du serveur et comparez la version inscrite en tête avec celle que déclare le site. »

Le code du serveur se lit sur le site lui-même, à la page code.txt (server/source.py). CODE est une deuxième
adresse, donnée par la variable OPIDIA_CODE : celle où il est publié avec ses essais et son historique
(exemple : https://github.com/opidia/opidia). Tant qu'elle est vide, les pages n'en parlent pas."""
import os
import re

VERSION = "2027.01.18"

CODE = os.environ.get("OPIDIA_CODE", "").strip()
if not re.fullmatch(r"https://[\w.-]+(/[\w./~-]*)?", CODE):
    CODE = ""

PAGES = ("web/index.html", "web/preuves.html", "web/transparence.html")      # les pages qui affichent le numéro


def shown(page: str) -> list:
    """Les numéros de version qu'une page affiche (son texte en entrée)."""
    return re.findall(r"(?:Version |id=\"version\">)(\d{4}\.\d{2}\.\d{2})", page)
