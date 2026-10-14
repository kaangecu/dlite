# AGENTS.md

D-lite: German power market model and revenue studies. Python 3.12, uv workspace, PyPSA/linopy + HiGHS, Dagster, Postgres + TimescaleDB, Parquet + DuckDB.

## Commands
- Install: `make install` (runs `uv sync --frozen`)
- Run ALL checks (format + lint + typecheck + import rules + tests): `make check`. Run it before claiming done.
- Run one test: `uv run --frozen pytest packages/dl_model/tests/test_solver_toolchain.py::test_name -q`
- Fix formatting and autofixable lint: `make fmt`
- Local database: `make db-up` (Postgres + TimescaleDB in Docker); env vars: `DATABASE_URL`, `DLITE_LAKE_DIR`, `ENTSOE_API_TOKEN`
- Use `gh` for GitHub operations.

## Conventions that differ from defaults
- Code lives in `packages/dl_*/src/dl_*/`; tests in `packages/dl_*/tests/`.
- Module layers, enforced by import-linter: `dl_data` < `dl_grid` < `dl_model` < `dl_revenue` < `dl_studies`. Never import upwards.
- Every time-series value has `valid_from` and `issued_at`. Reads take an explicit `as_of`; never read "latest" in model or back-test code.
- Every series has a `licence_id`. Customer outputs and ML training data must go through the licence gate.
- Every result that leaves the system carries a run manifest (git sha, data snapshot, solver version, seed, scenario hash). Seed every random draw.
- Raw lake files are immutable. Write a new partition; never overwrite.
- Scenarios are YAML in `scenarios/`, validated by pydantic models.
- Solvers are reached through the solver interface, not by calling `highspy` directly from model code.
- Mark tests that need Postgres or a long solve with `@pytest.mark.slow`.

## Workflow rules
- Read SPEC.md before starting a slice.
- For a feature or a bug: write a failing test first, show it failing, then implement.
- Never edit or delete existing tests to make them pass. If the task seems impossible, stop and say so.
- Follow YAGNI: the smallest change that fully solves the task. No unrequested features, abstractions or dependencies.
- Ask before adding or upgrading a dependency (`uv add`); confirm the package name exists on PyPI and is the intended one.
- Report success with evidence: the command you ran and its output.
- One concern per PR, aim for under 300 changed lines.
- Model PRs cite the public source of every method or parameter (PyPSA docs, paper, ENTSO-E guide) in the PR description.

## Boundaries
- Clean room: never add data, code, parameters, file names or customer names from Maon or any previous employer. If unsure where something came from, stop and ask.
- Never touch without asking: `.github/workflows/`, `.claude/`, `backtests/golden/`, `infra/`, `uv.lock` (except via `uv add`/`uv lock`).
- Never read, print or commit secrets. `.env*` is off-limits; use `.env.example`.
- No production credentials or production database in any session.

## When compacting
- Keep: modified files, the current task goal, the check command (`make check`).
