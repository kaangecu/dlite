"""Ingestion assets: one Europe/Berlin delivery day per partition, stored as UTC timestamps."""

import hashlib
from datetime import UTC, date, datetime

import dagster as dg
import pandas as pd
import psycopg

from dl_data import contracts, curated
from dl_data import lake as raw_lake
from dl_data.resources import DatabaseResource, LakeResource
from dl_data.sources import ecmwf, smard

# DE-LU bidding zone (and SMARD's DE-LU series) start on 2018-10-01.
SMARD_DAYS = dg.DailyPartitionsDefinition(start_date="2018-10-01", timezone="Europe/Berlin")


def _smard_asset(name: str, series: str) -> dg.AssetsDefinition:
    @dg.asset(name=name, partitions_def=SMARD_DAYS, group_name="smard")
    def _asset(
        context: dg.AssetExecutionContext,
        lake: LakeResource,
        smard_api: dg.ResourceParam[smard.JsonGetter],
    ) -> dg.MaterializeResult:  # type: ignore[type-arg]
        day = date.fromisoformat(context.partition_key)
        fetched = smard.fetch_day(series, day, get=smard_api)
        path = smard.store_day(lake.path, series, day, fetched, fetched_at=datetime.now(UTC))
        return dg.MaterializeResult(
            metadata={
                "rows": len(fetched.frame),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "licence_id": smard.LICENCE_ID,
                "path": str(path),
            }
        )

    return _asset


smard_day_ahead_price = _smard_asset("smard_day_ahead_price", "price")
smard_load = _smard_asset("smard_load", "load")


def _smard_curated_asset(raw: dg.AssetsDefinition, series: str) -> dg.AssetsDefinition:
    """Load the raw partition into `observation`; issued_at = the raw file's fetched_at."""

    @dg.asset(
        name=f"{raw.key.path[-1]}_curated",
        partitions_def=SMARD_DAYS,
        group_name="smard",
        deps=[raw],
    )
    def _asset(
        context: dg.AssetExecutionContext, lake: LakeResource, database: DatabaseResource
    ) -> dg.MaterializeResult:  # type: ignore[type-arg]
        relative = f"raw/smard/{series}/date={context.partition_key}/data.parquet"
        provenance = raw_lake.read_provenance(lake.path)
        fetched_at = provenance.loc[provenance["path"] == relative, "fetched_at"].max()
        frame = pd.read_parquet(lake.path / relative)
        with psycopg.connect(database.url) as conn:
            series_id = curated.ensure_series(
                conn, f"smard/{series}/DE-LU", "smard", frame["unit"].iloc[0], smard.LICENCE_ID
            )
            written = curated.curate_frame(
                conn,
                series_id,
                frame,
                issued_at=pd.Timestamp(fetched_at).to_pydatetime(),
                ingest_run_id=context.run.run_id,
            )
        return dg.MaterializeResult(
            metadata={"series_id": series_id, "rows_written": written, "issued_at": str(fetched_at)}
        )

    return _asset


smard_day_ahead_price_curated = _smard_curated_asset(smard_day_ahead_price, "price")
smard_load_curated = _smard_curated_asset(smard_load, "load")


# ECMWF 00z runs, archived from the project start. end_offset=1 makes today's run a partition.
ECMWF_DAYS = dg.DailyPartitionsDefinition(start_date="2026-10-14", end_offset=1)


@dg.asset(partitions_def=ECMWF_DAYS, group_name="weather")
def ecmwf_ifs_forecast(
    context: dg.AssetExecutionContext,
    lake: LakeResource,
    ecmwf_api: dg.ResourceParam[ecmwf.RangeGetter],
) -> dg.MaterializeResult:  # type: ignore[type-arg]
    """The day's 00z IFS run: Europe-cropped fields and zone means, both immutable partitions."""
    day = date.fromisoformat(context.partition_key)
    run = ecmwf.fetch_run(day, get=ecmwf_api, steps=ecmwf.STEPS)
    means = contracts.validate(ecmwf.zone_means(run), ecmwf.schema(ecmwf.STEPS), f"ecmwf {day}")
    fetched_at = datetime.now(UTC)
    for series, frame in (("ifs_europe_fields", run.fields), ("ifs_zone_means", means)):
        raw_lake.write_partition(
            lake.path,
            source="ecmwf",
            series=series,
            day=day,
            frame=frame,
            source_url=run.source_url,
            licence_id=ecmwf.LICENCE_ID,
            fetched_at=fetched_at,
        )
    return dg.MaterializeResult(
        metadata={
            "issued_at": str(run.run_time),
            "field_rows": len(run.fields),
            "zone_rows": len(means),
            "source_url": run.source_url,
        }
    )


ecmwf_daily_job = dg.define_asset_job("ecmwf_daily", selection=[ecmwf_ifs_forecast])
# ECMWF finishes disseminating the 00z run around 07:34 UTC; open data follows. 09:00 leaves margin.
ecmwf_daily_schedule = dg.build_schedule_from_partitioned_job(
    ecmwf_daily_job, hour_of_day=9, minute_of_hour=0
)
