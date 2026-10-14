"""Slice 1c: SMARD Dagster assets materialise one daily partition into the raw lake."""

import json
from pathlib import Path
from typing import Any

import dagster as dg
import pytest
from dl_data import contracts, definitions, lake
from dl_data.assets import smard_day_ahead_price, smard_load
from dl_data.definitions import LakeResource
from dl_data.sources import smard

FIXTURES = Path(__file__).parent / "fixtures" / "smard"
PARTITION = "2025-10-08"


def recorded(url: str) -> Any:
    """Fake SMARD HTTP client serving recorded responses (trimmed to one day)."""
    filter_id, _region, name = url.removeprefix(smard.BASE_URL + "/").split("/")
    fixture = name if name.startswith(filter_id) else f"{filter_id}_DE-LU_{name}"
    return json.loads((FIXTURES / fixture).read_text())


def corrupted(url: str) -> Any:
    """Same responses with one quarter-hour duplicated."""
    body = recorded(url)
    if "series" in body:
        body["series"].insert(2, body["series"][1])
    return body


def run(
    asset: dg.AssetsDefinition, lake_dir: Path, api: smard.JsonGetter
) -> dg.ExecuteInProcessResult:
    return dg.materialize(
        [asset],
        partition_key=PARTITION,
        resources={"lake": LakeResource(lake_dir=str(lake_dir)), "smard_api": api},
    )


@pytest.mark.parametrize(
    ("asset", "series"), [(smard_day_ahead_price, "price"), (smard_load, "load")]
)
def test_smard_asset_materialises_partition(
    tmp_path: Path, asset: dg.AssetsDefinition, series: str
) -> None:
    result = run(asset, tmp_path, recorded)

    assert result.success
    files = list((tmp_path / "raw" / "smard").rglob("*.parquet"))
    assert [f.relative_to(tmp_path).as_posix() for f in files] == [
        f"raw/smard/{series}/date={PARTITION}/data.parquet"
    ]
    provenance = lake.read_provenance(tmp_path)
    assert len(provenance) == 1
    (materialization,) = result.asset_materializations_for_node(asset.key.path[-1])
    metadata = {k: v.value for k, v in materialization.metadata.items()}
    assert metadata == {
        "rows": 96,
        "sha256": provenance["sha256"].iloc[0],
        "licence_id": "CC-BY-4.0",
        "path": str(files[0]),
    }


def test_corrupted_fixture_fails_the_run_with_the_pandera_error(tmp_path: Path) -> None:
    with pytest.raises(contracts.ContractError, match="field_uniqueness"):
        run(smard_day_ahead_price, tmp_path, corrupted)

    assert not (tmp_path / "raw").exists()


def test_assets_are_registered_with_berlin_daily_partitions() -> None:
    repo = definitions.defs.get_repository_def()
    keys = repo.asset_graph.get_all_asset_keys()

    assert {smard_day_ahead_price.key, smard_load.key} <= keys
    partitions = smard_day_ahead_price.partitions_def
    assert isinstance(partitions, dg.DailyPartitionsDefinition)
    assert partitions.timezone == "Europe/Berlin"
    assert "smard_api" in (definitions.defs.resources or {})
