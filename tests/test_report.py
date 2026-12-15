import json
from pathlib import Path
import pytest
from provenance.snapshot import build_manifest
from provenance.report import compare_archives

def archive(root, capacity, confidence, label):
    root.mkdir()
    (root/"datacenter_assets.csv").write_text(
        f"asset_id,current_h100e,snapshot_id\na,{capacity},{label}\n")
    (root/"datacenter_relationships.csv").write_text(
        f"asset_id,role,organization,source_confidence,snapshot_id\na,user,Org,{confidence},{label}\n")
    manifest = root.parent/(root.name+".json")
    manifest.write_text(json.dumps(build_manifest(root)))
    return root,manifest

def test_report(tmp_path):
    before = archive(tmp_path/"old",100,"likely","s1")
    after = archive(tmp_path/"new",120,"confident","s2")
    report = compare_archives(*before,*after)
    assert report["before_snapshot_id"] != report["after_snapshot_id"]
    assert report["asset_changes"][0]["fields"] == ["current_h100e"]
    assert report["relationship_changes"][0]["fields"] == ["reported_confidence"]
    assert report["reported_capacity_bridge"]["net_change"] == 20

def test_metadata_only(tmp_path):
    before = archive(tmp_path/"old",100,"likely","s1")
    after = archive(tmp_path/"new",100,"likely","s2")
    report = compare_archives(*before,*after)
    assert report["asset_changes"] == report["relationship_changes"] == []
    assert report["reported_capacity_bridge"]["net_change"] == 0

def test_tampered_archive(tmp_path):
    before = archive(tmp_path/"old",100,"likely","s1")
    after = archive(tmp_path/"new",120,"likely","s2")
    (after[0]/"datacenter_assets.csv").write_text("tampered")
    with pytest.raises(ValueError,match="manifest"):
        compare_archives(*before,*after)

def test_actual_snapshot_self_comparison(tmp_path):
    data = Path(__file__).resolve().parents[1]/"data"
    manifest = tmp_path/"manifest.json"
    manifest.write_text(json.dumps(build_manifest(data)))
    report = compare_archives(data,manifest,data,manifest)
    assert report["asset_changes"] == report["relationship_changes"] == []
    assert report["reported_capacity_bridge"]["net_change"] == 0
