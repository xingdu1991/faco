"""Compare manually reviewed point estimates with explicit evidence lineage."""
import argparse
import json
from decimal import Decimal
from pathlib import Path


def normalize(name):
    return " ".join(name.casefold().split())


def resolve(name, assets, aliases):
    key = normalize(name)
    if not key:
        return None
    candidates = {a["asset_id"] for a in assets if normalize(a["name"]) == key}
    candidates.update(asset for alias, asset in aliases if normalize(alias) == key)
    valid = {a["asset_id"] for a in assets if a["asset_id"].strip()}
    if len(candidates) == 1 and candidates <= valid:
        return candidates.pop()
    return None


def assess(target, evidence, assets, aliases=()):
    dimensions = ("scope", "metric", "unit", "period", "basis")
    def validate(row):
        for field in (*dimensions, "name", "origin", "reference"):
            if not isinstance(row[field], str) or not row[field].strip():
                raise ValueError(field)
        value = Decimal(str(row["value"]))
        if not value.is_finite() or value < 0:
            raise ValueError("Invalid estimate")
        return value

    expected = validate(target)
    site = resolve(target["name"], assets, aliases)
    if not site or target["scope"] != "site":
        raise ValueError("Target requires a unique site")
    groups = {}
    excluded = []
    for row in evidence:
        value = validate(row)
        if any(row[k] != target[k] for k in dimensions):
            reason = "different_scope_or_measurement"
        elif resolve(row["name"], assets, aliases) != site:
            reason = "unresolved_or_different_site"
        elif (row.get("independent") is not True or
              normalize(row["origin"]) == normalize(target["origin"]) or
              row["reference"].strip() == target["reference"].strip()):
            reason = "independence_unconfirmed"
        else:
            group = groups.setdefault(normalize(row["origin"]), {})
            group.setdefault(value, set()).add(row["reference"])
            continue
        excluded.append([row["reference"], reason])
    results = {}
    for origin, values in groups.items():
        status = "inconsistent_origin" if len(values) > 1 else (
            "agrees" if expected in values else "differs")
        results[origin] = {"value": str(next(iter(values))) if len(values) == 1 else None, "status": status, "references": sorted(set.union(*values.values()))}
    return {"asset_id": site, "origins": results, "excluded": excluded,
            "agreeing_origins": sum(x["status"] == "agrees" for x in results.values())}


if __name__ == "__main__":
    import csv
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path)
    parser.add_argument("--assets", type=Path, default=Path("data/datacenter_assets.csv"))
    args = parser.parse_args()
    with args.assets.open(encoding="utf-8-sig", newline="") as stream:
        catalog = list(csv.DictReader(stream))
    print(json.dumps(assess(assets=catalog, **json.loads(args.review.read_bytes())), indent=2))
