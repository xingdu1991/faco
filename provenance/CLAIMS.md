# Claim and evidence model

Source registry IDs identify publishers/datasets. Evidence identifies a specific source record with a locator and observation date. Claim expresses a subject/predicate/value assertion with optional validity dates. ClaimEvidence records support, contradiction or context and a rationale. Assessment records an explicit reviewer judgment, not a computed probability.

Independence groups identify documented common information origins, not publishers. Different publishers may repeat the same original announcement. Unknown independence is not counted as corroboration. Group counts are descriptive, not confidence scores. Conflicting evidence remains visible.

The current implementation is a Python domain model and validation layer, tested with synthetic records. It does not migrate production relationships, persist assessment history, verify source content, or infer independent origins. Existing confidence labels must be retained as legacy assessments rather than upgraded to independently verified findings. Before production migration, define durable claim identity, snapshot references, evidence capture and review policy. No new data redistribution rights are asserted.
