# Fixed-cohort private refresh — December 21/22, 2026

This is a **new reconstruction**, not the recovered original ingestion pipeline. The initial repository history and saved work did not contain the original scripts (`ingest.py`, `ingest_datacenters.py`, `compute_forecast.py`). This path is deliberately scoped to the audited December 21/22 source version and December 14 analytical cohort. It is not a general replacement for identity resolution or publication clearance.

## Input and output contract

Use the [pinned plan](staging_plan_2026-12-21.json) with the five exact source CSVs and the immutable baseline `data/` from commit `f3989acb21cd35399cba0efbf171576d3be7d1af`. The official download URLs, acquisition times, and hashes are in the [December 21 audit](epoch_delta_2026-12-21.json). The five downloads were rechecked before staging and match those fingerprints.

```bash
python -m provenance.staging_refresh \
  --baseline /private/baseline/data \
  --raw /private/epoch/2026-12-21 \
  --plan provenance/staging_plan_2026-12-21.json \
  --output /private/faco-candidate-2026-12-21
```

Raw filenames: `data_centers.csv`, `data_center_timelines.csv`, `data_centers_chip_quantities.csv`, `gpu_clusters.csv`, `all_ai_models.csv`. The output parent must already exist; the output itself must not exist and must be outside the checkout and input directories. The command never downloads, writes to an existing snapshot, advances the source registry, commits, releases, or deploys. It verifies all source and baseline SHA-256 pins before and after processing, validates the original downstream replay, and generates eleven CSVs, one GraphML file, and a blocked staging report with an artifact manifest. Keep raw input and staging output private.

## Reconstruction and fail-closed boundaries

- Preserve the existing 101 stable asset IDs; exact source site names must match the entire cohort. Country normalization is limited to the verified United States alias. Owner, user, and country mappings must remain identical, or full entity/relationship reconstruction is required.
- Map the latest center values and metadata to the existing schema; retain every valid unique source site/date key and preserve missing numerical values. Reject deleted baseline timeline keys. The observation timestamp is the pinned batch's last retrieval (UTC), the cutoff its UTC calendar date, and the snapshot ID is deterministic. A past-dated timeline record is not independently verified physical growth; time classification is calendar-based, including old forecasts whose dates have passed.
- Rebuild lifecycle summaries and fixed-cohort month-end forecasts using the latest non-missing future H100e milestone on or before each forecast date, otherwise the source-reported current estimate. Use the pinned cutoff as the first forecast date and the original future month-end horizon. Reaggregate country/global totals from site rows. No interpolation, probabilities or independent projections.
- Rebuild laboratory details and summaries from the unchanged relationship topology and source confidence categories, deduplicating sites. Capacity is associated, not allocated. Graph topology is retained with updated site capacity; match queue topology is retained only because the processed GPU source is byte-identical to the prior audit and site identities/owner/country do not change. No automated asset matching.
- Model inclusion is a **reconstructed policy**: from the earliest legacy date (2022-12-01) through candidate cutoff, require nonblank exact model/organization/date and positive finite training FLOP. Verify that the source-derived cohort up to the latest legacy model date equals the existing 760 exact identities. Refuse ambiguous qualifying identities, missing legacy identities and changed historical cohort. The two later publications qualify provisionally under this reconstructed rule. All 760 legacy model values, parsed notes and other fields match the new projection. This is not evidence the unavailable original script used that rule; a reviewer must approve new coverage.
- Numerical replay tolerance is relative 1e-9 with absolute floor 1e-6. The pipeline requires a fresh pinned plan and review if new source bytes, new site topology, GPU changes, or historical model cohort changes appear. It intentionally does not reconstruct independent evidence reviews or recover missing original raw archives.

## Validation on the pinned source

The baseline reconstruction matched 101 lifecycle rows, 5,050 site forecast rows, 650 country forecast rows, 50 global forecast rows, 171 laboratory detail rows, 78 laboratory summary rows and 19 asset-match rows, including capacity/date/basis fields and site graph capacity. Legacy derived asset metadata and its provenance remain pinned.

Candidate: 101 assets, 625 site/date history rows (four source-only keys), 762 training observations (two later qualifying models), 171 relationships, 5,050 site forecast rows, 650 country rows, 50 global rows, 101 lifecycles, 171 lab details, 78 lab summaries and 19 unchanged-topology asset matches. The baseline and candidate global source-reported capacity are 17,298,616.36 and 17,513,105.75 H100e respectively; projected 2030 year-end totals are 73,022,626.68 and 74,085,951.69 H100e. These are differences between source-derived snapshots at different cutoffs, not observed physical additions.

Two independent runs produce identical output files and manifest ID `f21f37ed05464e1e1177b9c26066dd69c0d40dd4971cbef493509748f130d89a`. The private candidate passed 55 existing integrity, app, forecast, evidence and capacity tests and direct Streamlit AppTest checks of all nine pages. The candidate is not published or deployed. The original raw baseline remains unavailable.

## Release gate

This PR only changes code, tests, source hash pins and audit documentation. It does **not** change `data/`, approve licenses, or approve the candidate for release. Retain the private archive of the pinned source and candidate to avoid repeating the missing-history problem. Review dataset-specific attribution, source/derivative redistribution and third-party material under [DATA_LICENSE.md](../DATA_LICENSE.md), and seek explicit owner approval before any merge of refreshed production data, tag or deployment.
