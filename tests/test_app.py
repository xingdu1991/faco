from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("page", [
    "Global Overview", "Frontier Lab Intelligence", "Infrastructure Growth",
    "Compute Forecast", "Training Compute", "Asset Resolution", "About & Methodology",
])
def test_page_smoke(page):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception
    assert not app.error


def test_default_evidence_scenario():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.sidebar.radio[0].set_value("Frontier Lab Intelligence").run()
    assert not app.exception
    scenario = next(w for w in app.sidebar.selectbox if w.label == "Evidence Scenario")
    assert scenario.value == "Moderate"
    assert set(scenario.options) == {"Strict", "Moderate", "Inclusive"}


def test_no_public_cache_reset():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    assert all(w.label != "Reload local data" for w in app.sidebar.button)


def test_growth_distinguishes_same_name_assets(tmp_path):
    import pandas as pd

    data = tmp_path / "data"
    data.mkdir()
    (tmp_path / "app.py").write_text((ROOT / "app.py").read_text())
    (tmp_path / "data_validation.py").write_text((ROOT / "data_validation.py").read_text())
    pd.DataFrame([
        {"asset_id": "a", "name": "Shared Name", "country": "USA", "current_h100e": 100},
        {"asset_id": "b", "name": "Shared Name", "country": "Germany", "current_h100e": 50},
    ]).to_csv(data / "datacenter_assets.csv", index=False)
    pd.DataFrame([
        {"asset_id": key, "name": "Shared Name", "valid_time": date,
         "h100e": value, "temporal_status": status, "construction_status": "test"}
        for key, date, value, status in [
            ("a", "2024-01-01", 100, "historical_dated"),
            ("a", "2027-01-01", 200, "future_dated"),
            ("b", "2024-01-01", 50, "historical_dated"),
            ("b", "2027-01-01", 75, "future_dated"),
        ]
    ]).to_csv(data / "datacenter_history_classified.csv", index=False)
    app = AppTest.from_file(str(tmp_path / "app.py"), default_timeout=60)
    # The initial overview requires a relationship table and display columns.
    assets = pd.read_csv(data / "datacenter_assets.csv")
    for col in ["owner_raw", "users_raw", "sources"]:
        assets[col] = "test"
    assets.to_csv(data / "datacenter_assets.csv", index=False)
    pd.DataFrame([{"asset_id": "a"}]).to_csv(data / "datacenter_relationships.csv", index=False)
    app.run()
    app.sidebar.radio[0].set_value("Infrastructure Growth").run()
    assert not app.exception
    app.multiselect[0].set_value(["a"]).run()
    assert not app.exception
    assert set(app.dataframe[0].value.asset_id) == {"a"}
    assert set(app.dataframe[0].value.h100e) == {100, 200}
