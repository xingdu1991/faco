"""Research assertions and evidence links; no automatic confidence inference."""
from dataclasses import dataclass
from datetime import date
from typing import Literal


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    source_id: str
    locator: str
    observed_at: date
    independence_group: str | None = None


@dataclass(frozen=True)
class Claim:
    claim_id: str
    subject_id: str
    predicate: str
    value: str
    valid_from: date | None = None
    valid_to: date | None = None


@dataclass(frozen=True)
class ClaimEvidence:
    claim_id: str
    evidence_id: str
    stance: Literal["supports", "contradicts", "context"]
    rationale: str


@dataclass(frozen=True)
class Assessment:
    claim_id: str
    confidence: Literal["confident", "likely", "speculative", "unknown"]
    rationale: str
    assessed_at: date
    assessor: str


def validate_graph(source_ids, evidence, claims, links, assessments):
    """Reject orphan references and ambiguous identifiers."""
    def index(records, field):
        result = {}
        for record in records:
            key = getattr(record, field)
            if not key.strip() or key in result:
                raise ValueError(f"Missing or duplicate {field}: {key}")
            result[key] = record
        return result

    source_ids = set(source_ids)
    ev = index(evidence, "evidence_id")
    cl = index(claims, "claim_id")
    for item in ev.values():
        if item.source_id not in source_ids or not item.locator.strip():
            raise ValueError("Evidence requires a registered source and locator")
    for item in cl.values():
        if not all(x.strip() for x in (item.subject_id, item.predicate, item.value)):
            raise ValueError("Incomplete claim")
        if item.valid_from and item.valid_to and item.valid_from > item.valid_to:
            raise ValueError("Invalid claim validity interval")
    seen = set()
    for link in links:
        key = (link.claim_id, link.evidence_id)
        if link.claim_id not in cl or link.evidence_id not in ev or key in seen:
            raise ValueError("Orphan or duplicate evidence link")
        if link.stance not in {"supports", "contradicts", "context"} or not link.rationale.strip():
            raise ValueError("Invalid evidence link")
        seen.add(key)
    for assessment in assessments:
        if assessment.claim_id not in cl or assessment.confidence not in {"confident", "likely", "speculative", "unknown"}:
            raise ValueError("Invalid assessment")
        if not assessment.rationale.strip() or not assessment.assessor.strip():
            raise ValueError("Assessment requires rationale and assessor")


def evidence_summary(claim_id, evidence, links):
    """Count evidence and explicitly known independence groups by stance.

    Unknown independence is not counted as independent corroboration.
    Call validate_graph before summarizing.
    """
    by_id = {item.evidence_id: item for item in evidence}
    result = {}
    for stance in ("supports", "contradicts", "context"):
        records = [by_id[link.evidence_id] for link in links
                   if link.claim_id == claim_id and link.stance == stance]
        result[stance] = {
            "records": len(records),
            "known_independence_groups": len({r.independence_group for r in records if r.independence_group}),
            "unknown_independence": sum(not r.independence_group for r in records),
        }
    return result
