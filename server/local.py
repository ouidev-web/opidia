"""Opidia sur ce Mac : démarre MongoDB, sert le site et l'application, et l'API.

En ligne, ce fichier ne sert pas : S3 sert les pages, Lambda l'API (server/aws.py).
"""
from __future__ import annotations

import mimetypes
import os
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.realpath(os.path.join(ROOT, "web"))
DATA_DIR = os.path.join(ROOT, "data")
MONGOD = os.path.join(ROOT, "outils", "mongodb", "bin", "mongod")
MONGO_PORT = 27099
HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT") or 8787)

# Les seuls services que les pages ont le droit d'appeler. Les images viennent de partout :
# la photo d'un article est chez son journal. La même règle part
# dans site/_headers pour la mise en ligne (tools/publier.py).
SITE_CSP = ("default-src 'self'; img-src 'self' data: https:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'; "
            "connect-src 'self' https://*.wikipedia.org; "
            "base-uri 'none'; form-action 'self'")

# La Une des communautés (server/communautes.py) : une autre adresse, avec ses propres pages, qui ne chargent rien ailleurs. Sans ce réglage,
# elle est fermée et l'application n'en parle pas. Sur un Mac :  OPIDIA_COMMUNAUTES=http://127.0.0.1:8793 python3 run.py
# (127.0.0.1 et non localhost : un cookie ne distingue pas deux ports, mais il distingue deux noms).
COMMUNITIES = (os.environ.get("OPIDIA_COMMUNAUTES") or "").rstrip("/")
COMMUNITIES_CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; "
                   "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def _listening(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.3)
        return probe.connect_ex((HOST, port)) == 0


def start_mongo():
    """Lance la base du projet, sauf si MONGODB_URI en désigne une autre."""
    if os.environ.get("MONGODB_URI") or _listening(MONGO_PORT):
        return None
    if not os.path.isfile(MONGOD):
        sys.exit("MongoDB est introuvable dans outils/mongodb.")
    folder = os.path.join(DATA_DIR, "mongodb")
    os.makedirs(folder, exist_ok=True)
    # Dans son propre groupe : Ctrl+C arrête d'abord le serveur, qui arrête ensuite la base.
    process = subprocess.Popen(
        [MONGOD, "--dbpath", folder, "--port", str(MONGO_PORT), "--bind_ip", HOST,
         "--logpath", os.path.join(DATA_DIR, "mongodb.log"), "--wiredTigerCacheSizeGB", "0.25"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(100):
        if _listening(MONGO_PORT):
            return process
        if process.poll() is not None:
            break
        time.sleep(0.2)
    sys.exit("MongoDB n'a pas démarré. Le détail est dans data/mongodb.log.")


def local_settings() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    os.environ.setdefault("OPIDIA_INSECURE_COOKIE", "1")      # http://localhost, pas https
    # Sans réglage, c'est le pilote, avec la clé d'accès (server/accounts.py). Pour revoir la version de
    # test (le code à 6 chiffres) :  OPIDIA_PHASE=test python3 run.py
    os.environ.setdefault("OPIDIA_SITE", "http://localhost:%d" % PORT)      # une clé d'accès vaut pour un site
    _own("OPIDIA_SECRET", "secret.txt")
    _own("OPIDIA_ADMIN", "cle-admin.txt")      # à coller sur la page admin.html
    ai_key = os.path.join(DATA_DIR, "cle-openai.txt")       # la clé de l'IA qui range les nouvelles pages par rôle
    if not os.environ.get("OPIDIA_AI_KEY") and os.path.isfile(ai_key):          # (server/ia.py) ; sans ce fichier,
        with open(ai_key, encoding="ascii") as handle:                          # tout marche, sans l'IA
            os.environ["OPIDIA_AI_KEY"] = handle.read().strip()


def _own(variable: str, name: str) -> None:
    """Une valeur secrète propre à ce Mac : tirée au hasard la première fois, puis relue dans data/."""
    if os.environ.get(variable):
        return
    path = os.path.join(DATA_DIR, name)
    if not os.path.isfile(path):
        with open(path, "w", encoding="ascii") as handle:
            handle.write(secrets.token_hex(32))
        os.chmod(path, 0o600)
    with open(path, encoding="ascii") as handle:
        os.environ[variable] = handle.read().strip()


class Handler(BaseHTTPRequestHandler):
    server_version = "Opidia/1.0"
    protocol_version = "HTTP/1.1"
    web, csp = WEB_DIR, SITE_CSP

    def do_GET(self):
        self.answer()

    do_POST = do_PUT = do_DELETE = do_GET

    def service(self):
        from . import app
        return app

    def answer(self) -> None:
        service = self.service()
        url = urlparse(self.path)
        length = self.headers.get("Content-Length") or "0"
        length = int(length) if length.isdigit() else 0
        body = self.rfile.read(min(length, service.MAX_BODY + 1)) if length else b""
        if length > service.MAX_BODY:
            self.close_connection = True
        if url.path.startswith("/api/"):
            return self.reply(*service.handle(service.Request(self.command, url.path, url.query,
                                                              dict(self.headers.items()), body,
                                                              self.client_address[0])))
        if self.command != "GET":
            return self.reply(405, [], b"")
        return self.static(url.path)

    def static(self, path: str) -> None:
        if path == "/code.txt" and self.web == WEB_DIR:        # le code du serveur, à lire ; en ligne, c'est un fichier (tools/publier.py)
            from .source import page
            return self.reply(200, [("Content-Type", "text/plain; charset=utf-8"), ("Cache-Control", "no-store"),
                                    ("X-Content-Type-Options", "nosniff")], page())
        relative = path.lstrip("/")
        if relative == "" or relative.endswith("/"):
            relative += "index.html"
        full = os.path.realpath(os.path.join(self.web, relative))
        if not full.startswith(self.web + os.sep) or not os.path.isfile(full):
            return self.reply(404, [("Content-Type", "text/plain; charset=utf-8")],
                              "Page introuvable.".encode("utf-8"))
        with open(full, "rb") as handle:
            data = handle.read()
        kind = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if kind.startswith("text/") or kind in ("application/javascript", "image/svg+xml"):
            kind += "; charset=utf-8"
        self.reply(200, [("Content-Type", kind), ("Cache-Control", "no-store"),
                         ("Content-Security-Policy", self.csp),
                         ("X-Content-Type-Options", "nosniff"),
                         ("Referrer-Policy", "no-referrer")], data)

    def reply(self, status: int, headers, data: bytes) -> None:
        self.send_response(status)
        for name, value in headers:
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s  %s\n" % (self.log_date_time_string(), fmt % args))


class Communities(Handler):
    """La Une des communautés. L'adresse d'une demande contient le groupe : elle n'est pas écrite dans le journal."""
    web, csp = os.path.realpath(os.path.join(ROOT, "communautes")), COMMUNITIES_CSP

    def service(self):
        from . import communautes
        return communautes

    def log_message(self, fmt, *args):
        pass


def main() -> None:
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("image/svg+xml", ".svg")
    ThreadingHTTPServer.daemon_threads = True
    local_settings()
    beside = None
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
        if COMMUNITIES:
            beside = ThreadingHTTPServer((HOST, urlparse(COMMUNITIES).port), Communities)
            threading.Thread(target=beside.serve_forever, daemon=True).start()
    except OSError:
        sys.exit("Le port %d est déjà utilisé : Opidia tourne sans doute déjà. "
                 "Ouvrez http://localhost:%d dans le navigateur." % (PORT, PORT))

    def stop(*_):
        raise KeyboardInterrupt

    for name in ("SIGTERM", "SIGHUP"):        # SIGHUP : la fenêtre Terminal est fermée
        signal.signal(getattr(signal, name), stop)
    mongo = None
    try:
        mongo = start_mongo()
        from .app import prepare
        from .db import database
        prepare(database())
        print("Opidia est lancé : http://localhost:%d  (Ctrl+C pour arrêter)" % PORT, flush=True)
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if beside:
            beside.server_close()
        if mongo:
            mongo.terminate()
            try:
                mongo.wait(15)
            except subprocess.TimeoutExpired:
                mongo.kill()
