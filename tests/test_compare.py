import pytest
from provenance.compare import compare_records, capacity_bridge

def row(key, value):
    return {"asset_id": key, "current_h100e": value}

def test_bridge():
    before = [row("a", 100), row("b", 20), row("c", None), row("d", 10)]
    after = [row("a", 120), row("c", 30), row("d", None), row("e", 50)]
    result = capacity_bridge(before, after)
    assert result["before_known_total"] == 130
    assert result["after_known_total"] == 200
    assert result["components"] == dict(added_records=50, removed_records=-20,
        revised_known_capacity=20, newly_known_capacity=30, no_longer_known_capacity=-10)
    assert sum(result["components"].values()) == result["net_change"] == 70
    assert result["before_unknown_count"] == result["after_unknown_count"] == 1

def test_composite_key_and_changed_fields():
    before = [{"id":"a","date":"1","value":1},{"id":"a","date":"2","value":2}]
    after = [before[1], dict(before[0], value=3)]
    changes = compare_records(before, after, keys=("id","date"))
    assert len(changes) == 1
    assert changes[0]["fields"] == ["value"]

def test_order_invariance():
    rows = [row("a", 1), row("b", 2)]
    assert compare_records(rows, reversed(rows), keys=("asset_id",)) == []

def test_duplicate_key():
    with pytest.raises(ValueError):
        capacity_bridge([row("a", 1), row("a", 2)], [])

@pytest.mark.parametrize("value", ["bad", "NaN", "Infinity", -1])
def test_invalid_capacity_even_if_unchanged(value):
    with pytest.raises(ValueError):
        capacity_bridge([row("a", value)], [row("a", value)])

def test_missing_not_zero():
    result = capacity_bridge([row("a", None)], [row("a", 0)])
    assert result["net_change"] == 0
    assert result["before_unknown_count"] == 1
    assert result["after_unknown_count"] == 0
