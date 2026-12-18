"""Review evidence without inferring a probability from ordinal ratings."""
import argparse
import csv
import json
from pathlib import Path

from provenance.corroboration import assess
from provenance.intervals import reconcile

DIMENSIONS = ("authority", "directness", "independence", "freshness", "transparency")


def review(target, evidence, assets, aliases=()):
    rows = list(evidence)
    profiles = []
    for row in [target, *rows]:
        ratings = row.get("quality", {})
        if not isinstance(ratings, dict) or set(ratings) - set(DIMENSIONS):
            raise ValueError("Unexpected quality dimension")
        profile = {key: ratings.get(key, "unknown") for key in DIMENSIONS}
        if any(v not in ("high", "medium", "low", "unknown") for v in profile.values()):
            raise ValueError("Expected ordinal ratings")
        if ratings and not str(row.get("rationale") or "").strip():
            raise ValueError("Explain assigned ratings")
        profiles.append(profile)
    comparison = assess(target, rows, assets, aliases)
    statuses = {item["status"] for item in comparison["origins"].values()}
    if statuses - {"agrees"}:
        state = "disagreement_requires_review"
    elif statuses:
        state = "exact_agreement"
    else:
        state = "insufficient_comparable_evidence"
    return {"target": target, "evidence": rows, "profiles_target_first": profiles,
            "interval_analysis": reconcile(target, rows, assets, aliases, comparison),
            "comparison": comparison, "state": state, "combined_estimate": None,
            "uncertainty_interval": None, "reason": "no_validated_error_model"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review_file", type=Path)
    parser.add_argument("--assets", type=Path, default=Path("data/datacenter_assets.csv"))
    args = parser.parse_args()
    with args.assets.open(encoding="utf-8-sig", newline="") as stream:
        catalog = list(csv.DictReader(stream))
    payload = json.loads(args.review_file.read_bytes(), parse_float=str)
    print(json.dumps(review(assets=catalog, **payload), indent=2, allow_nan=False))
