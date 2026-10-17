"""The curated store's database is reachable and has TimescaleDB (tickets 009-012 rely on it)."""

import os

import psycopg
import pytest

pytestmark = pytest.mark.slow

DATABASE_URL = os.environ.get("DATABASE_URL")


@pytest.mark.skipif(
    DATABASE_URL is None and os.environ.get("CI") != "true",
    reason="needs DATABASE_URL (run `make db-up`); always runs in CI",
)
def test_database_has_timescaledb() -> None:
    assert DATABASE_URL, "CI must set DATABASE_URL so database tests run instead of skipping"
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS timescaledb")
        row = conn.execute(
            "SELECT extversion FROM pg_extension WHERE extname = 'timescaledb'"
        ).fetchone()
    assert row is not None
