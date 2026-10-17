"""Battery LP v1: day-ahead arbitrage on a given price path (perfect foresight).

Storage formulation as in PyPSA's StorageUnit (https://docs.pypsa.org/latest/user-guide/
optimization/storage/): state of charge
    soc[t] = soc[t-1] + eta_c * charge[t] * dt - discharge[t] / eta_d * dt
with the round-trip efficiency split evenly, eta_c = eta_d = sqrt(round_trip_efficiency).
The final state of charge equals the initial one, so no energy is sold out of the start state.

Optional reserves (capacity only; activation energy is out of scope): FCR (symmetric) and aFRR
up/down, each constant over a 4-hour block. Reserved power is withheld from trading in its
direction, and the SoC keeps enough energy (headroom) to deliver it for a set duration.
"""

import math
from dataclasses import dataclass

import linopy
import numpy as np
import pandas as pd
from dl_model.solver import HighsSolver, Solver, SolveResult

TIME = "time"
RESERVES = ("fcr", "afrr_pos", "afrr_neg")
BLOCK = pd.Timedelta(hours=4)
# SO GL (Regulation (EU) 2017/1485) Art. 156(10): FCR providers with limited energy reservoirs
# must sustain full activation for 15-30 min; the Continental Europe value is still pending
# (referred to ACER, July 2026), so the conservative 30 min is the default.
FCR_DURATION_H = 0.5
# No verified German PQ figure for aFRR storage: default to the physical worst case, full
# activation for the whole 4-hour product. Lower it with the TSO's PQ document.
AFRR_DURATION_H = 4.0


@dataclass(frozen=True)
class Battery:
    power_mw: float
    energy_mwh: float
    round_trip_efficiency: float
    initial_soc: float = 0.5  # fraction of energy_mwh, also the required final state

    def __post_init__(self) -> None:
        if self.power_mw <= 0 or self.energy_mwh <= 0:
            raise ValueError("power_mw and energy_mwh must be positive")
        if not 0 < self.round_trip_efficiency <= 1:
            raise ValueError("round_trip_efficiency must be in (0, 1]")
        if not 0 <= self.initial_soc <= 1:
            raise ValueError("initial_soc must be in [0, 1]")


@dataclass(frozen=True)
class BatteryResult:
    schedule: pd.DataFrame  # charge_mw, discharge_mw, net_mw (export positive), soc_mwh
    revenue_eur: float
    solve: SolveResult


def _block_of_step(index: pd.DatetimeIndex, blocks: pd.DatetimeIndex) -> np.ndarray:
    position = blocks.searchsorted(index, side="right") - 1
    if (position < 0).any():
        raise ValueError("price steps start before the first reserve block")
    if ((index - blocks[position]) >= BLOCK).any():
        raise ValueError("some price steps are not covered by a 4-hour reserve block")
    return np.asarray(position)


def optimise_day_ahead(
    prices: pd.Series,
    battery: Battery,
    solver: Solver | None = None,
    *,
    reserve_prices: pd.DataFrame | None = None,
    fcr_duration_h: float = FCR_DURATION_H,
    afrr_duration_h: float = AFRR_DURATION_H,
) -> BatteryResult:
    """Maximise DA revenue (and reserve capacity revenue) on a regular UTC price index.

    `prices` in EUR/MWh. `reserve_prices`: index = 4-hour block starts (UTC), columns
    `fcr`, `afrr_pos`, `afrr_neg` in EUR/MW per block.
    """
    index = pd.DatetimeIndex(prices.index, name=TIME)
    dt = (index[1] - index[0]) / pd.Timedelta(hours=1)
    eta = math.sqrt(battery.round_trip_efficiency)
    soc_start = battery.initial_soc * battery.energy_mwh
    price = pd.Series(prices.to_numpy(), index=index)

    m = linopy.Model()
    charge = m.add_variables(lower=0, upper=battery.power_mw, coords=[index], name="charge")
    discharge = m.add_variables(lower=0, upper=battery.power_mw, coords=[index], name="discharge")
    soc = m.add_variables(lower=0, upper=battery.energy_mwh, coords=[index], name="soc")
    # soc[t-1] is absent at t=0: fillna(0) makes that explicit (linopy's v1 semantics would
    # otherwise drop the whole t=0 constraint); the initial state enters on the right-hand side.
    initial = pd.Series(0.0, index=index)
    initial.iloc[0] = soc_start
    m.add_constraints(
        soc - soc.shift({TIME: 1}).fillna(0) - eta * dt * charge + dt / eta * discharge == initial,
        name="soc_balance",
    )
    m.add_constraints(soc.isel({TIME: -1}) == soc_start, name="soc_cyclic")
    objective = (price * dt * (discharge - charge)).sum()
    reserves: dict[str, linopy.Variable] = {}
    reserve_price: dict[str, pd.Series] = {}
    if reserve_prices is not None:
        block = _block_of_step(index, pd.DatetimeIndex(reserve_prices.index))
        first_in_block = pd.Series(np.r_[True, block[1:] != block[:-1]], index=index)
        steps_in_block = np.bincount(block)[block]
        for name in RESERVES:
            r = m.add_variables(lower=0, upper=battery.power_mw, coords=[index], name=name)
            m.add_constraints(
                r - r.shift({TIME: 1}).fillna(0) == 0, name=f"{name}_block", mask=~first_in_block
            )
            per_block = reserve_prices[name].to_numpy(dtype="float64")
            reserve_price[name] = pd.Series(per_block[block] / steps_in_block, index=index)
            reserves[name] = r
            objective = objective + (reserve_price[name] * r).sum()
        fcr, up, down = reserves["fcr"], reserves["afrr_pos"], reserves["afrr_neg"]
        m.add_constraints(discharge + fcr + up <= battery.power_mw, name="power_up")
        m.add_constraints(charge + fcr + down <= battery.power_mw, name="power_down")
        m.add_constraints(
            soc >= (fcr_duration_h * fcr + afrr_duration_h * up) / eta, name="headroom_up"
        )
        m.add_constraints(
            soc <= battery.energy_mwh - eta * (fcr_duration_h * fcr + afrr_duration_h * down),
            name="headroom_down",
        )
    m.add_objective(objective, sense="max")

    result = (solver or HighsSolver()).solve(m)
    schedule = pd.DataFrame(
        {
            "charge_mw": charge.solution.to_pandas(),
            "discharge_mw": discharge.solution.to_pandas(),
            "soc_mwh": soc.solution.to_pandas(),
        }
    )
    schedule.insert(2, "net_mw", schedule["discharge_mw"] - schedule["charge_mw"])
    revenue = float((price * schedule["net_mw"] * dt).sum())
    for name, r in reserves.items():
        schedule[f"{name}_mw"] = r.solution.to_pandas()
        revenue += float((reserve_price[name] * schedule[f"{name}_mw"]).sum())
    return BatteryResult(schedule=schedule, revenue_eur=revenue, solve=result)
