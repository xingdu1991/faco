"""Offline conditional H100e scenarios for one homogeneous accelerator fleet."""
import argparse
import hashlib
import json
import math
import random
from pathlib import Path

FIELDS = ("it_mw", "gpu_share", "watts_per_gpu", "h100e_per_gpu")


def number(x):
    if type(x) not in (int, float) or not math.isfinite(x) or x <= 0:
        raise ValueError("Expected a finite positive number")
    return x


def capacity(it_mw, gpu_share, watts_per_gpu, h100e_per_gpu):
    for x in (it_mw, gpu_share, watts_per_gpu, h100e_per_gpu):
        number(x)
    if gpu_share > 1:
        raise ValueError("gpu_share must be a fraction")
    return number(it_mw * 1e6 * gpu_share / watts_per_gpu * h100e_per_gpu)


def simulate(config, *, seed, draws=100000):
    if type(seed) is not int or type(draws) is not int or not 1 <= draws <= 1000000:
        raise ValueError("Require integer seed and 1 to 1000000 draws")
    if not isinstance(config.get("assumptions"), str) or not config["assumptions"].strip():
        raise ValueError("Document input assumptions and dependence")
    if set(config) != {"mode", "assumptions", "inputs"}:
        raise ValueError("Unexpected configuration keys")
    rng = random.Random(seed)
    inputs = config["inputs"]
    mode = config["mode"]
    if mode == "independent_triangular":
        if not isinstance(inputs, dict) or set(inputs) != set(FIELDS):
            raise ValueError("Expected four input triples")
        params = []
        for key in FIELDS:
            triple = inputs[key]
            if not isinstance(triple, list) or len(triple) != 3:
                raise ValueError("Expected [low, mode, high]")
            low, peak, high = map(number, triple)
            if not low <= peak <= high or (key == "gpu_share" and high > 1):
                raise ValueError("Invalid triangular bounds")
            params.append((low, high, peak))
        samples = [capacity(*(rng.triangular(*p) for p in params)) for _ in range(draws)]
    elif mode == "joint_empirical":
        if not isinstance(inputs, list) or not inputs:
            raise ValueError("Expected paired observations")
        values = []
        for row in inputs:
            if not isinstance(row, dict) or set(row) != set(FIELDS):
                raise ValueError("Invalid paired observation")
            values.append(capacity(**row))
        samples = rng.choices(values, k=draws)
    else:
        raise ValueError("Choose an explicit dependence model")
    samples.sort()
    digest = hashlib.sha256(json.dumps(config, sort_keys=True, allow_nan=False,
                                      separators=(",", ":")).encode()).hexdigest()
    return {"model": "homogeneous_power_v1", "status": "uncalibrated_scenario",
            "mode": mode, "seed": seed, "draws": draws, "input_sha256": digest,
            "assumptions": config["assumptions"],
            "scenario_h100e": {f"p{p}": samples[(p * draws - 1) // 100] for p in (5, 50, 95)},
            "combined_estimate": None, "uncertainty_interval": None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--draws", type=int, default=100000)
    args = parser.parse_args()
    print(json.dumps(simulate(json.loads(args.config.read_bytes()), seed=args.seed,
                              draws=args.draws), indent=2, allow_nan=False))
