"""Licence gate: the only way customer outputs and ML training read curated observations.

`customer_read` needs `show_to_customer`, `ml_training_read` needs `ml_training` on the
series' licence row. Anything else raises `LicenceDenied` before a value is read.
`dl_studies` must import this module, never `dl_data.curated` (checked by `ungated_imports`).
"""

import ast
from datetime import datetime
from pathlib import Path
from typing import Literal

import pandas as pd
import psycopg
from psycopg import sql

from dl_data import curated

UNGATED = "dl_data.curated"


class LicenceDenied(PermissionError):
    """The series' licence does not allow this use."""


def _gated_read(
    conn: psycopg.Connection,
    series_id: int,
    start: datetime,
    end: datetime,
    *,
    as_of: datetime,
    flag: Literal["show_to_customer", "ml_training"],
) -> pd.DataFrame:
    row = conn.execute(
        sql.SQL(
            "SELECT l.licence_id, l.{} FROM series s JOIN licence l USING (licence_id) "
            "WHERE s.series_id = %s"
        ).format(sql.Identifier(flag)),
        [series_id],
    ).fetchone()
    if row is None:
        raise LicenceDenied(f"unknown series {series_id}")
    licence_id, allowed = row
    if not allowed:
        raise LicenceDenied(f"series {series_id}: licence {licence_id!r} has {flag} = false")
    return curated.read_series(conn, series_id, start, end, as_of=as_of)


def customer_read(
    conn: psycopg.Connection, series_id: int, start: datetime, end: datetime, *, as_of: datetime
) -> pd.DataFrame:
    """Read for anything a customer sees (reports, Excel annex)."""
    return _gated_read(conn, series_id, start, end, as_of=as_of, flag="show_to_customer")


def ml_training_read(
    conn: psycopg.Connection, series_id: int, start: datetime, end: datetime, *, as_of: datetime
) -> pd.DataFrame:
    """Read for ML training data."""
    return _gated_read(conn, series_id, start, end, as_of=as_of, flag="ml_training")


def ungated_imports(src_dir: Path) -> list[str]:
    """`file: module` for every import of dl_data.curated under `src_dir`."""
    found = []
    for path in sorted(src_dir.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
            else:
                continue
            if any(m == UNGATED or m.startswith(UNGATED + ".") for m in modules):
                found.append(f"{path.relative_to(src_dir).as_posix()}: {UNGATED}")
    return found
