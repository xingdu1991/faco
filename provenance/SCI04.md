# SCI-04 · Prospective cohort intake and independent evidence pilot

**Status: preparatory, not preregistered, not an empirical result.** This
protocol does not change the dashboard, establish an independent model, start
collection, or require cloud infrastructure. It complements [SCI-01](SCI01.md)
and [SCI-02](SCI02.md). Actual numerical cases and source archives remain
outside the public repository pending rights review.

## 1. Establish the denominator before examining future labels

Use the complete authorized `datacenter_assets.csv` at a declared snapshot
revision as the candidate universe, including unknown/zero values, without
ranking by reported size or choosing sites because a label is convenient.
Asset IDs are not proof of canonical site identity. Review aliases, shared
campuses, operator and system-vs-site scope before treatment as independent
sites. A new snapshot may define a new cohort only before its labels are
seen; retain previous manifests and exclusions. For the existing snapshot,
intake is retrospective preparation only, not a prediction made on the
snapshot date.

Run locally in a restricted private directory:

```sh
umask 077
python -m provenance.prospective_cohort /authorized/datacenter_assets.csv \
    > /private/intake.json
```

Use `--counts-only` to omit IDs; assess redistribution permissions even for
aggregates. The intake report hashes the actual input bytes and separates
positive, zero, and missing fields. Zero is not asserted to represent an
empty or operationally powered-off facility. Positive values indicate field
availability, not correctness, installed capacity, or eligible independent
evidence. Rows with zero or missing values stay in the denominator. All rows
start unqualified. Neither report nor checksum proves a historical freeze.

## 2. Establish a real independent estimator on development sites first

The existing homogeneous-fleet power model (`provenance.simulation`) produces
conditional scenarios, not calibrated intervals or a combined estimate.
Epoch-derived power is not independent evidence for improving the Epoch
baseline. A site-level independent estimate requires, at minimum:

- A dated and scope-matched physical accelerator inventory, or a defensible
  estimate of **installed** accelerator capacity from documented IT power,
  GPU share, fleet composition, per-accelerator power under the stated design
  convention and H100e conversion. A grid connection, generator permit,
  regional electricity sale, or planned capacity is not installed IT power.
- Separate physical units (boards/modules, GPU dies, systems), precision and
  H100e convention. Do not equate training compute, benchmark participation,
  actual utilization or site electricity consumption with installed capacity.
- An explicit lineage to underlying observations. Two articles repeating a
  company announcement count as one origin. A source cannot be counted as a
  separate reference if its underlying disclosure was used by either model.
- A reasoned joint input model, including dependence and credible bounds.
  Report uncalibrated scenario ranges as such; do not relabel them as
  statistically calibrated confidence intervals.

Use a small documented development pilot to establish feasibility. Select
sites by predeclared evidence availability (scope-matched primary
documentation), not error against a reference. These sites and their lineage
must be excluded from the subsequent held-out cohort. If no site satisfies
the input requirements, record the gaps rather than manufacturing an estimate.
No independent numerical model is claimed by this change.

## 3. Evaluate the authority and compatibility of each claim

Maintain a private evidence entry per claim: site/system ID, physical scope,
effective date, publication/retrieval date, source URL and revision/hash,
underlying origin, metric and unit, value or bounds, observation vs
projection, methodology, rights, and reviewer decision.

Prioritize the authority of the **specific claim**, not the prestige of
the publisher: independently audited physical inventory; direct operator
disclosure; independently corroborated deployment records; indirect
engineering proxies; unverified accounts. The SCI-01 grades remain separate
evaluation strata. Authority is not a numeric weighting scheme, and lower
grades must not be pooled into the primary evaluation. Before creating
numeric weights, define and validate their calibration on development data.

Compare only claims with the same physical scope, metric, effective time,
and conversion convention. For comparable independently sourced ranges,
record the intersection as compatible values, not as a calibrated interval.
Keep the original claims, their disagreement and possible systematic bias.
An empty intersection is a conflict requiring review; do not average it away
or silently discard inconvenient evidence. A nonempty intersection alone
does not prove the result true. Report incompatible claims separately without
forcing an intersection. Existing corroboration logic may flag disagreement;
this document does not add a new numerical fusion algorithm.

## 4. Freeze a prospective study only when ready

Before seeing future reference outcomes, privately retain a dated and
externally timestamped registration with:

- exact candidate roster hash, canonicalization decisions, fixed development and
  held-out sets, exclusions, common UTC cutoff rule and observation horizon;
- fixed model, software and environment revisions, inputs, prior assumptions,
  conversion convention, prediction archive procedure and evidence lineage;
- a specified reference definition and grading process blind to prediction
  errors; predeclared handling of revised or contradictory references;
- separate primary G1 and secondary G2/G3 analyses, a minimum independent
  sample size and acceptable coverage and interval width, accounting for
  operator/source clustering. Determine the sample requirement from the
  scientific effect size and development-data variability, not the number
  of visible rows. If those criteria cannot be justified yet, designate
  the exercise as feasibility-only and make no confirmatory claims.

After freeze, retain both predictions for the first eligible shared cutoff
and collect only later independent documentation of that same physical state.
A new disclosure about new construction does not label an earlier snapshot.
Use SCI-01 and the SCI-02 lineage gate; require the empirical archive review
gate before reporting results. Do not tune on held-out observations. Keep an
exclusion log including missing comparator, missing independent FACO estimate,
scope/date uncertainty, shared source lineage, missing rights or no qualifying
reference by the observation horizon. Missing outcomes are not zero errors;
report selection/attrition counts separately and do not pool evidence grades.

## Next research milestone

Complete a documented, private feasibility case with source-specific inputs,
a reproducible FACO estimate and explicit uncertainty assumptions. If this is
not feasible, report exactly which variables are unavailable. Do not count a
development case as a held-out validation example. Only after the model and
protocol are ready should we collect a future locked paired cohort. Existing
source-watch jobs may surface candidate disclosures, not predictions or
automatic labels. Long-term AWS archiving is deferred.
