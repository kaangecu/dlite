"""Excel annex for a results run: revenue, monthly prices, assumptions, manifest.

Prices are read only through the licence gate (`customer_read`), and every read happens before
the workbook is opened, so a denied series leaves no partial file behind.
"""

from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

import pandas as pd
import psycopg
from dl_data.licence_gate import customer_read

from dl_studies.manifest import MANIFEST_FILE, Manifest
from dl_studies.results import read_run

SHEETS = ("Revenue", "Monthly prices", "Assumptions", "Manifest")


def _monthly_prices(
    conn: psycopg.Connection,
    series: Mapping[str, int],
    *,
    start: datetime,
    end: datetime,
    as_of: datetime,
) -> pd.DataFrame:
    """Mean price per Europe/Berlin month, one column per series label."""
    columns = {}
    for label, series_id in series.items():
        frame = customer_read(conn, series_id, start, end, as_of=as_of)
        month = pd.DatetimeIndex(frame["valid_from"]).tz_convert("Europe/Berlin").strftime("%Y-%m")
        columns[label] = frame.groupby(month)["value"].mean()
    return pd.DataFrame(columns).rename_axis("month").reset_index()


def write_annex(
    conn: psycopg.Connection,
    runs_dir: Path,
    run_id: str,
    price_series: Mapping[str, int],
    path: Path,
    *,
    start: datetime,
    end: datetime,
    as_of: datetime,
) -> Path:
    manifest = Manifest.read(runs_dir / run_id / MANIFEST_FILE)
    sheets = {
        "Revenue": read_run(runs_dir, run_id, "revenue"),
        "Monthly prices": _monthly_prices(conn, price_series, start=start, end=end, as_of=as_of),
        "Assumptions": read_run(runs_dir, run_id, "assumptions"),
        "Manifest": pd.DataFrame(list(manifest.model_dump().items()), columns=["field", "value"]),
    }
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name in SHEETS:
            sheets[name].to_excel(writer, sheet_name=name, index=False)
    return path
