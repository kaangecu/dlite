"""ECMWF open data (IFS, 0.25°, CC BY 4.0): 00z forecast fields cropped to Europe, zone means.

Files, one per forecast step (https://www.ecmwf.int/en/forecasts/datasets/open-data):
    {mirror}/{YYYYMMDD}/00z/ifs/0p25/oper/{YYYYMMDD}000000-{step}h-oper-fc.{index,grib2}
The `.index` lists each GRIB message's byte offset and length, so only the four fields used
here are downloaded (HTTP Range). ECMWF's AWS Open Data mirror is tried first, data.ecmwf.int
second (the latter throttles automated clients).

Zone means are unweighted means over the 0.25° cells whose centre lies in the zone
(`ecmwf_zone_cells.json`, built by scripts/build_ecmwf_zone_cells.py from Natural Earth).
"""

import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

import eccodes  # type: ignore[import-untyped]
import numpy as np
import pandas as pd
import pandera.pandas as pa

from dl_data import contracts

MIRRORS = [
    "https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com",
    "https://data.ecmwf.int/forecasts",
]
LICENCE_ID = "ecmwf-open-data"
STEPS = tuple(range(0, 49, 3))  # the 00z run out to D+1 midnight UTC
PARAMS = ("2t", "100u", "100v", "ssrd")
UNITS = {"t2m": "K", "wind_speed_100m": "m/s", "ssrd_mean": "W/m2"}
ZONE_CELLS = Path(__file__).with_name("ecmwf_zone_cells.json")
_GRID = json.loads(ZONE_CELLS.read_text())["grid"]
LAT_MIN, LAT_MAX = _GRID["lat"]
LON_MIN, LON_MAX = _GRID["lon"]
USER_AGENT = "dlite/0.0 (+https://github.com/kaangecu/dlite)"
RETRIES = 6  # waits 1, 2, 4, 8, 16, 32 s (each capped at MAX_BACKOFF_S)
MAX_BACKOFF_S = 60.0
MIN_INTERVAL_S = 0.5  # at most ~2 requests/s: the mirrors throttle bursts
_last_request = float("-inf")

type RangeGetter = Callable[[str, tuple[int, int] | None], bytes]


def get_range(url: str, byte_range: tuple[int, int] | None = None) -> bytes:
    """GET (optionally one byte range), paced to ~2 requests/s; backs off on 429/503."""
    global _last_request  # one process-wide pace for both mirrors
    headers = {"User-Agent": USER_AGENT}
    if byte_range is not None:
        headers["Range"] = f"bytes={byte_range[0]}-{byte_range[1]}"
    request = urllib.request.Request(url, headers=headers)  # noqa: S310 (fixed https mirrors)
    for attempt in range(RETRIES + 1):
        wait = MIN_INTERVAL_S - (time.monotonic() - _last_request)
        if wait > 0:
            time.sleep(wait)
        _last_request = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310
                return bytes(response.read())
        except urllib.error.HTTPError as err:
            if err.code not in (429, 503) or attempt == RETRIES:
                raise
            retry_after = err.headers.get("Retry-After") if err.headers else None
            time.sleep(min(float(retry_after) if retry_after else 2.0**attempt, MAX_BACKOFF_S))
            _last_request = float("-inf")  # the backoff already spaced the next request
    raise AssertionError("unreachable")


@dataclass(frozen=True)
class ForecastRun:
    """`fields`: param, step (h), lat, lon, value (float32) over the Europe box."""

    run_time: datetime
    fields: pd.DataFrame
    source_url: str


def _decode(message: bytes) -> pd.DataFrame:
    h = eccodes.codes_new_from_message(message)
    try:
        ni, nj = eccodes.codes_get(h, "Ni"), eccodes.codes_get(h, "Nj")
        lat0 = eccodes.codes_get(h, "latitudeOfFirstGridPointInDegrees")
        lon0 = eccodes.codes_get(h, "longitudeOfFirstGridPointInDegrees")
        dlat = eccodes.codes_get(h, "jDirectionIncrementInDegrees")
        dlon = eccodes.codes_get(h, "iDirectionIncrementInDegrees")
        north_to_south = eccodes.codes_get(h, "jScansPositively") == 0
        values = eccodes.codes_get_values(h).reshape(nj, ni)
    finally:
        eccodes.codes_release(h)
    lats = np.round(lat0 + (-1 if north_to_south else 1) * dlat * np.arange(nj), 4)
    lons = np.round((lon0 + dlon * np.arange(ni) + 180.0) % 360.0 - 180.0, 4)
    rows = (lats >= LAT_MIN) & (lats <= LAT_MAX)
    cols = (lons >= LON_MIN) & (lons <= LON_MAX)
    lon_grid, lat_grid = np.meshgrid(lons[cols], lats[rows])
    return pd.DataFrame(
        {
            "lat": lat_grid.ravel(),
            "lon": lon_grid.ravel(),
            "value": values[np.ix_(rows, cols)].ravel().astype("float32"),
        }
    )


def fetch_run(
    day: date, get: RangeGetter = get_range, steps: tuple[int, ...] = STEPS
) -> ForecastRun:
    """Download the 00z run of `day`: the four fields at every step, cropped to Europe."""
    frames, served_by = [], ""
    for step in steps:
        stem = f"{day:%Y%m%d}/00z/ifs/0p25/oper/{day:%Y%m%d}000000-{step}h-oper-fc"
        for mirror in MIRRORS:
            try:
                text = get(f"{mirror}/{stem}.index", None).decode()
                break
            except urllib.error.URLError:
                if mirror == MIRRORS[-1]:
                    raise
        served_by = served_by or mirror
        for entry in (json.loads(line) for line in text.splitlines() if line.strip()):
            if entry["param"] in PARAMS and entry["levtype"] == "sfc":
                start = int(entry["_offset"])
                message = get(f"{mirror}/{stem}.grib2", (start, start + int(entry["_length"]) - 1))
                frames.append(_decode(message).assign(param=entry["param"], step=step))
    fields = pd.concat(frames, ignore_index=True)[["param", "step", "lat", "lon", "value"]]
    run_time = datetime(day.year, day.month, day.day, tzinfo=UTC)
    return ForecastRun(run_time, fields, f"{served_by}/{day:%Y%m%d}/00z/ifs/0p25/oper/")


def zone_means(run: ForecastRun) -> pd.DataFrame:
    """Per zone and time: t2m (K), 100 m wind speed (m/s), mean solar radiation (W/m2).

    t2m and wind are instantaneous at the step. ssrd is accumulated since the run start, so
    its mean over [previous step, step) is the difference over the interval in seconds,
    labelled with the interval start.
    """
    cells = pd.DataFrame(
        [
            (zone, lat, lon)
            for zone, points in json.loads(ZONE_CELLS.read_text())["cells"].items()
            for lat, lon in points
        ],
        columns=["zone", "lat", "lon"],
    )
    wide = run.fields.pivot_table(index=["lat", "lon", "step"], columns="param", values="value")
    wide = wide.astype("float64").sort_index()
    per_cell = pd.DataFrame(
        {
            "t2m": wide["2t"],
            "wind_speed_100m": np.hypot(wide["100u"], wide["100v"]),
        }
    ).reset_index()
    ssrd = wide["ssrd"].reset_index()
    ssrd["seconds"] = ssrd.groupby(["lat", "lon"])["step"].diff() * 3600
    ssrd["ssrd_mean"] = ssrd.groupby(["lat", "lon"])["ssrd"].diff() / ssrd["seconds"]
    ssrd["step"] = ssrd["step"] - ssrd["seconds"] / 3600  # label: interval start
    long = pd.concat(
        [
            per_cell.melt(id_vars=["lat", "lon", "step"], var_name="variable"),
            ssrd.dropna(subset=["ssrd_mean"]).assign(
                variable="ssrd_mean", value=lambda f: f["ssrd_mean"]
            )[["lat", "lon", "step", "variable", "value"]],
        ]
    )
    means = (
        long.merge(cells, on=["lat", "lon"])
        .groupby(["zone", "variable", "step"])
        .agg(value=("value", "mean"))
        .reset_index()
    )
    means["valid_from"] = run.run_time + pd.to_timedelta(means["step"], unit="h")
    means["issued_at"] = pd.Timestamp(run.run_time)
    means["unit"] = means["variable"].map(UNITS)
    return means[["issued_at", "valid_from", "zone", "variable", "value", "unit"]]


def schema(steps: tuple[int, ...] = STEPS) -> pa.DataFrameSchema:
    """Every zone x variable x time exactly once (ssrd has one value fewer: it's interval means)."""
    zones = sorted(json.loads(ZONE_CELLS.read_text())["cells"])
    expected_rows = len(zones) * (2 * len(steps) + len(steps) - 1)
    return pa.DataFrameSchema(
        {
            "issued_at": pa.Column(checks=pa.Check(contracts.is_utc, error="must be UTC")),
            "valid_from": pa.Column(checks=pa.Check(contracts.is_utc, error="must be UTC")),
            "zone": pa.Column(checks=pa.Check.isin(zones)),
            "variable": pa.Column(checks=pa.Check.isin(list(UNITS))),
            "value": pa.Column("float64", checks=pa.Check(np.isfinite, element_wise=False)),
            "unit": pa.Column(checks=pa.Check.isin(list(UNITS.values()))),
        },
        checks=[
            pa.Check(lambda df: len(df) == expected_rows, error=f"needs {expected_rows} rows"),
            pa.Check(lambda df: (df["unit"] == df["variable"].map(UNITS)).all(), error="unit"),
            pa.Check(lambda df: df["issued_at"].nunique() == 1, error="one issued_at per run"),
        ],
        unique=["zone", "variable", "valid_from"],
        strict=True,
    )
