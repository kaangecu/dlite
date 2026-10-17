"""Slice 7c part 1: FCR and aFRR capacity in 4-hour blocks with SoC headroom."""

import time

import numpy as np
import pandas as pd
import pytest
from dl_revenue.battery import Battery, optimise_day_ahead

INDEX = pd.date_range("2025-01-01", periods=4, freq="h", tz="UTC")
SWING = pd.Series([0.0, 100.0, 0.0, 100.0], index=INDEX)
FLAT = pd.Series(50.0, index=INDEX)
BATTERY = Battery(power_mw=1.0, energy_mwh=2.0, round_trip_efficiency=1.0, initial_soc=0.5)


def block(fcr: float = 0.0, afrr_pos: float = 0.0, afrr_neg: float = 0.0) -> pd.DataFrame:
    """One 4-hour block starting at INDEX[0]; prices in EUR/MW per block."""
    return pd.DataFrame(
        {"fcr": [fcr], "afrr_pos": [afrr_pos], "afrr_neg": [afrr_neg]}, index=INDEX[:1]
    )


def test_fcr_that_beats_arbitrage_reserves_the_full_block_and_keeps_headroom() -> None:
    result = optimise_day_ahead(SWING, BATTERY, reserve_prices=block(fcr=250.0))

    # arbitrage alone earns 200; 1 MW FCR for the block earns 250 and blocks all trading
    assert result.revenue_eur == pytest.approx(250.0)
    assert list(result.schedule["fcr_mw"]) == pytest.approx([1.0] * 4)
    assert list(result.schedule["net_mw"]) == pytest.approx([0.0] * 4)
    headroom = 1.0 * 0.5  # 1 MW for 30 min each way
    assert result.schedule["soc_mwh"].between(headroom - 1e-9, 2.0 - headroom + 1e-9).all()


def test_fcr_cheaper_than_arbitrage_is_not_bought() -> None:
    result = optimise_day_ahead(SWING, BATTERY, reserve_prices=block(fcr=150.0))

    # revenue = 200 (1 - r) + 150 r, best at r = 0
    assert result.revenue_eur == pytest.approx(200.0)
    assert list(result.schedule["fcr_mw"]) == pytest.approx([0.0] * 4)


def test_afrr_up_is_limited_by_energy_for_the_whole_block() -> None:
    result = optimise_day_ahead(FLAT, BATTERY, reserve_prices=block(afrr_pos=300.0))

    # SoC must cover 4 h of full activation; the final SoC (1 MWh) caps r at 0.25 MW
    assert list(result.schedule["afrr_pos_mw"]) == pytest.approx([0.25] * 4)
    assert result.revenue_eur == pytest.approx(75.0)


def test_zero_reserve_prices_equal_the_day_ahead_only_result() -> None:
    plain = optimise_day_ahead(SWING, BATTERY)
    zero = optimise_day_ahead(SWING, BATTERY, reserve_prices=block())

    assert zero.revenue_eur == pytest.approx(plain.revenue_eur)
    pd.testing.assert_frame_equal(
        zero.schedule[plain.schedule.columns], plain.schedule, check_exact=False
    )


def test_every_step_needs_a_reserve_block() -> None:
    with pytest.raises(ValueError, match="before the first reserve block"):
        optimise_day_ahead(SWING, BATTERY, reserve_prices=block().set_axis(INDEX[1:2]))


@pytest.mark.slow
def test_one_year_with_reserves_solves_in_seconds() -> None:
    index = pd.date_range("2025-01-01", periods=35_040, freq="15min", tz="UTC")
    rng = np.random.default_rng(0)
    prices = pd.Series(60 + 40 * np.sin(2 * np.pi * np.arange(35_040) / 96), index=index)
    prices += rng.normal(0, 15, 35_040)
    blocks = pd.date_range("2025-01-01", periods=35_040 // 16, freq="4h", tz="UTC")
    reserves = pd.DataFrame(
        {name: rng.uniform(0, 40, len(blocks)) for name in ("fcr", "afrr_pos", "afrr_neg")},
        index=blocks,
    )
    battery = Battery(power_mw=1.0, energy_mwh=2.0, round_trip_efficiency=0.88, initial_soc=0.5)

    start = time.perf_counter()
    result = optimise_day_ahead(prices, battery, reserve_prices=reserves)
    elapsed = time.perf_counter() - start

    assert result.solve.termination == "optimal"
    assert elapsed < 10.0, f"took {elapsed:.1f} s"
