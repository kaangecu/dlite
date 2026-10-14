---
title: "Slice 2c: curate SMARD raw partitions into observation"
type: feature
labels: [data, slice-2, dagster]
milestone: "M1-4 First study"
depends_on: [8, 10]
---

# 011 Slice 2c: curate SMARD raw partitions into observation

## Why
Plan medallion pattern: raw to curated. The back-test (019) must read SMARD prices point-in-time from the curated store.

## Scope
- Dagster asset downstream of the SMARD raw assets that loads a partition into `observation` via `write_observations`, with `issued_at` = SMARD publication time (or fetched_at, documented) and `ingest_run_id` = Dagster run id.
- Idempotent: re-running a partition with identical data inserts nothing new.

## Acceptance
- [ ] Test first (`@pytest.mark.slow`): materialise raw + curated for a fixture day; `read_series(..., as_of=now)` returns 24 or 96 values matching the Parquet file.
- [ ] Re-materialising the same partition leaves the row count unchanged.
- [ ] A revised raw file (new partition version) produces new rows with a later `issued_at`.

## Out of scope
- Other sources.
- Backfill of 2023-2025 (done when 019 needs it).
