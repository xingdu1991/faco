# DATA-05 evidence review

Run `python -m provenance.quality /private/review.json` from the project root using the [corroboration input](CORROBORATION.md). Output includes all input observations, including excluded evidence. Keep it private.

Each observation may add `"quality": {"authority":"high","directness":"low"}, "rationale":"Issuer confirms project but gives no metered reading"`. Rate authority for the specific claim, directness of measurement, independence of underlying sources, freshness for the effective period and methodological transparency. Use high, medium, low or unknown. Omitted dimensions remain unknown. Reviewers must separately confirm the existing independent flag to admit evidence. Ratings have no numeric weighting.

Any difference in comparable point values triggers review, including possible rounding. No comparable origins means insufficient evidence. Exact agreement cannot establish accuracy. No validated error model is registered, so pooled values and intervals remain null. Before enabling inference document model assumptions, shared dependencies, validation data, held-out coverage and sensitivity to assumptions. Preserve original estimates and disagreements in future reports.
