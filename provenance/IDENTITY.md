# Relationship claim identity

Version 1 hashes a canonical JSON array containing a namespace, asset ID, role and exact organization label. Confidence, capacity, validity dates and snapshot identifiers are excluded. Owner and user claims remain distinct.

Organization labels are provisional identifiers, not resolved legal entities. Renames, aliases, asset splits/merges and recurring relationship intervals require explicit identity review; no fuzzy matching is performed. Multiple records with the same identity and snapshot are rejected rather than silently collapsed.

The legacy projection preserves source-reported confidence and legacy snapshot identifiers. It does not create evidence links, reviewer assessments, observation timestamps or verified manifest references. Validity endpoints follow the half-open interval convention; legacy endpoint semantics require confirmation before temporal use. Production CSVs are unchanged.
