"""Results store: `runs/<run_id>/manifest.json` plus one Parquet file per frame.

A run directory is created once and never overwritten, and nothing is written without a run
manifest. With a database connection, a `run` row mirrors the manifest; it commits only after
every file is written.
"""

import re
from collections.abc import Mapping
from pathlib import Path

import duckdb
import pandas as pd
import psycopg

from dl_studies.manifest import Manifest

NAME = re.compile(r"[a-z][a-z0-9_]*")


class MissingManifest(ValueError):
    """Results must carry a run manifest."""


def write_run(
    runs_dir: Path,
    run_id: str,
    manifest: Manifest | None,
    frames: Mapping[str, pd.DataFrame],
    *,
    conn: psycopg.Connection | None = None,
) -> Path:
    if not isinstance(manifest, Manifest):
        raise MissingManifest(f"run {run_id!r}: refusing to write results without a manifest")
    bad = [name for name in [run_id, *frames] if not NAME.fullmatch(name)]
    if bad:
        raise ValueError(f"run id and frame names must match {NAME.pattern}: {bad}")
    run_dir = runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=False)  # FileExistsError for a second write
    if conn is not None:
        conn.execute(
            "INSERT INTO run (run_id, scenario_hash, git_sha, data_snapshot, solver, seed, status) "
            "VALUES (%s, %s, %s, %s, %s, %s, 'complete')",
            [
                run_id,
                manifest.scenario_hash,
                manifest.git_sha,
                manifest.data_snapshot,
                f"{manifest.solver_name} {manifest.solver_version}",
                manifest.seed,
            ],
        )
    manifest.write(run_dir)
    for name, frame in frames.items():
        frame.to_parquet(run_dir / f"{name}.parquet", index=False)
    if conn is not None:
        conn.commit()
    return run_dir


def read_run(runs_dir: Path, run_id: str, name: str) -> pd.DataFrame:
    """One frame of a run, read through DuckDB."""
    path = runs_dir / run_id / f"{name}.parquet"
    return duckdb.execute("SELECT * FROM read_parquet(?)", [str(path)]).df()
