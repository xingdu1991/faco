# Data provenance inventory

Preliminary review of headers and initial records on 2026-12-14; not a full content or lineage audit. All artifacts remain pending release clearance.

| Artifact | Apparent lineage (verify) | Review priority |
|---|---|---|
| datacenter_assets.csv | AI Data Centers; source and calculation fields | High |
| datacenter_history_classified.csv | AI Data Centers timelines; narrative status | High |
| datacenter_lifecycle.csv | Assets and timelines; narrative evidence | High |
| observations.csv | AI Models and potentially other sources; research notes | High |
| asset_match_candidates_v2.csv | GPU Clusters and AI Data Centers; matching | Medium |
| datacenter_relationships.csv | AI Data Centers; extracted relationships | Medium |
| lab_infrastructure_details.csv | Relationships joined with assets | Medium |
| faco_dependency.graphml | Derived dependency graph; inspect attributes | Medium |
| datacenter_forecast.csv | Asset baseline and FACO projections | Medium |
| country_compute_forecast.csv | Aggregated projections | Lower |
| global_compute_forecast.csv | Aggregated projections | Lower |
| lab_infrastructure_summary.csv | Aggregated relationships and capacity | Lower |

Upstream sources: [AI Data Centers](https://epoch.ai/data/ai-data-centers), [GPU Clusters](https://epoch.ai/data/gpu-clusters), [AI Models](https://epoch.ai/data/ai-models), Epoch AI. FACO documentation records a data center snapshot retrieved 2026-12-14; other snapshot dates and exact license versions are unverified.

Before clearance, record source files and hashes, retrieval dates, transformation versions, creator credit, license links, and third-party exceptions. Inspect all narrative fields and graph attributes. Do not treat aggregate outputs as automatically exempt from attribution.
