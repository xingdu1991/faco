# Temporal provenance

Claim revisions retain a stable logical claim ID, unique revision ID, timezone-aware recorded_at and a registered snapshot ID. Validity intervals are half-open [valid_from, valid_to); missing endpoints are unbounded, not evidence of perpetual validity. Recorded time is when FACO registered a revision, not necessarily publication or retrieval time.

As-of queries select the latest revision recorded by the knowledge cutoff, then filter by real-world validity. A correction or withdrawal must not resurrect a superseded revision. Multiple simultaneous states for distinct real-world intervals require distinct logical claim IDs. Snapshot IDs must be supplied from a trusted manifest inventory.

This is an in-memory query foundation, not a persistent append-only store. Historical evidence and assessments are not yet version-bound to revisions. Legacy records cannot establish past knowledge dates without supporting provenance. No historical reconstruction or production migration is asserted.
