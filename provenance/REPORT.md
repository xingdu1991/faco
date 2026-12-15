# Snapshot comparison report

Keep two analytical directories from reviewed Git revisions or authorized archives. Generate or retrieve each corresponding manifest using provenance.snapshot. A newly generated manifest verifies local consistency, not historical authenticity.

Run:

    python -m provenance.report --before-dir old/data --before-manifest old.json --after-dir new/data --after-manifest new.json --output comparison.json

The report verifies both manifests and input hashes, compares asset records and stable relationship identities, and reconciles known reported capacity with unknown counts. Legacy snapshot labels are ignored for substantive comparisons. Decimal totals are serialized as strings. Existing report files are not overwritten.

Relationship comparison covers identity, confidence and validity fields, not capacity share or claim-specific evidence. Asset comparison uses exact CSV strings; formatting changes can appear as revisions. Added and removed records are not verified physical events. Aliases and asset splits require manual review.

Reports can contain source-derived records: retain locally pending redistribution review. No archive retrieval, scheduled monitoring integration or public report publishing is enabled. Actual distinct historical snapshots are required to demonstrate real changes; tests use synthetic changes and a production self-comparison.
