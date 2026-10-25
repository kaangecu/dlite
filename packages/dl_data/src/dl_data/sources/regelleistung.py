"""regelleistung.net capacity auction results: FCR and aFRR, German prices per 4-hour product.

Public download used by the site's data center (returns .xlsx whatever format is asked):
    {BASE_URL}?date=YYYY-MM-DD&exportFormat=xlsx&market=CAPACITY&productTypes=FCR|aFRR
Products are 4-hour blocks of the Europe/Berlin delivery day since 2020-07-01: FCR is
symmetric (NEGPOS_hh_hh), aFRR has POS_ and NEG_ products. Column names and units changed over
time (`DE_` vs `GERMANY_`, EUR/MW vs (EUR/MW)/h), so prices are found by pattern and the
unit is read from the header.
"""

import io
import re
import urllib.request
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import pandera.pandas as pa

from dl_data import contracts, lake

BASE_URL = (
    "https://www.regelleistung.net/apps/cpp-publisher/api/v1/download/tenders/resultsoverview"
)
LICENCE_ID = "regelleistung-net-terms"
BLOCKS = ["00_04", "04_08", "08_12", "12_16", "16_20", "20_24"]
PRODUCTS = {
    "fcr": [f"NEGPOS_{b}" for b in BLOCKS],
    "afrr": [f"{d}_{b}" for d in ("NEG", "POS") for b in BLOCKS],
}
PRODUCT_TYPES = {"fcr": "FCR", "afrr": "aFRR"}
# FCR is pay-as-cleared: one settlement price. aFRR is pay-as-bid: average and marginal.
PRICE_COLUMNS = {
    "fcr": {"value": r"(GERMANY|DE)_SETTLEMENTCAPACITY_PRICE_\[(.+)\]"},
    "afrr": {
        "value": r"GERMANY_AVERAGE_CAPACITY_PRICE_\[(.+)\]",
        "marginal_value": r"GERMANY_MARGINAL_CAPACITY_PRICE_\[(.+)\]",
    },
}
UNITS = ["EUR/MW", "(EUR/MW)/h"]
BERLIN = ZoneInfo("Europe/Berlin")

type BytesGetter = Callable[[str], bytes]


def get_bytes(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 (fixed https base)
        return bytes(response.read())


@dataclass(frozen=True)
class RegelleistungDay:
    """One delivery day: `valid_from` (block start, UTC), `product`, `value`, `unit`."""

    frame: pd.DataFrame
    source_url: str


def fetch_day(series: str, day: date, get: BytesGetter = get_bytes) -> RegelleistungDay:
    url = (
        f"{BASE_URL}?date={day.isoformat()}&exportFormat=xlsx&market=CAPACITY"
        f"&productTypes={PRODUCT_TYPES[series]}"
    )
    with warnings.catch_warnings():  # the TSO files carry no default cell style; harmless
        warnings.filterwarnings("ignore", "Workbook contains no default style", UserWarning)
        sheet = pd.read_excel(io.BytesIO(get(url)), engine="openpyxl")
    product = sheet["PRODUCTNAME" if "PRODUCTNAME" in sheet else "PRODUCT"].astype(str)
    hours = product.str.extract(r"_(\d\d)_\d\d$")[0].astype(float).fillna(0).astype(int)
    frame = pd.DataFrame(
        {
            "valid_from": [
                datetime.combine(day, time(h), BERLIN).astimezone(ZoneInfo("UTC")) for h in hours
            ],
            "product": product,
        }
    )
    frame["valid_from"] = pd.to_datetime(frame["valid_from"], utc=True)
    unit = ""
    for name, pattern in PRICE_COLUMNS[series].items():
        (column,) = [c for c in sheet.columns if re.fullmatch(pattern, str(c))]
        frame[name] = sheet[column].astype("float64")
        unit = re.fullmatch(pattern, str(column)).groups()[-1]  # type: ignore[union-attr]
    frame["unit"] = unit
    return RegelleistungDay(
        frame=frame.sort_values(["valid_from", "product"], ignore_index=True), source_url=url
    )


def schema(series: str, day: date) -> pa.DataFrameSchema:
    """Every product of the day exactly once, known codes only, block start in UTC."""
    products = PRODUCTS[series]
    columns = {
        "valid_from": pa.Column(checks=pa.Check(contracts.is_utc, error="must be tz-aware UTC")),
        "product": pa.Column(checks=pa.Check.isin(products), unique=True),
        "value": pa.Column("float64"),
        "unit": pa.Column(checks=pa.Check.isin(UNITS)),
    }
    if series == "afrr":
        columns["marginal_value"] = pa.Column("float64")
    return pa.DataFrameSchema(
        columns,
        checks=pa.Check(
            lambda df: set(df["product"]) == set(products), error=f"needs all of {products}"
        ),
        strict=True,
    )


def store_day(
    lake_dir: Path, series: str, day: date, fetched: RegelleistungDay, *, fetched_at: datetime
) -> Path:
    """Validate against the contract, then write the partition; a rejected day writes nothing."""
    label = f"regelleistung/{series} {day.isoformat()}"
    frame = contracts.validate(fetched.frame, schema(series, day), label)
    return lake.write_partition(
        lake_dir,
        source="regelleistung",
        series=series,
        day=day,
        frame=frame,
        source_url=fetched.source_url,
        licence_id=LICENCE_ID,
        fetched_at=fetched_at,
    )
