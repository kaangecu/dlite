"""Smoke test: PyPSA builds a two-generator market and HiGHS clears it at merit order."""

import pypsa


def test_highs_clears_two_generator_market_at_marginal_cost() -> None:
    n = pypsa.Network()
    n.set_snapshots(range(2))
    n.add("Bus", "DE")
    n.add("Load", "demand", bus="DE", p_set=[50.0, 150.0])
    n.add("Generator", "wind", bus="DE", p_nom=100.0, marginal_cost=0.0)
    n.add("Generator", "gas", bus="DE", p_nom=100.0, marginal_cost=80.0)

    status, condition = n.optimize(solver_name="highs", include_objective_constant=False)

    assert (status, condition) == ("ok", "optimal")
    assert list(n.buses_t.marginal_price["DE"]) == [0.0, 80.0]
