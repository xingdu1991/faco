from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest
from evidence_explorer import relationship_view

def test_legacy_relationships_not_verified():
    rows = pd.DataFrame([
        dict(asset_id="a", organization="Org", role="user", source_confidence="confident", snapshot_id="legacy"),
        dict(asset_id="b", organization="Other", role="owner", source_confidence="likely", snapshot_id="legacy"),
    ])
    result = relationship_view(rows, "a")
    assert len(result) == 1
    assert result.iloc[0].reported_confidence == "confident"
    assert result.iloc[0].independent_verification == "Not established"
    assert result.iloc[0].claim_evidence_link == "Not established"
    assert relationship_view(rows, "missing").empty

def test_evidence_page():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()
    app.sidebar.radio[0].set_value("Evidence Explorer").run()
    assert not app.exception
    assert not app.error
    assert any(x.value == "Evidence Explorer" for x in app.title)
    assert any(x.value == "Not established" for x in app.metric)
