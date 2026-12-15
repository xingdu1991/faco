# Snapshot comparison

Compare records by stable asset ID or a composite key (for example asset ID and valid date). Added and removed records are coverage changes until independent evidence establishes physical events. Revised fields describe changes in reported information, not necessarily real-world changes.

The capacity bridge reconciles known reported H100-equivalent totals into added records, removed records, revisions to known capacity, newly known capacity and no-longer-known capacity. Unknown values are counted separately. A known total is not a complete estimate of actual capacity. Inputs must use consistent units, cohort definitions and stable identities. Identity splits/merges require separate review.

The engine accepts record dictionaries with None or empty strings for missing capacity; callers must normalize other missing tokens and field types explicitly. It does not retrieve archives, validate manifest hashes, infer causes, or classify ownership transitions automatically. Historical snapshots and their licensing must be established separately before production comparisons. Tests use synthetic data.
