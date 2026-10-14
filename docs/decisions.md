# Decisions and todos

Decisions the user made outside SPEC.md (SPEC.md keeps the architecture decisions). Newest first.
Each row says what was decided, why, and where it landed. Todos are open follow-ups from those decisions.

## Decisions

| Date | Topic | Decision | Why | Landed in |
| --- | --- | --- | --- | --- |
| 2026-10-14 | Weather source (#25) | ECMWF open data (IFS/AIFS 0.25°, CC BY 4.0) for M0; DWD ICON-EU later if resolution matters | One open source covers DE-LU and all neighbour zones at small data volume (https://www.ecmwf.int/en/forecasts/datasets/open-data) | SPEC.md Decisions; #25 |
| 2026-10-14 | ENTSO-E fixtures (#16) | The user records the test fixtures locally with a one-off command; the agent never reads `.env` or the token | Recording needs the API token; secrets stay out of agent sessions and logs | user's terminal, then #16 |
| 2026-10-14 | regelleistung.net data (#20, #22) | Ingest with a restrictive licence row: `redistribute=false`, `show_to_customer=false`, `ml_training=false`, attribution required; ask the TSOs for written permission in parallel | The site has no open data licence; its imprint requires the German TSOs' prior written permission to reproduce its contents (https://www.regelleistung.net/en-us/Imprint) | #20 |
| 2026-10-14 | xlsx reader (#20) | Add `openpyxl` as a dependency of `dl-data` | regelleistung.net downloads are .xlsx only; openpyxl (MIT) is the reader pandas uses | #20 |
| 2026-10-14 | Database for tests (#9 #10 #11 #12 #17 #27) | OrbStack on the founder Mac so `make db-up` runs the existing docker-compose TimescaleDB; CI gets a TimescaleDB service | No container runtime or Postgres on the Mac and none in CI; DB tickets need it for their slow tests | user installs OrbStack; CI service in draft PR #48 |
| 2026-10-14 | Dagster local dev (#24) | Add dev dependency `dagster-webserver==1.13.26` and `make dagster-dev` | `dagster dev` does not start without the webserver package | PR #42 |

## Todos

- [ ] **CI database service**: review and merge draft PR #48 (TimescaleDB service + `DATABASE_URL` in `.github/workflows/ci.yml`, so `@pytest.mark.slow` DB tests run on every PR).
- [ ] **Install OrbStack**: `brew install --cask orbstack`, open it once, then `make db-up` (user, on the Mac).
- [ ] **Ask the TSOs for permission** to reuse regelleistung.net FCR/aFRR results in client studies (user sends; contact via the imprint above). Flip the licence row once granted in writing.
- [ ] **Record ENTSO-E fixtures** for 2025-10-08 (user, command in the #16 thread).
- [ ] Optional: import-linter `forbidden` contract for `highspy` instead of the AST test (#41, needs a `pyproject.toml` edit); `types-PyYAML` instead of two `type: ignore` (#44, #46).
