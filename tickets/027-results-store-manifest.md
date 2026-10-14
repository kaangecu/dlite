---
title: "Results store with manifest enforcement"
type: dev-chore
labels: [studies, reproducibility]
milestone: "M1-4 First study"
depends_on: [14]
---

# 027 Results store with manifest enforcement

## Why
Plan ops lane M1-4: run manifest everywhere; system map: results store, Parquet per run plus manifest, queried with DuckDB.

## Scope
- `dl_studies.results.write_run(manifest, frames)` writes `runs/<run_id>/manifest.json` + Parquet files; refuses without a manifest; never overwrites.
- `run` table in Postgres (run_id, scenario_hash, git_sha, data_snapshot, solver, seed, status) via migration.
- DuckDB helper to query results by run_id.

## Acceptance
- [ ] Test first: writing without a manifest raises; writing twice to one run_id raises.
- [ ] A written run is readable with DuckDB and its manifest matches the `run` row (`@pytest.mark.slow`).
- [ ] Re-running the same scenario on the same snapshot and seed gives bit-identical Parquet (toy model).

## Out of scope
- Report generation (030, 031).
- Object-storage sync (later).
