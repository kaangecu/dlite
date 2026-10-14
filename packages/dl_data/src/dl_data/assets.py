"""Ingestion assets: one Europe/Berlin delivery day per partition, stored as UTC timestamps."""

import hashlib
from datetime import UTC, date, datetime

import dagster as dg

from dl_data.resources import LakeResource
from dl_data.sources import regelleistung, smard

# 4-hour FCR and aFRR products since 2020-07-01.
REGELLEISTUNG_DAYS = dg.DailyPartitionsDefinition(start_date="2020-07-01", timezone="Europe/Berlin")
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


def _regelleistung_asset(name: str, series: str) -> dg.AssetsDefinition:
    @dg.asset(name=name, partitions_def=REGELLEISTUNG_DAYS, group_name="regelleistung")
    def _asset(
        context: dg.AssetExecutionContext,
        lake: LakeResource,
        regelleistung_api: dg.ResourceParam[regelleistung.BytesGetter],
    ) -> dg.MaterializeResult:  # type: ignore[type-arg]
        day = date.fromisoformat(context.partition_key)
        fetched = regelleistung.fetch_day(series, day, get=regelleistung_api)
        path = regelleistung.store_day(
            lake.path, series, day, fetched, fetched_at=datetime.now(UTC)
        )
        return dg.MaterializeResult(
            metadata={
                "rows": len(fetched.frame),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "licence_id": regelleistung.LICENCE_ID,
                "path": str(path),
            }
        )

    return _asset


regelleistung_fcr_capacity = _regelleistung_asset("regelleistung_fcr_capacity", "fcr")
regelleistung_afrr_capacity = _regelleistung_asset("regelleistung_afrr_capacity", "afrr")
