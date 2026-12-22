import tempfile
import unittest
from pathlib import Path

from provenance.refresh_audit import compare_csv, compare_centers_to_derived, classify_revision


class RefreshAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def pair(self, before, after):
        a, b = self.root / "before.csv", self.root / "after.csv"
        a.write_bytes(before.encode())
        b.write_bytes(after.encode())
        return a, b

    def test_identity_and_serialization(self):
        a, b = self.pair("id,value\na,1\nb,2\n", "id,value\na,1\nb,2\n")
        self.assertEqual(compare_csv(a, b, keys=["id"])["status"], "identical_bytes")
        b.write_bytes(b"value,id\r\n2,b\r\n1,a\r\n")
        result = compare_csv(a, b, keys=["id"])
        self.assertEqual(result["status"], "serialization_only")
        self.assertNotEqual(result["before"]["sha256"], result["after"]["sha256"])

    def test_record_and_schema_changes(self):
        a, b = self.pair("id,value\na,1\nb,2\n", "id,value\na,4\nc,3\n")
        result = compare_csv(a, b, keys=["id"])
        self.assertEqual(result["counts"], {"added": 1, "removed": 1, "revised": 1})
        self.assertEqual(result["event_classification"], "unclassified")
        b.write_text("id,value,new\na,1,x\nb,2,y\n")
        self.assertTrue(compare_csv(a, b, keys=["id"])["schema_changed"])

    def test_invalid_files_fail_closed(self):
        a, b = self.pair("id,value\na,1\n", "id,value\na,1\na,2\n")
        for invalid in ("id,value\na,1\na,2\n", "id,value\n,1\n",
                        "id,id\na,1\n", "id,value\na\n", "id,value\n"):
            b.write_text(invalid)
            with self.assertRaises(ValueError):
                compare_csv(a, b, keys=["id"])
        with self.assertRaises(ValueError):
            compare_csv(a, a, keys=["nonexistent"])

    def test_derived_projection(self):
        a, b = self.pair("name,current_h100e,current_power_mw\nA,10,2\nB,20,\n",
                         "Name,Current H100 equivalents,Current power (MW)\nA,15,2.0000001\nB,20,3\n")
        result = compare_centers_to_derived(a, b)
        self.assertEqual(result["matched_names"], 2)
        self.assertEqual(result["fields"]["current_h100e"]["changed_known"], 1)
        self.assertEqual(result["fields"]["current_power_mw"], {"changed_known": 0, "missing_transition": 1})
        self.assertEqual(result["comparison_kind"], "derived_to_upstream_projection")

    def test_classification_is_evidence_driven(self):
        self.assertEqual(classify_revision(evidence_kind="source_revision"), "source_revision")
        self.assertEqual(classify_revision(evidence_kind="source_revision", is_forecast=True), "forecast_revision")
        self.assertEqual(classify_revision(evidence_kind="source_buildout"), "source_reported_buildout")
        self.assertEqual(classify_revision(evidence_kind="download_date_only"), "unclassified")
        self.assertEqual(classify_revision(evidence_kind="source_newly_added"), "new_observation")
        self.assertEqual(classify_revision(evidence_kind="independent_physical_evidence"), "physical_change")
        with self.assertRaises(KeyError):
            classify_revision(evidence_kind="guessed")

    def test_timeline_projection_and_unmatched_dates(self):
        from provenance.refresh_audit import compare_timelines_to_derived
        a, b = self.pair(
            "name,valid_time,h100e,it_power_mw,power_mw,buildings_operational,construction_status\n"
            "A,2026-01-01,10,2,3,1,planned\n"
            "B,2026-02-01,20,,4,2,building\n",
            "Data center,Date,H100 equivalents,IT power (MW),Power (MW),Buildings operational,Construction status\n"
            "A,2026-01-01,15,2,3.0000001,2,online\n"
            "B,2026-02-01,20,3,4,2,building\n"
            "A,2026-03-01,16,2,3,2,online\n")
        result = compare_timelines_to_derived(a, b)
        self.assertEqual(result["matched_site_dates"], 2)
        self.assertEqual(result["candidate_only"], 1)
        self.assertEqual(result["fields"]["h100e"]["changed_known"], 1)
        self.assertEqual(result["fields"]["it_power_mw"]["missing_transition"], 1)
        self.assertEqual(result["fields"]["power_mw"]["changed_known"], 0)
        self.assertEqual(result["construction_status_exact_changes"], 1)
        with b.open("a") as f:
            f.write("A,2026-01-01,15,2,3,2,online\n")
        with self.assertRaises(ValueError):
            compare_timelines_to_derived(a, b)

    def test_models_projection_is_not_ingestion(self):
        import csv
        import json
        from provenance.refresh_audit import compare_models_to_derived
        a, b = self.root / "observations.csv", self.root / "models.csv"
        with a.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["date", "lab", "metric", "value", "unit", "notes"])
            for model in ("A", "B", "C"):
                writer.writerow(["2026-01-01", "Lab", "training_compute", "1e24",
                                 "FLOP", json.dumps({"model": model, "Training compute notes": "old"})])
        rows = [
            ["A", "Lab", "2026-01-01", "1.0000000001e24", "old"],
            ["B", "Lab", "2026-01-01", "2e24", "new"],
            ["C", "Lab", "2026-01-01", "", "old"],
            ["New", "Lab", "2026-02-01", "3e24", "new"],
            ["Unknown", "Lab", "2026-02-02", "", ""],
            ["No date", "Lab", "", "", ""],
            ["Ambiguous", "Lab", "2026-02-03", "3e24", ""],
            ["Ambiguous", "Lab", "2026-02-03", "4e24", ""],
        ]
        with b.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Model", "Organization", "Publication date",
                             "Training compute (FLOP)", "Training compute notes"])
            writer.writerows(rows)
        result = compare_models_to_derived(a, b)
        self.assertEqual(result["matched_exact_identities"], 3)
        self.assertEqual(result["training_compute_changed_known"], 1)
        self.assertEqual(result["missing_or_nonpositive_training_compute"], 1)
        self.assertEqual(result["training_compute_notes_exact_changes"], 1)
        self.assertEqual(result["candidate_incomplete_identity_rows"], 1)
        self.assertEqual(result["candidate_duplicate_identity_groups"], 1)
        self.assertEqual(result["candidate_unique_later_publications_with_positive_compute"], 1)
        self.assertEqual(result["event_classification"], "unclassified")
        # An ambiguity touching a served observation must fail closed.
        with b.open("a", newline="") as f:
            csv.writer(f).writerow(["A", "Lab", "2026-01-01", "1e24", "old"])
        with self.assertRaises(ValueError):
            compare_models_to_derived(a, b)
