"""Back-test metrics on a model vs an actual price series, and the golden-file check.

Every metric is an error (lower is better) between two price series on the same UTC index.
Days and months are Europe/Berlin market days.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import pandas as pd
import yaml  # type: ignore[import-untyped]
from pydantic import BaseModel, ConfigDict, Field

Metric = Literal[
    "monthly_mean_mae", "daily_spread_mae", "negative_hours_abs_error", "duration_curve_rmse"
]
BERLIN = "Europe/Berlin"


def _local_index(s: pd.Series) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(s.index).tz_convert(BERLIN)


def monthly_mean_mae(model: pd.Series, actual: pd.Series) -> float:
    """Mean absolute error of monthly mean prices (EUR/MWh)."""
    m, a = (s.groupby(_local_index(s).strftime("%Y-%m")).mean() for s in (model, actual))
    return float((m - a).abs().mean())


def daily_spread_mae(model: pd.Series, actual: pd.Series) -> float:
    """Mean absolute error of the daily max-min spread (EUR/MWh)."""

    def spread(s: pd.Series) -> pd.Series:
        days = s.groupby(_local_index(s).date)
        return days.max() - days.min()

    return float((spread(model) - spread(actual)).abs().mean())


def negative_hours_abs_error(model: pd.Series, actual: pd.Series) -> float:
    """Absolute difference in hours with a price below zero (15-min intervals count 0.25 h)."""

    def hours(s: pd.Series) -> float:
        step_h = (s.index[1] - s.index[0]) / pd.Timedelta(hours=1)
        return float((s < 0).sum() * step_h)

    return abs(hours(model) - hours(actual))


def duration_curve_rmse(model: pd.Series, actual: pd.Series) -> float:
    """RMSE between the price duration curves (each sorted high to low, compared by rank)."""
    if len(model) != len(actual):
        raise ValueError("duration curves need series of equal length")
    m, a = (np.sort(s.to_numpy())[::-1] for s in (model, actual))
    return float(np.sqrt(np.mean((m - a) ** 2)))


class GoldenMetric(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    metric: Metric
    period: Annotated[str, Field(min_length=1)]
    value: float
    tolerance: Annotated[float, Field(ge=0)] | None  # None until the partner sets it (#19)
    set_by: str | None


class GoldenFile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    manifest_hash: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    metrics: list[GoldenMetric]


class Comparison(BaseModel):
    metric: Metric
    period: str
    golden: float
    current: float | None
    delta: float | None  # current - golden; positive is worse
    tolerance: float | None
    passed: bool


def load_golden(path: Path) -> GoldenFile:
    with path.open() as f:
        return GoldenFile.model_validate(yaml.safe_load(f))


def compare(current: Mapping[tuple[str, str], float], golden: GoldenFile) -> list[Comparison]:
    """Per golden metric: pass when current <= golden + tolerance. Unset tolerance fails."""
    results = []
    for g in golden.metrics:
        value = current.get((g.metric, g.period))
        delta = None if value is None else value - g.value
        passed = delta is not None and g.tolerance is not None and delta <= g.tolerance
        results.append(
            Comparison(
                metric=g.metric,
                period=g.period,
                golden=g.value,
                current=value,
                delta=delta,
                tolerance=g.tolerance,
                passed=passed,
            )
        )
    return results
