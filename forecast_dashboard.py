from pathlib import Path
DATA = Path(__file__).resolve().parent / "data"

import streamlit as st
import pandas as pd
from forecast_scenario import adjust_sites, aggregate_sites
import plotly.express as px


def render_forecast():

    st.title("Compute Expansion Forecast")

    st.caption(
        "Fixed-cohort capacity scenario based on "
        "source projections. Not a global census."
    )

    sites = pd.read_csv(DATA / "datacenter_forecast.csv", parse_dates=["date"])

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

    try:
        source_sites = adjust_sites(sites)
        sites = adjust_sites(sites, realization, delay)
        source, _, _ = aggregate_sites(source_sites)
        total, country, concentration = aggregate_sites(sites)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    scenario = source[["date", "h100e"]].merge(
        total[["date", "h100e"]].rename(columns={"h100e": "adjusted_h100e"}),
        on="date", validate="one_to_one")
    baseline, latest = total.iloc[0], total.iloc[-1]
    a, b, c, d = st.columns(4)
    a.metric("Baseline H100e", f"{baseline.h100e / 1e6:.2f}M")
    b.metric("End-of-Horizon Scenario", f"{latest.h100e / 1e6:.2f}M")
    c.metric("Growth Multiple", f"{latest.h100e / baseline.h100e:.2f}x" if baseline.h100e else "N/A")
    d.metric("Tracked Sites", int(latest.sites))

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

    st.info("All scenario outputs use the same adjusted site-level capacity. "
            "Delays shift the source capacity curve; realization scales net change from baseline.")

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

    a, b = st.columns(2)

    a.metric(
        "Baseline HHI",
        f"{concentration.iloc[0].hhi:,.0f}" if pd.notna(concentration.iloc[0].hhi) else "N/A"
    )

    b.metric(
        "End-of-Horizon Scenario HHI",
        f"{concentration.iloc[-1].hhi:,.0f}" if pd.notna(concentration.iloc[-1].hhi) else "N/A"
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

    growth["realization"] = realization
    growth["delay_months"] = delay
    growth["forecast_date"] = selected_date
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

