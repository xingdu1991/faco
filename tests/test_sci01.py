import json
import unittest
from pathlib import Path

from provenance.sci01 import evaluate


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "provenance/sci01_synthetic.json"
        self.data = json.loads(path.read_bytes())
        self.row = self.data["cases"][0]

    def test_metrics_and_empty(self):
        report = evaluate(self.data)
        g = report["tiers"]["G1"]
        self.assertEqual(g["mae_delta_faco_minus_epoch"], -5)
        self.assertEqual(g["epoch"]["bias"], -10)
        self.assertEqual(g["interval90"]["mpiw"], 20)
        self.assertIsNone(report["tiers"]["G2"]["faco"]["mae"])
        self.assertEqual(report["exploratory_only"]["G4"], 1)

    def test_separate_tiers(self):
        self.data["cases"].extend([
            dict(self.row, site_id="c", grade="G2", reference=200, interval90=None),
            dict(self.row, site_id="d", grade="G3", reference_origins=["r1", "r2"], reference=120),
            dict(site_id="e", grade="G5", grade_reason="unverified")])
        tiers = evaluate(self.data)["tiers"]
        self.assertEqual([r["n"] for r in tiers.values()], [1, 1, 1])
        self.assertIsNone(tiers["G2"]["interval90"]["picp"])
        self.assertEqual(tiers["G3"]["interval90"]["picp"], 0)

    def test_missing_interval_denominator(self):
        self.data["cases"].append(dict(self.row, site_id="c", interval90=None))
        self.row["reference"] = 115
        interval = evaluate(self.data)["tiers"]["G1"]["interval90"]
        self.assertEqual((interval["picp"], interval["n"], interval["missing"]), (1, 1, 1))

    def test_reject_invalid(self):
        for change in (dict(site_id="Training-Site"), dict(grade="G3"),
                       dict(effective_date="2026-03-01"), dict(faco_available="2025-12-01"),
                       dict(faco_available="2026-02-02"), dict(epoch_available="2026-02-02"),
                       dict(reference_available="2026-02-01"), dict(reference_origins=[" SENSOR-A "]),
                       dict(reference_origins=["training-data"]), dict(interval90=[120, 100]),
                       dict(scope_matched=False), dict(independence_reviewed=False),
                       dict(reference=float("nan")), dict(faco=-1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                evaluate(dict(self.data, cases=[dict(self.row, **change)]))

    def test_cross_site_leakage(self):
        self.data["cases"].append(dict(self.row, site_id="c", epoch_origins=["audit-a"]))
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_duplicate_site(self):
        self.data["cases"].append(dict(self.row, grade="G2"))
        with self.assertRaises(ValueError):
            evaluate(self.data)
