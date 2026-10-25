"""Golden back-test metrics: hand-checked values, golden file format and comparison."""

import math
from pathlib import Path

import pandas as pd
import pytest
from dl_studies import metrics
from pydantic import ValidationError

# Three Berlin days, 2024-01-30 .. 2024-02-01 (CET = UTC+1), hourly, spanning a month end.
INDEX = pd.date_range("2024-01-29T23:00Z", periods=72, freq="h")


def days(*halves: list[float]) -> pd.Series:
    """Build 72 hourly values from per-day blocks."""
    values = [v for block in halves for v in block]
    assert len(values) == 72
    return pd.Series(values, index=INDEX, dtype="float64")


# actual: Jan30 12x10 + 12x30 | Jan31 12x-10 + 12x50 | Feb01 24x40
ACTUAL = days([10.0] * 12 + [30.0] * 12, [-10.0] * 12 + [50.0] * 12, [40.0] * 24)
# model:  Jan30 24x20 | Jan31 12x0 + 12x40 | Feb01 6x-20 + 6x20 + 12x40
MODEL = days([20.0] * 24, [0.0] * 12 + [40.0] * 12, [-20.0] * 6 + [20.0] * 6 + [40.0] * 12)


def test_monthly_mean_error() -> None:
    # Jan: actual 20 vs model 20 -> 0; Feb: actual 40 vs model 20 -> 20; mean = 10
    assert metrics.monthly_mean_mae(MODEL, ACTUAL) == pytest.approx(10.0)


def test_daily_spread_error() -> None:
    # spreads actual 20, 60, 0 vs model 0, 40, 60 -> |20| + |20| + |60| over 3 days
    assert metrics.daily_spread_mae(MODEL, ACTUAL) == pytest.approx(100.0 / 3)


def test_negative_price_hours_error() -> None:
    # actual 12 h below zero (Jan31), model 6 h (Feb01)
    assert metrics.negative_hours_abs_error(MODEL, ACTUAL) == pytest.approx(6.0)


def test_negative_hours_count_quarter_hours_as_quarter_hours() -> None:
    quarter = pd.Series(
        [-1.0, -1.0, 5.0, 5.0], index=pd.date_range("2025-10-01", periods=4, freq="15min", tz="UTC")
    )
    zero = quarter.clip(lower=0.0)

    assert metrics.negative_hours_abs_error(zero, quarter) == pytest.approx(0.5)


def test_duration_curve_error() -> None:
    # rank-aligned squared differences sum to 9600 over 72 ranks (see PR for the table)
    assert metrics.duration_curve_rmse(MODEL, ACTUAL) == pytest.approx(math.sqrt(9600 / 72))


GOLDEN = """\
manifest_hash: {sha}
metrics:
  - metric: monthly_mean_mae
    period: 2023-01/2025-12
    value: 10.0
    tolerance: 1.0
    set_by: partner
  - metric: negative_hours_abs_error
    period: 2023-01/2025-12
    value: 6.0
    tolerance: null
    set_by: null
""".format(sha="a" * 64)


def golden(tmp_path: Path, text: str = GOLDEN) -> metrics.GoldenFile:
    path = tmp_path / "golden.yaml"
    path.write_text(text)
    return metrics.load_golden(path)


def test_compare_fails_when_worse_than_tolerance_and_passes_when_better(tmp_path: Path) -> None:
    gold = golden(tmp_path)
    period = "2023-01/2025-12"

    worse = metrics.compare({("monthly_mean_mae", period): 11.5}, gold)[0]
    better = metrics.compare({("monthly_mean_mae", period): 8.0}, gold)[0]
    within = metrics.compare({("monthly_mean_mae", period): 10.9}, gold)[0]

    assert (worse.passed, worse.delta) == (False, pytest.approx(1.5))
    assert (better.passed, better.delta) == (True, pytest.approx(-2.0))
    assert within.passed is True


def test_unset_tolerance_or_missing_current_value_fails(tmp_path: Path) -> None:
    results = metrics.compare(
        {("negative_hours_abs_error", "2023-01/2025-12"): 0.0}, golden(tmp_path)
    )

    assert [(r.metric, r.passed) for r in results] == [
        ("monthly_mean_mae", False),  # no current value
        ("negative_hours_abs_error", False),  # tolerance not set yet
    ]


def test_unknown_metric_name_fails_validation(tmp_path: Path) -> None:
    with pytest.raises(ValidationError, match="monthly_median"):
        golden(tmp_path, GOLDEN.replace("metric: monthly_mean_mae", "metric: monthly_median"))
