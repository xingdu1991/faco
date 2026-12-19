import hashlib
import unittest

from provenance.prospective_cohort import intake

HEADER = b"asset_id,asset_type,snapshot_id,current_h100e,current_power_mw\n"
STAMP = "20261214T185714973009Z"


def row(site="a", capacity="15", power="7", stamp=STAMP, kind="data_center"):
    return f"{site},{kind},{stamp},{capacity},{power}\n".encode()


class CohortTest(unittest.TestCase):
    def test_complete_universe_and_availability_counts(self):
        raw = HEADER + row("b", "", "0") + row("a") + row("c", "0", "")
        report = intake(raw)
        self.assertEqual(report["input_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(report["universe_count"], 3)
        self.assertEqual(report["availability"]["epoch_capacity_state"],
                         {"positive": 1, "zero": 1, "missing": 1})
        self.assertEqual(report["availability"]["epoch_power_state"],
                         {"positive": 1, "zero": 1, "missing": 1})
        self.assertEqual(report["availability"]["both_positive"], 1)
        self.assertEqual(report["qualified_count"], 0)
        self.assertEqual(report["scored_count"], 0)
        self.assertEqual(report["status"], "intake_only_not_frozen")
        self.assertEqual([r["asset_id"] for r in report["cases"]], ["a", "b", "c"])
        self.assertEqual(set(report["cases"][0]),
                         {"asset_id", "epoch_capacity_state", "epoch_power_state", "status"})
        self.assertTrue(all(r["status"] == "unqualified" for r in report["cases"]))

    def test_missing_and_zero_not_positive(self):
        self.assertEqual(intake(HEADER + row(capacity="0", power=""))["availability"]
                         ["both_positive"], 0)

    def test_invalid_numbers(self):
        for value in ("nan", "Infinity", "-1", "unknown"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                intake(HEADER + row(capacity=value))

    def test_invalid_identity(self):
        for raw in (row("a") + row("A"), row(""), row(" a")):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                intake(HEADER + raw)

    def test_mixed_snapshot(self):
        with self.assertRaises(ValueError):
            intake(HEADER + row("a") + row("b", stamp="20261215T185714973009Z"))

    def test_invalid_snapshot(self):
        for stamp in ("old", "20260230T185714973009Z", "20261214T185714Z"):
            with self.subTest(stamp=stamp), self.assertRaises(ValueError):
                intake(HEADER + row(stamp=stamp))

    def test_unexpected_asset_type(self):
        with self.assertRaises(ValueError):
            intake(HEADER + row(kind="cluster"))

    def test_empty_and_malformed(self):
        for raw in (HEADER, HEADER + b"a,data_center\n",
                    HEADER + row()[:-1] + b",extra\n",
                    b"asset_id,asset_id\na,a\n"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                intake(raw)


if __name__ == "__main__":
    unittest.main()
