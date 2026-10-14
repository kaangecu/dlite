---
title: "Slice 2b: bitemporal write and explicit as_of read"
type: feature
labels: [data, slice-2, database]
milestone: "M0-1 Foundations"
depends_on: [9]
---

# 010 Slice 2b: bitemporal write and explicit as_of read

## Why
SPEC.md slice 2 done-when; AGENTS.md: reads take an explicit `as_of`, never "latest". Plan pattern: bitemporal time-series store.

## Scope
- `dl_data.curated`: `write_observations(series_id, df, issued_at, ingest_run_id)` (insert only) and `read_series(series_id, start, end, as_of)` using `issued_at <= as_of`, latest issue per `valid_from`.
- `as_of` is a required keyword argument with no default.

## Acceptance
- [ ] Test first (`@pytest.mark.slow`): one `valid_from` value issued, then revised twice; reads at three `as_of` times return the original, first and second revision.
- [ ] A read with `as_of` before the first issue returns nothing for that timestamp.
- [ ] mypy rejects a call without `as_of` (signature test or typed call in tests).

## Out of scope
- Licence checks (012).
- Caching or materialised views.
