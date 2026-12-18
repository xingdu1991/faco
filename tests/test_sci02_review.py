import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from provenance.sci02_review import review


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        data = json.loads((Path(__file__).resolve().parents[1] /
                           "provenance/sci01_synthetic.json").read_text())
        data["model_revision"] = "fictional-test-model"
        ids = set(data["development_origins"])
        for row in data["cases"]:
            for field in ("faco_origins", "epoch_origins", "reference_origins"):
                ids.update(row.get(field, []))
        graph = [{"id": i, "origin": i, "parents": [], "reviewed": True} for i in ids]
        self.row = data["cases"][0]
        self.row["archives"] = {
            m: self.archive(m, self.row[m + "_available"])
            for m in ("faco", "epoch", "reference")
        }
        plan = self.archive("plan", data["freeze"])
        plan["model_revision"] = data["model_revision"]
        self.bundle = {"schema_version": 1, "mode": "empirical", "data": data,
                       "lineage": graph, "frozen_plan": plan}

    def archive(self, name, available):
        raw = ("fictional " + name).encode()
        (self.root / name).write_bytes(raw)
        return {"path": name, "sha256": hashlib.sha256(raw).hexdigest(),
                "available_on": available, "reviewed": True,
                "availability_evidence": "fictional timestamp proof",
                "scope_value_review": "fictional review"}

    def test_valid_fictional_bundle(self):
        result = review(self.bundle, self.root)
        self.assertEqual(result["report"]["tiers"]["G1"]["n"], 1)
        self.assertEqual(len(result["archive_hashes_verified"]), 4)

    def test_tampered_archive(self):
        (self.root / "epoch").write_text("altered")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            review(self.bundle, self.root)

    def test_missing_archive(self):
        (self.root / "faco").unlink()
        with self.assertRaisesRegex(ValueError, "local file"):
            review(self.bundle, self.root)

    def test_unreviewed_archive(self):
        self.row["archives"]["reference"]["reviewed"] = False
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            review(self.bundle, self.root)

    def test_availability_mismatch(self):
        self.row["archives"]["epoch"]["available_on"] = "2026-02-02"
        with self.assertRaisesRegex(ValueError, "date mismatch"):
            review(self.bundle, self.root)

    def test_absolute_path(self):
        self.row["archives"]["epoch"]["path"] = str(self.root / "epoch")
        with self.assertRaisesRegex(ValueError, "local file"):
            review(self.bundle, self.root)

    def test_duplicate_archive_hash(self):
        self.row["archives"]["epoch"] = dict(self.row["archives"]["faco"],
                                              available_on=self.row["epoch_available"])
        with self.assertRaisesRegex(ValueError, "distinct archives"):
            review(self.bundle, self.root)

    def test_mandatory_lineage(self):
        self.bundle["lineage"] = []
        with self.assertRaisesRegex(ValueError, "Unknown lineage"):
            review(self.bundle, self.root)

    def test_shared_lineage(self):
        self.row["reference_origins"] = self.row["faco_origins"]
        with self.assertRaisesRegex(ValueError, "Shared origin"):
            review(self.bundle, self.root)

    def test_no_eligible_rows(self):
        self.bundle["data"]["cases"] = self.bundle["data"]["cases"][1:]
        with self.assertRaisesRegex(ValueError, "No eligible"):
            review(self.bundle, self.root)

    def test_synthetic_fixture_rejected(self):
        self.bundle["data"]["model_revision"] = "synthetic-example-only"
        with self.assertRaisesRegex(ValueError, "Synthetic fixture"):
            review(self.bundle, self.root)

    def test_plan_model_mismatch(self):
        self.bundle["frozen_plan"]["model_revision"] = "other"
        with self.assertRaisesRegex(ValueError, "revision mismatch"):
            review(self.bundle, self.root)
