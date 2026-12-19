# FACO private archive infrastructure (SCI-03A)

**Proposed infrastructure only. No apply, cloud resources, credentials, data
upload, or scheduled capture is authorized by merging this PR.** See
[SCI-03](../../provenance/SCI03.md) for the storage contract and activation gate.

- Personal AWS account, explicitly selected via the account ID variable;
  Terraform rejects a different authenticated account.
- us-west-2, a globally unique owner-selected general-purpose S3 bucket.
- Block all public access, bucket-owner-enforced ownership, SSE-S3, TLS only,
  versioning, 730-day governance retention, no automatic expiration.
- The bucket has prevent_destroy and force_destroy=false. Object Lock cannot
  be disabled after activation; governance (not compliance) allows a separately
  authorized administrator to handle an exceptional rights/remediation request.
- Deny object writes without If-None-Match: *. Only single-part conditional
  PutObject is supported by this design. No multipart or copy workflow.
- The GitHub writer role is scoped to the archive's object and manifest prefixes,
  has no object delete or retention-override permissions and no access to other
  buckets. It may read stored versions for checksum verification.
- No IAM identity provider is provisioned: verify that an existing provider
  for https://token.actions.githubusercontent.com with audience sts.amazonaws.com
  is present in the approved account. Do not duplicate it.
- The FACO public repository was created 2026-12-15 and uses an exact immutable
  subject (owner ID 9686644, repo ID 1497359140) for the named environment.
  Before enabling the role, verify the actual OIDC subject format and configure
  GitHub environment faco-archive to allow only protected main, no untrusted
  PRs or tags. If claim format differs, stop and review rather than weakening
  the trust policy. Do not log the JWT. Review repository branch protections and
  workflow write permissions. No workflow requests OIDC in this PR.

## Offline validation

From the repo root:

```sh
terraform -chdir=infra/archive init -backend=false -input=false
terraform -chdir=infra/archive validate -no-color
terraform -chdir=infra/archive fmt -check
```

Init downloads the pinned AWS provider; validate does not need an AWS login or
create infrastructure. The proposed CI workflow only runs init/validate. The
current local environment lacks Terraform; provider validation is not claimed
until CI completes. Review the generated provider lockfile and commit it in a
follow-up before provisioning.

## Owner approval gates (not part of this change)

1. Confirm personal AWS account ID, bucket name, existing identity provider,
   GitHub environment/branch controls, rights review and budget.
2. Use an authorized environment to run a reviewed Terraform plan using private
   variables; store state securely outside Git, with access control and backup.
   State, variable files, plan and credentials must not be committed. This module
   intentionally does not choose/initialize a remote backend.
3. Obtain separate approval to apply; inspect actual bucket policy/versioning/
   retention and role permissions. Run a minimal authorized synthetic smoke
   capture and verify the exact object versions. Confirm account-level billing
   alerts and security settings. No auto-managed budget or account changes here.
4. Only after approval of the private-data rights and collection pipeline,
   authorize daily capture via SCI-03C. The production dashboard and existing
   source-watch automations remain unchanged.

The module is not a backup of the AWS account; the owner must arrange a
rights-compatible separate disaster-recovery copy. Governance retention is
per object version from original creation, not a renewed two-year retention on
deduplicated references. No expiry lifecycle is installed; before any deletion,
check all retained manifests, evidence rights, backups and retention policy.
