import pandas as pd
from data_validation import nonnegative_numeric
import networkx as nx
import streamlit as st
import streamlit.components.v1 as components
import plotly.express as px
from pyvis.network import Network
from html import escape
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"

def render_graph():
    st.title('FACO — Knowledge Graph Explorer')
    st.caption('v0.6.2 | Infrastructure & Dependency Intelligence')

    required = ['faco_dependency.graphml', 'datacenter_assets.csv', 'datacenter_lifecycle.csv', 'datacenter_history_classified.csv']
    missing = [f for f in required if not (DATA / f).is_file()]
    if missing:
        st.error('Missing files: ' + ', '.join(missing))
        st.info('Run dependency_graph.py and infrastructure_lifecycle.py first.')
        st.stop()

    G = nx.read_graphml(DATA / 'faco_dependency.graphml', force_multigraph=True)
    assets = pd.read_csv(DATA / 'datacenter_assets.csv')
    lifecycle = pd.read_csv(DATA / 'datacenter_lifecycle.csv')
    history = pd.read_csv(DATA / 'datacenter_history_classified.csv')
    asset_lookup = assets.set_index('asset_id').to_dict(orient='index')
    lifecycle_lookup = lifecycle.set_index('asset_id').to_dict(orient='index')
    history['valid_time'] = pd.to_datetime(history['valid_time'], errors='coerce')
    for frame, columns in [(assets, ["current_h100e", "current_power_mw"]), (lifecycle, ["first_projected_h100e", "last_projected_h100e", "first_projected_power_mw"]), (history, ["h100e", "power_mw"])]:
        for col in columns:
            frame[col] = nonnegative_numeric(frame[col], field=col)

    SCENARIOS = {'Strict': ['confident'], 'Moderate': ['confident', 'likely'], 'Inclusive': ['confident', 'likely', 'speculative', 'unknown']}
    COLORS = {'organization': '#6495ED', 'data_center': '#36B39A', 'jurisdiction': '#A78BFA'}
    STATUS_COLORS = {'positive_capacity': '#36B39A', 'pre_operational_estimate': '#D6A756', 'zero_capacity_unresolved': '#94A3B8', 'unknown': '#64748B', 'inconsistent_capacity': '#EF4444'}
    EDGE_COLORS = {'owns': '#D6A756', 'uses': '#6495ED', 'located_in': '#718096'}

    def text(value):
        return 'Unknown' if pd.isna(value) or str(value).strip() == '' else str(value)

    def number(value, suffix=''):
        try:
            v = float(value)
            return 'Unknown' if pd.isna(v) else f'{v:,.1f}{suffix}'
        except (TypeError, ValueError):
            return 'Unknown'

    def status_of(node):
        return lifecycle_lookup.get(node, {}).get('capacity_status', 'unknown')

    def tooltip_for(node):
        a = asset_lookup.get(node, {})
        l = lifecycle_lookup.get(node, {})
        fields = [
            ('Site', text(a.get('name', G.nodes[node]['label']))),
            ('Country', text(a.get('country'))),
            ('Address', text(a.get('Address'))),
            ('Current capacity', number(a.get('current_h100e'), ' H100e')),
            ('Current power capacity', number(a.get('current_power_mw'), ' MW')),
            ('Estimated capital cost', number(a.get('Current total capital cost (2025 USD billions)'), ' B USD (2025)')),
            ('Chip types', text(a.get('Current chip types'))),
            ('Reported owner', text(a.get('owner_raw'))),
            ('Reported users', text(a.get('users_raw'))),
            ('Project', text(a.get('Project'))),
            ('Capacity status', text(l.get('capacity_status'))),
            ('Latest historical date', text(l.get('latest_historical_date'))),
            ('First future positive milestone', text(l.get('first_positive_projection_date'))),
            ('Projected capacity at milestone', number(l.get('first_projected_h100e'), ' H100e')),
            ('Projected power at milestone', number(l.get('first_projected_power_mw'), ' MW')),
            ('Last forecast date', text(l.get('last_projection_date'))),
            ('Last forecast capacity', number(l.get('last_projected_h100e'), ' H100e')),
            ('Snapshot', text(a.get('snapshot_id'))),
        ]
        return '<br>'.join(f'{escape(k)}: {escape(v)}' for k, v in fields)

    org_map = dict(sorted((d['label'], n) for n, d in G.nodes(data=True) if d['node_type'] == 'organization'))
    if not org_map:
        st.error('No organizations in graph.')
        st.stop()
    st.sidebar.subheader('Graph filters')
    org = st.sidebar.selectbox('Organization', list(org_map), index=list(org_map).index('OpenAI') if 'OpenAI' in org_map else 0)
    scenario = st.sidebar.radio('Evidence Scenario', list(SCENARIOS), index=2)
    roles = st.sidebar.multiselect('Relationship Types', ['owns', 'uses'], default=['owns', 'uses'])
    scope = st.sidebar.radio('Infrastructure Scope', ['All Infrastructure', 'Positive Capacity Only', 'Pre-operational Pipeline'])
    show_neighbors = st.sidebar.checkbox('Show other associated organizations', True)
    show_countries = st.sidebar.checkbox('Show jurisdictions', True)
    selected = org_map[org]

    F = nx.MultiDiGraph()
    F.add_nodes_from(G.nodes(data=True))
    for u, v, key, d in G.edges(keys=True, data=True):
        if d['relationship'] == 'located_in' or d.get('confidence', 'unknown') in SCENARIOS[scenario]:
            F.add_edge(u, v, key=key, **d)

    sites = {v for _, v, d in F.out_edges(selected, data=True) if d['relationship'] in roles}
    if scope == 'Positive Capacity Only':
        sites = {n for n in sites if status_of(n) == 'positive_capacity'}
    elif scope == 'Pre-operational Pipeline':
        sites = {n for n in sites if status_of(n) == 'pre_operational_estimate'}

    visible = {selected} | sites
    countries = set()
    for site in sites:
        if show_neighbors:
            visible.update(u for u, _, d in F.in_edges(site, data=True) if d['relationship'] in roles)
        countries.update(v for _, v, d in F.out_edges(site, data=True) if d['relationship'] == 'located_in')
    if show_countries:
        visible.update(countries)
    H = nx.MultiDiGraph()
    H.add_nodes_from((n, F.nodes[n]) for n in sorted(visible))
    for u, v, key, d in F.edges(keys=True, data=True):
        if u in visible and v in visible and (d['relationship'] in roles or (show_countries and d['relationship'] == 'located_in')):
            H.add_edge(u, v, key=key, **d)

    capacity = nonnegative_numeric(pd.Series([asset_lookup.get(n, {}).get('current_h100e') for n in sites], dtype='object'), field='associated capacity').sum(min_count=1)
    a, b, c, d = st.columns(4)
    a.metric('Associated Sites', len(sites))
    b.metric('Current Associated H100e', number(capacity))
    c.metric('Jurisdictions', len(countries))
    d.metric('Allocated Compute', 'Unknown')
    st.caption('Site capacity is counted once per organization selection. It is not allocated compute. Reported relationships may include future projects.')
    st.caption(f'Positive capacity: {sum(status_of(n) == "positive_capacity" for n in sites)} | Pre-operational estimate: {sum(status_of(n) == "pre_operational_estimate" for n in sites)}')

    net = Network(height='680px', width='100%', bgcolor='#0b1220', font_color='#e4edf9', directed=True, cdn_resources='in_line')
    for node, data in H.nodes(data=True):
        kind = data['node_type']
        color = STATUS_COLORS.get(status_of(node), '#64748B') if kind == 'data_center' else COLORS[kind]
        tooltip = tooltip_for(node) if kind == 'data_center' else escape(data['label']) + '<br>Type: ' + escape(kind)
        net.add_node(node, label=data['label'], title=tooltip, color=color, shape='dot' if kind == 'organization' else 'box', size=30 if node == selected else 17, borderWidth=3 if node == selected else 1)
    for u, v, key, data in H.edges(keys=True, data=True):
        relation = data['relationship']
        confidence = data.get('confidence', 'n/a')
        net.add_edge(u, v, label=relation, title=f'{relation}: {confidence}', color=EDGE_COLORS[relation], dashes=confidence in ['speculative', 'unknown'], arrows='to', smooth={'enabled': True, 'type': 'curvedCW' if relation == 'owns' else 'curvedCCW', 'roundness': 0.15})
    net.barnes_hut(gravity=-3500, central_gravity=0.2, spring_length=180, spring_strength=0.04, damping=0.5)
    components.html(net.generate_html(), height=700, scrolling=False)
    st.caption('Nodes: blue = organization; purple = jurisdiction; green = positive capacity; amber = pre-operational estimate; gray = unknown/unresolved; red = inconsistent. Dashed edges = speculative/unknown confidence.')

    st.divider()
    st.subheader('Data Center Inspector')
    if sites:
        site = st.selectbox('Inspect Data Center', sorted(sites, key=lambda n: F.nodes[n]['label']), format_func=lambda n: F.nodes[n]['label'])
        asset = asset_lookup.get(site, {})
        life = lifecycle_lookup.get(site, {})
        st.header(text(asset.get('name')))
        st.caption('Capacity status: ' + text(life.get('capacity_status')))
        a, b, c = st.columns(3)
        a.metric('Current Compute Capacity', number(asset.get('current_h100e'), ' H100e'))
        b.metric('Current Power Capacity', number(asset.get('current_power_mw'), ' MW'))
        c.metric('Estimated Capital Cost', number(asset.get('Current total capital cost (2025 USD billions)'), ' B USD'))
        left, right = st.columns(2)
        with left:
            st.markdown('**Location**')
            st.write(text(asset.get('country')), text(asset.get('Address')))
            st.markdown('**Hardware types**')
            st.write(text(asset.get('Current chip types')))
        with right:
            st.markdown('**Reported owner**')
            st.write(text(asset.get('owner_raw')))
            st.markdown('**Reported users (all source confidence levels)**')
            st.write(text(asset.get('users_raw')))
        st.markdown('**Latest historical construction record**')
        st.caption(text(life.get('latest_historical_date')))
        st.write(text(life.get('latest_construction_status')))
        st.markdown('**Future capacity milestones — estimates**')
        a, b, c = st.columns(3)
        a.metric('First future positive date', text(life.get('first_positive_projection_date')))
        b.metric('Capacity at milestone', number(life.get('first_projected_h100e'), ' H100e'))
        c.metric('Power at milestone', number(life.get('first_projected_power_mw'), ' MW'))
        st.caption('Last forecast: ' + text(life.get('last_projection_date')) + ' | ' + number(life.get('last_projected_h100e'), ' H100e'))
        st.write(text(life.get('projection_evidence')))
        st.subheader('Capacity Timeline')
        timeline = history[history['asset_id'] == site].sort_values('valid_time')
        include_future = st.checkbox('Include future projections', True)
        view = timeline[timeline['temporal_status'].isin(['historical_dated', 'future_dated'] if include_future else ['historical_dated'])].dropna(subset=['valid_time', 'h100e'])
        if not view.empty:
            fig = px.line(view, x='valid_time', y='h100e', color='temporal_status', line_dash='temporal_status', line_dash_map={'historical_dated': 'solid', 'future_dated': 'dash'}, markers=True, hover_data=['construction_status'], labels={'valid_time': 'Date', 'h100e': 'H100 equivalents', 'temporal_status': 'Record type'})
            fig.update_traces(connectgaps=False, line_shape='hv')
            st.plotly_chart(fig, use_container_width=True)
            st.caption('Historical-dated values may be estimates. Future-dated values are forecasts, not deployed capacity. Steps illustrate the last reported milestone, not continuous measurement.')
        else:
            st.info('No capacity timeline for this selection.')
        st.dataframe(timeline[['valid_time', 'h100e', 'power_mw', 'temporal_status', 'construction_status']], hide_index=True, use_container_width=True)
        with st.expander('Evidence & Provenance'):
            for label, value in [('Selected Sources', asset.get('sources')), ('Calculation Source', asset.get('calculation_source')), ('Snapshot ID', asset.get('snapshot_id'))]:
                st.markdown(f'**{label}**')
                st.text(text(value))
    else:
        st.info('No associated sites under the selected filters.')

    st.divider()
    st.subheader('Relationship Registry')
    rows = [{'source': H.nodes[u]['label'], 'relationship': d['relationship'], 'target': H.nodes[v]['label'], 'confidence': d.get('confidence', 'n/a')} for u, v, d in H.edges(data=True)]
    table = pd.DataFrame(rows, columns=['source', 'relationship', 'target', 'confidence'])
    st.dataframe(table, hide_index=True, use_container_width=True)
    st.download_button('Download Relationships', table.to_csv(index=False), file_name='faco_relationships.csv', mime='text/csv')


if __name__ == "__main__":
    st.set_page_config(page_title="FACO | Knowledge Graph", layout="wide")
    render_graph()
