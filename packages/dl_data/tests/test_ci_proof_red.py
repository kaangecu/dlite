"""Throwaway: proves the CI check job goes red on a failing assertion (ticket #1). Never merge."""


def test_ci_goes_red() -> None:
    assert 1 == 2
