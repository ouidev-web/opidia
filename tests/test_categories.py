"""Vérifie le classement des sujets.   Lancer :  python3 -m unittest discover tests

Aucun de ces tests ne contacte Wikidata : ils utilisent l'arbre des classes
livré avec l'application et, pour de vrais sujets, les réponses de Wikidata
enregistrées dans tests/fixtures/wikidata_sample.json.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from server import categories  # noqa: E402

with open(os.path.join(ROOT, "server", "wd_classes.json"), encoding="utf-8") as handle:
    CLASS_TREE = json.load(handle)
with open(os.path.join(ROOT, "tests", "fixtures", "wikidata_sample.json"), encoding="utf-8") as handle:
    SAMPLE = json.load(handle)


def facts(instance_of=(), subclass_of=(), occupations=(), positions=(), dead=False):
    return {"instance_of": list(instance_of), "subclass_of": list(subclass_of),
            "occupations": list(occupations), "positions": list(positions), "dead": dead}


class Taxonomy(unittest.TestCase):
    def test_the_2021_lists_are_still_there(self):
        labels = {c["id"]: c["label"] for c in categories.CATEGORIES}
        for category_id in ("apps-games", "books", "movies", "music", "travels", "tv-shows"):
            self.assertIn(category_id, labels)
        for category_id in ("p-art", "p-business", "p-fashion", "p-media", "p-music",
                            "p-politics", "p-science", "p-spiritual", "p-sport", "p-other"):
            self.assertIn(category_id, labels)

    def test_every_category_belongs_to_a_known_family(self):
        known = {f["id"] for f in categories.FAMILIES}
        ids = [c["id"] for c in categories.CATEGORIES]
        self.assertEqual(len(ids), len(set(ids)))
        for category in categories.CATEGORIES:
            self.assertIn(category["family"], known)

    def test_a_dead_person_moves_to_the_historical_family(self):
        self.assertEqual(categories.describe("p-science", False)["family"], "people")
        self.assertEqual(categories.describe("p-science", True)["family"], "people_past")
        self.assertEqual(categories.describe("movies", True)["family"], "culture")
        self.assertIsNone(categories.describe(None))
        self.assertIsNone(categories.describe("inconnue"))

    def test_tree_counts_living_and_historical_people_apart(self):
        tree = categories.tree({("p-sport", False): 2, ("p-sport", True): 1, ("movies", False): 4})
        by_id = {family["id"]: family for family in tree}
        self.assertEqual(by_id["people"]["count"], 2)
        self.assertEqual(by_id["people_past"]["count"], 1)
        self.assertEqual(by_id["culture"]["count"], 4)
        self.assertEqual(categories.category_ids("people_past"), categories.category_ids("people"))
        self.assertEqual(categories.category_ids("culture", "p-sport"), [])
        self.assertEqual(categories.category_ids("inconnue"), [])


class Rules(unittest.TestCase):
    def classify(self, qid="Q0", description=None, parents=None, **kwargs):
        return categories.classify(qid, facts(**kwargs), parents or {}, description)

    def test_exact_class_like_in_2021(self):
        self.assertEqual(self.classify(instance_of=["Q11424"])["category"], "movies")
        self.assertEqual(self.classify(instance_of=["Q5398426"])["category"], "tv-shows")
        self.assertEqual(self.classify(instance_of=["Q7889"])["category"], "games")

    def test_climbs_the_class_tree(self):
        parents = {"Q900001": ["Q900002"], "Q900002": ["Q11424"]}
        result = self.classify(instance_of=["Q900001"], parents=parents)
        self.assertEqual((result["category"], result["via"]), ("movies", "Q11424"))

    def test_does_not_climb_further_than_allowed(self):
        chain = {"Q900001": ["Q900002"], "Q900002": ["Q900003"], "Q900003": ["Q900004"],
                 "Q900004": ["Q11424"]}
        self.assertEqual(self.classify(instance_of=["Q900001"], parents=chain)["category"], "other")

    def test_a_precise_class_beats_a_general_one(self):
        # Une marque (rang 2) qui est aussi un aliment (rang 1) : c'est la cuisine.
        parents = {"Q900001": ["Q2095"]}
        result = self.classify(instance_of=["Q167270"], subclass_of=["Q900001"], parents=parents)
        self.assertEqual(result["category"], "food")

    def test_the_topic_itself_can_be_a_class(self):
        self.assertEqual(self.classify(qid="Q7889")["category"], "games")

    def test_nothing_known_falls_back(self):
        self.assertEqual(self.classify()["category"], "other")
        self.assertEqual(categories.classify("Q1", None, {})["category"], "other")

    def test_description_helps_only_when_wikidata_is_silent(self):
        described = self.classify(description="système d'arbitrage vidéo du football")
        self.assertEqual((described["category"], described["via"]), ("sport", "description"))
        film = self.classify(instance_of=["Q11424"], description="film sur le football")
        self.assertEqual(film["category"], "movies")

    def test_person_by_occupation(self):
        result = self.classify(instance_of=["Q5"], occupations=["Q937857"])
        self.assertEqual((result["category"], result["historical"]), ("p-sport", False))
        dead = self.classify(instance_of=["Q5"], occupations=["Q169470"], dead=True)
        self.assertEqual((dead["category"], dead["historical"]), ("p-science", True))

    def test_person_occupation_through_its_parent_class(self):
        parents = {"Q900010": ["Q2066131"]}      # un sport précis → « sportif »
        result = self.classify(instance_of=["Q5"], occupations=["Q900010"], parents=parents)
        self.assertEqual(result["category"], "p-sport")

    def test_person_majority_of_occupations_wins(self):
        result = self.classify(instance_of=["Q5"],
                               occupations=["Q33999", "Q177220", "Q639669", "Q36834"])
        self.assertEqual(result["category"], "p-music")

    def test_head_of_state_is_politics_whatever_the_first_career(self):
        parents = {"Q900020": ["Q48352"]}        # « président de … » → chef d'État
        result = self.classify(instance_of=["Q5"], positions=["Q900020"], parents=parents,
                               occupations=["Q33999", "Q245068", "Q28389", "Q3282637"],
                               description="acteur et homme d'État")
        self.assertEqual(result["category"], "p-politics")

    def test_religious_figure_stays_spiritual_even_as_head_of_state(self):
        parents = {"Q19546": ["Q48352", "Q15995642"]}
        result = self.classify(instance_of=["Q5"], positions=["Q19546"], parents=parents,
                               occupations=["Q250867", "Q29182", "Q36180"])
        self.assertEqual(result["category"], "p-spiritual")

    def test_person_without_any_clue(self):
        self.assertEqual(self.classify(instance_of=["Q5"])["category"], "p-other")

    def test_description_breaks_a_tie_between_occupations(self):
        result = self.classify(instance_of=["Q5"], occupations=["Q81096", "Q1028181"],
                               description="peintre et ingénieur italien")
        self.assertEqual(result["category"], "p-art")

    def test_typographic_apostrophe_in_descriptions(self):
        result = self.classify(instance_of=["Q5"], description="femme d’affaires française")
        self.assertEqual(result["category"], "p-business")


class RealTopics(unittest.TestCase):
    """De vrais sujets, avec la réponse de Wikidata enregistrée en décembre 2026."""

    def test_sample_lands_in_the_expected_categories(self):
        wrong = []
        for case in SAMPLE:
            result = categories.classify(case["qid"], case["facts"], CLASS_TREE, case["description"])
            if (result["category"], result["historical"]) != (case["category"], case["historical"]):
                wrong.append("%s : %s (attendu %s)" % (
                    case["title"], result["category"], case["category"]))
        self.assertEqual(wrong, [])

    def test_most_of_the_sample_does_not_need_the_description(self):
        same = 0
        for case in SAMPLE:
            result = categories.classify(case["qid"], case["facts"], CLASS_TREE, None)
            same += result["category"] == case["category"]
        self.assertGreaterEqual(same, len(SAMPLE) - 4)


class Closed(unittest.TestCase):
    """Les pages qui se lisent mais ne se notent pas, d'après Wikidata seul (categories.closed)."""

    def closed(self, qid="Q1", family=(), parents=None, **given):
        return categories.closed(qid, dict(facts(**given), family=list(family)), parents or {})

    def test_faith(self):
        self.assertEqual(self.closed(instance_of=["Q5"], positions=["Q19546"]), "foi")            # un pape
        self.assertEqual(self.closed(instance_of=["Q5"], occupations=["Q42857"]), "foi")          # un prophète
        self.assertEqual(self.closed(instance_of=["Q9174"]), "foi")                               # une religion
        self.assertEqual(self.closed(instance_of=["Q900001"], parents={"Q900001": ["Q9174"]}), "foi")

    def test_groups(self):
        self.assertEqual(self.closed("Q12131"), "groupe")                                         # le handicap
        self.assertEqual(self.closed(subclass_of=["Q12131"]), "groupe")
        self.assertEqual(self.closed(instance_of=["Q17888"]), "groupe")
        self.assertEqual(self.closed(instance_of=["Q41710"]), "groupe")

    def test_royal_families(self):
        for family in ("Q81589", "Q909452", "Q1129036", "Q1774915"):      # Royaume-Uni, Japon, Maroc, Jordanie
            self.assertEqual(self.closed(instance_of=["Q5"], family=[family]), "royaute")
            self.assertEqual(self.closed(family), "royaute")              # la page de la famille elle-même
        self.assertIsNone(self.closed(instance_of=["Q5"], family=["Q668182"]))                    # Monaco

    def test_everything_else_stays_open(self):
        self.assertIsNone(self.closed(instance_of=["Q11424"]))
        self.assertIsNone(self.closed(instance_of=["Q5"], occupations=["Q82955"]))
        self.assertIsNone(self.closed(instance_of=["Q12136"]))                                    # une maladie
        far = {"Q900001": ["Q900002"], "Q900002": ["Q900003"], "Q900003": ["Q9174"]}
        self.assertIsNone(self.closed(instance_of=["Q900001"], parents=far))                      # trop loin


if __name__ == "__main__":
    unittest.main()
