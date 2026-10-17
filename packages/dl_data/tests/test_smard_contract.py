"""Slice 1b: the SMARD data contract rejects corrupted files before anything reaches the lake."""

import json
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from dl_data import contracts, lake
from dl_data.sources import smard

FIXTURES = Path(__file__).parent / "fixtures" / "smard"
DAY = date(2025, 10, 8)
FETCHED_AT = datetime(2025, 10, 9, 6, 0, tzinfo=UTC)


def recorded(url: str) -> Any:
    """Serve recorded SMARD responses (trimmed to one day) instead of the network."""
    filter_id, _region, name = url.removeprefix(smard.BASE_URL + "/").split("/")
    fixture = name if name.startswith(filter_id) else f"{filter_id}_DE-LU_{name}"
    return json.loads((FIXTURES / fixture).read_text())


def string_in_value(f: pd.DataFrame) -> pd.DataFrame:
    return f.assign(value=[*f["value"][:5], "n/a", *f["value"][6:]])


def duplicate_timestamp(f: pd.DataFrame) -> pd.DataFrame:
    return pd.concat([f.iloc[:1], f], ignore_index=True)


def naive_timestamps(f: pd.DataFrame) -> pd.DataFrame:
    return f.assign(valid_from=f["valid_from"].dt.tz_localize(None))


def missing_hours(f: pd.DataFrame) -> pd.DataFrame:
    return f.drop(index=range(40, 48)).reset_index(drop=True)


def price_above_harmonised_maximum(f: pd.DataFrame) -> pd.DataFrame:
    return f.assign(value=[4000.01, *f["value"][1:]])


CORRUPTIONS: dict[str, tuple[str, Callable[[pd.DataFrame], pd.DataFrame]]] = {
    "string in value": ("price", string_in_value),
    "duplicate timestamp": ("price", duplicate_timestamp),
    "naive timestamps": ("load", naive_timestamps),
    "missing hours": ("load", missing_hours),
    "price above maximum": ("price", price_above_harmonised_maximum),
    "negative load": ("load", lambda f: f.assign(value=-f["value"])),
}


def store(lake_dir: Path, series: str, fetched: smard.SmardDay) -> Path:
    return smard.store_day(lake_dir, series, DAY, fetched, fetched_at=FETCHED_AT)


@pytest.mark.parametrize("case", CORRUPTIONS, ids=list(CORRUPTIONS))
def test_corrupted_file_is_rejected_and_nothing_is_written(tmp_path: Path, case: str) -> None:
    series, corrupt = CORRUPTIONS[case]
    fetched = smard.fetch_day(series, DAY, get=recorded)
    bad = replace(fetched, frame=corrupt(fetched.frame))

    with pytest.raises(contracts.ContractError, match=f"smard/{series} 2025-10-08"):
        store(tmp_path, series, bad)

    assert not (tmp_path / "raw").exists()
    assert not (tmp_path / lake.PROVENANCE_DIR).exists()


@pytest.mark.parametrize(("series", "unit"), [("price", "EUR/MWh"), ("load", "MW")])
def test_clean_fixture_passes_and_is_written(tmp_path: Path, series: str, unit: str) -> None:
    path = store(tmp_path, series, smard.fetch_day(series, DAY, get=recorded))

    written = pd.read_parquet(path)
    assert len(written) == 96
    assert set(written["unit"]) == {unit}
    assert len(lake.read_provenance(tmp_path)) == 1


def test_load_is_converted_from_mwh_per_quarter_hour_to_mean_mw() -> None:
    raw = recorded(f"{smard.BASE_URL}/410/DE-LU/410_DE-LU_quarterhour_1759701600000.json")
    first_mwh = raw["series"][1][1]

    load = smard.fetch_day("load", DAY, get=recorded).frame

    assert load["value"].iloc[0] == pytest.approx(first_mwh * 4)
