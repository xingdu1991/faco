# SCI-02C · historical snapshot and evidence audit

Review date: 2026-12-18. **No eligible empirical cases; no performance report.**
This audit adds only source links, factual metadata, and offline checks. No source
bytes, new analytical data, or production changes are included.

## Snapshot recovery

GitHub main history, checked against the immutable trees:

| Revision | Description | Analytical files matching reviewed main |
| --- | --- | --- |
| [50883f2](https://github.com/xingdu1991/faco/commit/50883f259699e49809c10508c3b022006d3be2fe) | Oldest accessible main commit, 2026-12-15 06:29:39 UTC (Dec 14 Pacific) | 12/12 |
| [442d655](https://github.com/xingdu1991/faco/commit/442d6554beb92ea6120881154c8a3829f5f618ba) | Documented Dec 14 data-center baseline revision | 12/12 |
| [08883b4](https://github.com/xingdu1991/faco/commit/08883b48dbac64afe6e61d5ee771a578a9088c9e) | SCI-02 lineage merge, reviewed main | 12/12 |

Comparison is by path and Git blob SHA for every data/*.csv and data/*.graphml
file in those trees. All three trees have the same twelve paths and blob IDs,
including datacenter_assets.csv (bab56ab2bf6d506e58d15720cf20851db05cbf93).
These are Git blob identities, **not** upstream CSV SHA-256 fingerprints.
A query for main commits before 2026-12-14 23:59:59 UTC returned none. This
does not rule out older private/external archives, other branches or unretained
history.

The repository's Actions artifacts inventory lists 20 snapshot inventories
(the earliest created Dec 15 UTC); the workflow uploads JSON manifests with
hashes and revision metadata only, not historical source bytes or frozen
predictions. No artifact payload was downloaded in this audit. The previous
[refresh audit](EPOCH_REFRESH_2026-12-16.md) also notes that the external
ingestion pipeline and historical raw Epoch archives are not recovered.
A retrieval date, dated narrative, or a row with a historical event date is not
a dated prediction for that event. The current repository cannot establish
a qualifying archived pair preceding the candidate disclosures below.

## Candidate review

All four records remain ineligible; the source counts match public operator
reports, not independent audited, site-matched H100e reference labels.

| Record | Primary evidence and date precision | Disposition |
| --- | --- | --- |
| frontier-launch | [ORNL launch announcement](https://www.olcf.ornl.gov/2022/08/17/ornl-celebrates-launch-of-frontier-the-worlds-fastest-supercomputer/) dated 2022-08-17 (search excerpt; full page retrieval failed); [ORNL facts](https://www.ornl.gov/news/facts-about-frontier/) dated 2023-11-07 corroborate the 9,408-node / 37,632-module configuration from the same operator. | Earlier known configuration; exact observation date and historical pair absent. |
| frontier-2024 | [ORNL 2024 Operational Assessment](https://www.olcf.ornl.gov/wp-content/uploads/2024-OLCF-Operational-Assessment-Report.pdf), cover dated April 2025 (month precision only), Table C-1 (printed C-2) reports 9,856 nodes with four physical MI250X modules per node. | 39,424 modules, not 78,848 dies; report period is 2024, not an exact effective day. No qualifying pair. Same origin as launch record. |
| aurora-guide | [ALCF release to researchers](https://www.alcf.anl.gov/news/argonne-releases-aurora-exascale-supercomputer-researchers), 2025-01-28, reports 63,744 GPUs; [machine guide](https://docs.alcf.anl.gov/aurora/) is a current configuration description. | Release date is not necessarily installation completion; system rather than whole-campus scope. No qualifying pair. |
| eos-config | [NVIDIA Eos blog](https://blogs.nvidia.com/blog/eos/), 2024-02-15, clarified 2024-02-19, distinguishes the 4,608-H100 Eos from a separate 10,752-H100 system. | Do not merge or add the two configurations. Exact effective date and site mapping unresolved; no qualifying pair. |

Do not infer physical upgrades from differing counts without a matched scope
and effective date. In particular, no G1 evidence was established and source
dependence on the underlying Epoch disclosures was not resolved. No conversions
to H100e, intervals or errors were constructed. Do not treat these four
historical records as four independent test sites.

## Prospective collection and empirical review

Start archival collection on a **future common UTC cutoff**, after the
preregistered model and protocol have been frozen. Keep all archives, numerical
cases and evaluation output in an authorized private location outside any
public repository. Do not download or redistribute material without checking
applicable terms. This PR neither runs nor schedules a capture.

1. Freeze site universe, canonical identity/scope, exclusions, exact physical
   GPU-to-H100e convention, code/environment/model revision, minimum sample
   size and evaluation thresholds. Record externally verifiable freeze time.
2. Archive authorized Epoch source bytes and that day's matched, pre-label
   FACO estimate and intervals, alongside full upstream input provenance,
   source dates and SHA-256. Record independently verifiable availability
   evidence. Retain mismatches/missing estimates in an exclusion log.
3. Collect later disclosures that independently describe that exact earlier
   state (not a later expansion). Preserve conflicting records and assess
   authoritative origin, identical scope, date, module vs die count, canonical
   aliases, and full lineage. Do not reveal labels to model developers before
   predictions are locked. If no suitable reference arrives, leave case open.
4. Use the empirical entry point (not the low-level synthetic SCI-01 CLI):

   ```sh
   python -m provenance.sci02_review /private/review.json --archive-root /private/archives
   ```

### Private bundle contract

JSON top-level keys: schema_version (1), mode ("empirical"), data (SCI-01
structure), lineage (SCI-02 DAG), frozen_plan (archive record plus model_revision).
Each scored case additionally has archives, an object with faco, epoch and
reference archive records. The frozen_plan archive should contain the approved
preregistration; prediction and reference archives must contain the relevant
exact values or reproducible supporting source and transformation evidence.

Each archive record: path (relative to the private archive root), sha256
(lowercase 64-hex digest of exact file bytes), available_on (ISO UTC day matching
the corresponding SCI-01 field or plan freeze), availability_evidence (nonempty
pointer to independent date proof), scope_value_review (nonempty pointer to
manual review covering scope, units, source terms and exact value mapping), and
reviewed (true only after review). The archive bytes must exist and hash-match.
Distinct evidence files are required within each scored case; reuse of a
dataset file across sites is allowed. G4/G5 remain count-only. A bundle with no
scored cases is rejected rather than misreported as validation. The wrapper
always expands lineage before scoring, retains the verified digest list and
prints a bundle hash. It does not write files, fetch data or deploy.

**Limits:** hashing proves byte integrity against the supplied digest, not
historical availability. Review fields and lineage roots are human assertions;
the program does not authenticate timestamps, verify legal rights, extract
values from arbitrary source formats, or establish independent origins.
Reviewers must check all such claims against the archived sources and
preregistration, including thresholds and conversion convention. A user
could still directly invoke the lower-level SCI-01 evaluator; such results
must not be presented as empirical SCI-02C. This is an offline research
protocol, not an automatic scientific certification or a public release.
