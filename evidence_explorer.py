"""Read-only exploration of source-reported relationships."""
import streamlit as st
import pandas as pd


def relationship_view(relations, asset_id):
    view = relations.loc[relations.asset_id == asset_id,
                         ["organization", "role", "source_confidence", "snapshot_id"]].copy()
    view = view.rename(columns={"source_confidence": "reported_confidence",
                                "snapshot_id": "legacy_snapshot_id"})
    view["independent_verification"] = "Not established"
    view["claim_evidence_link"] = "Not established"
    return view


def render_evidence(assets, relations):
    st.title("Evidence Explorer")
    st.warning("Legacy source-reported relationships only. Claim-level evidence, independence and revision history are not established.")
    if assets.empty:
        st.info("No assets available.")
        return
    labels = {r.asset_id: f"{r.name} — {r.country} [{r.asset_id}]" for r in assets.itertuples()}
    selected = st.selectbox("Asset", sorted(labels, key=labels.get), format_func=labels.__getitem__)
    asset = assets.loc[assets.asset_id == selected].iloc[0]
    view = relationship_view(relations, selected)
    a, b = st.columns(2)
    a.metric("Reported relationship records", len(view))
    b.metric("Independently verified claims", "Not established")
    st.subheader("Reported relationships")
    st.dataframe(view, hide_index=True)
    st.subheader("Asset-level source references")
    st.caption("These references are not mapped to individual relationship claims and have not been independently checked.")
    sources = asset.get("sources")
    st.text("Not available" if pd.isna(sources) else str(sources))
    st.subheader("Verification gaps")
    st.markdown("- Claim-specific evidence and contradictory evidence: not established.\n- Independent information origins: not assessed.\n- Reviewer assessments and historical revisions: not available.\n- Legacy snapshot identifiers are not verified manifest hashes.")
