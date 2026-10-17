"""Plant snapshot v1: generating units for DE-LU and neighbours from powerplantmatching.

Source: powerplantmatching `powerplants.csv` (output data CC BY 4.0), pinned to a release:
https://raw.githubusercontent.com/PyPSA/powerplantmatching/{version}/powerplants.csv
Zones: whole countries map directly; DK1/DK2, NO2 and SE4 come from the same 0.25° zone
cells as the weather archive (Natural Earth regions). A snapshot is identified by the hash of
its rows, so the same inputs always give the same snapshot_id.
"""

import hashlib
import json
from collections.abc import Mapping
from importlib.resources import files
from pathlib import Path

import numpy as np
import pandas as pd
import pandera.pandas as pa

PPM_URL = "https://raw.githubusercontent.com/PyPSA/powerplantmatching/{version}/powerplants.csv"
COUNTRY_ZONES = {
    "Germany": "DE-LU",
    "Luxembourg": "DE-LU",
    "Austria": "AT",
    "Belgium": "BE",
    "Switzerland": "CH",
    "Czechia": "CZ",
    "France": "FR",
    "Netherlands": "NL",
    "Poland": "PL",
}
SPLIT_COUNTRIES = {"Denmark": ("DK1", "DK2"), "Norway": ("NO2",), "Sweden": ("SE4",)}
MAX_CELL_DISTANCE_DEG = 0.25  # one cell: lets coastal plants match, keeps other zones out
TECHS = [
    "lignite", "hard_coal", "gas_ccgt", "gas_ocgt", "gas_other", "oil", "nuclear",
    "hydro_ror", "hydro_reservoir", "hydro_phs", "wind_onshore", "wind_offshore", "solar",
    "biomass", "waste", "geothermal", "battery", "other",
]  # fmt: skip
GROUPS = {"gas": ["gas_ccgt", "gas_ocgt", "gas_other"], "hydro": ["hydro_ror", "hydro_reservoir"]}
COLUMNS = [
    "snapshot_id", "unit_id", "name", "zone", "tech", "p_max_mw", "efficiency",
    "ramp_mw_per_min", "must_run", "lat", "lon", "year_in", "source_ref",
]  # fmt: skip


def _tech(fuel: str, technology: object) -> str:
    simple = {
        "Lignite": "lignite", "Hard Coal": "hard_coal", "Oil": "oil", "Nuclear": "nuclear",
        "Solar": "solar", "Biogas": "biomass", "Solid Biomass": "biomass", "Waste": "waste",
        "Geothermal": "geothermal", "Battery": "battery",
    }  # fmt: skip
    if fuel in simple:
        return simple[fuel]
    if fuel == "Natural Gas":
        return {"CCGT": "gas_ccgt", "OCGT": "gas_ocgt"}.get(str(technology), "gas_other")
    if fuel == "Hydro":
        return {"Pumped Storage": "hydro_phs", "Reservoir": "hydro_reservoir"}.get(
            str(technology), "hydro_ror"
        )
    if fuel == "Wind":
        return "wind_offshore" if technology == "Offshore" else "wind_onshore"
    return "other"


def _zone_cells() -> pd.DataFrame:
    text = (files("dl_data.sources") / "ecmwf_zone_cells.json").read_text()
    cells = json.loads(text)["cells"]
    rows = [(zone, lat, lon) for zone, points in cells.items() for lat, lon in points]
    return pd.DataFrame(rows, columns=["zone", "lat", "lon"])


def _split_zone(country: str, lat: float, lon: float, cells: pd.DataFrame) -> str | None:
    candidates = cells[cells["zone"].isin(SPLIT_COUNTRIES[country])]
    distance = np.hypot(candidates["lat"].to_numpy() - lat, candidates["lon"].to_numpy() - lon)
    nearest = int(np.argmin(distance))
    if country != "Denmark" and distance[nearest] > MAX_CELL_DISTANCE_DEG:
        return None  # e.g. a Norwegian plant outside NO2
    return str(candidates["zone"].iloc[nearest])  # all of Denmark is DK1 or DK2


def build_units(ppm: pd.DataFrame, *, year: int, ppm_version: str) -> pd.DataFrame:
    """Units operating in `year` in DE-LU and its neighbour zones, with a content hash id."""
    live = (ppm["DateIn"].isna() | (ppm["DateIn"] <= year)) & (
        ppm["DateOut"].isna() | (ppm["DateOut"] > year)
    )
    has_capacity = ppm["Capacity"] > 0  # a few rows have no capacity: nothing to dispatch
    plants = ppm[live & has_capacity & ppm["Country"].isin([*COUNTRY_ZONES, *SPLIT_COUNTRIES])]
    cells = _zone_cells()
    zones = [
        COUNTRY_ZONES.get(country) or _split_zone(country, lat, lon, cells)
        for country, lat, lon in zip(plants["Country"], plants["lat"], plants["lon"], strict=True)
    ]
    frame = pd.DataFrame(
        {
            "unit_id": "ppm-" + plants["id"].astype(str),
            "name": plants["Name"],
            "zone": zones,
            "tech": [
                _tech(f, t) for f, t in zip(plants["Fueltype"], plants["Technology"], strict=True)
            ],
            "p_max_mw": plants["Capacity"].astype("float64"),
            "efficiency": plants["Efficiency"].astype("float64"),
            "ramp_mw_per_min": np.nan,  # not in powerplantmatching; set by the dispatch model (#18)
            "must_run": pd.array([pd.NA] * len(plants), dtype="boolean"),
            "lat": plants["lat"].astype("float64"),
            "lon": plants["lon"].astype("float64"),
            "year_in": plants["DateIn"].astype("Int64"),
            "source_ref": f"powerplantmatching {ppm_version} id=" + plants["id"].astype(str),
        }
    )
    frame = frame[frame["zone"].notna()].sort_values("unit_id", ignore_index=True)
    digest = hashlib.sha256(frame.to_csv(index=False).encode()).hexdigest()[:16]
    return frame.assign(snapshot_id=digest)[COLUMNS]


SCHEMA = pa.DataFrameSchema(
    {
        "snapshot_id": pa.Column(str, pa.Check.str_matches(r"^[0-9a-f]{16}$")),
        "unit_id": pa.Column(str, unique=True),
        "name": pa.Column(str, nullable=True),
        "zone": pa.Column(
            str, pa.Check.isin(sorted({*COUNTRY_ZONES.values(), "DK1", "DK2", "NO2", "SE4"}))
        ),
        "tech": pa.Column(str, pa.Check.isin(TECHS)),
        "p_max_mw": pa.Column(float, pa.Check.gt(0)),
        "efficiency": pa.Column(float, pa.Check.in_range(0, 1, include_min=False), nullable=True),
        "ramp_mw_per_min": pa.Column(float, nullable=True),
        "must_run": pa.Column("boolean", nullable=True),
        "lat": pa.Column(float),
        "lon": pa.Column(float),
        "year_in": pa.Column("Int64", nullable=True),
        "source_ref": pa.Column(str, pa.Check.str_length(min_value=1), nullable=False),
    },
    checks=pa.Check(lambda df: df["snapshot_id"].nunique() == 1, error="one snapshot_id"),
    strict=True,
)


def capacity_check(
    snapshot: pd.DataFrame, zone: str, reference_mw: Mapping[str, float], *, tolerance: float
) -> pd.DataFrame:
    """Installed capacity per tech (or group, e.g. "gas") in `zone` vs a published figure."""
    in_zone = snapshot[snapshot["zone"] == zone]
    rows = []
    for tech, reference in reference_mw.items():
        snapshot_mw = float(
            in_zone.loc[in_zone["tech"].isin(GROUPS.get(tech, [tech])), "p_max_mw"].sum()
        )
        deviation = snapshot_mw / reference - 1
        rows.append((tech, snapshot_mw, reference, deviation, abs(deviation) <= tolerance))
    return pd.DataFrame(
        rows, columns=["tech", "snapshot_mw", "reference_mw", "deviation", "within_tolerance"]
    )


def write_snapshot(lake_dir: Path, snapshot: pd.DataFrame) -> Path:
    """Write `snapshots/units/<snapshot_id>/units.parquet`; never replaces a snapshot."""
    path = lake_dir / "snapshots" / "units" / str(snapshot["snapshot_id"].iloc[0]) / "units.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = snapshot.to_parquet(index=False)
    with path.open("xb") as f:
        f.write(payload)
    return path
