"""Slice 2c: SMARD raw partitions are curated into the bitemporal observation table."""

import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import dagster as dg
import pandas as pd
import psycopg
import pytest
from dl_data import curated
from dl_data.assets import smard_day_ahead_price, smard_day_ahead_price_curated
from dl_data.resources import DatabaseResource, LakeResource
from dl_data.sources import smard

needs_db = pytest.mark.skipif(
    os.environ.get("DATABASE_URL") is None and os.environ.get("CI") != "true",
    reason="needs DATABASE_URL (run `make db-up`); always runs in CI",
)
pytestmark = [pytest.mark.slow, needs_db]

FIXTURES = Path(__file__).parent / "fixtures" / "smard"
PARTITION = "2025-10-08"
START, END = pd.Timestamp("2025-10-07T22:00Z"), pd.Timestamp("2025-10-08T22:00Z")
RAW = f"raw/smard/price/date={PARTITION}/data.parquet"


def recorded(url: str) -> Any:
    filter_id, _region, name = url.removeprefix(smard.BASE_URL + "/").split("/")
    fixture = name if name.startswith(filter_id) else f"{filter_id}_DE-LU_{name}"
    return json.loads((FIXTURES / fixture).read_text())


def materialise(lake_dir: Path, db_url: str, *, raw: bool = True) -> dg.ExecuteInProcessResult:
    return dg.materialize(
        [smard_day_ahead_price, smard_day_ahead_price_curated],
        selection=None if raw else [smard_day_ahead_price_curated],
        partition_key=PARTITION,
        resources={
            "lake": LakeResource(lake_dir=str(lake_dir)),
            "smard_api": recorded,
            "database": DatabaseResource(url=db_url),
        },
    )


def count(db_url: str) -> int:
    with psycopg.connect(db_url) as conn:
        return int(conn.execute("SELECT count(*) FROM observation").fetchone()[0])  # type: ignore[index]


def test_raw_and_curated_partition_read_back_as_of_now(
    tmp_path: Path, migrated_db_url: str
) -> None:
    assert materialise(tmp_path, migrated_db_url).success

    with psycopg.connect(migrated_db_url) as conn:
        series_id = curated.ensure_series(
            conn, "smard/price/DE-LU", "smard", "EUR/MWh", "CC-BY-4.0"
        )
        read = curated.read_series(conn, series_id, START, END, as_of=datetime.now(UTC))
    raw = pd.read_parquet(tmp_path / RAW)
    assert len(read) == 96
    assert list(read["value"]) == list(raw["value"])
    assert list(read["valid_from"]) == list(raw["valid_from"])


def test_rematerialising_the_partition_inserts_nothing(
    tmp_path: Path, migrated_db_url: str
) -> None:
    materialise(tmp_path, migrated_db_url)
    before = count(migrated_db_url)

    assert materialise(tmp_path, migrated_db_url, raw=False).success

    assert count(migrated_db_url) == before == 96


def test_a_revised_file_adds_rows_with_a_later_issued_at(migrated_db_url: str) -> None:
    frame = pd.DataFrame(
        {"valid_from": pd.date_range(START, periods=4, freq="15min"), "value": [1.0, 2.0, 3.0, 4.0]}
    )
    first = datetime(2025, 10, 7, 13, tzinfo=UTC)
    with psycopg.connect(migrated_db_url) as conn:
        series_id = curated.ensure_series(
            conn, "smard/price/DE-LU", "smard", "EUR/MWh", "CC-BY-4.0"
        )
        assert curated.curate_frame(conn, series_id, frame, issued_at=first, ingest_run_id="a") == 4

        revised = frame.assign(value=[1.0, 2.5, 3.0, 4.0])
        later = first + timedelta(days=1)
        written = curated.curate_frame(conn, series_id, revised, issued_at=later, ingest_run_id="b")

        assert written == 1  # only the changed quarter-hour gets a new issue
        old = curated.read_series(conn, series_id, START, END, as_of=first)
        new = curated.read_series(conn, series_id, START, END, as_of=later)
    assert list(old["value"]) == [1.0, 2.0, 3.0, 4.0]
    assert list(new["value"]) == [1.0, 2.5, 3.0, 4.0]
    assert new["issued_at"].iloc[1] == pd.Timestamp(later)
