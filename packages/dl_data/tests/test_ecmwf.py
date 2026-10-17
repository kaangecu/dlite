"""Weather archive (#25a): ECMWF open-data fields cropped to Europe and averaged per zone."""

import json
import urllib.error
from datetime import date
from typing import Any

import eccodes  # type: ignore[import-untyped]
import numpy as np
import pandas as pd
import pytest
from dl_data import contracts
from dl_data.sources import ecmwf

DAY = date(2026, 10, 13)
STEPS = (0, 3)
LATS = np.arange(90.0, -90.25, -0.25)  # ECMWF layout: north to south
LONS = np.arange(0.0, 360.0, 0.25)  # 0..359.75, so Europe wraps around 0


def field(param: str, step: int) -> np.ndarray:
    lon = np.where(LONS >= 180, LONS - 360, LONS)
    lon_grid, lat_grid = np.meshgrid(lon, LATS)
    return {
        "2t": 300.0 - lat_grid + 0.01 * lon_grid,  # varies in both directions
        "100u": np.full(lat_grid.shape, 3.0),
        "100v": np.full(lat_grid.shape, 4.0),
        "ssrd": np.full(lat_grid.shape, step * 3600 * 100.0),  # 100 W/m2 mean
        "msl": np.full(lat_grid.shape, 101325.0),  # not requested: must be skipped
    }[param]


def grib(values: np.ndarray) -> bytes:
    h = eccodes.codes_grib_new_from_samples("regular_ll_sfc_grib2")
    for key, value in {
        "Ni": len(LONS),
        "Nj": len(LATS),
        "latitudeOfFirstGridPointInDegrees": 90.0,
        "longitudeOfFirstGridPointInDegrees": 0.0,
        "latitudeOfLastGridPointInDegrees": -90.0,
        "longitudeOfLastGridPointInDegrees": 359.75,
        "iDirectionIncrementInDegrees": 0.25,
        "jDirectionIncrementInDegrees": 0.25,
        "jScansPositively": 0,
        "bitsPerValue": 24,
    }.items():
        eccodes.codes_set(h, key, value)
    eccodes.codes_set_values(h, values.ravel())
    message = bytes(eccodes.codes_get_message(h))
    eccodes.codes_release(h)
    return message


@pytest.fixture(scope="module")
def files() -> dict[str, bytes]:
    """Per step: a .grib2 file of concatenated messages and its .index (ECMWF format)."""
    out = {}
    for step in STEPS:
        stem = f"{DAY:%Y%m%d}/00z/ifs/0p25/oper/{DAY:%Y%m%d}000000-{step}h-oper-fc"
        blob, index = b"", []
        for param in ("msl", "2t", "100u", "100v", "ssrd"):
            message = grib(field(param, step))
            index.append(
                {
                    "param": param,
                    "levtype": "sfc",
                    "step": str(step),
                    "_offset": len(blob),
                    "_length": len(message),
                }
            )
            blob += message
        out[stem + ".grib2"] = blob
        out[stem + ".index"] = "\n".join(json.dumps(i) for i in index).encode()
    return out


def fake_client(files: dict[str, bytes], *, primary_down: bool = False) -> Any:
    def get(url: str, byte_range: tuple[int, int] | None = None) -> bytes:
        if primary_down and url.startswith(ecmwf.MIRRORS[0]):
            raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)  # type: ignore[arg-type]
        mirror = next(m for m in ecmwf.MIRRORS if url.startswith(m))
        body = files[url.removeprefix(mirror + "/")]
        return body if byte_range is None else body[byte_range[0] : byte_range[1] + 1]

    return get


def test_fixture_aggregates_to_the_expected_zone_values(files: dict[str, bytes]) -> None:
    run = ecmwf.fetch_run(DAY, get=fake_client(files), steps=STEPS)
    means = ecmwf.zone_means(run)

    contracts.validate(means, ecmwf.schema(STEPS), "ecmwf zones")
    cells = json.loads(ecmwf.ZONE_CELLS.read_text())["cells"]
    t2m = means[means["variable"] == "t2m"].set_index(["zone", "valid_from"])["value"]
    for zone, zone_cells in cells.items():
        lat, lon = np.array(zone_cells).T
        expected = float(np.mean(300.0 - lat + 0.01 * lon))
        assert t2m[(zone, pd.Timestamp("2026-10-13T03:00Z"))] == pytest.approx(expected, abs=1e-3)
    wind = means[means["variable"] == "wind_speed_100m"]["value"]
    assert wind.to_numpy() == pytest.approx(5.0)
    ssrd = means[means["variable"] == "ssrd_mean"]
    assert ssrd["value"].to_numpy() == pytest.approx(100.0)
    assert set(ssrd["valid_from"]) == {pd.Timestamp("2026-10-13T00:00Z")}  # interval start
    assert set(means["issued_at"]) == {pd.Timestamp("2026-10-13T00:00Z")}  # the run, not fetch


def test_raw_fields_are_cropped_to_europe(files: dict[str, bytes]) -> None:
    raw = ecmwf.fetch_run(DAY, get=fake_client(files), steps=STEPS).fields

    assert sorted(raw["param"].unique()) == ["100u", "100v", "2t", "ssrd"]
    assert raw["lat"].between(34.0, 72.0).all()
    assert raw["lon"].between(-12.0, 35.0).all()
    assert len(raw) == 4 * len(STEPS) * 153 * 189


def test_falls_back_to_data_ecmwf_int_when_the_mirror_fails(files: dict[str, bytes]) -> None:
    run = ecmwf.fetch_run(DAY, get=fake_client(files, primary_down=True), steps=STEPS)

    assert run.source_url.startswith("https://data.ecmwf.int/forecasts/20261013/00z/")


def test_a_missing_zone_value_fails_the_contract(files: dict[str, bytes]) -> None:
    means = ecmwf.zone_means(ecmwf.fetch_run(DAY, get=fake_client(files), steps=STEPS))

    with pytest.raises(contracts.ContractError):
        contracts.validate(means.iloc[1:], ecmwf.schema(STEPS), "ecmwf zones")


def test_get_range_backs_off_and_retries_on_throttling(monkeypatch: pytest.MonkeyPatch) -> None:
    calls, sleeps = [], []

    class Response:
        def __enter__(self) -> "Response":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return b"ok"

    def urlopen(request: Any, timeout: float) -> Response:
        calls.append(request.get_header("Range"))
        if len(calls) < 3:
            raise urllib.error.HTTPError(request.full_url, 503, "Slow Down", {}, None)  # type: ignore[arg-type]
        return Response()

    monkeypatch.setattr(ecmwf.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(ecmwf.time, "sleep", sleeps.append)

    assert ecmwf.get_range("https://example.invalid/f.grib2", (10, 19)) == b"ok"
    assert calls == ["bytes=10-19"] * 3
    assert sleeps == [1.0, 2.0]


def test_get_range_paces_requests_and_caps_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    clock, sleeps, codes = [100.0], [], [503] * 6 + [200]

    class Response:
        def __enter__(self) -> "Response":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return b"ok"

    def urlopen(request: Any, timeout: float) -> Response:
        code = codes.pop(0)
        if code != 200:
            raise urllib.error.HTTPError(request.full_url, code, "Slow Down", {}, None)  # type: ignore[arg-type]
        return Response()

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock[0] += seconds

    monkeypatch.setattr(ecmwf.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(ecmwf.time, "sleep", sleep)
    monkeypatch.setattr(ecmwf.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(ecmwf, "_last_request", 0.0)

    assert ecmwf.get_range("https://example.invalid/a") == b"ok"  # 6 throttles, then ok
    assert sleeps == [1.0, 2.0, 4.0, 8.0, 16.0, 32.0]
    codes.append(200)
    ecmwf.get_range("https://example.invalid/b")  # immediately after: paced
    assert sleeps[-1] == ecmwf.MIN_INTERVAL_S
