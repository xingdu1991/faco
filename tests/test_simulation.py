import json
import random
import unittest
from pathlib import Path

from provenance.simulation import capacity, simulate


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads((Path(__file__).resolve().parents[1] /
                               "provenance/synthetic_power.json").read_bytes())

    def test_power_units(self):
        self.assertEqual(capacity(1, 0.5, 500, 2), 2000)

    def test_repeatable_and_isolated(self):
        state = random.getstate()
        a = simulate(self.cfg, seed=42, draws=500)
        self.assertEqual(a, simulate(self.cfg, seed=42, draws=500))
        self.assertEqual(state, random.getstate())
        self.assertIsNone(a["combined_estimate"])
        self.assertIsNone(a["uncertainty_interval"])
        q = list(a["scenario_h100e"].values())
        self.assertTrue(504000 <= q[0] < q[1] < q[2] <= 900e6 * .85 / 650 * 1.1)

    def test_joint_preserves_pairing(self):
        rows = [dict(it_mw=x, gpu_share=.5, watts_per_gpu=500*x, h100e_per_gpu=1)
                for x in (1, 2)]
        result = simulate(dict(self.cfg, mode="joint_empirical", inputs=rows), seed=1, draws=500)
        self.assertEqual(set(result["scenario_h100e"].values()), {1000})

    def test_fixed(self):
        fixed = {k: [v[1]] * 3 for k, v in self.cfg["inputs"].items()}
        q = simulate(dict(self.cfg, inputs=fixed), seed=0, draws=10)["scenario_h100e"]
        self.assertEqual(len(set(q.values())), 1)

    def test_reject_invalid(self):
        for triple in ([0, .2, .4], [.8, .7, .9], [.8, .9, 1.1], [.5, .7, float("nan")]):
            self.cfg["inputs"]["gpu_share"] = triple
            with self.assertRaises(ValueError):
                simulate(self.cfg, seed=1, draws=1)

    def test_no_default_dependence(self):
        with self.assertRaises(ValueError):
            simulate(dict(self.cfg, mode="auto"), seed=1)
