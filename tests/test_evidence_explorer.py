from pathlib import Path
from contextlib import closing
from streamlit.testing.v1 import AppTest
from evidence_explorer import relationship_view
from provenance.store import open_store, import_snapshot
from provenance.snapshot import build_manifest

def test_legacy_relationships_not_verified(tmp_path):
    (tmp_path/"datacenter_relationships.csv").write_text(
        "asset_id,role,organization,source_confidence,snapshot_id\na,user,Org,confident,legacy\nb,owner,Other,likely,legacy\n")
    with closing(open_store(":memory:")) as conn:
        sid = import_snapshot(conn,tmp_path)
        result = relationship_view(conn,"a",sid)
        assert len(result) == 1
        assert result.iloc[0].claim_id.startswith("claim:relationship:v1:")
        assert result.iloc[0].reported_confidence == "confident"
        assert result.iloc[0].independent_verification == "Not established"
        assert result.iloc[0].claim_evidence_link == "Not established"
        assert relationship_view(conn,"missing",sid).empty

def test_evidence_page():
    root = Path(__file__).resolve().parents[1]
    app = AppTest.from_file(str(root / "app.py"), default_timeout=60).run()
    app.sidebar.radio[0].set_value("Evidence Explorer").run()
    assert not app.exception
    assert not app.error
    assert any(x.value == "Evidence Explorer" for x in app.title)
    assert any(x.value == "Not established" for x in app.metric)
    sid = build_manifest(root/"data")["snapshot_id"]
    assert any(x.value == sid for x in app.get("code"))
