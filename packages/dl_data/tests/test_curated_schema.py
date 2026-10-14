"""Slice 2a: curated store schema (licence, series, observation hypertable) via Alembic."""

import os
import uuid
from collections.abc import Iterator
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest
from dl_data import db

pytestmark = pytest.mark.slow

DATABASE_URL = os.environ.get("DATABASE_URL")
needs_db = pytest.mark.skipif(
    DATABASE_URL is None and os.environ.get("CI") != "true",
    reason="needs DATABASE_URL (run `make db-up`); always runs in CI",
)


@pytest.fixture
def empty_db() -> Iterator[str]:
    """A fresh, empty database on the server behind DATABASE_URL, dropped afterwards."""
    assert DATABASE_URL, "CI must set DATABASE_URL"
    name = f"dlite_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    url = urlunsplit(urlsplit(DATABASE_URL)._replace(path=f"/{name}"))
    try:
        yield url
    finally:
        with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


def tables(url: str) -> set[str]:
    with psycopg.connect(url) as conn:
        rows = conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
        ).fetchall()
    return {r[0] for r in rows} - {"alembic_version"}


@needs_db
def test_migrating_an_empty_db_creates_the_tables_and_a_hypertable(empty_db: str) -> None:
    db.upgrade(empty_db, "0001")

    assert tables(empty_db) == {"licence", "series", "observation"}
    with psycopg.connect(empty_db) as conn:
        dims = conn.execute(
            "SELECT column_name FROM timescaledb_information.dimensions "
            "WHERE hypertable_name = 'observation'"
        ).fetchall()
        pk = conn.execute(
            "SELECT a.attname FROM pg_index i JOIN pg_attribute a "
            "ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey) "
            "WHERE i.indrelid = 'observation'::regclass AND i.indisprimary ORDER BY a.attname"
        ).fetchall()
    assert dims == [("valid_from",)]
    assert [r[0] for r in pk] == ["issued_at", "series_id", "valid_from"]


@needs_db
def test_licence_rows_are_seeded_from_published_terms(empty_db: str) -> None:
    db.upgrade(empty_db)

    with psycopg.connect(empty_db) as conn:
        rows = conn.execute(
            "SELECT licence_id, redistribute, show_to_customer, ml_training FROM licence "
            "ORDER BY licence_id"
        ).fetchall()
    assert rows == [("CC-BY-4.0", True, True, True), ("entsoe-tp-open-data", True, True, True)]


@needs_db
def test_series_without_a_licence_is_rejected(empty_db: str) -> None:
    db.upgrade(empty_db)

    with psycopg.connect(empty_db) as conn, pytest.raises(psycopg.errors.NotNullViolation):
        conn.execute(
            "INSERT INTO series (name, source, unit) "
            "VALUES ('smard/price/DE-LU', 'smard', 'EUR/MWh')"
        )
    with psycopg.connect(empty_db) as conn, pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute(
            "INSERT INTO series (name, source, unit, licence_id) "
            "VALUES ('smard/price/DE-LU', 'smard', 'EUR/MWh', 'no-such-licence')"
        )


@needs_db
def test_observations_cannot_be_updated(empty_db: str) -> None:
    db.upgrade(empty_db)

    with psycopg.connect(empty_db) as conn:
        (series_id,) = conn.execute(
            "INSERT INTO series (name, source, unit, licence_id) "
            "VALUES ('smard/price/DE-LU', 'smard', 'EUR/MWh', 'CC-BY-4.0') RETURNING series_id"
        ).fetchone() or (None,)
        conn.execute(
            "INSERT INTO observation "
            "VALUES (%s, '2025-10-08T00:00Z', '2025-10-07T12:00Z', 1.0, 'r1')",
            [series_id],
        )
        with pytest.raises(psycopg.errors.RaiseException, match="insert-only"):
            conn.execute("UPDATE observation SET value = 2.0")


@needs_db
def test_downgrade_then_upgrade_round_trips(empty_db: str) -> None:
    db.upgrade(empty_db, "0001")
    db.downgrade(empty_db, "base")

    assert tables(empty_db) == set()

    db.upgrade(empty_db, "0001")
    assert tables(empty_db) == {"licence", "series", "observation"}
