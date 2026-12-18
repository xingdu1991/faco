"""Optional, publication-cleared capacity reviews for the dashboard."""
import json
from decimal import Decimal
from pathlib import Path

from provenance.corroboration import assess

UNASSESSED = "Not assessed"
SUPPORTED = "Independent agreement"
CONFLICT = "Estimates differ"


def index_reviews(assets, reviews):
    catalog = {row["asset_id"]: row for row in assets}
    result = {}
    for item in reviews:
        target = item["target"]
        report = assess(target, item["evidence"], assets, item.get("aliases", ()))
        key = report["asset_id"]
        asset = catalog[key]
        if (key in result or str(asset["snapshot_id"]) != item["snapshot_id"]
                or target["metric"] != "capacity" or target["unit"] != "H100e"
                or target["basis"] != "current" or target["origin"] != "Epoch AI"
                or target["period"] != item["snapshot_id"][:8]
                or Decimal(str(target["value"])) != Decimal(str(asset["current_h100e"]))):
            raise ValueError("Review does not match snapshot")
        statuses = {v["status"] for v in report["origins"].values()}
        label = (CONFLICT if statuses - {"agrees"} else
                 SUPPORTED if statuses else "Insufficient evidence")
        result[key] = (label, report, item)
    return result


def load_reviews(assets):
    import streamlit as st
    path = Path(__file__).parent / "data" / "approved_capacity_reviews.json"
    if not path.exists():
        return {}
    try:
        items = json.loads(path.read_bytes(), parse_float=str)
        if not isinstance(items, list):
            raise ValueError
        return index_reviews(assets.to_dict("records"), items)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, AttributeError):
        st.warning("Capacity review file failed validation. Reviews hidden.")
        return {}


def coverage(assets, reviews):
    import streamlit as st
    labels = assets.asset_id.map({k: v[0] for k, v in reviews.items()}).fillna(UNASSESSED)
    total = assets.current_h100e.sum(min_count=1)
    supported = assets.loc[labels == SUPPORTED, "current_h100e"].sum()
    value = f"{supported / total:.1%}" if reviews and total > 0 else "Not assessed"
    a, b, c = st.columns(3)
    a.metric("Evidence coverage", value)
    b.metric("Sites reviewed", f"{len(reviews)} / {len(assets)}")
    c.metric("Sites with differences", int((labels == CONFLICT).sum()) if reviews else "—")
    st.caption("Share of known H100e with independent exact agreement and no disagreement. "
               "See Evidence Explorer for individual sites.")
    return labels


def plot_points(rows):
    import plotly.express as px
    import streamlit as st
    chart = px.scatter(x=[float(row[1]) for row in rows], y=[row[0] for row in rows],
                       labels={"x": "Reported capacity (H100e)", "y": ""})
    chart.update_traces(marker_size=12)
    st.plotly_chart(chart, use_container_width=True)


def site_panel(asset, reviews):
    import streamlit as st
    import pandas as pd
    value = asset.current_h100e
    label, report, item = reviews.get(asset.asset_id, (UNASSESSED, None, None))
    a, b = st.columns(2)
    a.metric("Epoch AI reference · H100e", "Unknown" if pd.isna(value) else f"{value:,.0f}")
    b.metric("Capacity evidence", label)
    if item:
        if label == CONFLICT:
            st.warning("Comparable estimates differ. Check rounding and methods before interpreting the gap.")
        rows = [("Epoch AI", value)]
        for origin, group in report["origins"].items():
            if group["status"] != "inconsistent_origin":
                rows.append((origin, group["value"]))
        if len(rows) > 1:
            plot_points(rows)
        st.caption("One point per consistent origin. No pooled estimate or uncertainty interval.")
        with st.expander("Sources, quality and exclusions"):
            st.json({"review": item, "comparison": report})
    else:
        st.caption("No approved capacity review for this snapshot.")
    with st.expander("Illustrative example · synthetic data only"):
        if st.checkbox("Show four hypothetical estimates"):
            st.caption("Synthetic example, unrelated to the selected asset and excluded from coverage.")
            plot_points([("Company", 1000000), ("Survey", 962000),
                         ("Power model", 780000), ("Imagery", 750000)])
