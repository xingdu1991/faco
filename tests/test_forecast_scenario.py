import pandas as pd
import pytest
from forecast_scenario import adjust_sites, aggregate_sites


@pytest.fixture
def sites():
    return pd.DataFrame([
        (a, c, d, v)
        for a, c, values in [("a", "US", [100, 200, 300]), ("b", "DE", [100, 100, 100])]
        for d, v in zip(pd.date_range("2027-01-01", periods=3, freq="MS"), values)
    ], columns=["asset_id", "country", "date", "h100e"])


@pytest.mark.parametrize("realization,delay,expected", [(1,0,400),(0,0,200),(.5,0,300),(1,1,300),(1,24,200)])
def test_scenario(sites, realization, delay, expected):
    adjusted = adjust_sites(sites, realization, delay)
    total, country, concentration = aggregate_sites(adjusted)
    assert total.h100e.iloc[-1] == pytest.approx(expected)
    assert country.groupby("date").h100e.sum().tolist() == pytest.approx(total.h100e.tolist())
    assert concentration.hhi.iloc[-1] == pytest.approx(10000*((expected-100)**2+100**2)/expected**2)
    assert adjusted.groupby("asset_id").h100e.first().tolist() == [100,100]


def test_zero_capacity_hhi(sites):
    sites["h100e"] = 0
    _, _, concentration = aggregate_sites(adjust_sites(sites))
    assert concentration.hhi.isna().all()


def test_incomplete_cohort(sites):
    with pytest.raises(ValueError):
        adjust_sites(sites.iloc[:-1])
