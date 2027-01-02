"""Vérifie l'API avec une vraie base MongoDB.   Lancer :  python3 -m unittest discover tests

Une base vide est créée dans un dossier temporaire, puis effacée. Wikipédia et
Wikidata sont remplacés par des réponses écrites ici : aucun appel sur internet.
"""
import base64
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "outils", "python"))
os.environ["OPIDIA_SECRET"] = "secret-pour-les-tests-seulement"
# Sans réglage, le serveur est au pilote. Ici, la plupart des tests créent leurs comptes avec le code à 6 chiffres
# de la version de test, plus court à écrire qu'une clé d'accès ; ceux du pilote changent d'étape eux-mêmes.
os.environ["OPIDIA_PHASE"] = "test"
os.environ["OPIDIA_DB_NAME"] = "opidia_tests"
MONGOD = os.path.join(ROOT, "outils", "mongodb", "bin", "mongod")
MONGO = {}
INVENTED = {"journal.fr", "a.fr"} | {"%s%d.fr" % (x, n) for x in "ab" for n in range(300)}


def setUpModule():
    from server import topics
    topics.SEED = os.path.join(ROOT, "tests", "seed.json")      # une petite liste fixe : 103 sujets
    if not os.path.isfile(MONGOD):
        raise unittest.SkipTest("MongoDB n'est pas dans outils/mongodb")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    MONGO["dir"] = tempfile.mkdtemp(prefix="opidia-tests-")
    MONGO["process"] = subprocess.Popen(
        [MONGOD, "--dbpath", MONGO["dir"], "--port", str(port), "--bind_ip", "127.0.0.1",
         "--wiredTigerCacheSizeGB", "0.25",
         "--setParameter", "indexBuildMinAvailableDiskSpaceMB=100"],     # cette base jetable pèse quelques Mo, pas 500
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.environ["MONGODB_URI"] = "mongodb://127.0.0.1:%d" % port
    for _ in range(100):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.1)
    raise RuntimeError("MongoDB n'a pas démarré")


def empty_base(db):
    """Une base vide pour chaque test. Refaire tous les index à chaque fois est long : on vide les collections.
    Si le test d'avant a touché aux index, la base entière est refaite."""
    from server import communautes, myia
    base = db.database()
    assert base.name == "opidia_tests", base.name

    def indexes():
        return {name: base[name].index_information() for name in base.list_collection_names()}
    now = indexes()
    if not MONGO.get("indexes") or any(MONGO["indexes"].get(name, {"_id_"}) != (kept if name in MONGO["indexes"] else set(kept))
                                       for name, kept in now.items()) or not set(MONGO["indexes"]) <= set(now):
        db.client().drop_database("opidia_tests")
        db.ensure_indexes(base)
        communautes.prepare(base)
        myia.prepare(base)
        MONGO["indexes"] = indexes()
        return
    for name in now:
        base[name].delete_many({})


def tearDownModule():
    if MONGO:
        from server import db
        db.client().close()
        db._client = None               # le fichier de tests suivant a sa propre base
        MONGO["process"].terminate()
        MONGO["process"].wait(20)
        shutil.rmtree(MONGO["dir"], ignore_errors=True)
        MONGO.clear()


# ------------------------------------------------------- un faux Wikipédia

PAGES = {   # (langue, titre): (identifiant, nature selon Wikidata, titres dans les autres langues[, d'autres faits : {"P27": [...]}])
    ("fr", "Inception"): ("Q25188", ["Q11424"], {"enwiki": "Inception"}),
    ("en", "Inception"): ("Q25188", ["Q11424"], {"frwiki": "Inception"}),
    ("fr", "Couscous"): ("Q9001", [], {"enwiki": "Couscous", "arwiki": "كسكس"}),
    ("ar", "كسكس"): ("Q9001", [], {"frwiki": "Couscous", "enwiki": "Couscous"}),
    ("en", "Couscous"): ("Q9001", [], {"frwiki": "Couscous"}),
}


class FakeWiki:
    def __init__(self):
        self.calls, self.down, self.photos = [], False, {}          # photos : {titre: ce que Wikipédia dit de sa photo}

    def __call__(self, url, params, wait=8):
        from server import wiki
        self.calls.append((url, dict(params)))
        if self.down:
            raise wiki.WikiUnavailable("en panne")
        if "wikidata" in url:
            found = {}
            for qid in params["ids"].split("|"):
                known = [v for v in PAGES.values() if v[0] == qid]
                claims = {prop: [{"rank": "normal", "mainsnak": {"datavalue": {"value": {"id": i}}}} for i in ids]
                          for prop, ids in dict(known[0][3] if len(known[0]) > 3 else {}, P31=known[0][1]).items()} if known else {}
                links = known[0][2] if known else {}
                found[qid] = {"id": qid, "claims": claims,
                              "sitelinks": {k: {"title": v} for k, v in links.items()}}
            return {"entities": found}
        lang = url.split("//")[1].split(".")[0]
        pages = []
        for title in params["titles"].split("|"):
            known = PAGES.get((lang, title))
            if title == "Mercure":
                pages.append({"ns": 0, "title": title, "pageprops": {
                    "wikibase_item": "Q1", "disambiguation": ""}})
            elif known:
                pages.append({"ns": 0, "title": title, "description": "description %s" % lang,
                              "extract": "Texte.", "fullurl": "https://%s.wikipedia.org/x" % lang,
                              "pageprops": {"wikibase_item": known[0]}, **self.photos.get(title, {})})
            else:
                pages.append({"ns": 0, "title": title, "missing": True})
        return {"query": {"pages": pages}}


class Person:
    """Un navigateur : garde son cookie, parle à l'API."""

    def __init__(self, ip="10.0.0.1"):
        self.cookie, self.ip = None, ip

    def call(self, method, path, body=None, content_type="application/json"):
        from server.app import Request, handle
        path, _, query = path.partition("?")
        headers = {"Content-Type": content_type}
        if self.cookie:
            headers["Cookie"] = self.cookie
        raw = b"" if body is None else json.dumps(body).encode("utf-8")
        status, out, data = handle(Request(method, path, query, headers, raw, self.ip))
        for name, value in out:
            if name == "Set-Cookie":
                self.cookie = value.split(";")[0]
                self.cookie_options = value
        return status, json.loads(data.decode("utf-8"))

    def ok(self, method, path, body=None):
        status, data = self.call(method, path, body)
        if status != 200:
            raise AssertionError("%s %s : %s %s" % (method, path, status, data))
        return data


class ApiTest(unittest.TestCase):
    number = 0

    def setUp(self):
        from server import app, db, medias, press, topics, towns, wiki
        empty_base(db)
        app._ready.clear()
        self._min, topics.MIN_NOTES = topics.MIN_NOTES, 1     # les calculs se vérifient dès la première note
        self.db, self.wiki = db.database(), FakeWiki()
        self._real, wiki.get_json = wiki.get_json, self.wiki
        self.papers, self._fetch, self._seen = {}, press.fetch, press._seen        # {adresse: page du journal}
        press.fetch, press._seen = self.read_paper, lambda photo: "ok"
        # des journaux inventés pour les tests, à côté des vrais
        self._sites, medias.SITES = medias.SITES, dict(dict.fromkeys(INVENTED, ""), **medias.SITES)
        self._towns, towns.fetch = towns.fetch, self.read_towns      # l'annuaire des communes
        self.towns_down, self.towns_asked = False, []

    def tearDown(self):
        from server import medias, press, topics, towns, wiki
        towns.fetch, medias.SITES = self._towns, self._sites
        wiki.get_json, press.fetch, press._seen, topics.MIN_NOTES = self._real, self._fetch, self._seen, self._min

    def read_towns(self, zip_code):
        if self.towns_down:
            raise OSError("en panne")
        self.towns_asked.append(zip_code)
        known = {"75011": [("Paris 11e Arrondissement", "75111")], "01400": [("Romans", "01328"), ("Condeissiat", "01113")],
                 "13001": [("Marseille", "13055"), ("Marseille 1er Arrondissement", "13201")]}
        return {"features": [{"properties": {"city": name, "citycode": code}} for name, code in known.get(zip_code, [])]}

    def read_paper(self, url):
        from server.press import Unreadable
        if url not in self.papers:
            raise Unreadable("réponse 403", final=True)
        if self.papers[url] is None:
            raise Unreadable("panne")
        if self.papers[url] == 404:                 # le journal répond que la page n'existe pas
            raise Unreadable("réponse 404", final=True, missing=True)
        return url, self.papers[url], True

    def person(self, sex="F", country="FR", birth="1990"):
        ApiTest.number += 1
        who = Person("10.1.%d.%d" % (self.number // 250, self.number % 250))
        who.code = "%06d" % self.number
        who.pseudo = who.ok("POST", "/api/account", {"code": who.code})["account"]["pseudo"]
        who.ok("PUT", "/api/me", {"country": country, "sex": sex, "birth": birth})
        return who

    def error(self, expected, answer):
        self.assertEqual((answer[0], answer[1].get("error")), expected)

    def counted(self, qid, dist):
        self.db.topics.update_one({"_id": qid}, {"$set": {"stats": {
            "n": sum(dist), "sum": sum(n * v for n, v in zip(dist, (-10, -3, 0, 3, 10))), "dist": dist, "none": 0}}})


class Accounts(ApiTest):
    def test_create_then_describe_yourself_then_come_back(self):
        someone = Person()
        self.assertIsNone(someone.ok("GET", "/api/me")["account"])
        created = someone.ok("POST", "/api/account", {"code": "061234"})["account"]
        self.assertFalse(created["complete"])
        self.assertIn("HttpOnly", someone.cookie_options)
        self.assertIn("SameSite=Lax", someone.cookie_options)
        self.assertIn("Secure", someone.cookie_options)
        self.assertEqual(someone.call("GET", "/api/rank")[0], 200)      # lire : le compte suffit (mode lecteur)
        self.error((403, "incomplete"), someone.call("PUT", "/api/topics/Q90/rating", {"value": 3}))
        done = someone.ok("PUT", "/api/me", {"country": "MA", "sex": "M", "birth": "1985"})
        self.assertTrue(done["account"]["complete"])
        self.assertEqual(done["account"]["age"], "35-49")
        someone.ok("DELETE", "/api/session")
        self.error((401, "sign_in"), someone.call("GET", "/api/rank"))

        phone = Person("10.0.0.2")
        back = phone.ok("POST", "/api/session", {"code": "061234"})["account"]
        self.assertEqual((back["pseudo"], back["country"]), (created["pseudo"], "MA"))
        phone.ok("GET", "/api/rank")

    def test_signing_out_really_closes_the_session(self):
        someone = self.person()
        old = someone.cookie
        someone.ok("DELETE", "/api/session")
        someone.cookie = old
        self.error((401, "sign_in"), someone.call("GET", "/api/rank"))

    def test_a_code_belongs_to_one_account(self):
        Person().ok("POST", "/api/account", {"code": "123456"})
        self.error((409, "code_taken"), Person().call("POST", "/api/account", {"code": "123456"}))

    def test_wrong_codes(self):
        for code in ("12345", "1234567", "12a456", "", None, 123456, "１２３４５６"):
            self.error((400, "code_format"), Person().call("POST", "/api/account", {"code": code}))
        self.error((404, "code_unknown"), Person().call("POST", "/api/session", {"code": "999999"}))

    def test_the_code_is_never_stored_nor_sent_back(self):
        someone = Person()
        answer = someone.ok("POST", "/api/account", {"code": "777123"})
        self.assertNotIn("777123", json.dumps(answer))
        self.assertNotIn("777123", str(list(self.db.accounts.find()) + list(self.db.sessions.find())))
        self.assertNotIn(someone.cookie.split("=")[1], str(list(self.db.sessions.find())))

    def test_guessing_codes_is_stopped(self):
        guesser = Person("10.9.9.9")
        answers = [guesser.call("POST", "/api/session", {"code": "%06d" % (500000 + i)})[0]
                   for i in range(12)]
        self.assertEqual(answers, [404] * 10 + [429] * 2)
        self.error((404, "code_unknown"), Person("10.9.9.8").call("POST", "/api/session",
                                                                  {"code": "500000"}))

    def test_identity_rules(self):
        someone = Person()
        someone.ok("POST", "/api/account", {"code": "222333"})
        this_year = datetime.date.today().year
        good = {"country": "FR", "sex": "F", "birth": "1990"}
        for field, value, code in (("country", "ZZ", "country"), ("sex", "Z", "sex"),
                                   ("sex", "X", "sex"),      # « Autre » n'est plus proposé à l'inscription
                                   ("birth", None, "birth"), ("birth", "", "birth"), ("birth", "90", "birth"),
                                   ("birth", 1990, "birth"), ("birth", "1990-05", "birth"),
                                   ("birth", "1990-02-30", "birth"),      # l'ancienne page : une date qui n'existe pas
                                   ("birth", "1801", "birth"),
                                   ("birth", "%d" % (this_year + 1), "birth"),
                                   ("birth", "%d" % (this_year - 10), "too_young"),
                                   ("birth", "%d" % (this_year - 17), "too_young")):
            self.error((400, code), someone.call("PUT", "/api/me", dict(good, **{field: value})))
        someone.ok("PUT", "/api/me", good)
        self.error((409, "identity_set"), someone.call("PUT", "/api/me", good))

    def test_the_town_is_optional_and_never_shown_to_others(self):
        paris = {"zip": "75011", "code": "75056", "name": "Paris"}
        good = {"country": "FR", "sex": "F", "birth": "1990"}
        self.error((401, "sign_in"), Person().call("POST", "/api/towns", {"zip": "75011"}))
        someone, other = Person(), self.person()
        name = someone.ok("POST", "/api/account", {"code": "222444"})["account"]["pseudo"]
        self.assertEqual(someone.ok("POST", "/api/towns", {"zip": "75011"})["towns"], [{"code": "75056", "name": "Paris"}])
        self.assertEqual([t["name"] for t in someone.ok("POST", "/api/towns", {"zip": "01400"})["towns"]],
                         ["Condeissiat", "Romans"])
        self.assertEqual(someone.ok("POST", "/api/towns", {"zip": "13001"})["towns"], [{"code": "13055", "name": "Marseille"}])
        self.assertEqual(someone.ok("POST", "/api/towns", {"zip": "99999"})["towns"], [])
        for bad in ("7501", "750111", "75O11", "", None, 75011, "７５０１１"):
            self.error((400, "zip"), someone.call("POST", "/api/towns", {"zip": bad}))
        # une ville qui n'est pas dans l'annuaire : rien n'est enregistré, pas même le reste
        self.error((400, "town"), someone.call("PUT", "/api/me", dict(good, town={"zip": "75011", "code": "01328"})))
        self.assertFalse(someone.ok("GET", "/api/me")["account"]["complete"])
        # le nom gardé est celui de l'annuaire, pas celui que la page envoie
        done = someone.ok("PUT", "/api/me", dict(good, town={"zip": "75011", "code": "75056", "name": "<b>Lyon</b>"}))
        self.assertEqual(done["account"]["town"], paris)
        self.assertNotIn("town", self.db.topics.find_one() or {})
        seen = json.dumps(other.ok("GET", "/api/people/" + name))
        self.assertNotIn("Paris", seen)
        self.assertNotIn("75011", seen)
        self.assertEqual(self.towns_asked.count("75011"), 1)          # l'annuaire n'est interrogé qu'une fois
        # elle se change et s'efface ; le reste ne bouge pas
        moved = someone.ok("PUT", "/api/me", {"town": {"zip": "01400", "code": "01328"}})["account"]
        self.assertEqual((moved["town"]["name"], moved["country"], moved["complete"]), ("Romans", "FR", True))
        self.assertIsNone(someone.ok("PUT", "/api/me", {"town": None})["account"]["town"])
        self.assertNotIn("town", self.db.accounts.find_one({"pseudo": name}))
        self.assertIsNone(other.ok("GET", "/api/me")["account"]["town"])      # jamais donnée

    def test_the_town_service_can_be_down(self):
        self.towns_down = True
        someone = Person()
        someone.ok("POST", "/api/account", {"code": "222555"})
        good = {"country": "FR", "sex": "F", "birth": "1990"}
        self.error((502, "town_down"), someone.call("POST", "/api/towns", {"zip": "75011"}))
        self.error((502, "town_down"), someone.call("PUT", "/api/me", dict(good, town={"zip": "75011", "code": "75056"})))
        self.assertTrue(someone.ok("PUT", "/api/me", good)["account"]["complete"])      # sans la ville, on entre

    def test_age_group_changes_with_the_year(self):
        from server.accounts import age_range
        day = datetime.date
        self.assertEqual(age_range(2000, day(2024, 12, 31)), "18-24")
        self.assertEqual(age_range(2000, day(2025, 1, 1)), "25-34")
        self.assertEqual(age_range(1950, day(2026, 1, 1)), "65+")

    def test_only_the_year_of_birth_is_kept(self):
        from server import accounts
        new = self.person(birth="1988")
        old_page = self.person(birth="1990-05-17")      # une page de l'ancienne version, restée ouverte
        kept = {a["pseudo"]: a for a in self.db.accounts.find({"pseudo": {"$in": [new.pseudo, old_page.pseudo]}})}
        self.assertEqual((kept[new.pseudo]["birth_year"], kept[old_page.pseudo]["birth_year"]), (1988, 1990))
        self.assertFalse([a for a in kept.values() if "birth" in a])
        self.assertNotIn("1990-05-17", json.dumps(old_page.ok("GET", "/api/me")))

        # les comptes d'avant : la date entière devient une année, et un compte resté sans identité le reste
        self.db.accounts.insert_many([
            {"_id": "avant-1", "code": "a1", "pseudo": "Avant_1", "pseudo_key": "avant_1",
             "country": "FR", "sex": "F", "birth": "1972-03-04"},
            {"_id": "avant-2", "code": "a2", "pseudo": "Avant_2", "pseudo_key": "avant_2",
             "country": None, "sex": None, "birth": None}])
        for _ in range(2):      # une seconde fois : sans effet
            accounts.migrate(self.db)
            done, empty = (self.db.accounts.find_one({"_id": i}) for i in ("avant-1", "avant-2"))
            self.assertEqual((done["birth_year"], empty["birth_year"]), (1972, None))
            self.assertTrue(accounts.is_complete(done) and not accounts.is_complete(empty))
        self.assertEqual(self.db.accounts.count_documents({"birth": {"$exists": True}}), 0)
        self.db.accounts.delete_many({"_id": {"$in": ["avant-1", "avant-2"]}})

    def test_pseudo_can_change_but_not_to_one_already_taken(self):
        one, two = self.person(), self.person()
        self.assertEqual(one.ok("PUT", "/api/me", {"pseudo": "Élodie-75"})["account"]["pseudo"], "Élodie-75")
        self.error((409, "pseudo_taken"), two.call("PUT", "/api/me", {"pseudo": "élodie-75"}))
        for bad in ("ab", "<b>x</b>", "a b c", "_abc", "x" * 25, None):
            self.error((400, "pseudo_format"), two.call("PUT", "/api/me", {"pseudo": bad}))

    def test_a_form_from_another_site_is_refused(self):
        someone = self.person()
        self.error((415, "request"), someone.call("POST", "/api/links", {"url": "a.fr"}, "text/plain"))
        # ce qu'un formulaire d'un autre site peut envoyer : le mot « json » ne suffit pas, il faut le vrai type
        for kind in ("text/plain; application/json", "text/plain;charset=application/json", "application/jsonp", ""):
            self.error((415, "request"), someone.call("POST", "/api/links", {"url": "a.fr"}, kind))
        for kind in ("application/json; charset=utf-8", "Application/JSON"):
            self.assertNotEqual(someone.call("POST", "/api/links", {"url": "a.fr"}, kind)[0], 415, kind)

    def test_database_failures_and_bad_requests_stay_clean(self):
        someone = self.person()
        self.error((404, "address"), someone.call("GET", "/api/nothing"))
        self.error((404, "address"), someone.call("POST", "/api/me", {}))
        for body in ({"code": {"$gt": ""}}, {"code": ["1"]}):
            self.error((400, "code_format"), Person().call("POST", "/api/session", body))
        self.error((404, "topic"), someone.call("POST", "/api/comments",
                                                {"kind": "topic", "target": {"$ne": 1}, "text": "x"}))
        self.error((404, "item"), someone.call("PUT", "/api/push",
                                               {"kind": "comment", "id": {"$ne": 1}, "value": 1}))


class Topics(ApiTest):
    def test_starter_topics_have_no_rating(self):
        someone = self.person()
        for kind in ("people", "things"):
            self.assertEqual(someone.ok("GET", "/api/rank?kind=" + kind)["groups"], [])
        answer = someone.ok("GET", "/api/deck?kind=things")
        self.assertEqual((len(answer["cards"]), answer["left"]), (20, 68))
        self.assertTrue(all(t["n"] == 0 and t["kind"] == "things" for t in answer["cards"]))
        english = someone.ok("GET", "/api/deck?kind=things&lang=en")["cards"]
        self.assertNotEqual([t["title"] for t in answer["cards"]], [t["title"] for t in english])

    def test_people_and_topics_are_never_mixed(self):
        someone = self.person()
        people = someone.ok("GET", "/api/deck?kind=people")
        self.assertEqual(people["left"], 35)
        self.assertTrue(all(t["kind"] == "people" and t["group"].startswith("p-") for t in people["cards"]))
        self.assertEqual(people["known"], ["p-art", "p-business", "p-media", "p-music", "p-politics",
                                           "p-spiritual", "p-sport"])
        players = someone.ok("GET", "/api/deck?kind=people&group=p-sport")
        self.assertEqual((players["left"], {t["group"] for t in players["cards"]}), (10, {"p-sport"}))
        self.assertEqual(someone.ok("GET", "/api/deck?kind=things&group=places")["left"], 6)
        for qid, value in (("Q21621995", 10), ("Q22686", -3), ("Q90", 3)):     # Mbappé, Trump, Paris
            someone.ok("PUT", "/api/topics/%s/rating" % qid, {"value": value})
        ranked = someone.ok("GET", "/api/rank?kind=people")["groups"]
        self.assertEqual([(g["group"], [t["id"] for t in g["rows"]]) for g in ranked],
                         [("p-politics", ["Q22686"]), ("p-sport", ["Q21621995"])])
        things = someone.ok("GET", "/api/rank?kind=things")["groups"]
        self.assertEqual([(g["group"], g["total"]) for g in things], [("places", 1)])
        self.assertEqual(someone.ok("GET", "/api/deck?kind=people&group=p-sport")["left"], 9)
        self.assertEqual(someone.ok("GET", "/api/deck?kind=inconnu")["kind"], "people")

    def test_starter_topics_already_there_get_their_category(self):
        from server import app
        self.db.topics.update_many({}, {"$set": {"category": "other"}, "$unset": {"seed": ""}})      # comme avant
        self.db.meta.delete_one({"_id": "seed"})
        app._ready.clear()
        self.assertEqual(self.person().ok("GET", "/api/deck?kind=people")["left"], 35)

    def test_the_list_of_well_known_pages_can_change(self):
        from server import app
        kept = self.person()
        self.db.topics.update_one({"_id": "Q90"}, {"$set": {"seed": 900}})
        self.db.topics.insert_one(dict(self.db.topics.find_one({"_id": "Q90"}), _id="Q1", seed=0))      # sorti de la liste
        self.db.meta.update_one({"_id": "seed"}, {"$set": {"version": 1}})
        app._ready.clear()
        kept.ok("GET", "/api/me")
        self.assertLess(self.db.topics.find_one({"_id": "Q90"})["seed"], 103)
        self.assertNotIn("seed", self.db.topics.find_one({"_id": "Q1"}))                 # il reste, sans rang
        self.assertEqual(self.db.topics.count_documents({"seed": {"$exists": True}}), 103)

    def test_pages_already_there_are_closed_when_the_rules_change(self):
        from server import app
        PAGES[("fr", "Une religion")] = ("Q99990010", ["Q9174"], {})
        PAGES[("fr", "Une ville")] = ("Q99990011", ["Q515"], {})
        try:
            before = self.person()
            old = dict(self.db.topics.find_one({"_id": "Q90"}), class_version=1)
            for key in ("seed", "closed"):
                old.pop(key, None)
            for qid in ("Q99990010", "Q99990011"):
                self.db.topics.insert_one(dict(old, _id=qid))
            # sans rien attendre : une note sur une page rangée par une version d'avant fait d'abord relire la règle
            status, data = before.call("PUT", "/api/topics/Q99990010/rating", {"value": -10})
            self.assertEqual((status, data["error"]), (403, "closed"))
            before.ok("PUT", "/api/topics/Q99990011/rating", {"value": 3})
            self.db.topics.update_many({"_id": {"$in": ["Q99990010", "Q9077"]}}, {"$set": {"class_version": 1, "closed": None}})
            self.db.topics.insert_one(dict(old, _id="Q9077"))                    # Moïse : dans la liste à la main
            self.db.meta.update_one({"_id": "seed"}, {"$set": {"version": 1}})
            app._ready.clear()
            before.ok("GET", "/api/me")
        finally:
            del PAGES[("fr", "Une religion")], PAGES[("fr", "Une ville")]
        shut = {t["_id"]: t.get("closed") for t in self.db.topics.find({"_id": {"$in": ["Q9077", "Q99990010", "Q99990011"]}})}
        self.assertEqual(shut, {"Q9077": "foi", "Q99990010": "foi", "Q99990011": None})

    def test_one_topic_for_all_languages(self):
        someone = self.person()
        french = someone.ok("POST", "/api/topics", {"lang": "fr", "title": "Couscous"})
        arabic = someone.ok("POST", "/api/topics", {"lang": "ar", "title": "كسكس"})
        self.assertEqual(french["id"], arabic["id"])
        self.assertEqual(self.db.topics.count_documents({"_id": "Q9001"}), 1)
        english = someone.ok("GET", "/api/topics/Q9001?lang=en")
        self.assertEqual((english["page_lang"], english["desc"]), ("en", "description en"))

    def test_topic_is_filed_in_its_section(self):
        self.assertEqual(self.person().ok("POST", "/api/topics", {"lang": "fr", "title": "Inception"})
                         ["section"], "culture")

    def test_a_known_topic_asks_wikipedia_nothing(self):
        someone = self.person()
        someone.ok("POST", "/api/topics", {"lang": "fr", "title": "Inception"})
        before = len(self.wiki.calls)
        someone.ok("POST", "/api/topics", {"lang": "fr", "title": "Inception"})
        someone.ok("GET", "/api/topics/Q25188")
        self.assertEqual(len(self.wiki.calls), before)

    def test_pages_that_are_not_topics(self):
        someone = self.person()
        for title in ("Cette page n'existe pas", "Mercure"):
            self.error((404, "topic"), someone.call("POST", "/api/topics", {"lang": "fr", "title": title}))
        for lang, title in (("xx", "Paris"), ("fr", ""), ("fr", "A|B"), ("fr", None), ("../", "x")):
            self.error((400, "topic"), someone.call("POST", "/api/topics", {"lang": lang, "title": title}))
        self.error((404, "topic"), someone.call("GET", "/api/topics/Q999999999"))

    def test_wikipedia_down(self):
        someone = self.person()
        self.wiki.down = True
        self.error((502, "wiki_down"), someone.call("POST", "/api/topics", {"lang": "fr", "title": "Inception"}))
        someone.ok("GET", "/api/topics/Q90")      # un sujet déjà connu s'ouvre quand même

    def test_a_missing_picture_is_looked_for_again(self):
        """Wikipédia a souvent une photo plus tard : elle arrive à l'ouverture de la page, une demande toutes les six heures au plus."""
        from server import topics
        someone = self.person()
        qid = someone.ok("POST", "/api/topics", {"lang": "fr", "title": "Couscous"})["id"]
        old = topics.now() - datetime.timedelta(hours=topics.PHOTO_HOURS + 1)
        seen = lambda: someone.ok("GET", "/api/topics/" + qid)
        later = lambda: self.db.topics.update_one({"_id": qid}, {"$set": {"photo_at": old}})
        asked = len(self.wiki.calls)
        self.assertEqual((seen()["image"], len(self.wiki.calls)), ("", asked))                    # elle vient d'être lue
        later()
        self.assertEqual((seen()["image"], len(self.wiki.calls)), ("", asked + 1))                # toujours rien
        self.wiki.photos["Couscous"] = {"thumbnail": {"source": "https://upload.wikimedia.org/c.jpg"}, "pageimage": "C.jpg"}
        self.assertEqual((seen()["image"], len(self.wiki.calls)), ("", asked + 1))                # pas avant six heures
        later()
        self.wiki.down = True
        self.assertEqual(seen()["image"], "")                                                     # Wikipédia en panne : la page s'ouvre
        later()
        self.wiki.down = False
        self.db.topics.update_one({"_id": qid}, {"$set": {"pages.fr.extract": "Le texte d'avant."}})
        view = seen()
        self.assertEqual((view["image"], view["file"], view["extract"]), ("https://upload.wikimedia.org/c.jpg", "C.jpg", "Le texte d'avant."))
        later()
        asked = len(self.wiki.calls)
        self.assertEqual((seen()["image"], len(self.wiki.calls)), (view["image"], asked))         # elle en a une : plus rien à demander
        # un sujet ouvert par une version d'avant, sans date ; une page fermée n'est pas cherchée
        for closed, image in ((None, view["image"]), ("foi", "")):
            self.db.topics.update_one({"_id": qid}, {"$set": {"pages.fr.image": "", "closed": closed}, "$unset": {"photo_at": ""}})
            self.assertEqual(seen()["image"], image)


class Ratings(ApiTest):
    def rate(self, who, value, qid="Q90"):
        return who.ok("PUT", "/api/topics/%s/rating" % qid, {"value": value})

    def test_one_rating_per_person_and_the_new_one_replaces_the_old(self):
        one, two = self.person(), self.person()
        self.rate(one, 10)
        self.rate(two, 3)
        seen = self.rate(one, -3)
        self.assertEqual((seen["n"], seen["score"], seen["dist"]), (2, 0, [0, 1, 0, 1, 0]))
        self.assertEqual(self.db.ratings.count_documents({}), 2)

    def test_two_ratings_at_the_same_instant_are_both_counted(self):
        """La première personne compte les notes ; pendant ce temps, une deuxième note arrive. Le total de la
        première, déjà dépassé, ne doit pas remplacer le bon (avant : 3 notes comptées pour 4 en base)."""
        from server import topics
        slow, quick = self.person(), self.person()
        real, waiting = topics.recount, [True]

        def recount(collection, query, what, compute, **more):
            def overtaken():
                values = compute()                  # elle a compté : une seule note
                if waiting:
                    waiting.clear()
                    self.rate(quick, -10)           # l'autre note arrive, et son compte passe avant
                return values
            return real(collection, query, what, overtaken, **more)
        topics.recount = recount
        try:
            self.rate(slow, 10)
        finally:
            topics.recount = real
        self.assertEqual(self.db.topics.find_one({"_id": "Q90"})["stats"],
                         {"n": 2, "sum": 0, "dist": [1, 0, 0, 0, 1], "none": 0})
        self.assertEqual(slow.ok("GET", "/api/topics/Q90")["n"], 2)

    def test_only_five_values(self):
        someone = self.person()
        for value in (1, 5, -11, "10", None, True, 3.5, [3], "", "NONE", "aucun"):
            self.error((400, "value"), someone.call("PUT", "/api/topics/Q90/rating", {"value": value}))

    def test_no_interest_is_an_opinion_but_not_a_rating(self):
        one, two, three = self.person(), self.person(), self.person()
        self.rate(one, 10)
        seen = self.rate(two, "none")
        self.assertEqual((seen["n"], seen["score"], seen["median"], seen["dist"], seen["none"], seen["rated"]),
                         (1, 10, 10, [0, 0, 0, 0, 1], 1, True))
        self.assertEqual(self.db.ratings.count_documents({"value": None}), 1)
        self.assertEqual([g["n"] for g in seen["groups"]["sex"]], [1])
        self.assertNotIn("Q90", [c["id"] for c in two.ok("GET", "/api/deck?kind=things&group=places")["cards"]])

        def trend():
            row = one.ok("GET", "/api/rank?kind=things&group=places&sort=new")["rows"][0]
            self.assertNotIn("delta", row)      # le score gagné dans la semaine ne se publie pas : voir HotSpots
            return row["id"], row["n"], row["new"], sum(e["new"] for e in self.db.events.find({"topic": row["id"]}))
        self.assertEqual(trend(), ("Q90", 1, 1, 1))
        seen = self.rate(two, -3)                       # la personne se décide : c'est une nouvelle note
        self.assertEqual((seen["n"], seen["none"], seen["score"]), (2, 0, 7))
        self.assertEqual(trend(), ("Q90", 2, 2, 2))
        seen = self.rate(two, "none")                   # et revient à « Pas d'avis »
        self.assertEqual((seen["n"], seen["none"], seen["score"]), (1, 1, 10))
        self.assertEqual(trend(), ("Q90", 1, 1, 1))
        seen = two.ok("DELETE", "/api/topics/Q90/rating")
        self.assertEqual((seen["n"], seen["none"], seen["rated"]), (1, 0, False))
        self.assertEqual(trend(), ("Q90", 1, 1, 1))
        seen = self.rate(three, "none", "Q101625")      # un sujet que personne n'a noté n'entre pas au classement
        self.assertEqual((seen["n"], seen["none"], seen["median"]), (0, 1, None))
        self.assertEqual([r["id"] for r in one.ok("GET", "/api/rank?kind=things&group=places")["rows"]], ["Q90"])
        self.assertEqual(three.ok("GET", "/api/people/" + three.pseudo)["ratings"], 0)

    def test_nobody_is_told_which_rating_was_given(self):
        someone = self.person()
        seen = self.rate(someone, -10)
        self.assertIs(seen["rated"], True)
        self.assertFalse({"value", "my", "mine", "rating"} & set(seen))
        self.assertIs(self.person().ok("GET", "/api/topics/Q90")["rated"], False)

    def test_withdrawing_a_rating(self):
        someone = self.person()
        self.rate(someone, 10)
        seen = someone.ok("DELETE", "/api/topics/Q90/rating")
        self.assertEqual((seen["n"], seen["score"], seen["rated"]), (0, 0, False))
        self.assertEqual(someone.ok("GET", "/api/rank?kind=things")["groups"], [])

    def test_no_result_is_published_before_enough_ratings(self):
        from server import topics
        topics.MIN_NOTES = 3
        one, two, three, four = self.person(), self.person(), self.person(), self.person()
        self.rate(one, 10)
        self.rate(one, 10, "Q641")
        self.rate(two, "none")
        seen = self.rate(two, -3, "Q641")          # deux notes : on dit combien, pas ce qu'elles disent
        self.assertEqual((seen["n"], seen["open"], seen["need"]), (2, False, 1))
        for key in ("median", "score", "avg", "dist", "groups"):
            self.assertIsNone(seen[key], key)
        self.assertEqual((seen["split"], seen["none"], seen["rated"]), (False, 0, True))
        self.assertEqual(one.ok("GET", "/api/topics/Q90")["none"], 0)       # un seul « Pas d'avis » ne se voit pas
        for who, value in ((two, 3), (three, 3), (four, -3)):
            self.rate(who, value)
        seen = one.ok("GET", "/api/topics/Q90")
        self.assertEqual((seen["n"], seen["open"], seen["need"], seen["median"], seen["dist"]),
                         (4, True, 0, 3, [0, 1, 0, 2, 1]))
        listed = one.ok("GET", "/api/rank?kind=things&group=places&sort=low")
        self.assertEqual(listed["min_notes"], 3)
        self.assertEqual([(r["id"], r["open"], r["median"], r["score"]) for r in listed["rows"]],
                         [("Q90", True, 3, 13), ("Q641", False, None, None)])        # pas classé : à la fin
        self.assertEqual(self.rate(three, 3, "Q641")["median"], 3)          # la troisième note ouvre le résultat

    def test_a_page_never_offered_can_still_be_found(self):
        from server import pile
        someone = self.person()                     # la première demande remplit la base
        qid, there = pile.NEVER[0], self.db.topics.find_one({"_id": "Q90"})
        self.db.topics.insert_many([dict(there, _id=q, seed=i, category="p-politics", section="politics", human=True)
                                    for i, q in enumerate((qid, "Q9999901", "Q9999902"))])
        with_it = self.db.topics.count_documents({"category": "p-politics", "closed": None})
        found = someone.ok("GET", "/api/deck?kind=people&group=p-politics")
        self.assertEqual(found["left"], with_it - 1)
        self.assertNotIn(qid, [c["id"] for c in found["cards"]])
        page = someone.ok("GET", "/api/topics/" + qid)
        self.assertEqual((page["id"], page["closed"]), (qid, None))              # pas proposée, mais pas fermée : elle se note
        self.assertTrue(self.rate(someone, 3, qid)["rated"])

    def test_skipping_a_card_records_nothing(self):
        someone = self.person()
        before = someone.ok("GET", "/api/deck?kind=things&group=places")
        first = before["cards"][0]["id"]
        seen = someone.ok("POST", "/api/deck?kind=things&group=places", {"skip": [first, "Q0", 7, "x", None]})
        self.assertNotIn(first, [c["id"] for c in seen["cards"]])
        self.assertEqual((seen["left"], seen["skipped"]), (before["left"] - 1, 1))
        self.assertEqual(self.db.ratings.count_documents({}), 0)                 # passer n'est pas un avis
        self.assertIn(first, [c["id"] for c in someone.ok("GET", "/api/deck?kind=things&group=places")["cards"]])
        self.rate(someone, 3, first)                                             # une fois notée, elle ne compte plus comme passée
        self.assertEqual(someone.ok("POST", "/api/deck?kind=things&group=places", {"skip": [first]})["skipped"], 0)
        self.assertEqual(someone.ok("POST", "/api/deck?kind=things", {"skip": "Q90"})["skipped"], 0)

    def test_each_person_sets_their_own_pile(self):
        one, two = self.person(), self.person()
        rules = one.ok("GET", "/api/pile")
        self.assertEqual((rules["groups"], rules["rules"], rules["shares"]),
                         ([], ["known", "near", "any"], {"known": 6, "near": 3, "any": 1}))
        self.assertIn("p-sport", rules["known"]["people"])
        # Des catégories : la pile ne montre qu'elles, une famille sans choix montre tout
        changed = one.ok("PUT", "/api/pile", {"groups": ["p-music", "p-sport"], "rules": ["any"]})
        self.assertEqual((changed["groups"], changed["rules"], changed["shares"]),
                         (["p-music", "p-sport"], ["any"], {"any": 10}))
        people = one.ok("GET", "/api/deck?kind=people")
        self.assertEqual(({c["group"] for c in people["cards"]}, people["mine"], {c["why"] for c in people["cards"]}),
                         ({"p-music", "p-sport"}, ["p-music", "p-sport"], {"any"}))
        self.assertEqual((one.ok("GET", "/api/deck?kind=things")["left"], one.ok("GET", "/api/deck?kind=things")["mine"]), (68, []))
        self.assertEqual({c["group"] for c in one.ok("GET", "/api/deck?kind=people&group=p-politics")["cards"]}, {"p-politics"})
        self.assertEqual(two.ok("GET", "/api/deck?kind=people")["left"], 35)            # son réglage n'est qu'à lui
        # Personne d'autre ne le voit
        name = one.ok("GET", "/api/me")["account"]["pseudo"]
        self.assertNotIn("p-music", json.dumps(two.ok("GET", "/api/people/" + name)))
        # Toutes les catégories et l'ordre « Suggestions » : c'est le réglage de départ, rien n'est gardé
        one.ok("PUT", "/api/pile", {"groups": rules["known"]["people"], "order": "suggest", "rules": ["any", "near", "known"]})
        self.assertEqual(self.db.accounts.count_documents({"pile": {"$exists": True}}), 0)
        for bad in ({}, {"groups": [], "rules": []}, {"groups": ["x"], "rules": ["any"]}, {"groups": [], "rules": ["y"]},
                    {"groups": [{"$ne": 1}], "rules": ["any"]}, {"groups": "p-music", "rules": ["any"]}):
            self.error((400, "pile"), one.call("PUT", "/api/pile", bad))

    def test_the_pile_follows_its_rules(self):
        from server import pile, topics
        one, two = self.person(), self.person()
        self.rate(one, 3, "Q90")
        self.rate(one, 3, "Q641")
        self.rate(two, 3, "Q641")
        with mock.patch.object(topics, "MIN_NOTES", 5):
            three = self.person()
            three.ok("PUT", "/api/pile", {"groups": [], "order": "mix", "rules": ["known", "near", "any"]})
            cards = three.ok("GET", "/api/deck?kind=things")["cards"]
            self.assertEqual(len({c["id"] for c in cards}), 20)                         # jamais deux fois la même
            near = [c["id"] for c in cards if c["why"] == "near"]
            # La plus proche d'un résultat d'abord (sauf si « les plus connues », tirées au hasard, l'ont déjà donnée)
            self.assertEqual(near[0], "Q90" if cards[0]["id"] == "Q641" else "Q641")
            self.assertIn("Q90", [c["id"] for c in cards])
            self.assertEqual(cards[0]["why"], "known")
            # Un ordre qui n'a plus rien : la pile s'arrête, elle ne tire pas au hasard sans qu'on l'ait demandé
            three.ok("PUT", "/api/pile", {"groups": [], "rules": ["near"]})
            alone = three.ok("GET", "/api/deck?kind=things")
            self.assertEqual([(c["id"], c["why"]) for c in alone["cards"]], [("Q641", "near"), ("Q90", "near")])
            self.rate(three, 3, "Q641")
            self.rate(three, 3, "Q90")
            alone = three.ok("GET", "/api/deck?kind=things")
            self.assertEqual((alone["cards"], alone["left"], alone["order"]), ([], 66, "mix"))      # il reste des cartes : l'écran propose un autre ordre
        # Les parts promises, sur dix cartes, quand chaque règle a de quoi faire
        with mock.patch.object(pile, "_draw", lambda found, rule, salt: [{"_id": rule + str(i)} for i in range(60)]):
            for rules, shares in pile.SHARES.items():
                drawn = [rule for _, rule in pile._mix([], rules, "")][:10]
                self.assertEqual(tuple(drawn.count(r) for r in rules), shares)

    def test_suggestions_start_with_the_most_rated(self):
        """42, 18, 12, 8, 4 et 3 avis : Suggestions donne 42, 18, 12, 4, 8 ; « Les plus notées », 42, 18, 12, 8, 4."""
        from server import topics
        someone = self.person()
        want = ["/api/deck?kind=people", {"skip": []}]
        with mock.patch.object(topics, "MIN_NOTES", 5):
            # Un catalogue neuf : la sélection de départ, tirée pour chaque compte entre pages de rang voisin, sans deux cartes du même genre à la suite
            new = someone.ok("POST", *want)["cards"]
            ranks = [t["_id"] for t in self.db.topics.find({"category": {"$in": list(topics.PEOPLE)}, "closed": None}).sort("seed", 1)]
            self.assertEqual({c["say"] for c in new}, {"start"})
            first = {self.person().ok("POST", *want)["cards"][0]["id"] for _ in range(12)}
            self.assertTrue(first <= set(ranks[:12]) and len(first) > 2, first)          # personne n'est en tête pour tout le monde
            self.assertTrue(all(a["group"] != b["group"] for a, b in zip(new, new[1:10])))
            self.assertEqual([c["id"] for c in new], [c["id"] for c in someone.ok("POST", *want)["cards"]])      # le même ordre à chaque demande
            ids = [t["_id"] for t in self.db.topics.find({"category": {"$in": list(topics.PEOPLE)}}).sort("seed", -1).limit(6)]
            for qid, n in zip(ids, (42, 18, 12, 8, 4, 3)):          # la plus notée n'a que des −10 : cela ne change rien
                self.counted(qid, [42, 0, 0, 0, 0] if n == 42 else [0, 0, 0, n, 0])
            cards = someone.ok("POST", *want)["cards"]
            self.assertEqual([c["n"] for c in cards[:7]], [42, 18, 12, 4, 8, 3, 0])
            self.assertEqual([c["say"] for c in cards[:7]], ["n", "n", "n", "near", "n", "near", "start"])
            self.assertTrue(all(c["median"] is None for c in cards if c["n"] < 5))       # l'avis général ne se devine pas
            someone.ok("PUT", "/api/pile", {"groups": [], "roles": [], "order": "most", "rules": ["known", "near", "any"], "life": "", "country": ""})
            self.assertEqual([c["n"] for c in someone.ok("POST", *want)["cards"][:7]], [42, 18, 12, 8, 4, 3, 0])
            # À égalité : le rang de départ, puis l'identifiant
            self.counted(ids[1], [0, 0, 42, 0, 0])
            self.assertEqual([c["id"] for c in someone.ok("POST", *want)["cards"][:2]], [ids[1], ids[0]])
            for page in (0, 1):           # une page venue de la recherche n'a pas de rang : après les autres, les plus petits identifiants d'abord
                self.db.topics.insert_one(dict({k: v for k, v in self.db.topics.find_one({"_id": ids[0]}).items() if k != "seed"}, _id=("Q900", "Q8000")[page]))
            self.assertEqual([c["id"] for c in someone.ok("POST", *want)["cards"][:4]], [ids[1], ids[0], "Q900", "Q8000"])

    def test_a_saved_order_is_kept(self):
        """Un réglage d'avant l'ordre « Suggestions » : la combinaison choisie reste ; qui n'avait rien choisi passe aux suggestions."""
        one = self.person()
        account = self.db.accounts.find_one({"pseudo": one.pseudo})["_id"]
        for rules, order in ((["near", "any"], "mix"), (["known"], "mix"), (["known", "near", "any"], "suggest")):
            self.db.accounts.update_one({"_id": account}, {"$set": {"pile": {"groups": ["p-sport"], "rules": rules, "life": "", "country": ""}}})
            seen = one.ok("GET", "/api/pile")
            self.assertEqual((seen["order"], seen["rules"], seen["groups"]), (order, rules, ["p-sport"]))
        # Les trois règles choisies ensemble, cette fois exprès : elles sont gardées
        one.ok("PUT", "/api/pile", {"groups": [], "roles": [], "order": "mix", "rules": ["known", "near", "any"], "life": "", "country": ""})
        self.assertEqual(one.ok("GET", "/api/pile")["order"], "mix")
        # Une page ouverte depuis l'ancienne version n'envoie ni l'ordre ni les rôles : ils ne se perdent pas
        one.ok("PUT", "/api/pile", {"groups": ["p-media"], "roles": ["commentateur"], "order": "most", "rules": ["known", "near", "any"], "life": "", "country": ""})
        old = one.ok("PUT", "/api/pile", {"groups": ["p-media"], "rules": ["known", "near", "any"], "life": "dead", "country": ""})
        self.assertEqual((old["order"], old["roles"], old["life"]), ("most", ["commentateur"], "dead"))
        # Un rôle qui n'est plus dans les catégories choisies s'en va ; un filtre inconnu est refusé
        self.assertEqual(one.ok("PUT", "/api/pile", {"groups": ["p-sport"], "roles": ["commentateur", "tennis"], "order": "most", "rules": ["any"]})["roles"], ["tennis"])
        for bad in ({"order": "au pif"}, {"order": ["most"]}, {"roles": ["inconnu"]}, {"roles": "tennis"}, {"roles": [{"$ne": 1}]}):
            self.error((400, "pile"), one.call("PUT", "/api/pile", dict({"groups": [], "rules": ["any"], "order": "most"}, **bad)))
        self.assertEqual(one.ok("GET", "/api/pile")["roles"], ["tennis"])

    def test_skipped_cards_stay_away_even_by_the_hundreds(self):
        """Plus de 500 cartes passées : la pile se lit par lots, sans se répéter, et sa fin est exacte."""
        someone = self.person()
        there = self.db.topics.find_one({"_id": "Q90"})
        more = ["Q%d" % (7000000 + i) for i in range(1200)]
        self.db.topics.insert_many([dict(there, _id=q, seed=5000 + i) for i, q in enumerate(more)])
        every = [t["_id"] for t in self.db.topics.find({"section": "places", "closed": None}).sort("seed", 1)]
        path = "/api/deck?kind=things&group=places"
        self.assertEqual(someone.ok("GET", path)["left"], len(every))

        def next_cards(skip):          # ce que fait le navigateur (deckGet, web/app/app.js)
            asked, at = 1, 0
            while at is not None:
                lot = someone.ok("POST", path, {"skip": sorted(skip)[:500], "scan": at})
                asked, at = asked + 1, lot["next"]
                self.assertLessEqual(len(lot["ids"]), 500)
                fresh = [q for q in lot["ids"] if q not in skip]
                if fresh:
                    return [c["id"] for c in someone.ok("POST", path, {"only": fresh[:20]})["cards"]], asked
            return [], asked
        skip = set(every[:-25])
        cards, asked = next_cards(skip)
        self.assertEqual((len(set(cards)), set(cards) <= set(every[-25:]), asked <= 5), (20, True, True))
        skip |= set(cards)
        self.assertEqual(set(next_cards(skip)[0]), set(every[-25:]) - set(cards))
        skip |= set(every[-25:])
        self.assertEqual(next_cards(skip)[0], [])                                     # tout est passé : la fin, et rien ne revient
        seen = someone.ok("POST", path, {"only": sorted(skip)[:500]})               # « Revoir les cartes passées » : celles de la sélection seulement
        self.assertEqual((seen["left"], len(seen["cards"])), (500, 20))
        self.assertEqual(someone.ok("POST", "/api/deck?kind=things&group=culture", {"only": sorted(skip)[:500]})["left"], 0)
        self.rate(someone, 3, seen["cards"][0]["id"])                               # une carte notée quitte celles à revoir
        self.assertEqual(someone.ok("POST", path, {"only": sorted(skip)[:500]})["left"], 499)
        self.assertEqual(someone.ok("POST", path, {"only": "Q90"})["left"], 0)      # une liste mal faite ne donne jamais tout
        for bad in (-1, "0", True, 1.5):
            self.error((400, "pile"), someone.call("POST", path, {"scan": bad}))
        self.assertEqual(self.db.ratings.count_documents({}), 1)
        kept = json.dumps([list(self.db[name].find({}, {"_id": 0}).limit(5)) for name in ("accounts", "events", "meta", "limits")], default=str)
        self.assertEqual(set(re.findall(r"Q7\d{6}", kept)) - {seen["cards"][0]["id"]}, set())      # hors la page notée, le serveur n'a rien gardé des cartes passées

    def test_neutral_ratings_are_counted(self):
        from server import topics
        with mock.patch.object(topics, "MIN_NOTES", 5):
            people = [self.person() for _ in range(5)]
            for i, who in enumerate(people[:4]):
                seen = self.rate(who, 0)
                self.assertEqual((seen["n"], seen["need"], seen["open"], seen["dist"], seen["median"]), (i + 1, 4 - i, False, None, None))
            seen = self.rate(people[4], 0)
            self.assertEqual((seen["n"], seen["open"], seen["dist"], seen["median"], seen["split"]), (5, True, [0, 0, 5, 0, 0], 0, False))
            # Deux avis positifs, deux négatifs, puis un neutre
            for who, value in zip(people, (10, 3, -3, -10, 0)):
                seen = self.rate(who, value, "Q641")
            self.assertEqual((seen["n"], seen["median"], seen["split"]), (5, 0, True))
            # La même personne passe de +3 à 0, puis à « Pas d'avis »
            self.assertEqual(self.rate(people[1], 0, "Q641")["n"], 5)
            self.assertEqual(self.db.topics.find_one({"_id": "Q641"})["stats"]["dist"], [1, 1, 2, 0, 1])
            seen = self.rate(people[1], "none", "Q641")
            stats = self.db.topics.find_one({"_id": "Q641"})["stats"]
            self.assertEqual((seen["n"], seen["open"], stats["dist"], stats["none"]), (4, False, [1, 1, 1, 0, 1], 1))
            self.assertEqual(self.db.ratings.count_documents({"topic": "Q641"}), 5)

    def test_nobody_reviews_ratings_anymore(self):
        """« Revoir mes notes » est retiré : les adresses n'existent plus,
        et une carte ne dit jamais le jour d'une note."""
        one = self.person()
        self.rate(one, 10, "Q90")
        self.error((404, "address"), one.call("GET", "/api/review"))
        self.error((404, "address"), one.call("POST", "/api/topics/Q90/keep", {}))
        self.assertTrue(all("given" not in c for c in one.ok("GET", "/api/deck?kind=things")["cards"]))

    def test_cards_of_people_follow_life_and_country(self):
        one, two = self.person(), self.person()
        self.db.topics.update_one({"_id": "Q1835"}, {"$set": {"countries": ["FR", "DZ"]}})              # Zinédine Zidane
        self.db.topics.update_one({"_id": "Q26932598"}, {"$set": {"countries": ["MA", "ES"]}})          # Achraf Hakimi
        self.db.topics.update_one({"_id": "Q1299"}, {"$set": {"countries": ["GB"], "died": 1970}})      # pour l'essai : une page « disparue »
        seen = one.ok("GET", "/api/pile")
        self.assertEqual((seen["life"], seen["country"], seen["from"]), ("", "FR", "profile"))      # sa nationalité, tant qu'elle n'a rien choisi
        self.assertEqual({c["id"]: c["n"] for c in seen["countries"]}, {"FR": 1, "DZ": 1, "MA": 1, "ES": 1, "GB": 1})
        self.db.topics.update_one({"_id": "Q26932598"}, {"$set": {"human": True, "died": None}})
        changed = one.ok("PUT", "/api/pile", {"groups": [], "rules": ["any"], "life": "alive", "country": "MA"})
        self.assertEqual((changed["life"], changed["country"]), ("alive", "MA"))
        deck = one.ok("GET", "/api/deck?kind=people")
        self.assertEqual(([c["id"] for c in deck["cards"]], deck["left"], deck["life"], deck["country"]),
                         (["Q26932598"], 1, "alive", "MA"))
        things = one.ok("GET", "/api/deck?kind=things")                                 # ce tri ne touche que les personnalités
        self.assertEqual((things["left"], things["life"], things["country"]), (68, "", ""))
        one.ok("PUT", "/api/pile", {"groups": [], "rules": ["any"], "life": "dead", "country": ""})
        self.assertEqual([c["id"] for c in one.ok("GET", "/api/deck?kind=people")["cards"]], ["Q1299"])
        one.ok("PUT", "/api/pile", {"groups": [], "rules": ["any"], "life": "dead", "country": "FR"})
        self.assertEqual(one.ok("GET", "/api/deck?kind=people")["left"], 0)
        self.assertEqual(two.ok("GET", "/api/deck?kind=people")["left"], 1)             # son réglage n'est qu'à lui
        for bad in ({"life": "zombie"}, {"country": "XX"}, {"country": {"$ne": ""}}, {"life": ["alive"]}):
            self.error((400, "pile"), one.call("PUT", "/api/pile", dict({"groups": [], "rules": ["any"]}, **bad)))
        one.ok("PUT", "/api/pile", {"groups": [], "roles": [], "order": "suggest", "rules": ["any", "near", "known"], "life": "", "country": ""})
        self.assertEqual(self.db.accounts.count_documents({"pile": {"$exists": True}}), 0)      # le réglage de départ : rien n'est gardé

    def test_the_first_country_is_shown_and_can_be_changed(self):
        """Rien de choisi : le pays de la nationalité déclarée. « Tous les pays » est un choix, et il tient."""
        moroccan, belgian, new = self.person(country="MA"), self.person(country="BE"), Person("10.9.9.1")
        for qid, lands in (("Q1835", ["FR", "DZ"]), ("Q26932598", ["MA", "ES"]), ("Q1299", ["GB"])):
            self.db.topics.update_one({"_id": qid}, {"$set": {"countries": lands}})
        start = {"groups": [], "roles": [], "order": "suggest", "rules": ["known", "near", "any"], "life": "", "country": ""}

        def deck(who, **asked):
            seen = who.ok("POST", "/api/deck?kind=people", asked)
            return [c["id"] for c in seen["cards"]], seen["left"], seen["country"], seen["from"]
        self.assertEqual(deck(moroccan), (["Q26932598"], 1, "MA", "profile"))
        self.assertEqual(deck(belgian)[1:], (35, "", "empty"))                 # personne de ce pays : tous, et l'écran le dit
        new.ok("POST", "/api/account", {"code": "987654"})                    # un compte qui n'a encore rien dit de lui
        self.assertEqual(deck(new)[1:], (35, "", "ask"))
        moroccan.ok("PUT", "/api/pile", dict(start, country="all"))
        self.assertEqual(deck(moroccan)[1:], (35, "", "choice"))
        moroccan.ok("DELETE", "/api/session")
        moroccan.ok("POST", "/api/session", {"code": moroccan.code})
        self.assertEqual(deck(moroccan)[1:], (35, "", "choice"))               # « Tous les pays » survit à la reconnexion
        moroccan.ok("PUT", "/api/pile", dict(start, country="DZ"))
        self.assertEqual(deck(moroccan), (["Q1835"], 1, "DZ", "choice"))         # deux nationalités : dans les deux pays…
        both = deck(moroccan, country="all")
        self.assertEqual((both[0].count("Q1835") <= 1, both[1:]), (True, (35, "", "visit")))      # … et une seule fois dans tous
        self.assertEqual(deck(moroccan)[2], "DZ")                               # élargir le temps d'une visite ne change pas le réglage
        moroccan.ok("PUT", "/api/pile", start)
        self.assertEqual(deck(moroccan)[2:], ("MA", "profile"))                 # « Réinitialiser » : comme au premier jour
        self.assertEqual(moroccan.ok("GET", "/api/me")["account"]["country"], "MA")
        self.error((400, "pile"), moroccan.call("POST", "/api/deck?kind=people", {"country": "XX"}))
        self.error((400, "pile"), moroccan.call("GET", "/api/deck?kind=people&group=inconnu"))
        things = moroccan.ok("GET", "/api/deck?kind=things")
        self.assertEqual((things["left"], things["country"], things["from"]), (68, "", ""))

    def test_the_list_of_a_country_comes_first_in_its_cards_only(self):
        """La liste d'un pays (tools/pile_pays_*.txt) agit sur les cartes de ce pays. Elle ne dit rien de la nationalité de quelqu'un."""
        moroccan, french = self.person(country="MA"), self.person(country="FR")
        people = [t["_id"] for t in self.db.topics.find({"category": "p-sport"}).sort("seed", 1)][:5]
        for qid, found in zip(people, ({"countries": ["MA"]}, {"countries": ["FR"], "home": {"MA": 1}}, {"countries": ["FR", "MA"], "home": {"MA": 0}},
                                       {"countries": ["FR"]}, {"countries": []})):
            self.db.topics.update_one({"_id": qid}, {"$set": found})

        def deck(who):
            return [c["id"] for c in who.ok("GET", "/api/deck?kind=people")["cards"]]
        with mock.patch("server.pile.SPREAD", 1):               # sans tirage au sort : l'ordre exact des rangs
            self.assertEqual(sorted(deck(moroccan)), sorted(people[:3]))
            moroccan.ok("PUT", "/api/pile", {"groups": [], "order": "most", "rules": ["known", "near", "any"], "life": "", "country": ""})
            self.assertEqual(deck(moroccan), [people[2], people[1], people[0]])         # la liste dans son ordre, puis les autres pages du pays
            french.ok("PUT", "/api/pile", {"groups": [], "order": "most", "rules": ["known", "near", "any"], "life": "", "country": ""})
            self.assertEqual(deck(french), people[1:4])                                 # ailleurs, cette liste ne change rien
        seen = moroccan.ok("GET", "/api/pile")
        self.assertEqual({c["id"]: c["n"] for c in seen["countries"]}, {"MA": 3, "FR": 3})      # le nombre annoncé est celui des cartes
        self.assertEqual(moroccan.ok("POST", "/api/pile", dict(seen, kind="people", country="MA"))["n"], 3)
        for qid in people[:4]:
            self.rate(moroccan, 3, qid)
        ranked = moroccan.ok("GET", "/api/rank?kind=people&person_country=MA")
        self.assertEqual({c["id"]: c["n"] for c in ranked["countries"]}, {"MA": 2, "FR": 3})      # un classement s'en tient à la page Wikipédia
        self.assertEqual(moroccan.ok("GET", "/api/topics/" + people[1])["countries"], ["FR"])

    def test_a_page_without_french_keeps_a_name_everyone_can_read(self):
        from server import topics
        one = self.person()
        page = {"title": "زينة الداودية", "desc": "مغنية مغربية", "extract": "مغنية شعبية مغربية", "image": "", "file": "", "url": "https://ar.wikipedia.org/"}
        self.db.topics.update_one({"_id": "Q1835"}, {"$set": {"titles": {"ar": page["title"]}, "pages": {"ar": page}, "name": "Zina Daoudia", "about": "chanteuse de chaâbi"}})
        seen = one.ok("GET", "/api/topics/Q1835?lang=fr")
        self.assertEqual((seen["title"], seen["desc"], seen["page_lang"]), ("Zina Daoudia", "chanteuse de chaâbi", "ar"))
        self.assertEqual(one.ok("GET", "/api/topics/Q1835?lang=en")["title"], "Zina Daoudia")
        row = topics.row_view(self.db.topics.find_one({"_id": "Q1835"}), "en")
        self.assertEqual((row["title"], row["desc"]), ("Zina Daoudia", ""))               # des mots en français : pas dans l'app en anglais

    def test_filters_add_up_and_say_what_is_left(self):
        from server import pile
        someone = self.person()
        people = [t["_id"] for t in self.db.topics.find({"category": "p-sport"}).sort("seed", 1)]
        for qid, found in zip(people[:5], ({"roles": ["commentateur", "footballeur"], "died": None, "human": True, "countries": ["FR", "MA"]},
                                           {"roles": ["commentateur"], "category": "p-media", "died": 1990, "human": True, "countries": ["FR"]},
                                           {"roles": ["journaliste"], "category": "p-media", "died": None, "human": True, "countries": ["FR"]},
                                           {"roles": ["commentateur"], "category": "p-media", "died": None, "human": True, "countries": ["GB"]},
                                           {"roles": ["commentateur"], "category": "p-media", "human": True, "countries": ["FR"]})):      # rien sur son décès
            self.db.topics.update_one({"_id": qid}, {"$set": found})
        want = {"kind": "people", "groups": ["p-media"], "roles": ["commentateur"], "order": "suggest", "rules": ["known", "near", "any"],
                "life": "alive", "country": "FR"}
        seen = someone.ok("POST", "/api/pile", want)
        self.assertEqual((seen["n"], seen["country"], seen["everywhere"]), (1, "FR", 2))
        self.assertEqual(seen["roles"], [{"id": "journaliste", "n": 1}, {"id": "commentateur", "n": 1}])
        self.assertEqual(seen["life"], {"": 3, "alive": 1, "dead": 1})
        self.assertEqual(seen["countries"], [{"id": "FR", "n": 1}, {"id": "GB", "n": 1}, {"id": "MA", "n": 1}])
        self.assertEqual(self.db.accounts.count_documents({"pile": {"$exists": True}}), 0)      # compter n'enregistre rien
        self.assertEqual(someone.ok("POST", "/api/pile", dict(want, skip=[people[0]]))["n"], 0)
        # Ce que le compteur annonce, la pile le donne : c'est la même règle de filtrage
        someone.ok("PUT", "/api/pile", want)
        deck = someone.ok("GET", "/api/deck?kind=people")
        self.assertEqual(([c["id"] for c in deck["cards"]], deck["left"], deck["total"]), ([people[0]], 1, 1))      # une carte sans aucune note
        self.rate(someone, 0, people[0])
        deck = someone.ok("GET", "/api/deck?kind=people")
        self.assertEqual((deck["cards"], deck["left"], deck["total"]), ([], 0, 1))               # sélection épuisée : il y en avait
        someone.ok("PUT", "/api/pile", dict(want, country="BE"))
        self.assertEqual(someone.ok("GET", "/api/deck?kind=people")["total"], 0)                 # sélection vide : il n'y en a jamais eu
        # Les filtres de personnes ne touchent pas les sujets, et les pages écartées ne se comptent pas
        self.assertEqual(someone.ok("GET", "/api/deck?kind=things")["left"], 68)
        things = someone.ok("POST", "/api/pile", dict(want, kind="things"))
        self.assertEqual((things["n"], things["roles_kept"], things["life"], things["countries"]), (68, [], {}, []))
        self.db.topics.update_one({"_id": people[2]}, {"$set": {"closed": "foi"}})
        with mock.patch.object(pile, "NEVER", (people[1],)):
            self.assertEqual(someone.ok("POST", "/api/pile", dict(want, roles=[], life=""))["n"], 1)
        self.error((400, "pile"), someone.call("POST", "/api/pile", dict(want, kind="autre")))

    def test_the_browser_drawer_tells_nothing(self):
        """Le navigateur range les cartes passées dans un tiroir à part pour chaque compte ; son nom ne dit pas lequel."""
        one, two = self.person(), self.person()
        mine, other = (who.ok("GET", "/api/me")["account"]["shelf"] for who in (one, two))
        self.assertRegex(mine, r"^[0-9a-f]{16}$")
        self.assertNotEqual(mine, other)
        self.assertEqual(mine, one.ok("GET", "/api/me")["account"]["shelf"])
        self.assertNotIn(mine, self.db.accounts.find_one({"pseudo": one.pseudo})["_id"])

    def test_divided_opinions_are_told_apart(self):
        from server.topics import shown
        self.assertTrue(shown([4, 0, 1, 0, 4])["split"])       # médiane 0, et pourtant personne n'est neutre
        self.assertTrue(shown([0, 2, 0, 1, 2])["split"])       # 2 sur 5 d'un côté, 3 sur 5 de l'autre
        self.assertFalse(shown([1, 0, 0, 4, 4])["split"])
        self.assertFalse(shown([0, 0, 5, 0, 0])["split"])
        one, two = self.person(), self.person()
        self.rate(one, -10)
        self.assertTrue(self.rate(two, 10)["split"])
        # split : « Avis divisés » prend la place du mot à l'écran (wordOf, dans app.js). half : les deux moitiés sont égales.
        for dist, median, split, half in (([2, 0, 0, 3, 0], 3, True, False),         # le film du manifeste : Positif
                                          ([0, 600, 0, 0, 400], -3, True, False),    # son chanteur : Négatif
                                          ([50, 0, 0, 0, 50], -10, True, True),      # cinquante contre cinquante
                                          ([2, 0, 1, 2, 0], 0, True, False), ([3, 0, 0, 2, 0], -10, True, False),
                                          ([0, 0, 0, 6, 0], 3, False, False)):
            seen = shown(dist)
            self.assertEqual((seen["median"], seen["split"], seen["half"]), (median, split, half), dist)
        self.assertTrue(one.ok("GET", "/api/rank?kind=things&group=places")["rows"][0]["split"])

    def test_median_is_the_majority_judgment(self):
        from server.topics import compare, majority_runs, summary
        self.assertEqual(summary([0, 0, 0, 1, 1])["median"], 3)       # au milieu : la plus basse
        self.assertEqual(summary([0, 1, 1, 1, 0])["median"], 0)
        self.assertEqual(summary([3, 0, 0, 0, 2]), {"n": 5, "dist": [3, 0, 0, 0, 2], "score": -10,
                                                   "avg": -2.0, "median": -10})
        self.assertIsNone(summary([0, 0, 0, 0, 0])["avg"])
        # Les ex æquo, comme dans le manifeste : Lockdown (-10, -10, +3, +3, +3) et une chanson qui reçoit cinq +3
        # ont la même médiane. On retire un +3 à chacune : il reste -10 d'un côté, +3 de l'autre.
        lockdown, other = [2, 0, 0, 3, 0], [0, 0, 0, 5, 0]
        self.assertEqual(list(majority_runs(lockdown)), [(3, 1), (-10, 1), (3, 1), (-10, 1), (3, 1)])
        self.assertEqual(list(majority_runs(other)), [(3, 5)])
        self.assertEqual((compare(other, lockdown), compare(lockdown, other)), (1, -1))
        self.assertEqual(compare([0, 0, 1, 2, 2], [0, 2, 1, 2, 0]), 1)          # la médiane d'abord
        self.assertEqual(compare(lockdown, lockdown), 0)                         # deux séries identiques restent ex æquo
        self.assertEqual(compare([0, 0, 0, 2, 0], [0, 0, 0, 5, 0]), 0)           # l'une épuisée avant d'être séparée
        self.assertEqual(compare([], [0, 0, 0, 1, 0]), 0)

        def slowly(dist):                               # la même chose, une note à la fois
            left, out = list(dist), []
            while sum(left):
                half, total = (sum(left) + 1) // 2, 0
                for i, number in enumerate(left):
                    total += number
                    if total >= half:
                        break
                out.append((-10, -3, 0, 3, 10)[i])
                left[i] -= 1
            return out
        import itertools
        import random
        dice = random.Random(19)
        series = [list(d) for d in itertools.product(range(4), repeat=5)] + \
                 [[dice.randrange(0, 40) for _ in range(5)] for _ in range(300)]
        for dist in series:
            self.assertEqual([v for v, k in majority_runs(dist) for _ in range(k)], slowly(dist), dist)
        for a, b in zip(series, reversed(series)):
            x, y = slowly(a), slowly(b)
            short = min(len(x), len(y))
            want = (x[:short] > y[:short]) - (x[:short] < y[:short])
            self.assertEqual(compare(a, b), want, (a, b))

    def test_a_group_shows_its_result_from_five_ratings(self):
        for _ in range(6):
            self.rate(self.person("F", "FR"), 10)
        for _ in range(2):
            seen = self.rate(self.person("M", "MA"), -10)
        women, men = seen["groups"]["sex"]
        self.assertEqual((women["n"], women["avg"], men), (6, 10.0, {"key": "M", "n": 2}))      # 2 notes : leur nombre, sans résultat
        for _ in range(3):
            seen = self.rate(self.person("M", "MA"), -10)
        women, men = seen["groups"]["sex"]
        self.assertEqual((women["n"], women["avg"], men["n"], men["avg"]), (6, 10.0, 5, -10.0))
        self.assertEqual([c["key"] for c in seen["groups"]["country"]], ["FR", "MA"])

    def test_a_filter_crosses_sex_and_age(self):
        """Le filtre de la page d'un sujet : « femmes de 35-49 ans », à partir de 5 notes."""
        year = datetime.date.today().year
        young, middle, older = str(year - 21), str(year - 30), str(year - 40)
        seen = None
        for sex, birth, number, value in (("F", young, 3, 0), ("M", young, 6, 3), ("F", middle, 2, 0), ("M", middle, 7, 3),
                                          ("F", older, 6, 10), ("M", older, 6, -10)):
            for _ in range(number):
                seen = self.rate(self.person(sex, "FR", birth), value)
        # 3 femmes de 18-24 ans et 2 de 25-34 ans : pas de résultat pour elles. Tous les autres groupes ont le leur.
        self.assertEqual({k for k in seen["cross"] if k.endswith("|")}, {"M|18-24|", "M|25-34|", "F|35-49|", "M|35-49|"})
        self.assertEqual({k for k in seen["cross"] if k.count("FR") and "||" in k}, {"F||FR", "M||FR"})
        women, men = seen["cross"]["F|35-49|"], seen["cross"]["M|35-49|"]
        self.assertEqual((women["n"], women["median"], women["avg"], women["split"]), (6, 10, 10.0, False))
        self.assertEqual((men["n"], men["median"], men["dist"]), (6, -10, [6, 0, 0, 0, 0]))
        self.assertEqual((seen["cross"]["F||FR"]["n"], seen["cross"]["M||FR"]["n"]), (11, 19))
        self.assertEqual([(g["key"], g["n"], g["split"]) for g in seen["groups"]["age"]],
                         [("18-24", 9, False), ("25-34", 9, False), ("35-49", 12, True)])
        # Avec 5 notes dans chaque groupe du croisement complet, tout se croise, l'âge et la nationalité aussi.
        for sex in "FM":
            for _ in range(5):
                seen = self.rate(self.person(sex, "MA", older), 3, "Q101625")
        self.assertEqual(set(seen["cross"]), {"F|35-49|MA", "M|35-49|MA", "F|35-49|", "M|35-49|", "F||MA", "M||MA", "|35-49|MA"})
        self.assertEqual((seen["cross"]["F|35-49|MA"]["n"], seen["cross"]["|35-49|MA"]["n"]), (5, 10))
        # Tant que le résultat général n'est pas montré, rien ne l'est.
        from server import topics
        with mock.patch.object(topics, "MIN_NOTES", 50):
            closed = self.person().ok("GET", "/api/topics/Q101625")
        self.assertEqual((closed["open"], closed["groups"], closed["cross"]), (False, None, None))

    def test_an_account_from_before_keeps_its_third_choice(self):
        """Jusqu'au 19 décembre 2026 l'inscription proposait « Autre » : ces comptes continuent de compter."""
        old = self.person()
        self.db.accounts.update_one({"pseudo": old.pseudo}, {"$set": {"sex": "X"}})
        self.assertEqual(old.ok("GET", "/api/me")["account"]["sex"], "X")
        seen = self.rate(old, 3)
        self.assertEqual((seen["n"], seen["median"]), (1, 3))
        self.assertEqual(seen["groups"]["sex"], [{"key": "X", "n": 1}])
        for _ in range(5):
            seen = self.rate(self.person("F"), 10)
        # 6 notes : la note « X » est seule, donc masquée ; les 5 femmes le sont aussi, sinon une soustraction suffit.
        self.assertEqual([(g["key"], g["n"], g.get("median")) for g in seen["groups"]["sex"]], [("F", 5, 10), ("X", 1, None)])

    def test_trends_count_new_ratings_of_the_period(self):
        people = [self.person() for _ in range(4)]
        for who in people[:3]:
            self.rate(who, 3, "Q90")                 # Paris
        self.rate(people[3], 10, "Q101625")          # Marrakech
        self.rate(people[3], 3, "Q7889")             # Jeu vidéo : une autre catégorie
        watch = people[0]

        def places(sort):
            return watch.ok("GET", "/api/rank?kind=things&group=places&sort=" + sort)["rows"]
        self.assertEqual([(t["id"], t["new"], t["score"]) for t in places("new")],
                         [("Q90", 3, 9), ("Q101625", 1, 10)])
        old = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=12)
        self.db.events.update_many({"topic": "Q90"}, {"$set": {"at": old}})
        self.assertEqual([(t["id"], t["new"]) for t in places("new")], [("Q101625", 1), ("Q90", 0)])
        for sort, first in (("median", "Q101625"), ("low", "Q90"), ("score", "Q101625"), ("n", "Q90"),
                            ("inconnu", "Q101625")):
            self.assertEqual(places(sort)[0]["id"], first, sort)
        self.assertEqual([t["rated"] for t in places("n")], [True, False])
        every = watch.ok("GET", "/api/rank?kind=things&sort=n")
        self.assertEqual([(g["group"], g["total"], [t["id"] for t in g["rows"]]) for g in every["groups"]],
                         [("culture", 1, ["Q7889"]), ("places", 2, ["Q90", "Q101625"])])
        self.assertNotIn("Q90", [t["id"] for t in watch.ok("GET", "/api/deck?kind=things&group=places")["cards"]])

    def test_changing_a_rating_is_not_a_new_one(self):
        someone = self.person()
        self.rate(someone, 3)
        self.rate(someone, 10)
        self.rate(someone, 10)
        trend = someone.ok("GET", "/api/rank?kind=things")["groups"][0]["rows"][0]
        self.assertEqual((trend["new"], trend["score"]), (1, 10))
        # Le journal : une note de plus sur ce sujet, et quand. Ni le compte, ni la note, ni la note changée.
        self.assertEqual([sorted(e) for e in self.db.events.find()], [["_id", "at", "new", "topic"]])
        self.assertEqual(self.db.events.find_one()["new"], 1)

    def test_the_journal_never_says_who(self):
        from server import topics
        one, two = self.person(), self.person()
        self.rate(one, 3)
        self.rate(one, 10, "Q101625")
        self.rate(one, "none", "Q7889")                 # « Pas d'avis » ne s'inscrit pas
        self.rate(two, -3)
        watch = lambda: {r["id"]: r["new"] for r in two.ok(      # noqa: E731
            "GET", "/api/rank?kind=things&group=places&sort=new")["rows"]}
        self.assertEqual(watch(), {"Q90": 2, "Q101625": 1})
        one.ok("DELETE", "/api/me")                     # ses notes partent : le journal en compte autant en moins
        self.assertEqual(watch(), {"Q90": 1})
        self.assertEqual(self.db.events.count_documents({}), 5)
        self.assertEqual({key for e in self.db.events.find() for key in e}, {"_id", "at", "new", "topic"})
        # Le journal d'avant : le compte et l'écart sont retirés, les notes changées effacées. Deux fois de suite.
        when = datetime.datetime.now(datetime.timezone.utc)
        self.db.events.insert_many([{"account": "a1", "topic": "Q90", "at": when, "new": 1, "delta": 3},
                                    {"account": "a1", "topic": "Q90", "at": when, "new": 0, "delta": 7}])
        self.db.events.create_index("account")
        self.db.meta.delete_one({"_id": "journal"})     # comme une base d'avant le changement
        for _ in range(2):
            topics.migrate(self.db)
            self.assertEqual(self.db.events.count_documents({}), 6)
            self.assertEqual({key for e in self.db.events.find() for key in e}, {"_id", "at", "new", "topic"})
            self.assertNotIn("account_1", self.db.events.index_information())
        self.assertEqual(watch(), {"Q90": 2})


class Filters(unittest.TestCase):
    """Le filtre par sexe, âge et nationalité : ce que topics._published accepte de donner. Sans base."""
    def test_every_group_of_five_and_no_smaller_one(self):
        """Sur des tableaux tirés au hasard : chaque groupe et chaque croisement d'au moins 5 notes est donné, avec ses
        notes exactes ; en dessous, un groupe ne donne que son effectif, et un croisement n'est pas donné."""
        import itertools
        import random
        from server import topics
        dice = random.Random(22)
        for _ in range(200):
            atoms = {key: [dice.choice((0, 0, 1, 2, 5)) for _ in topics.VALUES] for key in itertools.product("FM", ("18-24", "25-34", "35-49"), ("FR", "MA"))}
            atoms = {key: dist for key, dist in atoms.items() if sum(dist)}
            groups, cross = topics._published(atoms)
            want = {}
            for key, dist in atoms.items():
                for keep in itertools.product((0, 1), repeat=3):
                    have = want.setdefault("|".join(k if yes else "" for k, yes in zip(key, keep)), [0] * 5)
                    have[:] = [a + b for a, b in zip(have, dist)]
            want.pop("||")
            single = {name: dist for name, dist in want.items() if name.count("|") == 2 and sum(1 for x in name.split("|") if x) == 1}
            self.assertEqual({k: v["dist"] for k, v in cross.items()}, {k: d for k, d in want.items() if k not in single and sum(d) >= topics.MIN_GROUP})
            seen = {"|".join(g["key"] if f == field else "" for f in topics.FIELDS): g for field in topics.FIELDS for g in groups[field]}
            self.assertEqual({k: g["n"] for k, g in seen.items()}, {k: sum(d) for k, d in single.items()})
            self.assertEqual({k: g.get("dist") for k, g in seen.items()}, {k: d if sum(d) >= topics.MIN_GROUP else None for k, d in single.items()})


class Interests(ApiTest):
    """« Mes centres d'intérêt » : les cartes suivent les thèmes choisis, dans l'ordre choisi (server/priorites.py)."""

    def setUp(self):
        super().setUp()
        self.person()                               # la première demande remplit la base
        there = self.db.topics.find_one({"_id": "Q90"})
        rows, self.role = [], {}
        for j, (role, category, section) in enumerate((("footballeur", "p-sport", "sport"), ("acteur", "p-art", "arts"),
                ("film", "movies", "culture"), ("assistant_ia", "science", "science"), ("ville", "travels", "places"),
                ("plat", "food", "life"), ("chanteur", "p-music", "music"))):
            for i in range(40):
                qid = "Q%d" % (80000000 + j * 1000 + i)
                self.role[qid] = role
                rows.append(dict(there, _id=qid, category=category, section=section, roles=[role], seed=j * 40 + i, closed=None,
                                 human=category[1] == "-", died=None, countries=["FR", "MA"][i % 2:][:1] if category[1] == "-" else []))
        self.db.topics.delete_many({})
        self.db.topics.insert_many(rows)

    def choose(self, who, themes, discovery=0, **more):
        return who.ok("PUT", "/api/pile", dict({"groups": [], "roles": [], "order": "suggest", "rules": ["known", "near", "any"], "life": "",
                                                "country": "all", "interest_order": themes, "discovery_pct": discovery}, **more))

    def deck(self, who, kind="both", **asked):
        return who.ok("POST", "/api/deck?kind=" + kind, dict({"draw": 7}, **asked))

    def test_the_first_theme_opens_the_pile_and_each_one_gets_its_share(self):
        from server import pile
        who, themes = self.person(), ["foot", "cinema", "ia"]
        for discovery, places, shares in ((0, [], (5, 3, 2)), (10, [10], (4, 3, 2)), (20, [5, 10], (4, 2, 2)), (30, [4, 7, 10], (4, 2, 1))):
            self.choose(who, themes, discovery)
            cards = self.deck(who)["cards"][:10]
            self.assertEqual([c["theme"] for c in cards if c["reason"] == "priority"][:3], themes)
            self.assertEqual([i + 1 for i, c in enumerate(cards) if c["reason"] == "discovery"], places)
            self.assertEqual(tuple(sum(c["theme"] == t for c in cards) for t in themes), shares)
            for c in cards:             # une découverte ne vient jamais d'un thème choisi
                self.assertEqual(c["reason"] == "discovery", self.role[c["id"]] in ("ville", "plat", "chanteur"))
        self.choose(who, themes, 20)
        self.assertEqual([c["theme"] if c["reason"] == "priority" else "" for c in self.deck(who)["cards"][:10]],
                         ["foot", "cinema", "ia", "foot", "", "foot", "cinema", "foot", "ia", ""])
        first = self.deck(who)["cards"][0]["id"]
        self.choose(who, ["cinema", "foot", "ia"], 20)          # deux thèmes échangés : une autre première carte
        self.assertEqual(self.role[first], "footballeur")
        self.assertIn(self.role[self.deck(who)["cards"][0]["id"]], ("acteur", "film"))
        self.assertEqual({c["kind"] for c in self.deck(who)["cards"] if c["theme"] == "cinema"}, {"people", "things"})
        with mock.patch.object(pile, "NEVER", (self.deck(who)["cards"][0]["id"],)):
            self.assertNotIn(pile.NEVER[0], [c["id"] for c in self.deck(who)["cards"]])

    def test_the_choice_is_kept_in_order_and_an_empty_list_removes_it(self):
        one, two = self.person(), self.person()
        self.assertEqual((one.ok("GET", "/api/pile")["interest_order"], one.ok("GET", "/api/me")["account"]["themed"]), ([], False))
        kept = self.choose(one, ["ia", "foot"], 30, country="")
        self.assertEqual((kept["interest_order"], kept["discovery_pct"], one.ok("GET", "/api/me")["account"]["themed"]), (["ia", "foot"], 30, True))
        self.assertEqual(two.ok("GET", "/api/pile")["interest_order"], [])              # son choix n'est qu'à elle
        kept = one.ok("PUT", "/api/pile", {"groups": [], "roles": [], "order": "suggest", "rules": ["known", "near", "any"], "life": "", "country": ""})
        self.assertEqual((kept["interest_order"], kept["discovery_pct"]), (["ia", "foot"], 30))         # un écran qui n'en parle pas n'y touche pas
        for bad in ({"interest_order": ["foot", "foot"]}, {"interest_order": ["inconnu"]}, {"interest_order": "foot"}, {"interest_order": [["foot"]]},
                    {"interest_order": ["foot", "cinema", "ia", "voyage", "cuisine", "musique"]}, {"discovery_pct": 15}, {"discovery_pct": True},
                    {"discovery_pct": "10"}, {"discovery_pct": 10.0}):
            self.error((400, "pile"), one.call("PUT", "/api/pile", dict({"groups": [], "rules": ["any"], "order": "suggest"}, **bad)))
        self.assertEqual(one.ok("GET", "/api/pile")["interest_order"], ["ia", "foot"])
        self.choose(one, [], 30, country="")
        self.assertEqual(self.db.accounts.count_documents({"pile": {"$exists": True}}), 0)          # le réglage de départ : rien n'est gardé
        self.assertEqual((self.deck(one)["kind"], self.deck(one)["flow"]), ("people", False))       # sans thème, pas de vue « Pour vous »

    def test_the_sequence_goes_on_after_the_last_card_rated_or_skipped(self):
        who = self.person()
        self.choose(who, ["foot", "cinema", "ia"], 30)
        whole = self.deck(who)["cards"]
        self.rate(who, 0, whole[0]["id"])                   # une note 0 est une note ; « Pas d'avis » aussi retire la carte
        self.rate(who, "none", whole[1]["id"])
        after = self.deck(who, skip=[whole[2]["id"]], state=whole[2]["state"])["cards"]
        self.assertEqual([c["id"] for c in after[:17]], [c["id"] for c in whole[3:]])
        self.assertEqual(self.deck(who, skip=[whole[2]["id"]])["cards"][0]["theme"], "foot")        # sans état : on repart du premier thème
        for bad in ("x", {}, [1], dict(whole[2]["state"], pos=-1), dict(whole[2]["state"], pos=True), dict(whole[2]["state"], served=[99, 0, 0]),
                    dict(whole[2]["state"], sub={"foot": {"people": 3}}), dict(whole[2]["state"], prev=["foot"]), dict(whole[2]["state"], last={"x": "people"})):
            self.assertEqual(self.deck(who, state=bad)["cards"][0]["theme"], "foot")                # mal fait : il ne vaut rien, et ne casse rien
        self.assertEqual(self.deck(who, "people", state=whole[2]["state"])["cards"][0]["theme"], "foot")         # d'un autre filtre : pareil
        for bad in (-1, "7", 1.5, True, 2 ** 31):
            self.error((400, "pile"), who.call("POST", "/api/deck?kind=both", {"draw": bad}))
        self.assertNotEqual([c["id"] for c in self.deck(who, draw=1)["cards"] if c["reason"] == "discovery"],
                            [c["id"] for c in self.deck(who, draw=2)["cards"] if c["reason"] == "discovery"])
        kept = json.dumps([list(self.db[name].find({}, {"_id": 0})) for name in ("accounts", "meta", "limits")], default=str)
        self.assertNotIn(whole[2]["id"], kept)              # ni la carte passée, ni l'endroit où elle en est
        self.assertNotIn("served", kept)

    def test_filters_come_first_and_nothing_widens_by_itself(self):
        who = self.person()
        self.choose(who, ["foot", "voyage"])
        self.assertEqual({self.role[c["id"]] for c in self.deck(who, "people")["cards"]}, {"footballeur"})
        self.assertEqual({self.role[c["id"]] for c in self.deck(who, "things")["cards"]}, {"ville"})
        self.choose(who, ["foot", "voyage"], groups=["p-art"])
        seen = self.deck(who, "people")                     # une catégorie choisie passe avant les thèmes, et la réponse le dit
        self.assertEqual((seen["held"], seen["flow"], {c["group"] for c in seen["cards"]}), (True, False, {"p-art"}))
        self.assertEqual((self.deck(who, "things")["held"], self.deck(who)["held"]), (False, False))
        self.choose(who, ["foot", "voyage"], order="most")
        self.assertEqual((self.deck(who, "people")["flow"], self.deck(who)["flow"]), (False, True))        # un autre ordre : les thèmes n'y jouent pas
        seen = self.choose(who, ["foot", "voyage"], country="MA") and self.deck(who)
        self.assertEqual((seen["total"], seen["left"]), (60, 60))               # 20 footballeurs de ce pays, et 40 villes : elles n'ont pas de pays
        self.assertTrue(all(int(c["id"][1:]) % 2 for c in seen["cards"] if c["kind"] == "people"))
        self.assertEqual(self.deck(who, country="all")["left"], 80)             # élargir : seulement quand la personne le demande
        self.db.topics.update_many({"roles": "ville"}, {"$set": {"closed": "foi"}})
        self.assertEqual(self.deck(who)["left"], 20)                            # une page fermée ne sort pas
        self.choose(who, ["foot"], 30, country="BE")
        seen = self.deck(who)                               # plus rien dans les thèmes : la pile s'arrête, sans se remplir de découvertes
        self.assertEqual((seen["cards"], seen["left"], seen["total"], seen["flow"]), ([], 0, 0, True))

    def test_the_suggestions_start_with_the_themes_then_go_on(self):
        who = self.person()
        self.choose(who, ["foot"])
        seen = self.deck(who, "people")                     # les thèmes d'abord
        self.assertEqual((seen["flow"], seen["total"], {self.role[c["id"]] for c in seen["cards"]}), (True, 40, {"footballeur"}))
        seen = self.deck(who, "things")                     # aucun sujet dans ce thème : les suggestions, comme sans thème
        self.assertEqual((seen["flow"], seen["total"], seen["left"], len(seen["cards"]) > 0), (False, 160, 160, True))
        foot = [q for q, role in self.role.items() if role == "footballeur"]
        seen = self.deck(who, "people", skip=foot)          # le thème est épuisé : les autres personnalités prennent la suite
        self.assertEqual((seen["flow"], seen["total"], seen["left"], seen["skipped"]), (False, 120, 80, 40))
        self.assertTrue({self.role[c["id"]] for c in seen["cards"]} <= {"acteur", "chanteur"})
        self.assertNotIn("state", seen["cards"][0])
        self.choose(who, ["foot"], country="BE")            # toujours dans le pays choisi
        seen = self.deck(who, "people")
        self.assertEqual((seen["cards"], seen["left"], seen["total"], seen["flow"]), ([], 0, 0, False))

    def test_what_is_shown_before_saving_is_what_comes(self):
        who = self.person()
        want = {"kind": "both", "groups": [], "roles": [], "order": "suggest", "rules": ["known", "near", "any"], "life": "", "country": "MA",
                "interest_order": ["cinema", "foot"], "discovery_pct": 20}
        seen = who.ok("POST", "/api/pile", want)
        self.assertEqual(self.db.accounts.count_documents({"pile": {"$exists": True}}), 0)
        self.assertEqual((seen["themes"]["foot"], seen["themes"]["cinema"], seen["themes"]["sante"], seen["country"]), (20, 60, 0, "MA"))
        who.ok("PUT", "/api/pile", {k: v for k, v in want.items() if k != "kind"})
        cards = self.deck(who)["cards"]
        self.assertEqual([(c["id"], c["theme"]) for c in seen["cards"]], [(c["id"], c["theme"]) for c in cards[:3]])
        self.assertEqual(len(who.ok("POST", "/api/pile", dict(want, interest_order=[]))["cards"]), 0)
        self.assertNotIn(cards[0]["id"], [c["id"] for c in who.ok("POST", "/api/pile", dict(want, skip=[cards[0]["id"]]))["cards"]])

    def test_hundreds_of_skipped_cards_do_not_restart_the_sequence(self):
        who = self.person()
        there = self.db.topics.find_one({"_id": "Q80000000"})
        more = ["Q%d" % (81000000 + i) for i in range(900)]
        self.db.topics.insert_many([dict(there, _id=q, seed=5000 + i, roles=["footballeur" if i % 2 else "acteur"]) for i, q in enumerate(more)])
        self.choose(who, ["foot", "cinema"])
        whole = [self.deck(who)["cards"]]
        whole = whole[0] + self.deck(who, only=[q for q in self.deck(who, scan=0)["ids"] if q not in {c["id"] for c in whole[0]}],
                                     state=whole[0][-1]["state"])["cards"]
        skip, state, given = set(more[:700]), None, []
        for _ in range(3):                  # ce que fait le navigateur (deckScan, web/app/app.js)
            lot = self.deck(who, skip=sorted(skip)[:500], scan=0, state=state)
            fresh = [q for q in lot["ids"] if q not in skip]
            cards = self.deck(who, only=fresh[:500], state=state)["cards"][:7]
            given += [c["theme"] for c in cards]
            skip |= {c["id"] for c in cards}
            state = cards[-1]["state"]
        self.assertEqual(given, [c["theme"] for c in whole[:21]])
        seen = self.deck(who, only=sorted(skip)[:500], review=True)             # « Revoir les cartes passées » : toutes, sans suivre les thèmes
        self.assertEqual((seen["left"], seen["flow"]), (500, False))

    def linked(self, links):
        """Un tout petit clickstream.json, avec les pages de cet essai."""
        from server import clickstream
        return mock.patch.object(clickstream, "GRAPH", links)

    def test_a_page_close_to_the_last_ones_rated(self):
        from server import clickstream
        one, two, three, film = "Q80000005", "Q80000033", "Q80000036", "Q80002007"      # deux footballeurs (Maroc), un troisième (France), un film
        near = lambda deck: [(i, c["id"]) for i, c in enumerate(deck["cards"]) if c.get("related")]
        with self.linked({one: [[two, 900], [three, 400], [film, 1000]]}):
            seen = []
            for value in (10, 0, -10):                                                  # la note elle-même ne change rien
                who = self.person()
                self.choose(who, ["foot"])
                usual = self.deck(who)
                self.assertEqual((near(usual), usual["again"]), ([], 1))
                self.rate(who, value, one)
                cards = self.deck(who)
                self.assertEqual((near(cards), cards["again"]), ([(0, two), (clickstream.STEP, three)], clickstream.STEP))      # le film : pas dans le thème
                self.assertEqual({c.get("related") for c in cards["cards"]}, {"linked", None})
                seen.append([c["id"] for c in cards["cards"]])
            self.assertEqual(seen[0], seen[1])
            self.assertEqual(seen[0], seen[2])
            self.assertEqual(near(self.deck(who, skip=[two])), [(0, three)])            # passée : elle ne revient pas
            self.assertEqual(near(self.deck(who, country="FR")), [(0, three)])          # le pays passe avant
            first = self.deck(who)["cards"][0]                                          # la suite : pas une autre page proche avant trois cartes
            self.assertEqual(near(self.deck(who, skip=[first["id"]], state=first["state"])), [(clickstream.STEP - 1, three)])
            self.choose(who, ["cinema", "foot"])                                        # le thème garde son tour
            cards = self.deck(who)["cards"]
            self.assertEqual((cards[0]["id"], cards[0]["theme"], cards[0]["related"]), (film, "cinema", "linked"))
            for order in ("most", "mix"):
                self.choose(who, [], order=order)
                self.assertEqual((near(self.deck(who, "people")), self.deck(who, "people")["again"]), ([], 0))
            self.choose(who, ["foot"])
            self.db.topics.update_one({"_id": two}, {"$set": {"closed": "foi"}})
            self.assertEqual(near(self.deck(who)), [(0, three)])
            self.db.topics.update_one({"_id": one}, {"$set": {"closed": "foi"}})        # la page notée est fermée depuis : elle n'amène plus rien
            self.assertEqual(near(self.deck(who)), [])
            self.db.topics.update_many({}, {"$set": {"closed": None}})
            who.ok("DELETE", "/api/topics/%s/rating" % one)
            self.assertEqual([c["id"] for c in self.deck(who)["cards"]], [c["id"] for c in usual["cards"]])       # note retirée : l'ordre d'avant
            self.rate(who, "none", one)                                                 # « Pas d'avis » n'amène rien
            self.assertEqual((near(self.deck(who)), self.deck(who)["again"]), ([], 1))

    def test_close_pages_without_themes(self):
        ids = lambda deck: [(i, c["id"], c["related"]) for i, c in enumerate(deck["cards"]) if c.get("related")]
        one, two, three = "Q80000005", "Q80000033", "Q80000036"
        with self.linked({one: [[two, 900], [three, 400]], "Q80002001": [["Q80002007", 500]]}):
            who = self.person()
            self.choose(who, [])
            usual = self.deck(who, "people")
            self.assertEqual((ids(usual), usual["again"]), ([], 1))                     # aucune note, aucun filtre : rien ne bouge
            self.choose(who, [], groups=["p-sport"])                                    # un filtre, et pas encore de note : ce que les lecteurs ouvrent le plus
            self.assertEqual(ids(self.deck(who, "people")), [(0, two, "central"), (4, three, "central")])
            self.rate(who, -10, one)
            self.choose(who, [])
            after = self.deck(who, "people")
            self.assertEqual(ids(after), [(0, two, "linked"), (4, three, "linked")])
            self.assertEqual(len({c["id"] for c in after["cards"]}), len(after["cards"]))
            self.assertEqual((after["left"], after["total"]), (usual["left"] - 1, usual["total"]))       # aucune page ajoutée, aucune perdue
            self.assertNotIn("related", json.dumps(self.deck(who, "people", only=[two], review=True)))

    def test_the_answer_after_ten_cards_only_adds_to_a_total(self):
        one, two = self.person(), self.person()
        self.assertIs(one.ok("GET", "/api/me")["account"]["fit"], False)
        for bad in ({"answer": "bof", "passed": 1}, {"answer": "yes"}, {"answer": "yes", "passed": 11}, {"answer": "yes", "passed": True}):
            self.error((400, "request"), one.call("POST", "/api/pile/fit", bad))
        self.assertIs(one.ok("POST", "/api/pile/fit", {"answer": "partly", "passed": 4})["account"]["fit"], True)
        one.ok("POST", "/api/pile/fit", {"answer": "no", "passed": 9})                 # une seule fois par compte
        two.ok("POST", "/api/pile/fit", {"answer": None})                              # la question est passée : rien n'est compté
        two.ok("POST", "/api/pile/fit", {"answer": "yes", "passed": 0})
        self.assertEqual(list(self.db.fits.find()), [{"_id": "partly", "n": 1, "passed": 4}])

    def rate(self, who, value, qid):
        return who.ok("PUT", "/api/topics/%s/rating" % qid, {"value": value})


class ForYou(ApiTest):
    """« Pour vous » : le fil de presse d'une personne (server/pour_vous.py)."""

    def setUp(self):
        super().setUp()
        self.ana, self.bob = self.person(), self.person(country="MA", sex="M")
        there = self.db.topics.find_one({"_id": "Q90"})
        self.db.topics.insert_many([dict(there, _id="Q9000%d" % i, roles=roles, section=section, category=category, closed=None) for i, (roles, section, category) in
                                    enumerate(((["travail"], "economy", "economy"), (["assistant_ia"], "science", "science"), (["film"], "culture", "movies"),
                                               (["parti"], "politics", "politics"), (["footballeur"], "sports", "p-sport")))])
        self.count = 0

    def article(self, word="", topic=None, source="a", hours=1.0, title=None, section="society", **more):
        """Un article partagé il y a `hours` heures. word : la rubrique dans l'adresse du journal."""
        from server.db import now
        self.count += 1
        i = "%024x" % self.count
        self.db.links.insert_one(dict({"_id": i, "key": i, "url": "https://www.%s.fr/%sarticle-%d-mots-au-hasard.html" % (source, word and word + "/", self.count),
                                       "title": title or "Titre %d" % self.count, "typed": False, "image": "", "silent": False, "source": source + ".fr", "topic": topic, "section": section,
                                       "account": "personne", "at": now() - datetime.timedelta(hours=hours), "up": 0, "down": 0, "score": 0, "comments": 0, "hidden": False}, **more))
        return i

    def mine(self, who=None, **asked):
        return (who or self.bob).ok("GET", "/api/links?sort=mine" + "".join("&%s=%s" % pair for pair in asked.items()))

    def ids(self, who=None, **asked):
        return [x["id"] for x in self.mine(who, **asked)["items"]]

    def set(self, who=None, **asked):
        return (who or self.bob).ok("PUT", "/api/papers", asked)

    def push(self, item, value, who=None):
        (who or self.bob).ok("PUT", "/api/push", {"kind": "link", "id": item, "value": value})

    def test_the_first_visit_shows_the_latest_articles_and_not_an_empty_screen(self):
        old, new, late = self.article(hours=5), self.article(hours=1), self.article(hours=24 * 9)
        seen = self.mine()
        self.assertEqual([x["id"] for x in seen["items"]], [new, old])
        self.assertEqual({x["pick"]["why"] + "/" + x["pick"]["how"] for x in seen["items"]}, {"start/latest"})
        self.assertEqual((seen["themes"], seen["discovery"], seen["signals"], seen["pile"], seen["older"]), ([], 0, [], {"themes": [], "discovery": 0}, True))
        self.assertEqual(self.ids(far=1), [new, old, late])                       # remonter plus loin que sept jours
        for who in [self.ana] + [self.person() for _ in range(4)]:
            self.push(old, 1, who)
        self.assertEqual(self.ids(), [old, new])                                  # le classement public d'abord
        for who in [self.ana] + [self.person() for _ in range(4)]:
            self.push(new, -1, who)
        self.assertEqual(self.ids(), [old])                                       # écarté par les participants, comme à la Une

    def test_no_more_than_two_articles_of_a_paper_among_the_first_five(self):
        for i in range(8):
            self.article(source="a", hours=i / 10)
        for i in range(4):
            self.article(source="b%d" % i, hours=2 + i)
        self.assertEqual([x["source"] for x in self.mine()["items"][:5]], ["a.fr", "a.fr", "b0.fr", "b1.fr", "b2.fr"])

    def test_the_themes_of_an_article_come_from_its_page_or_from_the_paper(self):
        from server import priorites, roles, themes, topics

        def said(url, section="society", page=None, read=None):
            found = themes.of(dict({"url": url, "section": section}, **({"read": {"themes": read}} if read is not None else {})), page)
            return [t for t, _ in found], "/".join(dict.fromkeys(how for _, how in found))
        self.assertEqual(said("https://www.a.fr/sport/football/un-titre-de-quatre-mots-12.html"), (["foot"], "press"))
        self.assertEqual(said("https://sante.a.fr/un-titre-de-quatre-mots-12.html"), (["sante"], "press"))
        self.assertEqual(said("https://www.a.fr/tech-medias/un-titre-12.html"), (["tech", "medias"], "press"))
        self.assertEqual(said("https://www.a.fr/espace-abonnes/un-titre-12.html"), ([], ""))
        self.assertEqual(said("https://www.a.fr/culture/cinema/series/musique/un-titre-12"), (["cinema", "series"], "press"))         # deux au plus
        self.assertEqual(said("https://www.a.fr/sport/le-football-en-crise-12.html"), ([], ""))                # le titre n'est pas une rubrique
        self.assertEqual(said("https://www.a.fr/un-titre-12.html", "health"), (["sante"], "section"))
        self.assertEqual(said("https://www.a.fr/un-titre-12.html", "politics"), (["politique"], "section"))
        self.assertEqual(said("https://www.a.fr/international/un-titre-12.html", "politics"), ([], ""))
        self.assertEqual(said("https://www.a.fr/un-titre-12.html", "sports"), ([], ""))
        self.assertEqual(said("https://www.a.fr/economie/un-titre-12.html", page={"_id": "Q1", "roles": ["film"]}), (["cinema"], "topic"))
        # l'IA complète ce que disent la page reliée et le journal ; elle ne passe devant que la catégorie
        self.assertEqual(said("https://www.a.fr/un-titre-12.html", read=["ia", "economie"]), (["ia", "economie"], "ai"))
        self.assertEqual(said("https://www.a.fr/economie/un-titre-12.html", read=["ia", "tech"]), (["economie", "ia"], "press/ai"))
        self.assertEqual(said("https://www.a.fr/economie/un-titre-12.html", read=["economie"]), (["economie"], "press"))
        self.assertEqual(said("https://www.a.fr/tech-medias/un-titre-12.html", read=["societe"]), (["tech", "societe"], "press/ai"))
        self.assertEqual(said("https://www.a.fr/un-titre-12.html", page={"_id": "Q1", "roles": ["film"]}, read=["politique"]), (["cinema", "politique"], "topic/ai"))
        self.assertEqual(said("https://www.a.fr/un-titre-12.html", "health", read=["nature"]), (["nature"], "ai"))
        self.assertEqual(said("https://www.a.fr/un-titre-12.html", "health", read=[]), (["sante"], "section"))
        self.assertEqual(said("https://www.a.fr/un-titre-12.html", read=["inconnu"]), ([], ""))
        self.assertEqual(set(themes._RUBRICS), set(priorites.THEMES))
        self.assertEqual([t for t, _ in roles.FOR_AI_THEMES], list(priorites.THEMES))
        self.assertLessEqual(set(themes._BY_SECTION), set(topics.SECTIONS))

    def test_the_ai_reads_the_titles_and_never_who_shared_them(self):
        """Après un partage, les derniers titres partent chez l'IA, avec la rubrique de leur adresse ; jamais un titre écrit par une personne, ni qui l'a partagé."""
        from server import ia, themes
        sent, answer = [], {}

        def fake(body, key, timeout=None):
            sent.append(body)
            rows = json.loads(body["messages"][1]["content"])
            return {"choices": [{"message": {"content": json.dumps({"articles": [{"n": r["n"], "themes": answer.get(r["titre"], [])} for r in rows if r["titre"] != "Oublié"]})}}]}
        plain = self.article(title="Un film primé", hours=1)
        typed = self.article(title="Un titre écrit à la main", hours=2, typed=True)
        gone, old = self.article(title="Un article retiré", hours=3, hidden=True), self.article(title="Un article ancien", hours=24 * 8)
        both, lost = self.article("economie", title="Une usine de puces", hours=4), self.article(title="Oublié", hours=5)
        answer.update({"Un film primé": ["cinema", "cinema", "inconnu", "arts", "livres"], "Une usine de puces": ["ia"]})
        self.assertEqual(self.bob.ok("POST", "/api/links/themes"), {"more": False})       # sans IA, rien ne part et rien ne change
        self.assertEqual(self.db.links.count_documents({"read": {"$exists": True}}), 0)
        read = lambda i: (self.db.links.find_one({"_id": i}).get("read") or {}).get("themes")      # noqa: E731
        with mock.patch.dict(os.environ, {"OPIDIA_AI_KEY": "clef-de-test"}), mock.patch.object(ia, "titles", lambda texts: None):
            with mock.patch.object(ia, "_send", side_effect=OSError("panne")):
                self.bob.ok("POST", "/api/links/themes")
            self.assertEqual(self.db.links.count_documents({"read": {"$exists": True}}), 0)          # une panne ne retient rien : on relira
            with mock.patch.object(ia, "_send", fake):
                self.mine()
                self.assertEqual(sent, [])                                                 # ouvrir la liste n'appelle jamais l'IA
                self.bob.ok("POST", "/api/links/themes")
                self.assertEqual([read(i) for i in (plain, typed, gone, old, both, lost)], [["cinema", "arts"], None, None, None, ["ia"], []])
                rows = json.loads(sent[0]["messages"][1]["content"])
                self.assertEqual([(r["titre"], r["rubrique"]) for r in rows], [("Un film primé", ""), ("Une usine de puces", "economie"), ("Oublié", "")])
                self.assertEqual({k for r in rows for k in r}, {"n", "titre", "rubrique"})
                self.assertNotIn(self.bob.pseudo, json.dumps(sent, ensure_ascii=False))
                self.bob.ok("POST", "/api/links/themes")
                self.assertEqual(len(sent), 1)                                             # chaque titre n'est lu qu'une fois
                for i in range(themes.LOT + 3):
                    self.article(title="Encore %d" % i, hours=i / 100)
                self.bob.ok("POST", "/api/links/themes")
                self.assertEqual(len(json.loads(sent[1]["messages"][1]["content"])), themes.LOT)
                for _ in range(8):
                    self.article(title="Un de plus")
                    self.bob.ok("POST", "/api/links/themes")
                self.assertLessEqual(len(sent), themes.PER_MINUTE * 2)                     # au plus PER_MINUTE demandes par minute (deux si l'essai change de minute)
        self.set(themes=["cinema"], discovery=0)
        seen = self.mine()["items"]
        self.assertEqual([(x["id"], x["pick"]["how"]) for x in seen], [(plain, "ai")])

    def test_a_title_is_read_in_the_language_of_the_reader(self):
        """Après un partage, l'IA traduit les titres. Elle ne reçoit qu'eux ; le titre du journal reste celui qu'on partage, qu'on cherche et qu'on peut revoir."""
        from server import ia, press, titres
        sent, said = [], {}

        def fake(body, key, timeout=None):
            rows = json.loads(body["messages"][1]["content"])
            if "rubrique" in rows[0]:
                raise OSError("les thèmes, ici, ne répondent pas")
            sent.append(rows)
            return {"choices": [{"message": {"content": json.dumps({"titres": [dict({"n": r["n"], "langue": "en", "fr": "", "en": ""}, **said.get(r["titre"], {})) for r in rows]})}}]}
        far = self.article(title="Ceasefire holds, 60 feared dead | CNN", hours=1)
        near = self.article(title="La trêve tient", hours=2)
        wrong = self.article(title="US deficit reaches 1,234 billion", hours=3)
        member = self.article(title="A title a member typed", hours=4, typed=True)
        founder = self.article(title="A title the founder copied", hours=5, typed=True, founder=True, account=None)
        self.article(title="A withdrawn article", hidden=True), self.article(title="An old article", hours=24 * 8)
        said.update({"Ceasefire holds, 60 feared dead | CNN": {"fr": " Le cessez-le-feu tient,  60 morts redoutés "}, "La trêve tient": {"langue": "fr", "fr": "La trêve tient bon", "en": "The truce holds"},
                     "US deficit reaches 1,234 billion": {"fr": "Le déficit atteint 1 243 milliards"}, "A title the founder copied": {"fr": "Un titre recopié"}})

        def titles(lang):
            return {x["id"]: (x["title"], x["original"]) for x in self.bob.ok("GET", "/api/links?sort=recent&lang=" + lang)["items"]}
        with mock.patch.dict(os.environ, {"OPIDIA_AI_KEY": "clef-de-test"}):
            with mock.patch.object(ia, "_send", side_effect=OSError("panne")):
                self.assertEqual(self.bob.ok("POST", "/api/links/themes"), {"more": False})
            self.assertEqual(self.db.links.count_documents({"titles": {"$exists": True}}), 0)         # une panne ne retient rien : on redemandera
            with mock.patch.object(ia, "_send", fake):
                titles("fr"), self.mine()
                self.assertEqual(sent, [])                                                 # ouvrir une liste n'appelle jamais l'IA
                self.bob.ok("POST", "/api/links/themes")
                self.assertEqual([r["titre"] for r in sent[0]], [self.db.links.find_one({"_id": i})["title"] for i in (far, near, wrong, founder)])
                self.assertEqual({k for r in sent[0] for k in r}, {"n", "titre"})
                self.bob.ok("POST", "/api/links/themes")
                self.assertEqual(len(sent), 1)                                             # chaque titre n'est traduit qu'une fois
                fr, en = titles("fr"), titles("en")
                self.assertEqual(fr[far], ("Le cessez-le-feu tient, 60 morts redoutés", "Ceasefire holds, 60 feared dead | CNN"))
                self.assertEqual((en[far], en[near]), (("Ceasefire holds, 60 feared dead | CNN", ""), ("The truce holds", "La trêve tient")))
                self.assertEqual((fr[near], fr[wrong], fr[member], fr[founder]), (("La trêve tient", ""), ("US deficit reaches 1,234 billion", ""), ("A title a member typed", ""), ("Un titre recopié", "A title the founder copied")))
                self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/search?q=morts+redout%C3%A9s&in=links")["links"]], [far])
                for i in range(titres.LOT + 1):
                    self.article(title="One more %d" % i, hours=i / 100)
                self.assertEqual([self.bob.ok("POST", "/api/links/themes")["more"] for _ in range(2)], [True, False])
        self.db.links.update_one({"_id": founder}, {"$set": {"silent": True, "looks": 0}})          # le journal finit par donner son titre : la traduction de l'ancien s'en va
        with mock.patch.object(press, "look", lambda url: {"title": "The real title", "image": "", "silent": True}):
            self.assertEqual({k: v for k, v in self.bob.ok("POST", "/api/links/%s/photo" % founder).items() if k in ("title", "original")}, {"title": "The real title", "original": ""})

    def test_a_translation_that_changes_a_number_is_thrown_away(self):
        from server import titres
        for title, said, kept in (("Around 60 dead", "Environ 60 morts", True), ("Around 60 dead", "Une soixantaine de morts", False), ("Truce extended by six months", "La trêve prolongée de 6 mois", True),
                                  ("46.8m viewers", "46,8 millions de téléspectateurs", True), ("46.8m viewers", "468 millions de téléspectateurs", False), ("2,700 families", "2 700 familles", True),
                                  ("٢٧٠٠ أسرة", "2 700 familles", True), ("In 2026 12 dead", "12 morts en 2026", True), ("A plain title", "Un titre https://exemple.fr", False), ("A plain title", "Un <b>titre</b>", False),
                                  ("Tech Life", "Tech life", False), ("A plain title", "x" * 200, False), ("A plain title", None, False), ("A plain title", " ", False)):
            self.assertEqual(bool(titres.check(title, said)), kept, (title, said))
        self.assertEqual(titres.check("Did “2,700” leave?", "« 2 700 » sont partis ?"), "«\u00a02\u00a0700\u00a0» sont partis\u00a0?")

    def test_the_language_follows_the_account(self):
        self.assertIsNone(self.bob.ok("GET", "/api/me")["account"]["lang"])
        self.assertEqual(self.bob.ok("PUT", "/api/me/lang", {"lang": "en"}), {"lang": "en"})
        self.assertEqual(self.bob.ok("GET", "/api/me")["account"]["lang"], "en")
        for bad in ("de", "", None, 3, ["fr"]):
            self.error((400, "lang"), self.bob.call("PUT", "/api/me/lang", {"lang": bad}))
        self.assertNotIn("lang", self.ana.ok("GET", "/api/people/" + self.bob.pseudo))

    def test_a_short_summary_also_tells_the_themes(self):
        """« En bref » lit le texte : ses thèmes remplacent ceux du titre, et l'inverse n'arrive pas. Un titre seul ou un refus du journal n'effacent rien."""
        from server import ia, press
        link, said = self.article(title="Le grand retour", read={"themes": ["musique"], "by": "title", "v": 1}), {"themes": ["foot", "economie"], "resume": "Un club revient."}
        fake = lambda *a, **k: {"choices": [{"message": {"content": json.dumps(said)}}]}      # noqa: E731
        with mock.patch.dict(os.environ, {"OPIDIA_AI_KEY": "clef-de-test"}), mock.patch.object(ia, "_send", fake), mock.patch.object(press, "article", lambda url: "Un texte. " * 80):
            got = self.bob.ok("POST", "/api/links/%s/brief" % link)
            self.assertEqual((got["text"], got["themes"]), ("Un club revient.", ["foot", "economie"]))
            self.assertEqual(self.db.links.find_one({"_id": link})["read"], {"themes": ["foot", "economie"], "by": "text", "v": 1})
            other = self.article(title="Sans thème", read={"themes": ["arts"], "by": "title", "v": 1})
            said["themes"] = []
            self.assertEqual(self.bob.ok("POST", "/api/links/%s/brief" % other)["themes"], [])
            self.assertEqual(self.db.links.find_one({"_id": other})["read"]["themes"], ["arts"])
            shut = self.article(title="Réservé aux abonnés")
            with mock.patch.object(press, "article", lambda url: ""):
                self.assertEqual((lambda d: (d["text"], d["themes"]))(self.bob.ok("POST", "/api/links/%s/brief" % shut)), ("", []))
            self.assertNotIn("read", self.db.links.find_one({"_id": shut}))
        self.push(link, 1)
        self.assertEqual([g["group"] for g in self.bob.ok("GET", "/api/links/hot")["groups"]], ["th-foot"])
        self.set(themes=["economie"], discovery=0)
        self.assertEqual(self.ids(), [link])

    def test_hot_spots_go_by_theme_and_by_category_when_there_is_none(self):
        world = self.article("international", section="politics")
        for item in (self.article("football", section="sports"), self.article(section="politics"), world, self.article(section="society"), self.article(section="sports"),
                     self.article(topic="Q90001", section="science")):
            self.push(item, 1)
        groups = {g["group"]: g["total"] for g in self.bob.ok("GET", "/api/links/hot")["groups"]}
        self.assertEqual(groups, {"th-foot": 1, "th-politique": 2, "th-societe": 1, "sports": 1, "th-ia": 1})       # un même nom ne fait qu'un bloc

    def test_discoveries_have_their_places_and_none_at_zero(self):
        for i in range(24):
            self.article(("economie", "football", "cinema")[i % 3], source="a%d" % (i % 6), hours=i)
        for pct, places in ((0, []), (10, [10]), (20, [5, 10]), (30, [4, 7, 10])):
            self.set(themes=["economie", "foot"], discovery=pct)
            seen = self.mine()["items"][:10]
            self.assertEqual([i + 1 for i, x in enumerate(seen) if x["pick"]["why"] == "discovery"], places)
            for x in seen:
                self.assertEqual(x["pick"]["why"] == "discovery", "/cinema/" in x["url"])
            self.assertEqual([x["pick"]["theme"] for x in seen[:2]], ["economie", "foot"])
        self.set(themes=["foot", "economie"], discovery=0)
        self.assertEqual({k: v for k, v in self.mine()["items"][0]["pick"].items() if v}, {"why": "theme", "theme": "foot", "how": "press"})
        self.assertEqual(len(self.ids()), 16)                                     # huit de chaque, et la liste s'arrête : rien d'un autre thème
        self.set(themes=["cuisine"], discovery=30)
        self.assertEqual(self.mine()["zero"], ["cuisine"])
        self.assertEqual(self.ids(), [])                                          # un thème sans article : les découvertes ne remplissent pas la liste

    def test_an_article_without_a_known_theme_is_neither_a_theme_nor_a_discovery(self):
        plain, eco = self.article(), self.article("economie", hours=3)
        self.assertEqual(set(self.ids()), {plain, eco})
        self.set(themes=["economie"], discovery=30)
        self.assertEqual(self.ids(), [eco])

    def test_filters_hold_for_discoveries_too(self):
        one, two = self.article("economie", source="a"), self.article("cinema", source="b0", section="culture")
        for i in range(12):
            self.article("economie", source="a", hours=2 + i)
        self.set(themes=["economie"], discovery=30, papers=["a.fr"])
        self.assertNotIn(two, self.ids())
        self.set(papers=[], sections=["culture"], themes=[])
        self.assertEqual(self.ids(), [two])
        self.assertEqual(self.mine()["items"][0]["pick"]["how"], "chosen")
        self.assertEqual(self.ids(section="society"), [])
        self.assertTrue(one)

    def test_the_setting_is_kept_apart_from_the_cards_and_zero_is_a_choice(self):
        self.bob.ok("PUT", "/api/pile", {"groups": [], "roles": [], "order": "suggest", "rules": ["known", "near", "any"], "life": "", "country": "all",
                                         "interest_order": ["ia", "foot"], "discovery_pct": 0})
        self.assertEqual(self.mine()["pile"], {"themes": ["ia", "foot"], "discovery": 0})
        kept = self.set(themes=["ia", "foot"], discovery=0)
        self.assertEqual((kept["themes"], kept["discovery"], kept["signals"]), (["ia", "foot"], 0, []))
        self.set(sections=["culture"])
        self.assertEqual(self.bob.ok("GET", "/api/papers")["discovery"], 0)                  # un autre réglage n'y touche pas
        self.set(themes=["cinema"])
        self.assertEqual((self.bob.ok("GET", "/api/pile")["interest_order"], self.bob.ok("GET", "/api/papers")["themes"]), (["ia", "foot"], ["cinema"]))
        self.set(themes=[])
        self.assertEqual(self.set(themes=["cinema"])["discovery"], 20)                       # premier choix : deux découvertes sur dix
        self.assertEqual((self.set(discovery=0)["discovery"], self.bob.ok("GET", "/api/papers")["discovery"]), (0, 0))
        for bad in ({"themes": ["foot", "foot"]}, {"themes": ["inconnu"]}, {"themes": "foot"}, {"themes": [["foot"]]}, {"discovery": 15}, {"discovery": True},
                    {"discovery": "10"}, {"signals": "oui"}, {"signals": 1}, {"signals": ["opened"]}, {"less": "a.fr"}, {"less": ["inconnu.example"]}, {"themes": ["foot", "cinema", "ia", "voyage", "cuisine", "musique"]}):
            self.error((400, "themes"), self.bob.call("PUT", "/api/papers", bad))
        self.assertFalse({"themes", "news_themes", "discovery", "signals", "news_signals"} & set(self.ana.ok("GET", "/api/people/" + self.bob.pseudo)))
        self.assertEqual(self.ana.ok("GET", "/api/papers")["themes"], [])
        self.set(themes=[], sections=[], signals=False)
        self.assertEqual(self.db.accounts.count_documents({"$or": [{k: {"$exists": True}} for k in ("news_themes", "news_discovery", "news_signals", "news_less")]}), 0)

    def test_a_rating_moves_its_topic_forward_whatever_it_says(self):
        first, about = self.article("economie", hours=1), self.article(topic="Q90000", hours=9)
        self.set(themes=["economie"], discovery=0)
        lists = {}
        for value in (10, 3, -3, -10, 0, "none"):
            self.bob.ok("PUT", "/api/topics/Q90000/rating", {"value": value})
            self.set(signals=False)
            self.assertEqual(self.ids(), [first, about])                                     # éteint : la note ne compte pas
            self.set(signals=True)
            lists[value] = [(x["id"], x["pick"]["rated"]) for x in self.mine()["items"]]
        ahead, plain = [(about, True), (first, False)], [(first, False), (about, False)]
        self.assertEqual(lists, {10: ahead, 3: ahead, -3: ahead, -10: ahead, 0: plain, "none": plain})
        seen = json.dumps(self.mine())
        self.assertNotIn('"value"', seen)

    def test_arrows_set_an_article_aside_without_punishing_its_paper(self):
        backed, same, other, low = (self.article(topic="Q90000", hours=1, source="a"), self.article(topic="Q90000", hours=8, source="b0"),
                                    self.article("economie", hours=2, source="b1"), self.article("economie", hours=3, source="b2"))
        near = self.article("economie", hours=4, source="b2")
        self.set(themes=["economie"], discovery=0, signals=True)
        self.push(backed, 1)
        self.push(low, -1)
        self.assertEqual(self.ids(), [same, other, near])
        self.assertEqual([x["pick"]["backed"] for x in self.mine()["items"]], [True, False, False])
        self.assertIn(low, [x["id"] for x in self.bob.ok("GET", "/api/links?sort=recent")["items"]])      # il reste dans les autres fils
        self.push(low, 0)
        self.push(backed, -1)                                                                 # un changement d'avis remplace le premier
        self.assertEqual(self.ids(), [other, low, near, same])
        self.set(signals=False)
        self.assertEqual(self.ids(), [backed, other, low, near, same])
        self.set(signals=True)
        self.db.pushes.update_many({}, {"$set": {"at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=8)}})
        self.assertEqual(self.ids(), [backed, other, low, near, same])                        # plus de sept jours : la réaction ne compte plus ici

    def test_after_an_up_the_event_is_done_after_a_down_another_paper_takes_the_place(self):
        title = "La semaine de quatre jours testée dans une grande usine du Nord"
        one, two = self.article(title=title, source="a", hours=2), self.article(title=title, source="b0", hours=1)
        self.assertEqual(self.ids(), [two])
        self.assertEqual(self.mine()["items"][0]["also"], [{"id": one, "source": "a.fr", "paper": ""}])
        self.set(signals=["arrows"])
        self.push(two, -1)
        self.assertEqual([(x["id"], x["also"]) for x in self.mine()["items"]], [(one, [])])
        self.push(one, 1)
        self.assertEqual(self.ids(), [])

    def aged(self, item, days):
        self.db.pushes.update_one({"item": item}, {"$set": {"at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)}})

    def test_a_gesture_gives_a_few_places_and_never_the_first_one(self):
        """Trente articles d'un thème : le dernier est relié à un sujet soutenu. Il avance de deux places, et de quatre au plus."""
        liked = self.article(topic="Q90000", hours=200)
        for i in range(29):
            self.article("economie", source="ab"[i % 2] + str(i % 5), hours=30 + i)
        last = self.article(topic="Q90000", source="b7", hours=100)
        self.db.links.update_one({"_id": liked}, {"$set": {"at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=101)}})
        self.set(themes=["economie"], discovery=0, signals=["arrows"])
        self.push(liked, 1)
        self.assertEqual((self.ids().index(last), self.mine()["items"][27]["pick"]["up"]), (27, 2))
        self.set(signals=["arrows", "rated"])
        self.bob.ok("PUT", "/api/topics/Q90000/rating", {"value": -10})
        self.assertEqual(self.ids().index(last), 25)

    def test_an_up_fades_and_a_down_on_the_same_topic_tempers_it(self):
        self.db.topics.insert_one(dict(self.db.topics.find_one({"_id": "Q90000"}), _id="Q90009"))
        old, new = self.article(topic="Q90000", hours=160), self.article(topic="Q90009", hours=161)
        first, about_old, about_new = self.article("economie", hours=149, source="b0"), self.article(topic="Q90000", hours=150, source="b1"), self.article(topic="Q90009", hours=151, source="b2")
        self.set(themes=["economie"], discovery=0, signals=["arrows"])
        self.push(old, 1)
        self.push(new, 1)
        self.aged(old, 6)
        self.assertEqual(self.ids(), [about_new, about_old, first])                            # un ▲ du jour pèse plus qu'un ▲ d'il y a six jours
        other = self.article(topic="Q90009", hours=162, source="b3")
        self.push(other, -1)
        self.assertEqual([x["pick"]["backed"] for x in self.mine()["items"] if x["id"] == about_new], [False])
        self.push(old, 0)
        self.push(new, -1)
        self.assertEqual(self.ids(), [first, about_old, about_new, old])                       # des ▼ seuls : l'ordre public

    def test_a_page_close_to_a_supported_topic_and_the_next_article_on_it(self):
        from server import clickstream
        self.db.topics.insert_one(dict(self.db.topics.find_one({"_id": "Q90000"}), _id="Q90009"))
        liked, plain, close = self.article(topic="Q90000", hours=60), self.article("economie", hours=30, source="b0"), self.article(topic="Q90009", hours=40, source="b1")
        self.set(themes=["economie"], discovery=0, signals=["arrows"])
        with mock.patch.dict(clickstream.GRAPH, {"Q90000": [["Q90009", 500], ["Q90003", 900]]}):
            self.push(liked, 1)
            self.assertEqual([(x["id"], x["pick"]["near"]) for x in self.mine()["items"]], [(close, True), (plain, False)])
        self.aged(liked, 1)
        new = self.article("economie", hours=2, source="b2")
        after = self.article(topic="Q90000", hours=3, source="b3")
        self.assertEqual([(x["id"], x["pick"]["follow"]) for x in self.mine()["items"]][:2], [(after, True), (new, False)])

    def test_a_fresh_article_passes_a_ranked_one_only_inside_a_theme(self):
        ranked, fresh = self.article("economie", hours=50, source="b0"), self.article("economie", hours=2, source="b1")
        for i in range(5):
            self.push(ranked, 1, self.person())
        self.assertEqual(self.ids(), [ranked, fresh])
        self.set(themes=["economie"], discovery=0)
        self.assertEqual(self.ids(), [fresh, ranked])

    def test_a_paper_never_fills_the_page(self):
        for i in range(160):
            self.article(("economie", "football", "cinema", "voyage")[i % 4], source="a0" if i % 3 == 0 else "ab"[i // 4 % 2] + str(1 + i // 4 % 8), hours=i)
        for themes in ([], ["economie", "foot"]):
            self.set(themes=themes, discovery=20 if themes else None)
            seen = [x["source"] for x in self.mine()["items"]]
            self.assertEqual([k for k in range(21) if max(seen[k:k + 10].count(s) for s in seen) > 2], [], seen)
        self.set(themes=[], less=["a0.fr"])
        self.assertEqual([x["source"] for x in self.mine()["items"]].count("a0.fr"), 1)
        self.assertEqual(self.bob.ok("GET", "/api/papers")["less"], ["a0.fr"])
        self.assertEqual(self.set(less=[])["less"], [])

    def test_discoveries_change_theme_and_stay_the_same_from_page_to_page(self):
        for i in range(120):
            self.article(("economie", "cinema", "cinema", "voyage", "cuisine", "economie")[i % 6], source="ab"[i % 2] + str(i % 9), hours=i)
        self.set(themes=["economie"], discovery=20)
        first = self.mine()
        found = [x["pick"]["theme"] for x in first["items"] if x["pick"]["why"] == "discovery"]
        self.assertEqual((len(found), len(set(found[:3])), len(set(found[3:]))), (6, 3, 3))
        self.assertEqual(self.ids(at=first["at"]), [x["id"] for x in first["items"]])

    def test_a_rare_theme_is_found_behind_three_hundred_others(self):
        for i in range(320):
            self.article("economie", source="a%d" % (i % 9), hours=i / 10)
        rare = self.article("cinema", source="b1", hours=33)
        self.set(themes=["cinema"], discovery=0)
        self.assertEqual(self.ids(), [rare])
        self.set(themes=[])
        self.assertTrue(self.mine()["older"])                                                 # sans thème : il en reste, « Remonter plus loin » les montre
        self.assertEqual(self.ids(page=10, far=1)[-1], rare)

    def test_the_app_asks_and_the_answer_decides(self):
        films, bad = [self.article("cinema", source="b%d" % i, hours=i + 1) for i in range(3)], [self.article("economie", source="a", hours=i + 1) for i in range(3)]
        politics = [self.article("politique", source="b%d" % i, hours=i + 4) for i in range(3)]
        self.set(themes=["economie"], discovery=0, signals=["arrows"])
        for i in films + politics:
            self.push(i, 1)
        for i in bad[:2]:
            self.push(i, -1)
        self.assertEqual(self.mine()["ask"], {"themes": ["cinema"], "papers": []})
        self.push(bad[2], -1)
        self.assertEqual(self.mine()["ask"]["papers"], [{"id": "a.fr", "paper": ""}])
        self.set(less=["a.fr"], themes=["economie", "cinema"])
        self.assertEqual(self.mine()["ask"], {"themes": [], "papers": []})
        self.set(signals=[], less=[], themes=["economie"])
        self.assertEqual(self.mine()["ask"], {"themes": [], "papers": []})                     # gestes éteints : rien n'est lu

    def test_not_for_me_and_less_of_this_topic_touch_no_public_count(self):
        title = "La semaine de quatre jours testée dans une grande usine du Nord"
        one, two = self.article("economie", title=title, source="a", hours=30), self.article("economie", title=title, source="b0", hours=31)
        about, x, y, z = self.article(topic="Q90000", source="b1", hours=32), *(self.article("economie", source="b%d" % i, hours=30 + i) for i in range(3, 6))
        self.set(themes=["economie"], discovery=0, signals=["rated"])
        self.bob.ok("PUT", "/api/topics/Q90000/rating", {"value": 10})
        before = list(self.db.links.find())
        def sent(**body):
            return [i["id"] for i in self.bob.ok("POST", "/api/links/mine", body)["items"]]
        self.assertEqual(sent(), [about, one, x, y, z])
        self.assertEqual(sent(away=[two]), [about, x, y, z])                                   # l'événement entier s'en va, de cette liste seulement
        self.assertEqual(sent(calm=["Q90000"]), [one, x, y, about, z])                         # ni la note, ni un ▲ ne l'avancent plus : deux places de moins
        self.assertEqual((list(self.db.links.find()), self.db.pushes.count_documents({})), (before, 0))
        for wrong in ({"away": "abc"}, {"calm": [1, None, "$ne"]}, {"away": {"$gt": ""}, "calm": 3}):
            self.assertEqual(sent(**wrong), sent())

    def test_a_sensitive_topic_moves_nothing_forward(self):
        first, about = self.article("politique", hours=1), self.article(topic="Q90003", hours=9)
        self.set(themes=["politique"], discovery=0, signals=True)
        self.bob.ok("PUT", "/api/topics/Q90003/rating", {"value": 10})
        self.assertEqual([(x["id"], x["pick"]["rated"]) for x in self.mine()["items"]], [(first, False), (about, False)])

    def opened(self, *ids, **asked):
        return self.bob.ok("POST", "/api/links/mine?" + "&".join("%s=%s" % pair for pair in asked.items()), {"opened": list(ids)})["items"]

    def test_without_a_theme_every_other_place_goes_to_what_was_opened(self):
        foot = [self.article("football", source="a%d" % i, hours=20 + i) for i in range(4)]
        rest = [self.article("economie", source="b%d" % i, hours=1 + i) for i in range(4)]
        public = rest + foot
        self.assertEqual(self.ids(), public)
        self.assertEqual([x["id"] for x in self.opened(foot[0])], public)                      # un seul article ouvert ne dit pas encore un goût
        seen = self.opened(foot[0], foot[1])
        self.assertEqual([x["id"] for x in seen], [rest[0], foot[2], rest[1], foot[3], rest[2], rest[3], foot[0], foot[1]])
        self.assertEqual([(x["pick"]["why"], x["pick"]["theme"]) for x in seen[:3]], [("start", None), ("reads", "foot"), ("start", None)])
        self.assertEqual(self.ids(), public)                                                  # rien n'est resté sur le serveur
        self.assertFalse([d for name in self.db.list_collection_names() if name != "links" for d in self.db[name].find() if foot[0] in str(d)])

    def test_with_themes_an_opened_topic_moves_forward_and_the_shares_stay(self):
        opened, new, same = self.article(topic="Q90000", hours=30), self.article("economie", hours=1), self.article(topic="Q90000", source="b0", hours=9)
        foot = self.article("football", hours=2)
        self.set(themes=["economie", "foot"], discovery=0)
        self.assertEqual(self.ids(), [new, foot, same, opened])
        seen = self.opened(opened)
        self.assertEqual([(x["id"], x["pick"]["read"]) for x in seen], [(same, True), (foot, False), (new, False), (opened, False)])

    def test_opened_articles_on_politics_or_health_count_for_nothing(self):
        there = [self.article(word, source="a%d" % i, hours=10 + i) for word in ("politique", "sante") for i in range(3)] + [self.article(topic="Q90003", source="b0", hours=20), self.article(topic="Q90003", source="b1", hours=21)]
        self.article("economie", hours=1)
        self.assertEqual([x["id"] for x in self.opened(*there[:2] + there[3:5] + there[6:7])], self.ids())
        for wrong in (None, "abc", [1, {}], {"a": 1}, ["x" * 24] * 500):
            self.assertEqual([x["id"] for x in self.bob.ok("POST", "/api/links/mine", {"opened": wrong})["items"]], self.ids())

    def test_only_arrows_on_press_articles_are_read(self):
        """Une réaction à un commentaire, dans la même collection, ou dans une communauté, n'avance ni ne retire rien."""
        from server import pour_vous
        first, about = self.article("economie", hours=1), self.article(topic="Q90000", hours=9)
        said = self.ana.ok("POST", "/api/comments", {"kind": "topic", "target": "Q90000", "text": "Bonjour"})["id"]
        self.bob.ok("PUT", "/api/push", {"kind": "comment", "id": said, "value": 1})
        self.set(themes=["economie"], discovery=0, signals=True)
        self.assertEqual(self.ids(), [first, about])
        with open(pour_vous.__file__, encoding="utf-8") as handle:
            self.assertNotIn("groupes", handle.read())

    def test_the_list_stays_still_while_it_is_read(self):
        for i in range(70):
            self.article(("economie", "football")[i % 2], source="a%d" % (i % 9), hours=i / 2)
        self.set(themes=["economie", "foot"], discovery=20, signals=True)
        whole = self.mine()
        shown = [x["id"] for x in whole["items"]]
        self.push(shown[3], 1)                                                                # un geste pendant la lecture, et un nouvel article
        self.article("economie", hours=0)
        page = 1
        while whole["more"]:
            whole = self.mine(page=page, at=whole["at"])
            shown += [x["id"] for x in whole["items"]]
            page += 1
        self.assertEqual((len(shown), len(set(shown))), (70, 70))
        self.assertNotIn(shown[3], self.ids())                                                # à la prochaine ouverture, il est rangé
        for wrong in ("abc", "99999999999999", "0", "-5", "%C2%B2"):
            self.assertEqual(len(self.mine(at=wrong)["items"]), 30)

    def test_no_ai_is_asked_and_the_front_page_does_not_move(self):
        from server import ia
        for i in range(12):
            self.article(("economie", "football")[i % 2], topic=("Q90000", None)[i % 2], source="a%d" % (i % 4), hours=i)
        before = [[x["id"] for x in who.ok("GET", "/api/links")["items"]] for who in (self.ana, self.bob)]
        with mock.patch.object(ia, "_send", side_effect=AssertionError("l'IA ne doit pas être appelée")):
            self.set(themes=["foot"], discovery=10, signals=True, papers=["a1.fr"])
            self.mine()
        self.assertEqual([[x["id"] for x in who.ok("GET", "/api/links")["items"]] for who in (self.ana, self.bob)], before)
        self.assertEqual(before[0], before[1])


class HotSpots(ApiTest):
    """Les points chauds : où sont allées les notes d'une période, et leur moyenne."""

    def rate(self, who, value, qid="Q90"):
        return who.ok("PUT", "/api/topics/%s/rating" % qid, {"value": value})

    def age(self, days, qid="Q90", who=None):
        """Comme si des notes avaient été données il y a tant de jours."""
        query = {"topic": qid}
        if who:
            query["account"] = self.db.accounts.find_one({"pseudo": who.pseudo})["_id"]
        when = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
        self.assertTrue(self.db.ratings.update_many(query, {"$set": {"at": when}}).modified_count)

    def hot(self, who, kind="things", period="week"):
        return who.ok("GET", "/api/hot?kind=%s&period=%s" % (kind, period))

    def boxes(self, answer):
        return [(g["group"], g["new"], [(r["id"], r["new"], r["mean"]) for r in g["rows"]])
                for g in answer["groups"]]

    def test_a_first_name_gives_its_initials_and_nothing_else_is_shortened(self):
        """Dans une petite case, un prénom peut laisser ses initiales. Un titre, un souverain, un seul mot ou un nom de famille écrit d'abord restent entiers."""
        from server.topics import brief_name
        for title, group, lands, short in (
                ("Jean-Luc Mélenchon", "p-politics", ["FR"], "J.-L. Mélenchon"), ("Édouard Philippe", "p-politics", ["FR"], "É. Philippe"),
                ("Dominique de Villepin", "p-politics", ["FR"], "D. de Villepin"), ("Charles Leclerc (pilote automobile)", "p-sport", ["MC"], "C. Leclerc"),
                ("Xi Jinping", "p-politics", ["CN"], ""), ("Louis XIV", "p-politics", ["FR"], ""), ("Abbé Pierre", "p-politics", ["FR"], ""),
                ("Pelé", "p-sport", ["BR"], ""), ("Lady Gaga", "p-music", ["US"], ""), ("Marie Curie", "culture", [], "")):
            self.assertEqual(brief_name(title, group, lands), short, title)

    def test_the_home_page_ends_with_the_right_to_verify(self):
        """Le septième pilier : « Lisez le code, refaites le calcul ou demandez à votre IA d'examiner nos engagements. » L'accueil le redit avec ces mots, et chaque lien mène quelque part."""
        def text(*path):
            with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
                return f.read()
        page = text("web", "index.html")
        last = page[page.index('<section class="proof"'):page.index("</main>")]
        self.assertGreater(page.index('<section class="proof"'), page.index('id="q-5"'))
        links = re.findall(r'href="([^"]+)"', last)
        self.assertEqual(links, ["#open-source", "https://github.com/ouidev-web/opidia", "transparence.html#calcul", "#ask"])
        for name in ("open-source", "ask"):
            self.assertIn('<article id="%s"' % name, page)
        self.assertIn('id="calcul"', text("web", "transparence.html"))
        french = [re.search(r'^ +"%s": "([^"]+)"' % re.escape(k), page, re.M).group(1)
                  for k in ("proof.code", "redo the calculation", "proof.or", "ask your AI", "to examine our commitments.")]
        self.assertIn("%s, %s %s %s %s" % tuple(french), text("web", "piliers.html"))

    def test_one_file_draws_the_map_in_the_app_and_on_the_site(self):
        """web/app/carte.js place les cases des deux cartes : aucune des deux pages n'a sa propre méthode, et la légende vient avant la carte."""
        def text(*path):
            with open(os.path.join(ROOT, "web", *path), encoding="utf-8") as f:
                return f.read()
        app, site = text("app", "app.js"), text("index.html")
        self.assertIn('<script src="app/carte.js"></script>', text("app.html"))
        self.assertIn('<script src="app/carte.js"></script>', site)
        for page in (app, site):
            self.assertIn("CARTE.lay(", page)
            self.assertNotIn("function cut(", page)
        self.assertLess(app.index("hm-key"), app.index('id="hm" role="group"'))
        self.assertLess(site.index("Size: number of ratings · Colour: general opinion</p>"), site.index('<div class="hm" style='))

    def test_where_the_ratings_of_the_period_went(self):
        people = [self.person() for _ in range(4)]
        for who, value in zip(people, (10, 3, 3)):
            self.rate(who, value)                        # Paris : trois notes
        self.rate(people[3], -10, "Q101625")             # Marrakech : une note
        self.rate(people[3], 3, "Q7889")                 # Jeu vidéo : une autre catégorie
        self.rate(people[3], "none", "Q641")             # « Pas d'avis » n'est pas une note
        self.rate(people[0], 10, "Q21621995")            # Mbappé : une personnalité, jamais sur la carte des sujets
        watch = people[0]
        seen = self.hot(watch)
        self.assertEqual((seen["kind"], seen["period"], seen["days"], seen["new"]), ("things", "week", 7, 5))
        self.assertEqual(self.boxes(seen), [("places", 4, [("Q90", 3, 5.3), ("Q101625", 1, -10.0)]),
                                            ("culture", 1, [("Q7889", 1, 3.0)])])
        self.assertEqual([(r["rated"], r["title"], r["n"]) for r in seen["groups"][0]["rows"]],
                         [(True, "Paris", 3), (False, "Marrakech", 1)])
        self.assertEqual([r["brief"] for g in seen["groups"] for r in g["rows"]], ["", "", ""])             # le nom d'un sujet ne s'abrège pas
        self.assertEqual([r["brief"] for g in self.hot(watch, "people")["groups"] for r in g["rows"]], ["K. Mbappé"])
        # La couleur d'une case : la médiane des notes de la période (10, 3, 3 : « Positif »), pas leur moyenne
        self.assertEqual([r["verdict"] for r in seen["groups"][0]["rows"]], [3, -10])
        self.assertEqual(self.boxes(self.hot(watch, "people")), [("p-sport", 1, [("Q21621995", 1, 10.0)])])
        unknown = watch.ok("GET", "/api/hot?kind=inconnu&period=toujours")
        self.assertEqual((unknown["kind"], unknown["period"]), ("people", "week"))
        self.error((401, "sign_in"), Person().call("GET", "/api/hot"))

        self.age(3)                                      # Paris : noté il y a trois jours
        self.assertEqual(self.boxes(self.hot(watch, period="day")),
                         [("culture", 1, [("Q7889", 1, 3.0)]), ("places", 1, [("Q101625", 1, -10.0)])])
        self.assertEqual(self.boxes(self.hot(watch))[0], ("places", 4, [("Q90", 3, 5.3), ("Q101625", 1, -10.0)]))
        self.age(12)                                     # il y a douze jours : plus dans la semaine
        self.assertEqual(self.boxes(self.hot(watch))[1], ("places", 1, [("Q101625", 1, -10.0)]))
        self.assertEqual(self.boxes(self.hot(watch, period="month"))[0][2][0], ("Q90", 3, 5.3))
        self.age(40)                                     # ni dans le mois
        self.assertEqual(self.boxes(self.hot(watch, period="month"))[1], ("places", 1, [("Q101625", 1, -10.0)]))
        self.rate(people[1], -3)                         # une note changée redevient une note de la période
        self.assertEqual(self.boxes(self.hot(watch))[0], ("places", 2, [("Q90", 1, -3.0), ("Q101625", 1, -10.0)]))
        self.assertEqual(self.hot(watch)["groups"][0]["rows"][0]["verdict"], -3)     # la médiane de la période, pas celle du sujet
        self.assertEqual(self.hot(watch, period="month")["groups"][0]["rows"][0]["verdict"], -3)

    def test_a_period_shows_its_result_from_min_notes_ratings(self):
        """Une seule règle : dès que la période a MIN_NOTES notes, la case dit l'avis général, quels que soient les chiffres des autres périodes."""
        from server import topics
        topics.MIN_NOTES = 5
        people = [self.person() for _ in range(9)]
        watch = people[0]

        def box(period="week"):
            rows = [r for g in self.hot(watch, period=period)["groups"] for r in g["rows"] if r["id"] == "Q90"]
            self.assertEqual(rows and rows[0]["verdict"] is None, rows and rows[0]["mean"] is None)   # jamais l'une sans l'autre
            return (rows[0]["new"], rows[0]["verdict"]) if rows else None
        for who in people[:4]:
            self.rate(who, 10)
        self.assertEqual(box(), (4, None))               # quatre notes : leur nombre, sans résultat
        self.rate(people[4], 10)
        self.assertEqual((box("day"), box(), box("month")), ((5, 10), (5, 10), (5, 10)))
        self.age(12, who=people[0])
        self.rate(people[5], 3)
        self.assertEqual((box(), box("month")), ((5, 10), (6, 10)))       # une note d'écart entre deux périodes : les deux se montrent
        for who in people[1:4]:
            self.age(3, who=who)
        self.assertEqual((box("day"), box()), ((2, None), (5, 10)))
        for who in people[6:]:
            self.rate(who, -10)
        self.assertEqual((box("day"), box(), box("month")), ((5, -10), (8, 3), (9, 10)))

    def test_only_the_busiest_are_on_the_map(self):
        from server import topics
        one, two = self.person(), self.person()
        for who in (one, two):
            self.rate(who, 3)
        self.rate(one, 3, "Q101625")
        self.rate(one, 3, "Q7889")
        each, groups = topics.HOT_EACH, topics.HOT_GROUPS
        try:
            topics.HOT_EACH = topics.HOT_GROUPS = 1
            seen = self.hot(one)
        finally:
            topics.HOT_EACH, topics.HOT_GROUPS = each, groups
        self.assertEqual(seen["new"], 4)
        self.assertEqual([(g["group"], g["new"], g["total"], [r["id"] for r in g["rows"]]) for g in seen["groups"]],
                         [("places", 3, 2, ["Q90"])])

    def test_one_category_of_the_map_shows_more_of_it(self):
        from server import topics
        one, two = self.person(), self.person()
        for who in (one, two):
            self.rate(who, 3)
        self.rate(one, 3, "Q101625")
        self.rate(one, 3, "Q7889")
        each = topics.HOT_EACH
        try:
            topics.HOT_EACH = 1
            whole = self.hot(one)
            seen = one.ok("GET", "/api/hot?kind=things&period=week&group=places")
            other = one.ok("GET", "/api/hot?kind=things&period=week&group=inconnue")
            empty = one.ok("GET", "/api/hot?kind=things&period=week&group=health")
        finally:
            topics.HOT_EACH = each
        self.assertEqual([(g["group"], g["new"], g["total"], [r["id"] for r in g["rows"]]) for g in seen["groups"]], [("places", 3, 2, ["Q90", "Q101625"])])
        self.assertEqual((seen["new"], empty["groups"]), (3, []))
        self.assertEqual(seen["groups"][0]["rows"][0], whole["groups"][0]["rows"][0])         # la même case, avec les mêmes règles
        self.assertEqual(other, whole)
        self.assertEqual(self.hot(self.person(), "people")["groups"], [])


class OpenedResults(ApiTest):
    """Les résultats qui s'ouvrent sur des pages qu'on a notées : annoncés une fois, à la seule personne qui attendait."""

    def rate(self, who, value, qid="Q90"):
        return who.ok("PUT", "/api/topics/%s/rating" % qid, {"value": value})

    def told(self, who):
        got = who.ok("GET", "/api/news")
        self.assertEqual(got["n"], len(got["items"]))
        return [t["id"] for t in got["items"]]

    def test_told_once_when_the_result_opens(self):
        from server import topics
        with mock.patch.object(topics, "MIN_NOTES", 3):
            first, second, last, other = (self.person() for _ in range(4))
            self.rate(first, 10)
            self.rate(second, -3)
            self.assertEqual(self.told(first), [])                       # il manque encore une note
            self.assertTrue(self.rate(last, 3)["open"])
            self.assertEqual((self.told(first), self.told(second)), (["Q90"], ["Q90"]))
            self.assertEqual((self.told(last), self.told(other)), ([], []))     # l'une l'a vu s'ouvrir, l'autre n'a pas noté
            said = first.ok("GET", "/api/news")["items"][0]
            self.assertTrue(said["open"] and said["rated"])
            self.assertFalse({"value", "lv", "mine", "wait"} & set(said))       # jamais la note donnée
            self.assertEqual(first.ok("PUT", "/api/news", {"seen": ["Q90"]})["n"], 0)
            self.assertEqual(self.told(first), [])
            second.ok("GET", "/api/topics/Q90")                          # la page ouverte suffit
            self.assertEqual(self.told(second), [])

    def test_no_interest_and_removed_ratings_wait_for_nothing(self):
        from server import topics
        with mock.patch.object(topics, "MIN_NOTES", 2):
            bored, gone, one, two = (self.person() for _ in range(4))
            self.rate(bored, "none")
            self.rate(gone, 3)
            gone.ok("DELETE", "/api/topics/Q90/rating")
            self.rate(one, 3)
            self.rate(two, 3)
            self.assertEqual([self.told(p) for p in (bored, gone, one, two)], [[], [], ["Q90"], []])

    def test_a_closed_page_is_never_announced_and_bad_lists_are_refused(self):
        from server import topics
        with mock.patch.object(topics, "MIN_NOTES", 2):
            one, two = self.person(), self.person()
            self.rate(one, 3)
            self.rate(two, 3)
            self.db.topics.update_one({"_id": "Q90"}, {"$set": {"closed": "foi"}})
            self.assertEqual(self.told(one), [])
            for wrong in (None, "Q90", [{"$ne": 1}], {"$gt": ""}):
                self.assertEqual(one.call("PUT", "/api/news", {"seen": wrong})[0], 400)

    def test_ratings_given_before_this_version(self):
        from server import topics
        with mock.patch.object(topics, "MIN_NOTES", 3):
            one, two, three = (self.person() for _ in range(3))
            self.rate(one, 3)
            self.rate(two, "none")
            self.db.ratings.update_many({}, {"$unset": {"wait": ""}})
            self.db.meta.delete_one({"_id": "wait"})
            topics.migrate(self.db)
            self.assertEqual([r.get("wait") for r in self.db.ratings.find().sort("at", 1)], [True, None])
            self.db.ratings.update_many({}, {"$unset": {"wait": ""}})
            topics.migrate(self.db)                                      # une seule fois
            self.assertEqual(self.db.ratings.count_documents({"wait": True}), 0)


class Evolution(ApiTest):
    """L'évolution des avis : le résultat de chaque heure et de chaque jour, sans aucun compte."""

    def rate(self, who, value, qid="Q90"):
        return who.ok("PUT", "/api/topics/%s/rating" % qid, {"value": value})

    def seen(self, who, period, qid="Q90"):
        return who.ok("GET", "/api/topics/%s/history?period=%s" % (qid, period))

    def older(self, **by):
        """Comme si tout ce qui est en base s'était passé plus tôt : les notes et les points gardés."""
        back = datetime.timedelta(**by)
        for doc in list(self.db.ratings.find()):
            self.db.ratings.update_one({"_id": doc["_id"]}, {"$set": {"at": doc["at"] - back}})
        for doc in list(self.db.history.find().sort("at", 1)):
            moved = dict(doc, at=doc["at"] - back)
            moved["_id"] = "%s|%s" % (doc["topic"], moved["at"].strftime("%Y-%m-%d" if doc["span"] == "day" else "%Y-%m-%dT%H"))
            if "expires_at" in doc:
                moved["expires_at"] = doc["expires_at"] - back
            self.db.history.delete_one({"_id": doc["_id"]})
            self.db.history.replace_one({"_id": moved["_id"]}, moved, upsert=True)

    def test_the_word_and_the_shares_at_each_moment(self):
        people = [self.person() for _ in range(3)]
        for who in people:
            self.rate(who, -3)
        self.older(days=40)                                  # il y a quarante jours : trois avis négatifs
        self.rate(people[0], 10)
        self.rate(people[1], 3)
        self.older(days=3)                                   # il y a trois jours, deux personnes ont changé d'avis
        self.rate(people[2], 3)                              # et la dernière aujourd'hui
        year, week, day = (self.seen(people[0], p) for p in ("year", "week", "day"))
        self.assertEqual([(p["median"], p["pos"], p["neg"]) for p in year["points"]],
                         [(-3, 0, 100), (3, 67, 33), (3, 100, 0)])
        self.assertEqual([(p["median"], p["pos"]) for p in week["points"]], [(-3, 0), (3, 67), (3, 100)])
        self.assertLess(week["points"][0]["at"], week["since"])          # l'avis qu'on avait quand la semaine a commencé
        self.assertEqual([p["pos"] for p in day["points"]], [67, 100])
        self.assertEqual(self.seen(people[0], "siècle")["period"], "week")
        self.assertEqual(self.seen(people[0], "month")["first"], year["points"][0]["at"])

    def test_one_point_an_hour_the_last_one_stays(self):
        who = self.person()
        for value in (-10, 0, 10):
            self.rate(who, value)
        self.assertEqual(sorted(d["span"] for d in self.db.history.find()), ["day", "hour"])
        self.assertEqual([p["median"] for p in self.seen(who, "day")["points"]], [10])

    def test_the_curve_follows_each_new_rating(self):
        """Un point dès que le sujet a MIN_NOTES notes, puis à chaque heure où quelqu'un note ; et jamais de compte."""
        from server import topics
        people = [self.person() for _ in range(6)]
        with mock.patch.object(topics, "MIN_NOTES", 5):
            for who in people[:4]:
                self.rate(who, 10)
            self.assertEqual((self.db.history.count_documents({}), self.seen(people[0], "year")["points"]), (0, []))
            self.rate(people[4], 10)
            self.older(days=2)
            self.rate(people[5], -10)
            answer = self.seen(people[0], "week")
            self.assertEqual([(p["pos"], p["neg"]) for p in answer["points"]], [(100, 0), (83, 17)])
            self.assertEqual(set(answer["points"][0]), {"at", "median", "split", "half", "pos", "neg"})       # pas le nombre de notes
        self.assertEqual({k for d in self.db.history.find() for k in d}, {"_id", "topic", "at", "dist", "span", "expires_at"})

    def test_the_hours_leave_and_the_days_stay(self):
        who = self.person()
        self.rate(who, 3)
        self.assertEqual([("expires_at" in d) for d in self.db.history.find().sort("span", 1)], [False, True])
        who.ok("DELETE", "/api/me")                          # le compte part, le résultat du jour reste, sans rien de lui
        self.assertEqual((self.db.ratings.count_documents({}), self.db.history.count_documents({"span": "day"})), (0, 1))

    def test_the_article_shared_that_day(self):
        """Ce qui s'est passé : un article par jour, le plus poussé ; jamais le nom de celui qui l'a partagé."""
        who = self.person()
        self.rate(who, 3)
        moment = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, hour=12, minute=0, second=0, microsecond=0)
        def article(name, days, score, **more):
            self.db.links.insert_one(dict({"_id": name, "key": name, "topic": "Q90", "title": "Titre " + name, "source": "journal.fr", "account": "x",
                                           "at": moment - datetime.timedelta(days=days), "score": score, "hidden": False}, **more))
        article("a", 3, 1), article("b", 3, 5), article("c", 2, 0), article("d", 2, 9, hidden=True), article("e", 60, 4), article("f", 3, 8, topic="Q142")
        self.assertEqual([a["id"] for a in self.seen(who, "week")["press"]], ["b", "c"])
        self.assertEqual([a["id"] for a in self.seen(who, "year")["press"]], ["e", "b", "c"])
        self.assertEqual(set(self.seen(who, "week")["press"][0]), {"id", "title", "source", "at"})

    def test_a_closed_page_has_no_curve(self):
        who = self.person()
        self.rate(who, 3)
        self.db.topics.update_one({"_id": "Q90"}, {"$set": {"closed": "faith"}})
        self.error((403, "closed"), who.call("GET", "/api/topics/Q90/history"))


class Posts(ApiTest):
    def setUp(self):
        super().setUp()
        self.ana, self.bob = self.person(), self.person("M", "MA", "1960-01-01")

    def say(self, who, text, target="Q90", kind="topic", parent=None):
        return who.ok("POST", "/api/comments", {"kind": kind, "target": target, "text": text,
                                                "parent": parent})["id"]

    def test_comment_reply_and_order(self):
        first = self.say(self.ana, "Premier")
        self.say(self.ana, "Deuxième")
        reply = self.say(self.bob, "Réponse", parent=first)
        self.say(self.ana, "Réponse à la réponse", parent=reply)
        seen = self.bob.ok("GET", "/api/topics/Q90/comments")["items"]
        self.assertEqual([c["text"] for c in seen], ["Deuxième", "Premier"])
        self.assertEqual([c["text"] for c in seen[1]["replies"]], ["Réponse", "Réponse à la réponse"])
        self.bob.ok("PUT", "/api/push", {"kind": "comment", "id": first, "value": 1})
        seen = self.bob.ok("GET", "/api/topics/Q90/comments")["items"]
        self.assertEqual((seen[0]["text"], seen[0]["score"], seen[0]["my"]), ("Premier", 1, 1))
        self.assertEqual(seen[0]["author"], {"pseudo": self.ana.pseudo, "country": "FR", "sex": "F",
                                             "age": seen[0]["author"]["age"], "pioneer": True})
        self.assertEqual(self.bob.ok("GET", "/api/topics/Q90")["comments"], 4)

    def test_comment_rules(self):
        for text, code in (("", "text_empty"), ("   \n ", "text_empty"), ("x" * 1001, "text_long"),
                           (None, "text_empty")):
            self.error((400, code), self.ana.call("POST", "/api/comments",
                                                  {"kind": "topic", "target": "Q90", "text": text}))
        other = self.say(self.ana, "Ailleurs", "Q7889")
        self.error((400, "item"), self.ana.call("POST", "/api/comments", {
            "kind": "topic", "target": "Q90", "text": "x", "parent": other}))

    def test_only_the_author_deletes_and_replies_remain(self):
        first = self.say(self.ana, "À effacer")
        self.say(self.bob, "Je réponds", parent=first)
        self.error((403, "not_yours"), self.bob.call("DELETE", "/api/comments/" + first))
        self.ana.ok("DELETE", "/api/comments/" + first)
        seen = self.bob.ok("GET", "/api/topics/Q90/comments")["items"][0]
        self.assertEqual((seen["deleted"], seen["text"], seen["author"]["pseudo"], len(seen["replies"])),
                         (True, "", None, 1))
        self.assertNotIn("À effacer", str(list(self.db.comments.find())))

    def test_push_up_down_and_undo(self):
        item = self.say(self.ana, "Bonjour")
        push = lambda who, value: who.call("PUT", "/api/push",      # noqa: E731
                                           {"kind": "comment", "id": item, "value": value})
        self.assertEqual(push(self.bob, 1)[1], {"up": 1, "down": 0, "score": 1, "my": 1})
        self.assertEqual(push(self.bob, 1)[1], {"up": 1, "down": 0, "score": 1, "my": 1})
        self.assertEqual(push(self.bob, -1)[1], {"up": 0, "down": 1, "score": -1, "my": -1})
        self.assertEqual(push(self.bob, 0)[1], {"up": 0, "down": 0, "score": 0, "my": 0})
        self.error((403, "own_item"), push(self.ana, 1))
        self.error((400, "value"), push(self.bob, 5))

    def test_two_pushes_at_the_same_instant_are_both_counted(self):
        from server import posts
        item, eve = self.say(self.ana, "Bonjour"), self.person()
        real, waiting = posts.recount, [True]

        def recount(collection, query, what, compute, **more):
            def overtaken():
                values = compute()
                if waiting and what == "score":
                    waiting.clear()
                    eve.ok("PUT", "/api/push", {"kind": "comment", "id": item, "value": 1})
                return values
            return real(collection, query, what, overtaken, **more)
        posts.recount = recount
        try:
            self.bob.ok("PUT", "/api/push", {"kind": "comment", "id": item, "value": 1})
        finally:
            posts.recount = real
        kept = self.db.comments.find_one({"_id": item})
        self.assertEqual((kept["up"], kept["down"], kept["score"]), (2, 0, 2))

    def test_press_links(self):
        share = lambda who, **body: who.call("POST", "/api/links", body)      # noqa: E731
        status, first = share(self.ana, url="https://www.lemonde.fr/article/un-1000.html?utm_source=x#haut",
                              title="  Un   titre ", topic="Q90")
        self.assertEqual((status, first["new"]), (200, True))
        again = share(self.bob, url="lemonde.fr/article/un-1000.html", title="Autre titre")[1]
        self.assertEqual((again["new"], again["id"]), (False, first["id"]))
        seen = self.bob.ok("GET", "/api/links")["items"]
        self.assertEqual(len(seen), 1)
        self.assertEqual((seen[0]["url"], seen[0]["title"], seen[0]["source"], seen[0]["topic"]["title"]),
                         ("https://www.lemonde.fr/article/un-1000.html", "Un titre", "lemonde.fr", "Paris"))
        self.assertEqual(len(self.bob.ok("GET", "/api/links?topic=Q90")["items"]), 1)
        self.assertEqual(self.bob.ok("GET", "/api/links?topic=Q7889")["items"], [])
        self.say(self.bob, "Bon article", first["id"], "link")
        self.assertEqual(self.ana.ok("GET", "/api/links/" + first["id"])["comments"], 1)
        self.assertEqual(len(self.ana.ok("GET", "/api/links/%s/comments" % first["id"])["items"]), 1)
        self.error((409, "link_commented"), self.ana.call("DELETE", "/api/links/" + first["id"]))

    def test_my_newspapers_never_change_the_front_page(self):
        one = self.ana.ok("POST", "/api/links", {"url": "https://www.lemonde.fr/article/un-1000.html", "title": "Un article du Monde", "topic": "Q7889"})["id"]
        two = self.bob.ok("POST", "/api/links", {"url": "https://www.lefigaro.fr/article/deux-1000.html", "title": "Un article du Figaro", "topic": "Q7889"})["id"]
        seen = self.bob.ok("GET", "/api/papers")
        self.assertEqual((seen["mine"], sorted(p["id"] for p in seen["known"]), {p["n"] for p in seen["known"]}), ([], ["lefigaro.fr", "lemonde.fr"], {1}))
        self.assertEqual(self.bob.ok("GET", "/api/links")["papers"], [])
        kept = self.bob.ok("PUT", "/api/papers", {"papers": ["lefigaro.fr", "lefigaro.fr"]})
        self.assertEqual(kept["mine"], ["lefigaro.fr"])
        front = self.bob.ok("GET", "/api/links?sort=mine")
        self.assertEqual(([x["id"] for x in front["items"]], front["papers"]), ([two], ["lefigaro.fr"]))
        # « Mes journaux » se range comme la une, parmi les journaux choisis : le classement d'abord, puis les plus récents
        eve = self.person()
        three = eve.ok("POST", "/api/links", {"url": "https://www.lefigaro.fr/article/trois-1000.html", "title": "Un autre article du Figaro", "topic": "Q7889"})["id"]
        self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/links?sort=mine")["items"]], [three, two])
        for who in [self.ana] + [self.person() for _ in range(4)]:
            who.ok("PUT", "/api/push", {"kind": "link", "id": two, "value": 1})
        self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/links?sort=mine")["items"]], [two, three])
        self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/links?sort=top")["items"]][0], two)
        self.ana.ok("PUT", "/api/push", {"kind": "link", "id": two, "value": 0})
        eve.ok("DELETE", "/api/links/" + three)
        for sort in ("top", "recent"):          # la une et les derniers arrivés : les mêmes pour tous
            self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/links?sort=" + sort)["items"]],
                             [x["id"] for x in self.ana.ok("GET", "/api/links?sort=" + sort)["items"]])
        self.assertEqual(len(self.bob.ok("GET", "/api/links?topic=Q7889")["items"]), 2)       # la page d'un sujet montre tout
        self.assertEqual(len(self.ana.ok("GET", "/api/links")["items"]), 2)                   # le réglage n'est qu'à lui
        self.assertEqual(self.bob.ok("GET", "/api/me")["account"]["papers"], ["lefigaro.fr"])
        self.assertNotIn("papers", json.dumps(self.ana.ok("GET", "/api/people/" + self.bob.pseudo)))
        # un journal choisi puis disparu de la liste reste affiché, pour pouvoir le retirer
        self.bob.ok("PUT", "/api/papers", {"papers": ["journal-oublie.fr"]})
        self.assertIn({"id": "journal-oublie.fr", "n": 0}, self.bob.ok("GET", "/api/papers")["known"])
        self.assertEqual(self.bob.ok("GET", "/api/links?sort=mine")["items"], [])
        self.bob.ok("PUT", "/api/papers", {"papers": []})
        self.assertEqual(len(self.bob.ok("GET", "/api/links?sort=mine")["items"]), 2)         # plus de choix : tous les médias de la liste
        self.assertEqual((len(self.bob.ok("GET", "/api/links")["items"]), self.db.accounts.count_documents({"papers": {"$exists": True}})), (2, 0))
        for bad in (None, "lemonde.fr", [1], [{"$ne": ""}], ["Le Monde"], ["a.fr"] * 41, ["https://lemonde.fr"]):
            self.error((400, "papers"), self.bob.call("PUT", "/api/papers", {"papers": bad}))
        self.assertTrue(one)

    def test_one_category_at_a_time_and_my_own_choices(self):
        """La liste montrée se réduit à une catégorie ; « Pour vous » réunit les catégories et les journaux choisis. La Une ne change pas."""
        one = self.ana.ok("POST", "/api/links", {"url": "https://www.lemonde.fr/article/un-2000.html", "title": "Un article de sport", "section": "sports"})["id"]
        two = self.bob.ok("POST", "/api/links", {"url": "https://www.lefigaro.fr/article/deux-2000.html", "title": "Un article de culture", "section": "culture"})["id"]
        seen = self.bob.ok("GET", "/api/links")
        self.assertEqual(({x["id"]: x["section"] for x in seen["items"]}, seen["sections"]), ({one: "sports", two: "culture"}, []))
        self.assertEqual(self.bob.ok("GET", "/api/links/" + one)["section"], "sports")
        for sort in ("top", "recent"):
            self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/links?sort=%s&section=sports" % sort)["items"]], [one])
            self.assertEqual(self.bob.ok("GET", "/api/links?sort=%s&section=health" % sort)["items"], [])
            self.assertEqual(len(self.bob.ok("GET", "/api/links?sort=%s&section=inconnue" % sort)["items"]), 2)      # pas une catégorie : pas de filtre
        self.assertEqual({x["id"] for x in self.bob.ok("GET", "/api/links?sort=mine")["items"]}, {one, two})      # rien de choisi : les derniers articles
        kept = self.bob.ok("PUT", "/api/papers", {"sections": ["culture", "culture"]})
        self.assertEqual((kept["sections"], kept["mine"]), (["culture"], []))
        mine = self.bob.ok("GET", "/api/links?sort=mine")
        self.assertEqual(([x["id"] for x in mine["items"]], mine["sections"]), ([two], ["culture"]))
        self.bob.ok("PUT", "/api/papers", {"papers": ["lemonde.fr"]})                      # un journal en plus : les catégories restent
        self.assertEqual({x["id"] for x in self.bob.ok("GET", "/api/links?sort=mine")["items"]}, {one, two})
        self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/links?sort=mine&section=sports")["items"]], [one])
        self.assertEqual(self.bob.ok("GET", "/api/papers")["sections"], ["culture"])
        self.assertEqual(self.ana.ok("GET", "/api/links?sort=mine")["sections"], [])       # le réglage n'est qu'à lui
        for sort in ("top", "recent"):          # la Une et les derniers arrivés : les mêmes pour tous
            self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/links?sort=" + sort)["items"]],
                             [x["id"] for x in self.ana.ok("GET", "/api/links?sort=" + sort)["items"]])
        self.assertFalse({"sections", "news_sections", "papers"} & set(self.ana.ok("GET", "/api/people/" + self.bob.pseudo)))
        self.bob.ok("PUT", "/api/papers", {"sections": []})
        self.assertEqual((self.db.accounts.count_documents({"news_sections": {"$exists": True}}), self.bob.ok("GET", "/api/papers")["mine"]), (0, ["lemonde.fr"]))
        for bad in ("sports", ["inconnue"], [1], [{"$ne": ""}]):
            self.error((400, "section"), self.bob.call("PUT", "/api/papers", {"sections": bad}))

    def test_hot_spots_of_the_news_show_where_the_arrows_went(self):
        """Par catégorie, les articles qui ont reçu des ▲ et des ▼ depuis trois jours ; la part de ▲ ne se dit qu'avec assez de participants."""
        one = self.ana.ok("POST", "/api/links", {"url": "https://www.lemonde.fr/article/un-4000.html", "title": "Du sport", "section": "sports"})["id"]
        two = self.bob.ok("POST", "/api/links", {"url": "https://www.lefigaro.fr/article/deux-4000.html", "title": "De la culture", "section": "culture"})["id"]
        people = [self.person() for _ in range(5)]
        people[1].ok("POST", "/api/links", {"url": "https://www.lefigaro.fr/article/trois-4000.html", "title": "Sans aucune flèche", "section": "culture"})
        self.assertEqual(self.ana.ok("GET", "/api/links/hot")["groups"], [])
        for i, who in enumerate(people):
            who.ok("PUT", "/api/push", {"kind": "link", "id": one, "value": 1 if i < 4 else -1})
        people[0].ok("PUT", "/api/push", {"kind": "link", "id": two, "value": -1})

        def told(who):
            seen = who.ok("GET", "/api/links/hot")
            return (seen["days"], seen["enough"], seen["new"]), [(g["group"], g["new"], [(r["id"], r["new"], r["share"]) for r in g["rows"]]) for g in seen["groups"]]
        self.assertEqual(told(self.ana), ((3, 5, 6), [("sports", 5, [(one, 5, 80)]), ("culture", 1, [(two, 1, None)])]))
        self.db.pushes.update_many({"item": one, "value": 1}, {"$set": {"at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=30)}})
        self.assertEqual([(r["new"], r["day"]) for g in self.ana.ok("GET", "/api/links/hot")["groups"] for r in g["rows"]], [(5, 1), (1, 1)])      # ce qui monte : les dernières 24 heures
        self.assertEqual(told(self.bob), told(self.ana))          # la même carte pour tout le monde
        old = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=4)
        self.db.pushes.update_many({"item": two}, {"$set": {"at": old}})          # un ▼ d'il y a quatre jours ne compte plus
        self.assertEqual([g["group"] for g in self.ana.ok("GET", "/api/links/hot")["groups"]], ["sports"])
        self.db.links.update_one({"_id": one}, {"$set": {"hidden": True}})
        self.assertEqual(self.ana.ok("GET", "/api/links/hot")["groups"], [])

    def test_saving_a_page_keeps_it_for_me_alone_and_counts_for_nothing(self):
        """« Mes enregistrements » : un sujet ou un article gardé pour y revenir. La liste dit l'avis général du jour de l'ajout."""
        from server import suivis
        link = self.ana.ok("POST", "/api/links", {"url": "https://www.lemonde.fr/article/un-3000.html", "title": "Un article à garder", "section": "sports"})["id"]
        self.ana.ok("PUT", "/api/topics/Q90/rating", {"value": 3})
        before = self.db.topics.find_one({"_id": "Q90"})["stats"]
        self.assertEqual((self.bob.ok("GET", "/api/me")["saved"], self.bob.ok("GET", "/api/saved")["items"]), ([], []))
        kept = self.bob.ok("PUT", "/api/saved", {"kind": "topic", "id": "Q90", "on": True})
        self.assertEqual((kept["saved"], kept["keys"]), (True, ["topic|Q90"]))
        self.bob.ok("PUT", "/api/saved", {"kind": "topic", "id": "Q90", "on": True})           # deux fois : une seule ligne
        self.bob.ok("PUT", "/api/saved", {"kind": "link", "id": link, "on": True})
        self.assertEqual(sorted(self.bob.ok("GET", "/api/me")["saved"]), sorted(["topic|Q90", "link|" + link]))
        mine = self.bob.ok("GET", "/api/saved")["items"]
        self.assertEqual([(x["type"], x["id"]) for x in mine], [("link", link), ("topic", "Q90")])        # la plus récente d'abord
        self.assertEqual((mine[1]["median"], mine[1]["was"], mine[0]["section"]), (3, {"median": 3, "split": False}, "sports"))
        for who in (self.person(), self.person()):          # l'avis général change : la liste montre celui d'aujourd'hui, et garde celui du début
            who.ok("PUT", "/api/topics/Q90/rating", {"value": -10})
        page = self.bob.ok("GET", "/api/saved")["items"][1]
        self.assertEqual((page["median"], page["was"]), (-10, {"median": 3, "split": False}))
        # enregistrer n'est pas noter, et personne d'autre ne le voit
        self.assertEqual(self.db.topics.find_one({"_id": "Q90"})["stats"]["n"], before["n"] + 2)
        self.assertFalse(self.bob.ok("GET", "/api/topics/Q90")["rated"])
        self.assertEqual((self.ana.ok("GET", "/api/saved")["items"], self.ana.ok("GET", "/api/me")["saved"]), ([], []))
        self.assertNotIn("saved", self.ana.ok("GET", "/api/people/" + self.bob.pseudo))
        self.assertNotIn("saved", self.ana.ok("GET", "/api/links/" + link))
        # un article retiré, une page fermée : ils quittent la liste
        self.ana.ok("DELETE", "/api/links/" + link)
        self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/saved")["items"]], ["Q90"])
        self.db.topics.update_one({"_id": "Q90"}, {"$set": {"closed": "religion"}})
        self.assertEqual(self.bob.ok("GET", "/api/saved")["items"], [])
        self.error((403, "closed"), self.ana.call("PUT", "/api/saved", {"kind": "topic", "id": "Q90", "on": True}))
        self.db.topics.update_one({"_id": "Q90"}, {"$set": {"closed": None}})
        self.error((404, "item"), self.ana.call("PUT", "/api/saved", {"kind": "link", "id": link, "on": True}))
        for bad in ({"kind": "comment", "id": "Q90", "on": True}, {"kind": "topic", "id": {"$ne": ""}, "on": True}, {"kind": "topic", "id": "Q0000404", "on": True}, {"id": "Q90"}):
            self.assertIn(self.ana.call("PUT", "/api/saved", bad)[0], (400, 404))
        # retirer ; la dernière page partie, rien n'en reste dans le compte
        self.assertEqual(self.bob.ok("PUT", "/api/saved", {"kind": "topic", "id": "Q90", "on": False})["keys"], ["link|" + link])
        self.bob.ok("PUT", "/api/saved", {"kind": "link", "id": link, "on": False})
        self.assertEqual((self.db.accounts.count_documents({"saved": {"$exists": True}}), self.bob.ok("GET", "/api/me")["saved"]), (0, []))
        with mock.patch.object(suivis, "MOST", 1):
            self.bob.ok("PUT", "/api/saved", {"kind": "topic", "id": "Q90", "on": True})
            self.error((409, "saved_full"), self.bob.call("PUT", "/api/saved", {"kind": "topic", "id": "Q7889", "on": True}))
            self.bob.ok("PUT", "/api/saved", {"kind": "topic", "id": "Q90", "on": True})          # déjà dans une liste pleine : rien à refuser

    def test_a_saved_page_stays_until_it_is_taken_out(self):
        """Noter, passer, se reconnecter ou appuyer deux fois n'y change rien. Seul un retrait l'enlève, et « Annuler » la remet à sa place."""
        def put(kind, item, on, **more):
            return self.bob.ok("PUT", "/api/saved", dict(more, kind=kind, id=item, on=on))
        def mine():
            return self.bob.ok("GET", "/api/saved")["items"]
        notes = self.db.ratings.count_documents({})
        stats = self.db.topics.find_one({"_id": "Q90"})["stats"]
        put("topic", "Q90", True)
        first = mine()[0]
        self.assertEqual((first["id"], first["rated"], first["was"]), ("Q90", False, None))          # pas encore de résultat le jour de l'ajout
        put("topic", "Q90", True)
        self.assertEqual([x["since"] for x in mine()], [first["since"]])                             # un double appui : la première date reste
        self.assertEqual((self.db.ratings.count_documents({}), self.db.topics.find_one({"_id": "Q90"})["stats"]), (notes, stats))
        # « Pas d'avis » n'est pas une note : la page attend toujours la sienne. Une fois notée, elle reste dans la liste
        self.bob.ok("PUT", "/api/topics/Q90/rating", {"value": "none"})
        self.assertFalse(mine()[0]["rated"])
        self.bob.ok("PUT", "/api/topics/Q90/rating", {"value": 3})
        self.assertEqual([(x["id"], x["rated"], x["median"]) for x in mine()], [("Q90", True, 3)])
        put("topic", "Q7889", True)
        put("topic", "Q641", True)
        self.assertEqual([x["id"] for x in mine()], ["Q641", "Q7889", "Q90"])
        # retirer n'efface pas la note
        gone = put("topic", "Q7889", False)
        self.assertEqual([x["id"] for x in mine()], ["Q641", "Q90"])
        put("topic", "Q90", False)
        self.assertEqual(self.db.ratings.count_documents({"topic": "Q90", "value": 3}), 1)
        # « Annuler » : la même place, la même date
        put("topic", "Q7889", True, back=gone["back"])
        self.assertEqual([(x["id"], x["since"]) for x in mine()][1], ("Q7889", gone["back"]["since"]))
        self.assertIsNone(put("topic", "Q90", False)["back"])                                        # déjà retirée : rien à rendre
        # une date à venir, un avis général inventé : la page entre comme si elle était nouvelle
        for bad in ({"since": "2999-01-01T00:00:00+00:00"}, {"since": "hier"}, {"since": "2026-01-01"}, "x", {"since": gone["back"]["since"], "was": {"median": 7, "split": "oui"}}):
            put("topic", "Q90", False)
            put("topic", "Q90", True, back=bad)
            row = next(x for x in mine() if x["id"] == "Q90")
            self.assertEqual((row["was"] in (None, {"median": 3, "split": False}), row["since"] < "2900"), (True, True))
        # l'aperçu du profil : trois lignes au plus, et combien il y en a en tout
        put("topic", "Q101625", True)
        few = self.bob.ok("GET", "/api/saved?top=3")
        self.assertEqual((len(few["items"]), few["n"], [x["id"] for x in few["items"]]), (3, 4, [x["id"] for x in mine()][:3]))

    def test_two_pages_saved_at_the_same_moment_are_both_kept(self):
        """Deux appuis rapides, ou deux téléphones : chaque envoi n'écrit que sa ligne, même s'il a lu le compte avant l'autre."""
        from server import suivis
        stale = self.db.accounts.find_one({"pseudo": self.bob.pseudo})
        for item in ("Q90", "Q7889", "Q641"):
            suivis.keep(self.db, stale, "topic", item, True)
        self.assertEqual(sorted(self.bob.ok("GET", "/api/me")["saved"]), ["topic|Q641", "topic|Q7889", "topic|Q90"])
        suivis.keep(self.db, stale, "topic", "Q7889", False)
        self.assertEqual(sorted(self.bob.ok("GET", "/api/me")["saved"]), ["topic|Q641", "topic|Q90"])

    def test_the_summary_of_comments_sends_their_text_and_nothing_else(self):
        from server import ia, posts
        sent = []
        self.assertEqual(posts.SUMMARY_MIN, 6)                              # plus de cinq commentaires
        with mock.patch.dict(os.environ, {"OPIDIA_AI_KEY": "clef-de-test"}):
            self.assertEqual(self.ana.ok("GET", "/api/me")["ai"], 6)        # l'écran montre le bouton à partir de là
        few = mock.patch.object(posts, "SUMMARY_MIN", 3)                    # la suite se vérifie avec moins de commentaires
        few.start()
        self.addCleanup(few.stop)

        def fake(body, key, timeout=None):
            sent.append(body)
            return {"choices": [{"message": {"content": "  La plupart aiment Paris ; certains la trouvent chère.  "}}]}
        self.error((400, "item"), self.ana.call("POST", "/api/summary", {"kind": "people", "target": "Q90"}))
        self.say(self.ana, "Paris est magnifique")
        self.say(self.bob, "Trop chère pour moi")
        with mock.patch.dict(os.environ, {"OPIDIA_AI_KEY": "clef-de-test"}), mock.patch.object(ia, "_send", fake):
            self.assertTrue(self.ana.ok("GET", "/api/me")["ai"])
            self.error((409, "summary_few"), self.ana.call("POST", "/api/summary", {"kind": "topic", "target": "Q90"}))
            hidden = self.say(self.bob, "Un commentaire retiré")
            self.bob.ok("DELETE", "/api/comments/" + hidden)
            self.error((409, "summary_few"), self.ana.call("POST", "/api/summary", {"kind": "topic", "target": "Q90"}))
            self.say(self.bob, "Les musées valent le voyage")
            got = self.ana.ok("POST", "/api/summary", {"kind": "topic", "target": "Q90"})
            self.assertEqual((got["text"], got["n"]), ("La plupart aiment Paris ; certains la trouvent chère.", 3))
            self.assertEqual(self.bob.ok("POST", "/api/summary", {"kind": "topic", "target": "Q90"})["text"], got["text"])
            self.assertEqual(len(sent), 1)                                  # gardé tant que le fil ne change pas
            whole = json.dumps(sent[0], ensure_ascii=False)
            for text in ("Paris est magnifique", "Trop chère pour moi", "Les musées valent le voyage", "Paris"):
                self.assertIn(text, whole)
            for secret in (self.ana.pseudo, self.bob.pseudo, self.ana.code, self.ana.ip, "clef-de-test", "Un commentaire retiré"):
                self.assertNotIn(secret, whole)
            self.say(self.ana, "Et les parcs aussi")                        # le fil a changé : on redemande
            self.assertEqual(self.ana.ok("POST", "/api/summary", {"kind": "topic", "target": "Q90"})["n"], 4)
            self.assertEqual(len(sent), 2)
            self.ana.ok("POST", "/api/summary?lang=en", {"kind": "topic", "target": "Q90"})     # une autre langue : un autre résumé
            self.assertEqual((len(sent), self.db.summaries.count_documents({})), (3, 2))
        self.say(self.bob, "Encore un mot")                                 # sans clé, ou si l'IA ne répond pas : on le dit
        self.assertFalse(self.ana.ok("GET", "/api/me")["ai"])
        self.error((503, "summary_off"), self.ana.call("POST", "/api/summary", {"kind": "topic", "target": "Q90"}))

    def test_the_summary_of_an_article_is_asked_once_and_sends_only_the_article(self):
        """« En bref » sur un article : le texte lu chez le journal part chez l'IA, rien d'autre ; le résumé est gardé, un refus du journal aussi."""
        from server import ia, posts, press
        link = self.ana.ok("POST", "/api/links", {"url": "https://www.lemonde.fr/article/un-5000.html", "title": "Le tramway arrive en ville"})["id"]
        other = self.bob.ok("POST", "/api/links", {"url": "https://www.lefigaro.fr/article/deux-5000.html", "title": "Un article fermé"})["id"]
        self.error((503, "summary_off"), self.bob.call("POST", "/api/links/%s/brief" % link))          # pas d'IA branchée
        text = "Le tramway roulera au printemps, selon la mairie. " * 12
        page = "<html><head><title>x</title></head><body><nav><p>" + "Un menu qui n'est pas l'article. " * 5 + "</p></nav><article><p>Court.</p><p>" \
            + text + "</p><figure><figcaption><p>" + "Une légende de photo assez longue pour compter. " * 3 + "</p></figcaption></figure><script>var p = '<p>" \
            + "du code, pas du texte. " * 6 + "</p>';</script></article></body></html>"
        self.assertEqual(press.read_text(page), text.strip())
        self.assertEqual(press.read_text("<article><p>" + "Trois lignes seulement, le reste est réservé aux abonnés. " * 2 + "</p></article>"), "")
        sent, read = [], []

        def fake(body, key, timeout=None):
            sent.append(body)
            return {"choices": [{"message": {"content": json.dumps({"resume": "  Le tramway roulera au printemps, selon la mairie.  ", "themes": ["societe"]})}}]}

        def fetch(url):
            read.append(url)
            return {"un-5000": text.strip(), "deux-5000": ""}.get(url.rsplit("/", 1)[1][:-5])
        with mock.patch.dict(os.environ, {"OPIDIA_AI_KEY": "clef-de-test"}), mock.patch.object(ia, "_send", fake), mock.patch.object(press, "article", fetch):
            got = self.bob.ok("POST", "/api/links/%s/brief" % link)
            self.assertEqual((got["text"], got["source"]), ("Le tramway roulera au printemps, selon la mairie.", "lemonde.fr"))
            self.assertEqual(self.ana.ok("POST", "/api/links/%s/brief" % link)["text"], got["text"])
            self.assertEqual((len(sent), len(read)), (1, 1))                    # gardé : ni le journal ni l'IA ne sont redemandés
            said = json.loads(sent[0]["messages"][1]["content"])
            self.assertEqual((sorted(said), said["titre"], said["texte"]), (["texte", "titre"], "Le tramway arrive en ville", text.strip()))
            self.assertNotIn(self.bob.pseudo, json.dumps(sent[0], ensure_ascii=False))
            self.ana.ok("POST", "/api/links/%s/brief?lang=en" % link)           # une autre langue : un autre résumé
            self.assertEqual(len(sent), 2)
            for _ in range(2):          # le journal ne donne pas son article : pas de résumé, et on ne lui redemande pas
                self.assertEqual(self.bob.ok("POST", "/api/links/%s/brief" % other)["text"], "")
            self.assertEqual((len(sent), len(read)), (2, 3))
            self.db.summaries.update_many({"kind": "article"}, {"$set": {"until": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)}})
            self.bob.ok("POST", "/api/links/%s/brief" % link)                   # gardé sept jours, puis effacé : on le récrit
            self.assertEqual(self.db.summaries.count_documents({"kind": "article"}), 1)
            self.assertEqual(len(sent), 3)
            with mock.patch.object(ia, "_send", lambda *a, **k: {"choices": [{"message": {"content": json.dumps({"resume": "", "themes": []})}}]}):
                self.db.summaries.delete_many({})
                self.assertEqual(self.bob.ok("POST", "/api/links/%s/brief" % link)["text"], "")
            self.db.summaries.delete_many({})
            with mock.patch.object(press, "article", lambda url: None):        # le journal ne répond pas : on réessaiera, rien n'est retenu
                self.error((503, "summary_off"), self.bob.call("POST", "/api/links/%s/brief" % link))
            self.assertEqual(self.db.summaries.count_documents({}), 0)
            self.bob.ok("POST", "/api/links/%s/brief" % link)
            self.error((404, "item"), self.bob.call("POST", "/api/links/%s/brief" % ("0" * 24)))
            # dans une communauté, le même article : le même résumé, sans compte, et sans redemander ni au journal ni à l'IA
            from server import communautes
            there, later = "cd" * 12, datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
            self.db.groupes_articles.insert_one({"_id": there, "group": "ab" * 12, "key": "essai", "url": "https://www.lemonde.fr/article/un-5000.html",
                                                 "title": "Le tramway arrive en ville", "source": "lemonde.fr", "until": later})
            calls = (len(sent), len(read))
            self.assertEqual(Person().ok("POST", "/api/groupes/bref/" + there)["text"], "Le tramway roulera au printemps, selon la mairie.")
            self.assertEqual((len(sent), len(read)), calls)
            self.error((404, "article"), Person().call("POST", "/api/groupes/bref/" + "0" * 24))
            self.assertTrue(communautes.is_open())
        kept = self.db.summaries.find_one({"kind": "article"})                  # rangé sous l'adresse de l'article : ni compte, ni lieu
        self.assertEqual(sorted(kept), ["_id", "at", "kind", "text", "themes", "until"])
        self.assertNotIn(link, kept["_id"])

    def shared(self, item, lang=""):
        """La page que lit une messagerie, sans compte : (statut, en-têtes, son code, ses balises og:)."""
        from server.app import Request, handle
        with mock.patch.dict(os.environ, {"OPIDIA_SITE": "https://opidia.org"}):
            status, headers, data = handle(Request("GET", "/api/p/" + item, lang))
        text = data.decode("utf-8")
        return status, dict(headers), text, {k: html.unescape(v) for k, v in re.findall(r'<meta property="og:([a-z_]+)" content="([^"]*)">', text)}

    def test_a_shared_link_says_what_it_is_about(self):
        """Sans compte, une messagerie lit le titre, quelques mots et l'image, et rien de ce que disent les membres."""
        ann = self.person()
        topic = self.db.topics.find_one({"closed": None, "pages.fr.image": {"$regex": "^https://"}, "pages.fr.desc": {"$ne": ""}})
        qid, page = topic["_id"], topic["pages"]["fr"]
        ann.ok("PUT", "/api/topics/%s/rating" % qid, {"value": -10})
        status, headers, text, tags = self.shared(qid)
        self.assertEqual((status, headers["Content-Type"], headers["X-Robots-Tag"]), (200, "text/html; charset=utf-8", "noindex"))
        self.assertEqual((tags["title"], tags["description"], tags["image"]), (topic["titles"]["fr"], page["desc"][0].upper() + page["desc"][1:], page["image"]))
        self.assertNotIn("&#x27;", text)
        self.assertTrue(tags["url"].endswith("/api/p/" + qid))
        self.assertIn('<a href="/app.html#topic/%s">' % qid, text)
        self.assertEqual(text, self.shared(qid)[2])
        self.db.topics.update_one({"_id": qid}, {"$set": {"stats.dist": [9, 9, 9, 9, 9]}})
        self.assertEqual(text, self.shared(qid)[2])                                                    # les notes n'y changent rien
        self.assertEqual(self.shared(qid, "lang=en")[3]["title"], topic["titles"]["en"])
        self.assertTrue(self.shared(qid, "lang=en")[3]["url"].endswith(qid + "?lang=en"))
        # une page sans photo, ou fermée : le logo
        for change in ({"pages.fr.image": ""}, {"pages.fr.image": page["image"], "closed": "foi"}):
            self.db.topics.update_one({"_id": qid}, {"$set": change})
            self.assertTrue(self.shared(qid)[3]["image"].endswith("/apple-touch-icon.png"), change)
        self.db.topics.replace_one({"_id": qid}, topic)
        # une page inconnue s'ouvre quand même
        status, _, text, tags = self.shared("Q999999999999")
        self.assertEqual((status, tags["title"]), (200, "Opidia"))
        self.assertIn('<a href="/app.html#topic/Q999999999999">', text)
        for wrong in ("Q1%22", "abc", "Q1/../me", ""):
            self.assertEqual(self.shared(wrong)[0], 404, wrong)

    def test_a_shared_article_shows_the_paper_and_nobody(self):
        from server import partage
        bea = self.person()
        with mock.patch("server.press.look", lambda url: {"title": 'Le "tram" <b>& la ville</b>', "image": "https://www.lemonde.fr/p.jpg?a=1&b=2"}):
            ref = bea.ok("POST", "/api/links", {"url": "https://www.lemonde.fr/monde/article/2027/01/02/un-lien-a-envoyer_1_3210.html", "section": "culture"})["id"]
        status, headers, text, tags = self.shared(ref)
        self.assertEqual((status, tags["title"], tags["image"]), (200, 'Le "tram" <b>& la ville</b>', "https://www.lemonde.fr/p.jpg?a=1&b=2"))
        self.assertIn("Le Monde", tags["description"])
        self.assertNotIn("<b>", text)
        self.assertNotIn(bea.ok("GET", "/api/me")["account"]["pseudo"], html.unescape(text))
        self.assertIn('<a href="/app.html#link/%s">' % ref, text)
        # le seul script de la page est celui que la règle de sécurité autorise
        script = re.search(r"<script>(.*?)</script>", text)[1]
        self.assertIn("'sha256-%s'" % base64.b64encode(hashlib.sha256(script.encode()).digest()).decode(), headers["Content-Security-Policy"])
        self.assertEqual(headers["Content-Security-Policy"], partage.CSP)
        bea.ok("DELETE", "/api/links/" + ref)                # retiré : son titre ne se lit plus
        self.assertEqual(self.shared(ref)[3]["title"], "Opidia")

    def test_an_article_kept_for_subscribers_has_no_summary(self):
        """Ce que dit la page : réservée aux abonnés, même quand elle en montre le début ; ou gratuite, avec le texte dans sa fiche."""
        from server import press
        text = "Le tramway roulera au printemps, selon la mairie. " * 12
        body, sheet = "<article><p>%s</p></article>" % text, '<script type="application/ld+json">{"@type":"NewsArticle",%s}</script>'
        for closed in ('"isAccessibleForFree":false', '"isAccessibleForFree": "False"', '"isAccessibleForFree":"http://schema.org/False","hasPart":{"isAccessibleForFree":false}',
                       '"isAccessibleForFree":false,"articleBody":"%s"' % text):
            self.assertEqual(press.read_text(sheet % closed + body), "", closed)
        self.assertEqual(press.read_text('<meta itemprop="isAccessibleForFree" content="false">' + body), "")
        for free in ('"isAccessibleForFree":true', '"isAccessibleForFree":"True"', '"isAccessibleForFree":true,"hasPart":{"isAccessibleForFree":false}', '"headline":"x"'):
            self.assertEqual(press.read_text(sheet % free + body), text.strip(), free)
        said = sheet % ('"articleBody":"Il a dit \\"oui\\". <b>%s</b>"' % text)
        self.assertEqual(press.read_text(said), 'Il a dit "oui". ' + text.strip())
        self.assertEqual(press.read_text(said + said), "")                                            # plusieurs fiches : un direct, ou une liste
        self.assertLessEqual(len(press.read_text(sheet % ('"articleBody":"%s"' % ("mot " * 5000)))), press.MAX_TEXT)
        self.assertEqual(press.read_text('"articleBody":"%s\\q"' % text), "")                         # une fiche mal écrite
        # <article> n'entoure que les autres titres : le texte est à côté, s'il y en a assez pour ne pas être un message du journal
        beside = "<article><p>Un autre titre.</p></article><p>%s</p>"
        self.assertEqual(press.read_text(beside % (text + text)), (text + text).strip())
        self.assertEqual(press.read_text(beside % text), "")
        # une page mal fermée se lit quand même, et sans faire attendre la personne qui partage
        self.assertEqual(press.read_text("<article><p>%s<p>%s" % (text, text)), text.strip() + "\n" + text.strip())
        for opened in ("<p>", "<button>", "<article><p>", "<aside><p>", "<", '"articleBody":"'):
            start = time.monotonic()
            press.read_text((opened + "Une phrase assez longue pour compter comme un vrai paragraphe. ") * 8000)
            self.assertLess(time.monotonic() - start, 2, opened)

    def test_the_summary_button_follows_the_paper(self):
        """« tldr » : oui, non, ou pas encore ; lu avec le titre, au partage, puis par fill pour les articles d'avant."""
        from server import bref, ia, press
        text = "<article><p>" + "Le tramway roulera au printemps, selon la mairie. " * 12 + "</p></article>"
        head, shut = '<head><meta property="og:title" content="Un titre"></head>', '<script>{"isAccessibleForFree":false}</script>'
        refs = {}
        for name, page in (("ouvert", head + text), ("abonnes", head + shut + text), ("court", head + "<p>Une vidéo.</p>"), ("panne", None)):
            url = "https://journal.fr/un-article-de-test-" + name
            self.papers[url] = page
            refs[name] = self.person().ok("POST", "/api/links", {"url": url, "title": "Mon titre"})["id"]
        refs["refus"] = self.person().ok("POST", "/api/links", {"url": "https://journal.fr/un-article-de-test-refus", "title": "Mon titre"})["id"]
        def seen():
            return {name: self.bob.ok("GET", "/api/links/" + ref)["tldr"] for name, ref in refs.items()}
        self.assertEqual(seen(), {"ouvert": True, "abonnes": False, "court": False, "panne": None, "refus": False})
        self.assertNotIn("tramway", json.dumps([self.db.links.find_one({"_id": refs["ouvert"]}), self.db.previews.find_one({"title": "Un titre"})], default=str))      # jamais le texte
        ask = lambda: self.bob.ok("POST", "/api/links/tldr")
        asked, answer = [], {}
        def article(url):
            asked.append(url.rsplit("-", 1)[1])
            return answer.get(asked[-1])
        with mock.patch.object(press, "article", article):
            self.assertEqual((ask(), asked), ({"done": {}, "more": False}, []))                       # sans IA, pas de bouton : rien à lire
            with mock.patch.dict(os.environ, {"OPIDIA_AI_KEY": "clef-de-test"}), mock.patch.object(ia, "_send", lambda *a, **k: self.fail("l'IA n'est pas appelée")):
                self.assertEqual((ask(), asked), ({"done": {}, "more": False}, ["panne"]))             # toujours en panne
                ask()
                self.assertEqual(asked, ["panne"])                                                    # une fois par heure
                def later():
                    self.db.links.update_many({}, {"$set": {"tldr_at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=2)}})
                later()
                ask()
                later()
                self.assertEqual(ask(), {"done": {refs["panne"]: False}, "more": False})               # le troisième essai est le dernier
                later()
                ask()
                self.assertEqual(len(asked), bref.TRIES)
                # les articles d'avant cette règle, à la Une et dans une communauté : deux par journal à chaque fois
                self.db.links.update_many({}, {"$unset": {"tldr": "", "tldr_at": "", "tldr_n": ""}})
                there, until = "cd" * 12, datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
                self.db.groupes_articles.insert_one({"_id": there, "group": "ab" * 12, "key": "essai", "url": "https://autre.fr/a-ouvert", "source": "autre.fr", "at": until, "until": until})
                answer.update(ouvert="un texte", abonnes="", court="", panne="", refus="")
                found = [ask(), ask(), ask()]
                self.assertEqual([x["more"] for x in found], [True, True, False])
                self.assertEqual({k: v for x in found for k, v in x["done"].items()}, {ref: name == "ouvert" for name, ref in refs.items()})
                kept = self.db.groupes_articles.find_one({"_id": there})
                self.assertEqual((kept["tldr"], "tldr_at" in kept), (True, False))
                self.assertEqual(seen(), {name: name == "ouvert" for name in refs})
            answer["ouvert"] = ""
            with mock.patch.dict(os.environ, {"OPIDIA_AI_KEY": "clef-de-test"}):                       # le journal s'est fermé depuis : le bouton s'en va
                self.assertEqual(self.bob.ok("POST", "/api/links/%s/brief" % refs["ouvert"])["text"], "")
            self.assertIs(seen()["ouvert"], False)

    def test_search_in_opinions(self):
        from urllib.parse import quote
        from server import posts

        def find(who, q):
            return who.ok("GET", "/api/search?q=" + quote(q))

        def ids(found, shelf):
            return [x["id"] for x in found[shelf]]
        post = self.say(self.ana, "La tour Eiffel est trop éclairée la nuit.")
        other = self.say(self.bob, "Rien à voir avec le reste", "Q7889")
        self.say(self.bob, "Éclairée, oui", parent=post)                 # une réponse n'est pas un post
        link = self.ana.ok("POST", "/api/links", {"url": "https://www.lemonde.fr/article/un-1000.html",
                                                  "title": "Le budget de l'ÉCLAIRAGE public", "topic": "Q7889"})["id"]
        self.say(self.bob, "Un commentaire éclairé sous l'article", link, "link")
        blog = self.bob.ok("POST", "/api/blogs", {"title": "Pourquoi éteindre", "section": "society",
                                                  "text": "Les villes s'eclairent trop. " * 4})["id"]
        seen = find(self.bob, "eclair")                                  # ni majuscules, ni accents
        self.assertEqual((ids(seen, "posts"), ids(seen, "links"), ids(seen, "blogs"), seen["people"]),
                         ([post], [link], [blog], []))
        self.assertEqual((seen["posts"][0]["topic"]["title"], seen["links"][0]["source"], seen["blogs"][0]["title"]),
                         ("Paris", "lemonde.fr", "Pourquoi éteindre"))
        self.assertEqual(ids(find(self.bob, "  NUIT   tour "), "posts"), [post])      # tous les mots, dans n'importe quel ordre
        self.assertEqual(ids(find(self.bob, "tour jour"), "posts"), [])
        self.assertEqual(ids(find(self.ana, "lemonde"), "links"), [link])             # le journal
        self.assertEqual(ids(find(self.ana, "paris"), "posts"), [post])               # le nom du sujet
        seen = find(self.ana, "jeu video")
        self.assertEqual((ids(seen, "posts"), ids(seen, "links")), ([other], [link]))
        self.assertEqual([p["pseudo"] for p in find(self.ana, self.bob.pseudo.upper())["people"]], [self.bob.pseudo])
        self.assertEqual(sorted(find(self.ana, self.bob.pseudo)["people"][0]), ["age", "country", "pioneer", "pseudo", "sex"])
        empty = {"people": [], "links": [], "posts": [], "blogs": []}
        # un seul rayon demandé : lui seul répond, avec plus de réponses ; un rayon inconnu ne change rien
        for shelf, right in (("links", [link]), ("posts", [post]), ("blogs", [blog])):
            only = self.bob.ok("GET", "/api/search?q=eclair&in=" + shelf)
            self.assertEqual((ids(only, shelf), {k: v for k, v in only.items() if k != shelf}),
                             (right, {k: v for k, v in empty.items() if k != shelf}), shelf)
        self.assertEqual(self.bob.ok("GET", "/api/search?q=eclair&in=people"), find(self.bob, "eclair"))
        self.assertGreater(posts.SEARCH_ONE, posts.SEARCH_EACH)
        for q in ("", "a", "é l", ".*", "(", "[a-z]+", "\\", "$where", "zzqxjv"):   # rien n'est lu comme une commande
            self.assertEqual(find(self.ana, q), empty, q)
        self.assertEqual(self.ana.ok("GET", "/api/search"), empty)
        kept, posts.MAX_SEARCHES = posts.MAX_SEARCHES, 2                 # une limite par compte, pas pour tous
        try:
            eve = self.person()
            for _ in range(2):
                eve.ok("GET", "/api/search?q=eclair")
            self.error((429, "search_busy"), eve.call("GET", "/api/search?q=eclair"))
            self.assertEqual(eve.ok("GET", "/api/search?q="), empty)     # une demande vide ne lit rien : elle ne compte pas
        finally:
            posts.MAX_SEARCHES = kept
        self.assertEqual(ids(find(self.bob, "eclair"), "blogs"), [blog])
        self.ana.ok("DELETE", "/api/comments/" + post)                   # supprimé : introuvable
        self.assertEqual(ids(find(self.bob, "eclair"), "posts"), [])
        self.error((401, "sign_in"), Person().call("GET", "/api/search?q=paris"))

    def test_dangerous_or_private_addresses_are_refused(self):
        for url in ("javascript:alert(1)", "data:text/html,x", "ftp://a.fr/x", "http://localhost/x",
                    "http://192.168.1.1/x", "https://user:pw@a.fr/", "https://a.fr:8080/x", "bonjour",
                    "", None, "https://a.fr/\"onclick=x", "https://[::1"):
            self.error((400, "url"), self.ana.call("POST", "/api/links", {"url": url, "title": "T"}))

    def test_only_articles_from_listed_media_can_be_shared(self):
        balance = self.ana.ok("GET", "/api/balance")["articles"]
        for url in ("https://www.youtube.com/watch?v=123456", "https://t.co/abc123", "https://notlemonde.fr/un-article-de-presse-1000",
                    "https://lemonde.fr.exemple.com/un-article-de-presse-1000", "https://blogs.mediapart.fr/x/un-texte-tres-personnel-1000",
                    "https://ar.le360.ma/un-article-de-presse-1000"):              # la liste ne donne que fr.le360.ma
            for path in ("/api/preview", "/api/links"):
                self.error((400, "not_listed"), self.ana.call("POST", path, {"url": url, "title": "T"}))
        for url in ("https://www.lemonde.fr", "https://www.lemonde.fr/politique/", "https://www.lefigaro.fr/flash-actu/", "https://hespress.com/politique",
                    "https://www.europe1.fr/politique?p=2"):
            for path in ("/api/preview", "/api/links"):
                self.error((400, "not_article"), self.ana.call("POST", path, {"url": url, "title": "T"}))
        self.assertEqual((self.db.links.count_documents({}), self.ana.ok("GET", "/api/balance")["articles"]), (0, balance))
        for n, url in enumerate(("https://www.lemonde.fr/politique/article/2026/12/26/un-titre_1000_1.html", "https://sport.lemonde.fr/un-titre-de-quatre-mots",
                                 "https://m.bbc.co.uk/news/articles/c4g123abc", "https://fr.hibapress.ma/news-281295.html")):
            who = self.person()
            self.assertEqual(who.call("POST", "/api/links", {"url": url, "title": "Titre %d" % n})[0], 200, url)

    def test_the_list_of_media_is_shown_and_well_formed(self):
        from server import medias
        from tools.medias import LANDS, LEFT_OUT, MORE
        shown = self.bob.ok("GET", "/api/medias")["items"]
        self.assertGreater(len(shown), 1500)
        self.assertFalse(LEFT_OUT & set(medias.SITES))
        with open(MORE, encoding="utf-8") as more:                                  # les ajouts sont tous repris
            self.assertEqual([x for x in more if not x.startswith("#") and x.split("|")[2].split()[0] not in medias.SITES], [])
        self.assertEqual(len({m[2] for m in shown}), len(shown))                    # une ligne par site
        for country, name, site in shown:
            self.assertIn(country, LANDS)
            self.assertTrue(name and medias.listed(site), site)
        self.error((401, "sign_in"), Person().call("GET", "/api/medias"))
        for path, good in (("health_science/article/bk2wuc7smx", True), ("r/4mmo1v", True), ("covid19", False), ("top10", False), ("24heures", False), ("web3/news", False)):
            self.assertIs(medias.article("https://a.fr/" + path), good, path)         # les codes courts, et pas les rubriques

    def test_a_link_shared_before_the_list_leaves_the_front_page_only(self):
        """Il reste sur la page de son sujet, dans son propre écran et chez la personne qui l'a partagé."""
        good, other = self.article(1, 9, source="lemonde.fr"), self.article(2, 30, source="youtube.com")
        self.db.links.update_one({"_id": other}, {"$set": {"topic": "Q90", "account": self.db.accounts.find_one({"pseudo": self.ana.pseudo})["_id"]}})
        for sort in ("top", "recent"):
            self.assertEqual([x["id"] for x in self.front(sort=sort)["items"]], [good], sort)
        self.assertEqual(self.front()["ranked"], 1)
        self.assertEqual([p["id"] for p in self.bob.ok("GET", "/api/papers")["known"]], ["lemonde.fr"])
        self.bob.ok("PUT", "/api/papers", {"papers": ["youtube.com", "lemonde.fr"]})
        self.assertEqual([x["id"] for x in self.front(sort="mine")["items"]], [good])
        self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/links?topic=Q90")["items"]], [other])
        self.assertEqual(self.bob.ok("GET", "/api/links/" + other)["id"], other)
        self.assertIn(other, json.dumps(self.bob.ok("GET", "/api/people/" + self.ana.pseudo)))

    def test_title_and_photo_come_from_the_newspaper(self):
        url = "https://www.journal.fr/monde/un-titre-dans-l-adresse_123456.html"
        self.papers[url] = ("<head><title>x</title><meta property='og:title' content='Le vrai &quot;titre&quot;'>"
                            '<meta content="/photo.jpg?a=1&amp;b=2" property="og:image"></head>')
        seen = self.ana.ok("POST", "/api/preview", {"url": url + "?utm_source=x"})
        photo = "https://www.journal.fr/photo.jpg?a=1&b=2"
        self.assertEqual(seen, {"known": None, "title": 'Le vrai "titre"', "image": photo,
                                "source": "journal.fr", "guess": "", "section": "politics"})
        item = self.ana.ok("POST", "/api/links", {"url": url, "title": "Un faux titre"})["id"]
        shown = self.bob.ok("GET", "/api/links/" + item)
        self.assertEqual((shown["title"], shown["image"], shown["typed"]), ('Le vrai "titre"', photo, False))
        self.assertEqual(self.bob.ok("POST", "/api/preview", {"url": url}), {"known": item})

    def test_a_newspaper_that_refuses_robots(self):
        url = "https://journal.fr/afrique/soudan-des-frappes-a-la-frontiere-avec-l-ethiopie_6822230_3212.html"
        for page in (None, "<head><title>Client Challenge</title></head>"):
            self.papers[url] = page
            self.assertEqual(self.ana.ok("POST", "/api/preview", {"url": url}), {
                "known": None, "title": "", "image": "", "source": "journal.fr",
                "guess": "Soudan des frappes a la frontiere avec l'ethiopie", "section": "politics"})
        self.error((400, "title_empty"), self.ana.call("POST", "/api/links", {"url": url, "title": ""}))
        item = self.ana.ok("POST", "/api/links", {"url": url, "title": "Soudan : des frappes"})["id"]
        shown = self.bob.ok("GET", "/api/links/" + item)
        self.assertEqual((shown["title"], shown["image"]), ("Soudan : des frappes", ""))
        # ce titre vient de la personne, pas du journal : chaque écran qui montre l'article le sait
        self.assertTrue(shown["typed"])
        self.assertTrue(self.bob.ok("GET", "/api/links")["items"][0]["typed"])
        self.assertTrue(self.bob.ok("GET", "/api/search?q=soudan")["links"][0]["typed"])

    def test_a_page_the_newspaper_does_not_have_is_refused(self):
        """Inventer une adresse chez un vrai journal ne suffit pas à lui faire dire n'importe quoi."""
        url = "https://www.journal.fr/politique/le-president-demissionne_1.html"
        self.papers[url] = 404
        self.error((400, "link_missing"), self.ana.call("POST", "/api/preview", {"url": url}))
        self.error((400, "link_missing"), self.ana.call("POST", "/api/links", {"url": url, "title": "Le président démissionne"}))
        self.assertEqual(self.db.links.count_documents({}), 0)
        self.assertEqual(self.ana.ok("GET", "/api/balance")["articles"], 9)      # rien n'est retiré de son solde
        kept = self.db.previews.find_one({})                                    # gardé dix minutes, pas un jour
        self.assertLess(kept["expires_at"] - datetime.datetime.now(datetime.timezone.utc), datetime.timedelta(minutes=11))
        self.db.previews.delete_many({})
        self.papers[url] = '<meta property="og:title" content="Paru à l\'instant">'       # l'article vient de paraître
        item = self.ana.ok("POST", "/api/links", {"url": url})["id"]
        shown = self.bob.ok("GET", "/api/links/" + item)
        self.assertEqual((shown["title"], shown["typed"]), ("Paru à l'instant", False))

    def test_a_photo_missed_by_accident_is_asked_again(self):
        """Le journal ne répondait pas au moment du partage : l'article ne reste pas sans photo pour toujours."""
        url, photo = "https://journal.fr/un-article-de-test", "https://journal.fr/a.jpg"
        self.papers[url] = None
        item = self.ana.ok("POST", "/api/links", {"url": url, "title": "Mon titre"})["id"]
        again = lambda: self.bob.ok("POST", "/api/links/%s/photo" % item)
        self.assertTrue(self.bob.ok("GET", "/api/links")["items"][0]["silent"])
        self.assertEqual(again(), {"image": "", "title": "Mon titre", "original": "", "typed": True, "tldr": None})          # toujours en panne
        self.papers[url] = '<meta property="og:title" content="Le vrai titre"><meta property="og:image" content="%s">' % photo
        self.assertEqual(again()["image"], "")                                                # une fois par heure au plus
        self.db.limits.delete_many({})
        self.assertEqual(again(), {"image": photo, "title": "Le vrai titre", "original": "", "typed": False, "tldr": False})
        shown = self.ana.ok("GET", "/api/links/" + item)
        self.assertEqual((shown["image"], shown["title"], shown["silent"]), (photo, "Le vrai titre", False))

    def test_a_refusal_is_not_asked_again(self):
        from server import press
        url = "https://journal.fr/un-article-reserve-aux-lecteurs"                              # absent de self.papers : réponse 403
        item = self.ana.ok("POST", "/api/links", {"url": url, "title": "Mon titre"})["id"]
        self.assertFalse(self.bob.ok("GET", "/api/links/" + item)["silent"])
        self.db.links.update_one({"_id": item}, {"$unset": {"silent": "", "looks": ""}})                     # un article d'avant cette règle : on demande une fois
        self.db.previews.delete_many({})
        self.assertTrue(self.bob.ok("GET", "/api/links/" + item)["silent"])
        self.bob.ok("POST", "/api/links/%s/photo" % item)
        self.assertFalse(self.bob.ok("GET", "/api/links/" + item)["silent"])
        self.db.limits.delete_many({})
        self.db.previews.delete_many({})
        press.fetch = lambda asked: self.fail("ne devait pas être redemandé")
        self.assertEqual(self.bob.ok("POST", "/api/links/%s/photo" % item), {"image": "", "title": "Mon titre", "original": "", "typed": True, "tldr": False})

    def test_a_photo_that_comes_later_is_found(self):
        """La page s'ouvre, sans photo encore : on la relit deux fois au plus, sans rien changer d'autre."""
        url, photo = "https://journal.fr/un-article-tout-juste-paru", "https://journal.fr/a.jpg"
        self.papers[url] = '<meta property="og:title" content="Titre du journal">'
        item = self.ana.ok("POST", "/api/links", {"url": url})["id"]
        kept = self.db.previews.find_one({})["expires_at"] - datetime.datetime.now(datetime.timezone.utc)
        self.assertTrue(datetime.timedelta(minutes=25) < kept <= datetime.timedelta(minutes=30))
        def again():
            self.db.limits.delete_many({})
            return self.bob.ok("POST", "/api/links/%s/photo" % item)
        looks = lambda: self.db.links.find_one({"_id": item})["looks"]
        self.assertEqual((again()["image"], looks()), ("", 0))                                  # la première lecture est encore gardée : elle ne compte pas
        self.db.previews.update_many({}, {"$set": {"expires_at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=1)}})
        self.papers[url] = '<meta property="og:title" content="Titre changé depuis"><meta property="og:image" content="%s">' % photo
        self.assertEqual(again(), {"image": photo, "title": "Titre du journal", "original": "", "typed": False, "tldr": False})
        other = "https://journal.fr/un-article-qui-reste-sans-photo"
        self.papers[other] = '<meta property="og:title" content="Sans photo">'
        item = self.bob.ok("POST", "/api/links", {"url": other})["id"]
        for expected in (1, 2, 2):
            self.db.previews.delete_many({})
            again()
            self.assertEqual(looks(), expected)
        self.assertFalse(self.bob.ok("GET", "/api/links/" + item)["silent"])

    def test_a_page_is_read_once(self):
        calls = []
        real = self.read_paper
        from server import press
        press.fetch = lambda url: calls.append(url) or real(url)
        url = "https://journal.fr/un-article-de-test"
        self.papers[url] = '<meta property="og:title" content="T">'
        for who in (self.ana, self.bob):
            who.ok("POST", "/api/preview", {"url": url})
        self.ana.ok("POST", "/api/links", {"url": url})
        self.assertEqual(len(calls), 1)

    def test_a_topic_can_be_added_later_to_an_article(self):
        url = "https://www.lemonde.fr/afrique/article/2026/12/16/un-article-sans-photo_1.html"      # ce journal refuse : ni titre, ni photo
        item = self.ana.ok("POST", "/api/links", {"url": url, "title": "Un article sans photo", "section": "politics"})["id"]
        self.assertIsNone(self.ana.ok("GET", "/api/links/" + item)["topic"])
        self.db.topics.update_one({"_id": "Q90"}, {"$set": {"pages.fr.image": "https://upload.wikimedia.org/a.jpg", "pages.fr.file": "A.jpg"}})
        self.error((403, "not_yours"), self.bob.call("PUT", "/api/links/" + item, {"topic": "Q90"}))
        for wrong in (None, "", "Q0", "Q999999", 90, {"$ne": None}):
            self.assertIn(self.ana.call("PUT", "/api/links/" + item, {"topic": wrong})[0], (400, 404), wrong)
        self.say(self.bob, "Bon article", item, "link")                  # commenté : il ne peut plus être supprimé, mais il peut recevoir un sujet
        seen = self.ana.ok("PUT", "/api/links/" + item, {"topic": "Q90"})
        self.assertEqual((seen["topic"], seen["image"], seen["section"]),          # l'image du sujet reste celle du sujet : jamais celle de l'article
                         ({"id": "Q90", "title": "Paris", "image": "https://upload.wikimedia.org/a.jpg"}, "", "politics"))
        self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/links?topic=Q90")["items"]], [item])
        self.assertEqual(self.ana.ok("PUT", "/api/links/" + item, {"topic": "Q7889"})["topic"]["title"], "Paris")      # une seule fois

    def article(self, n, up=0, down=0, source="a%d.fr", title="Titre numéro %d", ago=0, pushed=0):
        """Un article partagé il y a `ago` heures, avec ses ▲ et ses ▼ donnés il y a `pushed` heures (par des comptes qui n'existent pas)."""
        clock = datetime.datetime.now(datetime.timezone.utc)
        item = "%024x" % n
        self.db.links.insert_one({"_id": item, "key": "k%d" % n, "url": "https://a.fr/%d" % n, "title": title % n if "%" in title else title,
                                  "source": source % n if "%" in source else source, "topic": None, "section": "sports", "account": None,
                                  "at": clock - datetime.timedelta(hours=ago, seconds=n), "up": up, "down": down, "score": up - down, "comments": 0,
                                  "hidden": False})
        if up + down:
            self.db.pushes.insert_many([{"account": "x%d" % k, "item": item, "value": 1 if k < up else -1,
                                         "at": clock - datetime.timedelta(hours=pushed)} for k in range(up + down)])
        return item

    def front(self, who=None, sort="top", page=0):
        return (who or self.bob).ok("GET", "/api/links?sort=%s&page=%d" % (sort, page))

    def test_the_front_page_ranks_by_support_and_not_by_audience(self):
        a, b, c, d = (self.article(n, up, down) for n, (up, down) in enumerate(((100, 40), (45, 5), (5, 0), (500, 400)), 1))
        front = self.front()
        self.assertEqual([(x["id"], x["une"]["score"], x["rank"], x["score"]) for x in front["items"]],
                         [(b, 67, 1, 40), (a, 40, 2, 60), (c, 33, 3, 5), (d, 11, 4, 100)])
        self.assertEqual(front["ranked"], 4)
        self.assertEqual((front["items"][0]["up"], front["items"][0]["down"]), (45, 5))            # le solde se lit en entier
        self.assertEqual(front["items"][0]["une"], {"up": 45, "down": 5, "score": 67, "in": True})
        self.assertEqual([x["id"] for x in self.front(self.ana)["items"]], [b, a, c, d])            # la même pour tous
        self.assertEqual(self.bob.ok("GET", "/api/balance")["rules"]["une"],                        # les règles que l'app écrit
                         {"hours": 72, "enough": 5, "weight": 10, "first": 5, "per_paper": 2, "one_in": 5})

    def test_five_people_and_more_support_than_not_to_enter_the_front_page(self):
        four, even, against = self.article(1, 4), self.article(2, 3, 3), self.article(3, 2, 5)
        self.assertEqual(([x["id"] for x in self.front()["items"]], self.front()["ranked"]), ([four], 0))          # pas encore de classement : les récents
        self.assertIsNone(self.front()["items"][0]["rank"])
        self.assertEqual({x["id"] for x in self.front(sort="recent")["items"]}, {four, even, against})             # rien ne disparaît
        seen = self.bob.ok("PUT", "/api/push", {"kind": "link", "id": four, "value": 1})
        self.assertEqual((seen["score"], seen["une"]), (5, {"up": 5, "down": 0, "score": 33, "in": True}))
        self.assertEqual((self.front()["items"][0]["rank"], self.front()["ranked"]), (1, 1))
        self.bob.ok("PUT", "/api/push", {"kind": "link", "id": four, "value": 0})                                   # il annule : l'article ressort
        self.assertEqual(self.front()["ranked"], 0)
        self.bob.ok("PUT", "/api/push", {"kind": "link", "id": four, "value": -1})                                  # un ▼ compte comme participant
        self.assertEqual(self.front()["items"][0]["une"], {"up": 4, "down": 1, "score": 20, "in": True})

    def test_only_the_last_three_days_count_on_the_front_page(self):
        before, now_ = self.article(1, 50, pushed=73), self.article(2, 5, ago=400)
        front = self.front()["items"]
        self.assertEqual([(x["id"], x["rank"]) for x in front], [(now_, 1), (before, None)])       # un vieil article redevient lu ; l'autre a fait son temps
        self.assertEqual((front[1]["score"], front[1]["une"]["up"]), (50, 0))                      # son solde, lui, ne bouge pas

    def test_a_newspaper_takes_two_of_the_five_first_places(self):
        same = [self.article(n, 30 - n, source="lemonde.fr") for n in range(1, 5)]
        other = [self.article(n, 10, source="b%d.fr") for n in range(5, 8)]
        front = [x["id"] for x in self.front()["items"]]
        self.assertEqual(front, same[:2] + other + same[2:])
        self.assertEqual([x["rank"] for x in self.front()["items"]], [1, 2, 3, 4, 5, 6, 7])
        self.db.links.delete_many({"_id": {"$in": other}})                                          # un seul journal : la place n'est pas perdue
        self.assertEqual([x["id"] for x in self.front()["items"]], same)

    def test_one_place_in_five_goes_to_an_article_nobody_has_seen(self):
        from server import une
        ranked = [self.article(n, 40 - n) for n in range(1, 13)]
        fresh = [self.article(n, ago=10) for n in range(20, 30)]
        self.article(40, ago=80), self.article(41, 3, 3, ago=10)                                    # trop ancien ; déjà jugé
        front = self.front()["items"]
        found = [i for i, x in enumerate(front) if x["found"]]
        self.assertEqual(found, [4, 9, 14, 19])
        self.assertTrue({front[i]["id"] for i in found} <= set(fresh))
        self.assertEqual([x["id"] for x in front if x["rank"]], ranked)
        self.assertEqual(len({x["id"] for x in front}), len(front))                                 # jamais deux fois le même
        self.assertEqual([x["id"] for x in front], [x["id"] for x in self.front(self.ana)["items"]])
        items = [{"_id": "%d" % n, "at": une.now(), "up": 0, "down": 0} for n in range(40)]
        real, firsts = une.now, set()
        try:
            for hour in range(30):
                une.now = lambda: real() + datetime.timedelta(hours=hour)      # noqa: B023
                firsts.add(une.draw(items)[0]["_id"])
        finally:
            une.now = real
        self.assertGreater(len(firsts), 10)                                                         # d'heure en heure, le tirage change

    def test_the_same_event_in_two_newspapers_is_one_story(self):
        title = "Le Sénat adopte la réforme des transports publics"
        main = self.article(1, 12, source="lemonde.fr", title=title)
        copy = self.article(2, 6, source="lefigaro.fr", title="Réforme des transports publics : le Sénat adopte le texte")
        late = self.article(3, source="liberation.fr", title=title + ", selon l'AFP", ago=5)
        apart = [self.article(4, source="ouest-france.fr", title="Le Sénat rejette la réforme des transports publics"),
                 self.article(5, source="lesechos.fr", title="Le Sénat n'adopte pas la réforme des transports publics"),
                 self.article(6, source="lemonde.fr", title=title + " en première lecture"), self.article(7, source="la-croix.com", title=title, ago=90)]
        front = self.front()["items"]
        self.assertEqual(front[0]["id"], main)
        self.assertEqual({x["source"] for x in front[0]["also"]}, {"liberation.fr", "lefigaro.fr"})
        self.assertNotIn(copy, [x["id"] for x in front])
        self.assertNotIn(late, [x["id"] for x in front])
        self.assertTrue(set(apart) <= {x["id"] for x in front})
        self.assertIn(late, [x["id"] for x in self.front(sort="recent")["items"]])                  # il garde sa place ailleurs

    def test_the_front_page_goes_on_with_the_older_articles(self):
        from server import une
        real, une.LATEST = une.LATEST, 20
        try:
            ranked = [self.article(n, 9, ago=200) for n in range(1, 4)]
            for n in range(10, 80):
                self.article(n, ago=n)
            pages = [self.front(page=p) for p in range(4)]
        finally:
            une.LATEST = real
        ids = [x["id"] for p in pages for x in p["items"]]
        self.assertEqual((len(ids), len(set(ids)), [p["more"] for p in pages]), (73, 73, [True, True, False, False]))
        self.assertEqual(ids[:3], ranked)

    def test_the_articles_of_a_topic_follow_the_same_score(self):
        for n, (up, down) in enumerate(((100, 40), (45, 5), (0, 0), (0, 4)), 1):
            self.article(n, up, down, pushed=900)
        self.db.links.update_many({}, {"$set": {"topic": "Q90"}})
        self.assertEqual([x["id"][-1] for x in self.bob.ok("GET", "/api/links?topic=Q90")["items"]], ["2", "1", "3", "4"])

    def test_a_report_is_kept_and_hides_nothing(self):
        """Pas de masquage après un signalement pour le moment."""
        item = self.say(self.ana, "Insulte")
        for _ in range(3):
            self.bob.ok("POST", "/api/report", {"kind": "comment", "id": item})
        for who in (self.person(), self.person()):
            who.ok("POST", "/api/report", {"kind": "comment", "id": item})
        self.assertEqual(self.db.reports.count_documents({"item": item}), 3)          # une fois par personne
        self.assertEqual(len(self.bob.ok("GET", "/api/topics/Q90/comments")["items"]), 1)

    def test_posts_are_the_short_opinions_on_topics(self):
        one = self.say(self.ana, "Sur Paris")
        link = self.ana.ok("POST", "/api/links", {"url": "https://a.fr/article-1000", "title": "Article"})["id"]
        long = self.write(self.ana)[1]["id"]
        self.say(self.bob, "Réponse", parent=one)
        self.say(self.bob, "Sous l'article", link, "link")
        self.say(self.bob, "Sous le texte long", long, "blog")
        two = self.say(self.bob, "Aussi sur Paris")
        seen = self.bob.ok("GET", "/api/feed")["items"]
        self.assertEqual([i["id"] for i in seen], [two, one])        # ni la presse, ni les textes longs
        self.assertEqual((seen[1]["topic"]["title"], seen[1]["comments"]), ("Paris", 1))
        self.assertTrue(seen[1]["topic"]["image"].startswith("https://"))
        self.bob.ok("PUT", "/api/push", {"kind": "comment", "id": one, "value": 1})
        self.assertEqual([i["id"] for i in self.bob.ok("GET", "/api/feed?sort=top")["items"]], [one, two])

    def write(self, who, title="Mon titre", text="Un texte long.", section="places"):
        return who.call("POST", "/api/blogs", {"title": title, "text": text, "section": section})

    def test_long_posts(self):
        text = "Premier paragraphe.\n\nDeuxième paragraphe. " + "mot " * 400
        item = self.write(self.ana, "  Une   idée ", text)[1]["id"]
        seen = self.bob.ok("GET", "/api/blogs")["items"]
        self.assertEqual((len(seen), seen[0]["type"], seen[0]["title"], seen[0]["section"], seen[0]["comments"]),
                         (1, "blog", "Une idée", "places", 0))
        self.assertTrue(len(seen[0]["text"]) <= 281 and seen[0]["text"].endswith("mot…"))      # le début seulement
        self.assertEqual(seen[0]["minutes"], 1)
        whole = self.bob.ok("GET", "/api/blogs/" + item)
        self.assertEqual((whole["text"], whole["author"]["pseudo"], whole["mine"], whole["deleted"]),
                         (text.strip(), self.ana.pseudo, False, False))
        self.say(self.bob, "Bien vu", item, "blog")
        self.assertEqual(self.bob.ok("GET", "/api/blogs/%s/comments" % item)["items"][0]["text"], "Bien vu")
        self.assertEqual(self.bob.ok("GET", "/api/blogs")["items"][0]["comments"], 1)
        push = {"kind": "blog", "id": item, "value": 1}
        self.assertEqual(self.bob.ok("PUT", "/api/push", push), {"up": 1, "down": 0, "score": 1, "my": 1})
        self.error((403, "own_item"), self.ana.call("PUT", "/api/push", push))
        other = self.write(self.bob, "Autre", "Plus récent", "culture")[1]["id"]
        self.assertEqual([i["id"] for i in self.bob.ok("GET", "/api/blogs")["items"]], [other, item])
        self.assertEqual([i["id"] for i in self.bob.ok("GET", "/api/blogs?sort=top")["items"]], [item, other])
        mine = self.ana.ok("GET", "/api/people/" + self.ana.pseudo)
        self.assertEqual(([i["type"] for i in mine["items"]], mine["pushed"]), (["blog"], 1))
        his = self.ana.ok("GET", "/api/people/" + self.bob.pseudo)["items"]
        self.assertEqual([(i["type"], i.get("blog")) for i in his], [("blog", None), ("comment", item)])

    def test_long_post_rules(self):
        for body, code in ((dict(title=""), "heading_empty"), (dict(title="x" * 121), "heading_long"),
                           (dict(text="  "), "text_empty"), (dict(text="x" * 10001), "text_long"),
                           (dict(section="nulle part"), "section"), (dict(section=None), "section")):
            self.error((400, code), self.ana.call("POST", "/api/blogs", dict(
                {"title": "Titre", "text": "Texte", "section": "places"}, **body)))
        self.assertEqual(self.write(self.ana, text="é" * 10000)[0], 200)       # 10 000 signes, accents compris
        self.error((404, "item"), self.ana.call("GET", "/api/blogs/" + "0" * 24))
        self.error((400, "item"), self.ana.call("PUT", "/api/push", {"kind": "page", "id": "x", "value": 1}))
        self.error((400, "item"), self.ana.call("POST", "/api/report", {"kind": ["blog"], "id": "x"}))

    def test_a_deleted_long_post_leaves_what_others_wrote_under_it(self):
        alone = self.write(self.ana, "Seul", "Texte", "culture")[1]["id"]
        item = self.write(self.ana)[1]["id"]
        self.say(self.bob, "Je commente", item, "blog")
        self.error((403, "not_yours"), self.bob.call("DELETE", "/api/blogs/" + item))
        self.assertEqual(self.ana.ok("GET", "/api/balance")["blogs"], 7)
        self.ana.ok("DELETE", "/api/blogs/" + alone)
        self.ana.ok("DELETE", "/api/blogs/" + item)
        self.assertEqual(self.ana.ok("GET", "/api/balance")["blogs"], 9)        # supprimer rend le solde
        self.assertEqual(self.bob.ok("GET", "/api/blogs")["items"], [])
        self.error((404, "item"), self.bob.call("GET", "/api/blogs/" + alone))        # jamais commenté : il ne reste rien
        gone = self.bob.ok("GET", "/api/blogs/" + item)
        self.assertEqual((gone["deleted"], gone["title"], gone["text"], gone["author"]["pseudo"]),
                         (True, "", "", None))
        self.assertEqual(len(self.bob.ok("GET", "/api/blogs/%s/comments" % item)["items"]), 1)
        self.error((404, "item"), self.bob.call("POST", "/api/comments", {
            "kind": "blog", "target": item, "text": "Encore"}))
        self.assertNotIn("Un texte long.", str(list(self.db.blogs.find())))

    def test_reports_do_not_hide_a_long_post(self):
        item = self.write(self.ana)[1]["id"]
        for who in (self.bob, self.person(), self.person()):
            who.ok("POST", "/api/report", {"kind": "blog", "id": item})
        self.assertEqual([i["id"] for i in self.bob.ok("GET", "/api/blogs")["items"]], [item])
        self.bob.ok("GET", "/api/blogs/" + item)

    def test_what_three_reports_had_hidden_comes_back_once(self):
        """L'ancienne règle (trois signalements masquaient) a pu masquer des choses en ligne : elles réapparaissent."""
        from server import posts
        note = self.say(self.ana, "masqué par l'ancienne règle")
        blog = self.write(self.ana)[1]["id"]
        self.db.comments.update_one({"_id": note}, {"$set": {"hidden": True}})
        self.db.blogs.update_one({"_id": blog}, {"$set": {"hidden": True}})
        self.db.meta.delete_one({"_id": "reports"})
        self.assertNotIn(note, [i["id"] for i in self.bob.ok("GET", "/api/feed")["items"]])
        posts.migrate(self.db)
        self.assertIn(note, [i["id"] for i in self.bob.ok("GET", "/api/feed")["items"]])
        self.assertEqual([i["id"] for i in self.bob.ok("GET", "/api/blogs")["items"]], [blog])
        self.db.comments.update_one({"_id": note}, {"$set": {"hidden": True}})      # la règle qui viendra
        posts.migrate(self.db)                                                      # n'est pas défaite
        self.assertNotIn(note, [i["id"] for i in self.bob.ok("GET", "/api/feed")["items"]])

    def test_pages_of_the_feed(self):
        moment = datetime.datetime.now(datetime.timezone.utc)
        self.say(self.ana, "modèle")
        model = self.db.comments.find_one()
        self.db.comments.insert_many([dict(model, _id="%024x" % i, text=str(i),
                                           at=moment - datetime.timedelta(minutes=i + 1)) for i in range(64)])
        pages = [self.bob.ok("GET", "/api/feed?page=%d" % i) for i in range(3)]
        self.assertEqual([(len(p["items"]), p["more"]) for p in pages], [(30, True), (30, True), (5, False)])
        self.assertEqual(len({i["id"] for p in pages for i in p["items"]}), 65)

    def test_profile_shows_the_average_only_from_twenty_ratings(self):
        ids = [t["_id"] for t in self.db.topics.find().limit(20)]
        for qid in ids[:19]:
            self.ana.ok("PUT", "/api/topics/%s/rating" % qid, {"value": 3})
        address = "/api/people/" + self.ana.pseudo
        seen = self.bob.ok("GET", address)
        self.assertEqual((seen["ratings"], seen["avg"], seen["me"]), (19, None, False))
        self.ana.ok("PUT", "/api/topics/%s/rating" % ids[19], {"value": 3})
        self.assertEqual(self.ana.ok("GET", address)["avg"], 3.0)
        self.assertFalse([key for key in seen if "birth" in key])
        self.error((404, "profile"), self.bob.call("GET", "/api/people/personne"))

    def test_deleting_an_account_erases_everything_about_the_person(self):
        self.ana.ok("PUT", "/api/topics/Q90/rating", {"value": 10})
        self.bob.ok("PUT", "/api/topics/Q90/rating", {"value": 3})
        mine = self.say(self.ana, "Mon texte")
        his = self.say(self.bob, "Le sien")
        self.say(self.bob, "Réponse", parent=mine)
        self.ana.ok("PUT", "/api/push", {"kind": "comment", "id": his, "value": 1})
        link = self.ana.ok("POST", "/api/links", {"url": "https://a.fr/article-1000", "title": "T"})["id"]
        long = self.write(self.ana, text="Ma réflexion")[1]["id"]
        self.say(self.bob, "Sous son texte", long, "blog")
        theirs = self.write(self.bob, section="culture")[1]["id"]
        self.ana.ok("PUT", "/api/push", {"kind": "blog", "id": theirs, "value": 1})
        self.ana.ok("PUT", "/api/voice", {"section": "places", "to": self.bob.pseudo})
        self.bob.ok("PUT", "/api/voice", {"section": "places", "to": self.ana.pseudo})
        person = self.db.accounts.find_one({"pseudo": self.ana.pseudo})["_id"]
        self.ana.ok("DELETE", "/api/me")
        self.error((401, "sign_in"), self.ana.call("GET", "/api/rank"))
        self.error((404, "code_unknown"), Person().call("POST", "/api/session", {"code": self.ana.code}))
        for name in self.db.list_collection_names():
            if name != "limits":
                self.assertNotIn(person, str(list(self.db[name].find())), name)
        topic = self.bob.ok("GET", "/api/topics/Q90")
        self.assertEqual((topic["n"], topic["score"]), (1, 3))
        self.assertIsNone(self.bob.ok("GET", "/api/links/" + link)["author"]["pseudo"])
        gone = self.bob.ok("GET", "/api/blogs/" + long)        # son texte long est effacé, le commentaire de l'autre reste
        self.assertEqual((gone["deleted"], gone["text"], self.bob.ok("GET", "/api/blogs/" + theirs)["score"]),
                         (True, "", 0))
        self.assertNotIn("Ma réflexion", str(list(self.db.blogs.find())))
        texts = {c["id"]: c for c in self.bob.ok("GET", "/api/topics/Q90/comments")["items"]}
        self.assertEqual((texts[his]["score"], texts[mine]["text"]), (0, ""))
        places = [s for s in self.bob.ok("GET", "/api/balance")["sections"] if s["section"] == "places"][0]
        self.assertEqual((places["voices"], places["to"], places["comments"]["max"]), (0, None, 3))


class Standing(ApiTest):
    """Le solde, les voix et les statuts. Q90 (Paris) est dans « places »."""

    def setUp(self):
        super().setUp()
        self.ana, self.bob = self.person(), self.person("M", "MA", "1960-01-01")

    def say(self, who, text="Bonjour", target="Q90", kind="topic", parent=None):
        return who.call("POST", "/api/comments", {"kind": kind, "target": target, "text": text,
                                                  "parent": parent})

    def line(self, who, section="places"):
        return [s for s in who.ok("GET", "/api/balance")["sections"] if s["section"] == section][0]

    def give(self, who, to, section="places"):
        return who.call("PUT", "/api/voice", {"section": section, "to": to and to.pseudo})

    def test_a_new_account_starts_full(self):
        seen = self.ana.ok("GET", "/api/me")["balance"]
        self.assertEqual((seen["comments"], seen["articles"], seen["blogs"], seen["replies"]),
                         (27, 9, 9, {"left": 10, "max": 10}))
        self.assertEqual(self.line(self.ana), {
            "section": "places", "level": "member", "voices": 0, "to": None,
            "comments": {"left": 3, "max": 3}, "articles": {"left": 1, "max": 1},
            "blogs": {"left": 1, "max": 1}})
        reset = datetime.datetime.fromisoformat(seen["reset"].replace("Z", "+00:00"))
        self.assertEqual((reset.weekday(), reset.hour), (0, 0))
        self.assertGreater(reset, datetime.datetime.now(datetime.timezone.utc))
        self.assertIsNone(Person("10.9.9.9").ok("GET", "/api/me")["balance"])

    def test_three_comments_a_week_in_a_category(self):
        ids = [self.say(self.ana)[1]["id"] for _ in range(3)]
        self.error((409, "no_comments"), self.say(self.ana))
        self.assertEqual(self.ana.ok("GET", "/api/balance")["comments"], 24)
        self.assertEqual(self.say(self.ana, parent=ids[0])[0], 200)       # répondre reste possible
        film = self.ana.ok("POST", "/api/topics", {"lang": "fr", "title": "Inception"})["id"]
        self.assertEqual(self.say(self.ana, target=film)[0], 200)         # une autre catégorie aussi
        self.ana.ok("DELETE", "/api/comments/" + ids[2])                  # supprimer rend le commentaire
        self.assertEqual(self.line(self.ana)["comments"]["left"], 1)
        self.assertEqual(self.say(self.ana)[0], 200)

    def test_monday_fills_the_balance_again(self):
        for _ in range(3):
            self.say(self.ana)
        week = datetime.timedelta(days=7)
        for item in self.db.comments.find():
            self.db.comments.update_one({"_id": item["_id"]}, {"$set": {"at": item["at"] - week}})
        line = self.db.standings.find_one({"section": "places"})
        before = (datetime.date.fromisoformat(line["week"]) - week).isoformat()
        self.db.standings.update_one({"_id": line["_id"]}, {"$set": {"week": before}})
        self.assertEqual(self.line(self.ana)["comments"], {"left": 3, "max": 3})
        self.assertEqual(self.say(self.ana)[0], 200)
        self.assertEqual(self.line(self.ana)["comments"]["left"], 2)
        self.assertEqual(self.db.standings.find_one({"section": "places"})["posts"], 4)

    def test_ten_replies_a_day(self):
        first = self.say(self.bob)[1]["id"]
        for _ in range(10):
            self.assertEqual(self.say(self.ana, parent=first)[0], 200)
        self.error((409, "no_replies"), self.say(self.ana, parent=first))
        self.assertEqual(self.ana.ok("GET", "/api/balance")["replies"]["left"], 0)
        self.assertEqual(self.say(self.ana)[0], 200)

    def test_one_article_a_week_in_a_category(self):
        share = lambda n, **more: self.ana.call("POST", "/api/links", dict(        # noqa: E731
            {"url": "https://a.fr/sport/article-%d" % (1000 + n), "title": "T"}, **more))
        self.assertEqual(share(1)[0], 200)                   # catégorie devinée : sport
        self.error((409, "no_articles"), share(2))
        self.assertEqual(share(2, section="health")[0], 200)
        self.assertEqual(share(3, topic="Q90", section="health")[0], 200)    # celle du sujet passe avant
        self.error((400, "section"), share(4, section="nulle part"))
        self.error((400, "section"), share(4, section=["sports"]))
        left = {s["section"]: s["articles"]["left"] for s in self.ana.ok("GET", "/api/balance")["sections"]}
        self.assertEqual([k for k, v in left.items() if not v], ["sports", "health", "places"])

    def test_one_long_post_a_week_in_a_category(self):
        write = lambda section: self.ana.call("POST", "/api/blogs", {        # noqa: E731
            "title": "T", "text": "x", "section": section})
        item = write("places")[1]["id"]
        self.error((409, "no_blogs"), write("places"))
        self.assertEqual(write("culture")[0], 200)
        seen = self.ana.ok("GET", "/api/balance")           # un solde à part : ni les commentaires ni les articles ne bougent
        self.assertEqual((seen["blogs"], seen["articles"], seen["comments"], seen["rules"]["blogs"]), (7, 9, 27, 1))
        self.assertEqual(self.line(self.ana)["blogs"], {"left": 0, "max": 1})
        self.assertEqual(self.say(self.bob, target=item, kind="blog")[0], 200)
        self.assertEqual(self.line(self.bob)["comments"]["left"], 2)        # commenter un texte long compte dans sa catégorie
        self.assertEqual(self.give(self.bob, self.ana)[0], 200)             # un texte long suffit pour recevoir une voix

    def test_a_comment_under_an_article_counts_in_its_category(self):
        item = self.ana.ok("POST", "/api/links", {"url": "https://a.fr/sport/article-1000", "title": "T"})["id"]
        self.say(self.bob, target=item, kind="link")
        self.assertEqual(self.line(self.bob, "sports")["comments"]["left"], 2)

    def test_giving_a_voice_costs_one_comment_and_can_be_taken_back(self):
        self.error((409, "no_posts"), self.give(self.ana, self.bob))
        self.say(self.bob)
        self.assertEqual(self.give(self.ana, self.bob)[0], 200)
        self.give(self.ana, self.bob)                                     # deux fois : une seule voix
        mine, his = self.line(self.ana), self.line(self.bob)
        self.assertEqual((mine["to"], mine["comments"]), (self.bob.pseudo, {"left": 2, "max": 2}))
        self.assertEqual((his["voices"], his["comments"]["max"]), (1, 3))
        self.assertEqual(self.ana.ok("GET", "/api/people/" + self.bob.pseudo)["standing"],
                         [{"section": "places", "posts": 1, "voices": 1, "level": "member"}])
        self.assertEqual(self.give(self.ana, None)[0], 200)
        self.assertEqual((self.line(self.ana)["comments"]["max"], self.line(self.bob)["voices"]), (3, 0))

    def test_one_spokesperson_per_category(self):
        eve = self.person()
        for who in (self.bob, eve):
            self.say(who)
        self.give(self.ana, self.bob)
        self.give(self.ana, eve)
        self.assertEqual((self.line(self.bob)["voices"], self.line(eve)["voices"]), (0, 1))
        self.assertEqual(self.line(self.ana)["comments"]["max"], 2)
        self.error((403, "own_voice"), self.give(eve, eve))
        self.error((404, "profile"), self.ana.call("PUT", "/api/voice", {"section": "places", "to": "personne"}))
        self.error((400, "section"), self.give(self.ana, eve, "ailleurs"))

    def test_nobody_learns_who_gave_a_voice(self):
        self.say(self.bob)
        self.give(self.ana, self.bob)
        for address in ("/api/me", "/api/balance", "/api/people/" + self.bob.pseudo, "/api/people/" + self.ana.pseudo):
            self.assertNotIn(self.ana.pseudo, json.dumps(self.bob.ok("GET", address).get("standing", "")))
        self.assertNotIn(self.ana.pseudo, json.dumps(self.bob.ok("GET", "/api/balance")))

    def test_statuses(self):
        from server import standing
        limits = standing.VOICE, standing.BIG_VOICE
        standing.VOICE, standing.BIG_VOICE = 2, 3
        try:
            item, fans = self.say(self.bob)[1]["id"], [self.person() for _ in range(3)]
            for fan in fans[:2]:
                self.give(fan, self.bob)
            self.assertEqual(self.line(self.bob)["level"], "member")      # pas encore plus de ▲ que de ▼
            self.ana.ok("PUT", "/api/push", {"kind": "comment", "id": item, "value": 1})
            line = self.line(self.bob)                                    # tout de suite
            self.assertEqual((line["level"], line["comments"]["max"], line["articles"]["max"]), ("voice", 10, 2))
            self.assertEqual(self.ana.ok("GET", "/api/topics/Q90/comments")["items"][0]["level"], "voice")
            self.give(fans[2], self.bob)
            self.assertEqual(self.line(self.bob)["level"], "big_voice")
            self.ana.ok("PUT", "/api/push", {"kind": "comment", "id": item, "value": -1})
            self.assertEqual(self.line(self.bob)["level"], "member")
        finally:
            standing.VOICE, standing.BIG_VOICE = limits

    def test_a_deleted_account_takes_its_pushes_back_and_the_badge_follows(self):
        """Bob est Voice grâce au ▲ d'Ana. Ana supprime son compte : son ▲ part, le badge aussi, tout de suite."""
        from server import standing
        limit, standing.VOICE = standing.VOICE, 2
        try:
            item = self.say(self.bob)[1]["id"]
            for fan in (self.person(), self.person()):
                self.give(fan, self.bob)
            self.ana.ok("PUT", "/api/push", {"kind": "comment", "id": item, "value": 1})
            self.assertEqual(self.line(self.bob)["level"], "voice")
            self.ana.ok("DELETE", "/api/me")
            self.assertEqual(self.db.comments.find_one({"_id": item})["score"], 0)
            self.assertEqual(self.line(self.bob)["level"], "member")
            self.assertIsNone(self.bob.ok("GET", "/api/topics/Q90/comments")["items"][0]["level"])
        finally:
            standing.VOICE = limit

    def test_a_line_is_whole_as_soon_as_it_exists(self):
        """Une ligne du comptage se crée avec toutes ses cases : une page qui la lit à ce moment-là ne casse pas."""
        from server import db as base, standing
        fresh = base.recount(self.db.standings, {"account": "x", "section": "places"}, "line", dict,
                             new=dict(standing.EMPTY))
        self.assertEqual(fresh, {})
        kept = self.db.standings.find_one({"account": "x"}, {"_id": 0})
        self.assertEqual(kept, dict(standing.EMPTY, account="x", section="places", turn={"line": 1}))
        # et sans « new », on ne crée rien : un sujet, un article ou un commentaire effacé ne revient pas
        base.recount(self.db.topics, {"_id": "Q-absent"}, "stats", lambda: {"stats": {}})
        self.assertIsNone(self.db.topics.find_one({"_id": "Q-absent"}))

    def test_five_voices_during_the_test(self):
        item = self.say(self.bob)[1]["id"]
        self.ana.ok("PUT", "/api/push", {"kind": "comment", "id": item, "value": 1})
        for expected in ("member", "member", "member", "member", "voice"):
            self.give(self.person(), self.bob)
            self.assertEqual(self.line(self.bob)["level"], expected)
        self.assertEqual(self.ana.ok("GET", "/api/balance")["rules"]["voice"], 5)

    def test_a_new_threshold_applies_at_the_next_start(self):
        from server import app, standing
        item = self.say(self.bob)[1]["id"]
        self.ana.ok("PUT", "/api/push", {"kind": "comment", "id": item, "value": 1})
        self.give(self.ana, self.bob)
        self.assertEqual(self.line(self.bob)["level"], "member")
        limits = standing.VOICE
        try:
            standing.VOICE = 1
            app._ready.clear()
            self.assertEqual(self.line(self.bob)["level"], "voice")
        finally:
            standing.VOICE = limits
            app._ready.clear()

    def test_what_was_written_before_is_counted_once(self):
        from server import app
        item = self.ana.ok("POST", "/api/links", {"url": "https://a.fr/sport/article-1000", "title": "T"})["id"]
        self.say(self.ana)
        self.say(self.ana, target=item, kind="link")
        for name in ("comments", "links"):                                # comme avant le solde
            self.db[name].update_many({}, {"$unset": {"section": ""}})
        self.db.standings.drop()
        self.db.meta.delete_one({"_id": "standing"})
        app._ready.clear()
        self.assertEqual(self.line(self.ana)["comments"]["left"], 2)
        sports = self.line(self.ana, "sports")
        self.assertEqual((sports["comments"]["left"], sports["articles"]["left"]), (2, 0))
        self.assertEqual(self.db.comments.count_documents({"section": {"$exists": False}}), 0)


class Workshop(ApiTest):
    """La Fabrique d'Opidia et ses pionniers."""
    KEY = {"OPIDIA_ADMIN": "une-cle-assez-longue-pour-les-tests"}

    def setUp(self):
        super().setUp()
        from server import accounts, fabrique, topics
        self.accounts, self.fabrique = accounts, fabrique
        patch = mock.patch.object(topics, "MIN_NOTES", 5)                  # comme au pilote
        patch.start()
        self.addCleanup(patch.stop)
        fabrique.migrate(self.db)
        self.ana, self.bob = self.person(), self.person("M", "MA", "1960-01-01")
        self.ask = self.db.fabrique.find_one({"kind": "question"}, sort=[("at", 1)])["_id"]

    def late(self):
        """Quelqu'un arrivé après les cent premiers."""
        with mock.patch.object(self.accounts, "PIONEERS", self.db.accounts.count_documents({"pioneer": {"$exists": True}})):
            return self.person("F", "BE", "1980-01-01")

    def place(self, who):
        """La place d'un compte, une fois faite la vérification de l'heure."""
        self.db.meta.update_one({"_id": "pioneers"}, {"$unset": {"checked_at": ""}})
        return who.ok("GET", "/api/me")["account"]["pioneer"]

    def quiet(self, who, days):
        """Comme si la personne avait eu sa place et tout écrit il y a tant de jours."""
        past, me = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days), who.ok("GET", "/api/me")["account"]["pseudo"]
        account = self.db.accounts.find_one({"pseudo": me})
        self.db.accounts.update_one({"_id": account["_id"], "pioneer": {"$exists": True}}, {"$set": {"pioneer_at": past}})
        for name in self.accounts.SIGNS:
            self.db[name].update_many({"account": account["_id"]}, {"$set": {"at": past}})

    def idea(self, who=None, text="Un mode sombre plus doux", of=None, **more):
        return (who or self.ana).ok("POST", "/api/fabrique", dict({"text": text, "of": of or self.ask}, **more))["id"]

    def note(self, item, *values):
        """Autant de personnes que de notes."""
        while len(getattr(self, "crowd", [])) < len(values):
            self.crowd = getattr(self, "crowd", []) + [self.person()]
        for who, value in zip(self.crowd if values else [], values):
            who.ok("PUT", "/api/fabrique/%s/note" % item, {"value": value})
        return self.ana.ok("GET", "/api/fabrique/" + item)

    def team(self, method, path, body=None):
        """Comme l'équipe, avec sa clé."""
        with mock.patch.dict(os.environ, self.KEY):
            team = Person()
            team.ok("POST", "/api/admin/session", {"key": self.KEY["OPIDIA_ADMIN"]})
            return team.call(method, "/api/admin/fabrique" + path, body)

    def test_the_first_hundred_to_take_part_are_pioneers(self):
        reader = Person()
        reader.ok("POST", "/api/account", {"code": "918273"})              # un compte ouvert qui n'a pas encore donné son avis
        self.assertIsNone(reader.ok("GET", "/api/me")["account"]["pioneer"])
        self.assertEqual([p.ok("GET", "/api/me")["account"]["pioneer"] for p in (self.ana, self.bob)], [1, 2])
        self.assertEqual(Person().ok("GET", "/api/pioneers"), {"places": 100, "left": 98})
        self.db.accounts.insert_many([{"_id": "p%d" % n, "pioneer": n, "pioneer_at": datetime.datetime.now(datetime.timezone.utc), "key": {"id": "k%d" % n},
                                       "pseudo_key": "p%d" % n} for n in range(3, 100)])
        last, after = self.person(), self.person()
        self.assertEqual([p.ok("GET", "/api/me")["account"]["pioneer"] for p in (last, after)], [100, None])
        self.assertEqual(Person().ok("GET", "/api/pioneers")["left"], 0)
        self.ana.ok("DELETE", "/api/me")                                   # la place d'un compte supprimé est de nouveau libre
        self.assertEqual(Person().ok("GET", "/api/pioneers")["left"], 1)
        self.assertIsNone(self.place(after))                               # il attend, mais n'a encore rien fait
        after.ok("PUT", "/api/topics/Q90/rating", {"value": 3})
        self.assertEqual(self.place(after), 1)

    def test_a_silent_pioneer_leaves_the_place_to_the_next(self):
        with mock.patch.object(self.accounts, "PIONEERS", 2):
            first, second = self.person(), self.person()
            for who in (first, second):
                who.ok("PUT", "/api/topics/Q90/rating", {"value": 3})
            self.quiet(self.ana, 13)
            self.assertEqual([self.place(p) for p in (first, self.ana)], [None, 1])       # treize jours : elle la garde
            self.quiet(self.ana, 15)
            self.quiet(self.bob, 15)
            self.bob.ok("PUT", "/api/topics/Q90/rating", {"value": 3})                    # un avis, et ses deux semaines repartent
            self.assertEqual([self.place(p) for p in (first, second, self.ana, self.bob)], [1, None, None, 2])
            self.assertEqual([p.ok("GET", "/api/me")["account"]["turn"] for p in (first, second, self.ana)], ["in", None, "out"])
            self.error((403, "pioneers"), self.ana.call("POST", "/api/fabrique", {"text": "Encore moi", "of": self.ask}))
            self.assertTrue(self.ana.ok("GET", "/api/fabrique")["lost"])
            self.assertIsNone(self.ana.ok("GET", "/api/me")["account"]["turn"])           # elle l'a appris en ouvrant la Fabrique
            self.assertIsNotNone(first.ok("GET", "/api/fabrique")["until"])
            self.ana.ok("PUT", "/api/topics/Q90/rating", {"value": 10})                   # elle revient : derrière celui qui attend
            self.quiet(first, 20)
            self.assertEqual([self.place(p) for p in (second, self.ana)], [1, None])
            self.quiet(self.bob, 20)
            self.assertEqual(self.place(self.ana), 2)

    def test_a_silent_pioneer_keeps_the_place_when_nobody_waits(self):
        self.quiet(self.ana, 40)
        self.late()                                                        # arrivé après, mais il n'a rien fait
        self.assertEqual(self.place(self.ana), 1)
        for path, body in (("/api/comments", {"kind": "topic", "target": "Q90", "text": "Bonjour"}), ("/api/fabrique", {"text": "Une idée", "of": self.ask})):
            self.quiet(self.ana, 40)
            before = self.ana.ok("GET", "/api/fabrique")["until"]
            self.ana.ok("POST", path, body)                                # un commentaire ou une proposition prolonge aussi la place
            self.assertGreater(self.ana.ok("GET", "/api/fabrique")["until"], before)

    def test_places_are_checked_once_an_hour_at_most(self):
        self.late()
        self.db.meta.update_one({"_id": "pioneers"}, {"$unset": {"checked_at": ""}})
        self.assertEqual([self.accounts.pass_on(self.db) for _ in range(2)], [True, False])

    def test_accounts_from_before_take_the_first_places_in_order(self):
        self.db.meta.delete_one({"_id": "pioneers"})
        self.db.accounts.update_many({}, {"$unset": {"pioneer": ""}})
        self.accounts.migrate(self.db)
        self.accounts.migrate(self.db)
        self.assertEqual([p.ok("GET", "/api/me")["account"]["pioneer"] for p in (self.ana, self.bob)], [1, 2])

    def test_the_badge_can_be_hidden_and_its_number_is_private(self):
        def seen():
            return self.bob.ok("GET", "/api/people/" + self.ana.pseudo)["pioneer"]
        self.assertIs(seen(), True)
        self.assertIs(self.ana.ok("PUT", "/api/me", {"badge": False})["account"]["badge"], False)
        self.assertIs(seen(), False)
        self.assertEqual(self.ana.ok("GET", "/api/me")["account"]["pioneer"], 1)
        self.ana.ok("PUT", "/api/me", {"badge": True})
        self.assertIs(seen(), True)
        self.error((400, "request"), self.ana.call("PUT", "/api/me", {"badge": "oui"}))

    def test_every_theme_has_its_question(self):
        self.fabrique.migrate(self.db)                                     # une seconde fois : rien de plus
        seen = self.ana.ok("GET", "/api/fabrique")
        self.assertEqual([t["id"] for t in seen["themes"]], list(self.fabrique.THEMES))
        self.assertEqual([len(t["questions"]) for t in seen["themes"]], [3, 2, 3, 5, 4])
        self.assertIn("revenir demain", seen["themes"][0]["questions"][0]["text"])
        self.assertIn("come back", self.ana.ok("GET", "/api/fabrique?lang=en")["themes"][0]["questions"][0]["text"])

    def test_the_questions_of_the_manifesto_open_the_debate(self):
        """Les trois questions que le manifeste confie aux cent premiers membres sont posées avec ses mots, et chacune porte ce
        que la charte en dit, avec les mots de la charte. Elles viennent juste après la première question."""
        import html

        def flat(name):
            with open(os.path.join(ROOT, "web", name), encoding="utf-8") as handle:
                text = re.sub(r"<(script|style).*?</\1>|<sup.*?</sup>|<[^>]+>", "", handle.read(), flags=re.S)
            return re.sub(r"\s+", " ", html.unescape(text).replace("’", "'")).lower()
        manifesto, charter = flat("manifeste.html"), flat("charte.html")
        asked = [q["text"] for q in self.db.fabrique.find({"kind": "question"}).sort("at", 1)]
        self.assertEqual(asked[1:4], list(self.fabrique.CHARTER))
        self.assertEqual(len(self.fabrique.CHARTER), 3)
        for question, (more, more_en) in self.fabrique.CHARTER.items():
            self.assertIn(question.lower(), manifesto)
            self.assertIn(more.lower(), charter)
            self.assertTrue(more_en)
        themes = {t["id"]: t["questions"] for t in self.ana.ok("GET", "/api/fabrique")["themes"]}
        first = themes["count"][0]
        self.assertEqual((first["text"], first["source"]), ("Jusqu'où soumettre les choses au jugement collectif ?", "manifeste"))
        self.assertIn("réexamen d'une page ouverte ou fermée aux notes", first["more"])
        self.assertEqual([q["source"] for q in themes["independence"]], ["manifeste", "manifeste", None, None])
        self.assertEqual(themes["experience"][0]["more"], "")                              # les autres questions n'en ont pas
        page = self.ana.ok("GET", "/api/fabrique/" + first["id"])
        self.assertEqual((page["source"], page["more"]), ("manifeste", first["more"]))
        self.assertIn("criticising an idea", self.ana.ok("GET", "/api/fabrique/%s?lang=en" % first["id"])["more"])
        asked = self.team("POST", "", {"kind": "question", "theme": "ai", "text": "Une question de plus ?"})   # une question de l'équipe, posée après
        self.assertEqual(asked[0], 200)
        last = self.ana.ok("GET", "/api/fabrique")["themes"][3]["questions"][-1]
        self.assertEqual((last["text"], last["source"], last["more"]), ("Une question de plus ?", None, ""))

    def test_one_question_a_week_comes_first(self):
        asked = [q["_id"] for q in self.db.fabrique.find({"kind": "question"}).sort("at", 1)]
        opened = self.db.meta.find_one({"_id": "fabrique"})["at"]
        for days, expected in ((0, 0), (6, 0), (7, 1), (15, 2), (62, 8), (200, 16)):
            with mock.patch.object(self.fabrique, "now", lambda: opened + datetime.timedelta(days=days, minutes=1)):
                question, until = self.fabrique.front(self.db)
                self.assertEqual((question["_id"], (until - opened).days), (asked[expected], days // 7 * 7 + 7), days)
        self.assertEqual(self.team("PUT", "/" + asked[5], {"front": True})[0], 200)
        self.assertEqual(self.ana.ok("GET", "/api/fabrique")["front"]["id"], asked[5])
        self.assertEqual(self.ana.ok("GET", "/api/me")["fabrique"], 0)
        with mock.patch.object(self.fabrique, "now", lambda: opened + datetime.timedelta(days=8)):
            self.assertEqual(self.fabrique.front(self.db)[0]["_id"], asked[1])         # sept jours plus tard, l'ordre reprend
            self.assertEqual(self.fabrique.news(self.db, self.db.accounts.find_one({"pseudo": self.ana.pseudo})), 1)

    def test_only_pioneers_write_and_everyone_reads_and_rates(self):
        late, mine = self.late(), self.idea()
        self.error((403, "pioneers"), late.call("POST", "/api/fabrique", {"text": "Moi aussi", "of": self.ask}))
        self.error((403, "pioneers"), late.call("POST", "/api/fabrique", {"text": "Oui", "of": mine}))
        self.assertEqual([i["id"] for i in late.ok("GET", "/api/fabrique/" + self.ask)["ideas"]], [mine])
        late.ok("PUT", "/api/fabrique/%s/note" % mine, {"value": 10})
        self.assertEqual(late.ok("GET", "/api/fabrique/" + mine)["n"], 1)
        self.error((401, "sign_in"), Person().call("GET", "/api/fabrique"))

    def test_a_pioneer_weighs_no_more_than_anyone_else(self):
        """Mêmes notes, données par des pionniers ou par d'autres : même résultat."""
        found = []
        for people in ([self.ana, self.bob] + [self.person() for _ in range(3)], [self.late() for _ in range(5)]):
            item = self.idea(text="Proposition %d" % len(found))
            for who, value in zip(people, (-10, -10, 3, 3, 3)):
                who.ok("PUT", "/api/fabrique/%s/note" % item, {"value": value})
            view = self.ana.ok("GET", "/api/fabrique/" + item)
            found.append({k: view[k] for k in ("n", "dist", "median", "avg", "score", "split", "half", "open")})
        self.assertEqual(found[0], found[1])
        self.assertEqual((found[0]["median"], found[0]["split"]), (3, True))

    def test_the_best_judged_comes_first_and_the_least_rated_waits_first(self):
        """L'exemple du manifeste, à peu de chose près : la fête a le plus de très positifs, le bus la meilleure mention."""
        party, garden, bus = (self.idea(text=x) for x in ("Une fête", "Un jardin", "Un bus à minuit"))
        self.note(party, *[-3] * 5 + [10] * 4)
        self.note(garden, *[-3] * 2 + [0] * 4 + [10] * 3)
        self.note(bus, *[-3] + [3] * 6 + [10] * 2)
        waits = [self.idea(self.bob, "En attente %d" % i) for i in range(2)]
        self.note(waits[0], 10)
        seen = self.ana.ok("GET", "/api/fabrique/" + self.ask)["ideas"]
        self.assertEqual([i["id"] for i in seen], [bus, garden, party, waits[1], waits[0]])
        self.assertEqual([i["median"] for i in seen[:3]], [3, 0, -3])
        view = self.ana.ok("GET", "/api/fabrique/" + garden)
        self.assertEqual((view["rank"], view["ranked"]), (2, 3))
        page = self.ana.ok("GET", "/api/fabrique")
        first = page["themes"][0]["questions"][0]
        self.assertEqual((first["ideas"], first["notes"], first["todo"], first["top"]), (5, 28, 5, "Un bus à minuit"))
        self.assertEqual([i["id"] for i in page["waiting"]], [party, garden, bus])     # la plus ancienne attend depuis plus longtemps

    def test_a_note_replaces_the_one_before_and_can_be_taken_back(self):
        from server import topics
        item = self.idea()
        path = "/api/fabrique/%s/note" % item
        with mock.patch.object(topics, "MIN_NOTES", 1):
            for value, dist in ((10, [0, 0, 0, 0, 1]), (-3, [0, 1, 0, 0, 0])):
                view = self.bob.ok("PUT", path, {"value": value})
                self.assertEqual((view["dist"], view["rated"]), (dist, True))
                self.assertNotIn("value", view)
        self.assertEqual(self.bob.ok("PUT", path, {"value": None})["n"], 0)
        for value in (5, True, "10"):
            self.error((400, "value"), self.bob.call("PUT", path, {"value": value}))

    def test_a_corrected_version_starts_from_zero(self):
        midnight = self.idea(text="Un bus à minuit")
        self.note(midnight, 3, 3, 3, 3, 3)
        self.bob.ok("POST", "/api/fabrique", {"text": "Je finis à minuit, il me faut dix minutes.", "of": midnight})
        later = self.idea(self.bob, "Un bus à minuit et quart", after=midnight)
        view = self.ana.ok("GET", "/api/fabrique/" + later)
        self.assertEqual((view["n"], view["open"], view["before"][0]["text"]), (0, False, "Un bus à minuit"))
        old = self.ana.ok("GET", "/api/fabrique/" + midnight)
        self.assertEqual((old["n"], old["next"][0]["id"], [w["text"][:12] for w in old["thread"]]), (5, later, ["Je finis à m"]))
        other = [q["_id"] for q in self.db.fabrique.find({"kind": "question"}).sort("at", 1)][1]
        self.error((400, "request"), self.ana.call("POST", "/api/fabrique", {"text": "x", "of": other, "after": midnight}))

    def test_a_pioneer_opens_a_discussion_of_their_own(self):
        def start(who, **more):
            return who.call("POST", "/api/fabrique", dict({"theme": "ai", "title": "L'architecture de MyIA", "text": "Je commence."}, **more))
        self.error((403, "pioneers"), start(self.late()))
        self.error((400, "theme"), start(self.ana, theme="cuisine"))
        self.error((400, "heading_empty"), start(self.ana, title=" "))
        self.error((400, "text_empty"), start(self.ana, text=""))
        talk = start(self.ana)[1]["id"]
        self.bob.ok("POST", "/api/fabrique", {"text": "La mémoire reste sur l'appareil ?", "of": talk})
        idea = self.idea(self.bob, "Garder la mémoire sur l'appareil", of=talk, idea=True)
        self.note(idea, 3, 3, 3, 10, 10)
        seen = self.late().ok("GET", "/api/fabrique/" + talk)
        self.assertEqual((seen["kind"], seen["theme"], [w["text"] for w in seen["thread"]], [i["id"] for i in seen["ideas"]]),
                         ("talk", "ai", ["Je commence.", "La mémoire reste sur l'appareil ?"], [idea]))
        self.assertEqual(self.ana.ok("GET", "/api/me")["fabrique"], 2)                 # le message et la proposition de l'autre
        listed = [t for t in self.bob.ok("GET", "/api/fabrique")["themes"] if t["id"] == "ai"][0]["talks"][0]
        self.assertEqual((listed["words"], listed["ideas"], listed["top"]), (2, 1, "Garder la mémoire sur l'appareil"))
        self.assertEqual(self.bob.ok("GET", "/api/fabrique/" + idea)["question"], "L'architecture de MyIA")
        second = start(self.bob, title="Quel modèle au départ ?")[1]["id"]
        self.ana.ok("POST", "/api/fabrique", {"text": "Je réponds.", "of": talk})      # la dernière où l'on a parlé remonte
        self.db.fabrique.update_one({"_id": second}, {"$set": {"last_at": datetime.datetime(2026, 1, 1)}})
        self.assertEqual([x["id"] for x in self.bob.ok("GET", "/api/fabrique")["themes"][3]["talks"]], [talk, second])
        self.assertNotIn(talk, str(self.fabrique.front(self.db)))                      # la question de la semaine reste une question
        self.ana.ok("DELETE", "/api/fabrique/" + talk)                                 # d'autres ont écrit : leurs textes restent
        left = self.bob.ok("GET", "/api/fabrique/" + talk)
        self.assertEqual((left["text"], left["author"]["pseudo"], len(left["ideas"]), [w["text"] for w in left["thread"]]),
                         ("", None, 1, ["La mémoire reste sur l'appareil ?"]))
        self.bob.ok("DELETE", "/api/fabrique/" + second)
        self.error((404, "item"), self.bob.call("GET", "/api/fabrique/" + second))
        for _ in range(2):
            start(self.ana)
        self.error((429, "too_many"), start(self.ana))

    def test_a_deleted_proposal_keeps_what_others_said(self):
        item = self.idea()
        self.bob.ok("POST", "/api/fabrique", {"text": "Dommage", "of": item})
        self.note(item, 3, 3, 3, 3, 3)
        self.bob.ok("POST", "/api/fabrique/%s/report" % item)
        self.bob.ok("POST", "/api/fabrique/%s/report" % item)
        self.assertEqual([(x["kind"], x["item"]) for x in self.db.reports.find()], [("fabrique", item)])
        self.ana.ok("DELETE", "/api/fabrique/" + item)
        view = self.bob.ok("GET", "/api/fabrique/" + item)
        self.assertEqual((view["state"], view["text"], view["n"], view["thread"][0]["text"]), ("gone", "", 0, "Dommage"))
        self.error((409, "idea_closed"), self.bob.call("PUT", "/api/fabrique/%s/note" % item, {"value": 3}))
        self.error((409, "gone"), self.team("PUT", "/" + item, {"state": "kept", "why": "Oui"}))
        page = self.bob.ok("GET", "/api/fabrique")
        self.assertEqual((page["waiting"], page["decisions"], page["themes"][0]["questions"][0]["todo"]), ([], [], 0))
        self.assertEqual(self.db.reports.count_documents({}), 0)

    def test_texts_are_checked(self):
        self.error((400, "text_empty"), self.bob.call("POST", "/api/fabrique", {"text": "  ", "of": self.ask}))
        self.error((400, "text_long"), self.bob.call("POST", "/api/fabrique", {"text": "a" * 301, "of": self.ask}))
        self.error((404, "item"), self.bob.call("POST", "/api/fabrique", {"text": "Sans question"}))
        self.error((404, "item"), self.bob.call("PUT", "/api/fabrique/%s/note" % self.ask, {"value": 3}))

    def test_the_team_answers_and_says_why(self):
        item = self.idea()
        self.error((400, "why_empty"), self.team("PUT", "/" + item, {"state": "kept", "why": ""}))
        self.error((400, "state"), self.team("PUT", "/" + item, {"state": "voted", "why": "Parce que"}))
        self.error((400, "due"), self.team("PUT", "/" + item, {"state": "kept", "why": "Oui", "due": "bientôt"}))
        self.error((409, "not_kept"), self.team("PUT", "/" + item, {"state": "done"}))
        self.assertEqual(self.ana.ok("GET", "/api/me")["fabrique"], 0)
        self.fabrique.decide(self.db, item, "later", "Après MyIA.")
        self.assertEqual(self.ana.ok("GET", "/api/me")["fabrique"], 1)          # une raison de revenir
        page = self.ana.ok("GET", "/api/fabrique")
        self.assertEqual((page["waiting"], page["decisions"][0]["state"], page["decisions"][0]["why"], page["follows"]),
                         ([], "later", "Après MyIA.", {"yes": 0, "n": 0}))
        self.assertEqual(self.ana.ok("GET", "/api/me")["fabrique"], 0)
        self.error((409, "idea_closed"), self.bob.call("PUT", "/api/fabrique/%s/note" % item, {"value": 3}))
        self.error((409, "idea_closed"), self.ana.call("DELETE", "/api/fabrique/" + item))
        self.fabrique.decide(self.db, item, "open")
        self.assertEqual((self.ana.ok("GET", "/api/fabrique/" + item)["why"], self.ana.ok("GET", "/api/fabrique")["decisions"]), ("", []))

    def test_the_page_says_when_the_team_does_not_follow(self):
        liked, disliked, few, neutral = (self.idea(text="Idée %d" % i) for i in range(4))
        self.note(liked, 3, 3, 3, 10, -10)
        self.note(disliked, -3, -3, -3, 10, 10)
        self.note(few, 10)
        self.note(neutral, 0, 0, 0, 0, 0)
        for state, expected in (("kept", [True, False, None, None]), ("dropped", [False, True, None, None]), ("later", [None] * 4)):
            for item, follows in zip((liked, disliked, few, neutral), expected):
                self.fabrique.decide(self.db, item, state, "Voici pourquoi.")
                self.assertIs(self.ana.ok("GET", "/api/fabrique/" + item)["follows"], follows, (state, item))
        self.fabrique.decide(self.db, liked, "kept", "Oui.")
        self.fabrique.decide(self.db, disliked, "kept", "Malgré tout.")
        self.assertEqual(self.ana.ok("GET", "/api/fabrique")["follows"], {"yes": 1, "n": 2})

    def test_dates_are_kept_and_the_result_is_checked_by_everyone(self):
        item = self.idea()
        self.note(item, 3, 3, 3, 3, 3)
        self.assertTrue(self.ana.ok("GET", "/api/fabrique/" + item)["ready"])
        for due in ("2027-01-10", "2027-01-10", "2027-01-20", None):
            self.fabrique.decide(self.db, item, "kept", "On le fait.", due=due)
        self.assertEqual(self.ana.ok("GET", "/api/fabrique/" + item)["dues"], ["2027-01-10", "2027-01-20"])
        self.error((409, "not_done"), self.bob.call("PUT", "/api/fabrique/%s/check" % item, {"ok": True}))
        self.fabrique.decide(self.db, item, "done")
        view = self.ana.ok("GET", "/api/fabrique/" + item)
        self.assertEqual((view["why"], view["check"], view["checked"]), ("On le fait.", {"n": 0, "need": 5, "yes": None, "good": None}, False))
        self.error((400, "request"), self.bob.call("PUT", "/api/fabrique/%s/check" % item, {"ok": 1}))
        for who, ok in zip(self.crowd, (False, True, True, True)):
            view = who.ok("PUT", "/api/fabrique/%s/check" % item, {"ok": ok})
        self.assertEqual((view["check"], view["checked"]), ({"n": 4, "need": 1, "yes": None, "good": None}, True))
        self.crowd[0].ok("PUT", "/api/fabrique/%s/check" % item, {"ok": True})          # changer d'avis ne compte pas deux fois
        view = self.late().ok("PUT", "/api/fabrique/%s/check" % item, {"ok": False})
        self.assertEqual(view["check"], {"n": 5, "need": 0, "yes": 4, "good": True})

    def test_a_commitment_cannot_be_taken_back_once_people_have_rated(self):
        def bind(on):
            return self.team("PUT", "/" + self.ask, {"binding": on})
        self.assertEqual((bind(True)[0], bind(False)[0], bind(True)[0]), (200, 200, 200))
        item = self.idea()
        self.assertIs(self.ana.ok("GET", "/api/fabrique/" + item)["binding"], True)
        self.assertEqual((bind(False)[0], bind(True)[0]), (200, 200))
        self.bob.ok("PUT", "/api/fabrique/%s/note" % item, {"value": 3})
        self.error((409, "bound"), bind(False))
        self.assertIs(self.ana.ok("GET", "/api/fabrique/" + self.ask)["binding"], True)

    def test_only_the_team_publishes_as_the_team(self):
        for method, path in (("GET", ""), ("POST", ""), ("PUT", "/" + "a" * 24), ("DELETE", "/" + "a" * 24)):
            with mock.patch.dict(os.environ, self.KEY):
                self.error((401, "admin"), self.ana.call(method, "/api/admin/fabrique" + path, None if method in ("GET", "DELETE") else {}))
        mine, log = self.idea(), self.fabrique.publish(self.db, "log", "Une nouvelle", "Some news")["_id"]
        self.fabrique.publish(self.db, None, "Merci, on regarde", of=mine)
        said = self.ana.ok("GET", "/api/fabrique/" + mine)["thread"][0]
        self.assertEqual((said["team"], said["author"]["pseudo"]), (True, None))
        self.assertEqual(self.ana.ok("GET", "/api/me")["fabrique"], 2)          # la nouvelle, et la réponse sous sa proposition
        self.assertEqual(self.bob.ok("GET", "/api/me")["fabrique"], 1)
        self.assertEqual(self.ana.ok("GET", "/api/fabrique?lang=en")["log"][0]["text"], "Some news")
        self.error((403, "not_yours"), self.team("DELETE", "/" + mine))
        self.error((409, "answered"), self.team("DELETE", "/" + self.ask))
        self.error((400, "theme"), self.team("POST", "", {"kind": "question", "text": "Quoi ?"}))
        asked = self.team("POST", "", {"kind": "question", "text": "Et vos journaux ?", "theme": "count"})[1]["id"]
        self.assertEqual(self.ana.ok("GET", "/api/fabrique")["themes"][1]["questions"][-1]["id"], asked)
        self.assertEqual([self.team("DELETE", "/" + x)[0] for x in (log, asked)], [200, 200])
        self.assertEqual(len(self.ana.ok("GET", "/api/fabrique")["log"]), 1)          # il reste la première
        board = self.team("GET", "")[1]
        self.assertEqual([w["text"] for i in board["waiting"] if i["id"] == mine for w in i["thread"]], ["Merci, on regarde"])

    def test_deleting_an_account_leaves_nothing_in_the_workshop(self):
        person = self.db.accounts.find_one({"pseudo": self.ana.pseudo})["_id"]
        alone, answered, his = self.idea(text="Seule"), self.idea(text="Avec réponse"), self.idea(self.bob, "La sienne")
        kept = self.idea(text="Déjà retenue")
        self.bob.ok("POST", "/api/fabrique", {"text": "Bonne idée", "of": answered})
        self.ana.ok("POST", "/api/fabrique", {"text": "Mon mot", "of": his})
        self.ana.ok("PUT", "/api/fabrique/%s/note" % his, {"value": 10})
        self.fabrique.decide(self.db, kept, "kept", "Oui, bientôt.")
        self.fabrique.decide(self.db, kept, "done")
        self.ana.ok("PUT", "/api/fabrique/%s/check" % kept, {"ok": True})
        self.ana.ok("DELETE", "/api/me")
        for name in ("fabrique", "fabrique_notes", "fabrique_checks"):
            left = str(list(self.db[name].find()))
            for gone in (person, "Seule", "Avec réponse", "Mon mot", "Déjà retenue"):
                self.assertNotIn(gone, left)
        view = self.bob.ok("GET", "/api/fabrique/" + his)
        self.assertEqual((view["n"], view["thread"]), (0, []))
        self.assertIsNone(self.db.fabrique.find_one({"_id": alone}))
        self.assertEqual(self.db.fabrique.count_documents({"of": answered}), 1)      # la réponse de l'autre reste
        self.assertEqual(self.bob.ok("GET", "/api/fabrique/" + kept)["why"], "Oui, bientôt.")


class Team(ApiTest):
    """Le suivi de l'équipe (admin.html) et « Votre avis sur Opidia »."""
    KEY = "une-cle-d-essai-assez-longue-123"

    def setUp(self):
        super().setUp()
        os.environ["OPIDIA_ADMIN"] = self.KEY
        self.addCleanup(os.environ.pop, "OPIDIA_ADMIN", None)

    def team(self, ip="10.9.0.1"):
        who = Person(ip)
        who.ok("POST", "/api/admin/session", {"key": " %s\n" % self.KEY})      # collée avec un espace et un retour
        return who

    def test_the_welcome_is_seen_once_and_its_answers_are_kept_without_the_account(self):
        anna, ben, team = self.person(), self.person("M", "MA", "1960"), self.team()
        self.assertIs(anna.ok("GET", "/api/me")["account"]["welcomed"], False)
        self.assertEqual(team.ok("GET", "/api/admin/stats")["interests"]["answers"], 0)
        from server import topics
        with mock.patch.object(topics, "MIN_NOTES", 2):
            seen = anna.ok("POST", "/api/welcome", {"interests": ["curious", "voice", "curious", "autre chose", {"$ne": 1}]})
            # « Et les autres ? » : des totaux, et pas avant le nombre de réponses qu'il faut à tout résultat
            self.assertEqual(seen["others"], {"answers": 1, "min": 2, "need": 1, "choices": []})
            carl = self.person()
            shown = carl.ok("POST", "/api/welcome", {"interests": ["curious", "front"]})["others"]
            self.assertEqual((shown["answers"], shown["need"], {c["id"]: c["n"] for c in shown["choices"] if c["n"]}),
                             (2, 0, {"voice": 1, "curious": 2, "front": 1}))
            self.assertNotIn(anna.pseudo, json.dumps(shown))
            self.db.interests.delete_one({"choices": ["front", "curious"]})
        self.assertIs(seen["account"]["welcomed"], True)
        self.assertIs(anna.ok("GET", "/api/me")["account"]["welcomed"], True)
        anna.ok("POST", "/api/welcome", {"interests": ["my_ai"]})                   # une seule réponse par compte
        ben.ok("POST", "/api/welcome", {"interests": []})                            # « Passer » : vu, sans réponse
        ben.ok("POST", "/api/welcome", {"interests": "curious"})
        found = team.ok("GET", "/api/admin/stats")["interests"]
        self.assertEqual((found["answers"], {c["id"]: c["n"] for c in found["choices"] if c["n"]}), (1, {"voice": 1, "curious": 1}))
        self.assertEqual(len(found["choices"]), 10)
        kept = self.db.interests.find_one({})
        self.assertEqual((kept["choices"], sorted(kept)), (["voice", "curious"], ["_id", "choices", "day", "lang"]))
        for secret in (anna.pseudo, anna.code, anna.ip, str(self.db.accounts.find_one({"pseudo": anna.pseudo})["_id"])):
            self.assertNotIn(secret, json.dumps(kept, default=str))

    def test_the_question_about_the_project_waits_for_the_next_visit(self):
        import datetime
        anna, team = self.person(), self.team()
        seen = anna.ok("POST", "/api/welcome", {})["account"]                       # l'accueil est vu : la question reste à poser
        self.assertEqual((seen["welcomed"], seen["ask_why"]), (True, False))
        self.db.accounts.update_many({}, {"$set": {"created_at": datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=9)}})
        self.assertIs(anna.ok("GET", "/api/me")["account"]["ask_why"], True)
        anna.ok("POST", "/api/welcome", {"interests": ["voice"]})
        anna.ok("POST", "/api/welcome", {"interests": ["front"]})
        self.assertIs(anna.ok("GET", "/api/me")["account"]["ask_why"], False)
        self.assertEqual([c for c in team.ok("GET", "/api/admin/stats")["interests"]["choices"] if c["n"]], [{"id": "voice", "n": 1}])
        self.assertEqual(team.ok("GET", "/api/admin/stats")["fits"]["answers"][0], {"id": "yes", "n": 0, "passed": 0})

    def test_only_the_team_key_opens_the_door(self):
        anna = self.person()
        for method, path in (("GET", "stats"), ("GET", "feedback"), ("PUT", "feedback/" + "a" * 24)):
            self.error((401, "admin"), anna.call(method, "/api/admin/" + path, {"done": True}))       # un compte ne suffit pas
        self.error((403, "key"), anna.call("POST", "/api/admin/session", {"key": "autre"}))
        self.error((403, "key"), anna.call("POST", "/api/admin/session", {"key": None}))
        team = self.team()
        self.assertIn("HttpOnly", team.cookie_options)
        self.assertIn("SameSite=Strict", team.cookie_options)
        self.assertIn("Path=/api/admin", team.cookie_options)
        team.ok("GET", "/api/admin/stats")
        spy = Person()
        spy.cookie = team.cookie.replace("opidia_admin=", "opidia=")            # le jeton de l'équipe n'ouvre aucun compte
        self.assertIsNone(spy.ok("GET", "/api/me")["account"])
        os.environ["OPIDIA_ADMIN"] = self.KEY + "-nouvelle"                      # changer la clé déconnecte tout le monde
        self.error((401, "admin"), team.call("GET", "/api/admin/stats"))
        os.environ["OPIDIA_ADMIN"] = self.KEY
        kept = team.cookie
        team.ok("DELETE", "/api/admin/session")
        team.cookie = kept
        self.error((401, "admin"), team.call("GET", "/api/admin/stats"))

    def test_without_a_key_the_door_does_not_exist(self):
        team = self.team()
        for value in ("", "trop-courte"):
            os.environ["OPIDIA_ADMIN"] = value
            self.error((404, "address"), team.call("GET", "/api/admin/stats"))
            self.error((404, "address"), team.call("POST", "/api/admin/session", {"key": value}))

    def test_guessing_the_key_is_stopped(self):
        spy = Person("10.9.9.9")
        for _ in range(10):
            self.error((403, "key"), spy.call("POST", "/api/admin/session", {"key": "x" * 30}))
        self.error((429, "too_many"), spy.call("POST", "/api/admin/session", {"key": self.KEY}))
        self.team("10.9.9.8")                                                     # les autres entrent toujours

    def test_the_figures(self):
        team, anna, ben = self.team(), self.person("F", "FR", "1990"), self.person("M", "MA", "2003")
        reader = Person("10.8.0.1")
        reader.ok("POST", "/api/account", {"code": "987654"})
        anna.ok("PUT", "/api/topics/Q90/rating", {"value": 10})
        anna.ok("PUT", "/api/topics/Q90/rating", {"value": 3})                   # changée : toujours une seule note
        ben.ok("PUT", "/api/topics/Q90/rating", {"value": -3})
        ben.ok("PUT", "/api/topics/%s/rating" % self.db.topics.find_one({"_id": {"$ne": "Q90"}})["_id"], {"value": "none"})
        anna.ok("POST", "/api/comments", {"kind": "topic", "target": "Q90", "text": "Belle ville"})
        found = team.ok("GET", "/api/admin/stats")
        self.assertEqual(found["accounts"], {"total": 3, "week": 3, "day": 3, "active": 2})
        self.assertEqual({c["id"]: c["n"] for c in found["countries"]}, {"FR": 1, "MA": 1, None: 1})
        self.assertEqual({c["id"]: c["n"] for c in found["sexes"]}, {"F": 1, "M": 1, None: 1})
        self.assertEqual([a["id"] for a in found["ages"]][-1], None)
        self.assertEqual(sum(a["n"] for a in found["ages"]), 3)
        done = {a["id"]: (a["total"], a["week"], a["day"]) for a in found["activity"]}
        self.assertEqual((done["ratings"], done["none"], done["comments"], done["blogs"]), ((2, 2, 2), (1, 1, 1), (1, 1, 1), (0, 0, 0)))
        self.assertEqual(list(found["days"]["accounts"].values()), [3])
        self.assertEqual(list(found["days"]["ratings"].values()), [2])
        self.assertEqual([(t["id"], t["n"]) for t in found["topics"]], [("Q90", 2)])
        ben.ok("DELETE", "/api/me")
        found = team.ok("GET", "/api/admin/stats")
        self.assertEqual((found["accounts"]["total"], found["activity"][0]["total"]), (2, 1))

    def test_the_figures_never_name_anyone(self):
        team, anna = self.team(), self.person()
        anna.ok("PUT", "/api/topics/Q90/rating", {"value": -10})
        anna.ok("POST", "/api/feedback", {"kind": "idea", "text": "Une carte du monde"})
        account = self.db.accounts.find_one({"pseudo": anna.pseudo})
        seen = json.dumps([team.ok("GET", "/api/admin/stats"), team.ok("GET", "/api/admin/feedback")])
        self.assertNotIn(anna.pseudo, seen)
        self.assertNotIn(account["_id"], seen)
        self.assertNotIn("-10", seen)                                             # ni la note donnée
        kept = self.db.feedback.find_one()
        self.assertEqual(set(kept), {"_id", "kind", "text", "lang", "version", "at", "done"})
        self.assertNotIn(account["_id"], json.dumps(kept, default=str))           # rien ne dit qui a écrit

    def test_messages_to_the_team(self):
        team, reader = self.team(), Person("10.8.0.2")
        self.error((401, "sign_in"), Person().call("POST", "/api/feedback", {"kind": "idea", "text": "Bonjour"}))
        reader.ok("POST", "/api/account", {"code": "987655"})                      # un lecteur peut écrire aussi
        reader.ok("POST", "/api/feedback?lang=en", {"kind": "problem", "text": "  <b>Bug</b>  "})
        for body, expected in (({"kind": "idea", "text": "   "}, (400, "text_empty")), ({"kind": "idea", "text": "x" * 2001}, (400, "text_long")),
                               ({"kind": "autre", "text": "Bonjour"}, (400, "kind")), ({"text": "Bonjour"}, (400, "kind"))):
            self.error(expected, reader.call("POST", "/api/feedback", body))
        reader.ok("POST", "/api/feedback", {"kind": "idea", "text": "x" * 2000})
        box = team.ok("GET", "/api/admin/feedback")
        self.assertEqual([m["kind"] for m in box["items"]], ["idea", "problem"])
        self.assertEqual((box["items"][1]["text"], box["items"][1]["lang"]), ("<b>Bug</b>", "en"))
        self.assertEqual(box["todo"], {"idea": 1, "problem": 1, "other": 0})
        self.assertEqual(team.ok("GET", "/api/admin/stats")["feedback"], {"total": 2, "todo": 2})
        team.ok("PUT", "/api/admin/feedback/" + box["items"][0]["id"], {"done": True})
        box = team.ok("GET", "/api/admin/feedback")
        self.assertEqual([(m["kind"], m["done"]) for m in box["items"]], [("problem", False), ("idea", True)])      # traité : à la fin
        self.assertEqual([m["kind"] for m in team.ok("GET", "/api/admin/feedback?kind=idea")["items"]], ["idea"])
        self.error((400, "request"), team.call("PUT", "/api/admin/feedback/" + box["items"][0]["id"], {"done": "oui"}))
        self.error((404, "item"), team.call("PUT", "/api/admin/feedback/" + "a" * 24, {"done": True}))
        for _ in range(8):
            reader.ok("POST", "/api/feedback", {"kind": "other", "text": "Encore"})
        self.error((429, "feedback_many"), reader.call("POST", "/api/feedback", {"kind": "other", "text": "Encore"}))

    def test_during_the_pilot_the_founder_shares_without_a_quota_and_says_so(self):
        """Pas de solde, mais la même liste de médias, le même calcul, et la mention sur chaque article."""
        from server import accounts, une
        anna, team = self.person(), self.team()
        send = lambda n, who=team, path="/api/admin/links", **more: who.call("POST", path, dict({"url": "https://a.fr/sport/article-%d" % (1000 + n), "title": "Titre %d" % n}, **more))      # noqa: E731
        self.assertEqual(team.ok("POST", "/api/admin/preview", {"url": "https://a.fr/sport/article-1000"})["section"], "sports")
        ids = [send(n)[1]["id"] for n in range(65)]                                  # plus que le solde, et que le nombre par heure d'un membre
        self.assertEqual(len(set(ids)), 65)
        self.assertEqual(send(0)[1], {"id": ids[0], "new": False})
        self.error((400, "not_listed"), team.call("POST", "/api/admin/links", {"url": "https://inconnu.example/sport/article-1", "title": "T"}))
        self.error((400, "section"), send(90, section="nulle part"))
        self.error((400, "title_empty"), send(90, title=" "))
        box = team.ok("GET", "/api/admin/links")
        self.assertEqual((box["open"], box["total"], box["items"][0]["title"], len(box["items"]), box["more"]), (True, 65, "Titre 64", 30, True))
        self.assertEqual([len(team.ok("GET", "/api/admin/links?page=%d" % p)["items"]) for p in (1, 2, 3)], [30, 5, 0])

        seen = anna.ok("GET", "/api/links/" + ids[0])                                # ce que lit un membre
        self.assertEqual((seen["author"], seen["mine"], seen["level"]), ({"pseudo": None, "founder": True}, False, None))
        self.assertIs(anna.ok("GET", "/api/balance")["rules"]["founder"], True)
        mine = send(200, anna, "/api/links")[1]["id"]
        self.assertNotIn("founder", anna.ok("GET", "/api/links/" + mine)["author"])
        self.error((409, "no_articles"), send(201, anna, "/api/links"))              # les membres gardent leur solde
        for n in range(une.ENOUGH):                                                  # le même calcul pour les deux
            who = self.person()
            for item in (ids[0], mine):
                who.ok("PUT", "/api/push", {"kind": "link", "id": item, "value": 1})
        front = {x["id"]: x for x in anna.ok("GET", "/api/links")["items"]}
        self.assertEqual(front[ids[0]]["une"], front[mine]["une"])
        self.assertEqual({front[ids[0]]["rank"], front[mine]["rank"]}, {1, 2})

        self.error((401, "admin"), send(300, anna))                                  # un compte n'ouvre pas la page de l'équipe
        self.error((403, "not_yours"), anna.call("DELETE", "/api/links/" + ids[1]))
        self.error((403, "not_yours"), team.call("DELETE", "/api/admin/links/" + mine))      # il ne supprime que les siens
        team.ok("DELETE", "/api/admin/links/" + ids[1])
        self.assertIsNone(self.db.links.find_one({"_id": ids[1]}))
        anna.ok("POST", "/api/comments", {"kind": "link", "target": ids[2], "text": "Lu."})      # commenté : masqué partout, sans effacer le commentaire
        team.ok("DELETE", "/api/admin/links/" + ids[2])
        for path in ("/api/links/" + ids[2], "/api/links/%s/comments" % ids[2]):
            self.error((404, "item"), anna.call("GET", path))
        self.error((404, "item"), team.call("DELETE", "/api/admin/links/" + ids[2]))
        self.assertEqual((team.ok("GET", "/api/admin/links")["total"], self.db.comments.count_documents({"target": ids[2], "text": "Lu."})), (63, 1))
        self.error((409, "link_hidden"), send(2, who, "/api/links"))
        self.assertEqual(send(2)[1], {"id": ids[2], "new": True})                    # partagé de nouveau : il revient, avec son commentaire
        self.assertEqual([c["text"] for c in anna.ok("GET", "/api/links/%s/comments" % ids[2])["items"]], ["Lu."])
        anna.ok("DELETE", "/api/me")                                                 # un compte supprimé ne devient pas le fondateur
        self.assertEqual(self.person().ok("GET", "/api/links/" + mine)["author"], {"pseudo": None})

        with mock.patch.object(accounts, "PHASE", "verification"):                   # après le pilote : fermé, et la règle n'est plus affichée
            self.error((403, "founder_shut"), send(301))
            self.assertEqual((team.ok("GET", "/api/admin/links")["open"], self.db.links.count_documents({"founder": True})), (False, 64))
            self.assertIs(who.ok("GET", "/api/balance")["rules"]["founder"], False)
        for page in ("web/app/app.js", "web/index.html", "web/preuves.html"):       # l'exception se lit dans les règles
            with open(os.path.join(ROOT, page), encoding="utf-8") as f:
                self.assertRegex(f.read(), r"le fondateur (d'Opidia )?(y )?partage (aussi )?des articles,? sans limite de nombre", page)


class Delivery(unittest.TestCase):
    def test_the_comments_say_what_the_code_does(self):
        """Le code est public : un commentaire dit ce que fait le code et pourquoi, jamais qui l'a voulu. Le carnet de travail ne part pas."""
        from tools import publier
        self.assertNotIn("SITE-HANDOFF.md", publier.CODE)
        self.assertNotIn("PROMESSE-ET-PRODUIT.md", publier.CODE)
        self.assertFalse([part for part in publier.CODE if part.startswith("publication")])      # la notice accompagne le zip, pas le code
        said = re.compile(r"(demande|décision|décidé|idée|retour|choix|mots|consigne|fournie?s?)(s|es)? (du|par le) fondateur|the founder( asked|'s (request|decision|words|choice)|, [0-9])"
                          r"|l'associé a (dit|décrit|demandé|voulu)|ajoutée?s? à (la|sa) demande", re.I)
        told = re.compile(r"(j'ai|on m'a|tu m'as|tu as) (demandé|décidé|voulu|dit)\b", re.I)         # pas dans les pages : quelqu'un peut y parler
        found = []
        for top in publier.CODE:
            top = os.path.join(publier.ROOT, top)
            for path in [top] if os.path.isfile(top) else [os.path.join(d, f) for d, _, names in os.walk(top) for f in names]:
                if path.endswith((".py", ".js", ".css", ".html", ".md", ".txt")):
                    with open(path, encoding="utf-8") as handle:
                        found += ["%s:%d" % (os.path.relpath(path, publier.ROOT), n) for n, line in enumerate(handle, 1)
                                  if said.search(line) or told.search(line) and not path.endswith(".html")
                                  and not line.startswith("  var PROMPT = ")]            # la demande à copier dans son assistant (myia.js) parle à la première personne
        self.assertEqual(found, [])

    def test_the_code_quotes_the_founding_texts_word_for_word(self):
        """Un commentaire « Manifeste : », « Piliers : », « Charte : » ou « Transparence : » recopie une phrase de la page
        installée qu'il nomme. Si la phrase a changé dans ce texte, ce test échoue : relire la règle, puis corriger la citation."""
        import html

        def flat(text):
            return re.sub(r"\s+", " ", html.unescape(text).replace("’", "'"))
        pages = {}
        for label in ("Manifeste", "Piliers", "Charte", "Transparence"):
            with open(os.path.join(ROOT, "web", label.lower() + ".html"), encoding="utf-8") as handle:
                pages[label] = flat(re.sub(r"<(script|style).*?</\1>|<sup.*?</sup>|<[^>]+>", "", handle.read(), flags=re.S))
        labels = "|".join(pages)
        found = {}
        for folder in ("server", os.path.join("web", "app")):
            for name in sorted(os.listdir(os.path.join(ROOT, folder))):
                if name.endswith((".py", ".js")):
                    with open(os.path.join(ROOT, folder, name), encoding="utf-8") as handle:
                        text = flat(re.sub(r"\n\s*(#\s*)?", " ", handle.read()))
                    found[name] = re.findall(r"\b(%s) : « ([^»]+) »" % labels, text)
                    self.assertEqual(len(found[name]), len(re.findall(r"\b(?:%s) : «" % labels, text)), name)
        for name, quotes in found.items():
            for label, quote in quotes:
                self.assertIn(quote, pages[label], "%s cite « %s »" % (name, label))
        for name in ("accounts.py", "app.py", "passkey.py", "posts.py", "standing.py", "topics.py"):     # les règles promises
            self.assertTrue(found[name], name)
        self.assertEqual({label for quotes in found.values() for label, _ in quotes}, set(pages))        # les quatre textes sont cités

    def test_the_proofs_page_quotes_the_founding_texts_word_for_word(self):
        """La page « Architecture et preuves » cite les textes fondateurs entre <q> et reprend, pour chacun des sept piliers,
        la phrase de la page « Les sept piliers ». Si un texte change, ce test échoue : accorder la page."""
        import html

        def flat(text):
            return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text)).replace("\u00a0", " ").replace("’", "'")).strip()
        pages = {}
        for name in ("manifeste", "piliers", "charte", "transparence"):
            with open(os.path.join(ROOT, "web", name + ".html"), encoding="utf-8") as handle:
                pages[name] = flat(re.sub(r"<(script|style).*?</\1>|<sup.*?</sup>", "", handle.read(), flags=re.S))
        with open(os.path.join(ROOT, "web", "preuves.html"), encoding="utf-8") as handle:
            proofs = handle.read()
        quotes = re.findall(r"<q>(.*?)</q>", proofs, re.S)
        pillars = re.findall(r"<dt>Le pilier</dt><dd>(.*?)</dd>", proofs, re.S)
        self.assertGreater(len(quotes), 1)
        self.assertEqual(len(pillars), 7)
        for text in quotes:
            self.assertTrue(any(flat(text) in page for page in pages.values()), text)
        for text in pillars:
            self.assertIn(flat(text), pages["piliers"])
        self.assertNotIn("<dt>L’engagement</dt>", proofs)                     # les engagements, au nombre de huit, sont ceux de la charte

    def test_the_themes_and_the_real_list(self):
        """themes.json : des rôles connus, des pages de la vraie liste, un nom dans les deux langues, et les premières cartes qu'on en attend."""
        from server import pile, priorites, roles, topics
        with open(os.path.join(ROOT, "server", "seed.json"), encoding="utf-8") as handle:
            pages = json.load(handle)["topics"]
        with open(os.path.join(ROOT, "web", "app", "app.js"), encoding="utf-8") as handle:
            app = handle.read()
        by_id = {t["_id"]: dict(t, seed=i) for i, t in enumerate(pages)}
        for theme, spec in priorites.THEMES.items():
            self.assertRegex(app, r"'th-%s': \[(['\"]).+?\1, (['\"]).+?\2\]" % theme)
            self.assertLessEqual(set(spec["roles"]) | set(spec.get("first", ())), set(roles.CATEGORY), theme)
            self.assertLessEqual(set(spec.get("pages", ())), set(by_id), theme)
            self.assertFalse([q for q in spec.get("pages", ()) if by_id[q].get("closed") or q in pile.NEVER], theme)

        def first(land, *themes):
            there = [dict(t, seed=t["home"][land] - pile.HOME) if land in (t.get("home") or {}) else t for t in by_id.values() if not t.get("closed")
                     and t["_id"] not in pile.NEVER and (topics.kind_of(t) == "things" or land in (t.get("countries") or []) or land in (t.get("home") or {}))]
            return [by_id[c["id"]]["titles"].get("fr") for c in priorites.propose(there, list(themes), 0, 0, 2)]
        self.assertEqual(first("FR", "foot", "cinema"), ["Kylian Mbappé", "Timothée Chalamet"])
        self.assertEqual(first("MA", "foot", "cinema"), ["Achraf Hakimi", "Dounia Boutazout"])
        self.assertEqual(first("FR", "cinema", "foot"), ["Timothée Chalamet", "Kylian Mbappé"])

    def test_the_pile_offered_at_the_start(self):
        """La vraie liste (tools/pile_topics.py) : assez longue, rangée, avec des photos, sans ce qu'on a écarté.
        Les listes à part (tools/pile_premiers.txt, pile_sujets.txt, pile_pays_*.txt) passent avant ces deux règles : prises telles quelles."""
        from server import topics
        from tools import pile_pays, pile_premiers, pile_topics
        with open(pile_topics.SEED, encoding="utf-8") as handle:
            self.assertRegex(handle.read(40), r'"version": \d+')
            handle.seek(0)
            seed = json.load(handle)
        found = {t["_id"]: t for t in seed["topics"]}
        self.assertEqual(len(found), len(seed["topics"]))
        self.assertGreater(len(found), 900)
        self.assertTrue(set(seed["base"]) <= set(found))
        out = set(pile_topics.lines(pile_topics.OUT))
        first = dict(pile_premiers.wanted(), **pile_premiers.wanted(pile_premiers.THINGS))
        first.update((qid, name) for rows in pile_pays.lists().values() for qid, name, _ in rows)
        for qid, t in found.items():
            page = topics._ai_page(t)
            self.assertIn(topics.group_of(t), topics.GROUPS[topics.kind_of(t)], page["title"])
            if qid not in seed["base"] and qid not in first:
                self.assertNotIn(page["title"], out)
                self.assertRegex(page["image"], r"^https://(upload|thumb)\.wikimedia\.org/", page["title"])
        for kind in topics.KINDS:
            self.assertGreater(sum(topics.kind_of(t) == kind for t in found.values()), 300, kind)

    def test_every_file_a_page_needs_is_in_the_zip(self):
        import re
        from tools import publier
        files = publier.site()
        for page in ("site/index.html", "site/app.html", "site/manifeste.html", "site/piliers.html", "site/charte.html",
                     "site/transparence.html", "site/admin.html", "site/cgu.html", "site/confidentialite.html"):
            needed = re.findall(r'(?:src|href)="/?([\w./-]+\.(?:js|css|svg|png))"', files[page].decode("utf-8"))
            self.assertTrue(needed, page)
            for name in needed:
                self.assertIn("site/" + name, files, page)
        self.assertIn("site/app/apercu.js", files)

    def test_opidia_can_be_added_to_the_home_screen(self):
        """web/app/installer.json : ce que lit un téléphone pour poser l'icône. Chaque fichier cité existe, à la taille annoncée, et part dans le zip."""
        import json
        import struct
        from tools import publier
        files = publier.site()
        sheet = json.loads(files["site/app/installer.json"])
        self.assertEqual(("standalone", "/"), (sheet["display"], sheet["scope"]))
        self.assertIn("site" + sheet["start_url"], files)
        sizes = set()
        for icon in sheet["icons"]:
            data = files["site" + icon["src"]]
            self.assertEqual(b"\x89PNG", data[:4])
            self.assertEqual(icon["sizes"], "%dx%d" % struct.unpack(">II", data[16:24]))
            sizes.add((icon["sizes"], icon["purpose"]))
        self.assertLessEqual({("192x192", "any"), ("512x512", "any"), ("512x512", "maskable")}, sizes)
        for page in ("site/app.html", "site/index.html"):
            self.assertIn(b'<link rel="manifest" href="/app/installer.json">', files[page])
        app = files["site/app/app.js"].decode("utf-8")
        self.assertEqual(3, app.count('data-act="install"'))           # « Autre », les réglages, l'accueil d'après l'inscription
        self.assertEqual(3, app.count("(canInstall() ? "))             # et nulle part une fois l'app ajoutée

    def test_the_founding_texts_are_delivered_and_the_site_leads_to_them(self):
        """Le manifeste, les sept piliers, la charte et « Transparence et vérification » sont quatre pages à part
        (tools/manifeste.py les installe telles quelles). Elles mènent l'une à l'autre, et le site mène à elles."""
        import re
        from tools import publier
        files = publier.site()
        names = ("manifeste", "piliers", "charte", "transparence")
        site = files["site/index.html"].decode("utf-8")
        pages = {name: files["site/%s.html" % name].decode("utf-8") for name in names}
        self.assertEqual(len(re.findall(r'<a [^>]*href="manifeste\.html"', site)), 6)    # menu (deux fois), accueil, « Demandez à votre IA » (à télécharger), pied de page, « Votre avis sur Opidia » dans le simulateur
        self.assertIn("location.replace('manifeste.html')", site)                        # un ancien lien #manifesto y mène encore
        self.assertNotIn('id="manifesto"', site)
        foot = site[site.index('<nav class="foot-nav"'):]
        foot = foot[:foot.index("</nav>")]
        for name in ("manifeste", "charte", "transparence"):                             # le pied de page ; les sept piliers ont leur partie sur le site
            self.assertIn('href="%s.html"' % name, foot)
        home = site[site.index('<main id="home"'):site.index("</main>")]                 # l'accueil : la recherche, puis les cinq questions
        self.assertEqual(re.findall(r'<section [^>]*?(?:id="([^"]+)"|class="entrance")', home), ["", "questions"])
        views = set(re.findall(r'<(?:main|article|section) id="([^"]+)" class="view\b', site))
        for name in ("group-front", "simulator", "pioneers", "ask", "launch", "pillars", "trends", "story", "why-now", "team", "faq", "method", "rules", "terms", "privacy"):
            self.assertIn('<a href="#%s"' % name, foot)                                   # chaque page s'ouvre depuis le pied de page
        for name in views - {"home", "topic"}:
            self.assertRegex(site[site.index("var VIEWS = "):][:400] + site[site.index("var PILLARS = "):][:500], r"['\"]%s['\"]" % name)
        ids_site = set(re.findall(r'\bid="([^"]+)"', site))
        for name in set(re.findall(r'<a [^>]*href="#([^"$+]+)"', site)):                  # aucun lien dans le vide
            self.assertTrue(name in ids_site or name.startswith(("topic-", "question-")), name)
        for name in names:                                                               # ce que « Demandez à votre IA » donne à lire
            self.assertIn("<p data-raw>https://opidia.org/%s.html</p>" % name, site)
        ids = {name: set(re.findall(r'\bid="([^"]+)"', page)) for name, page in pages.items()}
        for name, page in pages.items():
            targets = set(re.findall(r'href="#([^"]+)"', page))
            self.assertTrue(targets, name)
            self.assertFalse(sorted(targets - ids[name]), name)                          # sommaire, notes, retours : aucun lien dans le vide
            self.assertIn('<a href="./" class="brand"', page)                            # le logo ramène à l'accueil du site
            self.assertIn('<link rel="canonical" href="https://opidia.org/%s.html">' % name, page)
            bar = page[page.index('class="booknav">'):]
            bar = bar[:bar.index("</div>")]
            self.assertEqual(re.findall(r'href="(\w*)(?:\.html)?#', bar),                  # la même navigation sur les quatre, dans le même ordre
                             ["" if other == name else other for other in names], name)
        for name, other in files.items():                                                # un lien vers un passage y mène, d'où qu'il parte
            if name.endswith((".html", ".js")):
                for target, anchor in re.findall(r'\b(manifeste|piliers|charte|transparence)\.html#([\w-]+)', other.decode("utf-8")):
                    self.assertIn(anchor, ids[target], "%s mène à %s.html#%s" % (name, target, anchor))

    def test_the_transparency_page_names_parts_of_the_code_delivered_with_it(self):
        """« Transparence et vérification » nomme des fonctions et des réglages du code, et mène au fichier qui les contient.
        Chacun doit exister, dans ce fichier-là, dans le code livré avec la page."""
        import re
        from tools import publier
        page = publier.site()["site/transparence.html"].decode("utf-8")
        link = r'<a href="https://github\.com/ouidev-web/opidia/blob/[^/"]+/([^"#]+)"'
        named = []
        for trail in re.findall(r'<div class="trail">(.*?)</div>', page, re.S):          # un fichier, puis ce qu'il faut y lire
            named += [(name, re.search(link, trail).group(1)) for name in re.findall(r"<code>(\w+)</code>", trail)]
        for part in re.findall(r"<p>(?:(?!</p>).)*?<code>(?:(?!</p>).)*</p>", page, re.S):    # dans une note : les noms, puis le fichier
            last = 0
            for found in re.finditer(link, part):
                named += [(name, found.group(1)) for name in re.findall(r"<code>(\w+)</code>", part[last:found.start()])]
                last = found.end()
        self.assertGreater(len(named), 20)
        self.assertEqual(len(re.findall(r"<code>", page)), len(named))                   # aucun nom n'échappe au contrôle
        for name, path in named:
            with open(os.path.join(ROOT, *path.split("/")), encoding="utf-8") as handle:
                self.assertRegex(handle.read(), r"(?m)^(\s*(def|function) %s\(|%s\s*=)" % (re.escape(name), re.escape(name)),
                                 "%s, dans %s" % (name, path))

    def test_no_function_of_a_page_hides_another(self):
        """Dans une page, deux fonctions du même nom au même niveau : la seconde prend la place de la première, sans rien dire,
        et tout ce qui appelait la première se casse à l'écran. Aucun test du serveur ne le verrait."""
        import collections
        import re
        for name in (("web", "app", "app.js"), ("web", "app", "apercu.js"), ("web", "index.html"), ("web", "admin.html")):
            with open(os.path.join(ROOT, *name), encoding="utf-8") as handle:
                found = collections.Counter(re.findall(r"^  function (\w+)\(", handle.read(), re.M))
            self.assertGreater(len(found), 5, name)
            self.assertEqual([one for one, times in found.items() if times > 1], [], name)

    def test_the_app_says_divided_opinions_as_the_founding_texts_do(self):
        """Les textes fondateurs écrivent « Avis divisés », affiché à la place de la mention dès 40 % de notes de chaque côté. La web app
        et le simulateur du site disent le même mot, à la même condition (split)."""
        def read(*path):
            with open(os.path.join(ROOT, *path), encoding="utf-8") as handle:
                return handle.read()
        page, app, site = read("web", "transparence.html"), read("web", "app", "app.js"), read("web", "index.html")
        self.assertIn("divided?'Avis divisés':word", page)                               # le calcul à cinq de « Transparence et vérification »
        self.assertIn("split: ['Avis divisés', 'Divided']", app)
        self.assertIn("function wordOf(x) { return x.split ? t('split') : verdict(x.median); }", app)
        self.assertIn('"Divided": "Avis divisés"', site)
        self.assertIn("word: tr(split ? 'Divided' : LNAME[m.i])", site)
        for text in (app, site):
            self.assertNotIn("vis partagés", text)

    def test_the_manifesto_in_english_covers_every_passage(self):
        """Le manifeste se lit en anglais quand l'anglais est la langue choisie (tools/manifeste.py, english). Chaque passage
        du document a sa traduction, avec les mêmes liens et les mêmes notes ; la page installée la porte, et son texte
        français est celui du document. Les trois autres textes n'ont pas de traduction."""
        import contextlib
        import io
        import re
        from tools import logotype, manifeste
        def read(*path):
            with open(os.path.join(ROOT, *path), encoding="utf-8") as handle:
                return handle.read()
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            source = manifeste.bare(read("textes", "fondateurs", "manifeste.html"))
            script = manifeste.english(source)
        self.assertNotIn("sans traduction", said.getvalue())                             # un passage nouveau ou changé
        self.assertNotIn("sans passage", said.getvalue())                                # une traduction dont le passage est parti
        page = read("web", "manifeste.html")
        self.assertIn(script, page)
        self.assertIn(manifeste.LANG_JS, page)
        self.assertLess(page.index(script), page.rindex("<script"))                      # posée avant le script du document
        body = lambda text: re.sub(r"<script\b.*?</script>", "", text[text.index("<body"):], flags=re.S)
        self.assertEqual(body(page).replace('<a href="./" class="brand" aria-label="Opidia, accueil du site">', "LOGO"),
                         body(source).replace(manifeste.LOGO, "LOGO").replace(logotype.WRITTEN, logotype.MARK))
        for call in set(re.findall(r'id="(v5-appel-[\w-]+)"', source)):                   # chaque appel de note est dans la traduction
            self.assertEqual(script.count('id=\\"%s\\"' % call), 1, call)
        for name in ("piliers", "charte", "transparence"):
            self.assertNotIn("opidia-lang", read("web", name + ".html"), name)

    def test_the_logo_is_the_same_everywhere(self):
        """Un seul dessin du logo (tools/logotype.py), sur chaque page, dans l'app et dans l'écran d'accueil animé."""
        import re
        from tools import logotype
        def read(*path):
            with open(os.path.join(ROOT, "web", *path), encoding="utf-8") as handle:
                return handle.read()
        rules = re.findall(r"\.logo (?:svg|\.lt)\{[^}]*\}", logotype.CSS)
        self.assertEqual(len(rules), 2)
        pages = sorted(name for name in os.listdir(os.path.join(ROOT, "web")) if name.endswith(".html"))
        self.assertIn("index.html", pages)
        for name in pages:
            page = read(name)
            self.assertNotIn(">pidia</span>", page, name)                                # plus de logo écrit avec une police
            self.assertEqual(page.count(logotype.LETTERS), 1, name)                      # les lettres, une seule fois par page
            self.assertIn('d="%s"' % logotype.RING, page, name)
            style = page + {"app.html": read("app", "app.css"), "communautes.html": read("app", "communautes.css"),
                            "admin.html": read("app", "app.css")}.get(name, "")
            for rule in rules:
                self.assertIn(rule, style, name)
        self.assertEqual(read("index.html").count('class="lt"'), read("index.html").count('<use href="#pidia">'))
        self.assertIn("var RING = '%s'" % logotype.RING, read("index.html"))
        self.assertIn("var O = '%s'" % logotype.RING, read("app", "app.js"))

    def test_the_terms_and_the_privacy_policy_are_delivered_and_linked(self):
        """Les conditions et la confidentialité (tools/conditions.py) : livrés, reliés entre eux et au site, sans script."""
        import re
        from tools import publier
        files = publier.site()
        site = files["site/index.html"].decode("utf-8")
        self.assertIn('href="cgu.html"', site)
        self.assertEqual(site.count('href="confidentialite.html"'), 2)                   # depuis Conditions et Confidentialité
        for name, other in (("cgu.html", "confidentialite.html"), ("confidentialite.html", "cgu.html")):
            page = files["site/" + name].decode("utf-8")
            self.assertNotIn('href="Opidia_', page)                                      # les noms des fichiers d'origine sont devenus ceux du site
            self.assertIn('href="%s' % other, page)
            self.assertIn('href="manifeste.html"', page)
            self.assertIn('<a class="brand" href="./"', page)
            self.assertEqual(len(re.findall(r"<script\b", page)), 1)                    # seulement le mode clair ou sombre du site


class Newspapers(unittest.TestCase):
    """La lecture d'une page, avec un petit serveur sur ce Mac."""

    def test_private_machines_are_never_opened(self):
        from server import press
        real = press.socket.getaddrinfo
        try:
            for ip in ("127.0.0.1", "10.0.0.5", "169.254.169.254", "192.168.1.1", "100.64.0.1", "0.0.0.0", "224.0.0.1"):
                press.socket.getaddrinfo = lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 80)), (2, 1, 6, "", (ip, 80))]
                with self.assertRaises(press.Unreadable, msg=ip):
                    press.fetch("http://piege.example.com/")
        finally:
            press.socket.getaddrinfo = real
        for url in ("http://localhost/", "http://127.0.0.1/", "file:///etc/passwd", "http://a.fr:22/", "http://u@a.fr/"):
            with self.assertRaises(press.Unreadable):
                press.fetch(url)

    def test_a_paper_is_called_by_its_name_only_when_it_is_on_the_list(self):
        from server import medias
        self.assertEqual(medias.name("lemonde.fr"), "Le Monde")
        self.assertEqual(medias.name("theguardian.com"), "The Guardian")
        self.assertEqual(medias.name("un-site-inconnu.fr"), "")                                # l'app écrit alors l'adresse du site
        self.assertTrue(all(isinstance(name, str) for name in medias.SITES.values()))

    def test_one_card_for_every_list_of_articles(self):
        """La carte d'un article : un seul dessin (fil.css), pour l'app et pour les groupes ; et un résumé rangé sous son article."""
        def read(*path):
            with open(os.path.join(ROOT, "web", *path), encoding="utf-8") as f:
                return f.read()
        shared = read("app", "fil.css")
        for page, sheet, script in (("app.html", "app.css", "app.js"), ("communautes.html", "communautes.css", "communautes.js")):
            html, code = read(page), read("app", script)
            self.assertLess(html.index("app/fil.css"), html.index("app/" + sheet), page)       # la feuille commune d'abord
            self.assertIn('id="loupe"', html, page)
            self.assertIn('id="add"', html, page)
            self.assertNotIn(".ncard{", read("app", sheet), sheet)
            self.assertIn("n-brief", code, script)
            self.assertNotIn("$('brief')", code, script)                                       # un identifiant ne sert qu'une fois dans une page
        for rule in (".feeds{", ".ncard{", ".acts{", ".push,.pill{", ".n-brief{"):
            self.assertEqual(shared.count("\n" + rule), 1, rule)
        self.assertEqual(read("app", "app.js").count("function newsCard("), 1)
        app, groups = read("app", "app.js"), read("app", "communautes.js")          # la barre du bas : deux pages, les mêmes onglets dans le même ordre, les mêmes dessins
        bar = re.findall(r"'(\w+)'", re.search(r"var BAR = \[(.*?)\];", app).group(1))
        tabs = re.findall(r"\['(\w*)', '(\w+)', '([^']+)'\]", re.search(r"var TABS = (.*?\]\]);", groups, re.S).group(1))
        self.assertEqual((["news", "popularity", "groups", "opinion", "ai"], ["infos", "rate", "groups", "feed", "reco"]), (bar, [x[1] for x in tabs]))
        for name, (_, _, drawing) in zip(bar, tabs):
            self.assertIn(drawing, app, name)

    def test_the_category_is_guessed_from_the_address(self):
        from server.press import guess_section
        for url, expected in (
                ("https://www.lemonde.fr/afrique/article/2026/12/16/soudan-des-frappes_1_3212.html", "politics"),
                ("https://www.lefigaro.fr/sports/football/un-match-20261216", "sports"),
                ("https://www.theguardian.com/environment/2026/dec/16/title", "environment"),
                ("https://www.bbc.com/news/articles/abc", ""), ("https://a.fr/sport", ""), ("https://a.fr/", "")):
            self.assertEqual(guess_section(url), expected, url)

    def test_redirects_gzip_accents_and_limits(self):
        import gzip
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer
        from server import press

        class Paper(BaseHTTPRequestHandler):
            def do_GET(self):
                pages = {"/old": (302, [("Location", "/%C3%A9t%C3%A9")], b""),
                         "/out": (302, [("Location", "http://127.0.0.1/secret")], b""),
                         "/loop": (302, [("Location", "/loop")], b""),
                         "/pdf": (200, [("Content-Type", "application/pdf")], b"x"),
                         "/down": (503, [("Content-Type", "text/html")], b"x"),
                         "/gone": (404, [("Content-Type", "text/html")], b"x"),
                         "/long": (200, [("Content-Type", "text/html")], b'<head><meta property="og:title" content="Long"></head>' + b"y" * 400000),
                         "/closed": (403, [("Content-Type", "text/html")], b"x"),
                         "/busy": (429, [("Content-Type", "text/html")], b"x"),
                         "/moved.jpg": (302, [("Location", "/a.jpg")], b""),
                         "/a.jpg": (200, [("Content-Type", "image/jpeg; charset=utf-8")], b"\xff\xd8photo"),
                         "/heavy.jpg": (200, [("Content-Type", "image/jpeg")], b"x" * (press.MAX_PICTURE + 1)),
                         "/a.svg": (200, [("Content-Type", "image/svg+xml")], b"<svg onload='x()'/>"),
                         "/%C3%A9t%C3%A9": (200, [("Content-Type", "text/html; charset=iso-8859-1"),
                                                 ("Content-Encoding", "gzip")],
                                           gzip.compress('<head><meta name="og:title" content="L\'été"></head>'.encode("latin-1") + b"y" * 10 ** 7))}
                status, headers, body = pages[self.path]
                self.send_response(status)
                for pair in headers + [("Content-Length", str(len(body)))]:
                    self.send_header(*pair)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Paper)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        real = press._connect

        def connect(parts):
            if not parts.hostname.endswith(".example.com"):
                raise AssertionError("ne devait pas être ouvert : " + parts.hostname)
            return press.http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        press._connect = connect
        try:
            url, page, whole = press.fetch("http://journal.example.com/old")
            self.assertEqual(url, "http://journal.example.com/%C3%A9t%C3%A9")
            self.assertLessEqual(len(page), press.MAX_PAGE)
            self.assertTrue(whole)
            with mock.patch.object(press, "REST", -1):                                # la suite tarde : le titre est déjà là, et on ne dit pas « illisible »
                found = press.look("http://journal.example.com/long")
                self.assertEqual((found["title"], found["tldr"]), ("Long", None))
            self.assertIs(press.look("http://journal.example.com/long")["tldr"], False)
            self.assertEqual(press.read_tags(url, page)["title"], "L'été")
            for path, final in (("out", True), ("loop", True), ("pdf", True), ("down", False)):
                with self.assertRaises(press.Unreadable) as caught:
                    press.fetch("http://journal.example.com/" + path)
                self.assertIs(caught.exception.final, final, path)
                self.assertFalse(caught.exception.missing, path)
            # « cette page n'existe pas » n'est pas « je ne vous ouvre pas » : la première réponse fait refuser l'article
            self.assertEqual(press.look("http://journal.example.com/gone"), {"title": "", "image": "", "missing": True})
            self.assertEqual(press.look("http://journal.example.com/closed"), {"title": "", "image": "", "tldr": False})
            self.assertIsNone(press.look("http://journal.example.com/down"))
            self.assertIsNone(press.look("http://journal.example.com/busy"))          # « trop de demandes » n'est pas un refus
            # une photo : lue jusqu'au bout, jamais un dessin qui contient du code, jamais une page, jamais trop lourde
            self.assertEqual(press.picture("http://journal.example.com/moved.jpg"), ("image/jpeg", b"\xff\xd8photo"))
            for path in ("heavy.jpg", "a.svg", "%C3%A9t%C3%A9", "closed", "out", "loop"):
                with self.assertRaises(press.Unreadable, msg=path):
                    press.picture("http://journal.example.com/" + path)
        finally:
            press._connect = real
            server.shutdown()
            server.server_close()

    def test_every_way_a_paper_announces_its_photos(self):
        from server.vignettes import announced
        def read(page):
            return announced("https://j.fr/monde/a.html", page, lambda url: "j.fr" in url)
        sheet = '<script type="application/ld+json">%s</script>'
        title = '<meta property="og:title" content="T">'
        news = sheet % '{"@graph":[{"@type":"Organization","name":"J","image":"/logo.png"},{"@type":"NewsArticle","headline":"La rentrée","image":{"@type":"ImageObject","%s":"/7.jpg"}}]}'
        everything = "<title>J</title>" + news % "url" + """<link rel="image_src" href="/6.jpg"><meta name="twitter:image:src" content="/5.jpg"><meta name="twitter:image" content="/4.jpg">
            <meta property="og:image:url" content="/3.jpg"><meta property="og:image" content="/2.jpg"><meta property="og:image" content="/2.jpg">
            <meta property="og:image:secure_url" content="https://j.fr/1.jpg"><meta content="France &amp; Europe" property="og:title">"""
        self.assertEqual(read(everything), ("France & Europe", ["https://j.fr/%d.jpg" % i for i in range(1, 8)]))
        for name in ("url", "contentUrl"):
            self.assertEqual(read(news % name), ("La rentrée", ["https://j.fr/7.jpg"]))
        self.assertEqual(read(title + '<meta property="og:image" content="b.jpg?w=1&amp;s=a%2Fb+c#x">'), ("T", ["https://j.fr/monde/b.jpg?w=1&s=a%2Fb+c"]))
        self.assertEqual(read(title + '<meta property="og:image" content="https://ailleurs.fr/x.jpg"><meta property="og:image" content="/ok.jpg">'), ("T", ["https://j.fr/ok.jpg"]))
        photo = '<meta property="og:image" content="/a.jpg">'
        self.assertEqual(read("<title>Êtes-vous un robot ?</title>" + photo), ("", []))          # une page de contrôle
        self.assertEqual(read('<meta property="og:type" content="article">' + photo), ("", ["https://j.fr/a.jpg"]))
        self.assertEqual(read(sheet % "{mal écrit}" + sheet % '{"@type":"Organization","image":"/logo.png"}'), ("", []))
        self.assertEqual(read(sheet % '[{"@type":"NewsArticle","headline":"A"},{"@type":"NewsArticle","headline":"B"}]'), ("", []))

    def test_a_vanished_photo_gives_way_to_the_next(self):
        from server import press
        answers = {}
        asked = []

        def ask(url, accept):
            asked.append(url[-1])
            if answers[url[-1]] is None:
                raise press.Unreadable("panne")
            status, body, size = answers[url[-1]]
            return url, mock.Mock(), mock.Mock(status=status, read=lambda n: body[:n], getheader=lambda name: size if name == "Content-Length" else "image/jpeg")
        ok, page, heavy = (200, b"\xff\xd8\xff" + b"x" * 99, None), (200, b"<html>erreur", None), (200, b"\xff\xd8\xff", str(press.MAX_PICTURE + 1))
        photos = ["https://j.fr/" + name for name in "abcd"]
        with mock.patch.object(press, "_ask", ask):
            for given, expected, tries in (
                    ((ok, ok, ok, ok), "a", "a"), (((404, b"", None), ok, ok, ok), "b", "ab"), ((page, ok, ok, ok), "b", "ab"), ((heavy, ok, ok, ok), "b", "ab"),
                    ((heavy, page, page, ok), "a", "abc"), ((page, page, page, ok), "", "abc"),              # trois essais au plus
                    (((403, b"", None), ok, ok, ok), "a", "a"), ((None, ok, ok, ok), "a", "a")):             # pas de réponse à ce serveur : on n'insiste pas, et l'adresse reste
                answers.update(zip("abcd", given))
                asked.clear()
                self.assertEqual((press._choose(photos)[-1:], "".join(asked)), (expected, tries))
            with mock.patch.object(press, "PATIENCE", 0):
                asked.clear()
                self.assertEqual((press._choose(photos), asked), (photos[0], []))
            self.assertEqual(press._choose([]), "")

    def test_photos_must_be_public_and_secure(self):
        from server.press import read_tags
        for value, expected in (("http://img.fr/a.jpg", "https://img.fr/a.jpg"), ("//img.fr/a.jpg", "https://img.fr/a.jpg"),
                                ("javascript:alert(1)", ""), ("data:image/png;base64,xx", ""), ("http://10.0.0.1/a.jpg", "")):
            tags = read_tags("https://j.fr/x", '<meta property="og:title" content="T"><meta property="og:image" content="%s">' % value)
            self.assertEqual(tags["image"], expected, value)


class OnAws(ApiTest):
    def event(self, method, path, body=None, cookies=(), query="", **headers):
        return {"rawPath": path, "rawQueryString": query, "cookies": list(cookies), "body": body,
                "headers": dict({"content-type": "application/json"}, **headers),
                "requestContext": {"http": {"method": method, "sourceIp": "1.2.3.4"}}}

    def test_lambda_round_trip(self):
        import base64
        from server.aws import handler
        answer = handler(self.event("POST", "/api/account", '{"code": "606060"}'), None)
        self.assertEqual(answer["statusCode"], 200)
        self.assertEqual(len(answer["cookies"]), 1)
        self.assertNotIn("Set-Cookie", answer["headers"])
        event = self.event("PUT", "/api/me", base64.b64encode(
            b'{"country": "FR", "sex": "F", "birth": "1999-12-31"}').decode(),
            [answer["cookies"][0].split(";")[0]])
        event["isBase64Encoded"] = True
        answer = handler(event, None)
        self.assertTrue(json.loads(answer["body"])["account"]["complete"])
        self.assertEqual(handler(self.event("GET", "/api/me", None), None)["statusCode"], 200)

    def test_errors_are_never_replaced_by_the_error_page_of_the_site(self):
        from server.aws import handler
        for body, code in (('{"code": "1"}', "code_format"), ('{"code": "303030"}', "code_unknown")):
            answer = handler(self.event("POST", "/api/session", body), None)
            self.assertEqual(json.loads(answer["body"])["error"], code)
            self.assertNotIn(answer["statusCode"], (200, 400, 403, 404, 405))

    def test_with_a_lock_only_cloudfront_is_answered(self):
        from server import aws
        kept, aws.ORIGIN = aws.ORIGIN, "valeur-d-essai-sans-valeur"
        try:
            for headers in ({}, {"x-opidia-origin": "autre-chose"}):       # appelée en direct, l'API ne répond pas
                answer = aws.handler(self.event("GET", "/api/version", **headers), None)
                self.assertEqual((answer["statusCode"], json.loads(answer["body"])["error"]), (409, "origin"))
            answer = aws.handler(self.event("GET", "/api/version", **{"x-opidia-origin": "valeur-d-essai-sans-valeur"}), None)
            self.assertEqual(answer["statusCode"], 200)
        finally:
            aws.ORIGIN = kept
        self.assertEqual(aws.handler(self.event("GET", "/api/version"), None)["statusCode"], 200)      # sans réglage, comme avant

    def test_the_pilot_does_not_open_without_the_lock(self):
        """Au pilote, tout le monde peut s'inscrire : sans le verrou, on appellerait l'API en direct en changeant
        d'adresse à chaque appel. Elle ne répond donc à rien, et dit quel réglage manque."""
        from server import accounts, aws
        kept, accounts.PHASE = accounts.PHASE, "pilote"
        try:
            for path in ("/api/version", "/api/me"):
                answer = aws.handler(self.event("GET", path), None)
                self.assertEqual((answer["statusCode"], json.loads(answer["body"])["error"]), (503, "setup"))
                self.assertIn("OPIDIA_ORIGIN", json.loads(answer["body"])["message"])
            lock, aws.ORIGIN = aws.ORIGIN, "valeur-d-essai-sans-valeur"
            try:
                answer = aws.handler(self.event("GET", "/api/version", **{"x-opidia-origin": "valeur-d-essai-sans-valeur"}), None)
                self.assertEqual((answer["statusCode"], json.loads(answer["body"])["phase"]), (200, "pilote"))
                self.assertEqual(aws.handler(self.event("GET", "/api/version"), None)["statusCode"], 409)
            finally:
                aws.ORIGIN = lock
        finally:
            accounts.PHASE = kept

    def test_visitor_address_behind_cloudfront(self):
        from server.aws import _visitor_ip
        event = self.event("GET", "/")          # l'adresse de la connexion : 1.2.3.4
        # Passé par CloudFront : la dernière adresse de X-Forwarded-For, celle qu'AWS écrit.
        self.assertEqual(_visitor_ip({}, event, True), "1.2.3.4")
        self.assertEqual(_visitor_ip({"x-forwarded-for": "5.6.7.8"}, event, True), "5.6.7.8")
        self.assertEqual(_visitor_ip({"x-forwarded-for": "faux, 2001:db8::1"}, event, True), "2001:db8::1")
        # Trouvé en ligne le 23 décembre 2026 : l'adresse de la connexion est déjà celle du visiteur, et il écrit
        # une fausse adresse devant. Avant, c'est la fausse qui était gardée.
        for forged in ("9.9.9.9, 1.2.3.4", "9.9.9.9, 8.8.8.8, 1.2.3.4", "1.2.3.4, 9.9.9.9, 1.2.3.4", " , 9.9.9.9,1.2.3.4 ,"):
            self.assertEqual(_visitor_ip({"x-forwarded-for": forged}, event, True), "1.2.3.4", forged)
        # Sans le verrou, rien ne dit qui a écrit X-Forwarded-For : il ne compte pas.
        self.assertEqual(_visitor_ip({"x-forwarded-for": "9.9.9.9"}, event, False), "1.2.3.4")
        # Cet en-tête, un visiteur peut l'écrire lui-même : on ne le croit pas.
        self.assertEqual(_visitor_ip({"cloudfront-viewer-address": "9.9.9.9:443",
                                      "x-forwarded-for": "6.6.6.6"}, event, True), "6.6.6.6")
        self.assertEqual(_visitor_ip({"cloudfront-viewer-address": "9.9.9.9:443"}, event, True), "1.2.3.4")

    def test_an_invented_address_does_not_lift_the_limit_per_address(self):
        """L'essai fait en ligne le 23 décembre 2026 : dix erreurs, chacune avec un X-Forwarded-For inventé.
        La onzième doit être refusée, comme sans l'en-tête."""
        from server import accounts, aws
        lock, aws.ORIGIN = aws.ORIGIN, "valeur-d-essai-sans-valeur"
        try:
            def attempt(n):
                answer = aws.handler(self.event("POST", "/api/session", '{"code": "303030"}', **{
                    "x-opidia-origin": "valeur-d-essai-sans-valeur", "x-forwarded-for": "10.0.0.%d, 1.2.3.4" % n}), None)
                return json.loads(answer["body"])["error"]
            self.assertEqual({attempt(n) for n in range(accounts.MAX_FAILS_PER_IP)}, {"code_unknown"})
            self.assertEqual(attempt(99), "too_many")
        finally:
            aws.ORIGIN = lock

    def test_without_a_setting_the_server_is_at_the_pilot(self):
        """La version 2026.12.24 ouvre le pilote : il ne faut plus rien régler pour y être."""
        env = {k: v for k, v in os.environ.items() if k != "OPIDIA_PHASE"}
        for value, phase in ((None, "pilote"), ("pilote", "pilote"), ("test", "test")):
            out = subprocess.run([sys.executable, "-c", "from server import accounts, topics; print(accounts.PHASE, topics.MIN_NOTES)"],
                                 cwd=ROOT, env=dict(env, PYTHONPATH=os.path.join(ROOT, "outils", "python"),
                                                    **({"OPIDIA_PHASE": value} if value else {})),
                                 capture_output=True, text=True, check=True).stdout.split()
            self.assertEqual(out, [phase, "5" if phase == "pilote" else "2"], value)


# ------------------------------------------------- la clé d'accès et le mode lecteur

# Des signatures faites par un autre programme (OpenSSL, le 21 décembre 2026) avec des clés d'essai, jetées
# depuis sauf RSA_D : elle sert ici à jouer le rôle d'un ordinateur à clé RSA. Elles ne protègent rien.
SIGNED = "Opidia : une personne, une voix.".encode("utf-8")
EC_X = int(
    "db2ea7b34b6fb1633976c1933895258c19370e4a3d72f713341290446b2fcf40", 16)
EC_Y = int(
    "65fb2bc8d81bf6edd6729b5b3cc069a7a55eb9be65eea1c55d9372964e7f80f2", 16)
EC_SIG = bytes.fromhex(
    "3046022100e3e1aa0ba540ae93ada08724b49fef33bc99e6382013f987b3510fdc3065ec24022100c95bbab4ae3b0260"
    "e4445e341d7a87dfacd57e1539ad10c51d73a90483445da1")
RSA_N = int(
    "e9e2c8842c5dca890a12401f7c095e7c1a4925977c133ffa0b476ffcd90fcb3021c92dc29bbf169742acb27f8c08402c"
    "863f0b4947f495c3cf87a326359d783c7c13751a7b02e55ce2555c049da5b516b86f327087ea8bb501287f7af074e801"
    "c6c81b966eb807c73acb825c8c4d9df5b1f811c18d8198e539f070b45cdf3672a314e147cc081d6bf92052ffc057e3c9"
    "7e491262f646c7bcf914478d659890223985981bead4449cec6678d22fe91c594b419e57e40f8ed3afaf023f0190abe7"
    "c328d4f164e3011b909c656ce8f901f8ce17977590ed14a682a75a255e121536f86f1e9dd1c8869bfbdb9c6911e7d756"
    "012de66d027b99c919e98c68692fdf33", 16)
RSA_D = int(
    "8a36ebba3821c113d4f0ce160d0dd8594c8b577cbae50154b99fa0cd7254c40590a1bbba1aa2052ea4473c40e5b6e67d"
    "a963ce3ea31825fd0e4220a6eede3cf4b97a2224e0f6e82648d69ac75b86568ab3b97abc4785d2c3c78870356dae1881"
    "1c409b14fe1f20f19a8c33608fc53a88bc8055b5e4f2e630e8596fb116850e3df56ef04e2979a313a3d4848fce4250e5"
    "e890dd49c21aa824a459c76b8c3a45bb338265ad88dcca1b7ff5f2c8a3152bae62f5b958f01a020f5ad133d662557663"
    "83ae4b26c2a254e17a2f584fbc028dc087672993ffc58dc0aa3be7b59a9f83dda1f0442a8840cf94c7af9419eab3e08b"
    "4308954bdabea7cefcaa4405b75df699", 16)
RSA_SIG = bytes.fromhex(
    "28e2fda8fd6d1158d35e67e0f4aa31fc4186b07154e6e63af1001e3cd8c25303965924c4fde5d54f22d9ec59ed83526a"
    "4b3c4f4edeeb55fc43c07129a5da759f414c51d3050fa79980b196bc81070f10cf87a5cda5ccd4d9a3c63f47c32b5ad1"
    "61b93ffff38941f3cc19a37099771531bc84d26b1f18fd72d8a0f3325e8b6233ac55288120d80b9f2baa488e7033ed6d"
    "de59cbb160820a0a4e9c418be11a1d2d6eb9ad50ba0c9e3855ddcc2cf0a9e469643d23ec564fde0246d5ca73d5fec0b8"
    "df15d7d9b621be035f22b30bf8e03be6ba21e5cda7b8a63eeb9a3d49fe689a1062589aa6f53c894ab2757196bf4bd172"
    "9d7c880b13caec137a3dd43d635e24b5")


def _b64(data: bytes) -> str:
    import base64
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _cbor(value) -> bytes:
    """Écrit du CBOR : juste ce qu'un appareil envoie pour une clé d'accès."""
    def head(major, n):
        if n < 24:
            return bytes([major << 5 | n])
        size = 1 if n < 256 else 2 if n < 65536 else 4
        return bytes([major << 5 | {1: 24, 2: 25, 4: 26}[size]]) + n.to_bytes(size, "big")
    if isinstance(value, bool):
        return bytes([0xF5 if value else 0xF4])
    if isinstance(value, int):
        return head(0, value) if value >= 0 else head(1, -1 - value)
    if isinstance(value, bytes):
        return head(2, len(value)) + value
    if isinstance(value, str):
        return head(3, len(value.encode("utf-8"))) + value.encode("utf-8")
    if isinstance(value, list):
        return head(4, len(value)) + b"".join(_cbor(v) for v in value)
    return head(5, len(value)) + b"".join(_cbor(k) + _cbor(v) for k, v in value.items())


def _der(r: int, s: int) -> bytes:
    def number(n):
        raw = n.to_bytes(33, "big").lstrip(b"\x00") or b"\x00"
        return b"\x02" + bytes([len(raw) + (raw[0] >> 7)]) + (b"\x00" if raw[0] >> 7 else b"") + raw
    body = number(r) + number(s)
    return b"\x30" + bytes([len(body)]) + body


class Device:
    """Un faux téléphone : il fabrique une clé, la garde, et signe les défis. kind : "ec" (ES256) ou "rsa" (RS256)."""

    def __init__(self, kind="ec", site="https://opidia.test", rp="opidia.test"):
        import hashlib
        import secrets
        from server import passkey
        self.kind, self.site, self.rp = kind, site, hashlib.sha256(rp.encode()).digest()
        self.id = secrets.token_bytes(20)
        if kind == "ec":
            self.d = secrets.randbelow(passkey._N - 1) + 1
            x, y = passkey.times(self.d, passkey._G)
            self.cose = {1: 2, 3: -7, -1: 1, -2: x.to_bytes(32, "big"), -3: y.to_bytes(32, "big")}
        else:
            self.cose = {1: 3, 3: -257, -1: RSA_N.to_bytes(256, "big"), -2: b"\x01\x00\x01"}

    def sign(self, message: bytes) -> bytes:
        import hashlib
        import secrets
        from server import passkey
        digest = hashlib.sha256(message).digest()
        if self.kind == "rsa":
            padded = b"\x00\x01" + b"\xff" * (256 - 3 - 19 - 32) + b"\x00" + passkey._SHA256 + digest
            return pow(int.from_bytes(padded, "big"), RSA_D, RSA_N).to_bytes(256, "big")
        k = secrets.randbelow(passkey._N - 1) + 1
        r = passkey.times(k, passkey._G)[0] % passkey._N
        s = pow(k, -1, passkey._N) * (int.from_bytes(digest, "big") + r * self.d) % passkey._N
        return _der(r, s)

    def client(self, kind, challenge, origin=None) -> bytes:
        return json.dumps({"type": "webauthn." + kind, "challenge": challenge,
                           "origin": origin or self.site, "crossOrigin": False}).encode("utf-8")

    def create(self, options, origin=None, flags=0x45) -> dict:
        data = self.rp + bytes([flags]) + (0).to_bytes(4, "big") + bytes(16) \
            + len(self.id).to_bytes(2, "big") + self.id + _cbor(self.cose)
        return {"id": _b64(self.id), "type": "public-key",
                "clientDataJSON": _b64(self.client("create", options["publicKey"]["challenge"], origin)),
                "attestationObject": _b64(_cbor({"fmt": "none", "attStmt": {}, "authData": data}))}

    def get(self, options, origin=None, flags=0x05) -> dict:
        import hashlib
        client = self.client("get", options["publicKey"]["challenge"], origin)
        data = self.rp + bytes([flags]) + (7).to_bytes(4, "big")
        return {"id": _b64(self.id), "type": "public-key", "clientDataJSON": _b64(client),
                "authenticatorData": _b64(data), "signature": _b64(self.sign(data + hashlib.sha256(client).digest()))}


class Version(unittest.TestCase):
    """Le numéro de version : le même sur les pages et dans la bouche du serveur."""

    def test_the_code_page_holds_every_file_of_the_server(self):
        from server import source, version
        text, here = source.text(), os.path.join(ROOT, "server")
        self.assertIn("Version " + version.VERSION, text)
        for name in os.listdir(here):
            if name.endswith(".py") and name not in source.ABSENT:
                with open(os.path.join(here, name), encoding="utf-8") as handle:
                    self.assertIn(handle.read(), text, name)
        for word in re.findall(r"(\w+) (?:et (\w+) )?dans (\w+)\.py", source.HEAD):       # les fonctions citées existent
            with open(os.path.join(here, word[2] + ".py"), encoding="utf-8") as handle:
                code = handle.read()
            for name in filter(None, word[:2]):
                self.assertRegex(code, r"(?m)^(def )?%s\b" % name, name)
        self.assertTrue(source.page().startswith(b"\xef\xbb\xbf"))                      # les accents, même sans en-tête
        kept, source.FILES = source.FILES, source.FILES[1:]
        try:
            self.assertRaises(RuntimeError, source.text)                                # un fichier oublié : pas de page
        finally:
            source.FILES = kept

    def test_the_pages_show_the_version_of_the_server(self):
        from server import version
        for path in version.PAGES:
            with open(os.path.join(ROOT, path), encoding="utf-8") as page:
                seen = version.shown(page.read())
            self.assertTrue(seen, path)
            self.assertEqual(set(seen), {version.VERSION}, path)
        with open(os.path.join(ROOT, "web", "transparence.html"), encoding="utf-8") as page:      # ses liens mènent au code de cette version
            linked = set(re.findall(r"github\.com/ouidev-web/opidia/blob/([^/]+)/", page.read()))
        self.assertEqual(linked, {version.VERSION})

    def test_the_address_of_the_code(self):
        """Une adresse https, ou rien : jamais un texte quelconque glissé dans les pages."""
        import importlib
        from server import version
        kept = os.environ.get("OPIDIA_CODE")
        try:
            for given, expected in (("https://github.com/opidia/opidia", "https://github.com/opidia/opidia"),
                                    ("", ""), ("http://exemple.org/code", ""),
                                    ("javascript:alert(1)", ""), ('https://exemple.org/"><script>', "")):
                os.environ["OPIDIA_CODE"] = given
                self.assertEqual(importlib.reload(version).CODE, expected, given)
        finally:
            os.environ.pop("OPIDIA_CODE", None)
            if kept is not None:
                os.environ["OPIDIA_CODE"] = kept
            importlib.reload(version)

    def test_no_field_makes_a_phone_zoom_and_no_menu_widens_the_page(self):
        """Sous 16 pixels, l'iPhone agrandit la page dès qu'on touche un champ, et la laisse décalée. Un menu posé sur un texte se coupe à ses bords."""
        styles = {}
        for path in (("app", "app.css"), ("app", "fil.css"), ("app", "communautes.css"), ("index.html",)):
            with open(os.path.join(ROOT, "web", *path), encoding="utf-8") as handle:
                text = handle.read()
            text = "".join(re.findall(r"<style>(.*?)</style>", text, re.S)) if path[-1] == "index.html" else text
            styles[path[-1]] = re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", text, flags=re.S))
            self.assertGreater(len(styles[path[-1]]), 20, path)
        for name, rules in styles.items():
            for where, rule in rules:
                size = re.search(r"font(?:-size)?:[^;]*?(\d*\.?\d+)(rem|px)", rule)
                if size and re.search(r"(?<![\w.#-])(input|select|textarea)(?![\w-])(?!::)[^\s,>+~]*\s*(,|$)", where.strip()):
                    self.assertGreaterEqual(float(size.group(1)) * (16 if size.group(2) == "rem" else 1), 16, "%s : %s" % (name, where.strip()))
                if where.strip().endswith(".over select"):
                    self.assertIn("overflow:hidden", rule, name)
        self.assertTrue(any(w.strip().endswith(".over select") for w, _ in styles["fil.css"]) and any(w.strip().endswith(".over select") for w, _ in styles["index.html"]))


class Signatures(unittest.TestCase):
    """Le contrôle des signatures, comparé à d'autres programmes : il ne doit rien accepter à tort."""

    def test_the_curve(self):
        from server import passkey
        self.assertTrue(passkey.on_curve(*passkey._G))
        self.assertIsNone(passkey.times(passkey._N, passkey._G))
        self.assertEqual(passkey.times(passkey._N + 1, passkey._G), passkey._G)

    def test_es256_as_openssl_and_as_the_standard(self):
        from server.passkey import es256, times, _G
        self.assertTrue(es256(EC_X, EC_Y, SIGNED, EC_SIG))
        self.assertFalse(es256(EC_X, EC_Y, SIGNED + b"!", EC_SIG))
        self.assertFalse(es256(EC_X, EC_Y, SIGNED, EC_SIG[:-1] + bytes([EC_SIG[-1] ^ 1])))
        self.assertFalse(es256(EC_X, EC_Y + 1, SIGNED, EC_SIG))                 # un point hors de la courbe
        # RFC 6979, annexe A.2.5 : courbe P-256, SHA-256
        secret = 0xC9AFA9D845BA75166B5C215767B1D6934E50C3DB36E89B127B8A622B120F6721
        x = 0x60FED4BA255A9D31C961EB74C6356D68C049B8923B61FA6CE669622E60F29FB6
        y = 0x7903FE1008B8BC99A41AE9E95628BC64F2F1B20C2D7E9F5177A3C294D4462299
        self.assertEqual(times(secret, _G), (x, y))
        sample = _der(0xEFD48B2AACB6A8FD1140DD9CD45E81D69D2C877B56AAF991C34D0EA84EAF3716,
                      0xF7CB1C942D657C41D436C7A1B6E29F65F3E900DBB9AFF4064DC4AB2F843ACDA8)
        test = _der(0xF1ABB023518351CD71D881567B1EA663ED3EFCF6C5132B354F28D3B0B7D38367,
                    0x019F4113742A2B14BD25926B49C649155F267E60D3814B4C0CC84250E46F0083)
        self.assertTrue(es256(x, y, b"sample", sample))
        self.assertTrue(es256(x, y, b"test", test))
        self.assertFalse(es256(x, y, b"test", sample))
        for broken in (b"", b"\x30\x00", _der(0, 1), _der(1, 0), sample + b"\x00", sample[:-2],
                       _der(2 ** 256 - 1, 5)):
            self.assertFalse(es256(x, y, b"sample", broken), broken)

    def test_rs256_as_openssl(self):
        from server.passkey import rs256
        self.assertTrue(rs256(RSA_N, 65537, SIGNED, RSA_SIG))
        self.assertFalse(rs256(RSA_N, 65537, SIGNED + b"!", RSA_SIG))
        self.assertFalse(rs256(RSA_N, 65537, SIGNED, RSA_SIG[:-1] + bytes([RSA_SIG[-1] ^ 1])))
        self.assertFalse(rs256(RSA_N, 65537, SIGNED, RSA_SIG[1:]))
        self.assertFalse(rs256(RSA_N, 1, SIGNED, RSA_SIG))                       # e = 1 : la « signature » serait le message
        self.assertFalse(rs256(RSA_N, 65537, SIGNED, (RSA_N + 5).to_bytes(256, "big")))

    def test_cbor(self):
        from server.passkey import cbor
        value = {"fmt": "none", "attStmt": {}, "authData": bytes(range(200)), "n": [1, -7, -257, 70000, True, False]}
        self.assertEqual(cbor(_cbor(value)), (value, len(_cbor(value))))
        self.assertEqual(cbor(b"\x00" + _cbor({1: 2}), 1), ({1: 2}, 4))
        for broken in (b"", b"\x5f", b"\x9f\xff", b"\xfb" + bytes(8), b"\x58\x10abc", b"\x9b" + b"\xff" * 8,
                       b"\xa1\x80\x00", b"\x81" * 9 + b"\x00", b"\x63\xff\xfe\xfd"):
            with self.assertRaises((ValueError, IndexError, UnicodeDecodeError), msg=broken):
                cbor(broken)


class Pilot(ApiTest):
    """Le pilote : on entre avec une clé d'accès, on lit tout de suite, et on dit qui on est au moment de noter."""

    def setUp(self):
        super().setUp()
        from server import accounts
        self._phase, accounts.PHASE = accounts.PHASE, "pilote"
        os.environ["OPIDIA_SITE"] = "https://opidia.test"

    def tearDown(self):
        from server import accounts
        accounts.PHASE = self._phase
        os.environ.pop("OPIDIA_SITE", None)
        super().tearDown()

    def enter(self, device, who=None, new=True, **change):
        """Le navigateur demande un défi, l'appareil répond, le navigateur envoie la réponse."""
        who = who or Person()
        asked = who.ok("POST", "/api/passkey/" + ("new" if new else "in"))
        answer = device.create(asked, **change) if new else device.get(asked, **change)
        return who, asked, who.call("POST", "/api/account" if new else "/api/session", {"credential": answer})

    def test_failed_entries_never_close_the_door_to_everyone(self):
        from server import accounts
        phone = Device()
        self.enter(phone)
        for n in range(accounts.MAX_FAILS_TOTAL + 5):                                   # beaucoup d'essais ratés, de partout
            accounts.failed(self.db, "203.0.113.%d" % n)
        self.assertEqual(self.enter(phone, new=False)[2][0], 200)

    def test_anyone_can_ask_which_version_answers(self):
        from server import app, version
        self.assertEqual(Person().ok("GET", "/api/version"), {"version": version.VERSION, "phase": "pilote", "code": None, "communautes": True})
        kept, app.CODE = app.CODE, "https://exemple.org/opidia"
        try:
            self.assertEqual(Person().ok("GET", "/api/version")["code"], "https://exemple.org/opidia")
        finally:
            app.CODE = kept

    def test_a_key_then_read_then_say_who_you_are_to_rate(self):
        phone = Device()
        who, asked, (status, made) = self.enter(phone)
        self.assertEqual(status, 200, made)
        options = asked["publicKey"]
        self.assertEqual((options["rp"], options["attestation"], options["authenticatorSelection"]["residentKey"]),
                         ({"name": "Opidia", "id": "opidia.test"}, "none", "required"))
        self.assertEqual([p["alg"] for p in options["pubKeyCredParams"]], [-7, -257])
        self.assertEqual((made["account"]["pseudo"], made["account"]["complete"]), (options["user"]["name"], False))
        self.assertIn("HttpOnly", who.cookie_options)
        kept = self.db.accounts.find_one()
        self.assertEqual(sorted(kept["key"]), ["alg", "id", "x", "y"])                  # la clé publique, rien d'autre
        self.assertNotIn("code", kept)
        self.assertNotIn(options["user"]["id"], json.dumps(kept, default=str))          # l'identifiant tiré n'est pas gardé
        self.assertEqual(self.db.challenges.count_documents({}), 0)                     # un défi ne sert qu'une fois
        seen = who.ok("GET", "/api/me")
        self.assertEqual((seen["phase"], seen["balance"]["comments"] > 0, seen["account"]["complete"]), ("pilote", True, False))
        # Le mode lecteur : tout se lit avec la clé seule
        for path in ("/api/rank", "/api/hot", "/api/deck", "/api/pile", "/api/papers", "/api/topics/Q90", "/api/topics/Q90/comments",
                     "/api/links", "/api/blogs", "/api/feed", "/api/search?q=paris"):
            self.assertEqual(who.call("GET", path)[0], 200, path)
        self.assertEqual(who.call("POST", "/api/topics", {"lang": "fr", "title": "Inception"})[0], 200)
        # ... et rien ne s'écrit
        for method, path, body in (("PUT", "/api/topics/Q90/rating", {"value": 3}),
                                   ("POST", "/api/comments", {"kind": "topic", "target": "Q90", "text": "Bonjour"}),
                                   ("POST", "/api/links", {"url": "https://www.lemonde.fr/a.html", "title": "Un titre"}),
                                   ("POST", "/api/blogs", {"title": "Titre", "text": "x" * 300, "section": "society"}),
                                   ("PUT", "/api/push", {"kind": "link", "id": "0" * 24, "value": 1}),
                                   ("PUT", "/api/voice", {"section": "society", "to": "Quelquun"})):
            self.error((403, "incomplete"), who.call(method, path, body))
        self.error((404, "profile"), who.call("GET", "/api/people/" + made["account"]["pseudo"]))
        who.ok("PUT", "/api/me", {"country": "FR", "sex": "F", "birth": "1990"})
        self.assertEqual(who.ok("PUT", "/api/topics/Q90/rating", {"value": 3})["rated"], True)
        # Revenir : la même clé ouvre le même compte, depuis un autre navigateur
        back, _, (status, found) = self.enter(phone, new=False)
        self.assertEqual((status, found["account"]["pseudo"], found["account"]["complete"]),
                         (200, made["account"]["pseudo"], True))
        self.assertEqual(back.ok("GET", "/api/topics/Q90")["rated"], True)

    def test_a_computer_with_an_rsa_key(self):
        laptop = Device("rsa")
        _, _, (status, made) = self.enter(laptop)
        self.assertEqual(status, 200, made)
        self.assertEqual(sorted(self.db.accounts.find_one()["key"]), ["alg", "e", "id", "n"])
        _, _, (status, found) = self.enter(laptop, new=False)
        self.assertEqual((status, found["account"]["pseudo"]), (200, made["account"]["pseudo"]))

    def test_what_is_refused(self):
        from server import accounts
        phone = Device()
        self.error((400, "key_refused"), self.enter(phone, origin="https://opidia.test.evil.example")[2])   # un autre site
        self.error((400, "key_refused"), self.enter(Device(rp="evil.example"))[2])
        self.error((400, "key_refused"), self.enter(phone, flags=0x44)[2])              # personne n'était là
        self.error((400, "key_refused"), self.enter(phone, flags=0x05)[2])              # pas de clé dans la réponse
        self.assertEqual(self.db.accounts.count_documents({}), 0)
        who = Person()
        self.error((400, "key_refused"), who.call("POST", "/api/account", {"code": "123456"}))     # plus de code au pilote
        self.error((400, "key_refused"), who.call("POST", "/api/account", {"credential": "x"}))
        self.error((400, "key_refused"), who.call("POST", "/api/session", {}))
        asked = who.ok("POST", "/api/passkey/new")
        answer = phone.create(asked)
        self.assertEqual(who.call("POST", "/api/account", {"credential": answer})[0], 200)
        self.error((400, "key_expired"), who.call("POST", "/api/account", {"credential": answer}))  # rejouer la même réponse
        self.error((400, "key_expired"), Person().call("POST", "/api/account", {"credential": Device().create(
            {"publicKey": {"challenge": "A" * 43}})}))                                   # un défi que nous n'avons pas tiré
        again = Person().ok("POST", "/api/passkey/new")                                  # une clé déjà inscrite
        self.error((409, "key_taken"), Person().call("POST", "/api/account", {"credential": phone.create(again)}))
        self.assertEqual(self.db.accounts.count_documents({}), 1)
        # Entrer
        self.error((404, "key_unknown"), self.enter(Device(), new=False)[2])
        self.error((400, "key_refused"), self.enter(phone, new=False, origin="https://evil.example")[2])
        self.error((400, "key_refused"), self.enter(phone, new=False, flags=0x04)[2])
        thief = Device()
        thief.id = phone.id                                                             # la bonne clé, signée par un autre
        self.error((400, "key_refused"), self.enter(thief, new=False)[2])
        new_one = Person().ok("POST", "/api/passkey/new")                                # un défi « créer » ne sert pas à entrer
        self.error((400, "key_expired"), Person().call("POST", "/api/session", {"credential": phone.get(new_one)}))
        late = Person().ok("POST", "/api/passkey/in")
        self.db.challenges.update_many({}, {"$set": {"expires_at": datetime.datetime.now(datetime.timezone.utc)}})
        self.error((400, "key_expired"), Person().call("POST", "/api/session", {"credential": phone.get(late)}))
        self.assertEqual(self.enter(phone, new=False)[2][0], 200)
        for _ in range(accounts.MAX_FAILS_PER_IP):                                      # deviner à la chaîne : arrêté
            self.enter(Device(), new=False)
        self.error((429, "too_many"), self.enter(phone, new=False)[2])

    def test_the_version_of_test_keeps_its_code(self):
        from server import accounts
        accounts.PHASE = "test"
        self.error((404, "phase"), Person().call("POST", "/api/passkey/new"))
        self.error((404, "phase"), Person().call("POST", "/api/passkey/in"))
        seen = Person().ok("GET", "/api/version")
        self.assertEqual((seen["phase"], bool(seen["version"])), ("test", True))
        self.assertEqual(self.person().ok("GET", "/api/me")["phase"], "test")

    def test_accounts_with_a_code_and_accounts_with_a_key_live_together(self):
        from server import accounts, app, db
        self.db.accounts.drop_indexes()
        self.db.accounts.create_index("code", unique=True)              # l'index d'avant : un code obligatoire
        app._ready.clear()
        accounts.PHASE = "test"
        old = self.person()
        accounts.PHASE = "pilote"
        for _ in range(2):                                              # deux comptes sans code : l'ancien index l'interdisait
            self.assertEqual(self.enter(Device())[2][0], 200)
        index = self.db.accounts.index_information()
        self.assertEqual(index["code_1"]["partialFilterExpression"], {"code": {"$exists": True}})
        self.assertEqual(index["key.id_1"]["partialFilterExpression"], {"key.id": {"$exists": True}})
        self.assertEqual(old.ok("GET", "/api/me")["account"]["complete"], True)
        db.ensure_indexes(self.db)                                      # une deuxième fois : sans effet

    def test_the_opening_day_erases_what_the_test_version_left(self):
        """tools/ouvrir_pilote.py : plus rien des comptes de test, les sujets restent, à zéro note.
        Et dès qu'un compte a une clé d'accès, l'outil ne touche plus à rien."""
        import importlib.util
        from server import accounts
        spec = importlib.util.spec_from_file_location("ouvrir_pilote", os.path.join(ROOT, "tools", "ouvrir_pilote.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        accounts.PHASE = "test"
        ann, bob = self.person(), self.person()
        ann.ok("PUT", "/api/topics/Q90/rating", {"value": 10})
        bob.ok("PUT", "/api/topics/Q90/rating", {"value": "none"})
        ann.ok("POST", "/api/comments", {"kind": "topic", "target": "Q90", "text": "Un essai.", "parent": None})
        self.assertEqual(self.db.topics.find_one({"_id": "Q90"})["stats"]["n"], 1)
        topics = self.db.topics.count_documents({})
        before = tool.empty(self.db)
        self.assertEqual((before["accounts"], before["ratings"], before["comments"]), (2, 2, 1))
        self.assertEqual(set(tool.counts(self.db).values()), {0})
        self.assertEqual(self.db.topics.count_documents({}), topics)
        self.assertEqual(self.db.topics.find_one({"_id": "Q90"})["stats"], {"n": 0, "sum": 0, "dist": [0, 0, 0, 0, 0], "none": 0})
        accounts.PHASE = "pilote"
        who, _, (status, _) = self.enter(Device())
        self.assertEqual(status, 200)
        self.assertEqual(who.ok("GET", "/api/topics/Q90")["n"], 0)
        with self.assertRaises(RuntimeError):
            tool.empty(self.db)
        self.assertEqual(self.db.accounts.count_documents({}), 1)



class Roles(ApiTest):
    """Le rangement par rôle : qui décide, ce qui part chez l'IA, et les classements plus fins."""

    PERSON = {"lang": "fr", "title": "Ada Lovelace"}

    def setUp(self):
        super().setUp()
        from server import ia
        PAGES[("fr", "Ada Lovelace")] = ("Q7259", ["Q5"], {"enwiki": "Ada Lovelace"})
        self.sent, self.reply = [], {"role1": "scientifique", "preuve1": "description fr", "role2": None, "preuve2": None}
        self._send, ia._send = ia._send, self.ai
        os.environ["OPIDIA_AI_KEY"] = "clef-de-test"

    def tearDown(self):
        from server import ia
        ia._send = self._send
        os.environ.pop("OPIDIA_AI_KEY", None)
        PAGES.pop(("fr", "Ada Lovelace"), None)
        super().tearDown()

    def ai(self, body, key, timeout=None):
        self.sent.append((body, key))
        if self.reply is None:
            raise OSError("en panne")
        return {"choices": [{"message": {"content": json.dumps(self.reply)}}]}

    def test_a_person_gets_the_role_the_ai_read_and_the_category_follows(self):
        someone = self.person()
        topic = someone.ok("POST", "/api/topics", self.PERSON)
        self.assertEqual((topic["roles"], topic["why"], topic["role_by"]), (["scientifique"], ["description fr"], "ia"))
        self.assertEqual((topic["kind"], topic["group"]), ("people", "p-science"))
        someone.ok("GET", "/api/topics/Q7259")
        self.assertEqual(len(self.sent), 1)                     # rangée une fois : on ne redemande pas

    def test_only_the_public_page_goes_to_the_ai(self):
        someone = self.person()
        someone.ok("POST", "/api/topics", self.PERSON)
        body, key = self.sent[0]
        self.assertEqual(key, "clef-de-test")
        self.assertEqual([m["role"] for m in body["messages"]], ["system", "user"])
        card = json.loads(body["messages"][1]["content"])
        self.assertEqual(card, {"titre": "Ada Lovelace", "description": "description fr", "debut": "Texte."})
        whole = json.dumps(body, ensure_ascii=False)
        for secret in (someone.pseudo, someone.code, someone.ip, "clef-de-test"):
            self.assertNotIn(secret, whole)

    def open_thing(self, reply, qid="Q99990002", title="Tarte du test"):
        """Ouvre la page d'un sujet absent du catalogue ; reply : ce que répond la fausse IA."""
        PAGES[("fr", title)] = (qid, [], {})
        self.reply = reply
        try:
            return self.person().ok("POST", "/api/topics", {"lang": "fr", "title": title})
        finally:
            del PAGES[("fr", title)]

    def test_a_topic_gets_the_rubric_the_ai_read_and_its_section_follows(self):
        topic = self.open_thing({"rubrique": "dessert", "preuve": "description fr"})
        self.assertEqual((topic["roles"], topic["why"], topic["role_by"]), (["dessert"], ["description fr"], "ia"))
        self.assertEqual((topic["kind"], topic["group"], topic["category"], topic["closed"]), ("things", "culture", "food", None))
        self.assertEqual(json.loads(self.sent[0][0]["messages"][1]["content"]),
                         {"titre": "Tarte du test", "description": "description fr", "debut": "Texte."})      # rien d'autre
        self.person().ok("GET", "/api/topics/Q99990002")
        self.assertEqual(len(self.sent), 1)                     # rangé une fois : on ne redemande pas

    def test_a_topic_keeps_its_category_when_no_rubric_fits_or_the_proof_is_invented(self):
        from server import roles
        topic = self.open_thing({"rubrique": "autre_sujet", "preuve": ""})
        self.assertEqual((topic["roles"], topic["kind"]), ([], "things"))
        self.assertEqual(self.db.topics.find_one({"_id": "Q99990002"})["role_version"], roles.VERSION)
        other = self.open_thing({"rubrique": "dessert", "preuve": "une tarte aux pommes"}, "Q99990003", "Autre tarte du test")
        self.assertEqual((other["roles"], "role_version" in self.db.topics.find_one({"_id": "Q99990003"})), ([], False))
        self.person().ok("PUT", "/api/topics/Q99990003/rating", {"value": 3})      # elle se note quand même

    def test_a_religion_or_a_community_read_by_the_ai_is_closed(self):
        for qid, rubric, reason in (("Q99990004", "religion", "foi"), ("Q99990005", "communaute", "groupe")):
            topic = self.open_thing({"rubrique": rubric, "preuve": "description fr"}, qid, "Page " + rubric)
            self.assertEqual((topic["roles"], topic["closed"]), ([rubric], reason))
            someone = self.person()
            status, data = someone.call("PUT", "/api/topics/%s/rating" % qid, {"value": 3})
            self.assertEqual((status, data["error"]), (403, "closed"))
            self.assertNotIn(qid, [r["id"] for r in someone.ok("GET", "/api/rank?kind=things&group=society")["rows"]])
            self.error((400, "rank"), someone.call("GET", "/api/rank?kind=things&group=society&role=" + rubric))

    def test_a_rubric_without_its_words_in_the_page_is_refused(self):
        from server import ia
        card = {"titre": "Tarte Tatin", "description": "dessert français", "debut": "La tarte Tatin est une tarte aux pommes."}
        self.assertEqual(ia.check_topic({"rubrique": "dessert", "preuve": "dessert  français"}, card),
                         {"roles": ["dessert"], "why": ["dessert français"]})
        for answer in ({"rubrique": "dessert", "preuve": "gâteau breton"}, {"rubrique": "acteur", "preuve": "dessert français"},
                       {"rubrique": "dessert", "preuve": None}, {"rubrique": None, "preuve": "dessert français"}, "pas une réponse"):
            self.assertIsNone(ia.check_topic(answer, card), answer)

    def test_every_rubric_has_a_section_and_a_name_on_screen(self):
        from server import categories, roles, topics
        known = {c["id"] for c in categories.CATEGORIES} - set(topics.PEOPLE)
        with open(os.path.join(ROOT, "web", "app", "app.js"), encoding="utf-8") as handle:
            script = handle.read()
        for rubric in roles.RUBRICS:
            self.assertIn(roles.CATEGORY[rubric], known, rubric)
            self.assertIn("'r-%s': [" % rubric, script)
            self.assertIn("%s: '%s'" % (rubric, topics._SECTION_OF[roles.CATEGORY[rubric]]), script)      # ROLE_HOME
        self.assertFalse(set(roles.RUBRICS) & set(roles.IDS))

    def test_a_role_without_its_words_in_the_page_is_refused(self):
        from server import ia
        card = {"titre": "Ada Lovelace", "description": "mathématicienne britannique",
                "debut": "Ada Lovelace est une pionnière de la science informatique, et une poétesse."}
        def check(**answer):
            return ia.check(dict({"role2": None, "preuve2": None}, **answer), card)
        self.assertEqual(check(role1="scientifique", preuve1="pionnière de la science informatique"),
                         {"roles": ["scientifique"], "why": ["pionnière de la science informatique"], "countries": [], "where": ""})
        self.assertEqual(check(role1="scientifique", preuve1="Mathématicienne  britannique")["roles"], ["scientifique"])
        self.assertIsNone(check(role1="footballeur", preuve1="joueuse de football anglaise"))        # inventé
        self.assertIsNone(check(role1="astronaute", preuve1="mathématicienne britannique"))          # rôle inconnu
        self.assertIsNone(check(role1="scientifique", preuve1=""))
        both = check(role1="scientifique", preuve1="mathématicienne britannique", role2="ecrivain", preuve2="une poétesse")
        self.assertEqual(both["roles"], ["scientifique", "ecrivain"])
        for second, proof in (("ecrivain", "romancière célèbre"), ("scientifique", "mathématicienne britannique"),
                              ("autre_personne", "une poétesse"), ("ecrivain", None)):
            kept = check(role1="scientifique", preuve1="mathématicienne britannique", role2=second, preuve2=proof)
            self.assertEqual(kept["roles"], ["scientifique"], (second, proof))
        pieces = check(role1="scientifique", preuve1="Ada Lovelace [...] pionnière de la science informatique")
        self.assertEqual(pieces["roles"], ["scientifique"])
        self.assertIsNone(check(role1="scientifique", preuve1="Ada Lovelace [...] prix Nobel de physique"))
        self.assertEqual(check(role1="autre_personne", preuve1="mathématicienne britannique"),
                         {"roles": [], "why": [], "countries": [], "where": ""})
        self.assertIsNone(ia.check("pas une réponse", card))

    def test_a_country_without_its_words_in_the_page_is_refused(self):
        from server import ia
        card = {"titre": "Ada Lovelace", "description": "mathématicienne britannique",
                "debut": "Ada Lovelace est une pionnière de la science informatique, née à Londres."}
        def country(pays, preuve):
            return ia.check_country({"pays": pays, "preuve_pays": preuve}, card)
        self.assertEqual(country(["GB"], "mathématicienne britannique"), {"countries": ["GB"], "where": "mathématicienne britannique"})
        self.assertEqual(country(["gb", "GB", "FR", "US"], "mathématicienne britannique")["countries"], ["GB", "FR"])      # deux au plus, sans doublon
        for pays, preuve in ((["GB"], "citoyenne du Royaume-Uni"), (["GB"], ""), (["GB"], None), (["XX"], "mathématicienne britannique"),
                             ([], "mathématicienne britannique"), ("GB", "mathématicienne britannique"), (None, None)):
            self.assertEqual(country(pays, preuve), {"countries": [], "where": ""}, (pays, preuve))
        self.assertEqual(ia.check_country("pas une réponse", card), {"countries": [], "where": ""})
        arabic = {"titre": "زينة الداودية", "description": "مغنية مغربية", "debut": ""}                # la preuve se vérifie dans tous les alphabets
        self.assertEqual(ia.check_country({"pays": ["MA"], "preuve_pays": "مغنية مغربية"}, arabic)["countries"], ["MA"])
        self.assertEqual(ia.check_country({"pays": ["MA"], "preuve_pays": "ممثل مغربي"}, arabic)["countries"], [])

    def test_the_country_the_ai_read_is_kept_and_shown_with_its_words(self):
        self.reply = dict(self.reply, pays=["GB"], preuve_pays="description fr")
        someone = self.person()
        topic = someone.ok("POST", "/api/topics", self.PERSON)
        self.assertEqual((topic["countries"], topic["where"]), (["GB"], "description fr"))
        self.assertEqual(self.db.topics.find_one({"_id": "Q7259"})["countries"], ["GB"])
        someone.ok("PUT", "/api/pile", {"groups": [], "rules": ["any"], "life": "", "country": "GB"})
        self.assertEqual([c["id"] for c in someone.ok("GET", "/api/deck?kind=people")["cards"]], ["Q7259"])

    def born(self, *citizenships):
        """La même personne, avec une nationalité dans sa fiche Wikidata (Q145 : Royaume-Uni, Q142 : France, Q15180 : URSS)."""
        PAGES[("fr", "Ada Lovelace")] = ("Q7259", ["Q5"], {"enwiki": "Ada Lovelace"}, {"P27": list(citizenships)})

    def test_without_a_country_from_the_ai_the_page_takes_the_nationality_of_wikidata(self):
        from server import topics
        self.born("Q145")
        self.reply = None                                       # le fournisseur est en panne
        someone, british = self.person(), self.person(country="GB")
        topic = someone.ok("POST", "/api/topics", self.PERSON)
        self.assertEqual((topic["roles"], topic["countries"], topic["where"]), ([], ["GB"], ""))
        self.assertEqual([c["id"] for c in british.ok("GET", "/api/deck?kind=people")["cards"]], ["Q7259"])      # elle sort dans les cartes de son pays
        self.assertNotIn("Q7259", [c["id"] for c in someone.ok("GET", "/api/deck?kind=people")["cards"]])        # et pas dans celles d'un autre
        # Plus tard l'IA répond, avec un rôle et sans pays : celui de Wikidata reste.
        self.reply = {"role1": "scientifique", "preuve1": "description fr", "role2": None, "preuve2": None}
        self.db.topics.update_one({"_id": "Q7259"}, {"$set": {"role_try": topics.now() - 2 * topics.RETRY}})
        seen = someone.ok("GET", "/api/topics/Q7259")
        self.assertEqual((seen["roles"], seen["countries"], seen["where"]), (["scientifique"], ["GB"], ""))

    def test_the_country_the_ai_read_passes_before_wikidata(self):
        self.born("Q142")
        self.reply = dict(self.reply, pays=["GB"], preuve_pays="description fr")
        topic = self.person().ok("POST", "/api/topics", self.PERSON)
        self.assertEqual((topic["countries"], topic["where"]), (["GB"], "description fr"))
        self.assertEqual(self.db.topics.find_one({"_id": "Q7259"})["lands"], ["FR"])       # lu, gardé de côté

    def test_a_page_opened_earlier_without_a_country_gets_it_when_someone_opens_it_again(self):
        self.born("Q145")
        self.reply = None
        someone = self.person()
        someone.ok("POST", "/api/topics", self.PERSON)
        self.db.topics.update_one({"_id": "Q7259"}, {"$unset": {"countries": "", "where": "", "lands": ""}})     # telle qu'elle était
        asked = len(self.wiki.calls)
        self.assertEqual(someone.ok("GET", "/api/topics/Q7259")["countries"], ["GB"])
        self.assertEqual(len(self.wiki.calls), asked + 1)       # une lecture de sa fiche
        someone.ok("GET", "/api/topics/Q7259")
        self.assertEqual(len(self.wiki.calls), asked + 1)       # et une seule

    def test_wikidata_gives_no_country_to_a_vanished_state_a_closed_page_or_the_starting_list(self):
        from server import countries
        from server.countries import COUNTRIES
        self.reply = None
        someone = self.person()
        self.born("Q15180")                                     # un pays disparu ne donne rien, et on ne redemande pas
        self.assertEqual(someone.ok("POST", "/api/topics", self.PERSON)["countries"], [])
        asked = len(self.wiki.calls)
        self.assertEqual((someone.ok("GET", "/api/topics/Q7259")["countries"], len(self.wiki.calls)), ([], asked))
        self.born("Q145")
        for state in ({"seed": 3}, {"closed": "foi"}):          # son pays est décidé avec le catalogue ; une page fermée n'est pas proposée
            self.db.topics.update_one({"_id": "Q7259"}, {"$unset": {"lands": "", "countries": ""}, "$set": state})
            self.assertEqual((someone.ok("GET", "/api/topics/Q7259")["countries"], len(self.wiki.calls)), ([], asked))
            self.db.topics.update_one({"_id": "Q7259"}, {"$unset": dict.fromkeys(state, "")})
        self.assertEqual(countries.of_wikidata(["Q142", "Q15180", "Q30", "Q145", "Q142"]), ["FR", "US"])     # dans l'ordre, deux au plus
        self.assertEqual(countries.of_wikidata(None), [])
        with open(os.path.join(ROOT, "server", "wd_countries.json"), encoding="utf-8") as handle:
            table = json.load(handle)
        self.assertEqual(set(table.values()), set(COUNTRIES))       # chaque pays proposé a sa fiche, et aucun autre

    def test_without_a_key_or_an_answer_the_topic_is_there_and_can_be_rated(self):
        from server import topics
        someone = self.person()
        self.reply = None                                       # le fournisseur est en panne
        topic = someone.ok("POST", "/api/topics", self.PERSON)
        self.assertEqual((topic["roles"], topic["kind"]), ([], "people"))
        someone.ok("PUT", "/api/topics/Q7259/rating", {"value": 10})
        self.assertEqual(someone.ok("GET", "/api/topics/Q7259")["n"], 1)
        self.assertEqual(len(self.sent), 1)                     # pas redemandé tout de suite
        self.reply = {"role1": "scientifique", "preuve1": "description fr", "role2": None, "preuve2": None}
        self.db.topics.update_one({"_id": "Q7259"}, {"$set": {"role_try": topics.now() - 2 * topics.RETRY}})
        self.assertEqual(someone.ok("GET", "/api/topics/Q7259")["roles"], ["scientifique"])
        os.environ.pop("OPIDIA_AI_KEY")                         # sans clé : rien n'est envoyé, rien ne casse
        self.db.topics.delete_one({"_id": "Q7259"})
        self.db.ratings.delete_many({"topic": "Q7259"})
        again = someone.ok("POST", "/api/topics", self.PERSON)
        self.assertEqual((again["roles"], len(self.sent)), ([], 2))

    def test_the_ai_reads_no_more_pages_than_the_limit_of_the_day(self):
        from server import topics
        PAGES[("fr", "Grace Hopper")] = ("Q11641", ["Q5"], {})
        self._per_day, topics.AI_PER_DAY = topics.AI_PER_DAY, 1
        try:
            someone = self.person()
            first = someone.ok("POST", "/api/topics", self.PERSON)
            second = someone.ok("POST", "/api/topics", {"lang": "fr", "title": "Grace Hopper"})
        finally:
            topics.AI_PER_DAY = self._per_day
            del PAGES[("fr", "Grace Hopper")]
        self.assertEqual((first["roles"], second["roles"], len(self.sent)), (["scientifique"], [], 1))
        self.assertEqual(second["kind"], "people")              # rangée sans l'IA, et on peut la noter
        someone.ok("PUT", "/api/topics/Q11641/rating", {"value": 3})

    def test_the_list_made_by_hand_has_the_last_word(self):
        from server import roles
        roles.BY_HAND["Q7259"] = ("ecrivain", "scientifique")
        try:
            topic = self.person().ok("POST", "/api/topics", self.PERSON)
        finally:
            del roles.BY_HAND["Q7259"]
        self.assertEqual((topic["roles"], topic["role_by"], topic["group"], self.sent),
                         (["ecrivain", "scientifique"], "main", "p-art", []))

    def ranked(self, someone, query):
        return [row["id"] for row in someone.ok("GET", "/api/rank?" + query)["rows"]]

    def test_one_rating_two_rankings(self):
        someone = self.person()
        for qid, found in (("Q3874799", ["chef_etat", "acteur"]), ("Q22686", ["chef_etat"]), ("Q3052772", ["chef_etat"]),
                           ("Q40655898", ["responsable_politique"]), ("Q451791", ["responsable_politique"]),
                           ("Q1058", ["responsable_politique"])):
            self.db.topics.update_one({"_id": qid}, {"$set": {"roles": found}})
            someone.ok("PUT", "/api/topics/%s/rating" % qid, {"value": 3})
        whole = someone.ok("GET", "/api/rank?kind=people&group=p-politics")
        self.assertEqual((whole["total"], whole["role"]), (6, ""))
        self.assertEqual(whole["chips"], [{"id": "chef_etat", "n": 3}, {"id": "responsable_politique", "n": 3}])
        heads = someone.ok("GET", "/api/rank?kind=people&group=p-politics&role=chef_etat")
        self.assertEqual((heads["role"], sorted(r["id"] for r in heads["rows"])), ("chef_etat", ["Q22686", "Q3052772", "Q3874799"]))
        # Zelensky, classé en politique, est aussi parmi les acteurs : la même fiche, la même note
        self.assertEqual(self.ranked(someone, "kind=people&group=p-art&role=acteur"), ["Q3874799"])
        self.assertEqual({r["id"]: r["n"] for r in heads["rows"]}["Q3874799"], 1)
        self.assertEqual(someone.ok("GET", "/api/rank?kind=people&group=p-art")["chips"], [])      # un seul acteur noté
        for wrong in ("role=acteur", "role=inconnu", "role=movies", "life=autre", "person_country=XX", "start=-1", "start=x"):
            self.error((400, "rank"), someone.call("GET", "/api/rank?kind=people&group=p-politics&" + wrong))      # jamais une liste plus large que demandé
        for wrong in ("kind=people&group=places", "kind=autre", "kind=people&role=acteur"):
            self.error((400, "rank"), someone.call("GET", "/api/rank?" + wrong))

    def test_a_ranking_compares_what_can_be_compared(self):
        """Une catégorie est donnée par rôles ; le pays et le statut trient la même sélection, avant tout le reste."""
        from server import topics
        someone, other = self.person(), self.person(country="GB")
        pages = [t["_id"] for t in self.db.topics.find({"category": "p-politics"}).sort("seed", 1).limit(6)]
        for i, (qid, found) in enumerate(zip(pages, (
                {"category": "p-media", "roles": ["commentateur", "intellectuel"], "countries": ["FR"], "died": None},
                {"category": "p-media", "roles": ["commentateur"], "countries": ["FR", "GB"], "died": None},
                {"category": "p-science", "roles": ["intellectuel", "commentateur"], "countries": ["FR"], "died": None},
                {"category": "p-media", "roles": ["commentateur"], "countries": ["FR"], "died": 1990},
                {"category": "p-media", "roles": ["journaliste"], "countries": ["GB"], "died": None},
                {"category": "p-media", "roles": [], "countries": ["FR"], "died": None}))):
            self.db.topics.update_one({"_id": qid}, {"$set": dict(found, human=True)})
            self.counted(qid, [0, 0, 6 - i, i, 0])
        self.counted(pages[1], [0, 0, 0, 3, 0])                 # trois notes : en attente
        path = "/api/rank?kind=people&by=role&person_country="
        with mock.patch.object(topics, "MIN_NOTES", 5):
            whole = someone.ok("GET", path + "auto&group=p-media")
            self.assertEqual((whole["country"], len(whole["sets"])), ("FR", 1))
            self.assertEqual([(s["id"], s["total"], s["results"]) for s in whole["sets"][0]["sets"]], [("commentateur", 4, 3), ("", 1, 1)])
            one = someone.ok("GET", path + "auto&group=p-media&role=commentateur&life=alive")
            self.assertEqual(([r["id"] for r in one["rows"]], one["total"], one["results"]), ([pages[2], pages[0], pages[1]], 3, 2))
            self.assertEqual([(r["open"], r["median"]) for r in one["rows"]][-1], (False, None))      # sous le seuil : ni rang, ni indice
            self.assertEqual(one["countries"], [{"id": "FR", "n": 3}, {"id": "GB", "n": 1}])
            # La même fiche dans son autre rôle, avec les mêmes notes
            thinkers = someone.ok("GET", path + "FR&group=p-science&role=intellectuel")["rows"]
            self.assertEqual({r["id"]: r["n"] for r in thinkers}, {pages[0]: 6, pages[2]: 6})
            self.assertEqual([r["id"] for r in other.ok("GET", path + "auto&group=p-media&role=commentateur")["rows"]], [pages[1]])
            home = someone.ok("GET", path + "all")
            self.assertEqual({g["group"]: [s["id"] for s in g["sets"]] for g in home["sets"]},
                             {"p-media": ["journaliste", "commentateur", ""], "p-science": ["intellectuel"]})
            self.assertEqual(someone.ok("GET", "/api/rank?kind=people&group=p-media")["total"], 5)       # une page de l'ancienne version : tous les pays
        someone.ok("PUT", "/api/pile", {"groups": [], "roles": [], "order": "suggest", "rules": ["any"], "life": "", "country": "GB"})
        self.assertEqual(someone.ok("GET", path + "auto")["country"], "GB")                         # le pays choisi pour les cartes

    def test_a_ranking_covers_every_page(self):
        """Plus de mille pages notées : la mieux jugée est en tête, même si elle est la moins notée de toutes."""
        someone = self.person()
        there = dict(self.db.topics.find_one({"_id": "Q22686"}), roles=["chef_etat"])
        self.db.topics.insert_many([dict(there, _id="Q%d" % (8000000 + i), stats={"n": 9, "sum": 0, "dist": [0, 0, 9, 0, 0], "none": 0}) for i in range(1100)])
        self.db.topics.insert_one(dict(there, _id="Q8999999", stats={"n": 5, "sum": 50, "dist": [0, 0, 0, 0, 5], "none": 0}))
        path = "/api/rank?kind=people&group=p-politics&role=chef_etat&by=role"
        first = someone.ok("GET", path)
        self.assertEqual((first["rows"][0]["id"], first["total"], len(first["rows"])), ("Q8999999", 1101, 50))
        after = someone.ok("GET", path + "&start=50")
        self.assertFalse({r["id"] for r in first["rows"]} & {r["id"] for r in after["rows"]})
        self.assertEqual((len(after["rows"]), after["start"], someone.ok("GET", path + "&start=1100")["rows"][0]["open"]), (50, 50, True))

    def test_topics_are_narrowed_by_the_rubrics_of_their_section(self):
        someone = self.person()
        films = ["Q462", "Q113244839", "Q124714245"]
        for qid in films + ["Q7889"]:
            self.db.topics.update_one({"_id": qid}, {"$set": {"roles": ["film" if qid in films else "jeu"]}})
            someone.ok("PUT", "/api/topics/%s/rating" % qid, {"value": 3})
        for qid in ("Q182415", "Q131547207"):          # deux pages mises parmi les jeux pour le test
            self.db.topics.update_one({"_id": qid}, {"$set": {"category": "games", "section": "culture", "roles": ["jeu"], "closed": None}})
            someone.ok("PUT", "/api/topics/%s/rating" % qid, {"value": 3})
        whole = someone.ok("GET", "/api/rank?kind=things&group=culture")
        self.assertEqual(whole["chips"], [{"id": "film", "n": 3}, {"id": "jeu", "n": 3}])
        self.assertEqual(sorted(self.ranked(someone, "kind=things&group=culture&role=film")), sorted(films))
        for wrong in ("ville", "p-art"):                        # d'une autre catégorie
            self.error((400, "rank"), someone.call("GET", "/api/rank?kind=things&group=culture&role=" + wrong))
        parts = someone.ok("GET", "/api/rank?kind=things&group=culture&by=role")["sets"][0]["sets"]
        self.assertEqual([(s["id"], s["total"]) for s in parts], [("film", 3), ("jeu", 3)])                      # films et jeux séparés

    def test_living_and_deceased_come_from_the_date_of_death(self):
        someone = self.person()
        for qid, died in (("Q22686", None), ("Q7747", 1953), ("Q15031", 0)):
            self.db.topics.update_one({"_id": qid}, {"$set": {"died": died, "human": True}})
            someone.ok("PUT", "/api/topics/%s/rating" % qid, {"value": 3})
        someone.ok("PUT", "/api/topics/Q1058/rating", {"value": 3})             # une page dont on ne sait rien : ni en vie, ni disparue
        self.assertEqual(self.ranked(someone, "kind=people&group=p-politics&life=alive"), ["Q22686"])
        self.assertEqual(sorted(self.ranked(someone, "kind=people&group=p-politics&life=dead")), ["Q15031", "Q7747"])
        self.assertEqual(len(self.ranked(someone, "kind=people&group=p-politics")), 4)

    def test_the_year_of_death_is_read_from_wikidata(self):
        from server import wiki
        def claim(time=None, rank="normal", kind="value"):
            snak = {"snaktype": kind}
            if time:
                snak["datavalue"] = {"value": {"time": time}}
            return {"rank": rank, "mainsnak": snak}
        def year(*claims):
            return wiki._year({"claims": {"P570": list(claims)}}, "P570")
        self.assertEqual(year(claim("+1885-05-22T00:00:00Z")), 1885)
        self.assertEqual(year(claim("-0044-03-15T00:00:00Z")), -44)
        self.assertEqual(year(claim(kind="somevalue")), 0)                     # décédée, date inconnue
        self.assertIsNone(year())
        self.assertIsNone(year(claim("+1999-01-01T00:00:00Z", rank="deprecated")))
        self.assertIsNone(year(claim(kind="novalue")))

    def test_a_closed_page_is_read_but_neither_rated_nor_commented(self):
        """Une page fermée : ni note ni commentaire."""
        before = self.person()
        for qid in ("Q22686", "Q7747"):
            before.ok("PUT", "/api/topics/%s/rating" % qid, {"value": 3})
        said = before.ok("POST", "/api/comments", {"kind": "topic", "target": "Q22686", "text": "Écrit avant la fermeture."})
        from server import categories, roles
        self.db.topics.update_one({"_id": "Q22686"}, {"$set": {
            "closed": "royaute", "roles": ["chef_etat"], "class_version": categories.VERSION, "role_version": roles.VERSION}})
        someone = self.person()
        refused = (("PUT", "/api/topics/Q22686/rating", {"value": -10}),
                   ("POST", "/api/comments", {"kind": "topic", "target": "Q22686", "text": "Un avis."}),
                   ("POST", "/api/comments", {"kind": "topic", "target": "Q22686", "text": "Une réponse.", "parent": said["id"]}),
                   ("GET", "/api/topics/Q22686/comments", None))
        for method, path, body in refused:
            status, data = someone.call(method, path, body)
            self.assertEqual((status, data["error"]), (403, "closed"), (method, path))
        page = someone.ok("GET", "/api/topics/Q22686")          # elle se lit, sans aucun chiffre
        self.assertEqual((page["closed"], page["n"], page["comments"], page["links"], page["rated"]), ("royaute", 0, 0, 0, False))
        self.assertTrue(page["title"])
        self.assertFalse(before.ok("GET", "/api/topics/Q22686")["rated"])
        self.assertEqual(self.ranked(someone, "kind=people&group=p-politics"), ["Q7747"])
        self.assertEqual(self.ranked(someone, "kind=people&group=p-politics&role=chef_etat"), [])
        hot = someone.ok("GET", "/api/hot?kind=people")
        self.assertEqual([r["id"] for g in hot["groups"] for r in g["rows"]], ["Q7747"])
        self.assertNotIn("Q22686", [c["id"] for c in self.person().ok("GET", "/api/deck?kind=people&group=p-politics")["cards"]])
        self.assertNotIn("Écrit avant", json.dumps(someone.ok("GET", "/api/feed"), ensure_ascii=False))
        self.assertEqual(self.db.ratings.count_documents({"topic": "Q22686"}), 1)      # rien n'est effacé

    def test_what_wikidata_says_closes_a_page_without_asking_the_ai(self):
        from server import roles
        self.assertNotIn("Q7259", roles.CLOSED_BY_HAND)
        roles.CLOSED_BY_HAND["Q7259"] = "foi"
        try:
            topic = self.person().ok("POST", "/api/topics", self.PERSON)
        finally:
            del roles.CLOSED_BY_HAND["Q7259"]
        self.assertEqual((topic["closed"], topic["roles"], self.sent), ("foi", [], []))      # rien n'est demandé à l'IA

    def test_a_band_is_ranked_with_bands_without_the_ai(self):
        PAGES[("fr", "Les Inconnus du test")] = ("Q99990001", ["Q215380"], {})        # un groupe absent du catalogue
        try:
            topic = self.person().ok("POST", "/api/topics", {"lang": "fr", "title": "Les Inconnus du test"})
        finally:
            del PAGES[("fr", "Les Inconnus du test")]
        self.assertEqual((topic["roles"], topic["role_by"], topic["group"], self.sent), (["groupe"], "regle", "p-music", []))


class StartingList(unittest.TestCase):
    """Le catalogue de départ (server/seed.json) : ce qui y est écrit se vérifie sans rien demander à personne."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "server", "seed.json"), encoding="utf-8") as handle:
            cls.topics = json.load(handle)["topics"]

    def test_every_role_and_rubric_is_known_and_in_its_place(self):
        from server import categories, roles
        for topic in self.topics:
            self.assertEqual(topic["roles"], roles.clean(topic["roles"]), topic["_id"])
            self.assertEqual((topic["role_version"], topic["class_version"]), (roles.VERSION, categories.VERSION))
            if topic["roles"]:
                person = topic["category"].startswith("p-")
                self.assertEqual({r in roles.IDS for r in topic["roles"]}, {person}, topic["_id"])
                if not person:          # un sujet : une seule rubrique, qui donne sa catégorie
                    self.assertEqual((len(topic["roles"]), roles.CATEGORY[topic["roles"][0]]), (1, topic["category"]), topic["_id"])
                self.assertIn(topic["role_by"], ("ia", "main", "regle"))
            if not topic["human"]:
                self.assertIsNone(topic["died"], topic["_id"])

    def test_every_proof_kept_is_written_in_the_page(self):
        from server import ia, topics
        checked = 0
        for topic in self.topics:
            if topic["role_by"] == "ia":
                self.assertEqual(len(topic["why"]), len(topic["roles"]), topic["_id"])
                card = ia.card(topics._ai_page(topic))
                for proof in topic["why"]:
                    self.assertTrue(ia._quoted(proof, card), (topic["_id"], proof))
                    checked += 1
        self.assertGreater(checked, 1000)

    def test_the_list_made_by_hand_is_applied(self):
        from server import roles
        by_id = {t["_id"]: t for t in self.topics}
        for qid, wanted in roles.BY_HAND.items():
            if qid in by_id and not by_id[qid]["closed"]:
                self.assertEqual((by_id[qid]["roles"], by_id[qid]["role_by"]), (list(wanted), "main"), qid)

    def test_the_lists_come_first_and_in_their_order(self):
        from server import pile
        from tools import pile_premiers
        people, things = list(pile_premiers.wanted()), list(pile_premiers.wanted(pile_premiers.THINGS))
        self.assertFalse(set(people) & set(things))
        order = [t["_id"] for t in self.topics]
        self.assertEqual(len(order), len(set(order)))
        absent = [q for q in people + things if q not in order]
        self.assertEqual(absent, ["Q133191418"] if absent else [])          # moins de 18 ans
        countries = {t["_id"] for t in self.topics if "pays" in t["roles"]}
        there = [q for q in people + things if q in order and q not in countries]
        self.assertEqual(order[:len(there)], there)                         # rien ne passe devant
        self.assertFalse(set(pile.NEVER) & set(order))
        for lists, twin in ((people, "pile_premiers_x.txt"), (things, "pile_sujets_x.txt")):       # une page sur deux vient de X
            from_x = set(pile_premiers._rows(os.path.join(ROOT, "tools", twin)))
            self.assertGreaterEqual(len(from_x & set(lists[:60])), 30, twin)
        by_id = {t["_id"]: t for t in self.topics}
        for q in there:
            topic = by_id[q]
            self.assertEqual(topic["human"], q in people, topic["titles"])
            if q not in ("Q124138", "Q2834400"):                            # deux métiers sans rôle à nous (roles.BY_HAND)
                self.assertTrue(topic["roles"] or topic["closed"], topic["titles"])

    def test_the_links_between_pages(self):
        """clickstream.json (tools/pile_clickstream.py) : des pages du catalogue, ouvertes, et seulement les liens permis."""
        from server import clickstream, pile, topics
        from tools import pile_clickstream
        by_id = {t["_id"]: t for t in self.topics if not t["closed"] and t["_id"] not in pile.NEVER}
        self.assertGreater(len(clickstream.GRAPH), 1000)
        for one, links in clickstream.GRAPH.items():
            self.assertTrue(0 < len(links) <= pile_clickstream.MOST and len({q for q, _ in links}) == len(links), one)
            for two, score in links:
                self.assertTrue(type(score) is int and pile_clickstream.FLOOR <= score <= 1000 and one != two, (one, two))
                self.assertTrue(pile_clickstream.together(by_id[one], by_id[two]), (one, two))
                people = [t for t in (by_id[one], by_id[two]) if topics.kind_of(t) == "people"]
                self.assertTrue(len(people) < 2 or {t["category"] for t in people} == {"p-sport"}, (one, two))
                self.assertNotIn("pays", by_id[two]["roles"])
                if people:
                    self.assertNotIn("courant", by_id[one]["roles"] + by_id[two]["roles"])

    def test_the_links_are_made_from_the_files_of_wikimedia(self):
        import gzip
        from server import roles
        from tools import pile_clickstream
        def page(n, title, role):
            category = roles.CATEGORY[role]
            return {"_id": "Q%d" % n, "titles": {"fr": title, "ar": "ص%d" % n}, "roles": [role], "category": category, "closed": None}
        seed = {"topics": [page(1, "Joueur un", "footballeur"), page(2, "Joueur deux", "footballeur"), page(3, "Actrice", "acteur"), page(4, "Acteur", "acteur"),
                           page(5, "Un film", "film"), page(6, "Un pays", "pays"), page(7, "Une ville", "ville"), dict(page(8, "Fermé", "film"), closed="faith"),
                           page(9, "Pareil", "film"), page(10, "Pareil", "film"), page(7156, "Un club", "club"), page(12, "Joueur trois", "footballeur")]}
        rows = [("Joueur_un", "Joueur_deux", "link", 400), ("Joueur_un", "Joueur_deux", "other", 999), ("Joueur_un", "Un_film", "link", 900),
                ("Joueur_deux", "Joueur_un", "link", 19), ("Actrice", "Acteur", "link", 900), ("Actrice", "Un_film", "link", 100), ("Un_film", "Actrice", "link", 400),
                ("Un_film", "Acteur", "link", 100), ("Une_ville", "Un_pays", "link", 500), ("Un_pays", "Une_ville", "link", 500), ("Un_film", "Fermé", "link", 500),
                ("Un_film", "Pareil", "link", 500), ("other-search", "Un_film", "external", 9000), ("Joueur_un", "Page inconnue", "link", 800),
                ("Joueur_un", "Un_club", "link", 100), ("Un_club", "Joueur_deux", "link", 100),         # une page en commun, dans un sens ou dans l'autre
                ("Joueur_un", "Joueur_trois", "link", 900), ("Joueur_trois", "Joueur_un", "link", 900)]        # aucune
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "seed.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(seed, handle)
            for lang, lines in (("fr", rows), ("ar", [("ص3", "ص5", "link", 5000)])):
                with gzip.open(os.path.join(folder, "clickstream-%swiki-2026-11.tsv.gz" % lang), "wt", encoding="utf-8") as handle:
                    handle.writelines("%s\t%s\t%s\t%d\n" % row for row in lines)
            with mock.patch.object(pile_clickstream, "SEED", path):
                data = pile_clickstream.build(folder)
        self.assertEqual((data["month"], sorted(data["wikis"])), ("2026-11", ["ar", "fr"]))
        self.assertEqual({one: [q for q, _ in links] for one, links in data["graph"].items()},
                         {"Q1": ["Q2", "Q7156"], "Q3": ["Q5"], "Q5": ["Q3", "Q4"], "Q6": ["Q7"], "Q7156": ["Q2"]})
        self.assertEqual(data["graph"]["Q3"], [["Q5", 990]])            # la meilleure des deux langues

    def test_the_footballers_are_spread_after_the_lists(self):
        """tools/pile_foot.txt : des footballeurs avec une photo, dans l'ordre du fichier, une page sur deux après les listes de tête."""
        from server import priorites
        from tools import pile_premiers
        first, foot = set(pile_premiers.wanted()) | set(pile_premiers.wanted(pile_premiers.THINGS)), list(pile_premiers._rows(pile_premiers.FOOT))
        self.assertGreater(len(foot), 300)
        self.assertFalse(first & set(foot))
        order = [t["_id"] for t in self.topics]
        where = [order.index(q) for q in foot]
        self.assertEqual({b - a for a, b in zip(where, where[1:])}, {pile_premiers.EVERY})
        self.assertEqual(where[0], len(first & {t["_id"] for t in self.topics if "pays" not in t["roles"]}))
        for topic in (self.topics[i] for i in where):
            self.assertTrue(topic["human"] and not topic["closed"] and any(p["image"] for p in topic["pages"].values()), topic["titles"])
            self.assertIn("foot", priorites.themes_of(topic), topic["titles"])

    def test_the_list_of_each_country_is_applied(self):
        from server import pile
        from tools import pile_pays
        by_id, lists = {t["_id"]: t for t in self.topics}, pile_pays.lists()
        self.assertIn("MA", lists)
        for code, rows in lists.items():
            ids = [q for q, _, _ in rows]
            there = sorted((t for t in self.topics if code in (t.get("home") or {})), key=lambda t: t["home"][code])
            self.assertEqual([t["_id"] for t in there], ids)
            self.assertFalse(set(ids) & set(pile.NEVER))
            for qid, name, _ in rows:
                topic = by_id[qid]
                self.assertTrue(topic["human"] and topic["roles"] and not topic["closed"], name)
                self.assertTrue("fr" in topic["pages"] or (topic["name"] and topic["about"]), name)
            self.assertGreaterEqual(len({t["category"] for t in there[:36]}), 6)             # les premières cartes sont variées

    def test_countries_are_open_and_come_last(self):
        from server import categories
        found = [i for i, t in enumerate(self.topics) if "pays" in t["roles"]]
        self.assertGreater(len(found), 60)
        self.assertEqual(found, list(range(len(self.topics) - len(found), len(self.topics))))
        self.assertEqual({self.topics[i]["closed"] for i in found}, {None})
        for kind in categories._COUNTRIES:              # un pays dont un autre fait dirait « religion » : ouvert aussi
            self.assertIsNone(categories.closed("Q1", {"instance_of": [kind, "Q9174"]}, {}))
        self.assertEqual(categories.closed("Q1", {"instance_of": ["Q9174"]}, {}), "foi")

    def test_the_pages_that_cannot_be_rated_are_closed(self):
        from server import categories, roles
        by_id = {t["_id"]: t for t in self.topics}
        for topic in self.topics:
            self.assertIn(topic["closed"], (None,) + categories.CLOSED, topic["_id"])
            if roles.CLOSED_RUBRICS.keys() & set(topic["roles"]):
                self.assertTrue(topic["closed"], topic["_id"])
        for qid, reason in (("Q6109517", "foi"), ("Q450675", "foi"),                  # Léon XIV, François
                            ("Q9682", "royaute"), ("Q43274", "royaute"), ("Q57553", "royaute"), ("Q9685", "royaute")):
            self.assertEqual(by_id[qid]["closed"], reason, qid)
        for qid in ("Q470362", "Q853781", "Q232465"):                                 # Norvège, Monaco, Pippa Middleton
            self.assertIsNone(by_id[qid]["closed"], qid)


class Communities(ApiTest):
    """La Une des communautés (server/communautes.py) : ce qu'elle garde, ce qu'elle montre, et ce qu'une copie de la base ne dit pas."""

    def setUp(self):
        self._open = mock.patch.dict(os.environ, {"OPIDIA_COMMUNAUTES": "oui"})
        self._open.start()
        super().setUp()
        self.owner = self.person()

    def tearDown(self):
        super().tearDown()
        self._open.stop()

    def found(self, code, answer):
        self.assertEqual(code, answer[1].get("error"), answer)

    def paper(self, n, title=None):
        url = "https://a%d.fr/une-nouvelle-bien-longue-%d" % (n, n)
        self.papers[url] = '<meta property="og:title" content="%s">' % (title or "Une nouvelle numéro %d parmi beaucoup" % n)
        return url

    def make(self, who=None, n=1, name="La promo"):
        """Une communauté inventée : (son adresse dans l'API, son invitation)."""
        import secrets
        path = "/api/groupes/" + secrets.token_hex(12)
        return path, (who or self.owner).ok("PUT", path, {"name": name, "url": self.paper(n)})["invite"]

    def join(self, path, invite, n=1):
        found = [self.person() for _ in range(n)]
        for who in found:
            who.ok("POST", path + "/entrer", {"invite": invite})
        return found[0] if n == 1 else found

    def older(self, minutes=20):
        """Le temps passe : les réactions données jusqu'ici comptent dans l'ordre."""
        for x in self.db.groupes_reactions.find():
            self.db.groupes_reactions.update_one({"_id": x["_id"]}, {"$set": {"until": x["until"] - datetime.timedelta(minutes=minutes)}})

    def dump(self, inside):
        """Ce que contient une copie de la base : les collections des groupes, ou toutes les autres."""
        return json.dumps({name: list(self.db[name].find()) for name in self.db.list_collection_names()
                           if name.startswith("groupes") == inside}, default=str, ensure_ascii=False)

    def test_a_stolen_base_does_not_link_an_account_to_a_group(self):
        """Une copie de la base : rien, d'un côté, ne se retrouve de l'autre. Il faudrait aussi OPIDIA_SECRET."""
        from server import accounts, communautes
        first, one = self.make(n=1)
        second, two = self.make(n=2, name="La ville")
        me = self.join(first, one)
        me.ok("POST", second + "/entrer", {"invite": two})
        me.ok("PUT", "/api/topics/Q90/rating", {"value": 3})                    # une note, comme tout le monde
        for path, n in ((first, 1), (second, 2)):
            theirs = self.db.groupes_articles.find_one({"url": self.paper(n)})["_id"]
            me.ok("PUT", path + "/articles/" + theirs, {"value": 1})
            me.ok("POST", path + "/articles/%s/signaler" % theirs)
            me.ok("POST", path + "/articles", {"url": self.paper(n + 2)})
        people = list(self.db.accounts.find())
        groups, rest = self.dump(True), self.dump(False)
        self.assertEqual(2, len(people))
        for account in people:                                                  # dans les groupes : rien du compte
            for value in (account["_id"], account["pseudo"], account["pseudo_key"], account["code"], accounts.shelf(account)):
                self.assertNotIn(str(value), groups)
        for who in (me, self.owner):
            self.assertNotIn(who.cookie.split("=")[1], groups)
        self.assertNotIn(self.db.sessions.find_one()["_id"], groups)
        codes = [x["_id"] for x in self.db.groupes_acces.find()]                # ailleurs : ni groupe, ni code, sauf les compteurs contre les abus
        self.assertEqual((4, 4), (len(codes), len(set(codes))))                 # deux personnes, deux groupes : quatre codes sans rien de commun
        elsewhere = {name: list(self.db[name].find()) for name in self.db.list_collection_names() if not name.startswith("groupes") and name != "limits"}
        for value in codes + [first[-24:], second[-24:]]:
            self.assertNotIn(value, json.dumps(elsewhere, default=str))
        for x in self.db.limits.find():                                         # un compteur ne porte jamais les deux à la fois, ni l'heure exacte
            self.assertFalse(any(c in x["_id"] for c in codes) and any(str(a["_id"]) in x["_id"] for a in people), x)
            self.assertEqual(0, x["expires_at"].timestamp() % 60, x)
        self.assertNotIn(first[-24:], rest)
        account = self.db.accounts.find_one({"pseudo": me.pseudo})
        self.assertIn(communautes.code(account, first[-24:]), codes)            # avec le secret du serveur, le lien se refait ; avec un autre, non
        with mock.patch.dict(os.environ, {"OPIDIA_SECRET": "un-autre-secret-pour-l-essai-seulement"}):
            self.assertNotIn(communautes.code(account, first[-24:]), codes)

    def test_the_same_person_on_two_devices(self):
        """Elle retrouve ses groupes avec son compte, et elle compte une seule fois."""
        path, invite = self.make()
        me = self.join(path, invite)
        phone = Person("10.9.0.1")
        phone.ok("POST", "/api/session", {"code": me.code})
        self.assertEqual([{"id": path[-24:], "name": "La promo"}], phone.ok("GET", "/api/groupes")["items"])
        article = phone.ok("GET", path)["items"][0]["id"]
        for who in (me, phone, me):
            who.ok("POST", path + "/entrer", {"invite": invite})
            who.ok("PUT", path + "/articles/" + article, {"value": 1})
        self.assertEqual((2, 1), (self.db.groupes_acces.count_documents({}), self.db.groupes_reactions.count_documents({})))
        self.assertEqual([], self.person().ok("GET", "/api/groupes")["items"])
        phone.ok("DELETE", "/api/session")
        self.found("sign_in", phone.call("GET", path))

    def test_my_communities(self):
        second, two = self.make(n=2, name="la ville")
        first, one = self.make(n=1, name="Atelier")
        self.assertEqual(["Atelier", "la ville"], [x["name"] for x in self.owner.ok("GET", "/api/groupes")["items"]])
        me = self.join(first, one)
        self.assertEqual(["Atelier"], [x["name"] for x in me.ok("GET", "/api/groupes")["items"]])
        me.ok("DELETE", first)
        self.assertEqual([], me.ok("GET", "/api/groupes")["items"])

    def test_deleting_the_account_leaves_every_community(self):
        path, invite = self.make()
        second, two = self.make(n=2, name="La ville")
        me = self.join(path, invite)
        me.ok("POST", second + "/entrer", {"invite": two})
        me.ok("POST", path + "/articles", {"url": self.paper(3)})
        me.ok("PUT", second + "/articles/" + self.owner.ok("GET", second)["items"][0]["id"], {"value": 1})
        codes = [x["_id"] for x in self.db.groupes_acces.find({"manage": False})]
        self.assertEqual(2, len(codes))
        me.ok("DELETE", "/api/me")
        kept = self.dump(True) + json.dumps(list(self.db.limits.find()), default=str)
        self.assertFalse([x for x in codes if x in kept])
        self.assertEqual([1], [int(x["url"][-1]) for x in self.owner.ok("GET", path)["items"]])
        self.owner.ok("DELETE", "/api/me")                                      # la dernière personne : les deux groupes s'effacent
        self.assertEqual({"groupes_apercus"}, {name for name in self.db.list_collection_names() if name.startswith("groupes") and self.db[name].count_documents({})})

    def test_a_new_account_is_enough_and_no_account_only_reads(self):
        path, invite = self.make()
        nobody = Person("10.9.0.2")
        self.assertEqual("La promo", nobody.ok("POST", "/api/groupes/ouvrir", {"invite": invite})["name"])
        for call in (("GET", "/api/groupes"), ("GET", path), ("POST", path + "/entrer", {"invite": invite}), ("PUT", "/api/groupes/" + "a" * 24, {"name": "x"}),
                     ("POST", "/api/groupes/apercu", {"url": self.paper(2)})):
            self.assertEqual((401, "sign_in"), (lambda a: (a[0], a[1]["error"]))(nobody.call(*call)))
        nobody.ok("POST", "/api/account", {"code": "777123"})                   # un compte neuf, sans les trois questions
        nobody.ok("POST", path + "/entrer", {"invite": invite})
        self.assertEqual("La promo", nobody.ok("GET", path)["name"])

    def test_an_invitation_reads_without_leaving_a_trace(self):
        path, invite = self.make()
        self.owner.ok("POST", path + "/articles", {"url": self.paper(2)})
        before = {name: self.db[name].count_documents({}) for name in self.db.list_collection_names() if name.startswith("groupes")}
        reader = self.person()
        seen = reader.ok("POST", "/api/groupes/ouvrir", {"invite": invite})
        self.assertEqual({"id", "name", "first", "topic", "empty"}, set(seen))
        self.assertEqual("La promo", seen["name"])
        self.assertEqual({"id", "url", "title", "source", "photo", "tldr", "day"}, set(seen["first"]))
        self.assertEqual(2, len(reader.ok("POST", "/api/groupes/ouvrir", {"invite": invite, "all": True})["items"]))      # la Une, si on la demande
        self.assertEqual(before, {name: self.db[name].count_documents({}) for name in before})
        self.found("no_access", reader.call("GET", path))                      # lire l'invitation ne donne pas d'accès
        self.found("invite", reader.call("POST", "/api/groupes/ouvrir", {"invite": "x" * 32}))
        self.found("invite", reader.call("POST", "/api/groupes/ouvrir", {}))

    def test_an_article_is_a_public_address_and_nothing_else(self):
        path, invite = self.make()
        url = self.paper(3)
        added = self.owner.ok("POST", path + "/articles", {"url": url + "?utm_source=x&cadeau=abc123#comments"})
        self.assertTrue(added["new"])
        self.assertEqual(url, self.db.groupes_articles.find_one({"_id": added["id"]})["url"])
        for wrong, code in (("https://example.org/un-texte-bien-a-moi-2026", "not_listed"), ("https://a1.fr/politique", "not_article"),
                            ("https://a1.fr/p?id=123456", "not_article"), ("http://127.0.0.1:8793/#i=secret", "url"), ("", "url"),
                            ("https://moi:secret@a1.fr/une-nouvelle-bien-longue-1", "url")):
            self.found(code, self.owner.call("POST", path + "/articles", {"url": wrong}))
        self.papers["https://a4.fr/un-article-qui-n-existe-pas"] = 404
        self.found("link_missing", self.owner.call("POST", path + "/articles", {"url": "https://a4.fr/un-article-qui-n-existe-pas"}))
        quiet = self.owner.ok("POST", path + "/articles", {"url": "https://a6.fr/le-metro-de-nuit-arrive", "title": "Mon titre"})
        self.assertEqual("Le metro de nuit arrive", quiet["title"])            # le journal refuse les robots : les mots de l'adresse, jamais ceux d'une personne
        self.db.groupes_bloques.insert_one({"_id": "a5.fr/une-nouvelle-bien-longue-5"})
        self.found("link_hidden", self.owner.call("POST", path + "/articles", {"url": self.paper(5)}))

    def test_an_article_already_there_stays_in_its_place(self):
        path, invite = self.make()
        old = self.owner.ok("POST", path + "/articles", {"url": self.paper(2)})
        self.owner.ok("POST", path + "/articles", {"url": self.paper(3)})
        again = self.join(path, invite).ok("POST", path + "/articles", {"url": self.paper(2)})
        self.assertEqual((False, old["id"]), (again["new"], again["id"]))
        seen = self.owner.ok("GET", path)["items"]
        self.assertEqual([3, 2, 1], [int(x["url"][-1]) for x in seen])         # du plus récent au plus ancien
        self.assertEqual({(None, 0, True)}, {(x["rank"], x["my"], x["own"]) for x in seen})      # proposer n'ajoute pas de ▲

    def test_one_choice_per_access_and_never_for_oneself(self):
        path, invite = self.make()
        me, article = self.join(path, invite), self.owner.ok("GET", path)["items"][0]["id"]
        spot = path + "/articles/" + article
        self.found("own_item", self.owner.call("PUT", spot, {"value": 1}))
        for wrong in (2, True, None, "1"):
            self.found("value", me.call("PUT", spot, {"value": wrong}))
        me.ok("PUT", spot, {"value": 1})
        self.older()
        until = self.db.groupes_reactions.find_one()["until"]
        me.ok("PUT", spot, {"value": 1})                                       # le même choix, répété : son délai ne bouge pas
        self.assertEqual(until, self.db.groupes_reactions.find_one()["until"])
        me.ok("PUT", spot, {"value": -1})
        self.assertEqual([-1], [x["value"] for x in self.db.groupes_reactions.find()])
        self.assertEqual(-1, me.ok("GET", path)["items"][0]["my"])
        self.assertEqual(0, self.owner.ok("GET", path)["items"][0]["my"])
        me.ok("PUT", spot, {"value": 0})
        self.assertIsNone(self.db.groupes_reactions.find_one())
        self.assertEqual({"_id", "article", "access", "group", "value", "until"},
                         (me.ok("PUT", spot, {"value": 1}), set(self.db.groupes_reactions.find_one()))[1])

    def test_under_five_nothing_tells_who_reacted(self):
        path, invite = self.make()
        self.owner.ok("POST", path + "/articles", {"url": self.paper(2)})
        items = self.owner.ok("GET", path)["items"]
        five = self.join(path, invite, 5)
        before = self.owner.ok("GET", path)
        for n, who in enumerate(five):
            self.assertEqual(before, self.owner.ok("GET", path))               # quatre réactions : la même réponse, mot pour mot
            who.ok("PUT", path + "/articles/" + items[1]["id"], {"value": 1})
            if n < 4:
                self.older()
        self.assertEqual(before, self.owner.ok("GET", path))                   # la cinquième attend le prochain quart d'heure
        self.older()
        after = self.owner.ok("GET", path)["items"]
        self.assertEqual([(items[1]["id"], 1), (items[0]["id"], None)], [(x["id"], x["rank"]) for x in after])
        self.assertEqual({"id", "url", "title", "source", "photo", "tldr", "day", "my", "own", "rank", "also"}, set(after[0]))      # aucun nombre
        five[0].ok("DELETE", path)                                             # un départ repasse sous cinq : plus de rang
        self.assertEqual(before, self.owner.ok("GET", path))

    def test_the_order_is_the_one_of_the_public_front_page(self):
        path, invite = self.make()
        for n in (2, 3):
            self.owner.ok("POST", path + "/articles", {"url": self.paper(n)})
        ids = {int(x["url"][-1]): x["id"] for x in self.owner.ok("GET", path)["items"]}
        for n, who in enumerate(self.join(path, invite, 8)):
            who.ok("PUT", path + "/articles/" + ids[1], {"value": 1 if n < 5 else -1})      # 5 ▲ 3 ▼ : 2/18
            if n < 5:
                who.ok("PUT", path + "/articles/" + ids[2], {"value": 1})                   # 5 ▲ : 5/15
                who.ok("PUT", path + "/articles/" + ids[3], {"value": -1})                  # cinq accès, mais pas plus de ▲
        self.older()
        self.assertEqual([(2, 1), (1, 2), (3, None)], [(int(x["url"][-1]), x["rank"]) for x in self.owner.ok("GET", path)["items"]])
        self.older(72 * 60)                                                    # trois jours plus tard, plus rien ne compte
        self.assertEqual([3, 2, 1], [int(x["url"][-1]) for x in self.owner.ok("GET", path)["items"]])

    def test_the_same_story_is_shown_once_without_adding(self):
        path, invite = self.make()
        self.owner.ok("POST", path + "/articles", {"url": self.paper(2, "Le dernier métro partira désormais plus tard samedi")})
        self.owner.ok("POST", path + "/articles", {"url": self.paper(3, "Le dernier métro partira désormais plus tard samedi")})
        seen = self.owner.ok("GET", path)["items"]
        self.assertEqual([("a3.fr", ["a2.fr"]), ("a1.fr", [])], [(x["source"], [o["source"] for o in x["also"]]) for x in seen])

    def test_leaving_erases_what_was_announced(self):
        path, invite = self.make()
        me, other = self.join(path, invite, 2)
        alone = me.ok("POST", path + "/articles", {"url": self.paper(2)})["id"]
        liked = me.ok("POST", path + "/articles", {"url": self.paper(3)})["id"]
        elsewhere, two = self.make(self.person(), 4, "La ville")
        me.ok("POST", elsewhere + "/entrer", {"invite": two})
        first = self.db.groupes_articles.find_one({"group": path[-24:], "url": self.paper(1)})["_id"]
        me.ok("PUT", path + "/articles/" + first, {"value": 1})
        other.ok("PUT", path + "/articles/" + first, {"value": 1})
        other.ok("PUT", path + "/articles/" + liked, {"value": 1})
        other.ok("PUT", path + "/articles/" + alone, {"value": -1})
        me.ok("POST", path + "/articles/%s/signaler" % liked, {"remove": True})
        who = self.db.groupes_articles.find_one({"_id": alone})["by"]
        told = me.ok("GET", path + "/depart")
        self.assertEqual((1, [liked], False, False), (told["removed"], [x["id"] for x in told["kept"]], told["manage"], told["last"]))
        me.ok("DELETE", path)
        self.assertNotIn(who, self.dump(True) + self.dump(False))              # plus aucune trace de ce membre
        self.assertIsNone(self.db.groupes_articles.find_one({"_id": alone}))
        self.assertIsNone(self.db.groupes_articles.find_one({"_id": liked})["by"])
        self.assertTrue(self.db.groupes_signalements.find_one({"article": liked, "remove": True}))
        self.assertEqual(2, self.db.groupes_reactions.count_documents({"value": 1}))      # les choix des autres restent
        self.found("no_access", me.call("GET", path))
        self.assertEqual("La ville", me.ok("GET", elsewhere)["name"])          # l'autre groupe n'a pas bougé
        me.ok("POST", path + "/entrer", {"invite": invite})                    # l'invitation vaut encore, comme pour toute autre personne
        self.assertFalse([x for x in me.ok("GET", path)["items"] if x["own"] or x["my"]])

    def test_a_departure_cut_short_ends_later(self):
        from server import communautes
        path, invite = self.make()
        me = self.join(path, invite)
        me.ok("POST", path + "/articles", {"url": self.paper(2)})
        with mock.patch.object(communautes, "_withdraw", side_effect=RuntimeError), mock.patch("sys.stderr"):
            self.assertEqual(500, me.call("DELETE", path)[0])
        self.found("no_access", me.call("GET", path))                          # l'accès ne sert plus, même si tout n'est pas effacé
        self.assertEqual(1, len(self.owner.ok("GET", path)["items"]))          # la visite suivante finit le ménage
        self.assertEqual(1, self.db.groupes_acces.count_documents({}))

    def test_the_last_one_out_closes_the_community(self):
        path, invite = self.make()
        self.assertTrue(self.owner.ok("GET", path + "/depart")["last"])
        self.owner.ok("DELETE", path)
        self.assertEqual({"groupes_apercus"}, {name for name in self.db.list_collection_names() if name.startswith("groupes") and self.db[name].count_documents({})})
        self.found("invite", self.person().call("POST", "/api/groupes/ouvrir", {"invite": invite}))

    def test_the_manager_leaves(self):
        path, invite = self.make()
        me, other = self.join(path, invite, 2)
        code = self.owner.ok("POST", path + "/confier")["code"]
        self.found("not_manager", me.call("POST", path + "/confier"))
        self.found("invite", self.person().call("POST", "/api/groupes/ouvrir", {"invite": code}))      # confier la gestion n'est pas inviter
        self.found("invite", me.call("POST", path + "/gerer", {"code": invite}))
        me.ok("POST", path + "/gerer", {"code": code})
        self.found("invite", other.call("POST", path + "/gerer", {"code": code}))          # une seule fois
        self.assertEqual([True, False, False], [x.ok("GET", path)["manage"] for x in (me, other, self.owner)])
        me.ok("DELETE", path)
        self.found("invite", self.person().call("POST", path + "/entrer", {"invite": invite}))
        self.assertEqual("La promo", other.ok("GET", path)["name"])            # les personnes déjà là gardent leur accès
        self.found("not_manager", other.call("POST", path + "/invitation"))

    def test_an_invitation_ends(self):
        path, invite = self.make()
        me = self.join(path, invite)
        new = self.owner.ok("POST", path + "/invitation", {"renew": True})["invite"]
        for call in (("POST", "/api/groupes/ouvrir"), ("POST", path + "/entrer")):
            self.found("invite", self.person().call(*call, {"invite": invite}))
        me.ok("GET", path)
        self.found("not_manager", me.call("DELETE", path + "/invitation"))
        self.db.groupes_invitations.update_many({}, {"$set": {"until": datetime.datetime.now(datetime.timezone.utc)}})
        self.found("invite", self.person().call("POST", "/api/groupes/ouvrir", {"invite": new}))
        self.owner.ok("DELETE", path + "/invitation")
        self.assertEqual(0, self.owner.ok("GET", path)["invites"])
        self.assertNotIn(new, json.dumps(list(self.db.groupes_invitations.find()), default=str))
        elsewhere, two = self.make(self.person(), 4)
        self.found("invite", self.person().call("POST", path + "/entrer", {"invite": two}))      # l'invitation d'un autre groupe

    def test_an_access_without_visits_ends_like_a_departure(self):
        path, invite = self.make()
        me = self.join(path, invite)
        me.ok("POST", path + "/articles", {"url": self.paper(2)})
        now = datetime.datetime.now(datetime.timezone.utc)
        for doc in self.db.groupes_acces.find():
            self.assertTrue(datetime.timedelta(days=29) <= doc["until"] - now <= datetime.timedelta(days=30))
            self.assertEqual((0, 0), (doc["until"].hour, doc["until"].minute))             # le jour d'une visite, pas l'heure
        self.db.groupes_acces.update_one({"manage": False}, {"$set": {"until": now}})
        self.found("no_access", me.call("GET", path))
        self.assertEqual(1, len(self.owner.ok("GET", path)["items"]))
        self.assertEqual(1, self.db.groupes_acces.count_documents({}))
        self.db.groupes_acces.update_one({}, {"$set": {"until": now + datetime.timedelta(days=3)}})
        self.owner.ok("GET", path)                                             # une visite prolonge l'accès et le groupe
        self.assertGreater(self.db.groupes_acces.find_one()["until"], now + datetime.timedelta(days=28))
        self.db.groupes_acces.update_one({}, {"$set": {"until": now}})
        me.ok("GET", "/api/groupes")
        self.found("no_access", self.owner.call("GET", path))

    def test_the_welcome_article_is_never_replaced_alone(self):
        path, invite = self.make()
        other = self.owner.ok("POST", path + "/articles", {"url": self.paper(2)})["id"]
        first = self.owner.ok("GET", path)["first"]
        self.assertNotEqual(other, first)
        self.assertTrue(self.owner.ok("DELETE", path + "/articles/" + first)["removed"])
        self.assertIsNone(self.person().ok("POST", "/api/groupes/ouvrir", {"invite": invite})["first"])
        self.assertIsNone(self.owner.ok("GET", path)["first"])
        me = self.join(path, invite)
        self.found("not_manager", me.call("PUT", path + "/accueil", {"article": other}))
        self.found("not_yours", me.call("DELETE", path + "/articles/" + other))
        self.owner.ok("PUT", path + "/accueil", {"article": other})
        self.assertEqual(other, self.person().ok("POST", "/api/groupes/ouvrir", {"invite": invite})["first"]["id"])

    def test_creating_twice_or_failing_leaves_one_or_none(self):
        path, invite = self.make()
        again = self.owner.ok("PUT", path, {"name": "La promo", "url": self.paper(1)})     # le même envoi, répété
        self.assertNotEqual(invite, again["invite"])
        self.assertEqual((1, 1), (self.db.groupes.count_documents({}), self.db.groupes_acces.count_documents({})))
        self.found("no_access", self.person().call("PUT", path, {"name": "Autre", "url": self.paper(2)}))
        from server import communautes
        with mock.patch.object(communautes, "_add", side_effect=RuntimeError), mock.patch("sys.stderr"):
            who = self.person()
            self.assertEqual(500, who.call("PUT", "/api/groupes/" + "a" * 24, {"name": "Autre", "url": self.paper(2)})[0])
        self.assertEqual([], who.ok("GET", "/api/groupes")["items"])
        self.found("not_manager", self.join(path, invite).call("PUT", path, {"name": "La promo", "url": self.paper(1)}))      # répéter la création n'est pas un moyen d'inviter
        self.db.groupes_acces.delete_many({"manage": False})
        self.assertEqual((1, 1), (self.db.groupes.count_documents({}), self.db.groupes_acces.count_documents({})))
        for wrong in ("", " " * 5, "x" * 61, None):
            self.assertEqual(400, self.owner.call("PUT", "/api/groupes/" + "b" * 24, {"name": wrong, "url": self.paper(1)})[0])

    def test_a_report_reaches_the_team_and_hides_nothing(self):
        path, invite = self.make()
        me, article = self.join(path, invite), self.owner.ok("GET", path)["items"][0]["id"]
        for _ in range(2):
            me.ok("POST", path + "/articles/%s/signaler" % article)
            me.ok("POST", path + "/signaler")
        self.assertEqual(2, self.db.groupes_signalements.count_documents({}))
        self.assertEqual(1, len(self.owner.ok("GET", path)["items"]))
        me.ok("DELETE", path)
        self.assertEqual([None, None], [x.get("access") for x in self.db.groupes_signalements.find()])

    def test_the_base_keeps_no_exact_moment(self):
        """Ni dans un numéro, ni dans une date : une réaction et un partage faits au même instant ailleurs ne se retrouvent pas."""
        path, invite = self.make()
        me = self.join(path, invite)
        ids = [self.owner.ok("POST", path + "/articles", {"url": self.paper(n)})["id"] for n in (2, 3)]
        me.ok("PUT", path + "/articles/" + ids[0], {"value": 1})
        me.ok("POST", path + "/articles/%s/signaler" % ids[0])
        self.assertEqual(ids[::-1], [x["id"] for x in self.owner.ok("GET", path)["items"]][:2])
        for name in (x for x in self.db.list_collection_names() if x.startswith("groupes")):
            for x in self.db[name].find():
                self.assertIsInstance(x["_id"], str, name)
        self.assertEqual({0}, {x["at"].minute for x in self.db.groupes_articles.find()})
        self.assertEqual({0}, {x["until"].minute % 15 + x["until"].second for x in self.db.groupes_reactions.find()})
        self.assertEqual({0}, {x["until"].minute + x["until"].second + x["until"].microsecond for x in self.db.groupes_apercus.find()})

    def test_the_team_reads_the_reports_and_answers(self):
        """admin.html et tools/communautes.py : lire les signalements, retirer un article partout, fermer une communauté."""
        (one, invite), (two, _) = self.make(), self.make(self.person(), name="La ville")
        me, article, group = self.join(one, invite), self.owner.ok("GET", one)["items"][0]["id"], one.split("/")[-1]
        me.ok("POST", one + "/articles/%s/signaler" % article)
        me.ok("POST", one + "/signaler")
        self.owner.ok("POST", one + "/articles/%s/signaler" % article, {"remove": True})
        team, where = Person(), "/api/admin/communautes"
        with mock.patch.dict(os.environ, {"OPIDIA_ADMIN": "cle-inventee-pour-cet-essai-0123456789"}):
            self.found("admin", self.owner.call("GET", where))                                                   # un membre n'y a pas accès
            self.found("admin", self.owner.call("PUT", where + "/" + group, {"do": "close"}))
            team.ok("POST", "/api/admin/session", {"key": "cle-inventee-pour-cet-essai-0123456789"})
            seen = team.ok("GET", where)["items"]
            self.assertEqual([(article, 2, True), (group, 1, False)], [(x["id"], x["n"], x["remove"]) for x in seen])
            self.assertEqual({"id", "group", "n", "remove", "what", "url"}, set().union(*seen))                 # ni membre, ni qui a signalé
            self.found("what", team.call("PUT", where + "/" + group, {"do": "autre"}))
            team.ok("PUT", where + "/" + group, {"do": "keep"})
            self.assertEqual([article], [x["id"] for x in team.ok("GET", where)["items"]])
            team.ok("PUT", where + "/" + article, {"do": "remove"})
            self.assertEqual(([], []), (self.owner.ok("GET", one)["items"], self.db.groupes_articles.distinct("title")))          # dans les deux communautés
            self.assertNotEqual(200, self.owner.call("POST", one + "/articles", {"url": self.paper(1)})[0])
            self.found("gone", team.call("PUT", where + "/" + article, {"do": "remove"}))
            team.ok("PUT", where + "/" + group, {"do": "close"})
            self.assertEqual(["La ville"], [x["name"] for x in self.db.groupes.find()])
            with mock.patch.dict(os.environ, {"OPIDIA_COMMUNAUTES": "non"}):
                self.assertEqual({"open": False, "items": []}, team.ok("GET", where))

    def test_they_are_open_unless_the_server_says_no(self):
        from server import communautes
        os.environ.pop("OPIDIA_COMMUNAUTES")
        self.assertTrue(communautes.is_open())
        with mock.patch.dict(os.environ, {"OPIDIA_COMMUNAUTES": "non"}):
            self.assertFalse(communautes.is_open())

    def test_the_page_loads_nothing_from_elsewhere(self):
        """communautes.html : rien d'ailleurs, sauf Wikipédia (la photo d'un sujet, la recherche d'une page) ; aucun programme dans la page, aucune clé demandée, aucun cookie lu. Et elle part avec le site."""
        text = {}
        for name in ("communautes.html", "app/communautes.js", "app/communautes.css"):
            with open(os.path.join(ROOT, "web", name), encoding="utf-8") as f:
                text[name] = f.read()
        from tools import publier
        self.assertEqual({"site/" + name for name in text}, {name for name in publier.site() if "communautes" in name})
        page, script = text["communautes.html"], text["app/communautes.js"]
        self.assertEqual({"/favicon.svg", "app/fil.css", "app/communautes.css", "app/communautes.js"}, set(re.findall(r'(?:src|href)="([^"]+)"', page)) - {"#", "#main", "app.html#search"})
        self.assertIn("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' https://upload.wikimedia.org https://thumb.wikimedia.org; connect-src 'self' https://fr.wikipedia.org https://en.wikipedia.org;", page)
        self.assertNotRegex(page, r"<script(?! src=)|<style| style=| on\w+=")
        with open(os.path.join(ROOT, "web", "app", "fil.css"), encoding="utf-8") as f:
            self.assertNotRegex(text["app/communautes.css"] + f.read(), r"@import|url\((?!['\"]?data:)")
        script = re.sub(r"/\*.*?\*/", "", script, flags=re.S)
        for word in ("navigator.credentials", "document.cookie", "sendBeacon", "XMLHttpRequest", "innerHTML +=", "eval(", " style="):
            self.assertNotIn(word, script)
        self.assertEqual(["'https://' + LANG + '.wikipedia.org/w/api.php"], re.findall(r"""['"]https?://.{0,45}?php""", script))          # le navigateur demande une page à Wikipédia, sans cookie et sans dire d'où
        self.assertEqual(1, len(re.findall(r"https?://(?=')", script)))
        self.assertIn("{ credentials: 'omit', referrerPolicy: 'no-referrer' }", script)
        self.assertEqual([], re.findall(r"""['"]https?://[^'"]+""", script))

    def test_too_many_requests_without_keeping_the_address(self):
        path, invite = self.make()
        who = Person("203.0.113.9")
        codes = [who.call("POST", "/api/groupes/ouvrir", {"invite": invite})[0] for _ in range(301)]
        self.assertEqual((200, 429), (codes[299], codes[300]))
        kept = json.dumps(list(self.db.limits.find()), default=str)
        self.assertNotIn(path[-24:], kept)
        self.assertNotIn("203.0.113.9", kept)

    def test_the_newspaper_does_not_see_who_shows_its_photo(self):
        """La photo passe par le serveur ; la page ne reçoit jamais son adresse chez le journal."""
        import base64
        from server import aws, press
        from server.app import Request, handle
        path, invite = self.make()
        self.papers[self.paper(2)] = '<meta property="og:title" content="Avec une photo"><meta property="og:image" content="https://img.a2.fr/p.jpg">'
        added = self.owner.ok("POST", path + "/articles", {"url": "https://a2.fr/une-nouvelle-bien-longue-2"})["id"]
        shown = self.owner.ok("GET", path)
        self.assertEqual({"Avec une photo": True, "Une nouvelle numéro 1 parmi beaucoup": False}, {x["title"]: x["photo"] for x in shown["items"]})
        self.assertNotIn("img.a2.fr", json.dumps(shown))
        asked = []

        def picture(url):
            asked.append(url)
            return press.Picture("image/jpeg", b"\xff\xd8photo")
        with mock.patch.object(press, "picture", picture):
            status, headers, data = handle(Request("GET", "/api/groupes/photo/" + added))       # sans compte : une invitation se lit avant de s'inscrire
            self.assertEqual((200, b"\xff\xd8photo", ["https://img.a2.fr/p.jpg"]), (status, data, asked))
            self.assertEqual(("image/jpeg", "nosniff"), (dict(headers)["Content-Type"], dict(headers)["X-Content-Type-Options"]))
            answer = aws.handler({"rawPath": "/api/groupes/photo/" + added, "headers": {}, "requestContext": {"http": {"method": "GET", "sourceIp": "1.2.3.4"}}}, None)
            self.assertEqual((True, b"\xff\xd8photo"), (answer["isBase64Encoded"], base64.b64decode(answer["body"])))
        first = [x["id"] for x in shown["items"] if not x["photo"]][0]
        for wrong in (first, "0" * 24):
            self.found("no_photo", self.owner.call("GET", "/api/groupes/photo/" + wrong))
        with mock.patch.object(press, "picture", side_effect=press.Unreadable("panne")):
            self.found("no_photo", self.owner.call("GET", "/api/groupes/photo/" + added))
        with mock.patch.dict(os.environ, {"OPIDIA_COMMUNAUTES": "non"}):
            self.found("address", self.owner.call("GET", "/api/groupes/photo/" + added))

    def test_closed_nothing_opens_and_nothing_is_said(self):
        path, invite = self.make()
        for value in ("", "non", "https://groupes.example"):                    # une ancienne valeur, une adresse, ne l'ouvre pas
            with mock.patch.dict(os.environ, {"OPIDIA_COMMUNAUTES": value}):
                for where in ("/api/version", "/api/me"):
                    self.assertNotIn("communautes", self.owner.ok("GET", where))
                for call in (("GET", "/api/groupes"), ("GET", path), ("POST", "/api/groupes/ouvrir", {"invite": invite})):
                    self.assertEqual((404, "address"), (lambda a: (a[0], a[1]["error"]))(self.owner.call(*call)))
        for where in ("/api/version", "/api/me"):
            self.assertIs(True, self.owner.ok("GET", where)["communautes"])


class GroupOpinions(ApiTest):
    """« Nos avis » (server/communautes.py) : ce qu'un groupe pense d'un sujet, ce que l'écran n'en dit pas, et ce qu'une copie de la base ne dit pas."""

    found, paper, make, join, dump = (Communities.__dict__[name] for name in ("found", "paper", "make", "join", "dump"))

    def setUp(self):
        from server import topics
        super().setUp()
        topics.MIN_NOTES = 5
        self.owner = self.person()

    def group(self, people=0, topic="Q90", name="La promo", owner=None):
        """Un groupe inventé où un sujet est proposé : (son adresse, son invitation, ses membres)."""
        path, invite = self.make(owner, name=name)
        (owner or self.owner).ok("POST", path + "/sujets", {"topic": topic})
        return path, invite, [self.join(path, invite) for _ in range(people)]

    def note(self, who, path, value, topic="Q90", **more):
        return who.ok("PUT", "%s/sujets/%s/avis" % (path, topic), dict({"value": value}, **more))

    def see(self, who, path, topic="Q90"):
        return who.ok("GET", "%s/sujets/%s" % (path, topic))

    def later(self):
        """Le quart d'heure passe."""
        self.db.groupes_avis.update_many({"at": {"$exists": True}}, {"$set": {"at": datetime.datetime(2026, 1, 1)}})

    def value(self, who, topic="Q90"):
        """La note rangée sur Opidia : l'API ne la donne à personne, le test la lit dans la base."""
        found = self.db.ratings.find_one({"account": self.db.accounts.find_one({"pseudo": who.pseudo})["_id"], "topic": topic})
        return found and found["value"]

    def test_two_opinions_open_the_result(self):
        """À deux, on voit le résultat. Seul, non : ce serait revoir sa propre note."""
        path, _, people = self.group(6)
        seen = self.note(people[0], path, -10)
        self.assertEqual((False, True), (seen["open"], seen["done"]))
        self.assertFalse({"n", "dist", "median"} & set(seen))
        self.assertFalse({"n", "dist", "median"} & set(self.owner.ok("GET", path)["topics"][0]))
        seen = self.note(people[1], path, 10)
        self.assertEqual((2, [1, 0, 0, 0, 1], True, False), (seen["n"], seen["dist"], seen["split"], seen["later"]))
        for n, value in ((2, 0), (3, 10), (4, -10)):                            # les cinq premiers se voient tout de suite
            self.assertEqual(n + 1, self.note(people[n], path, value)["n"])
        seen = self.see(self.owner, path)
        self.assertEqual(([2, 0, 1, 0, 2], 0, True), (seen["dist"], seen["median"], seen["split"]))
        seen = self.note(people[5], path, 3)                                    # le sixième attend le quart d'heure
        self.assertEqual((5, True), (seen["n"], seen["later"]))
        self.later()
        self.assertEqual((6, [2, 0, 1, 1, 2]), (lambda x: (x["n"], x["dist"]))(self.see(self.owner, path)))
        self.assertEqual(6, self.owner.ok("GET", path)["topics"][0]["n"])
        rare = people[0].ok("GET", "/api/topics/Q90")                           # sur Opidia, rien ne change : cinq notes
        self.assertEqual((True, 6), (rare["open"], rare["n"]))

    def test_opidia_still_needs_five(self):
        path, _, people = self.group(2)
        for who in people:
            self.note(who, path, 3)
        self.assertTrue(self.see(people[0], path)["open"])
        seen = people[0].ok("GET", "/api/topics/Q90")
        self.assertEqual((2, False, 3, None), (seen["n"], seen["open"], seen["need"], seen["dist"]))
        self.assertFalse(people[0].ok("GET", "/api/groupes/comparer/Q90")["all"]["open"])

    def test_a_change_does_not_show_at_once(self):
        """Sur un téléphone prêté, toucher une autre note, ou retirer l'avis, ne dit pas aussitôt celle d'avant."""
        path, _, people = self.group(3)
        for who in people:
            self.note(who, path, 3)
        self.assertEqual([0, 0, 0, 3, 0], self.see(people[0], path)["dist"])
        for value in (-10, 10):
            seen = self.note(people[0], path, value)
            self.assertEqual(([0, 0, 0, 3, 0], True), (seen["dist"], seen["later"]))
        seen = people[1].ok("DELETE", path + "/sujets/Q90/avis")
        self.assertEqual(([0, 0, 0, 3, 0], False), (seen["dist"], seen["done"]))
        self.later()
        self.assertEqual([0, 0, 0, 1, 1], self.see(people[0], path)["dist"])
        self.assertEqual(2, self.db.groupes_avis.count_documents({}))
        self.assertEqual(0, self.db.groupes_avis.count_documents({"$or": [{"at": {"$exists": True}}, {"was": {"$exists": True}}]}))      # l'heure ne reste pas
        self.assertEqual({"open": False}, {k: v for k, v in people[2].ok("DELETE", path + "/sujets/Q90/avis").items() if k in ("open", "n", "dist")})      # il en reste un : fermé tout de suite

    def test_the_screen_is_the_same_for_who_rated_elsewhere(self):
        path, _, (one, two) = self.group(2)
        one.ok("PUT", "/api/topics/Q90/rating", {"value": -3})
        self.assertEqual(self.see(one, path), self.see(two, path))
        self.assertEqual(one.ok("GET", path), two.ok("GET", path))
        self.assertEqual(0, self.db.groupes_avis.count_documents({}))
        self.note(one, path, -3)
        self.assertEqual({"done"}, {k for k, v in self.see(one, path).items() if v != self.see(two, path)[k]})      # noté ici : on le dit, jamais combien

    def test_one_opinion_follows_where_it_was_given(self):
        """Une même personne, sur un même sujet : Opidia, puis trois groupes, dans l'ordre où elle agit."""
        from server import communautes
        me, paths = self.person(), []
        for name in ("Amis", "Promo", "Travail"):
            path, invite, _ = self.group(name=name)
            me.ok("POST", path + "/entrer", {"invite": invite})
            paths.append(path)
        friends, school, work = paths
        account = self.db.accounts.find_one({"pseudo": me.pseudo})

        def held():
            out = [self.value(me)]
            for path in paths:
                mark = communautes._mark(account, path[-24:], "Q90")
                row = self.db.groupes_avis.find_one({"_id": mark}) or {"v": None}
                out.append(next((v for v in (-10, -3, 0, 3, 10) if communautes._seal(mark, v) == row["v"]), None))
            return out
        me.ok("PUT", "/api/topics/Q90/rating", {"value": -3})
        self.assertEqual([-3, None, None, None], held())
        self.note(me, friends, 3)
        self.assertEqual([3, 3, None, None], held())
        self.note(me, school, 10)
        self.assertEqual([10, 10, 10, None], held())
        me.ok("PUT", "/api/topics/Q90/rating", {"value": -10})
        self.assertEqual([-10, -10, -10, None], held())
        me.ok("DELETE", school + "/sujets/Q90/avis")
        self.assertEqual([-10, -10, None, None], held())
        self.note(me, friends, 0)
        self.assertEqual([0, 0, None, None], held())                            # un avis retiré d'un groupe n'y revient pas tout seul
        self.assertEqual(["Promo", "Travail"], [x["name"] for x in self.see(me, friends)["others"]])
        self.note(me, friends, 3, also=[work[-24:]])
        self.assertEqual([3, 3, None, 3], held())
        me.ok("DELETE", "/api/topics/Q90/rating")
        self.assertEqual([None, None, None, None], held())
        self.assertEqual(1, self.db.topics.find_one({"_id": "Q90"})["stats"]["n"] + 1)

    def test_who_may_write_where(self):
        path, _, (me,) = self.group(1)
        other, _, _ = self.group(name="La ville")
        outside = self.person()
        for call in (("GET", "/sujets/Q90"), ("PUT", "/sujets/Q90/avis", {"value": 3}), ("DELETE", "/sujets/Q90/avis"), ("POST", "/sujets", {"topic": "Q90"}), ("DELETE", "/sujets/Q90")):
            self.found("no_access", outside.call(call[0], path + call[1], *call[2:]))
        self.found("no_access", me.call("PUT", path + "/sujets/Q90/avis", {"value": 3, "also": [other[-24:]]}))
        for value in (5, True, "3", None, "none"):
            self.found("value", me.call("PUT", path + "/sujets/Q90/avis", {"value": value}))
        self.found("gone_topic", me.call("PUT", path + "/sujets/Q7889/avis", {"value": 3}))
        self.assertEqual((0, 0), (self.db.groupes_avis.count_documents({}), self.db.ratings.count_documents({})))
        new = Person("10.9.0.7")
        new.ok("POST", "/api/account", {"code": "777321"})                      # les trois questions d'abord : la note compte aussi sur Opidia
        new.ok("POST", path + "/entrer", {"invite": self.owner.ok("POST", path + "/invitation")["invite"]})
        self.found("incomplete", new.call("PUT", path + "/sujets/Q90/avis", {"value": 3}))

    def test_a_topic_is_proposed_once_and_without_a_rating(self):
        path, _, (me,) = self.group(1)
        me.ok("PUT", "/api/topics/Q7889/rating", {"value": 10})
        self.assertTrue(me.ok("POST", path + "/sujets", {"topic": "Q7889"})["new"])
        self.assertFalse(self.owner.ok("POST", path + "/sujets", {"topic": "Q7889"})["new"])
        self.assertEqual(["Q7889", "Q90"], [x["id"] for x in me.ok("GET", path)["topics"]])
        self.assertEqual((0, True, False), (self.db.groupes_avis.count_documents({}), self.see(me, path, "Q7889")["own"], self.see(me, path, "Q7889")["done"]))
        self.db.topics.update_one({"_id": "Q7889"}, {"$set": {"closed": "foi"}})         # fermée depuis : elle ne se montre plus
        self.assertEqual(["Q90"], [x["id"] for x in me.ok("GET", path)["topics"]])
        self.found("closed", me.call("POST", path + "/sujets", {"topic": "Q7889"}))
        self.found("topic", me.call("POST", path + "/sujets", {"topic": "Q999999999"}))
        self.found("not_yours", me.call("DELETE", path + "/sujets/Q90"))
        self.note(me, path, 3)
        self.assertFalse(self.owner.ok("DELETE", path + "/sujets/Q90")["removed"])       # quelqu'un l'a noté : le sujet reste, sans qui l'a proposé
        self.assertIsNone(self.db.groupes_sujets.find_one({"topic": "Q90"})["by"])

    def test_an_arrow_and_an_opinion_do_not_mix(self):
        path, _, (me,) = self.group(1)
        article = me.ok("GET", path)["items"][0]["id"]
        me.ok("PUT", path + "/articles/" + article, {"value": 1})
        self.assertEqual((0, 0), (self.db.groupes_avis.count_documents({}), self.db.ratings.count_documents({})))
        self.note(me, path, -10)
        self.assertEqual([1], [x["value"] for x in self.db.groupes_reactions.find()])

    def test_an_empty_group_then_its_first_topic(self):
        import secrets
        path = "/api/groupes/" + secrets.token_hex(12)
        invite = self.owner.ok("PUT", path, {"name": "Les amis"})["invite"]
        reader, ask = Person("10.9.0.8"), {"invite": invite}
        seen = reader.ok("POST", "/api/groupes/ouvrir", ask)
        self.assertEqual((None, None, True), (seen["first"], seen["topic"], seen["empty"]))
        self.owner.ok("POST", path + "/sujets", {"topic": "Q90"})
        self.owner.ok("POST", path + "/sujets", {"topic": "Q7889"})
        seen = reader.ok("POST", "/api/groupes/ouvrir", ask)
        self.assertEqual(({"id", "title", "desc", "image"}, "Q90", False), (set(seen["topic"]), seen["topic"]["id"], seen["empty"]))      # aucun résultat avant d'entrer
        self.assertEqual("Q7889", reader.ok("POST", "/api/groupes/ouvrir", dict(ask, topic="Q7889"))["topic"]["id"])      # le lien d'un sujet ouvre ce sujet
        self.assertIsNone(reader.ok("POST", "/api/groupes/ouvrir", dict(ask, topic="Q9001"))["topic"])      # pas proposé ici : aucun autre à sa place
        self.assertEqual("Q7889", self.owner.ok("PUT", path + "/accueil", {"topic": "Q7889"})["first"])
        self.assertEqual("Q7889", self.owner.ok("GET", path)["first"])
        made = "/api/groupes/" + secrets.token_hex(12)
        self.owner.ok("PUT", made, {"name": "La ville", "topic": "Q90"})
        self.assertEqual("Q90", self.owner.ok("GET", made)["first"])

    def test_the_same_topic_in_each_group(self):
        first, one, people = self.group(5, name="Amis")
        second, two, _ = self.group(name="Promo")
        for who in people:
            self.note(who, first, -10)
        people[0].ok("POST", second + "/entrer", {"invite": two})
        seen = people[0].ok("GET", "/api/groupes/comparer/Q90")
        self.assertEqual([("Amis", True), ("Promo", False)], [(x["name"], x["open"]) for x in seen["items"]])
        self.assertEqual((5, -10, 5), (seen["items"][0]["n"], seen["items"][0]["median"], seen["all"]["n"]))
        self.assertEqual(["Amis"], [x["name"] for x in people[1].ok("GET", "/api/groupes/comparer/Q90")["items"]])

    def test_leaving_erases_the_opinions_of_this_group_only(self):
        first, _, (me, other) = self.group(2, name="Amis")
        second, two, _ = self.group(name="Promo")
        me.ok("POST", second + "/entrer", {"invite": two})
        for path in (first, second):
            self.note(me, path, 3)
        self.note(other, first, 3)
        self.assertEqual(1, me.ok("GET", first + "/depart")["notes"])
        me.ok("DELETE", first)
        self.assertEqual((1, 1, 3), (self.db.groupes_avis.count_documents({"group": first[-24:]}), self.db.groupes_avis.count_documents({"group": second[-24:]}), self.value(me)))
        self.db.groupes_acces.update_many({"manage": False}, {"$set": {"until": datetime.datetime(2026, 1, 1)}})      # un accès oublié : l'avis reste
        self.owner.ok("GET", first)
        self.assertEqual((2, 0), (self.db.groupes_avis.count_documents({}), self.db.groupes_acces.count_documents({"manage": False})))
        me.ok("DELETE", "/api/me")                                              # le compte supprimé l'efface quand même
        self.assertEqual(1, self.db.groupes_avis.count_documents({}))
        self.owner.ok("DELETE", "/api/me")
        other.ok("DELETE", "/api/me")
        self.assertEqual(0, self.db.groupes_avis.count_documents({}))

    def test_a_stolen_base_does_not_tell_who_thinks_what(self):
        """Une copie de la base : ni le compte, ni la note, ni deux notes d'une même personne qui se ressemblent."""
        path, _, (me, other) = self.group(2)
        me.ok("POST", path + "/sujets", {"topic": "Q7889"})
        for topic in ("Q90", "Q7889"):
            self.note(me, path, 10, topic)
            self.note(other, path, 10, topic)
        rows = list(self.db.groupes_avis.find())
        self.assertEqual((4, 4, 4), (len(rows), len({x["_id"] for x in rows}), len({x["v"] for x in rows})))      # quatre fois +10 : rien de commun
        self.assertEqual({"_id", "group", "topic", "v"}, set().union(*rows))
        codes = {x["_id"] for x in self.db.groupes_acces.find()}
        self.assertFalse(codes & {x["_id"] for x in rows})
        inside, outside = self.dump(True), self.dump(False)
        for account in self.db.accounts.find():
            self.assertNotIn(str(account["_id"]), inside)
        for x in rows:
            self.assertNotIn(x["_id"], outside)
        self.note(me, path, 3)                                                  # un avis changé : l'heure où il comptera, au quart d'heure près
        moment = self.db.groupes_avis.find_one({"at": {"$exists": True}})["at"]
        self.assertEqual((0, 0), (moment.minute % 15, moment.second))
        self.assertNotIn(path[-24:], "".join(json.dumps(list(self.db[name].find()), default=str) for name in ("ratings", "topics", "events", "history", "accounts", "sessions")))


if __name__ == "__main__":
    unittest.main()
