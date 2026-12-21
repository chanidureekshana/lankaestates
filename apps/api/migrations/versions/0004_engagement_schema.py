"""engagement schema

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mssql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "analytics_events",
        sa.Column("id", sa.Uuid(), server_default=sa.text("NEWSEQUENTIALID()"), nullable=False),
        sa.Column("event_name", sa.Unicode(100), nullable=False),
        sa.Column("source", sa.Unicode(20), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("properties", sa.UnicodeText(), nullable=True),
        sa.Column(
            "created_at",
            mssql.DATETIMEOFFSET(),
            server_default=sa.text("SYSDATETIMEOFFSET()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analytics_events")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_analytics_events_user_id_users")
        ),
    )
    op.create_index("ix_analytics_events_event_name", "analytics_events", ["event_name"])
    op.create_index("ix_analytics_events_user_id", "analytics_events", ["user_id"])


def downgrade() -> None:
    op.drop_table("analytics_events")
