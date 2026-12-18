"""core tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-18 15:05:10.985141
"""

from collections.abc import Sequence


revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
