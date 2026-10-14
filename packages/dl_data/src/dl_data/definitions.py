"""The Dagster code location: `dagster ... -m dl_data.definitions`.

Resources read their settings from env at run time (DLITE_LAKE_DIR, DATABASE_URL), so the
definitions load without any env set. Assets register here as each source lands.
"""

import logging
from pathlib import Path

import dagster as dg

log = logging.getLogger(__name__)


class LakeResource(dg.ConfigurableResource["LakeResource"]):
    """Root of the raw lake."""

    lake_dir: str

    @property
    def path(self) -> Path:
        return Path(self.lake_dir)


class DatabaseResource(dg.ConfigurableResource["DatabaseResource"]):
    """Curated store (Postgres + TimescaleDB) connection string."""

    url: str


@dg.run_failure_sensor
def log_failed_runs(context: dg.RunFailureSensorContext) -> None:
    """Log every failed run with its partition; an alerting channel comes later."""
    run = context.dagster_run
    log.error(
        "dagster run failed: run_id=%s job=%s partition=%s: %s",
        run.run_id,
        run.job_name,
        run.tags.get("dagster/partition", "-"),
        context.failure_event.message,
    )


defs = dg.Definitions(
    assets=[],
    sensors=[log_failed_runs],
    resources={
        "lake": LakeResource(lake_dir=dg.EnvVar("DLITE_LAKE_DIR")),
        "database": DatabaseResource(url=dg.EnvVar("DATABASE_URL")),
    },
)
