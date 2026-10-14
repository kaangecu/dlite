# dlite

D-lite: a German fundamental power market model that produces bank-grade battery and
renewables revenue studies, built as one Python modular monolith.

- What we are building and in what order: [SPEC.md](SPEC.md)
- How agents (and humans) work in this repo: [AGENTS.md](AGENTS.md)
- Backlog: [tickets/](tickets/README.md)
- Task log (predicted vs actual, cost per merged PR): [notes/task-log.md](notes/task-log.md)

## Quick start

```sh
make install     # uv sync --frozen (Python 3.12, uv required)
make check       # format + lint + typecheck + import rules + tests; CI runs the same
cp .env.example .env
make db-up       # local Postgres + TimescaleDB in Docker
```

## Layout

```
packages/
  dl_data/     ingestion assets, schemas, licences, provenance (Dagster, pandera)
  dl_grid/     plant and grid database builders
  dl_model/    network build, solve, price post-processing (PyPSA/linopy + HiGHS)
  dl_revenue/  battery and PPA optimisers
  dl_studies/  scenario YAML -> runs -> charts -> report, run manifests
scenarios/        scenario YAML, reviewed like code
backtests/golden/ golden back-test metrics and tolerances
reports/          Quarto templates and Excel annex
infra/            Terraform + Ansible (EU hosting)
docs/method/      bank-facing method note, rendered from code
```

`dl_api` and `dl_ml` arrive after Gate 2 (see SPEC.md non-goals).

## Agent harness

- `.claude/settings.json`: permissions (deny `.env*`; ask before installs, pushes, test, CI
  and hook edits) and hooks: format on edit, `make check` on Stop, `uv sync` at cloud session start.
- `setup/claude-user-settings.json`: user-scope safety settings to merge into
  `~/.claude/settings.json` on each developer machine (bypass mode off, sandbox on, narrow
  network allowlist). Sandbox and bypass keys are only honoured at user scope.
- Plugin: [ponytail](https://github.com/DietrichGebert/ponytail) v5.2.0 (commit
  `2961b52f`, MIT), enabled for the project from day 1. Its SessionStart hook injects
  YAGNI rules and needs `node` on PATH. Pinned by tag in `.claude/settings.json`; review the
  diff before bumping. Keep it only if the task log shows lower cost at equal quality.
- CI (`.github/workflows/ci.yml`): `make check`, gitleaks, pip-audit plus new-package
  warnings, Semgrep SAST, PR size warning. Actions are pinned to commit SHAs.

## Clean room

Nothing from Maon or any previous employer (data, code, parameters, customer lists) may
enter this repository. Every model method cites a public source in its PR.
