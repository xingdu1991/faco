"""Read-only exploration of registered local snapshot relationships."""
from contextlib import closing
import streamlit as st
import pandas as pd
from provenance.store import open_store, import_snapshot, relationships_for_asset
from provenance.snapshot import build_manifest


def relationship_view(conn, asset_id, snapshot_id):
    rows = relationships_for_asset(conn, asset_id, snapshot_id)
    view = pd.DataFrame(rows, columns=["claim_id", "role", "organization",
        "reported_confidence", "independent_verification", "legacy_snapshot_id"])
    view["independent_verification"] = view["independent_verification"].replace({"not_established": "Not established"})
    view["claim_evidence_link"] = "Not established"
    return view


def render_evidence(data_dir):
    st.title("Evidence Explorer")
    st.warning("Legacy source-reported relationships only. Claim-level evidence, independence and revision history are not established.")
    try:
        with closing(open_store(":memory:")) as conn:
            sid = import_snapshot(conn, data_dir)
            assets = pd.read_csv(data_dir / "datacenter_assets.csv")
            if build_manifest(data_dir)["snapshot_id"] != sid:
                raise ValueError("Analytical inputs changed during read")
            if assets.empty:
                st.info("No assets available.")
                return
            labels = {r.asset_id: f"{r.name} — {r.country} [{r.asset_id}]" for r in assets.itertuples()}
            selected = st.selectbox("Asset", sorted(labels, key=labels.get), format_func=labels.__getitem__)
            asset = assets.loc[assets.asset_id == selected].iloc[0]
            view = relationship_view(conn, selected, sid)
    except (ValueError, OSError) as exc:
        st.error(f"Cannot register analytical snapshot: {exc}")
        return
    from capacity_evidence import load_reviews, site_panel
    site_panel(asset, load_reviews(assets))
    st.caption("Current local analytical snapshot (not upstream verification):")
    st.code(sid)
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
    st.markdown("- Claim-specific evidence and contradictory evidence: not established.\n- Independent information origins: not assessed.\n- Reviewer assessments and historical revisions: not available.\n- Legacy snapshot identifiers are distinct from the local manifest hash.")
    st.caption("This read-only view reconstructs the current snapshot in memory; no historical database is hosted.")
