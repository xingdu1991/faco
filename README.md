# FACO — Frontier AI Compute Observatory

**v0.8.0-rc.1 — research preview; release acceptance pending.**

FACO explores source-reported frontier AI infrastructure, ownership and usage relationships, historical capacity estimates, and fixed-cohort projections. It is not an independently verified inventory or global census.

## Local setup

Python 3.12 is the tested CI environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Data paths are resolved relative to the application files, not the working directory. No source rewriting or adaptation step is required.

## Development and testing

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

GitHub Actions runs the suite on pull requests and pushes to main. Review passing checks before merging. Tests cover dataset integrity, application smoke tests, numeric validation, forecast scenarios, claim identity, temporal queries, snapshot comparisons and SQLite imports; coverage is not exhaustive. See [release acceptance](RELEASE_ACCEPTANCE.md).

## Architecture

- `app.py`: Streamlit navigation, registry, laboratory intelligence, historical growth and training compute.
- `graph_explorer.py`: dependency graph exploration.
- `forecast_dashboard.py`: scenario controls and forecast presentation.
- `forecast_scenario.py`: site-level adjustment, aggregation and geographic concentration.
- `data_validation.py`: numeric validation.
- `data/`: source-derived snapshot and analytical tables.
- `tests/`: regression tests.

## Provenance and reproducibility

- [Source registry and snapshot manifests](provenance/README.md)
- [Claim and evidence model](provenance/CLAIMS.md)
- [Temporal semantics](provenance/TEMPORAL.md)
- [Stable claim identity](provenance/IDENTITY.md)
- [SQLite storage](provenance/STORE.md)
- [Snapshot comparison reports](provenance/REPORT.md)
- [Integration and archive limitations](provenance/INTEGRATION.md)
- [December 16 Epoch AI refresh audit and staging checklist](provenance/EPOCH_REFRESH_2026-12-16.md)
- [December 21 Epoch AI source and production projection comparison](provenance/EPOCH_DELTA_2026-12-21.md)
- [Pinned private staging refresh and reconstruction limits](provenance/STAGING_REFRESH.md)

The Evidence Explorer reconstructs the current analytical snapshot in memory and queries stable relationship claims. It does not establish independent verification or host historical evidence. The SQLite CLI supports local persistent imports; the comparison CLI requires two authorized archived datasets and matching manifests.

```bash
python -m provenance.snapshot --output-dir /tmp/faco-manifests
python -m provenance.store --db /tmp/faco_provenance.db
```

Keep generated data-derived artifacts local pending licensing clearance. GitHub Actions generates revision-bound manifest metadata with limited retention; this is not a permanent archive.

## Interpretation

H100 equivalents are normalized hardware capacity estimates, not physical chip counts, utilization or training FLOP. Associated site capacity is not allocated compute and must not be summed across laboratories.

Evidence scenarios: Strict includes confident relationships; Moderate (default) adds likely relationships; Inclusive adds speculative and unknown relationships. These are source confidence categories, not calibrated probabilities.

Forecasts scale net site-level capacity change from baseline and apply a uniform delay to the source capacity curve. Global and country totals, geographic HHI and project contributions use the adjusted site-level records. The model excludes untracked projects and does not independently model retirements or probabilities. Historical-dated estimates are not independently verified.

## Data and publication

Source: Epoch AI data center, GPU cluster and AI model datasets. See [DATA_LICENSE.md](DATA_LICENSE.md), [DATA_SOURCES.md](DATA_SOURCES.md) and [Epoch AI](https://epoch.ai/).

Do not publish until redistribution permissions and attribution are confirmed. The licensing review remains open; this documentation does not grant redistribution rights or imply endorsement.
