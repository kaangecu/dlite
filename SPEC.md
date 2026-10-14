# SPEC

## Goal
A German fundamental power market model that produces bank-grade battery and renewables
revenue studies (P10/P50/P90, three scenarios) for developers, lenders and Stadtwerke.
Every number in a study re-runs bit-for-bit from pinned code, a data snapshot, the solver
version and a seed, and every dataset carries its source and licence. Year 2 adds a
self-serve revenue tool and short-term forecasts on the same core.

## Non-goals (until Gate 2: 4+ paid studies and a repeat client)
- No portal, API, auth, billing or React front end. Studies ship as PDF + Excel.
- No ML forecasts (but archive weather and forecasts daily from day one).
- No licensed exchange data (EPEX) and no commercial solver.
- No microservices, Kubernetes or serverless. One modular monolith.
- Nothing from Maon: no data, code, parameters or customer lists. Every method cites a public source.

## Slices (in order)
1. Ingest SMARD day-ahead prices and load for DE-LU into the raw lake with a provenance row
   — done when: `dagster asset materialize` writes a Parquet partition plus a provenance row
   (source, licence, sha256, fetched_at) and a pandera schema rejects a corrupted file.
2. Bitemporal curated store — done when: an `observation` row revised twice returns the
   right value for three different `as_of` times in a Postgres/TimescaleDB test.
3. Licence gate — done when: a canary series with `show_to_customer = false` cannot be read
   through the customer-output path (test in CI).
4. Scenario YAML → run manifest — done when: a pydantic-validated scenario produces a manifest
   (git sha, data snapshot, solver version, seed, scenario hash) and a typo fails before solving.
5. PyPSA-Eur baseline run on one solver box — done when: one anchor year solves with HiGHS and
   wall time is logged against the 5–15 min planning estimate.
6. DE-LU + neighbours, 15-min dispatch, back-test 2023–2025 vs SMARD — done when: golden
   metrics (monthly mean, daily spread, negative-price hours, duration curve) are stored in
   `backtests/golden/` and the partner signs them off.
7. Battery LP v1 (DA arbitrage, ID uplift, FCR/aFRR) on stored price paths — done when: a
   1 MW / 2 MWh battery year solves in seconds and matches a hand-checked toy case.

## Decisions
- 2026-10-14 Python 3.12 only (uv workspace); TypeScript only in a browser, later — one language for model, data, API and ML.
- 2026-10-14 PyPSA + linopy, HiGHS behind a solver interface — free, MIT, fast enough; revisit if a study run exceeds one night.
- 2026-10-14 Dagster assets for ingestion and study runs — lineage doubles as the provenance view.
- 2026-10-14 Postgres + TimescaleDB (bitemporal: valid_from + issued_at) for curated data; Parquet + DuckDB for raw lake and run results.
- 2026-10-14 Run manifest required on every result that leaves the system.
- 2026-10-14 Modular monolith; import-linter enforces data < grid < model < revenue < studies.
- 2026-10-14 EU hosting (Hetzner DE; Scaleway/OVH as alternative), managed Postgres, rented solver boxes.
- 2026-10-14 Quarto + Excel annex for reports; Streamlit only as an internal viewer.
- 2026-10-14 Weather archive source: ECMWF open data (CC BY 4.0) for M0; DWD ICON-EU later if resolution matters. One source covers DE-LU and all neighbours at small volume. Ticket-level decisions live in docs/decisions.md.

## Open questions
- Which managed Postgres in the EU supports TimescaleDB (Hetzner has none; Scaleway, Aiven, Timescale Cloud EU)?
- Weather archive retention, and zone aggregates vs grids.
- Golden-metric tolerances: who sets them and how tight before the first study.
