"""Raw lake: immutable Parquet partitions plus an append-only provenance log.

Both are written with exclusive-create mode ("xb"), so an existing file can never be
overwritten. Each provenance record is its own Parquet file in `_provenance/`; the log
grows by adding files and is read back as one table with DuckDB.
"""

import hashlib
from datetime import date, datetime, timedelta
from pathlib import Path

import duckdb
import pandas as pd

PROVENANCE_DIR = "_provenance"


def write_partition(
    lake_dir: Path,
    *,
    source: str,
    series: str,
    day: date,
    frame: pd.DataFrame,
    source_url: str,
    licence_id: str,
    fetched_at: datetime,
) -> Path:
    """Write `raw/<source>/<series>/date=YYYY-MM-DD/data.parquet`; raise if it exists."""
    if fetched_at.utcoffset() != timedelta(0):
        raise ValueError("fetched_at must be timezone-aware UTC")
    relative = Path("raw", source, series, f"date={day.isoformat()}", "data.parquet")
    path = lake_dir / relative
    payload = frame.to_parquet(index=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(payload)
    sha256 = hashlib.sha256(payload).hexdigest()
    record = pd.DataFrame(
        {
            "path": [relative.as_posix()],
            "source": [source],
            "source_url": [source_url],
            "licence_id": [licence_id],
            "sha256": [sha256],
            "fetched_at": [pd.Timestamp(fetched_at)],
        }
    )
    log = lake_dir / PROVENANCE_DIR
    log.mkdir(exist_ok=True)
    with (log / f"{fetched_at:%Y%m%dT%H%M%S%fZ}-{sha256[:16]}.parquet").open("xb") as f:
        f.write(record.to_parquet(index=False))
    return path


def read_provenance(lake_dir: Path) -> pd.DataFrame:
    """All provenance records, oldest first."""
    pattern = str(lake_dir / PROVENANCE_DIR / "*.parquet")
    query = "select * from read_parquet(?) order by fetched_at, path"
    return duckdb.execute(query, [pattern]).df()
