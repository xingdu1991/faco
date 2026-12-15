import csv
from pathlib import Path
import pytest
from provenance.identity import relationship_claim_id, project_relationships

def row(**changes):
    return dict(dict(asset_id="a", role="user", organization="Org", source_confidence="likely", snapshot_id="s1"), **changes)

def test_identity_survives_revision():
    a, b = project_relationships([row(), row(source_confidence="confident", snapshot_id="s2")])
    assert a.claim.claim_id == b.claim.claim_id
    assert a.reported_confidence != b.reported_confidence
    assert b.verification_status == "not_established"

def test_distinct_identity():
    base = relationship_claim_id("a", "user", "Org")
    assert base != relationship_claim_id("a", "owner", "Org")
    assert base != relationship_claim_id("b", "user", "Org")
    assert base != relationship_claim_id("a", "user", "Other")

@pytest.mark.parametrize("changes", [{"asset_id":""}, {"role":"invalid"}, {"organization":" Org"}, {"source_confidence":"verified"}, {"snapshot_id":""}])
def test_invalid(changes):
    with pytest.raises(ValueError):
        project_relationships([row(**changes)])

def test_ambiguous_duplicate():
    with pytest.raises(ValueError):
        project_relationships([row(), row(source_confidence="confident")])

def test_production_projection():
    path = Path(__file__).resolve().parents[1] / "data" / "datacenter_relationships.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    projected = project_relationships(rows)
    assert len(projected) == len(rows)
    assert all(x.verification_status == "not_established" for x in projected)
