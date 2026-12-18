import unittest
from provenance.sci02_lineage import qualify
from provenance.sci01 import evaluate
import json
from pathlib import Path

class LineageTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((Path(__file__).resolve().parents[1] / "provenance/sci01_synthetic.json").read_text())
        self.graph = []
        keys = set(self.data["development_origins"])
        for row in self.data["cases"]:
            for field in ("faco_origins", "epoch_origins", "reference_origins"):
                keys.update(row.get(field, []))
        self.graph = [{"id": k, "parents": [], "origin": k, "reviewed": True} for k in keys]

    def test_equivalence(self):
        self.assertEqual(qualify(self.data, self.graph), evaluate(self.data))

    def test_shared_ancestor(self):
        row = next(r for r in self.data["cases"] if r["grade"] == "G1")
        self.graph.append({"id": "derived", "parents": [row["faco_origins"][0]], "reviewed": True})
        row["reference_origins"] = ["derived"]
        with self.assertRaisesRegex(ValueError, "Shared origin"):
            qualify(self.data, self.graph)

    def test_cycle(self):
        self.graph.append({"id": "cycle", "parents": ["cycle"], "reviewed": True})
        with self.assertRaisesRegex(ValueError, "cycle"):
            qualify(self.data, self.graph)

    def test_missing(self):
        self.graph.append({"id": "derived", "parents": ["missing"], "reviewed": True})
        with self.assertRaisesRegex(ValueError, "Unknown"):
            qualify(self.data, self.graph)

    def test_unreviewed(self):
        self.graph[0]["reviewed"] = False
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            qualify(self.data, self.graph)
