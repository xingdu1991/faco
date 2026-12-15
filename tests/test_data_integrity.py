from pathlib import Path

import pandas as pd
import numpy as np
import pytest

DATA = Path(__file__).resolve().parents[1] / "data"
SCHEMAS = {
    "datacenter_assets.csv": {"asset_id", "name", "country", "current_h100e", "snapshot_id"},
    "datacenter_relationships.csv": {"asset_id", "organization", "role", "source_confidence"},
    "datacenter_history_classified.csv": {"asset_id", "valid_time", "h100e", "temporal_status", "as_of_date"},
    "datacenter_lifecycle.csv": {"asset_id", "capacity_status"},
    "datacenter_forecast.csv": {"asset_id", "date", "country", "h100e"},
    "country_compute_forecast.csv": {"country", "date", "h100e"},
    "global_compute_forecast.csv": {"date", "h100e"},
    "lab_infrastructure_details.csv": {"asset_id", "organization", "role", "source_confidence", "current_h100e"},
    "lab_infrastructure_summary.csv": {"lab", "scenario", "role", "associated_h100e"},
    "observations.csv": {"date", "metric", "value", "unit", "asset_id"},
    "asset_match_candidates_v2.csv": {"site_id", "review_status"},
}


@pytest.fixture(scope="module")
def tables():
    return {name: pd.read_csv(DATA / name) for name in SCHEMAS}


@pytest.mark.parametrize("name", SCHEMAS)
def test_schema(tables, name):
    assert not tables[name].empty
    assert SCHEMAS[name] <= set(tables[name].columns)


def test_asset_identity(tables):
    ids = tables["datacenter_assets.csv"].asset_id
    assert ids.notna().all()
    assert ids.is_unique
    assert ids.str.strip().ne("").all()


@pytest.mark.parametrize("name,key", [
    ("datacenter_relationships.csv", "asset_id"),
    ("datacenter_history_classified.csv", "asset_id"),
    ("datacenter_lifecycle.csv", "asset_id"),
    ("datacenter_forecast.csv", "asset_id"),
    ("lab_infrastructure_details.csv", "asset_id"),
    ("asset_match_candidates_v2.csv", "site_id"),
])
def test_asset_references(tables, name, key):
    ids = tables[name][key]
    assert ids.notna().all()
    assert set(ids) <= set(tables["datacenter_assets.csv"].asset_id)


@pytest.mark.parametrize("name,keys", [
    ("datacenter_history_classified.csv", ["asset_id", "valid_time"]),
    ("datacenter_forecast.csv", ["asset_id", "date"]),
    ("country_compute_forecast.csv", ["country", "date"]),
    ("global_compute_forecast.csv", ["date"]),
    ("lab_infrastructure_summary.csv", ["lab", "scenario", "role"]),
])
def test_unique_observations(tables, name, keys):
    assert not tables[name].duplicated(keys).any()


@pytest.mark.parametrize("name,column", [
    ("datacenter_assets.csv", "current_h100e"),
    ("datacenter_history_classified.csv", "h100e"),
    ("datacenter_forecast.csv", "h100e"),
    ("country_compute_forecast.csv", "h100e"),
    ("global_compute_forecast.csv", "h100e"),
    ("lab_infrastructure_summary.csv", "associated_h100e"),
])
def test_reported_capacity(tables, name, column):
    raw = tables[name][column].dropna()
    values = pd.to_numeric(raw, errors="raise")
    assert np.isfinite(values).all()
    assert (values >= 0).all()


def test_relationship_categories(tables):
    df = tables["datacenter_relationships.csv"]
    assert df.role.isin(["owner", "user"]).all()
    assert df.source_confidence.isin(["confident", "likely", "speculative", "unknown"]).all()


def test_temporal_classification(tables):
    df = tables["datacenter_history_classified.csv"]
    dates = pd.to_datetime(df.valid_time, errors="raise")
    cutoff = pd.to_datetime(df.as_of_date, errors="raise")
    historical = df.temporal_status.eq("historical_dated")
    future = df.temporal_status.eq("future_dated")
    assert (dates[historical] <= cutoff[historical]).all()
    assert (dates[future] > cutoff[future]).all()


def test_forecast_aggregation(tables):
    global_totals = tables["global_compute_forecast.csv"].set_index("date").h100e.sort_index()
    for name in ["datacenter_forecast.csv", "country_compute_forecast.csv"]:
        totals = tables[name].groupby("date").h100e.sum(min_count=1).sort_index()
        pd.testing.assert_series_equal(totals, global_totals, check_names=False, check_dtype=False, rtol=1e-8, atol=1e-5)
