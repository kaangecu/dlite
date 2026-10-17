"""Results store: Parquet per run plus manifest, never overwritten, with a `run` row."""

import os
import uuid
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pandas as pd
import psycopg
import pypsa
import pytest
from dl_data import db
from dl_model.solver import HighsSolver
from dl_studies.manifest import Manifest
from dl_studies.results import MissingManifest, read_run, write_run

MANIFEST = Manifest(
    git_sha="0" * 40,
    git_dirty=False,
    data_snapshot="smard-2025-10-08",
    solver_name="highs",
    solver_version="1.15.1",
    pypsa_version="1.4.0",
    linopy_version="0.10.0",
    seed=42,
    scenario_hash="a" * 64,
)
DATABASE_URL = os.environ.get("DATABASE_URL")


def toy_run() -> dict[str, pd.DataFrame]:
    """Two-generator market solved through the solver port: dispatch and prices."""
    n = pypsa.Network()
    n.set_snapshots(range(2))
    n.add("Bus", "DE")
    n.add("Load", "demand", bus="DE", p_set=[50.0, 150.0])
    n.add("Generator", "wind", bus="DE", p_nom=100.0, marginal_cost=0.0)
    n.add("Generator", "gas", bus="DE", p_nom=100.0, marginal_cost=80.0)
    HighsSolver().optimize(n, include_objective_constant=False)
    return {
        "dispatch": n.generators_t.p.reset_index(drop=True),
        "prices": n.buses_t.marginal_price.reset_index(drop=True),
    }


def test_writing_without_a_manifest_raises(tmp_path: Path) -> None:
    with pytest.raises(MissingManifest):
        write_run(tmp_path, "r1", None, toy_run())

    assert not (tmp_path / "r1").exists()


def test_writing_twice_to_one_run_id_raises(tmp_path: Path) -> None:
    write_run(tmp_path, "r1", MANIFEST, toy_run())

    with pytest.raises(FileExistsError):
        write_run(tmp_path, "r1", MANIFEST, toy_run())


def test_rerun_with_same_scenario_snapshot_and_seed_is_bit_identical(tmp_path: Path) -> None:
    first = write_run(tmp_path, "a", MANIFEST, toy_run())
    second = write_run(tmp_path, "b", MANIFEST, toy_run())

    files = sorted(p.name for p in first.iterdir())
    assert files == ["dispatch.parquet", "manifest.json", "prices.parquet"]
    for name in files:
        assert (first / name).read_bytes() == (second / name).read_bytes(), name


def test_written_run_is_queryable_with_duckdb(tmp_path: Path) -> None:
    write_run(tmp_path, "r1", MANIFEST, toy_run())

    prices = read_run(tmp_path, "r1", "prices")

    assert list(prices["DE"]) == [0.0, 80.0]


@pytest.fixture
def migrated_db_url() -> Iterator[str]:
    assert DATABASE_URL, "CI must set DATABASE_URL"
    name = f"dlite_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    url = urlunsplit(urlsplit(DATABASE_URL)._replace(path=f"/{name}"))
    try:
        db.upgrade(url)
        yield url
    finally:
        with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


@pytest.mark.slow
@pytest.mark.skipif(
    DATABASE_URL is None and os.environ.get("CI") != "true",
    reason="needs DATABASE_URL (run `make db-up`); always runs in CI",
)
def test_run_row_matches_the_manifest(tmp_path: Path, migrated_db_url: str) -> None:
    with psycopg.connect(migrated_db_url) as conn:
        path = write_run(tmp_path, "r1", MANIFEST, toy_run(), conn=conn)
        row = conn.execute(
            "SELECT run_id, scenario_hash, git_sha, data_snapshot, solver, seed, status "
            "FROM run WHERE run_id = 'r1'"
        ).fetchone()

    on_disk = Manifest.read(path / "manifest.json")
    assert row == (
        "r1",
        on_disk.scenario_hash,
        on_disk.git_sha,
        on_disk.data_snapshot,
        f"{on_disk.solver_name} {on_disk.solver_version}",
        on_disk.seed,
        "complete",
    )
