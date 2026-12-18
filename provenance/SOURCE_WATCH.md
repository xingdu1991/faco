# FACO independent evidence pilot

These feeds are review candidates. They do not change the Epoch-based dashboard or its production source registry.

| Feed | Identity and comparison | Review scope |
|---|---|---|
| [SEC](https://data.sec.gov/submissions/CIK0001326801.json) | Meta accession, form and filing date including amendments | Read the linked filing and exhibits for capital spending and project disclosures. The recent index alone cannot verify expenditure. |
| [EIA](https://www.eia.gov/opendata/documentation.php) | Ohio ALL monthly retail sales, latest 24 periods in million kWh | Regional context only. No site consumption or capacity inference. |
| [Meta Engineering](https://engineering.fb.com/feed/) | RSS permalink, publication date and title | Review infrastructure announcements. Body-only edits are outside this index. |

## Reproduce in a private directory

Set SEC_USER_AGENT to an identifying organization and contact email and EIA_API_KEY to your EIA key in the environment. Use separate output paths for every capture. Never commit private responses or state.

```sh
umask 077
root=$(mktemp -d)
for feed in sec eia meta; do
  python -m provenance.fetch_source "$feed" "$root/$feed.raw" &&
  python -m provenance.source_watch "$feed" "$root/$feed.raw" "$root/$feed.json"
done
# For the next capture, keep root or substitute the last successful archive path.
python -m provenance.fetch_source eia "$root/eia-next.raw" &&
python -m provenance.source_watch eia "$root/eia-next.raw" "$root/eia-next.json" --previous "$root/eia.json"
```

Retain each successful state privately. Initial scans are silent. Compare each feed with its last successful state. A rolling window omission does not imply deletion. A failed fetch must never advance the baseline. Hashes cover raw responses and selected metadata separately. The parser cannot establish the authenticity of manually supplied files.

## Review after merge

Check daily. Confirm each candidate in official material and record source URL, observation date, effective period, unit, scope, prior value if available and the relevant FACO claim. Separate amendments, forecasts and physical milestones. Deduplicate by identity and revision across runs, including disclosures repeated in SEC exhibits and corporate posts. A company filing and its own announcement can share an underlying source. Flag conflicting claims for review. Keep evidence private until rights review. No automated updates, merging, tagging or deployment. The external reminder runs separately from these local tools and does not have persistent access to local state.
