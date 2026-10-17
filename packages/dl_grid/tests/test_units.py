"""Plant snapshot v1 (#17): units from powerplantmatching, zoned, hashed, contract-checked."""

from pathlib import Path

import pandas as pd
import pytest
from dl_data import contracts
from dl_grid import units

SAMPLE = Path(__file__).parent / "fixtures" / "powerplants_v0.9.1_sample.csv"


def build() -> pd.DataFrame:
    return units.build_units(pd.read_csv(SAMPLE), year=2025, ppm_version="v0.9.1")


def test_units_are_zoned_typed_and_filtered_to_the_year() -> None:
    snapshot = build().set_index("name")

    assert snapshot[["zone", "tech"]].to_dict("index") == {
        "Neurath": {"zone": "DE-LU", "tech": "lignite"},
        "Emsland": {"zone": "DE-LU", "tech": "gas_ccgt"},
        "Enbw He Dreiht": {"zone": "DE-LU", "tech": "wind_offshore"},
        "Vianden": {"zone": "DE-LU", "tech": "hydro_phs"},
        "Nordjylland": {"zone": "DK1", "tech": "hard_coal"},
        "Avedore": {"zone": "DK2", "tech": "biomass"},
        "Tonstad": {"zone": "NO2", "tech": "hydro_reservoir"},
        "Oresundsverket": {"zone": "SE4", "tech": "oil"},
    }  # dropped: NO4, SE3, commissioned 2027, retired 2017, Italy, no capacity
    assert snapshot.loc["Neurath", "p_max_mw"] == 4211.0
    assert snapshot.loc["Neurath", "source_ref"] == "powerplantmatching v0.9.1 id=280"


def test_snapshot_is_deterministic_and_identified_by_its_hash() -> None:
    first, second = build(), build()

    pd.testing.assert_frame_equal(first, second)
    assert first["snapshot_id"].nunique() == 1
    assert len(first["snapshot_id"].iloc[0]) == 16
    shuffled = units.build_units(
        pd.read_csv(SAMPLE).sample(frac=1, random_state=1), year=2025, ppm_version="v0.9.1"
    )
    assert shuffled["snapshot_id"].iloc[0] == first["snapshot_id"].iloc[0]


def test_contract_passes_and_rejects_a_unit_without_source_ref() -> None:
    snapshot = build()
    contracts.validate(snapshot, units.SCHEMA, "units")

    with pytest.raises(contracts.ContractError, match="source_ref"):
        contracts.validate(
            snapshot.assign(source_ref=["", *snapshot["source_ref"][1:]]), units.SCHEMA, "units"
        )


def test_capacity_check_against_a_published_reference() -> None:
    snapshot = build()
    reference = {"lignite": 4000.0, "gas": 1900.0, "solar": 1000.0}

    check = units.capacity_check(snapshot, "DE-LU", reference, tolerance=0.10).set_index("tech")

    assert check.loc["lignite", "deviation"] == pytest.approx(211 / 4000)
    assert bool(check.loc["lignite", "within_tolerance"]) is True
    assert check.loc["gas", "snapshot_mw"] == 1877.0  # gas_ccgt and other gas grouped
    assert bool(check.loc["solar", "within_tolerance"]) is False  # 0 MW vs 1000 MW


def test_snapshot_file_is_immutable(tmp_path: Path) -> None:
    snapshot = build()

    path = units.write_snapshot(tmp_path, snapshot)

    assert (
        path == tmp_path / "snapshots" / "units" / snapshot["snapshot_id"].iloc[0] / "units.parquet"
    )
    pd.testing.assert_frame_equal(pd.read_parquet(path), snapshot)
    with pytest.raises(FileExistsError):
        units.write_snapshot(tmp_path, snapshot)
