"""Bitemporal claim revisions with explicit snapshot references."""
from dataclasses import dataclass
from datetime import date, datetime
from provenance.claims import Claim


@dataclass(frozen=True)
class ClaimRevision:
    revision_id: str
    claim: Claim
    recorded_at: datetime
    snapshot_id: str
    withdrawn: bool = False


def validate_revisions(revisions, snapshot_ids):
    seen_ids = set()
    seen_times = set()
    for r in revisions:
        if not r.revision_id.strip() or r.revision_id in seen_ids:
            raise ValueError("Missing or duplicate revision ID")
        if r.recorded_at.utcoffset() is None:
            raise ValueError("Recorded time must be timezone-aware")
        key = (r.claim.claim_id, r.recorded_at)
        if key in seen_times:
            raise ValueError("Ambiguous revision order")
        if r.snapshot_id not in snapshot_ids:
            raise ValueError("Unknown snapshot")
        if r.claim.valid_from and r.claim.valid_to and r.claim.valid_from >= r.claim.valid_to:
            raise ValueError("Invalid half-open validity interval")
        seen_ids.add(r.revision_id)
        seen_times.add(key)


def claims_as_of(revisions, *, known_at: datetime, valid_on: date, snapshot_ids):
    """Select latest known revision first, then evaluate real-world validity.

    Validity is [valid_from, valid_to); absent endpoints are unbounded.
    Withdrawals suppress earlier revisions rather than resurrecting them.
    """
    if known_at.utcoffset() is None:
        raise ValueError("Knowledge cutoff must be timezone-aware")
    revisions = list(revisions)
    validate_revisions(revisions, snapshot_ids)
    latest = {}
    for r in revisions:
        if r.recorded_at <= known_at:
            old = latest.get(r.claim.claim_id)
            if old is None or r.recorded_at > old.recorded_at:
                latest[r.claim.claim_id] = r
    return [r for _, r in sorted(latest.items())
            if not r.withdrawn
            and (r.claim.valid_from is None or r.claim.valid_from <= valid_on)
            and (r.claim.valid_to is None or valid_on < r.claim.valid_to)]
