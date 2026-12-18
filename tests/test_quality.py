import unittest

from provenance.quality import review

SITE = [{"name": "A", "asset_id": "a"}]
T = dict(name="A", metric="capacity", scope="site", unit="kH100e", basis="current",
         period="2026-12", reference="r", origin="baseline", value="1000")
E = dict(T, origin="operator", reference="s", independent=True, value="962",
         quality={"authority": "high"}, rationale="Direct operator disclosure")


class QualityTests(unittest.TestCase):
    def test_disagreement(self):
        rows = [E, dict(E, origin="utility", reference="u", value="780"),
                dict(E, origin="imagery", reference="i", value="750")]
        result = review(T, rows, SITE)
        self.assertEqual(result["state"], "disagreement_requires_review")
        self.assertEqual(result["evidence"], rows)
        self.assertIsNone(result["combined_estimate"])
        self.assertIsNone(result["uncertainty_interval"])

    def test_agreement_is_not_calibration(self):
        row = dict(E, value="1000")
        result = review(T, [row, dict(row, reference="duplicate")], SITE)
        self.assertEqual(result["comparison"]["agreeing_origins"], 1)
        self.assertEqual(result["state"], "exact_agreement")
        self.assertIsNone(result["combined_estimate"])

    def test_excluded_retained(self):
        result = review(T, [dict(E, scope="state")], SITE)
        self.assertEqual(result["state"], "insufficient_comparable_evidence")
        self.assertEqual(len(result["comparison"]["excluded"]), 1)
        self.assertEqual(result["profiles_target_first"][0]["authority"], "unknown")

    def test_unsupported_scores(self):
        for row in [dict(E, rationale=""), dict(E, quality={"authority": 0.9})]:
            with self.assertRaises(ValueError):
                review(T, [row], SITE)
