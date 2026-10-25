"""Slice 7b: battery LP v1, day-ahead arbitrage on a given price path."""

import math
import time

import numpy as np
import pandas as pd
import pytest
from dl_revenue.battery import Battery, optimise_day_ahead

TOY_PRICES = pd.Series(
    [10.0, 50.0, 0.0, 100.0], index=pd.date_range("2025-01-01", periods=4, freq="h", tz="UTC")
)


def test_toy_lossless_buys_low_sells_high() -> None:
    battery = Battery(power_mw=1.0, energy_mwh=1.0, round_trip_efficiency=1.0, initial_soc=0.0)

    result = optimise_day_ahead(TOY_PRICES, battery)

    # buy 1 MWh at 10, sell at 50, buy at 0, sell at 100
    assert result.revenue_eur == pytest.approx(140.0)
    s = result.schedule
    assert list(s["charge_mw"]) == pytest.approx([1.0, 0.0, 1.0, 0.0])
    assert list(s["discharge_mw"]) == pytest.approx([0.0, 1.0, 0.0, 1.0])
    assert list(s["soc_mwh"]) == pytest.approx([1.0, 0.0, 1.0, 0.0])


def test_toy_with_90_percent_round_trip_efficiency() -> None:
    battery = Battery(power_mw=1.0, energy_mwh=1.0, round_trip_efficiency=0.9, initial_soc=0.0)
    eta = math.sqrt(0.9)  # charge and discharge efficiency each

    result = optimise_day_ahead(TOY_PRICES, battery)

    # Keep 1 - eta MWh past the 50 EUR hour so the 0 EUR hour can fill the battery to 1 MWh:
    # revenue = -10*1 + 50*(1.8 - eta) + 100*eta = 80 + 50*eta
    assert result.revenue_eur == pytest.approx(80.0 + 50.0 * eta)
    s = result.schedule
    assert list(s["charge_mw"]) == pytest.approx([1.0, 0.0, 1.0, 0.0])
    assert list(s["discharge_mw"]) == pytest.approx([0.0, 1.8 - eta, 0.0, eta])
    assert list(s["soc_mwh"]) == pytest.approx([eta, 1.0 - eta, 1.0, 0.0], abs=1e-9)


def test_start_and_end_state_of_charge_are_equal() -> None:
    battery = Battery(power_mw=1.0, energy_mwh=2.0, round_trip_efficiency=0.85, initial_soc=0.5)

    result = optimise_day_ahead(TOY_PRICES, battery)

    assert result.schedule["soc_mwh"].iloc[-1] == pytest.approx(1.0)
    assert result.schedule["soc_mwh"].between(-1e-9, 2.0 + 1e-9).all()


@pytest.mark.slow
def test_one_year_at_15_minutes_solves_in_under_10_seconds() -> None:
    index = pd.date_range("2025-01-01", periods=35_040, freq="15min", tz="UTC")
    rng = np.random.default_rng(0)
    daily = 60 + 40 * np.sin(2 * np.pi * np.arange(35_040) / 96)
    prices = pd.Series(daily + rng.normal(0, 15, 35_040), index=index)
    battery = Battery(power_mw=1.0, energy_mwh=2.0, round_trip_efficiency=0.88, initial_soc=0.5)

    start = time.perf_counter()
    result = optimise_day_ahead(prices, battery)
    elapsed = time.perf_counter() - start

    assert result.solve.termination == "optimal"
    assert result.revenue_eur > 0
    assert elapsed < 10.0, f"took {elapsed:.1f} s"
