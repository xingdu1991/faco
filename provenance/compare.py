"""Compare reported records, not inferred physical events."""
from decimal import Decimal, InvalidOperation


def compare_records(before, after, *, keys):
    """Compare dictionaries using stable composite keys; preserve changed fields."""
    keys = tuple(keys)
    if not keys or len(set(keys)) != len(keys):
        raise ValueError("Unique key fields required")
    def index(rows):
        result = {}
        for row in rows:
            key = tuple(row[k] for k in keys)
            if any(v is None or str(v).strip() == "" for v in key) or key in result:
                raise ValueError("Missing or duplicate record key")
            result[key] = dict(row)
        return result
    old, new = index(before), index(after)
    changes = []
    for key in sorted(old.keys() | new.keys(), key=repr):
        a, b = old.get(key), new.get(key)
        if a is None or b is None:
            changes.append({"key": key, "kind": "added" if a is None else "removed", "before": a, "after": b})
        elif a != b:
            fields = sorted(k for k in a.keys() | b.keys()
                            if k not in a or k not in b or a[k] != b[k])
            changes.append({"key": key, "kind": "revised", "fields": fields, "before": a, "after": b})
    return changes


def capacity_bridge(before, after, *, key="asset_id", field="current_h100e"):
    """Reconcile known reported totals; missing capacity is not zero."""
    before, after = list(before), list(after)
    def capacity(row):
        if row is None:
            return None
        value = row[field]
        if value is None or value == "":
            return None
        try:
            number = Decimal(str(value))
        except InvalidOperation as exc:
            raise ValueError("Invalid capacity") from exc
        if not number.is_finite() or number < 0:
            raise ValueError("Invalid capacity")
        return number
    changes = compare_records(before, after, keys=(key,))
    buckets = dict.fromkeys(("added_records", "removed_records", "revised_known_capacity",
                             "newly_known_capacity", "no_longer_known_capacity"), Decimal(0))
    for change in changes:
        a, b = capacity(change["before"]), capacity(change["after"])
        if change["kind"] == "added":
            buckets["added_records"] += b or Decimal(0)
        elif change["kind"] == "removed":
            buckets["removed_records"] -= a or Decimal(0)
        elif a is None and b is not None:
            buckets["newly_known_capacity"] += b
        elif b is None and a is not None:
            buckets["no_longer_known_capacity"] -= a
        elif a is not None and b is not None:
            buckets["revised_known_capacity"] += b - a
    def total(rows):
        values = [capacity(r) for r in rows]
        return sum((v for v in values if v is not None), Decimal(0)), sum(v is None for v in values)
    old, old_missing = total(before)
    new, new_missing = total(after)
    return {"before_known_total": old, "after_known_total": new,
            "before_unknown_count": old_missing, "after_unknown_count": new_missing,
            "net_change": new - old, "components": buckets}
