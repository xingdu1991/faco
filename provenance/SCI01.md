# SCI-01 v1 · Paired current-capacity review

Run from the root with `python -m provenance.sci01 provenance/sci01_synthetic.json`. The synthetic fixture demonstrates arithmetic only. Keep real cases, source archives and reports private. Retain the input hash, code commit, model revision, dated prediction archives and review decisions.

## Cohort

Freeze eligibility, conversion convention, model, input distributions and exclusions before seeing labels. Select one current deployed capacity observation per canonical site. Use the first eligible common cutoff after freeze. Separate development sites from test sites. Use one UTC calendar date for cutoff and effective date. FACO and Epoch predictions must be available by then and cover that same site, metric and date. Require later independent evidence explicitly documenting the historical state on that date. Later construction and retrospective estimates of other dates are ineligible. This version excludes forecasts.

Assign a single highest qualifying grade before inspecting errors. Document grade_reason and map canonical origin IDs privately to URLs, archived hashes, publication dates and supporting passages. Trace the ultimate underlying disclosures, including any Epoch citations. Review identity, units, timestamps and independence manually. Flags and ID checks cannot establish these facts. Reject unresolved claims from scoring and keep an exclusion log, including sites missing either estimate. Publish counts of exclusions and assess selection bias before interpreting performance.

| Grade | Evidence | Use |
|---|---|---|
| G1 | Independently audited deployed inventory | Primary test |
| G2 | Verifiable operator deployment disclosure | Separate extension |
| G3 | At least two independent, mutually corroborating deployment sources | Separate robustness check |
| G4 | Indirect estimate | Exploratory count only |
| G5 | Unverified report | Exploratory count only |

## Interpretation

H1 uses equal site weights within each tier. Negative paired MAE difference favors FACO. Bias is estimate minus reference. H2 reports inclusive P5–P95 coverage and mean width on available intervals with their own denominator. Missing intervals remain missing. P50 is the FACO point estimate. Empty groups have undefined metrics. H3 conflict analysis is deferred. No pooled score, superiority claim or automatic calibration decision is produced.

Before actual evaluation, preregister acceptable coverage, width, minimum independent sample size and paired uncertainty analysis accounting for shared operators and sources. Report sensitivity to label quality. If no eligible G1 reference exists, leave the primary question open. Never tune using the held-out outcomes.

For empirical evaluations, use the required archive and lineage preflight in [SCI-02C](SCI02C.md). The low-level SCI-01 CLI alone is for synthetic arithmetic checks, not empirical certification.
