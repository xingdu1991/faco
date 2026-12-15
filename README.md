# FACO — Frontier AI Compute Observatory

Public Research Preview v0.6.5; technical hardening in development.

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

GitHub Actions runs the suite on pull requests and pushes to main. Review passing checks before merging. Tests cover dataset integrity, application smoke tests, numeric validation and forecast scenarios; coverage is not exhaustive.

## Architecture

- `app.py`: Streamlit navigation, registry, laboratory intelligence, historical growth and training compute.
- `graph_explorer.py`: dependency graph exploration.
- `forecast_dashboard.py`: scenario controls and forecast presentation.
- `forecast_scenario.py`: site-level adjustment, aggregation and geographic concentration.
- `data_validation.py`: numeric validation.
- `data/`: source-derived snapshot and analytical tables.
- `tests/`: regression tests.

## Interpretation

H100 equivalents are normalized hardware capacity estimates, not physical chip counts, utilization or training FLOP. Associated site capacity is not allocated compute and must not be summed across laboratories.

Evidence scenarios: Strict includes confident relationships; Moderate (default) adds likely relationships; Inclusive adds speculative and unknown relationships. These are source confidence categories, not calibrated probabilities.

Forecasts scale net site-level capacity change from baseline and apply a uniform delay to the source capacity curve. Global and country totals, geographic HHI and project contributions use the adjusted site-level records. The model excludes untracked projects and does not independently model retirements or probabilities. Historical-dated estimates are not independently verified.

## Data and publication

Source: Epoch AI data center, GPU cluster and AI model datasets. See [DATA_SOURCES.md](DATA_SOURCES.md) and [Epoch AI](https://epoch.ai/).

Do not publish until redistribution permissions and attribution are confirmed. The licensing review remains open; this documentation does not grant redistribution rights or imply endorsement.
