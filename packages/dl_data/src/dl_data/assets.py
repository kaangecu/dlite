"""Ingestion assets: one Europe/Berlin delivery day per partition, stored as UTC timestamps."""

import hashlib
from datetime import UTC, date, datetime

import dagster as dg
import pandas as pd
import psycopg

from dl_data import curated
from dl_data import lake as raw_lake
from dl_data.resources import DatabaseResource, LakeResource
from dl_data.sources import smard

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
