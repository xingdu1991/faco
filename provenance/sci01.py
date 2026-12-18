"""Offline, stratified SCI-01 evaluation of paired, held-out capacity estimates."""
import argparse
import hashlib
import json
import math
from datetime import date
from pathlib import Path
from statistics import mean

TIERS = {"G1": "core", "G2": "extended", "G3": "robustness"}


def identity(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing identifier")
    return " ".join(value.casefold().split())


def ids(values):
    if not isinstance(values, list):
        raise ValueError("Expected identifier list")
    return {identity(x) for x in values}


def amount(value):
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
        raise ValueError("Expected finite nonnegative H100e")
    return value


def metrics(rows):
    result = {"n": len(rows)}
    for method in ("faco", "epoch"):
        errors = [r[method] - r["reference"] for r in rows]
        result[method] = {"mae": mean(map(abs, errors)) if rows else None,
                          "bias": mean(errors) if rows else None}
    result["mae_delta_faco_minus_epoch"] = (
        result["faco"]["mae"] - result["epoch"]["mae"] if rows else None)
    available = [r for r in rows if r.get("interval90") is not None]
    hits, widths = 0, []
    for row in available:
        pair = row["interval90"]
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("Expected a lower and upper bound")
        low, high = map(amount, pair)
        if not low <= row["faco"] <= high:
            raise ValueError("FACO median outside interval")
        hits += low <= row["reference"] <= high
        widths.append(high - low)
    result["interval90"] = {"n": len(widths), "hits": hits, "missing": len(rows) - len(widths),
                            "picp": hits / len(widths) if widths else None,
                            "mpiw": mean(widths) if widths else None}
    return result


def evaluate(data):
    if data["unit"] != "H100e" or not isinstance(data["cases"], list):
        raise ValueError("Expected H100e cases")
    freeze = date.fromisoformat(data["freeze"])
    identity(data["model_revision"])
    development = ids(data["development_sites"])
    inputs = ids(data["development_origins"])
    labels, seen = set(), set()
    groups = {g: [] for g in TIERS}
    excluded = {"G4": 0, "G5": 0}
    for row in data["cases"]:
        site = identity(row["site_id"])
        if site in seen:
            raise ValueError("Duplicate site")
        seen.add(site)
        grade = row["grade"]
        identity(row["grade_reason"])
        if grade in excluded:
            excluded[grade] += 1
            continue
        if grade not in groups or site in development:
            raise ValueError("Invalid grade or development site leakage")
        cutoff = date.fromisoformat(row["cutoff"])
        if not freeze <= cutoff < date.fromisoformat(row["reference_available"]):
            raise ValueError("Freeze or reference leakage")
        if date.fromisoformat(row["effective_date"]) != cutoff:
            raise ValueError("Current capacity review requires same-day effective date")
        if date.fromisoformat(row["faco_available"]) < freeze:
            raise ValueError("Prediction precedes frozen model")
        for method in ("faco", "epoch"):
            if date.fromisoformat(row[method + "_available"]) > cutoff:
                raise ValueError("Late prediction")
            origins = ids(row[method + "_origins"])
            if not origins:
                raise ValueError("Missing input lineage")
            inputs.update(origins)
            amount(row[method])
        refs = ids(row["reference_origins"])
        if not refs or (grade == "G3" and len(refs) < 2):
            raise ValueError("Insufficient reference origins")
        labels.update(refs)
        if row["independence_reviewed"] is not True or row["scope_matched"] is not True:
            raise ValueError("Unreviewed reference or scope")
        amount(row["reference"])
        groups[grade].append(row)
    if inputs & labels:
        raise ValueError("Shared origin across inputs and reference labels")
    return {"protocol": "SCI-01-v1", "unit": "H100e", "model_revision": data["model_revision"],
            "freeze": data["freeze"], "exploratory_only": excluded,
            "tiers": {g: {"role": TIERS[g], **metrics(rows)} for g, rows in groups.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    raw = parser.parse_args().input.read_bytes()
    report = evaluate(json.loads(raw))
    report["input_sha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(report, indent=2, allow_nan=False))
