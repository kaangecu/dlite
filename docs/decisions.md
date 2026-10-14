# Decisions log

One row per decision, newest first. Who decided, what, and why. SPEC.md keeps the
architecture decisions; this file also tracks ticket-level calls and open to-dos.

| Date | Ticket | Decision | Why | Decided by |
| --- | --- | --- | --- | --- |
| 2026-10-14 | #16, #25 | ENTSO-E fixtures are recorded by the founder running a recorder script in their own terminal with `ENTSOE_API_TOKEN` set. Agents never read `.env` or see the token. | Secrets stay out of agent sessions (AGENTS.md boundaries). | Kaan |
| 2026-10-14 | #25 | Weather and forecast archive source for M0: ECMWF open data (IFS/AIFS, 0.25° global, CC BY 4.0, https://www.ecmwf.int/en/forecasts/datasets/open-data). DWD ICON-EU (about 7 km, CC BY 4.0) is the later option if resolution matters. | One source covers DE-LU and every neighbour zone at small data volume. | Kaan |
| 2026-10-14 | #20, #22 | regelleistung.net FCR/aFRR results are ingested with a restrictive licence row: `redistribute=false`, `show_to_customer=false`, `ml_training=false`. Read the xlsx downloads with `openpyxl` (MIT). | The site has no open licence. Its imprint (https://www.regelleistung.net/en-us/Imprint) says reproduction needs prior written permission from the German TSOs. Downloads are .xlsx only. | Kaan |
| 2026-10-14 | #24 | Add dev dependency `dagster-webserver==1.13.26` (same version as the locked dagster) and a `make dagster-dev` target. | `dagster dev` doesn't start without the webserver. The ticket needs the local UI. | Kaan |
| 2026-10-14 | #9-#12 | Test database: a TimescaleDB service in CI (`timescale/timescaledb:2.22.1-pg17`) plus OrbStack on the founder's Mac for `make db-up`. | Database tests must run on every PR, not skip. A local runtime gives fast feedback. | Kaan |
| 2026-10-14 | #23 | The rule against importing `highspy` outside the solver adapter is enforced by an AST-scan test, not an import-linter contract. | An import-linter contract needs a `pyproject.toml` edit. The test does the same job. | Agent default, not yet confirmed |

## To do

- [ ] #20/#22: ask the German TSOs (via regelleistung.net) for written permission to use FCR/aFRR results in customer studies. Required before any study that shows reserve revenues ships.
- [ ] #2: protect `main` (user-only).
- [ ] #3: founder Mac harness checks (user-only).
