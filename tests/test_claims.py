from datetime import date
from dataclasses import replace
import pytest
from provenance.claims import Evidence, Claim, ClaimEvidence, Assessment, validate_graph, evidence_summary

DAY = date(2026, 12, 15)
CLAIM = Claim("c1", "asset-a", "used_by", "org-a")
EVIDENCE = [
    Evidence("e1", "s1", "record-1", DAY, "origin-a"),
    Evidence("e2", "s2", "record-2", DAY, "origin-a"),
    Evidence("e3", "s2", "record-3", DAY),
    Evidence("e4", "s2", "record-4", DAY, "origin-b"),
]
LINKS = [ClaimEvidence("c1", e.evidence_id, "contradicts" if e.evidence_id == "e4" else "supports", "synthetic rationale") for e in EVIDENCE]
ASSESSMENT = Assessment("c1", "unknown", "Requires review", DAY, "test")


def test_graph_and_summary():
    validate_graph({"s1", "s2"}, EVIDENCE, [CLAIM], LINKS, [ASSESSMENT])
    result = evidence_summary("c1", EVIDENCE, LINKS)
    assert result["supports"] == {"records": 3, "known_independence_groups": 1, "unknown_independence": 1}
    assert result["contradicts"]["records"] == 1


@pytest.mark.parametrize("links", [
    [ClaimEvidence("missing", "e1", "supports", "reason")],
    [ClaimEvidence("c1", "missing", "supports", "reason")],
    LINKS + [LINKS[0]],
    [replace(LINKS[0], stance="invalid")],
])
def test_invalid_links(links):
    with pytest.raises(ValueError):
        validate_graph({"s1", "s2"}, EVIDENCE, [CLAIM], links, [])


def test_unknown_source():
    with pytest.raises(ValueError):
        validate_graph({"s1"}, EVIDENCE, [CLAIM], LINKS, [])


def test_duplicate_claim():
    with pytest.raises(ValueError):
        validate_graph({"s1", "s2"}, EVIDENCE, [CLAIM, CLAIM], LINKS, [])


def test_assessment_requires_rationale():
    with pytest.raises(ValueError):
        validate_graph({"s1", "s2"}, EVIDENCE, [CLAIM], LINKS, [replace(ASSESSMENT, rationale="")])
