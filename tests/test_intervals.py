import unittest
from provenance.quality import review

SITE = [{"name": "Park", "asset_id": "p"}]


def row(key, value, *pair):
    record = dict(name="Park", scope="site", metric="capacity", unit="kH100e",
                  period="2026-12", basis="current", origin=key, reference=key,
                  independent=True, value=value)
    if pair:
        record["interval"] = list(pair)
    return record


A = row("a", 800, 700, 900)
B = row("b", 920, 820, 1020)
C = row("c", 1050, 950, 1150)


def run(*others):
    return review(A, others, SITE)["interval_analysis"]


class IntervalTests(unittest.TestCase):
    def test_chain(self):
        r = run(B, C)
        self.assertEqual(r["state"], "global_conflict")
        self.assertEqual(r["conflicts"], [["a", "c"]])
        self.assertEqual(r["maximal_groups"], [
            {"origins": ["a", "b"], "intersection": ["820", "900"]},
            {"origins": ["b", "c"], "intersection": ["950", "1020"]}])
        self.assertIsNone(r["available_intersection"])
        self.assertEqual(r, run(C, B))

    def test_touch(self):
        r = run(B, row("d", 900, 900, 950))
        self.assertEqual(r["available_intersection"], ["900", "900"])
        self.assertEqual(len(r["maximal_groups"]), 1)
        self.assertEqual(r["state"], "common_overlap")

    def test_missing(self):
        self.assertEqual(run(B, row("d", 850))["state"], "insufficient_intervals")

    def test_same_origin(self):
        self.assertEqual(len(run(B, B)["nodes"]), 2)
        self.assertIn("b", run(B, dict(B, interval=[800, 990]))["omitted"])

    def test_exclusion(self):
        self.assertEqual(run(B), run(B, dict(C, scope="state"), dict(C, independent=False)))

    def test_invalid(self):
        for pair in [[920], [1000, 900], [0, "NaN"], [-1, 920], [0, 900]]:
            with self.assertRaises(ValueError):
                run(dict(B, interval=pair))

    def test_no_pooling(self):
        r = review(A, [B], SITE)
        self.assertIsNone(r["combined_estimate"])
        self.assertIsNone(r["uncertainty_interval"])
