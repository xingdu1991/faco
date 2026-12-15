import sqlite3
from pathlib import Path
import pytest
from provenance.store import open_store, import_snapshot, relationships_for_asset, insert_exact

def write_data(path, confidence="likely"):
    (path/"datacenter_relationships.csv").write_text(
        "asset_id,role,organization,source_confidence,snapshot_id\na,user,Org,"+confidence+",legacy\n")

def test_idempotent_and_history(tmp_path):
    data = tmp_path/"data"
    data.mkdir()
    write_data(data)
    db = tmp_path/"store.db"
    conn = open_store(db)
    first = import_snapshot(conn,data)
    assert import_snapshot(conn,data) == first
    write_data(data,"confident")
    second = import_snapshot(conn,data)
    assert first != second
    conn.close()
    conn = open_store(db)
    a = relationships_for_asset(conn,"a",first)
    b = relationships_for_asset(conn,"a",second)
    assert len(a) == len(b) == 1
    assert a[0][0] == b[0][0]
    assert a[0][3:5] == ("likely","not_established")
    assert b[0][3:5] == ("confident","not_established")
    conn.close()

def test_conflicting_record_rolls_back(tmp_path):
    conn = open_store(tmp_path/"store.db")
    with conn:
        insert_exact(conn,"snapshots",("snapshot_id","manifest_json"),("a","{}"),("snapshot_id",))
    with pytest.raises(ValueError), conn:
        insert_exact(conn,"snapshots",("snapshot_id","manifest_json"),("b","{}"),("snapshot_id",))
        insert_exact(conn,"snapshots",("snapshot_id","manifest_json"),("a","different"),("snapshot_id",))
    assert conn.execute("SELECT count(*) FROM snapshots").fetchone()[0] == 1
    conn.close()

def test_foreign_keys(tmp_path):
    conn = open_store(tmp_path/"store.db")
    with pytest.raises(sqlite3.IntegrityError), conn:
        conn.execute("INSERT INTO legacy_relationships VALUES (?,?,?,?,?,?,?)",("missing","missing","legacy","likely",None,None,"not_established"))
    conn.close()

def test_actual_snapshot(tmp_path):
    data = Path(__file__).resolve().parents[1]/"data"
    conn = open_store(tmp_path/"store.db")
    sid = import_snapshot(conn,data)
    assert conn.execute("SELECT count(*) FROM legacy_relationships WHERE snapshot_id=?",(sid,)).fetchone()[0] > 0
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    conn.close()
