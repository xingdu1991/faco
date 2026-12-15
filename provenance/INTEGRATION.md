# Integration baseline

The Snapshot inventory workflow generates a deterministic manifest from the checked-out analytical data and a separate revision.json binding its ID to GITHUB_SHA. It uploads only manifests, not additional copies of the underlying datasets. Retrieve the inventory from the corresponding Actions run.

The Git revision preserves the exact tracked inputs; Actions artifacts expire after 90 days (or earlier if removed). This is not a permanent registry or a verified upstream archive. Before release, retain a reviewed baseline manifest and revision binding in durable storage, verify its hashes against the referenced revision, and establish source lineage and redistribution clearance.

Do not treat legacy snapshot_id values in CSVs as manifest hashes. Claim migration must preserve reported confidence and unknown evidence rather than inventing source links.
