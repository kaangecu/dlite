"""Curated core: licence, series, observation (TimescaleDB hypertable on valid_from).

Revision ID: 0001
Revises:
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb")
    op.execute(
        """
        CREATE TABLE licence (
            licence_id       text PRIMARY KEY,
            name             text NOT NULL,
            terms_url        text NOT NULL,
            redistribute     boolean NOT NULL,
            show_to_customer boolean NOT NULL,
            ml_training      boolean NOT NULL,
            attribution      text NOT NULL
        );
        CREATE TABLE series (
            series_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            name       text NOT NULL UNIQUE,
            source     text NOT NULL,
            unit       text NOT NULL,
            licence_id text NOT NULL REFERENCES licence (licence_id)
        );
        CREATE TABLE observation (
            series_id     bigint NOT NULL REFERENCES series (series_id),
            valid_from    timestamptz NOT NULL,
            issued_at     timestamptz NOT NULL,
            value         double precision NOT NULL,
            ingest_run_id text NOT NULL,
            PRIMARY KEY (series_id, valid_from, issued_at)
        );
        SELECT create_hypertable('observation', by_range('valid_from'));
        CREATE FUNCTION observation_insert_only() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'observation is insert-only: write a new issued_at instead';
        END $$;
        CREATE TRIGGER observation_no_update BEFORE UPDATE ON observation
            FOR EACH ROW EXECUTE FUNCTION observation_insert_only();
        """
    )
    # Seed rows from the published terms (sources in the PR description).
    op.execute(
        """
        INSERT INTO licence VALUES
        ('CC-BY-4.0', 'Creative Commons Attribution 4.0 International (SMARD)',
         'https://www.smard.de/en/datennutzung', true, true, true,
         'Bundesnetzagentur | SMARD.de'),
        ('entsoe-tp-open-data',
         'ENTSO-E Transparency Platform: list of data available for free re-use, CC BY 4.0',
         'https://transparencyplatform.zendesk.com/hc/en-us/articles/40921911218961-Legal-Terms-and-Conditions',
         true, true, true, 'Source: ENTSO-E Transparency Platform')
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE observation;
        DROP FUNCTION observation_insert_only();
        DROP TABLE series;
        DROP TABLE licence;
        """
    )
