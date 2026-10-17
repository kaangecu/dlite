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


def ensure_series(
    conn: psycopg.Connection, name: str, source: str, unit: str, licence_id: str
) -> int:
    """The id of series `name`, created on first use."""
    conn.execute(
        "INSERT INTO series (name, source, unit, licence_id) VALUES (%s, %s, %s, %s) "
        "ON CONFLICT (name) DO NOTHING",
        [name, source, unit, licence_id],
    )
    row = conn.execute("SELECT series_id FROM series WHERE name = %s", [name]).fetchone()
    conn.commit()
    if row is None:  # unreachable: the row was inserted or already existed
        raise LookupError(f"series {name!r} not found after insert")
    return int(row[0])


def curate_frame(
    conn: psycopg.Connection,
    series_id: int,
    frame: pd.DataFrame,
    *,
    issued_at: datetime,
    ingest_run_id: str,
) -> int:
    """Write only the values that are new or changed as known at `issued_at`; returns the count.

    Re-curating identical data writes nothing; a revision adds rows with the later issue.
    """
    start = frame["valid_from"].min()
    end = frame["valid_from"].max() + pd.Timedelta(microseconds=1)
    known = read_series(conn, series_id, start, end, as_of=issued_at).set_index("valid_from")
    incoming = frame.set_index("valid_from")["value"]
    changed = incoming[incoming.ne(known["value"].reindex(incoming.index))]
    return write_observations(
        conn, series_id, changed.reset_index(), issued_at=issued_at, ingest_run_id=ingest_run_id
    )
