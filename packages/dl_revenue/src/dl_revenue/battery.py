"""Battery LP v1: day-ahead arbitrage on a given price path (perfect foresight).

Storage formulation as in PyPSA's StorageUnit (https://docs.pypsa.org/latest/user-guide/
optimization/storage/): state of charge
    soc[t] = soc[t-1] + eta_c * charge[t] * dt - discharge[t] / eta_d * dt
with the round-trip efficiency split evenly, eta_c = eta_d = sqrt(round_trip_efficiency).
The final state of charge equals the initial one, so no energy is sold out of the start state.
"""

import math
from dataclasses import dataclass

import linopy
import pandas as pd
from dl_model.solver import HighsSolver, Solver, SolveResult

TIME = "time"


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


def optimise_day_ahead(
    prices: pd.Series, battery: Battery, solver: Solver | None = None
) -> BatteryResult:
    """Maximise sum(price * (discharge - charge) * dt) on a regular UTC price index (EUR/MWh)."""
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
    m.add_objective((price * dt * (discharge - charge)).sum(), sense="max")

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
    return BatteryResult(schedule=schedule, revenue_eur=revenue, solve=result)
