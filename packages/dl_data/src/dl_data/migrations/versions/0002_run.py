"""Run table: one row per results run, mirroring its manifest.

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE run (
            run_id        text PRIMARY KEY,
            scenario_hash text NOT NULL,
            git_sha       text NOT NULL,
            data_snapshot text NOT NULL,
            solver        text NOT NULL,
            seed          bigint NOT NULL,
            status        text NOT NULL CHECK (status IN ('complete', 'failed')),
            created_at    timestamptz NOT NULL DEFAULT now()
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE run")
