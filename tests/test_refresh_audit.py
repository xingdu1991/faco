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
