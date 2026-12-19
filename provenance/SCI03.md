# SCI-03 · Temporal Archive & Reproducibility (A/B)

As of 2026-12-18 this is preparation only, not an operating archive. The
existing 90-day CI snapshot inventory is a manifest, not a durable historical
data store. [Infrastructure](../infra/archive/README.md) prepares a separate
private object store and least-privilege writer. No AWS access, source downloads,
real archive writes, or recurring workflows are performed by this PR.

## Capture contract

- Capture daily at a documented future UTC window; also capture after approved
  data/model revisions. Use actual acquisition times, not scheduled time or
  upstream effective dates. Do not backdate or reconstruct an old vintage
  from today's file. Log failed and skipped attempts without calling them unchanged.
- First upstream scope: AI Data Centers (centers, timelines, chip quantities),
  GPU Clusters (processed), AI Models (all models). Other approved variants,
  SEC/EIA/operator evidence, derived FACO estimates and complete frozen research
  bundles can be added when authorization and pipeline scope are established.
- Store original exact bytes only if private retention rights are independently
  reviewed. A public URL is not authorization, and private storage approval
  is not public redistribution clearance. Restricted or unknown sources are
  manifest-only with explicit reason; do not stage their bytes. No raw, derived,
  or experiment data in the public Git repo, Actions artifacts/logs, or dashboard.
- Use one content-addressed object per unique SHA-256, regardless of dataset
  kind. Each capture manifest records the original retrieval time, source pointer,
  asserted source release/version where available, exact Git/model revision,
  per-entry disposition, reviewed rights reference, hash, byte length, and S3
  object version ID. The object store's version/creation metadata provides
  separate availability evidence; neither hashes nor user-entered dates alone
  authenticate historical timing. Same-day retry uses the same run ID and inputs.
- Complete means every explicitly planned entry was captured, not all possible
  real-world sources or scientific eligibility. Partial captures retain successful
  data plus explicit unavailable/not-authorized entries. The future scheduler
  must alert on partial or failed captures, and maintain a verified planned source
  list independent of the collector so it cannot silently omit a source.

## CLI: private staged data, dry-run by default

Use a private directory outside the FACO checkout. Supply an explicitly
prepared JSON descriptor, with a stable unique run ID (for example, the future
GitHub run ID), full 40-character Git commit SHA, model revision, capture start
and finish (UTC ISO timestamps ending Z), expected_source_ids, and entries.

Example below is fictional metadata only, which requires no staged bytes:

```json
{
  "schema_version": 1,
  "run_id": "fictional-example",
  "started_at": "2026-02-01T00:00:00Z",
  "finished_at": "2026-02-01T00:05:00Z",
  "git_commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "model_revision": "fictional-test-model",
  "expected_source_ids": ["fictional-source"],
  "entries": [
    {
      "source_id": "fictional-source",
      "kind": "raw",
      "source_url": "https://example.com/data",
      "status": "not_authorized",
      "reason": "fictional rights review pending"
    }
  ]
}
```

For an actually authorized capture, each captured entry instead supplies
status=captured, path (relative to the external staging root), expected_sha256
(computed by the acquisition step), retrieved_at within the capture window,
private_storage_allowed=true, and rights_review (a reviewed private-policy
reference). Supported kinds: raw, derived, research; dispositions: captured,
unavailable, not_authorized. Optional release_date and source_version are
reported upstream metadata, not automatically verified. Source URLs must be
HTTPS without credentials, query strings or fragments; use stable public source
pointers rather than tokenized request URLs. Missing/blocked entries must have
a reason and no payload path or checksum. File size limit: 64 MiB (single-part
writes; bounded per-file memory, aggregate input currently prepared in memory).

```sh
python -m provenance.archive /private/capture.json --staging-root /private/staging
```

Dry-run reads and verifies staged files, then prints only preparation counts,
status and hash; no SDK import, AWS call or storage write. After approval of the
infrastructure and rights, install the optional requirements-archive.txt in a
separate private environment, record the resolved dependency versions, and use
the explicit live option:

```sh
python -m provenance.archive /private/capture.json --staging-root /private/staging \
  --write --bucket OWNER_APPROVED_BUCKET --expected-owner OWNER_ACCOUNT_ID
```

The writer verifies versioning and governance retention first, then attempts
single-part conditional creation (If-None-Match: *) with a SHA-256 upload
checksum and expected bucket owner. A precondition failure is reusable only
after byte-for-byte validation, not an ETag equality test. Every write is read
back using its version ID. Conflicting existing bytes cause failure. All
captured objects must verify before the immutable manifest is written.
No manifest publication if a blob write fails (orphaned, authorized blobs may
remain for a retry; do not automatically delete them).

Keep the returned manifest receipt (key, version ID, SHA-256, byte length)
in a private run log; it identifies an exact manifest. The low-level verify
operation fetches a pinned version and verifies hash and length. A production
restore CLI and independent monthly recovery tests are SCI-03D, not implemented
by this PR. The capture CLI neither downloads data nor computes the FACO model.
It does not authenticate an authorization assertion or historical timestamp.

## Remaining before operation

- SCI-03C: recover/pin authorized ingestion inputs, configure separate private
  staging and actual scheduled capture; require explicit approval, protected
  OIDC environment, validated role, independent expected-source inventory,
  concurrency/idempotency controls, rights checks and gap alerts. Do not place
  private bytes or secrets in GitHub Actions logs/artifacts.
- SCI-03D: durable private receipt index, disaster-recovery copy, restore tool
  and periodic end-to-end restoration, provider-side protection audits.
- SCI-03E: for empirical scoring, archive the frozen plan, independent paired
  estimates and evidence with dates/scope/lineage and pin the exact file
  versions. The existing SCI-01/SCI-02 requirements are not replaced by archive
  integrity. No real sample is qualified by this work.
