"""Shared fixture: a throwaway, migrated curated-store database."""

import os
import uuid
from collections.abc import Iterator
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest
from dl_data import db

DATABASE_URL = os.environ.get("DATABASE_URL")


@pytest.fixture
def migrated_db_url() -> Iterator[str]:
    """URL of a fresh database at the latest migration; dropped afterwards."""
    assert DATABASE_URL, "CI must set DATABASE_URL"
    name = f"dlite_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    url = urlunsplit(urlsplit(DATABASE_URL)._replace(path=f"/{name}"))
    try:
        db.upgrade(url)
        yield url
    finally:
        with psycopg.connect(DATABASE_URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')
