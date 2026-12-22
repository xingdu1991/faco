# Epoch AI refresh qualification — December 21, 2026 (Pacific)

**Actionable source/production projection differences verified. No production ingestion or deployment.** Downloads were retrieved shortly after 06:19 UTC on December 22 (December 21 Pacific). The [audit metadata](epoch_delta_2026-12-21.json) compares the December 18 fingerprints with fresh CSVs and exact Git-base derived artifacts. The previous raw files remain unavailable, so old-to-new raw keyed edits cannot be enumerated. A second download matched the first digest for centers, timelines and all models.

| Dataset | Previous → current rows | Download evidence |
|---|---:|---|
| Centers | 101 → 101 | Different SHA-256 despite Dec 14 listing |
| Timelines | 625 → 625 | Different SHA-256 despite Dec 14 listing |
| Chip quantities | 276 → 276 | Identical SHA-256 |
| Processed GPU clusters | 482 → 482 | Identical SHA-256 |
| All models | 3,741 → 3,746 | Different SHA-256 and parsed record count |
| Notable / frontier / large-scale models | unknown → 1,119 / 138 / 542 | First byte fingerprints; no historical comparison |

The official [data center downloads](https://epoch.ai/data/data-centers-documentation/downloads) and [updates](https://epoch.ai/data/ai-data-centers/updates) still show December 14 for core datasets and the latest listed change. The official [model downloads](https://epoch.ai/data/ai-models-documentation/downloads) list December 21 for notable and all models, December 17 for the other two. The [GPU downloads](https://epoch.ai/data/gpu-clusters-documentation/downloads) provide the processed CSV but no per-file date in the observed download listing. Ancillary chip sales/cooling tables and raw GPU clusters are outside the comparison.

## FACO impact

- Assets: all 101 exact names match; two current compute and two IT power values differ from the production projection (Meta Prometheus, previously documented; Huawei Horinger, additional discrepancy). These are source estimate differences, not independent evidence of installed capacity or an event date. No name mismatch or missing transition.
- Classified history: all 621 exact site/date keys match. Eleven matched values differ for each of H100 equivalents, IT power, total power and buildings operational (all Meta Prometheus); eight construction-status strings differ. Four source keys lack a derived counterpart. Source-only keys and differences are not necessarily new changes since December 18 or eligible for ingestion.
- Training observations: all 760 exact model/organization/publication-date identities match; no existing training FLOP value or training-compute note differs under the audit comparison; no missing candidate compute. Two unique source records have positive training compute and publication dates later than the latest served training observation (November 5): Mistral 5 Flash Preview and Mistral 5 Nano Preview. These are refresh candidates, not an approved ingestion list. One duplicate source identity group and 77 incomplete identity rows outside the matched cohort require handling under explicit inclusion rules.
- All-model record counts changed, with a net five more rows since the December 18 audit (net eight since December 16). The old raw file is needed to distinguish additions, removals and revisions. Last-modified timestamps alone are not field-level evidence.

## Reproduce privately

Use authorized raw inputs outside the public checkout. These commands write no data and return aggregate metadata only.

```bash
python -m provenance.refresh_audit data/datacenter_assets.csv /private/candidate/data_centers.csv --centers-derived
python -m provenance.refresh_audit data/datacenter_history_classified.csv /private/candidate/data_center_timelines.csv --timelines-derived
python -m provenance.refresh_audit data/observations.csv /private/candidate/all_ai_models.csv --models-derived
python -m pytest -q
```

Exact name/site/date/model/organization keys are provisional identity projections rather than authoritative upstream IDs. Numeric tolerances are recorded in the JSON. The model comparison explicitly refuses ambiguous matches to served observations; unmatched source rows are not assumed to qualify for FACO. These comparisons neither recover the original ingestion code nor establish exact old raw-file field deltas.

## Release disposition

A controlled refresh is warranted for asset and timeline estimates and model coverage. Recover the original normalization/forecast pipeline, stage and validate regenerated tables privately, preserve source lineage and verify redistribution and attribution under [DATA_LICENSE.md](../DATA_LICENSE.md) and [DATA_SOURCES.md](../DATA_SOURCES.md). Follow the [December 16 staging checklist](EPOCH_REFRESH_2026-12-16.md), including full CI and nine-page dashboard checks before any owner-approved production refresh. This code-only audit adds no raw CSVs, source registry advances, production data, forecast changes, or deployment step.
