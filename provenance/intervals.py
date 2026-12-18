"""Descriptive overlap of reviewed, comparable closed intervals."""
from decimal import Decimal, InvalidOperation
from itertools import combinations

from provenance.corroboration import assess, normalize


def bounds(row):
    if "interval" not in row:
        return None
    pair = row["interval"]
    if not isinstance(pair, list) or len(pair) != 2:
        raise ValueError("Expected [lower, upper]")
    try:
        lo, hi = (Decimal(str(x)) for x in pair)
    except InvalidOperation as exc:
        raise ValueError("Invalid endpoint") from exc
    if not (lo.is_finite() and hi.is_finite() and 0 <= lo <= Decimal(str(row["value"])) <= hi):
        raise ValueError("Require finite nonnegative bounds containing the estimate")
    return lo, hi


def reconcile(target, rows, assets, aliases, comparison):
    groups = {normalize(target["origin"]): [target]}
    for row in rows:
        if assess(target, [row], assets, aliases)["origins"]:
            groups.setdefault(normalize(row["origin"]), []).append(row)
    nodes, omitted = {}, {}
    for key, records in sorted(groups.items()):
        ranges = {bounds(r) for r in records}
        if (comparison["origins"].get(key, {}).get("status") == "inconsistent_origin"
                or len(ranges) > 1):
            omitted[key] = "inconsistent_or_incomplete_origin"
        elif None in ranges:
            omitted[key] = "missing_interval"
        else:
            nodes[key] = ranges.pop()

    def intersection(keys):
        left = max(nodes[k][0] for k in keys)
        right = min(nodes[k][1] for k in keys)
        return [str(left), str(right)] if left <= right else None

    edges, conflicts = [], []
    for pair in combinations(nodes, 2):
        overlap = intersection(pair)
        if overlap is None:
            conflicts.append(list(pair))
        else:
            edges.append({"origins": list(pair), "intersection": overlap})
    # Each maximal overlap contains the largest lower endpoint of its members.
    candidates = {frozenset(k for k, (a, b) in nodes.items() if a <= x <= b)
                  for x, _ in nodes.values()}
    maximal = sorted(sorted(s) for s in candidates if len(s) > 1
                     and not any(s < other for other in candidates))
    common = intersection(nodes) if len(nodes) >= 2 else None
    if conflicts:
        state = "global_conflict"
    elif len(nodes) < 2 or omitted:
        state = "insufficient_intervals"
    else:
        state = "common_overlap"
    return {"state": state, "omitted": omitted,
            "nodes": {k: list(map(str, v)) for k, v in nodes.items()},
            "edges": edges, "conflicts": conflicts,
            "available_intersection": common,
            "maximal_groups": [{"origins": group, "intersection": intersection(group)}
                               for group in maximal]}
