# DATA-05 evidence review

Run `python -m provenance.quality /private/review.json` from the project root using the [corroboration input](CORROBORATION.md). Output includes all input observations, including excluded evidence. Keep it private.

Each observation may add `"quality": {"authority":"high","directness":"low"}, "rationale":"Issuer confirms project but gives no metered reading"`. Rate authority for the specific claim, directness of measurement, independence of underlying sources, freshness for the effective period and methodological transparency. Use high, medium, low or unknown. Omitted dimensions remain unknown. Reviewers must separately confirm the existing independent flag to admit evidence. Ratings have no numeric weighting.

Any difference in comparable point values triggers review, including possible rounding. No comparable origins means insufficient evidence. Exact agreement cannot establish accuracy. No validated error model is registered, so pooled values and intervals remain null. Before enabling inference document model assumptions, shared dependencies, validation data, held-out coverage and sensitivity to assumptions. Preserve original estimates and disagreements in future reports.

## Optional interval comparison

Add an optional `"interval": ["700", "900"]` to the target and each reviewed point observation. Use the same units and comparable interval definitions, with documented assumptions in the review. Only use nonnegative closed bounds containing the reported value. Do not invent bounds for missing values.

The CLI emits interval_analysis alongside the point comparison. Nodes represent the target and eligible independent origins. Edges record pairwise intersections including shared endpoints. Conflicts list disjoint pairs. Maximal groups contain at least two origins sharing a common point. An origin can belong to multiple groups. A disjoint pair proves global conflict even with missing data. Otherwise missing or inconsistent bounds prevent a complete overlap finding. available_intersection covers included nodes only. See comparison.excluded for ineligible records and interval_analysis.omitted for eligible origins without usable bounds.

Overlap is descriptive. It provides no calibrated confidence level, pooled estimate or diagnosis of bias. Manually inspect definitions, assumptions and shared dependencies. Use for small site reviews because pair output grows quadratically.
