---
title: "Slice 2a: curated store schema and migrations (series, observation, licence)"
type: feature
labels: [data, slice-2, database]
milestone: "M0-1 Foundations"
depends_on: []
---

# 009 Slice 2a: curated store schema and migrations (series, observation, licence)

## Why
SPEC.md slice 2; plan core tables: series, observation (hypertable), licence.

## Scope
- Alembic (already locked) migrations in `dl_data` for `licence`, `series` (`licence_id` NOT NULL FK) and `observation(series_id, valid_from, issued_at, value, ingest_run_id)` as a TimescaleDB hypertable on `valid_from`.
- Primary key `(series_id, valid_from, issued_at)`; no UPDATE path in code.
- Seed licence rows for CC BY 4.0 (SMARD) and ENTSO-E terms with `redistribute`, `show_to_customer`, `ml_training`, `attribution` set from the published terms (cite them).
- `make migrate` target (needs approval to edit Makefile).

## Acceptance
- [ ] Test first (`@pytest.mark.slow`, uses `make db-up`): migrating an empty DB creates the three tables and `observation` is a hypertable.
- [ ] Inserting a series without `licence_id` fails.
- [ ] Downgrade then upgrade round-trips cleanly.

## Out of scope
- Read API (010).
- unit/run/study/tenant tables (later tickets).
