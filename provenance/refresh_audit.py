"""Local-only CSV refresh audit. Never downloads, rewrites or publishes data."""
import argparse
import csv
import hashlib
import io
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from provenance.compare import compare_records


def load_csv(path):
    raw = Path(path).read_bytes()
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    if not header or any(not col.strip() for col in header) or len(header) != len(set(header)):
        raise ValueError("Missing or duplicate CSV columns")
    rows = []
    for row in reader:
        if not row:
            continue
        if len(row) != len(header):
            raise ValueError("Malformed CSV row")
        rows.append(dict(zip(header, row)))
    if not rows:
        raise ValueError("Empty CSV dataset")
    return {"sha256": hashlib.sha256(raw).hexdigest(),
            "size_bytes": len(raw), "row_count": len(rows)}, tuple(header), rows


def compare_csv(before, after, *, keys):
    """Summarize exact CSV changes without disclosing record content.

    Stable unique keys must be selected by a researcher, not guessed.
    Byte differences alone are not evidence of changed observations.
    """
    a, ah, ar = load_csv(before)
    b, bh, br = load_csv(after)
    keys = tuple(keys)
    if not keys or any(k not in ah or k not in bh for k in keys):
        raise ValueError("Comparison requires shared key columns")
    changes = compare_records(ar, br, keys=keys)
    counts = {kind: sum(c["kind"] == kind for c in changes)
              for kind in ("added", "removed", "revised")}
    schema_changed = set(ah) != set(bh)
    if schema_changed or changes:
        status = "record_or_schema_change"
    elif a["sha256"] != b["sha256"]:
        status = "serialization_only"
    else:
        status = "identical_bytes"
    return {"before": a, "after": b, "schema_changed": schema_changed,
            "counts": counts, "status": status,
            "event_classification": "unclassified"}


def compare_centers_to_derived(baseline, candidate):
    """Compare only shared fields, not raw snapshots; names are provisional keys."""
    a, ah, ar = load_csv(baseline)
    b, bh, br = load_csv(candidate)
    mapping = {"current_h100e": "Current H100 equivalents",
               "current_power_mw": "Current power (MW)"}
    if not {"name", *mapping}.issubset(ah) or not {"Name", *mapping.values()}.issubset(bh):
        raise ValueError("Unexpected data-center schema")

    def index(rows, key):
        result = {}
        for row in rows:
            name = row[key]
            if not name.strip() or name in result:
                raise ValueError("Missing or duplicate name")
            result[name] = row
        return result

    def number(value):
        if value.strip() == "" or value.strip().lower() in {"nan", "none"}:
            return None
        try:
            v = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError("Invalid capacity or power") from exc
        if not v.is_finite() or v < 0:
            raise ValueError("Invalid capacity or power")
        return v

    old, new = index(ar, "name"), index(br, "Name")
    shared = old.keys() & new.keys()
    counts = {}
    for left, right in mapping.items():
        changed = missing_transition = 0
        for key in shared:
            x, y = number(old[key][left]), number(new[key][right])
            if (x is None) != (y is None):
                missing_transition += 1
            elif x is not None and abs(x - y) > Decimal("0.000001"):
                changed += 1
        counts[left] = {"changed_known": changed, "missing_transition": missing_transition}
    return {"comparison_kind": "derived_to_upstream_projection", "before": a, "after": b,
            "matched_names": len(shared), "baseline_only": len(old.keys() - new.keys()),
            "candidate_only": len(new.keys() - old.keys()), "fields": counts,
            "absolute_tolerance": "0.000001", "event_classification": "unclassified"}


def classify_revision(*, evidence_kind, is_forecast=False):
    """Explicit evidence, never a numeric delta, determines the classification.

    A source-reported buildout is not independently verified physical growth.
    """
    if is_forecast and evidence_kind in {"source_revision", "source_buildout"}:
        return "forecast_revision"
    return {"source_revision": "source_revision",
            "source_buildout": "source_reported_buildout",
            "source_newly_added": "new_observation",
            "independent_physical_evidence": "physical_change",
            "download_date_only": "unclassified",
            "unknown": "unclassified"}[evidence_kind]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--keys", nargs="+", help="Stable key columns for two upstream CSVs")
    mode.add_argument("--centers-derived", action="store_true",
                      help="Compare FACO assets to upstream centers by exact name and two numeric fields")
    args = parser.parse_args()
    report = (compare_centers_to_derived(args.before, args.after) if args.centers_derived
              else compare_csv(args.before, args.after, keys=args.keys))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
