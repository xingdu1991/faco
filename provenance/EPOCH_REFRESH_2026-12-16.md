# Controlled Epoch AI refresh — 2026-12-16

**Status: staging audit only; public redistribution and refreshed deployment blocked.** This PR adds metadata and synthetic-test tooling, not new raw or derived datasets. The baseline is the immutable Git revision `442d6554beb92ea6120881154c8a3829f5f618ba` (asset snapshot `20261214T185714973009Z`). No source registry retrieval dates are advanced because FACO has not ingested the candidate.

## Evidence and scope

See [machine-readable audit](epoch_refresh_2026-12-16.json) for SHA-256 fingerprints of five downloaded CSVs, byte sizes, row counts, observed HTTP ETags, source dates and the exact baseline asset SHA-256. ETags are opaque HTTP metadata, not asserted cryptographic hashes. The download URLs and dates came from the official pages; no dataset version identifier was published on those listings. Retrieval date is not an effective event date. No raw archive is checked in, and the GPU/model baseline retrieval dates are undocumented. A missing baseline hash is unknown, not equal or different.

- [AI Data Centers](https://epoch.ai/data/ai-data-centers): the main CSV, timelines, chip quantities and bundle are listed as Dec 14. [Official changes](https://epoch.ai/data/ai-data-centers/updates) identifies the Meta Prometheus update that day as a revision. Comparing exact Git baseline asset bytes with current upstream centers by exact unique name matches all 101 entries, with one changed known value in each of current H100e and IT power, both at Meta Prometheus. This is a source revision, not evidence of new physical capacity; the reported projections are forecast revisions. This comparison covers only the selected shared fields, not the complete raw file, projected timelines, chip details or identity continuity. The site's narrative coverage date changing to Dec 16 is not a new download.
- [GPU Clusters](https://epoch.ai/data/gpu-clusters-documentation/downloads): processed CSV listed updated Dec 16, later than the previously monitored Dec 15 listing. Current file successfully downloaded and hashed. Without prior raw bytes or a versioned change log, neither exact content delta nor its cause is verified.
- [AI Models](https://epoch.ai/data/ai-models): no newer download date than Dec 11 (all and large-scale variants). Notable Dec 9 and frontier Nov 16. Only the all-model CSV was downloaded. Date evidence does not establish byte equality.

The three core data-center CSVs, processed GPU clusters CSV and all-model CSV are fingerprinted; other variants, ZIP packaging, raw unfiltered GPU clusters and ancillary chip/cooling tables were not downloaded. Do not infer their hashes or unchanged content.

## Reproduce locally

Keep authorized candidate and historical raw files outside any public checkout. No URLs are fetched by the audit command and no files are written; only summary metadata is printed.

```bash
python -m provenance.refresh_audit data/datacenter_assets.csv /private/candidate/data_centers.csv --centers-derived
python -m provenance.refresh_audit /private/baseline/FILE.csv /private/candidate/FILE.csv --keys 'STABLE KEY COLUMN'
python -m pytest -q
```

For the second command, select and validate unique stable keys from the actual upstream schema; do not assume names are durable identifiers. Missing/duplicate keys fail closed. Byte changes with identical parsed keyed records and schema are serialization-only; changed records/schema require human review, not automatic inference of physical events. The data-center projection comparison tolerates decimal formatting differences up to 0.000001 and reports missing transitions separately. Synthetic tests cover unchanged files, changed serialization, content and schema edits, invalid input, projection comparisons and evidence-based classification.

## Required before a real refresh/redeployment

- [ ] Recover authorized historical source files, source timestamps and checksums; if unavailable, explicitly keep raw-to-raw comparison unavailable. Retain hashes and authorized archives durably.
- [ ] Resolve the dataset-specific release gate in [DATA_LICENSE.md](../DATA_LICENSE.md) and [DATA_SOURCES.md](../DATA_SOURCES.md); review third-party material and derived artifact rights.
- [ ] Locate or recover the actual external ingestion/normalization pipeline (not present in this repository); pin its revision, parameters, environment and source file hashes.
- [ ] Regenerate assets, histories, observations, matches, relationships, dependencies, forecasts and lab/country/global summaries in a private staging directory. No raw or regenerated artifacts should be pushed publicly while rights remain pending.
- [ ] Build manifests with `provenance.snapshot`; compare authorized archives with `provenance.report` and explain observed differences, including source/forecast revisions separately from physical change.
- [ ] Run full CI, data integrity and nine-page dashboard validation against the revised staged output; check evidence and manifest identity, attribution, exports, and totals. Retain test evidence.
- [ ] Obtain explicit owner approval and clearance before merging the actual data update, tagging, publishing or redeploying. This PR has no deploy step.

Evidence-based categories: source revision, forecast revision, source-reported buildout (not independent physical verification), newly observed/added record, independent physical change only if independently evidenced, unclassified for date-only or unknown cases.
