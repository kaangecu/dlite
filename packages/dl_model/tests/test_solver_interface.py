"""Model code reaches HiGHS only through the `dl_model.solver` port."""

import ast
import importlib.metadata
from pathlib import Path

import linopy
import pypsa
import pytest
from dl_model.solver import HighsSolver, Solver, SolverOptions

PACKAGES = Path(__file__).parents[2]
ADAPTER = PACKAGES / "dl_model" / "src" / "dl_model" / "solver.py"


def test_two_generator_market_clears_at_merit_order_through_highs_solver() -> None:
    n = pypsa.Network()
    n.set_snapshots(range(2))
    n.add("Bus", "DE")
    n.add("Load", "demand", bus="DE", p_set=[50.0, 150.0])
    n.add("Generator", "wind", bus="DE", p_nom=100.0, marginal_cost=0.0)
    n.add("Generator", "gas", bus="DE", p_nom=100.0, marginal_cost=80.0)

    result = HighsSolver().optimize(n, include_objective_constant=False)

    assert (result.status, result.termination) == ("ok", "optimal")
    assert result.objective == pytest.approx(50.0 * 80.0)
    assert list(n.buses_t.marginal_price["DE"]) == [0.0, 80.0]


def test_solve_linopy_model() -> None:
    m = linopy.Model()
    x = m.add_variables(lower=0, name="x")
    m.add_constraints(x >= 3, name="floor")
    m.add_objective(2 * x)

    result = HighsSolver().solve(m)

    assert (result.status, result.termination) == ("ok", "optimal")
    assert result.objective == pytest.approx(6.0)


def test_version_matches_highspy_package() -> None:
    assert HighsSolver().version == importlib.metadata.version("highspy")


def test_options_map_to_highs_option_names() -> None:
    options = SolverOptions(
        threads=4, time_limit_s=600.0, primal_tolerance=1e-7, dual_tolerance=1e-6, seed=42
    )
    solver: Solver = HighsSolver(options)

    assert solver.name == "highs"
    assert solver.options == options
    assert HighsSolver(options).highs_options() == {
        "threads": 4,
        "time_limit": 600.0,
        "primal_feasibility_tolerance": 1e-7,
        "dual_feasibility_tolerance": 1e-6,
        "random_seed": 42,
    }


def test_no_module_outside_the_adapter_imports_highspy() -> None:
    offenders = []
    for path in PACKAGES.glob("*/src/**/*.py"):
        if path == ADAPTER:
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            if any(name.split(".")[0] == "highspy" for name in names):
                offenders.append(str(path.relative_to(PACKAGES)))

    assert offenders == []
