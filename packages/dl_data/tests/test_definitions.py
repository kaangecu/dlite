"""The Dagster code location loads, wires resources from env and logs failed partitions."""

import logging
from pathlib import Path

import dagster as dg
import pytest
from dl_data import definitions


def test_definitions_load() -> None:
    defs = definitions.defs

    dg.Definitions.validate_loadable(defs)  # raises on any missing resource
    repo = defs.get_repository_def()
    for key in repo.asset_graph.get_all_asset_keys():
        assert repo.asset_graph.get(key).key == key
    assert {"lake", "database"} <= set(defs.resources or {})
    assert repo.has_sensor_def(definitions.log_failed_runs.name)


def test_lake_resource_reads_dlite_lake_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DLITE_LAKE_DIR", str(tmp_path))

    @dg.asset
    def where(lake: definitions.LakeResource) -> str:
        return str(lake.path)

    result = dg.materialize([where], resources={"lake": (definitions.defs.resources or {})["lake"]})

    assert result.output_for_node("where") == str(tmp_path)


def test_failure_sensor_logs_failed_partition(caplog: pytest.LogCaptureFixture) -> None:
    @dg.asset(partitions_def=dg.StaticPartitionsDefinition(["2025-01-15"]))
    def broken() -> None:
        raise ValueError("corrupted file")

    instance = dg.DagsterInstance.ephemeral()
    result = dg.materialize(
        [broken], instance=instance, partition_key="2025-01-15", raise_on_error=False
    )
    failure = result.get_run_failure_event()
    context = dg.build_run_status_sensor_context(
        sensor_name=definitions.log_failed_runs.name,
        dagster_event=failure,
        dagster_instance=instance,
        dagster_run=result.dagster_run,
    ).for_run_failure()

    with caplog.at_level(logging.ERROR, logger="dl_data.definitions"):
        definitions.log_failed_runs(context)

    assert "partition=2025-01-15" in caplog.text
    assert result.run_id in caplog.text
    assert "broken" in caplog.text
