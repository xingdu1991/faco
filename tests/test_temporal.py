from datetime import date, datetime, timezone
from dataclasses import replace
import pytest
from provenance.claims import Claim
from provenance.temporal import ClaimRevision, claims_as_of

def ts(month):
    return datetime(2026, month, 1, tzinfo=timezone.utc)

original = ClaimRevision("r1", Claim("c1", "a", "status", "operational", date(2026, 1, 1)), ts(2), "s1")
corrected = ClaimRevision("r2", replace(original.claim, valid_from=date(2026, 3, 1)), ts(4), "s2")
snapshots = {"s1", "s2"}

def query(revisions, month, valid_on=date(2026, 1, 15)):
    return claims_as_of(revisions, known_at=ts(month), valid_on=valid_on, snapshot_ids=snapshots)

def test_no_future_knowledge():
    assert query([original, corrected], 1) == []

def test_original_knowledge():
    assert query([original, corrected], 2) == [original]

def test_correction_does_not_resurrect_old_claim():
    assert query([original, corrected], 4) == []
    assert query([original, corrected], 4, date(2026, 3, 1)) == [corrected]

def test_withdrawal():
    assert query([original, replace(corrected, withdrawn=True)], 4, date(2026, 5, 1)) == []

def test_half_open_interval():
    bounded = replace(original, claim=replace(original.claim, valid_to=date(2026, 2, 1)))
    assert query([bounded], 2, date(2026, 2, 1)) == []

@pytest.mark.parametrize("bad", [
    replace(original, snapshot_id="missing"),
    replace(original, recorded_at=datetime(2026, 2, 1)),
    replace(original, claim=replace(original.claim, valid_to=date(2025, 1, 1))),
])
def test_invalid_revision(bad):
    with pytest.raises(ValueError):
        query([bad], 4)

def test_ambiguous_revision():
    with pytest.raises(ValueError):
        query([original, replace(original, revision_id="r3")], 4)
