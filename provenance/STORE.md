# Provenance store foundation

Run locally: python -m provenance.store --db /path/to/faco_provenance.db

SQLite stores local manifests, logical claims and legacy relationship observations. Imports are transactional and idempotent; conflicting records are rejected. Foreign keys are enabled on connections opened by the module. Existing observations are retained across imports. This is application-level append-only behavior, not tamper-proof storage or protection against direct SQL updates.

The database is a local generated artifact, not committed or uploaded by this change. Keep it outside the repository and archive it only after licensing review. Rebuilding from archived Git revisions requires those revisions and their data to remain available. No durable deployment storage or backup is provisioned.

Evidence, assessments, temporal claim revisions and source registry tables are deferred until their revision-binding and review contracts are defined. Legacy observations are not verified evidence and no historical knowledge timestamp is inferred. Snapshot IDs refer to local manifests, not upstream raw snapshots.
