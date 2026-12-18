# Site evidence review

Run `python -m provenance.corroboration /private/review.json` from the root. Keep inputs and results private. Start from source_watch candidates, inspect original documents and record a dated reference for each claim. The feed index alone does not establish a measurement.

Synthetic review example (use a matching private catalog via --assets with name and asset_id columns):

```json
{
  "aliases": [["North", "a"]],
  "target": {"name":"A Park","scope":"site","metric":"IT power","unit":"MW","period":"2026-12","basis":"current","origin":"survey","reference":"survey-v1","value":"20"},
  "evidence": [{"name":"North","scope":"site","metric":"IT power","unit":"MW","period":"2026-12","basis":"current","origin":"operator","reference":"release-v1","value":"20","independent":true}]
}
```

Use reviewed aliases and canonical origin IDs for underlying evidence, including repeated disclosures. Mark independent true only after checking the target's own citations and shared dependencies. Unknown lineage should be excluded. Compare decimal point values exactly after manual normalization of period, units, basis and measurement definitions. Differences require review for rounding and methodology. Zero agreement with no comparable evidence means insufficient information. No probability or physical verification follows from an agreement count. No ingestion, dashboard writes or automatic claim extraction occur.
