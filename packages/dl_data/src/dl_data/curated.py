"""Bitemporal curated store: insert-only writes, reads at an explicit `as_of`.

Each observation has `valid_from` (the time the value is about) and `issued_at` (when it was
known). A revision is a new row with a later `issued_at`; nothing is updated. A read returns,
per `valid_from`, the latest issue with `issued_at <= as_of`, so a back-test sees only what
was known at the time.
"""

from datetime import datetime

import pandas as pd
import psycopg


def _require_utc_aware(name: str, moment: datetime) -> None:
    if moment.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")


def write_observations(
    conn: psycopg.Connection,
    series_id: int,
    frame: pd.DataFrame,
    *,
    issued_at: datetime,
    ingest_run_id: str,
) -> int:
    """Insert `frame` (`valid_from`, `value`) as one issue; returns the row count."""
    _require_utc_aware("issued_at", issued_at)
    with (
        conn.cursor() as cur,
        cur.copy(
            "COPY observation (series_id, valid_from, issued_at, value, ingest_run_id) FROM STDIN"
        ) as copy,
    ):
        for valid_from, value in zip(frame["valid_from"], frame["value"], strict=True):
            copy.write_row((series_id, valid_from, issued_at, float(value), ingest_run_id))
    conn.commit()
    return len(frame)


def read_series(
    conn: psycopg.Connection,
    series_id: int,
    start: datetime,
    end: datetime,
    *,
    as_of: datetime,
) -> pd.DataFrame:
    """Values for start <= valid_from < end as known at `as_of` (inclusive)."""
    _require_utc_aware("as_of", as_of)
    rows = conn.execute(
        """
        SELECT DISTINCT ON (valid_from) valid_from, value, issued_at
        FROM observation
        WHERE series_id = %s AND valid_from >= %s AND valid_from < %s AND issued_at <= %s
        ORDER BY valid_from, issued_at DESC
        """,
        [series_id, start, end, as_of],
    ).fetchall()
    frame = pd.DataFrame(rows, columns=["valid_from", "value", "issued_at"])
    for column in ("valid_from", "issued_at"):
        frame[column] = pd.to_datetime(frame[column], utc=True)
    return frame
