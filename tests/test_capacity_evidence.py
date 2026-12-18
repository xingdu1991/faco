import unittest
from capacity_evidence import index_reviews, SUPPORTED, CONFLICT

A = [dict(asset_id="a", name="Park", snapshot_id="20261214T00", current_h100e=20)]
T = dict(name="Park", scope="site", metric="capacity", unit="H100e", period="20261214",
         basis="current", origin="Epoch AI", reference="survey", value=20)
E = dict(T, origin="operator", reference="report", independent=True)


def check(*rows, snapshot="20261214T00"):
    return index_reviews(A, [dict(snapshot_id=snapshot, target=T, evidence=rows)])["a"][0]


class PanelTests(unittest.TestCase):
    def test_agreement(self):
        self.assertEqual(check(E), SUPPORTED)
        self.assertEqual(check(E, dict(E, value=21)), CONFLICT)
        self.assertEqual(check(dict(E, scope="state")), "Insufficient evidence")

    def test_stale(self):
        with self.assertRaises(ValueError):
            check(E, snapshot="20261214T01")

    def test_empty(self):
        self.assertEqual(index_reviews(A, []), {})

def test_demo_chart():
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()
    app.sidebar.radio[0].set_value("Evidence Explorer").run()
    next(c for c in app.checkbox if c.label == "Show four hypothetical estimates").check().run()
    assert not app.exception
    assert app.get("plotly_chart")
