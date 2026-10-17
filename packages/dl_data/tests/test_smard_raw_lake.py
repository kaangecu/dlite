"""Slice 1a: SMARD day-ahead price and load land in the immutable raw lake with provenance."""

import hashlib
import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from dl_data import lake
from dl_data.sources import smard

FIXTURES = Path(__file__).parent / "fixtures" / "smard"
DAY = date(2025, 10, 8)
FETCHED_AT = datetime(2025, 10, 9, 6, 0, tzinfo=UTC)


def recorded(url: str) -> Any:
    """Serve recorded SMARD responses (trimmed to one day) instead of the network."""
    assert url.startswith(smard.BASE_URL)
    filter_id, _region, name = url.removeprefix(smard.BASE_URL + "/").split("/")
    fixture = name if name.startswith(filter_id) else f"{filter_id}_DE-LU_{name}"
    return json.loads((FIXTURES / fixture).read_text())


def write(lake_dir: Path, series: str) -> Path:
    fetched = smard.fetch_day(series, DAY, get=recorded)
    return lake.write_partition(
        lake_dir,
        source="smard",
        series=series,
        day=DAY,
        frame=fetched.frame,
        source_url=fetched.source_url,
        licence_id=smard.LICENCE_ID,
        fetched_at=FETCHED_AT,
    )


def test_fetch_day_selects_one_berlin_delivery_day() -> None:
    fetched = smard.fetch_day("price", DAY, get=recorded)

    assert len(fetched.frame) == 96
    assert fetched.frame["valid_from"].iloc[0] == pd.Timestamp("2025-10-07T22:00Z")
    assert fetched.frame["value"].iloc[0] == pytest.approx(101.74)
    assert fetched.source_url.endswith("/4169/DE-LU/4169_DE-LU_quarterhour_1759701600000.json")


def test_write_partition_records_provenance(tmp_path: Path) -> None:
    path = write(tmp_path, "price")

    assert path == tmp_path / "raw/smard/price/date=2025-10-08/data.parquet"
    assert len(pd.read_parquet(path)) == 96
    provenance = lake.read_provenance(tmp_path)
    assert len(provenance) == 1
    row = provenance.iloc[0]
    assert row["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert row["licence_id"] == "CC-BY-4.0"
    assert row["source_url"].startswith("https://www.smard.de/app/chart_data/4169/")
    assert row["path"] == "raw/smard/price/date=2025-10-08/data.parquet"
    assert row["fetched_at"] == pd.Timestamp(FETCHED_AT)


def test_partition_is_immutable(tmp_path: Path) -> None:
    path = write(tmp_path, "price")
    before = path.read_bytes()

    with pytest.raises(FileExistsError):
        write(tmp_path, "price")

    assert path.read_bytes() == before
    assert len(lake.read_provenance(tmp_path)) == 1


def test_provenance_log_is_append_only(tmp_path: Path) -> None:
    write(tmp_path, "price")
    log = tmp_path / lake.PROVENANCE_DIR
    first = {p: p.read_bytes() for p in log.iterdir()}

    write(tmp_path, "load")

    assert {p: p.read_bytes() for p in first} == first
    assert len(list(log.iterdir())) == len(first) + 1
    assert sorted(lake.read_provenance(tmp_path)["path"]) == [
        "raw/smard/load/date=2025-10-08/data.parquet",
        "raw/smard/price/date=2025-10-08/data.parquet",
    ]
