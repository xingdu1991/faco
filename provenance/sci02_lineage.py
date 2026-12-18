"""Fail-closed lineage preflight for SCI-01; no production integration."""
from provenance.sci01 import evaluate, identity

def qualify(data, graph):
    if not isinstance(graph, list):
        raise ValueError("Expected lineage records")
    nodes = {}
    for n in graph:
        key = identity(n["id"])
        if key in nodes:
            raise ValueError("Duplicate lineage ID")
        if n.get("reviewed") is not True:
            raise ValueError("Unreviewed lineage")
        if not isinstance(n["parents"], list):
            raise ValueError("Expected parent list")
        nodes[key] = n
    memo, active = {}, set()
    def roots(key):
        key = identity(key)
        if key in active:
            raise ValueError("Lineage cycle")
        if key not in nodes:
            raise ValueError("Unknown lineage ID")
        if key in memo:
            return memo[key]
        active.add(key)
        n = nodes[key]
        parents = n["parents"]
        if parents:
            if n.get("origin") is not None:
                raise ValueError("Derived node cannot declare root origin")
            result = set().union(*(roots(p) for p in parents))
        else:
            result = {identity(n["origin"])}
        active.remove(key)
        memo[key] = result
        return result
    for key in nodes:
        roots(key)
    def expand(values):
        if not isinstance(values, list):
            raise ValueError("Expected lineage ID list")
        return sorted(set().union(*(roots(v) for v in values)))
    import copy
    prepared = copy.deepcopy(data)
    prepared["development_origins"] = expand(data["development_origins"])
    for row in prepared["cases"]:
        if row["grade"] in ("G4", "G5"):
            continue
        for field in ("faco_origins", "epoch_origins", "reference_origins"):
            row[field] = expand(row[field])
    return evaluate(prepared)
