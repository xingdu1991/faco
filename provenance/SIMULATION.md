# Conditional capacity scenarios

Run from the root on Python 3.12 with `python -m provenance.simulation provenance/synthetic_power.json --seed 42 --draws 100000`. The example is synthetic. Preserve the config, input fingerprint, code revision, Python version, seed and draw count. Keep real inputs and outputs private.

For a homogeneous fleet multiply IT MW by 1,000,000 and the accelerator share of IT power, divide by watts per accelerator and multiply by H100 equivalents per accelerator. Align numerator and denominator on the same power basis, time and scope. Facility load includes overhead and cannot be substituted directly. This simplification excludes mixed fleets and idle capacity adjustments.

Choose independent_triangular explicitly for exploratory [low, most likely, high] assumptions. A fixed input repeats one value. Hardware efficiency and power may be dependent. Use joint_empirical for equally weighted matched observations, for example the following synthetic inputs under the inputs key:

```json
[{"it_mw":1,"gpu_share":0.5,"watts_per_gpu":500,"h100e_per_gpu":1},
 {"it_mw":2,"gpu_share":0.5,"watts_per_gpu":1000,"h100e_per_gpu":1}]
```

Resampling intact rows preserves observed dependencies but cannot discover unseen tails. Both example rows imply 1000 H100e. Independent column draws could create 500 or 2000. Neither mode derives distributions from evidence scores or interval intersections.

P5, P50 and P95 use nearest ranks. The central 90% describes the simulated draws conditional on assumptions. It carries no empirical coverage guarantee. No evidence pooling, production write or review status change occurs.

Before real use, preregister a reference measurement and acceptable coverage and width criteria. Split by site and time, exclude shared-origin leakage, compare held-out coverage, median error and interval width by hardware class, and test sensitivity to dependence and seed. Record sample size and uncertainty of coverage. Keep uncalibrated status until independent validation is reviewed.
