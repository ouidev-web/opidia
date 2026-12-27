"""Prépare le zip à envoyer pour la mise en ligne :  python3 tools/publier.py

Écrit publication/opidia-org.zip :
  A-LIRE-EN-PREMIER.md   la notice, pas à pas
  site/                  les pages, pour Amplify (dont code.txt, le code du serveur que chacun peut lire)
  opidia-api.zip         l'API, pour AWS Lambda (à envoyer tel quel, sans le décompresser)
  site-communautes/      les pages de la Une des communautés, un service à part, fermé sans réglage (voir la notice)
  code/                  le code complet, celui qui est publié. La notice n'y est pas

Rien de ce qui est dans data/ (base, clé secrète), outils/ (MongoDB) ou archive/ ne part.
"""
import io
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from server.local import COMMUNITIES_CSP, SITE_CSP  # noqa: E402  les mêmes règles de sécurité qu'en local
from server import source, version  # noqa: E402

HEADERS = [
    ("Content-Security-Policy", SITE_CSP + "; frame-ancestors 'none'"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
    ("Strict-Transport-Security", "max-age=31536000"),      # toujours en HTTPS, pendant un an
    ("Cache-Control", "public, max-age=0, must-revalidate"),
]

# La Une des communautés : ses pages ne chargent rien ailleurs, et n'ont aucun programme écrit dans la page.
COMMUNITIES_HEADERS = [("Content-Security-Policy", COMMUNITIES_CSP)] + HEADERS[1:] + [("X-Robots-Tag", "noindex")]

PAGE_404 = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Opidia</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>
body{margin:0;min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;padding:24px;box-sizing:border-box;background:#121110;color:#f4f2ee;font:500 1rem/1.5 system-ui,sans-serif;text-align:center}
p{margin:0}a{color:inherit;font-weight:700}
</style>
</head>
<body>
<img src="/favicon.svg" alt="" width="88" height="88">
<p>Cette page n'existe pas. <a href="/">Aller à l'accueil</a></p>
<p lang="en">This page does not exist. <a href="/">Go to the home page</a></p>
</body>
</html>
"""

CODE = ("server", "communautes", "tests", "textes", "tools", "web", "run.py", "Lancer Opidia.command", "LISEZ-MOI.md",
        "PROPOSITION-REGLES.md", "requirements.txt", ".gitignore")
SKIP = ("__pycache__", ".DS_Store", ".pyc")


def read(path):
    with open(os.path.join(ROOT, path), "rb") as handle:
        return handle.read()


def files_in(path):
    """Les fichiers d'un dossier du projet (ou le fichier lui-même)."""
    full = os.path.join(ROOT, path)
    if os.path.isfile(full):
        yield path
    for folder, folders, names in os.walk(full):
        folders[:] = sorted(f for f in folders if f not in SKIP)
        for name in sorted(names):
            if not name.endswith(SKIP):
                yield os.path.relpath(os.path.join(folder, name), ROOT)


def add(archive, name, data):
    info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o755 if name.endswith(".command") else 0o644) << 16
    archive.writestr(info, data)


def api_zip() -> bytes:
    """Le code de l'API et pymongo. Les accélérateurs compilés de pymongo (.so) sont ceux
    de ce Mac : on les laisse de côté. Pymongo s'en passe, et le paquet marche alors sur
    toutes les machines de Lambda (x86_64 ou arm64)."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for path in files_in("server"):
            if os.path.basename(path) != "local.py":
                add(archive, path, read(path))
        prefix = os.path.join("outils", "python")
        for path in files_in(prefix):
            name = os.path.relpath(path, prefix)
            if not name.endswith((".so", ".pyi", ".c", ".h")) and not name.startswith("bin" + os.sep):
                add(archive, name, read(path))
    return out.getvalue()


def site() -> dict:
    """Les pages : tout le dossier web/, pour ne jamais oublier un nouveau fichier."""
    return {"site/" + os.path.relpath(path, "web").replace(os.sep, "/"): read(path)
            for path in files_in("web")}


def communities() -> dict:
    """Les pages de la Une des communautés, à servir à leur propre adresse."""
    return {"site-communautes/" + os.path.relpath(path, "communautes").replace(os.sep, "/"): read(path)
            for path in files_in("communautes")}


def headers(pairs) -> bytes:
    return ("/*\n" + "".join("  %s: %s\n" % pair for pair in pairs)).encode("utf-8")


def check_version() -> None:
    """Le numéro affiché par les pages doit être celui que le serveur annonce : sinon, pas de zip."""
    for path in version.PAGES:
        seen = version.shown(read(path).decode("utf-8"))
        if not seen or set(seen) != {version.VERSION}:
            sys.exit("Pas de zip : %s affiche %s, et server/version.py dit %s. Mettre le même numéro partout."
                     % (path, " et ".join(sorted(set(seen))) or "aucun numéro de version", version.VERSION))


def main():
    check_version()
    files = {
        "A-LIRE-EN-PREMIER.md": read("publication/A-LIRE-EN-PREMIER.md").replace(
            b"__CSP__", HEADERS[0][1].encode("utf-8")).replace(b"__CSP_COMMUNAUTES__", COMMUNITIES_CSP.encode("utf-8")),
        "opidia-api.zip": api_zip(),
        "site/_headers": headers(HEADERS),
        "site-communautes/_headers": headers(COMMUNITIES_HEADERS),
        "site/404.html": PAGE_404.encode("utf-8"),
        "site/code.txt": source.page(),
    }
    files.update(site())
    files.update(communities())
    files.update(("code/" + path, read(path)) for part in CODE for path in files_in(part))
    target = os.path.join(ROOT, "publication", "opidia-org.zip")
    with zipfile.ZipFile(target, "w") as archive:
        for name in sorted(files):
            add(archive, "opidia-org/" + name, files[name])
    print(target, "%d Ko," % (os.path.getsize(target) // 1024), "dont l'API",
          "%d Ko" % (len(files["opidia-api.zip"]) // 1024))


if __name__ == "__main__":
    main()
