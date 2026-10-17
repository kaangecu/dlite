"""Curated store migrations (Alembic, revisions in `dl_data/migrations/versions/`).

Run: `uv run --frozen python -m dl_data.db upgrade [revision]` with DATABASE_URL set.
"""

import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config

MIGRATIONS = Path(__file__).parent / "migrations"


def _config(database_url: str) -> Config:
    # SQLAlchemy needs the psycopg 3 driver named; configparser needs '%' escaped.
    url = database_url.replace("postgresql://", "postgresql+psycopg://", 1).replace(
        "postgres://", "postgresql+psycopg://", 1
    )
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return config


def upgrade(database_url: str, revision: str = "head") -> None:
    command.upgrade(_config(database_url), revision)


def downgrade(database_url: str, revision: str) -> None:
    command.downgrade(_config(database_url), revision)


if __name__ == "__main__":
    action, *rest = sys.argv[1:] or ["upgrade"]
    {"upgrade": upgrade, "downgrade": downgrade}[action](
        os.environ["DATABASE_URL"], *(rest or ["head" if action == "upgrade" else "-1"])
    )
