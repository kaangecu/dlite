"""Slice 7a: regelleistung.net FCR and aFRR capacity results into the raw lake."""

import io
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import dagster as dg
import pandas as pd
import pytest
from dl_data import contracts, lake, licences
from dl_data.assets import regelleistung_afrr_capacity, regelleistung_fcr_capacity
from dl_data.definitions import LakeResource
from dl_data.sources import regelleistung

FIXTURES = Path(__file__).parent / "fixtures" / "regelleistung"
DAY = date(2025, 10, 8)


def recorded(url: str) -> bytes:
    """Fake download client serving recorded .xlsx files."""
    query = parse_qs(urlparse(url).query)
    return (FIXTURES / f"{query['productTypes'][0]}_{query['date'][0]}.xlsx").read_bytes()


def unknown_product(url: str) -> bytes:
    sheet = pd.read_excel(io.BytesIO(recorded(url)))
    sheet["PRODUCTNAME"] = sheet["PRODUCTNAME"].replace("NEGPOS_08_12", "NEGPOS_08_13")
    out = io.BytesIO()
    sheet.to_excel(out, index=False)
    return out.getvalue()


def test_fcr_fixture_parses_to_the_contract() -> None:
    frame = regelleistung.fetch_day("fcr", DAY, get=recorded).frame

    contracts.validate(frame, regelleistung.schema("fcr", DAY), "fcr")
    assert len(frame) == 6
    first = frame.iloc[0]
    assert first["product"] == "NEGPOS_00_04"
    assert first["valid_from"] == pd.Timestamp("2025-10-07T22:00Z")
    assert first["value"] == pytest.approx(35.0)  # GERMANY settlement price
    assert first["unit"] == "EUR/MW"


def test_afrr_fixture_parses_average_and_marginal_prices() -> None:
    frame = regelleistung.fetch_day("afrr", DAY, get=recorded).frame

    contracts.validate(frame, regelleistung.schema("afrr", DAY), "afrr")
    assert len(frame) == 12
    last = frame.set_index("product").loc["NEG_20_24"]
    assert last["valid_from"] == pd.Timestamp("2025-10-08T18:00Z")
    assert (last["value"], last["marginal_value"]) == pytest.approx((2.76, 3.15))
    assert last["unit"] == "(EUR/MW)/h"


def test_older_fcr_files_with_de_column_names_parse() -> None:
    frame = regelleistung.fetch_day("fcr", date(2021, 1, 15), get=recorded).frame

    assert frame["value"].iloc[0] == pytest.approx(28.36)


def test_unknown_product_code_fails_validation_and_writes_nothing(tmp_path: Path) -> None:
    fetched = regelleistung.fetch_day("fcr", DAY, get=unknown_product)

    with pytest.raises(contracts.ContractError, match="NEGPOS_08_13"):
        regelleistung.store_day(tmp_path, "fcr", DAY, fetched, fetched_at=pd.Timestamp.now("UTC"))

    assert not (tmp_path / "raw").exists()


@pytest.mark.parametrize(
    ("asset", "series"),
    [(regelleistung_fcr_capacity, "fcr"), (regelleistung_afrr_capacity, "afrr")],
)
def test_asset_materialises_one_partition_with_a_fake_client(
    tmp_path: Path, asset: dg.AssetsDefinition, series: str
) -> None:
    result = dg.materialize(
        [asset],
        partition_key="2025-10-08",
        resources={"lake": LakeResource(lake_dir=str(tmp_path)), "regelleistung_api": recorded},
    )

    assert result.success
    assert (tmp_path / f"raw/regelleistung/{series}/date=2025-10-08/data.parquet").exists()
    provenance = lake.read_provenance(tmp_path)
    assert list(provenance["licence_id"]) == ["regelleistung-net-terms"]


def test_licence_row_keeps_regelleistung_data_internal() -> None:
    row = licences.LICENCES[regelleistung.LICENCE_ID]

    assert (row.redistribute, row.show_to_customer, row.ml_training) == (False, False, False)
    assert row.terms_url == "https://www.regelleistung.net/en-us/Imprint"
    assert licences.LICENCES["CC-BY-4.0"].show_to_customer is True
