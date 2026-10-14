---
title: "Slice 1a: SMARD DA prices and load for DE-LU into the raw lake with provenance"
type: feature
labels: [data, slice-1, clean-room]
milestone: "M0-1 Foundations"
depends_on: []
---

# 006 Slice 1a: SMARD DA prices and load for DE-LU into the raw lake with provenance

## Why
SPEC.md slice 1; plan system map: raw lake (immutable, licence-tagged) plus provenance log (source, licence, hash, date).

## Scope
- `dl_data.sources.smard`: fetch DE-LU day-ahead price and total load for one day from the public SMARD chart-data endpoints (cite them in the PR).
- `dl_data.lake`: write one immutable Parquet partition under `DLITE_LAKE_DIR/raw/smard/<series>/date=YYYY-MM-DD/`; refuse to overwrite an existing file.
- Append one provenance record per file (source URL, licence `CC-BY-4.0`, sha256, fetched_at UTC) to an append-only log in the lake (`_provenance/`), readable with DuckDB.
- Tests use a recorded fixture; no network in unit tests.

## Acceptance
- [ ] Test first: `test_write_partition_records_provenance` asserts the Parquet file exists and a provenance row has matching sha256 and licence.
- [ ] `test_partition_is_immutable`: a second write to the same partition raises.
- [ ] `test_provenance_log_is_append_only`: existing provenance files are never modified.
- [ ] `make check` green.

## Out of scope
- pandera schema (007).
- Dagster asset (008).
- Postgres curation (011).
