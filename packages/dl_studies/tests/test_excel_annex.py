"""Excel annex (#31): results, licence-gated monthly prices, assumptions and the manifest."""

import os
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import pandas as pd
import psycopg
import pytest
from dl_data import curated, db
from dl_data.licence_gate import LicenceDenied
from dl_studies.excel import SHEETS, write_annex
from dl_studies.manifest import Manifest
from dl_studies.results import read_run, write_run

DATABASE_URL = os.environ.get("DATABASE_URL")
pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(
        DATABASE_URL is None and os.environ.get("CI") != "true",
        reason="needs DATABASE_URL (run `make db-up`); always runs in CI",
    ),
]
MANIFEST = Manifest(
    git_sha="1" * 40, git_dirty=False, data_snapshot="smard-2025", solver_name="highs",
    solver_version="1.15.1", pypsa_version="1.4.0", linopy_version="0.10.0", seed=7,
    scenario_hash="b" * 64,
)  # fmt: skip
BERLIN = ZoneInfo("Europe/Berlin")
START, END = datetime(2025, 1, 1, tzinfo=BERLIN), datetime(2025, 3, 1, tzinfo=BERLIN)
AS_OF = datetime(2025, 6, 1, tzinfo=UTC)


@pytest.fixture
def conn() -> Iterator[psycopg.Connection]:
    """Throwaway DB: series 1 (CC BY 4.0) and 2 (canary), hourly over Berlin Jan-Feb 2025."""
    assert DATABASE_URL, "CI must set DATABASE_URL"
    name = f"dlite_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    url = urlunsplit(urlsplit(DATABASE_URL)._replace(path=f"/{name}"))
    try:
        db.upgrade(url)
        with psycopg.connect(url) as c:
            c.execute(
                "INSERT INTO licence VALUES ('canary', 'canary', 'https://example.invalid', "
                "false, false, false, 'canary')"
            )
            hours = pd.date_range(START, END, freq="h", inclusive="left")
            for series, licence in (("smard/price/DE-LU", "CC-BY-4.0"), ("canary", "canary")):
                row = c.execute(
                    "INSERT INTO series (name, source, unit, licence_id) "
                    "VALUES (%s, 'test', 'EUR/MWh', %s) RETURNING series_id",
                    [series, licence],
                ).fetchone()
                assert row is not None
                sid = int(row[0])
                frame = pd.DataFrame(
                    {
                        "valid_from": hours,
                        "value": [float(h.tz_convert(BERLIN).month) * 10 for h in hours],
                    }
                )
                curated.write_observations(c, sid, frame, issued_at=START, ingest_run_id="t")
            yield c
    finally:
        with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


def toy_run(runs_dir: Path) -> None:
    revenue = pd.DataFrame(
        {
            "year": [2030] * 6,
            "scenario": ["central"] * 3 + ["high"] * 3,
            "band": ["P10", "P50", "P90"] * 2,
            "revenue_eur_per_mw": [61000.0, 75000.0, 92000.0, 70000.0, 84000.0, 101000.0],
        }
    )
    assumptions = pd.DataFrame(
        {"name": ["power_mw", "energy_mwh"], "value": [1.0, 2.0], "source": ["toy", "toy"]}
    )
    write_run(runs_dir, "toy", MANIFEST, {"revenue": revenue, "assumptions": assumptions})


def test_annex_has_the_sheets_and_the_manifest(tmp_path: Path, conn: psycopg.Connection) -> None:
    toy_run(tmp_path)

    path = write_annex(conn, tmp_path, "toy", {"DE-LU": 1}, tmp_path / "annex.xlsx",
                       start=START, end=END, as_of=AS_OF)  # fmt: skip

    sheets = pd.read_excel(path, sheet_name=None)
    assert list(sheets) == list(SHEETS) == ["Revenue", "Monthly prices", "Assumptions", "Manifest"]
    manifest = sheets["Manifest"].set_index("field")["value"]
    assert manifest["git_sha"] == "1" * 40
    assert manifest["data_snapshot"] == "smard-2025"
    assert manifest["solver_version"] == "1.15.1"
    assert int(manifest["seed"]) == 7
    assert manifest["scenario_hash"] == "b" * 64


def test_annex_values_equal_the_results_store(tmp_path: Path, conn: psycopg.Connection) -> None:
    toy_run(tmp_path)

    path = write_annex(conn, tmp_path, "toy", {"DE-LU": 1}, tmp_path / "annex.xlsx",
                       start=START, end=END, as_of=AS_OF)  # fmt: skip

    sheets = pd.read_excel(path, sheet_name=None)
    # Excel has one number type; whole floats read back as int, so compare values only.
    pd.testing.assert_frame_equal(
        sheets["Revenue"], read_run(tmp_path, "toy", "revenue"), check_dtype=False
    )
    pd.testing.assert_frame_equal(
        sheets["Assumptions"], read_run(tmp_path, "toy", "assumptions"), check_dtype=False
    )
    prices = sheets["Monthly prices"].set_index("month")["DE-LU"]
    assert prices.to_dict() == {"2025-01": 10.0, "2025-02": 20.0}


def test_canary_series_cannot_reach_the_annex(tmp_path: Path, conn: psycopg.Connection) -> None:
    toy_run(tmp_path)

    with pytest.raises(LicenceDenied):
        write_annex(conn, tmp_path, "toy", {"DE-LU": 1, "X": 2}, tmp_path / "annex.xlsx",
                    start=START, end=END, as_of=AS_OF)  # fmt: skip

    assert not (tmp_path / "annex.xlsx").exists()
