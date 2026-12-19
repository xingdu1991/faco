"""Private empirical SCI-01 entry point with mandatory archive and lineage checks."""
import argparse
import hashlib
import json
import re
from datetime import date
from pathlib import Path

from provenance.sci02_lineage import qualify
from provenance.sci01 import identity, TIERS


def _archive(record, expected_date, root):
    if record.get("reviewed") is not True:
        raise ValueError("Unreviewed archive")
    identity(record["availability_evidence"])
    identity(record["scope_value_review"])
    if date.fromisoformat(record["available_on"]) != date.fromisoformat(expected_date):
        raise ValueError("Archive availability date mismatch")
    relative = Path(record["path"])
    path = (root / relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Archive must be a local file under the private archive root")
    expected = record["sha256"]
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Invalid archive SHA-256")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError("Archive SHA-256 mismatch")
    return actual


def review(bundle, archive_root):
    """Verify bytes and require reviewed assertions; do not certify historical truth."""
    if bundle.get("schema_version") != 1 or bundle.get("mode") != "empirical":
        raise ValueError("Expected versioned empirical review bundle")
    root = Path(archive_root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected private archive directory")
    data = bundle["data"]
    if identity(data["model_revision"]) == "synthetic-example-only":
        raise ValueError("Synthetic fixture is not empirical evidence")
    # A reviewed preregistration archive is required even when all predictions exist.
    plan_hash = _archive(bundle["frozen_plan"], data["freeze"], root)
    if bundle["frozen_plan"]["model_revision"] != data["model_revision"]:
        raise ValueError("Frozen plan model revision mismatch")
    hashes = set()
    scored = 0
    for row in data["cases"]:
        if row["grade"] not in TIERS:
            continue  # SCI-01 validates grades, and G4/G5 never contribute metrics.
        scored += 1
        archives = row["archives"]
        case_hashes = [
            _archive(archives[method], row[method + "_available"], root)
            for method in ("faco", "epoch", "reference")
        ]
        if len(set(case_hashes)) != 3 or plan_hash in case_hashes:
            raise ValueError("Plan and paired evidence must be distinct archives")
        hashes.update(case_hashes)
    if not scored:
        raise ValueError("No eligible scored cases; retain exclusion log without metrics")
    # No path to the low-level evaluator without DAG expansion.
    report = qualify(data, bundle["lineage"])
    return {
        "review_protocol": "SCI-02C-v1",
        "archive_hashes_verified": sorted(hashes | {plan_hash}),
        "manual_review_assertions": "not independently verified by code",
        "report": report,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--archive-root", type=Path, required=True)
    args = parser.parse_args()
    raw = args.bundle.read_bytes()
    result = review(json.loads(raw), args.archive_root)
    result["bundle_sha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
