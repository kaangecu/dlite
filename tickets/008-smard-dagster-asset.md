---
title: "Slice 1c: SMARD Dagster asset, daily partitions, materialise from CLI"
type: feature
labels: [data, slice-1, dagster]
milestone: "M0-1 Foundations"
depends_on: [6, 7, 24]
---

# 008 Slice 1c: SMARD Dagster asset, daily partitions, materialise from CLI

## Why
SPEC.md slice 1 done-when: `dagster asset materialize` writes a Parquet partition plus a provenance row. Plan ADR 7: Dagster assets.

## Scope
- Wrap 006 and 007 as `smard_day_ahead_price` and `smard_load` assets with a `DailyPartitionsDefinition` (Europe/Berlin day, stored UTC).
- Asset metadata: row count, sha256, licence id, lake path.
- Register in the Definitions module from ticket 024.

## Acceptance
- [ ] Test first: `test_smard_asset_materialises_partition` uses `dagster.materialize()` with a fake HTTP client and asserts one file plus one provenance row.
- [ ] Manual: `uv run dagster asset materialize --select smard_day_ahead_price --partition 2025-01-15 -m dl_data.definitions` succeeds against the real endpoint; paste the output in the PR.
- [ ] Corrupted fixture makes the run fail with the pandera error.

## Out of scope
- Schedules and backfills beyond one partition.
- ENTSO-E (016).
