"""Inventory local analytical artifacts, not upstream raw snapshots."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def build_manifest(data_dir):
    data_dir = Path(data_dir)
    artifacts = []
    for path in sorted(data_dir.iterdir()):
        if not path.is_file() or path.suffix not in {".csv", ".graphml"}:
            continue
        raw = path.read_bytes()
        entry = {
            "path": path.name,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "size_bytes": len(raw),
            "lineage_status": "unverified",
        }
        if path.suffix == ".csv":
            with path.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.reader(stream)
                entry["columns"] = next(reader, [])
                entry["row_count"] = sum(1 for row in reader if row)
        artifacts.append(entry)
    if not artifacts:
        raise ValueError("No analytical artifacts found")
    canonical = json.dumps(artifacts, sort_keys=True, separators=(",", ":"))
    return {
        "schema_version": 1,
        "snapshot_kind": "local_analytical_artifacts",
        "snapshot_id": hashlib.sha256(canonical.encode()).hexdigest(),
        "artifacts": artifacts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    manifest = build_manifest(args.data_dir)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / (manifest["snapshot_id"] + ".json")
    payload = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if output.exists():
        if output.read_text(encoding="utf-8") != payload:
            raise ValueError("Existing manifest differs; refusing overwrite")
    else:
        with output.open("x", encoding="utf-8") as stream:
            stream.write(payload)
    print(output)


if __name__ == "__main__":
    main()
