"""Slice 2b: insert-only bitemporal writes and reads with an explicit as_of."""

import os
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from urllib.parse import urlsplit, urlunsplit

import pandas as pd
import psycopg
import pytest
from dl_data import curated, db
from mypy import api as mypy_api

DATABASE_URL = os.environ.get("DATABASE_URL")
needs_db = pytest.mark.skipif(
    DATABASE_URL is None and os.environ.get("CI") != "true",
    reason="needs DATABASE_URL (run `make db-up`); always runs in CI",
)

HOUR = pd.Timestamp("2025-10-08T10:00Z")
ISSUES = [
    datetime(2025, 10, 7, 12, tzinfo=UTC),
    datetime(2025, 10, 8, 9, tzinfo=UTC),
    datetime(2025, 10, 9, 9, tzinfo=UTC),
]


@pytest.fixture
def conn() -> Iterator[psycopg.Connection]:
    """Connection to a fresh, migrated database with one series; dropped afterwards."""
    assert DATABASE_URL, "CI must set DATABASE_URL"
    name = f"dlite_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    url = urlunsplit(urlsplit(DATABASE_URL)._replace(path=f"/{name}"))
    try:
        db.upgrade(url)
        with psycopg.connect(url) as c:
            c.execute(
                "INSERT INTO series (name, source, unit, licence_id) "
                "VALUES ('smard/price/DE-LU', 'smard', 'EUR/MWh', 'CC-BY-4.0')"
            )
            yield c
    finally:
        with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


def one_value(value: float) -> pd.DataFrame:
    return pd.DataFrame({"valid_from": [HOUR], "value": [value]})


def read(conn: psycopg.Connection, as_of: datetime) -> list[float]:
    frame = curated.read_series(conn, 1, HOUR, HOUR + pd.Timedelta(hours=1), as_of=as_of)
    return list(frame["value"])


@pytest.mark.slow
@needs_db
def test_revised_value_reads_back_as_of_three_times(conn: psycopg.Connection) -> None:
    for issued_at, value in zip(ISSUES, [50.0, 52.5, 51.0], strict=True):
        curated.write_observations(
            conn, 1, one_value(value), issued_at=issued_at, ingest_run_id="r"
        )

    assert read(conn, datetime(2025, 10, 8, 0, tzinfo=UTC)) == [50.0]  # original
    assert read(conn, datetime(2025, 10, 8, 9, tzinfo=UTC)) == [52.5]  # first revision, inclusive
    assert read(conn, datetime(2025, 10, 10, tzinfo=UTC)) == [51.0]  # second revision


@pytest.mark.slow
@needs_db
def test_as_of_before_the_first_issue_returns_nothing(conn: psycopg.Connection) -> None:
    curated.write_observations(conn, 1, one_value(50.0), issued_at=ISSUES[0], ingest_run_id="r")

    assert read(conn, datetime(2025, 10, 7, 11, 59, tzinfo=UTC)) == []


@pytest.mark.slow
@needs_db
def test_read_returns_issued_at_and_rejects_naive_as_of(conn: psycopg.Connection) -> None:
    curated.write_observations(conn, 1, one_value(50.0), issued_at=ISSUES[0], ingest_run_id="r")
    frame = curated.read_series(conn, 1, HOUR, HOUR + pd.Timedelta(hours=1), as_of=ISSUES[2])

    assert list(frame.columns) == ["valid_from", "value", "issued_at"]
    assert frame["issued_at"].iloc[0] == pd.Timestamp(ISSUES[0])
    with pytest.raises(ValueError, match="timezone-aware"):
        curated.read_series(conn, 1, HOUR, HOUR, as_of=datetime(2025, 10, 8))  # naive on purpose


def test_mypy_rejects_a_read_without_as_of() -> None:
    code = (
        "import psycopg, pandas as pd\n"
        "from dl_data.curated import read_series\n"
        "def f(conn: psycopg.Connection) -> None:\n"
        "    read_series(conn, 1, pd.Timestamp('2025'), pd.Timestamp('2026'))\n"
    )
    stdout, _, status = mypy_api.run(["--config-file=", "--strict", "-c", code])

    assert status == 1
    assert 'Missing named argument "as_of"' in stdout
