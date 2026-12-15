from pathlib import Path
DATA = Path(__file__).resolve().parent / "data"

import streamlit as st
import pandas as pd
from data_validation import nonnegative_numeric
import plotly.express as px


def render_forecast():

    st.title("Compute Expansion Forecast")

    st.caption(
        "Fixed-cohort capacity scenario based on "
        "source projections. Not a global census."
    )

    total = pd.read_csv(
        DATA / "global_compute_forecast.csv",
        parse_dates=["date"]
    )

    country = pd.read_csv(
        DATA / "country_compute_forecast.csv",
        parse_dates=["date"]
    )

    sites = pd.read_csv(
        DATA / "datacenter_forecast.csv",
        parse_dates=["date"]
    )

    try:
        for frame, label in [(total, "global"), (country, "country"), (sites, "site")]:
            frame["h100e"] = nonnegative_numeric(frame["h100e"], field=f"{label} forecast h100e")
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    total = total.sort_values("date")

    baseline = total.iloc[0]
    latest = total.iloc[-1]

    a, b, c, d = st.columns(4)

    a.metric(
        "Baseline H100e",
        f"{baseline.h100e / 1e6:.2f}M"
    )

    b.metric(
        "2030 Scenario",
        f"{latest.h100e / 1e6:.2f}M"
    )

    c.metric(
        "Growth Multiple",
        f"{latest.h100e / baseline.h100e:.2f}x"
    )

    d.metric(
        "Tracked Sites",
        int(latest.sites)
    )

    # Scenario controls

    st.subheader("Scenario Controls")

    left, right = st.columns(2)

    realization = left.slider(
        "Net expansion realization (%)",
        min_value=0,
        max_value=100,
        value=100,
        step=5
    ) / 100

    delay = right.slider(
        "Uniform projection delay (months)",
        min_value=0,
        max_value=24,
        value=0,
        step=3
    )

    scenario = total[["date", "h100e"]].copy()

    shifted = scenario.rename(
        columns={"h100e": "delayed_capacity"}
    )

    shifted["date"] = (
        shifted["date"]
        + pd.DateOffset(months=delay)
    )

    scenario = pd.merge_asof(
        scenario.sort_values("date"),
        shifted.sort_values("date"),
        on="date",
        direction="backward"
    )

    scenario["delayed_capacity"] = (
        scenario.delayed_capacity.fillna(
            baseline.h100e
        )
    )

    scenario["adjusted_h100e"] = (
        baseline.h100e
        + realization * (
            scenario.delayed_capacity
            - baseline.h100e
        )
    )

    st.metric(
        "Adjusted End-of-Horizon Capacity",
        f"{scenario.iloc[-1].adjusted_h100e / 1e6:.2f}M"
    )

    fig = px.line(
        scenario,
        x="date",
        y=["h100e", "adjusted_h100e"],
        labels={
            "value": "H100 equivalents",
            "variable": "Scenario"
        },
        title="Source Forecast vs Adjusted Scenario"
    )

    fig.data[0].name = "Source forecast"
    fig.data[1].name = "Adjusted scenario"

    fig.update_traces(line_shape="hv")

    st.plotly_chart(fig, use_container_width=True)

    st.info(
        "Scenario controls apply only to the "
        "aggregate capacity curve. Country and "
        "project charts below retain the original "
        "source forecast."
    )

    # Geographic distribution

    st.subheader("Geographic Distribution")

    dates = sorted(country.date.unique())

    selected_date = st.select_slider(
        "Forecast Date",
        options=dates,
        value=dates[-1],
        format_func=lambda x: (
            pd.Timestamp(x).strftime("%Y-%m-%d")
        )
    )

    view = country[
        country.date == selected_date
    ].copy()

    view["share"] = (
        view.h100e / view.h100e.sum()
    )

    fig = px.choropleth(
        view,
        locations="country",
        locationmode="country names",
        color="h100e",
        hover_name="country",
        hover_data=["sites", "share"],
        color_continuous_scale="Blues",
        title="Capacity by Jurisdiction"
    )

    st.plotly_chart(fig, use_container_width=True)

    fig = px.bar(
        view.sort_values("h100e"),
        x="h100e",
        y="country",
        orientation="h",
        title="Jurisdiction Capacity Ranking"
    )

    st.plotly_chart(fig, use_container_width=True)

    # Jurisdiction concentration

    st.subheader("Jurisdiction Concentration")

    country["share"] = (
        country.h100e
        / country.groupby("date").h100e.transform("sum")
    )

    country["share_squared"] = country.share ** 2

    concentration = (
        country.groupby("date")["share_squared"]
        .sum()
        .reset_index(name="hhi")
    )

    concentration["hhi"] *= 10000

    concentration["effective_jurisdictions"] = (
        10000 / concentration.hhi
    )

    a, b = st.columns(2)

    a.metric(
        "Baseline HHI",
        f"{concentration.iloc[0].hhi:,.0f}"
    )

    b.metric(
        "2030 Scenario HHI",
        f"{concentration.iloc[-1].hhi:,.0f}"
    )

    fig = px.line(
        concentration,
        x="date",
        y="hhi",
        title="Jurisdiction HHI"
    )

    fig.update_yaxes(range=[0, 10000])

    st.plotly_chart(fig, use_container_width=True)

    # Project contributions

    st.subheader("Project Contributions")

    start = sites[
        sites.date == sites.date.min()
    ][["asset_id", "h100e"]].rename(
        columns={"h100e": "baseline_h100e"}
    )

    end = sites[
        sites.date == selected_date
    ][[
        "asset_id", "name", "country", "h100e"
    ]].rename(
        columns={"h100e": "forecast_h100e"}
    )

    growth = end.merge(
        start,
        on="asset_id",
        validate="one_to_one"
    )

    growth["net_growth_h100e"] = (
        growth.forecast_h100e
        - growth.baseline_h100e
    )

    top = (
        growth[growth.net_growth_h100e > 0]
        .nlargest(15, "net_growth_h100e")
        .sort_values("net_growth_h100e")
    )

    fig = px.bar(
        top,
        x="net_growth_h100e",
        y="name",
        color="country",
        orientation="h",
        title="Top 15 Capacity Growth Contributors",
        height=600
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        growth.sort_values(
            "net_growth_h100e",
            ascending=False
        ),
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download Project Contributions",
        growth.to_csv(index=False),
        file_name="project_contributions.csv",
        mime="text/csv"
    )

    st.warning(
        "Forecasts are source estimates. "
        "No new untracked projects, retirement "
        "model, probability distribution, or "
        "independent verification is included."
    )


if __name__ == "__main__":

    st.set_page_config(
        page_title="FACO | Compute Forecast",
        layout="wide"
    )

    render_forecast()

