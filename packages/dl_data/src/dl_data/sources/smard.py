"""SMARD chart-data client: DE-LU day-ahead price and grid load (Bundesnetzagentur).

Endpoints as documented at https://smard.api.bund.dev/ (data licence CC BY 4.0,
https://www.smard.de/en/datennutzung):
    index:  {BASE_URL}/{filter}/{region}/index_{resolution}.json -> {"timestamps": [ms, ...]}
    series: {BASE_URL}/{filter}/{region}/{filter}_{region}_{resolution}_{timestamp}.json
Each series file covers one week starting Monday 00:00 Europe/Berlin, as [[ms_utc, value], ...].
"""

import json
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import pandera.pandas as pa

from dl_data import contracts, lake

BASE_URL = "https://www.smard.de/app/chart_data"
LICENCE_ID = "CC-BY-4.0"
REGION = "DE-LU"
RESOLUTION = "quarterhour"
# SMARD filter ids: 4169 = day-ahead price DE-LU (EUR/MWh), 410 = total grid load (MWh).
FILTERS = {"price": 4169, "load": 410}
UNITS = {"price": "EUR/MWh", "load": "MW"}
# SMARD reports load as energy per quarter-hour (MWh); x4 gives the mean power (MW).
TO_UNIT = {"price": 1.0, "load": 4.0}
# SDAC reference harmonised min/max clearing price, ACER Decision 02/2026 Annex I Art. 3.
VALUE_CHECKS = {"price": [pa.Check.in_range(-500.0, 4000.0)], "load": [pa.Check.ge(0.0)]}
BERLIN = ZoneInfo("Europe/Berlin")

type JsonGetter = Callable[[str], Any]


def get_json(url: str) -> Any:
    with urllib.request.urlopen(url, timeout=30) as response:  # noqa: S310 (fixed https base)
        return json.load(response)


@dataclass(frozen=True)
class SmardDay:
    """One delivery day of one series: columns `valid_from` (UTC), `value` and `unit`."""

    frame: pd.DataFrame
    source_url: str


def _ms(moment: datetime) -> int:
    return int(moment.timestamp() * 1000)


def _day_bounds(day: date) -> tuple[datetime, datetime]:
    return datetime.combine(day, time(), BERLIN), datetime.combine(
        day + timedelta(days=1), time(), BERLIN
    )


def fetch_day(series: str, day: date, get: JsonGetter = get_json) -> SmardDay:
    """Fetch one Europe/Berlin delivery day; it never spans two weekly files."""
    filter_id = FILTERS[series]
    start, end = (_ms(t) for t in _day_bounds(day))
    base = f"{BASE_URL}/{filter_id}/{REGION}"
    weeks = [t for t in get(f"{base}/index_{RESOLUTION}.json")["timestamps"] if t <= start]
    if not weeks:
        raise ValueError(f"SMARD has no {series} data for {day}")
    url = f"{base}/{filter_id}_{REGION}_{RESOLUTION}_{max(weeks)}.json"
    rows = [(t, v) for t, v in get(url)["series"] if start <= t < end]
    frame = pd.DataFrame(
        {
            "valid_from": pd.to_datetime([t for t, _ in rows], unit="ms", utc=True),
            "value": pd.Series([v for _, v in rows], dtype="float64") * TO_UNIT[series],
            "unit": UNITS[series],
        }
    )
    return SmardDay(frame=frame, source_url=url)


def schema(series: str, day: date) -> pa.DataFrameSchema:
    start, end = _day_bounds(day)
    return contracts.timeseries_schema(
        unit=UNITS[series], value_checks=VALUE_CHECKS[series], start=start, end=end, freq="15min"
    )


def store_day(
    lake_dir: Path, series: str, day: date, fetched: SmardDay, *, fetched_at: datetime
) -> Path:
    """Validate against the contract, then write the partition; a rejected day writes nothing."""
    label = f"smard/{series} {day.isoformat()}"
    frame = contracts.validate(fetched.frame, schema(series, day), label)
    return lake.write_partition(
        lake_dir,
        source="smard",
        series=series,
        day=day,
        frame=frame,
        source_url=fetched.source_url,
        licence_id=LICENCE_ID,
        fetched_at=fetched_at,
    )
