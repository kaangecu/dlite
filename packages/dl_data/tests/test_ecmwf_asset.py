"""Weather archive (#25b): daily ECMWF asset writes fields + zone means with provenance."""

import json
from datetime import UTC, datetime
from pathlib import Path

import dagster as dg
import eccodes  # type: ignore[import-untyped]
import numpy as np
import pandas as pd
import pytest
from dl_data import definitions, lake
from dl_data.assets import ecmwf_daily_schedule, ecmwf_ifs_forecast
from dl_data.resources import LakeResource
from dl_data.sources import ecmwf

STEPS = (0, 3)
PARTITION = "2026-10-14"


def grib(value: float) -> bytes:
    """A constant global 0.25° field in ECMWF's layout (constant fields encode tiny)."""
    h = eccodes.codes_grib_new_from_samples("regular_ll_sfc_grib2")
    for key, v in {
        "Ni": 1440, "Nj": 721, "latitudeOfFirstGridPointInDegrees": 90.0,
        "longitudeOfFirstGridPointInDegrees": 0.0, "latitudeOfLastGridPointInDegrees": -90.0,
        "longitudeOfLastGridPointInDegrees": 359.75, "iDirectionIncrementInDegrees": 0.25,
        "jDirectionIncrementInDegrees": 0.25, "jScansPositively": 0,
    }.items():  # fmt: skip
        eccodes.codes_set(h, key, v)
    eccodes.codes_set_values(h, np.full(1440 * 721, value))
    message = bytes(eccodes.codes_get_message(h))
    eccodes.codes_release(h)
    return message


def fake_ecmwf(url: str, byte_range: tuple[int, int] | None = None) -> bytes:
    stem = url.removeprefix(ecmwf.MIRRORS[0] + "/").rsplit(".", 1)[0]
    step = int(stem.rsplit("-", 3)[-3].removesuffix("h"))
    values = {"2t": 281.0, "100u": 3.0, "100v": 4.0, "ssrd": step * 3600 * 100.0}
    blob, index = b"", []
    for param, value in values.items():
        message = grib(value)
        index.append(
            {"param": param, "levtype": "sfc", "_offset": len(blob), "_length": len(message)}
        )
        blob += message
    if url.endswith(".index"):
        return "\n".join(json.dumps(i) for i in index).encode()
    assert byte_range is not None
    return blob[byte_range[0] : byte_range[1] + 1]


def test_asset_materialises_one_partition_with_run_time_as_issued_at(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ecmwf, "STEPS", STEPS)

    result = dg.materialize(
        [ecmwf_ifs_forecast],
        partition_key=PARTITION,
        resources={"lake": LakeResource(lake_dir=str(tmp_path)), "ecmwf_api": fake_ecmwf},
    )

    assert result.success
    root = tmp_path / "raw" / "ecmwf"
    means = pd.read_parquet(root / f"ifs_zone_means/date={PARTITION}/data.parquet")
    fields = pd.read_parquet(root / f"ifs_europe_fields/date={PARTITION}/data.parquet")
    assert set(means["issued_at"]) == {pd.Timestamp("2026-10-14T00:00Z")}
    assert means["issued_at"].iloc[0] < pd.Timestamp(datetime.now(UTC))  # not the fetch time
    assert len(fields) == 4 * len(STEPS) * 153 * 189
    provenance = lake.read_provenance(tmp_path)
    assert sorted(provenance["path"]) == [
        f"raw/ecmwf/ifs_europe_fields/date={PARTITION}/data.parquet",
        f"raw/ecmwf/ifs_zone_means/date={PARTITION}/data.parquet",
    ]
    assert set(provenance["licence_id"]) == {"ecmwf-open-data"}


def test_daily_schedule_runs_at_0900_utc_for_that_days_run() -> None:
    schedule = definitions.defs.get_repository_def().get_schedule_def(ecmwf_daily_schedule.name)
    assert schedule.cron_schedule == "0 9 * * *"
    assert schedule.execution_timezone == "UTC"

    context = dg.build_schedule_context(
        scheduled_execution_time=datetime(2026, 10, 15, 9, 0, tzinfo=UTC)
    )
    requests = list(schedule.evaluate_tick(context).run_requests or [])

    assert [r.partition_key for r in requests] == ["2026-10-15"]


def test_asset_and_schedule_are_registered() -> None:
    repo = definitions.defs.get_repository_def()

    assert ecmwf_ifs_forecast.key in repo.asset_graph.get_all_asset_keys()
    assert repo.has_schedule_def(ecmwf_daily_schedule.name)
    assert "ecmwf_api" in (definitions.defs.resources or {})
