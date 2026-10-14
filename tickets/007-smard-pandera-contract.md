---
title: "Slice 1b: pandera data contract for SMARD price and load"
type: feature
labels: [data, slice-1, data-contracts]
milestone: "M0-1 Foundations"
depends_on: [6]
---

# 007 Slice 1b: pandera data contract for SMARD price and load

## Why
SPEC.md slice 1 done-when: a pandera schema rejects a corrupted file. Plan practice: data contracts on every ingested table.

## Scope
- `dl_data.contracts`: a small shared base (UTC tz-aware timestamp index, strictly increasing, no duplicates, unit column) reused by later sources.
- SMARD price schema (EUR/MWh, plausible bounds documented with source) and load schema (MW, non-negative).
- Validation runs before the lake write; a failure writes nothing and raises a clear error.

## Acceptance
- [ ] Test first: fixtures for a corrupted file (string in value column, duplicate timestamp, naive timestamps, missing hours) each fail validation.
- [ ] A clean fixture passes and is written.
- [ ] No partition and no provenance row exist after a rejected file.
- [ ] Bounds and their source are listed in the PR description.

## Out of scope
- Contracts for other sources (added with each source).
- Alerting (024).
