"""The Dagster code location: `dagster ... -m dl_data.definitions`.

Resources read their settings from env at run time (DLITE_LAKE_DIR, DATABASE_URL), so the
definitions load without any env set. Assets register here as each source lands.
"""

import logging

import dagster as dg

from dl_data.assets import (
    ecmwf_daily_job,
    ecmwf_daily_schedule,
    ecmwf_ifs_forecast,
    smard_day_ahead_price,
    smard_day_ahead_price_curated,
    smard_load,
    smard_load_curated,
)
from dl_data.resources import DatabaseResource, LakeResource
from dl_data.sources import ecmwf, smard

__all__ = ["DatabaseResource", "LakeResource", "defs", "log_failed_runs"]

log = logging.getLogger(__name__)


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
    assets=[
        smard_day_ahead_price,
        smard_load,
        smard_day_ahead_price_curated,
        smard_load_curated,
        ecmwf_ifs_forecast,
    ],
    jobs=[ecmwf_daily_job],
    schedules=[ecmwf_daily_schedule],
    sensors=[log_failed_runs],
    resources={
        "lake": LakeResource(lake_dir=dg.EnvVar("DLITE_LAKE_DIR")),
        "database": DatabaseResource(url=dg.EnvVar("DATABASE_URL")),
        "smard_api": smard.get_json,
        "ecmwf_api": ecmwf.get_range,
    },
)
