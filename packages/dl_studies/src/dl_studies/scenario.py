"""Scenario-as-code: YAML validated by pydantic, so a typo fails before any solve.

This module must stay light: no solver, PyPSA or linopy import (validation runs first).
"""

from pathlib import Path
from typing import Annotated, Literal

import yaml  # type: ignore[import-untyped]
from pydantic import BaseModel, ConfigDict, Field

# DE-LU and the bidding zones it is directly interconnected with (ENTSO-E Transparency
# Platform cross-border flows): AT, BE, CH, CZ, DK1, DK2, FR, NL, NO2, PL, SE4.
Zone = Literal["DE-LU", "AT", "BE", "CH", "CZ", "DK1", "DK2", "FR", "NL", "NO2", "PL", "SE4"]
# The DE-LU bidding zone exists from 2018-10-01.
AnchorYear = Annotated[int, Field(ge=2018)]
# ERA5 reanalysis, the longest public weather record we can rebuild years from, starts 1940.
WeatherYear = Annotated[int, Field(ge=1940)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class SolverSettings(_Strict):
    """Solver options a scenario pins; omitted ones keep the solver default."""

    threads: Annotated[int, Field(gt=0)] | None = None
    time_limit_s: Annotated[float, Field(gt=0)] | None = None
    primal_tolerance: Annotated[float, Field(gt=0)] | None = None
    dual_tolerance: Annotated[float, Field(gt=0)] | None = None


class Scenario(_Strict):
    name: Annotated[str, Field(min_length=1)]
    zones: Annotated[list[Zone], Field(min_length=1)]
    anchor_years: Annotated[list[AnchorYear], Field(min_length=1)]
    resolution: Literal["15min", "60min"]
    weather_years: Annotated[list[WeatherYear], Field(min_length=1)]
    seed: Annotated[int, Field(ge=0)]
    data_snapshot: Annotated[str, Field(min_length=1)]
    solver: SolverSettings = SolverSettings()


def load_scenario(path: Path | str) -> Scenario:
    with Path(path).open() as f:
        return Scenario.model_validate(yaml.safe_load(f))
