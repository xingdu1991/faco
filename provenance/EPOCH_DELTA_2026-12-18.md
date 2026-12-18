# Epoch AI download comparison

Captured December 18 at 07:06 UTC (December 17 at 23:06 Pacific). Compare the [audit metadata](epoch_delta_2026-12-18.json) with the [December 16 baseline](epoch_refresh_2026-12-16.json). The earlier Prometheus revision remains outside this delta.

- [AI Models](https://epoch.ai/data/ai-models) lists All Models on December 18. SHA-256 changed and the parsed record count rose from 3,738 to 3,741. All current records parsed with 58 fields. The prior raw file was unavailable. Additions, removals and edits cannot be separated. Notable, large-scale and frontier listings show December 17 and were not downloaded separately.
- [Processed GPU clusters](https://epoch.ai/data/gpu-clusters-documentation/downloads) shows December 18. Its 482-row CSV matches the December 16 digest exactly.
- [Data centers](https://epoch.ai/data/ai-data-centers) lists December 14 for centers, timelines and chip quantities. All three digests match.

## Private follow-up

Recover the previous All Models CSV and verify its hash before keyed comparison. Confirm the selection rules used for FACO training observations. Refresh ingestion privately and regenerate affected summaries, then validate model identities, training compute and dashboard filters. Require attribution and redistribution clearance and owner approval before releasing updated data or redeploying. This audit leaves the production snapshot unchanged.
