# Provenance foundation

Generate a deterministic manifest of the current local analytical CSV and GraphML files:

```bash
python -m provenance.snapshot --output-dir snapshots
```

Each manifest records exact file SHA-256, byte size, CSV header and record count. Its content-derived identifier changes when an inventoried artifact changes. Existing manifests are not overwritten. Preserve manifests alongside the corresponding Git revision or archived artifacts; a manifest alone cannot restore data.

These are local analytical artifact fingerprints, not verified upstream snapshots. The source registry records documented retrieval dates and unresolved license status. Raw upstream checksums, transformation versions, artifact-to-source mappings and claim-level evidence are not yet established. No new redistribution rights are asserted. Review release restrictions before publishing generated artifacts.
