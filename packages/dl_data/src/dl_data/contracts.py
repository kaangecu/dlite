"""Data contracts: every ingested time series passes a pandera schema before the lake write.

Shared shape: columns `valid_from` (tz-aware UTC, strictly increasing, unique, covering
[start, end) at a fixed frequency with no gaps), `value` (float, no nulls) and `unit`.
Each source adds its own value checks.
"""

from datetime import datetime

import pandas as pd
import pandera.pandas as pa
from pandera.errors import SchemaErrors


class ContractError(ValueError):
    """An ingested table broke its data contract; nothing was written."""


def _is_utc(s: pd.Series) -> bool:
    return isinstance(s.dtype, pd.DatetimeTZDtype) and str(s.dtype.tz) == "UTC"


def timeseries_schema(
    *, unit: str, value_checks: list[pa.Check], start: datetime, end: datetime, freq: str
) -> pa.DataFrameSchema:
    expected = pd.date_range(start, end, freq=freq, inclusive="left").tz_convert("UTC")

    def covers(df: pd.DataFrame) -> bool:
        try:
            return len(df) == len(expected) and bool((df["valid_from"] == expected).all())
        except TypeError:  # naive timestamps cannot be compared; _is_utc reports them
            return False

    return pa.DataFrameSchema(
        {
            "valid_from": pa.Column(
                checks=[
                    pa.Check(_is_utc, error="valid_from must be tz-aware UTC"),
                    pa.Check(lambda s: s.is_monotonic_increasing, error="must be increasing"),
                ],
                unique=True,
            ),
            "value": pa.Column("float64", checks=value_checks),
            "unit": pa.Column(checks=pa.Check.eq(unit)),
        },
        checks=pa.Check(covers, error=f"valid_from must cover [{start}, {end}) every {freq}"),
        strict=True,
    )


def validate(frame: pd.DataFrame, schema: pa.DataFrameSchema, label: str) -> pd.DataFrame:
    """Validate all checks at once; raise ContractError listing every failure."""
    try:
        return schema.validate(frame, lazy=True)
    except SchemaErrors as err:
        failures = err.failure_cases[["column", "check", "failure_case"]].drop_duplicates(
            ["column", "check"]
        )
        raise ContractError(f"{label} rejected:\n{failures.to_string(index=False)}") from err
