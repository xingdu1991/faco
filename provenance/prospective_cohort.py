"""Prepare a private, outcome-blind SCI-01 intake roster from one FACO snapshot.

This is a screening tool, not a preregistration, estimator or scoring tool.
It does not certify canonical site identity or independent input provenance.
"""
import argparse
import csv
import hashlib
import io
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED = {"asset_id", "asset_type", "snapshot_id", "current_h100e", "current_power_mw"}
STATES = ("positive", "zero", "missing")


def amount_state(raw):
    if not raw.strip():
        return "missing"
    try:
        value = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError("Invalid numeric field") from exc
    if not value.is_finite() or value < 0:
        raise ValueError("Expected finite nonnegative numeric field")
    return "zero" if value == 0 else "positive"


def intake(raw):
    """Return IDs and availability states only; never export numeric estimates."""
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""),
                            strict=True)
    headers = reader.fieldnames or []
    if len(headers) != len(set(headers)) or not REQUIRED <= set(headers):
        raise ValueError("Missing or duplicate required headers")
    cases, snapshot, seen = [], None, set()
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError("Malformed CSV row")
        site = row["asset_id"].strip()
        if not site or site.casefold() in seen or site != row["asset_id"]:
            raise ValueError("Missing, padded or duplicate site ID")
        seen.add(site.casefold())
        if row["asset_type"] != "data_center":
            raise ValueError("Only data-center assets are supported")
        stamp = row["snapshot_id"]
        if not re.fullmatch(r"\d{8}T\d{12}Z", stamp):
            raise ValueError("Expected FACO UTC snapshot ID")
        datetime.strptime(stamp, "%Y%m%dT%H%M%S%fZ")
        if snapshot is not None and stamp != snapshot:
            raise ValueError("Mixed snapshots")
        snapshot = stamp
        capacity = amount_state(row["current_h100e"])
        power = amount_state(row["current_power_mw"])
        cases.append({"asset_id": site, "epoch_capacity_state": capacity,
                      "epoch_power_state": power, "status": "unqualified"})
    if not cases:
        raise ValueError("Empty cohort")
    cases.sort(key=lambda r: r["asset_id"])
    counts = {field: {s: sum(c[field] == s for c in cases) for s in STATES}
              for field in ("epoch_capacity_state", "epoch_power_state")}
    counts["both_positive"] = sum(
        c["epoch_capacity_state"] == c["epoch_power_state"] == "positive"
        for c in cases)
    return {"schema_version": 1, "status": "intake_only_not_frozen",
            "snapshot_id": snapshot, "input_sha256": hashlib.sha256(raw).hexdigest(),
            "universe_count": len(cases), "availability": counts,
            "qualified_count": 0, "scored_count": 0, "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path,
                        help="Authorized, privately held datacenter_assets.csv")
    parser.add_argument("--counts-only", action="store_true",
                        help="Omit asset identities; still review rights before sharing")
    args = parser.parse_args()
    report = intake(args.snapshot.read_bytes())
    if args.counts_only:
        del report["cases"]
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
