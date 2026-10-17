"""Slice 3: the licence gate keeps a canary series out of customer outputs and ML training."""

import os
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from urllib.parse import urlsplit, urlunsplit

import pandas as pd
import psycopg
import pytest
from dl_data import curated, db
from dl_data.licence_gate import LicenceDenied, customer_read, ml_training_read

pytestmark = pytest.mark.slow

DATABASE_URL = os.environ.get("DATABASE_URL")
needs_db = pytest.mark.skipif(
    DATABASE_URL is None and os.environ.get("CI") != "true",
    reason="needs DATABASE_URL (run `make db-up`); always runs in CI",
)
START, END = pd.Timestamp("2025-10-08T00:00Z"), pd.Timestamp("2025-10-08T01:00Z")
AS_OF = datetime(2025, 10, 9, tzinfo=UTC)


@pytest.fixture
def conn() -> Iterator[psycopg.Connection]:
    """Migrated throwaway DB with an open CC BY 4.0 series (id 1) and a canary series (id 2)."""
    assert DATABASE_URL, "CI must set DATABASE_URL"
    name = f"dlite_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    url = urlunsplit(urlsplit(DATABASE_URL)._replace(path=f"/{name}"))
    try:
        db.upgrade(url)
        with psycopg.connect(url) as c:
            c.execute(
                "INSERT INTO licence VALUES ('canary', 'Canary: must never reach a customer', "
                "'https://example.invalid/canary', false, false, false, 'canary')"
            )
            c.execute(
                "INSERT INTO series (name, source, unit, licence_id) VALUES "
                "('smard/price/DE-LU', 'smard', 'EUR/MWh', 'CC-BY-4.0'), "
                "('canary/price', 'canary', 'EUR/MWh', 'canary')"
            )
            frame = pd.DataFrame({"valid_from": [START], "value": [42.0]})
            for series_id in (1, 2):
                curated.write_observations(
                    c,
                    series_id,
                    frame,
                    issued_at=datetime(2025, 10, 7, tzinfo=UTC),
                    ingest_run_id="t",
                )
            yield c
    finally:
        with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


@needs_db
def test_canary_cannot_be_read_for_a_customer(conn: psycopg.Connection) -> None:
    with pytest.raises(LicenceDenied, match="canary"):
        customer_read(conn, 2, START, END, as_of=AS_OF)


@needs_db
def test_cc_by_series_can_be_read_for_a_customer(conn: psycopg.Connection) -> None:
    assert list(customer_read(conn, 1, START, END, as_of=AS_OF)["value"]) == [42.0]


@needs_db
def test_canary_cannot_be_read_for_ml_training(conn: psycopg.Connection) -> None:
    with pytest.raises(LicenceDenied, match="ml_training"):
        ml_training_read(conn, 2, START, END, as_of=AS_OF)
    assert len(ml_training_read(conn, 1, START, END, as_of=AS_OF)) == 1


@needs_db
def test_unknown_series_is_denied(conn: psycopg.Connection) -> None:
    with pytest.raises(LicenceDenied, match="unknown series 99"):
        customer_read(conn, 99, START, END, as_of=AS_OF)
