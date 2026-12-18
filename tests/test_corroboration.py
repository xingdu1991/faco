import unittest

from provenance.corroboration import assess, resolve

ASSETS = [{"name": "A Park", "asset_id": "a"}, {"name": "B Park", "asset_id": "b"}]
TARGET = dict(scope="site", metric="IT power", unit="MW", period="2026-12",
              basis="current", name="A Park", origin="baseline", reference="r", value="20")
ROW = dict(TARGET, independent=True, origin="operator", reference="release")


class CorroborationTests(unittest.TestCase):
    def test_alias_and_collision(self):
        self.assertEqual(resolve("  NORTH ", ASSETS, [("North", "a")]), "a")
        self.assertIsNone(resolve("A Park", ASSETS, [("a park", "b")]))
        self.assertIsNone(resolve("North", ASSETS, [("North", "missing")]))

    def test_same_disclosure(self):
        result = assess(TARGET, [ROW, dict(ROW, reference="filing", value="20.0")], ASSETS)
        self.assertEqual(result["agreeing_origins"], 1)

    def test_incompatible(self):
        for change in [dict(scope="state"), dict(scope="company"), dict(unit="GW"),
                       dict(period="2025"), dict(basis="forecast"), dict(name="B Park"),
                       dict(independent=False), dict(origin="Baseline"), dict(reference="r")]:
            self.assertEqual(assess(TARGET, [dict(ROW, **change)], ASSETS)["origins"], {})

    def test_conflict(self):
        other = dict(ROW, value="25", reference="other")
        result = assess(TARGET, [ROW, other], ASSETS)
        self.assertEqual(result["agreeing_origins"], 0)
        self.assertEqual(result["origins"]["operator"]["status"], "inconsistent_origin")
        self.assertEqual(assess(TARGET, [other], ASSETS)["origins"]["operator"]["status"], "differs")

    def test_invalid(self):
        with self.assertRaises(ValueError):
            assess(TARGET, [dict(ROW, value="Infinity")], ASSETS)
