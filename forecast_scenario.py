import pandas as pd
from data_validation import nonnegative_numeric


def adjust_sites(sites, realization=1.0, delay=0):
    if not 0 <= realization <= 1 or delay < 0:
        raise ValueError("Invalid scenario parameters")
    sites = sites.copy()
    sites["date"] = pd.to_datetime(sites.date, errors="raise")
    sites["h100e"] = nonnegative_numeric(sites.h100e)
    if sites.empty or sites[["asset_id", "country", "date", "h100e"]].isna().any().any():
        raise ValueError("Scenario requires complete site capacity records")
    dates = pd.DatetimeIndex(sorted(sites.date.unique()))
    results = []
    for _, group in sites.groupby("asset_id"):
        group = group.sort_values("date").copy()
        if not pd.DatetimeIndex(group.date).equals(dates) or group.country.nunique() != 1:
            raise ValueError("Scenario requires a fixed cohort and stable jurisdiction")
        baseline = group.h100e.iloc[0]
        shifted = group[["date", "h100e"]].rename(columns={"h100e": "delayed"})
        shifted["date"] += pd.DateOffset(months=delay)
        group = pd.merge_asof(group, shifted, on="date", direction="backward")
        group["h100e"] = baseline + realization * (group.delayed.fillna(baseline) - baseline)
        results.append(group.drop(columns="delayed"))
    return pd.concat(results, ignore_index=True)


def aggregate_sites(sites):
    country = sites.groupby(["date", "country"], as_index=False).agg(
        h100e=("h100e", "sum"), sites=("asset_id", "nunique"))
    total = country.groupby("date", as_index=False).agg(h100e=("h100e", "sum"), sites=("sites", "sum"))
    denominator = country.groupby("date").h100e.transform("sum")
    country["share"] = country.h100e / denominator.where(denominator > 0)
    hhi = country.assign(square=country.share ** 2).groupby("date").square.sum(min_count=1).mul(10000)
    concentration = hhi.reset_index(name="hhi")
    concentration["effective_jurisdictions"] = 10000 / concentration.hhi
    return total, country, concentration
