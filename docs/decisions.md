# Decisions and todos

Decisions the user made outside SPEC.md (SPEC.md keeps the architecture decisions). Newest first.
Each row says what was decided, why, and where it landed. Todos are open follow-ups from those decisions.

## Decisions

| Date | Topic | Decision | Why | Landed in |
| --- | --- | --- | --- | --- |
| 2026-10-17 | ECMWF download pacing (#25) | Pace requests to about 2/s and back off 1-32 s (capped at 60 s, honouring Retry-After) | Both ECMWF endpoints throttled bursts; with pacing the 2026-10-17 00z run downloaded live in 214 s and passed the contract. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | PR #57 |
| 2026-10-17 | Intraday uplift (#22 part 2) | Parked: no public, citable source for an intraday-vs-DA uplift factor was found (EPEX intraday data is licensed). Needs a sourced figure from the partner | The ticket asks for a "documented, sourced factor"; inventing one would not be bank-grade. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | — |
| 2026-10-17 | aFRR headroom (#22) | `afrr_duration_h = 4.0` (full activation for the whole 4-hour product) until the German TSOs' PQ value for storage is verified | No verifiable German PQ figure found; the worst case never overstates revenue. Partner to replace. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | PR #59 |
| 2026-10-17 | FCR headroom (#22) | `fcr_duration_h = 0.5` (30 min), sensitivity 0.25 h | SO GL Art. 156(10): 15-30 min; the CE value is pending at ACER (referred 7 July 2026), so the conservative bound. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | PR #59 |
| 2026-10-17 | Plant capacity validation (#17) | v1 validates gas, wind on/offshore, biomass and pumped storage (all within ±10% of SMARD 2025); lignite (+28%), hard coal (+28%), solar (−27%) and hydro (+17%) are documented as not validated, not hidden behind a wider tolerance | powerplantmatching records coal sites at gross capacity incl. retired/reserve units and lacks rooftop PV; fix is MaStR (v2); reserve treatment is the partner's call. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | PR #58 |
| 2026-10-17 | GRIB library version (#25) | Pin `eccodes==2.42.0`, the last release whose macOS/Linux wheels bundle the native library | From 2.43 the library moved to `eccodeslib`, which has no publisher metadata on PyPI; not added. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | PR #57 |
| 2026-10-17 | Plant snapshot ownership (#17) | Agent builds v1; the partner reviews the PR | Keeps the partner's time for review; v1 cites every public source. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | #17 |
| 2026-10-17 | Plant snapshot scope (#17) | Units-only PR first; NTCs and fuel/CO2 in a second PR (DE's Core borders are flow-based, a method call for the partner) | One concern per PR; flow-based vs NTC needs the partner. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | #17 |
| 2026-10-17 | Plant capacity check (#17) | DE installed capacity per tech vs SMARD's published installed capacity (CC BY 4.0), ±10% per tech for v1; the partner tightens it later | Public, citable reference from the same API as #6. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | #17 |
| 2026-10-17 | Plant units source (#17) | powerplantmatching `powerplants.csv` (data CC BY 4.0, code MIT) via urllib; MaStR later for DE detail, without the AGPL `open-mastr` client | Open licence, covers DE-LU and neighbours, no new dependency. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | #17 |
| 2026-10-17 | ECMWF download endpoint (#25) | ECMWF's AWS Open Data mirror (`ecmwf-forecasts` bucket, eu-central-1) as primary, data.ecmwf.int as fallback | data.ecmwf.int returned 429 to this IP after ~6 requests; the mirror serves the same CC BY 4.0 files. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | #25 |
| 2026-10-17 | #9 schema tests (#27) | Pin the two exact-table-set tests in `test_curated_schema.py` to revision `0001` instead of `head` | The new `run` table (migration 0002) broke them; pinned, they test exactly #9's migration and later tables can't break them. The alternative, a separate schema to dodge the assertion, was rejected. Decided by: recommended option, pre-approved by Kaan (2026-10-17). | PR #56 |
| 2026-10-14 | Working copy | Agent works in a separate git worktree `../dlite-agent`; the user's checkout `dlite/` stays on the user's branch | The agent's branch switches collided with the user's `git pull` in the shared checkout | — |
| 2026-10-14 | Migrations (#9) | `make migrate` target; declare `alembic>=1.20` and `sqlalchemy>=2.1` in `dl-data` | They were only present through dagster; an upgrade there could remove them silently | PR #52 |
| 2026-10-14 | Weather raw retention (#25) | Store raw ECMWF fields cropped to Europe (~2.5 GB/year) plus zone aggregates (~30 KB/day), not whole global fields (~70 GB/year) | Europe covers every modelled zone; global fields cost ~30x the storage for nothing | #25 |
| 2026-10-14 | Weather zones (#25) | Zone aggregates = unweighted mean over 0.25° cells inside each zone; zones from Natural Earth (public domain) admin-0, with DK1/DK2, NO2, SE4 approximated from admin-1 regions (mapping documented) | Open, citable shapes; capacity weighting can come later | #25 |
| 2026-10-14 | GRIB2 reader (#25) | Add `eccodes` (ECMWF, Apache-2.0, binary wheels); fetch with stdlib urllib via the per-file `.index` | ECMWF open data is GRIB2 only; nothing locked could decode it; `.index` byte ranges download only the needed fields | #25 |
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
- [ ] Low priority: **versioned raw partitions** (`raw/<source>/<series>/date=…/fetched_at=…/data.parquet`) so SMARD's after-the-fact load revisions are kept; today the raw lake keeps one immutable file per day (#6). The curated side already handles revisions (#11, PR #55).
- [x] **ECMWF live check** (#25): done 2026-10-17 with pacing (PR #57): 1,966,356 cells in 214 s, 6.0 MB/day.
- [ ] **Parked, needs the user or infra** (2026-10-17):
  - #15 PyPSA-Eur baseline, #18 dispatch model, #19 back-test, #29 job queue, #32 method doc, #33 Monte Carlo: chain on #4 (Hetzner IaC, infra, off-limits without the user).
  - #16 ENTSO-E ingest (and #25's ENTSO-E forecast part): waits for `scripts/record_entsoe_fixtures.sh 2025-10-08` on the founder Mac.
  - #17 part 2 (NTCs, fuel and CO2 prices): flow-based Core borders and licensed fuel/CO2 price sources are a method call for the partner.
  - #22 part 2 (intraday uplift): needs a sourced factor from the partner.
  - #28 nightly regression job: a CI edit (Safety list: ask first).
  - #30 Quarto report: needs the Quarto CLI installed on the Mac (outside the repo).
- [ ] Optional: import-linter `forbidden` contract for `highspy` instead of the AST test (#41, needs a `pyproject.toml` edit); `types-PyYAML` instead of two `type: ignore` (#44, #46).
