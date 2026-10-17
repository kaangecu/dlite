.PHONY: install check fmt lint typecheck imports test db-up db-down migrate dagster-dev

install:
	uv sync --frozen

# The one gate: format + lint + typecheck + import rules + tests. CI runs exactly this.
check:
	uv run --frozen ruff format --check .
	uv run --frozen ruff check .
	uv run --frozen mypy
	uv run --frozen lint-imports
	uv run --frozen pytest -q

fmt:
	uv run --frozen ruff format .
	uv run --frozen ruff check --fix .

test:
	uv run --frozen pytest -q $(ARGS)

db-up:
	docker compose up -d db

db-down:
	docker compose down

migrate:
	uv run --frozen python -m dl_data.db upgrade

dagster-dev:
	DAGSTER_HOME=$${DAGSTER_HOME:-$(CURDIR)/.dagster} uv run --frozen dagster dev -m dl_data.definitions
