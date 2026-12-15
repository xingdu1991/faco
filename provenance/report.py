"""Compare two archived local analytical snapshots."""
import argparse
import csv
import io
import hashlib
import json
from pathlib import Path
from decimal import Decimal
from provenance.snapshot import build_manifest
from provenance.compare import compare_records, capacity_bridge
from provenance.identity import project_relationships


def verified_rows(directory, manifest, name):
    entry = next((a for a in manifest["artifacts"] if a["path"] == name), None)
    if entry is None:
        raise ValueError(f"Missing manifest entry: {name}")
    raw = (directory / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError(f"Hash mismatch: {name}")
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))


def load_archive(directory, manifest_path):
    directory = Path(directory)
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if build_manifest(directory) != manifest:
        raise ValueError("Archive does not match manifest")
    assets = verified_rows(directory, manifest, "datacenter_assets.csv")
    relations = verified_rows(directory, manifest, "datacenter_relationships.csv")
    projected = project_relationships(relations)
    relationships = [
        dict(claim_id=r.claim.claim_id, asset_id=r.claim.subject_id,
             role=r.claim.predicate, organization=r.claim.value,
             reported_confidence=r.reported_confidence,
             valid_from=r.claim.valid_from.isoformat() if r.claim.valid_from else None,
             valid_to=r.claim.valid_to.isoformat() if r.claim.valid_to else None)
        for r in projected
    ]
    if build_manifest(directory) != manifest:
        raise ValueError("Archive changed during comparison")
    return manifest["snapshot_id"], assets, relationships


def compare_archives(before_dir, before_manifest, after_dir, after_manifest):
    old_id, old_assets, old_rel = load_archive(before_dir, before_manifest)
    new_id, new_assets, new_rel = load_archive(after_dir, after_manifest)
    # Snapshot bookkeeping alone is not a substantive revision.
    def substantive(rows):
        return [{k:v for k,v in row.items() if k != "snapshot_id"} for row in rows]
    return {
        "schema_version": 1,
        "before_snapshot_id": old_id,
        "after_snapshot_id": new_id,
        "interpretation": "Reported record changes, not verified physical events",
        "asset_changes": compare_records(substantive(old_assets), substantive(new_assets), keys=("asset_id",)),
        "relationship_changes": compare_records(old_rel, new_rel, keys=("claim_id",)),
        "reported_capacity_bridge": capacity_bridge(old_assets, new_assets),
    }


def json_default(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(type(value).__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("before-dir", "before-manifest", "after-dir", "after-manifest", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    report = compare_archives(args.before_dir,args.before_manifest,args.after_dir,args.after_manifest)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report,stream,indent=2,sort_keys=True,default=json_default)
        stream.write("\n")


if __name__ == "__main__":
    main()
