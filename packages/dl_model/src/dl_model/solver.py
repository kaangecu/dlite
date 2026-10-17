"""Solver port and its HiGHS adapter. The only module allowed to import `highspy`.

Option names follow the HiGHS option reference:
https://ergo-code.github.io/HiGHS/stable/options/definitions/
"""

from dataclasses import dataclass
from typing import Any, Protocol

import highspy
import linopy
import pypsa


@dataclass(frozen=True)
class SolverOptions:
    """Solver settings a scenario pins; None leaves the solver default."""

    threads: int | None = None
    time_limit_s: float | None = None
    primal_tolerance: float | None = None
    dual_tolerance: float | None = None
    seed: int = 0


@dataclass(frozen=True)
class SolveResult:
    status: str
    termination: str
    objective: float | None  # None when the solve found no solution


class Solver(Protocol):
    name: str
    options: SolverOptions

    @property
    def version(self) -> str: ...

    def solve(self, model: linopy.Model) -> SolveResult: ...

    def optimize(self, network: pypsa.Network, **optimize_kwargs: Any) -> SolveResult: ...


class HighsSolver:
    name = "highs"

    def __init__(self, options: SolverOptions | None = None) -> None:
        self.options = options or SolverOptions()

    @property
    def version(self) -> str:
        """Version of the loaded HiGHS library, for the run manifest."""
        return str(highspy.Highs().version())  # type: ignore[no-untyped-call]

    def highs_options(self) -> dict[str, Any]:
        o = self.options
        named = {
            "threads": o.threads,
            "time_limit": o.time_limit_s,
            "primal_feasibility_tolerance": o.primal_tolerance,
            "dual_feasibility_tolerance": o.dual_tolerance,
            "random_seed": o.seed,
        }
        return {k: v for k, v in named.items() if v is not None}

    def solve(self, model: linopy.Model) -> SolveResult:
        status, termination = model.solve(solver_name=self.name, **self.highs_options())
        return SolveResult(status, termination, model.objective.value)

    def optimize(self, network: pypsa.Network, **optimize_kwargs: Any) -> SolveResult:
        """Build and solve a PyPSA network; results are written back onto `network`."""
        status, termination = network.optimize(
            solver_name=self.name, solver_options=self.highs_options(), **optimize_kwargs
        )
        return SolveResult(status, termination, network.objective)
