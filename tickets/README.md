# Tickets

Initial backlog for D-lite. One ticket per file, one PR per ticket (aim under 300 changed lines).
Order: project setup, then SPEC.md slices 1-7, then supporting dev chores, then epics.
Sources: SPEC.md, the Optimal Agentic Setup Guide (steps 0-7) and the D-lite software plan (phases, lanes, ADRs).

Rules for every ticket:
- Write the failing test(s) in Acceptance first, show them failing, then implement (AGENTS.md).
- Clean room: nothing from Maon. Model tickets cite a public source for every method and parameter in the PR description.
- Paths `.github/`, `.claude/`, `infra/`, `backtests/golden/`, tests and `pyproject.toml` are ask-gated.

| # | Title | Type | Milestone | Depends on |
| --- | --- | --- | --- | --- |
| [001](001-ci-workflow.md) | CI workflow: prove it runs and blocks on GitHub | setup | M0-1 Foundations | - |
| [002](002-branch-protection.md) | Branch protection on main and a deliberately broken PR | setup | M0-1 Foundations | 001 |
| [003](003-founder-mac-harness.md) | Founder Mac: user-scope Claude settings, /context check, ccusage baseline | setup | M0-1 Foundations | - |
| [004](004-iac-skeleton-hetzner.md) | IaC skeleton on Hetzner: Terraform + Ansible base | setup | M0-1 Foundations | - |
| [005](005-managed-eu-postgres.md) | Choose and provision managed EU Postgres with TimescaleDB | setup | M0-1 Foundations | 004 |
| [006](006-smard-raw-lake-provenance.md) | Slice 1a: SMARD DA prices and load for DE-LU into the raw lake with provenance | feature | M0-1 Foundations | - |
| [007](007-smard-pandera-contract.md) | Slice 1b: pandera data contract for SMARD price and load | feature | M0-1 Foundations | 006 |
| [008](008-smard-dagster-asset.md) | Slice 1c: SMARD Dagster asset, daily partitions, materialise from CLI | feature | M0-1 Foundations | 006, 007, 024 |
| [009](009-curated-schema.md) | Slice 2a: curated store schema and migrations (series, observation, licence) | feature | M0-1 Foundations | - |
| [010](010-bitemporal-as-of.md) | Slice 2b: bitemporal write and explicit as_of read | feature | M0-1 Foundations | 009 |
| [011](011-curate-smard-observations.md) | Slice 2c: curate SMARD raw partitions into observation | feature | M1-4 First study | 008, 010 |
| [012](012-licence-gate-canary.md) | Slice 3: licence gate with a canary series in CI | feature | M1-4 First study | 009, 010 |
| [013](013-scenario-schema.md) | Slice 4a: scenario YAML validated by pydantic | feature | M1-4 First study | - |
| [014](014-run-manifest.md) | Slice 4b: run manifest from a validated scenario | feature | M1-4 First study | 013 |
| [015](015-pypsa-eur-baseline.md) | Slice 5: PyPSA-Eur baseline run on one solver box with HiGHS | feature | M0-1 Foundations | 004, 014, 023 |
| [016](016-entsoe-ingest.md) | Slice 6a: ENTSO-E prices, load and generation for DE-LU and neighbours | feature | M1-4 First study | 007, 008 |
| [017](017-plant-grid-snapshot.md) | Slice 6b: plant and grid DB snapshot from public sources | feature | M1-4 First study | 009 |
| [018](018-de-lu-dispatch-model.md) | Slice 6c: DE-LU + neighbours 15-min dispatch model | feature | M1-4 First study | 015, 016, 017 |
| [019](019-backtest-golden-metrics.md) | Slice 6d: back-test 2023-2025 vs SMARD and store golden metrics | feature | M1-4 First study | 011, 018, 026 |
| [020](020-regelleistung-ingest.md) | Slice 7a: regelleistung.net FCR and aFRR results ingest | feature | M1-4 First study | 007, 008 |
| [021](021-battery-lp-da.md) | Slice 7b: battery LP v1, day-ahead arbitrage with toy hand-check | feature | M1-4 First study | 023 |
| [022](022-battery-lp-id-reserves.md) | Slice 7c: battery LP, ID uplift and FCR/aFRR capacity | feature | M1-4 First study | 020, 021 |
| [023](023-solver-interface.md) | Solver interface (port) with a HiGHS adapter | dev-chore | M0-1 Foundations | - |
| [024](024-dagster-local-dev.md) | Dagster definitions module and local dev | dev-chore | M0-1 Foundations | - |
| [025](025-weather-forecast-archive.md) | Weather and forecast archive: daily asset from day one | dev-chore | M0-1 Foundations | 006, 024 |
| [026](026-golden-metrics-format.md) | Golden metrics file format and metric functions | dev-chore | M1-4 First study | - |
| [027](027-results-store-manifest.md) | Results store with manifest enforcement | dev-chore | M1-4 First study | 014 |
| [028](028-regression-backtest-ci.md) | Regression back-test job in CI (nightly, reduced model) | dev-chore | M4-9 Study factory | 001, 019, 026 |
| [029](029-job-queue-spot-workers.md) | Job queue and spot workers for solves | dev-chore | M4-9 Study factory | 004, 023, 027 |
| [030](030-quarto-report-skeleton.md) | Quarto study report skeleton | dev-chore | M4-9 Study factory | 012, 027 |
| [031](031-excel-annex.md) | Excel annex for study results | dev-chore | M4-9 Study factory | 012, 027 |
| [032](032-method-doc-from-code.md) | Method document generated from code | dev-chore | M4-9 Study factory | 018, 022 |
| [033](033-epic-monte-carlo.md) | Epic: Monte Carlo over weather years and outages | epic | M4-9 Study factory | 025, 029 |
| [034](034-epic-productise.md) | Epic placeholder: portal, API, tenants (after Gate 2) | epic | M9+ Later | - |
| [035](035-epic-ml-forecasts.md) | Epic placeholder: short-term ML forecasts (after Gate 2) | epic | M9+ Later | 025 |
| [036](036-epic-scale.md) | Epic placeholder: more zones, licensed data, solver upgrade | epic | M9+ Later | - |
