# v0.8.0 release acceptance

Status: release candidate; checks below require evidence, not assumed completion.

## Technical acceptance

- [ ] Final main CI passes; inspect warnings and record run URL.
- [ ] Generate manifest from exact candidate revision; verify hashes and retain manifest plus revision binding durably.
- [ ] Import actual relationship data into local SQLite; check foreign keys and repeat import.
- [ ] Run comparison CLI on actual snapshot against itself; verify no substantive changes.
- [ ] Exercise distinct synthetic snapshots; verify capacity reconciliation and confidence revisions.
- [ ] Manually exercise all nine dashboard pages, including Knowledge Graph and Evidence Explorer.
- [ ] Confirm displayed snapshot hash matches the candidate manifest.
- [ ] Review version labels, dependencies and documentation.
- [ ] Record unresolved defects and explicit acceptance decisions before tagging.

## Research limitations

Actual distinct historical snapshots, verified upstream lineage, claim-specific evidence, revision-bound assessments and durable hosted history are not established. Synthetic change tests do not demonstrate real historical changes. Reported capacity is not verified physical growth.

## Publication gate

- [ ] Confirm dataset-specific redistribution permissions and attribution.
- [ ] Review third-party material and derived artifacts.
- [ ] Resolve existing public exposure where rights remain unclear.
- [ ] Confirm software licensing and publication scope.

Technical acceptance does not authorize publication. A code milestone tag is distinct from a public research release; do not promote or distribute additional data while the publication gate is unresolved.
