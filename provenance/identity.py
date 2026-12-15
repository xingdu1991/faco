"""Stable identity for source-reported relationship assertions."""
import hashlib
import json
from dataclasses import dataclass
from datetime import date
from provenance.claims import Claim


def relationship_claim_id(asset_id, role, organization):
    parts = (asset_id, role, organization)
    if any(not isinstance(p, str) or not p.strip() or p != p.strip() for p in parts):
        raise ValueError("Identity fields must be nonempty canonical strings")
    if role not in {"owner", "user"}:
        raise ValueError("Unknown relationship role")
    payload = json.dumps(["relationship-v1", *parts], ensure_ascii=False, separators=(",", ":"))
    return "claim:relationship:v1:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class LegacyRelationship:
    claim: Claim
    reported_confidence: str
    legacy_snapshot_id: str
    verification_status: str = "not_established"


def project_relationships(rows):
    """Project legacy CSV records without asserting independent evidence."""
    result = []
    seen = set()
    for row in rows:
        identity = relationship_claim_id(row["asset_id"], row["role"], row["organization"])
        def parse_date(field):
            value = row.get(field)
            return date.fromisoformat(value) if value else None
        start, end = parse_date("valid_from"), parse_date("valid_to")
        if start and end and start >= end:
            raise ValueError("Invalid validity interval")
        confidence = row["source_confidence"]
        if confidence not in {"confident", "likely", "speculative", "unknown"}:
            raise ValueError("Invalid reported confidence")
        snapshot = row["snapshot_id"]
        if not isinstance(snapshot, str) or not snapshot.strip():
            raise ValueError("Missing legacy snapshot ID")
        key = (identity, snapshot)
        if key in seen:
            raise ValueError("Ambiguous repeated claim within snapshot; review required")
        seen.add(key)
        claim = Claim(identity, row["asset_id"], row["role"], row["organization"], start, end)
        result.append(LegacyRelationship(claim, confidence, snapshot))
    return result
