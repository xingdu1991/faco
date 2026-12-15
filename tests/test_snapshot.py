import hashlib
import pytest
from provenance.snapshot import build_manifest


def test_snapshot_determinism(tmp_path):
    raw = b"id,value\na,10\nb,20\n"
    (tmp_path / "sample.csv").write_bytes(raw)
    first = build_manifest(tmp_path)
    assert first == build_manifest(tmp_path)
    artifact = first["artifacts"][0]
    assert artifact["sha256"] == hashlib.sha256(raw).hexdigest()
    assert artifact["row_count"] == 2
    assert artifact["columns"] == ["id", "value"]
    assert artifact["lineage_status"] == "unverified"


def test_snapshot_changes(tmp_path):
    path = tmp_path / "sample.csv"
    path.write_text("id,value\na,10\n")
    first = build_manifest(tmp_path)
    path.write_text("id,value\na,11\n")
    assert build_manifest(tmp_path)["snapshot_id"] != first["snapshot_id"]


def test_empty_snapshot(tmp_path):
    with pytest.raises(ValueError):
        build_manifest(tmp_path)
