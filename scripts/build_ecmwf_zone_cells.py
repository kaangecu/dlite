"""Build `dl_data/sources/ecmwf_zone_cells.json`: which ECMWF 0.25° grid cells lie in each zone.

Usage: uv run --frozen python scripts/build_ecmwf_zone_cells.py NE_DIR
NE_DIR holds Natural Earth 1:10m GeoJSON (public domain), from
https://github.com/nvkelso/natural-earth-vector/tree/master/geojson:
ne_10m_admin_0_countries.geojson, ne_10m_admin_1_states_provinces.geojson.

A cell belongs to a zone when its centre lies inside the zone polygon (clipped to the Europe
box, which drops overseas territories). A zone with no cell centre inside gets the cell nearest
to its representative point. Bidding zones inside a country are approximated by whole
admin-1 regions; the mapping is below and in the PR.
"""

import json
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import box, shape
from shapely.ops import unary_union

# Europe crop (deg): covers DE-LU and every neighbour zone in dl_studies.scenario.Zone.
LAT_MIN, LAT_MAX, LON_MIN, LON_MAX, STEP = 34.0, 72.0, -12.0, 35.0, 0.25
COUNTRIES = {
    "DE-LU": ["DEU", "LUX"],
    "AT": ["AUT"],
    "BE": ["BEL"],
    "CH": ["CHE"],
    "CZ": ["CZE"],
    "FR": ["FRA"],
    "NL": ["NLD"],
    "PL": ["POL"],
}
REGIONS = {  # (adm0_a3, admin-1 names) approximating sub-national bidding zones
    "DK1": ("DNK", ["Nordjylland", "Midtjylland", "Syddanmark"]),
    "DK2": ("DNK", ["Hovedstaden", "Sjaælland"]),  # spelled so in Natural Earth
    "NO2": ("NOR", ["Vest-Agder", "Aust-Agder", "Rogaland", "Telemark"]),
    "SE4": ("SWE", ["Skåne", "Blekinge", "Kronoberg", "Halland", "Kalmar"]),
}


def main(ne_dir: Path) -> None:
    admin0 = json.loads((ne_dir / "ne_10m_admin_0_countries.geojson").read_text())["features"]
    admin1 = json.loads((ne_dir / "ne_10m_admin_1_states_provinces.geojson").read_text())[
        "features"
    ]
    europe = box(LON_MIN, LAT_MIN, LON_MAX, LAT_MAX)
    zones = {
        zone: unary_union(
            [shape(f["geometry"]) for f in admin0 if f["properties"]["ADM0_A3"] in codes]
        )
        for zone, codes in COUNTRIES.items()
    }
    for zone, (country, names) in REGIONS.items():
        parts = [
            shape(f["geometry"])
            for f in admin1
            if f["properties"]["adm0_a3"] == country and f["properties"]["name"] in names
        ]
        if len(parts) != len(names):
            raise ValueError(f"{zone}: found {len(parts)} of {names} in Natural Earth")
        zones[zone] = unary_union(parts)

    lats = np.arange(LAT_MIN, LAT_MAX + STEP / 2, STEP)
    lons = np.arange(LON_MIN, LON_MAX + STEP / 2, STEP)
    lon_grid, lat_grid = np.meshgrid(lons, lats)
    cells: dict[str, list[list[float]]] = {}
    for zone in sorted(zones):
        geometry = zones[zone].intersection(europe)
        inside = shapely.contains_xy(geometry, lon_grid, lat_grid)
        if not inside.any():
            point = geometry.representative_point()
            i = int(np.argmin(np.abs(lats - point.y)))
            j = int(np.argmin(np.abs(lons - point.x)))
            inside[i, j] = True
        cells[zone] = [
            [float(lat_grid[k]), float(lon_grid[k])] for k in zip(*np.nonzero(inside), strict=True)
        ]
    out = {
        "source": "Natural Earth 1:10m admin-0/admin-1 (public domain)",
        "grid": {"step_deg": STEP, "lat": [LAT_MIN, LAT_MAX], "lon": [LON_MIN, LON_MAX]},
        "rule": "cell centre inside zone polygon; nearest cell if none",
        "cells": cells,
    }
    target = (
        Path(__file__).parents[1] / "packages/dl_data/src/dl_data/sources/ecmwf_zone_cells.json"
    )
    target.write_text(json.dumps(out, separators=(",", ":"), sort_keys=True) + "\n")
    print({zone: len(c) for zone, c in cells.items()})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
