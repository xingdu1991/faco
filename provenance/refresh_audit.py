"""Local-only CSV refresh audit. Never downloads, rewrites or publishes data."""
import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from datetime import date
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



def _require_columns(header, columns):
    if not set(columns).issubset(header):
        raise ValueError("Unexpected projection schema")


def _unique_index(rows, keys):
    result = {}
    for row in rows:
        key = tuple(row[k] for k in keys)
        if not all(v.strip() for v in key) or key in result:
            raise ValueError("Missing or duplicate projection key")
        result[key] = row
    return result


def _nonnegative(value):
    if value.strip().lower() in {"", "nan", "none"}:
        return None
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Invalid numeric projection value") from exc
    if not number.is_finite() or number < 0:
        raise ValueError("Invalid numeric projection value")
    return number


def compare_timelines_to_derived(baseline, candidate):
    """Exact site/date projection only, not a historical raw-file comparison."""
    a, ah, ar = load_csv(baseline)
    b, bh, br = load_csv(candidate)
    mapping = {"h100e": "H100 equivalents", "it_power_mw": "IT power (MW)",
               "power_mw": "Power (MW)", "buildings_operational": "Buildings operational"}
    _require_columns(ah, ("name", "valid_time", "construction_status", *mapping))
    _require_columns(bh, ("Data center", "Date", "Construction status", *mapping.values()))
    old = _unique_index(ar, ("name", "valid_time"))
    new = _unique_index(br, ("Data center", "Date"))
    # Dates are exact ISO calendar dates; no inferred calendar or entity matching.
    for _, day in old.keys() | new.keys():
        if date.fromisoformat(day).isoformat() != day:
            raise ValueError("Noncanonical timeline date")
    shared = old.keys() & new.keys()
    counts = {}
    tolerance = Decimal("0.000001")
    for left, right in mapping.items():
        changed = missing = 0
        for key in shared:
            x, y = _nonnegative(old[key][left]), _nonnegative(new[key][right])
            if (x is None) != (y is None):
                missing += 1
            elif x is not None and abs(x - y) > tolerance:
                changed += 1
        counts[left] = {"changed_known": changed, "missing_transition": missing}
    return {"comparison_kind": "derived_to_upstream_timeline_projection",
            "before": a, "after": b, "matched_site_dates": len(shared),
            "baseline_only": len(old.keys() - new.keys()),
            "candidate_only": len(new.keys() - old.keys()), "fields": counts,
            "construction_status_exact_changes": sum(
                old[k]["construction_status"] != new[k]["Construction status"] for k in shared),
            "absolute_tolerance": str(tolerance), "event_classification": "unclassified"}


def compare_models_to_derived(baseline, candidate):
    """Compare existing FACO training-FLOP observations with exact source identities.

    Candidate-only records are not an ingestion list: the external pipeline's
    inclusion rules are unknown. Unrelated incomplete/duplicate source keys
    are counted; ambiguous matches to a current observation fail closed.
    """
    a, ah, ar = load_csv(baseline)
    b, bh, br = load_csv(candidate)
    _require_columns(ah, ("date", "lab", "metric", "value", "unit", "notes"))
    _require_columns(bh, ("Model", "Organization", "Publication date",
                          "Training compute (FLOP)", "Training compute notes"))
    old = {}
    for row in ar:
        if row["metric"] != "training_compute":
            continue
        notes = json.loads(row["notes"])
        model = notes.get("model") if isinstance(notes, dict) else None
        if not isinstance(model, str) or not model.strip() or not row["lab"].strip():
            raise ValueError("Missing model projection identity")
        day = date.fromisoformat(row["date"])
        if day.isoformat() != row["date"]:
            raise ValueError("Noncanonical model date")
        key = (model, row["lab"], row["date"])
        value = _nonnegative(row["value"])
        if key in old or row["unit"] != "FLOP" or value is None or value <= 0:
            raise ValueError("Duplicate or invalid baseline training-FLOP observation")
        old[key] = (value, notes.get("Training compute notes", ""))
    if not old:
        raise ValueError("No baseline training-FLOP observations")

    new = defaultdict(list)
    incomplete = 0
    for row in br:
        key = (row["Model"], row["Organization"], row["Publication date"])
        if not all(v.strip() for v in key):
            incomplete += 1
            continue
        if date.fromisoformat(key[2]).isoformat() != key[2]:
            raise ValueError("Noncanonical model date")
        new[key].append(row)
    shared = old.keys() & new.keys()
    changed = missing = notes_changed = 0
    relative_tolerance = Decimal("1e-9")
    for key in shared:
        if len(new[key]) != 1:
            raise ValueError("Ambiguous source identity for baseline observation")
        value, note = old[key]
        row = new[key][0]
        current = _nonnegative(row["Training compute (FLOP)"])
        if current is None or current == 0:
            missing += 1
        elif abs(current - value) > max(current, value) * relative_tolerance:
            changed += 1
        notes_changed += note != row["Training compute notes"]
    latest = max(k[2] for k in old)
    newer_with_compute = 0
    for key in new.keys() - old.keys():
        if key[2] > latest and len(new[key]) == 1:
            value = _nonnegative(new[key][0]["Training compute (FLOP)"])
            newer_with_compute += value is not None and value > 0
    return {"comparison_kind": "derived_to_upstream_model_projection", "before": a, "after": b,
            "baseline_training_observations": len(old), "matched_exact_identities": len(shared),
            "baseline_unmatched": len(old.keys() - new.keys()),
            "candidate_incomplete_identity_rows": incomplete,
            "candidate_duplicate_identity_groups": sum(len(rows) > 1 for rows in new.values()),
            "training_compute_changed_known": changed,
            "missing_or_nonpositive_training_compute": missing,
            "training_compute_notes_exact_changes": notes_changed,
            "latest_baseline_publication_date": latest,
            "candidate_unique_later_publications_with_positive_compute": newer_with_compute,
            "relative_tolerance": str(relative_tolerance), "event_classification": "unclassified"}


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
    mode.add_argument("--timelines-derived", action="store_true",
                      help="Compare FACO classified history to upstream timelines")
    mode.add_argument("--models-derived", action="store_true",
                      help="Compare FACO training observations to upstream model records")
    args = parser.parse_args()
    if args.centers_derived:
        report = compare_centers_to_derived(args.before, args.after)
    elif args.timelines_derived:
        report = compare_timelines_to_derived(args.before, args.after)
    elif args.models_derived:
        report = compare_models_to_derived(args.before, args.after)
    else:
        report = compare_csv(args.before, args.after, keys=args.keys)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
