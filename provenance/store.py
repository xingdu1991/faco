"""SQLite foundation for persisted legacy relationship observations."""
import csv
import json
import sqlite3
import hashlib
from dataclasses import asdict
from pathlib import Path
from provenance.identity import project_relationships
from provenance.snapshot import build_manifest

SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
    snapshot_id TEXT PRIMARY KEY,
    manifest_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    subject_id TEXT NOT NULL,
    predicate TEXT NOT NULL,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS legacy_relationships (
    claim_id TEXT NOT NULL REFERENCES claims(claim_id),
    snapshot_id TEXT NOT NULL REFERENCES snapshots(snapshot_id),
    legacy_snapshot_id TEXT NOT NULL,
    reported_confidence TEXT NOT NULL CHECK(reported_confidence IN ('confident','likely','speculative','unknown')),
    valid_from TEXT,
    valid_to TEXT,
    verification_status TEXT NOT NULL CHECK(verification_status = 'not_established'),
    PRIMARY KEY(claim_id, snapshot_id, legacy_snapshot_id)
);
"""

def open_store(path):
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn

def insert_exact(conn, table, columns, values, key_columns):
    # Table and column names are internal constants, not user input.
    marks = ",".join("?" for _ in values)
    conn.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({marks}) ON CONFLICT DO NOTHING", values)
    where = " AND ".join(f"{k}=?" for k in key_columns)
    keys = tuple(values[columns.index(k)] for k in key_columns)
    existing = conn.execute(f"SELECT {','.join(columns)} FROM {table} WHERE {where}", keys).fetchone()
    if existing != tuple(values):
        raise ValueError(f"Conflicting immutable record in {table}")

def import_snapshot(conn, data_dir):
    """Register actual local inputs and project relationships in one transaction."""
    data_dir = Path(data_dir)
    manifest = build_manifest(data_dir)
    raw = (data_dir / "datacenter_relationships.csv").read_bytes()
    entry = next(a for a in manifest["artifacts"] if a["path"] == "datacenter_relationships.csv")
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError("Relationship input changed during import")
    import io
    rows = project_relationships(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    if build_manifest(data_dir) != manifest:
        raise ValueError("Snapshot changed during import")
    sid = manifest["snapshot_id"]
    with conn:
        insert_exact(conn, "snapshots", ("snapshot_id","manifest_json"),
                     (sid,json.dumps(manifest,sort_keys=True)), ("snapshot_id",))
        for row in rows:
            c = row.claim
            insert_exact(conn,"claims",("claim_id","subject_id","predicate","value"),
                         (c.claim_id,c.subject_id,c.predicate,c.value),("claim_id",))
            insert_exact(conn,"legacy_relationships",
                         ("claim_id","snapshot_id","legacy_snapshot_id","reported_confidence","valid_from","valid_to","verification_status"),
                         (c.claim_id,sid,row.legacy_snapshot_id,row.reported_confidence,
                          c.valid_from.isoformat() if c.valid_from else None,
                          c.valid_to.isoformat() if c.valid_to else None,row.verification_status),
                         ("claim_id","snapshot_id","legacy_snapshot_id"))
    return sid

def relationships_for_asset(conn, asset_id, snapshot_id):
    return conn.execute("""
        SELECT c.claim_id,c.predicate,c.value,r.reported_confidence,r.verification_status,r.legacy_snapshot_id
        FROM claims c JOIN legacy_relationships r USING(claim_id)
        WHERE c.subject_id=? AND r.snapshot_id=?
        ORDER BY c.claim_id,r.legacy_snapshot_id
    """,(asset_id,snapshot_id)).fetchall()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[1]/"data")
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    conn = open_store(args.db)
    try:
        print(import_snapshot(conn,args.data_dir))
    finally:
        conn.close()
