import streamlit as st
import pandas as pd
from data_validation import nonnegative_numeric
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title='FACO | Frontier AI Compute Observatory', page_icon='🌐', layout='wide')
ROOT = Path(__file__).resolve().parent

@st.cache_data
def load_csv(path, mtime):
    return pd.read_csv(path)

def read(name):
    path = ROOT / "data" / name
    if not path.is_file():
        st.error(f'Missing required file: {name}')
        st.stop()
    return load_csv(str(path), path.stat().st_mtime_ns)

def capacity(value):
    return 'Unknown' if pd.isna(value) else f'{value:,.0f}'

def numeric(df, col):
    try:
        df[col] = nonnegative_numeric(df[col], field=col)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    return df

st.sidebar.title('🌐 FACO')
st.sidebar.caption('v0.8.0-rc.1 | Public Research Preview')
page = st.sidebar.radio('Navigation', ['Global Overview', 'Frontier Lab Intelligence', 'Infrastructure Growth', 'Knowledge Graph', 'Compute Forecast', 'Training Compute', 'Asset Resolution', 'Evidence Explorer', 'About & Methodology'])
SCENARIOS = {'Strict':['confident'], 'Moderate':['confident','likely'], 'Inclusive':['confident','likely','speculative','unknown']}
KEYS = {'Strict':'confident_only','Moderate':'confident_and_likely','Inclusive':'all_reported'}
scenario = st.sidebar.selectbox('Evidence Scenario', list(SCENARIOS), index=1) if page == 'Frontier Lab Intelligence' else 'Moderate'

if page == 'Global Overview':
    st.title('Global Infrastructure Overview')
    assets = numeric(read('datacenter_assets.csv'), 'current_h100e')
    relations = read('datacenter_relationships.csv')
    a,b,c,d = st.columns(4)
    a.metric('Tracked Sites', len(assets))
    b.metric('Reported H100e', capacity(assets.current_h100e.sum(min_count=1)))
    c.metric('Countries', assets.country.nunique())
    d.metric('Reported Relationships', len(relations))
    st.caption('Source snapshot; not a global census or independently verified operational inventory.')
    from capacity_evidence import coverage, load_reviews
    assets = assets.assign(capacity_evidence=coverage(assets, load_reviews(assets)))
    country = assets.groupby('country', dropna=False).current_h100e.sum(min_count=1).reset_index()
    st.plotly_chart(px.choropleth(country, locations='country', locationmode='country names', color='current_h100e', hover_name='country', color_continuous_scale='Blues'), use_container_width=True)
    st.plotly_chart(px.bar(country.sort_values('current_h100e'), x='current_h100e', y='country', orientation='h'), use_container_width=True)
    st.subheader('Data Center Registry')
    st.dataframe(assets[['name','country','owner_raw','users_raw','current_h100e','capacity_evidence','sources']], hide_index=True, use_container_width=True)

elif page == 'Frontier Lab Intelligence':
    st.title('Frontier Lab Intelligence')
    summary = numeric(read('lab_infrastructure_summary.csv'), 'associated_h100e')
    details = numeric(read('lab_infrastructure_details.csv'), 'current_h100e')
    role = st.radio('Relationship Role', ['user','owner'], horizontal=True)
    view = summary[(summary.scenario == KEYS[scenario]) & (summary.role == role)]
    st.warning('Associated site capacity is not allocated compute. Do not sum across laboratories.')
    ranked = view.dropna(subset=['associated_h100e']).sort_values('associated_h100e')
    st.plotly_chart(px.bar(ranked, x='associated_h100e', y='lab', color='site_count', hover_data=['country_count'], orientation='h'), use_container_width=True)
    if view.empty:
        st.info('No matching records.')
        st.stop()
    lab = st.selectbox('Laboratory', sorted(view.lab.unique()))
    r = view[view.lab == lab].iloc[0]
    a,b,c,d = st.columns(4)
    a.metric('Associated Sites', int(r.site_count))
    b.metric('Associated H100e', capacity(r.associated_h100e))
    c.metric('Countries', int(r.country_count))
    d.metric('Allocated Compute', 'Unknown')
    sensitivity = summary[(summary.lab == lab) & (summary.role == role)]
    st.plotly_chart(px.bar(sensitivity, x='scenario', y='associated_h100e', title='Evidence Sensitivity', category_orders={'scenario':list(KEYS.values())}), use_container_width=True)
    portfolio = details[(details.organization == lab) & (details.role == role) & details.source_confidence.isin(SCENARIOS[scenario])].drop_duplicates('asset_id')
    st.dataframe(portfolio[['asset_name','country','role','source_confidence','current_h100e']], hide_index=True, use_container_width=True)
    st.download_button('Download Portfolio', portfolio.to_csv(index=False), 'lab_portfolio.csv', 'text/csv')

elif page == 'Infrastructure Growth':
    st.title('Infrastructure Growth')
    assets = numeric(read('datacenter_assets.csv'), 'current_h100e')
    history = numeric(read('datacenter_history_classified.csv'), 'h100e')
    history['valid_time'] = pd.to_datetime(history.valid_time, errors='coerce')
    country = st.selectbox('Country', ['All'] + sorted(assets.country.dropna().unique().tolist()))
    eligible = assets if country == 'All' else assets[assets.country == country]
    labels = {row.asset_id: f"{row.name} — {row.country} [{row.asset_id}]" for row in eligible.itertuples()}
    asset_ids = st.multiselect('Data Centers', sorted(labels, key=labels.get), default=eligible.nlargest(5,'current_h100e').asset_id.tolist(), format_func=labels.__getitem__)
    include = st.checkbox('Include source projections', value=True)
    view = history[history.asset_id.isin(asset_ids) & (history.valid_time >= pd.Timestamp('2022-01-01'))].copy()
    if not include:
        view = view[view.temporal_status == 'historical_dated']
    rows = [view]
    for asset_id in asset_ids:
        past = view[(view.asset_id == asset_id) & (view.temporal_status == 'historical_dated') & view.h100e.notna()].sort_values('valid_time')
        future = view[(view.asset_id == asset_id) & (view.temporal_status == 'future_dated')]
        if not past.empty and not future.empty:
            anchor = past.tail(1).copy()
            anchor['temporal_status'] = 'future_dated'
            anchor['construction_status'] = 'Historical anchor for projection line'
            rows.append(anchor)
    plot = pd.concat(rows).sort_values('valid_time')
    plot['site_label'] = plot.asset_id.map(labels)
    fig = px.line(plot, x='valid_time', y='h100e', color='site_label', line_group='asset_id', line_dash='temporal_status', line_dash_map={'historical_dated':'solid','future_dated':'dash'}, markers=True, hover_data=['construction_status'])
    fig.update_traces(line_shape='hv', connectgaps=False)
    st.plotly_chart(fig, use_container_width=True)
    st.info('Historical-dated estimates are not independently verified. Dashed lines show source projections; steps carry the last reported value between events.')
    st.dataframe(view[['asset_id','name','valid_time','h100e','temporal_status','construction_status']].sort_values('valid_time'), hide_index=True, use_container_width=True)

elif page == 'Compute Forecast':
    from forecast_dashboard import render_forecast
    render_forecast()

elif page == 'Training Compute':
    st.title('Model Training Compute')
    models = read('observations.csv')
    models = models[models.metric == 'training_compute'].copy()
    models['date'] = pd.to_datetime(models.date, errors='coerce')
    models = numeric(models, 'value')
    models = models[models.date.notna() & (models.value > 0)]
    options = sorted(models.lab.dropna().unique())
    defaults = [x for x in ['OpenAI','Anthropic','Google DeepMind','Meta AI','DeepSeek','Alibaba'] if x in options]
    labs = st.multiselect('Laboratories', options, default=defaults)
    view = models[models.lab.isin(labs)]
    hover = [c for c in ['source','evidence','unit'] if c in view.columns]
    st.plotly_chart(px.scatter(view, x='date', y='value', color='lab', log_y=True, hover_name='asset_id', hover_data=hover), use_container_width=True)
    st.caption('Training compute is distinct from installed infrastructure capacity.')
    st.dataframe(view, hide_index=True, use_container_width=True)

elif page == 'Asset Resolution':
    st.title('Asset Resolution')
    matches = read('asset_match_candidates_v2.csv')
    pending = matches.review_status.eq('pending').sum() if 'review_status' in matches else len(matches)
    st.metric('Pending Candidates', int(pending))
    st.warning('Similarity is not match probability. No automatic merging or cross-source capacity addition.')
    st.dataframe(matches, hide_index=True, use_container_width=True)
    st.download_button('Download Review Queue', matches.to_csv(index=False), 'asset_match_review.csv', 'text/csv')


elif page == 'Knowledge Graph':
    from graph_explorer import render_graph
    render_graph()

elif page == 'Evidence Explorer':
    from evidence_explorer import render_evidence
    render_evidence(ROOT / 'data')

elif page == 'About & Methodology':
    st.title('About FACO')
    st.markdown("""
    Frontier AI Compute Observatory — Public Research Preview v0.8.0-rc.1.

    **Data:** Epoch AI data center, GPU cluster and AI model datasets, transformed into a fixed snapshot. See https://epoch.ai/ for source information.

    **Capacity:** H100 equivalents measure normalized hardware performance, not physical chip counts or actual utilization. Site estimates are not independently verified.

    **Relationships:** Ownership and usage are source-reported; associated site capacity is not allocated compute and is not additive across labs.

    **Forecast:** Fixed-cohort source projections, carried forward until the next milestone. No untracked projects, retirement model or probability estimates. Scenario controls are illustrative.

    **Coverage:** Country totals describe this dataset, not a global census. Legacy cluster and site capacities are not added together.

    **Provenance:** The Evidence Explorer registers the current local analytical snapshot and queries stable relationship claims in SQLite. Legacy confidence is not independent verification. Historical evidence and assessments are not hosted.

    **Verification:** Independent corroboration and treaty compliance are outside the current release. Data redistribution and attribution review remains open.
    """)
    assets = read('datacenter_assets.csv')
    st.write('Snapshot identifiers:', sorted(assets.snapshot_id.dropna().unique().tolist()))
