"""Dagster resources; settings come from env at run time via `dg.EnvVar`."""

from pathlib import Path

import dagster as dg


class LakeResource(dg.ConfigurableResource["LakeResource"]):
    """Root of the raw lake."""

    lake_dir: str

    @property
    def path(self) -> Path:
        return Path(self.lake_dir)


class DatabaseResource(dg.ConfigurableResource["DatabaseResource"]):
    """Curated store (Postgres + TimescaleDB) connection string."""

    url: str
