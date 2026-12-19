"""core tables: users, seller_profiles, locations

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mssql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _id_column() -> sa.Column[sa.Uuid]:
    return sa.Column("id", sa.Uuid(), server_default=sa.text("NEWSEQUENTIALID()"), nullable=False)


def _timestamp_columns() -> list[sa.Column[object]]:
    return [
        sa.Column(
            "created_at",
            mssql.DATETIMEOFFSET(),
            server_default=sa.text("SYSDATETIMEOFFSET()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            mssql.DATETIMEOFFSET(),
            server_default=sa.text("SYSDATETIMEOFFSET()"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    # ---------------- users ----------------
    op.create_table(
        "users",
        _id_column(),
        sa.Column("email", sa.Unicode(320), nullable=False),
        sa.Column("password_hash", sa.Unicode(255), nullable=False),
        sa.Column("full_name", sa.Unicode(200), nullable=False),
        sa.Column("phone", sa.Unicode(32), nullable=True),
        sa.Column("role", sa.Unicode(20), server_default=sa.text("'buyer'"), nullable=False),
        sa.Column(
            "preferred_language", sa.Unicode(5), server_default=sa.text("'en'"), nullable=False
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("1"), nullable=False),
        sa.Column("last_login_at", mssql.DATETIMEOFFSET(), nullable=True),
        *_timestamp_columns(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
        sa.CheckConstraint(
            "role IN ('buyer', 'seller', 'admin')", name=op.f("ck_users_role_valid")
        ),
        sa.CheckConstraint(
            "preferred_language IN ('en', 'si', 'ta')", name=op.f("ck_users_language_valid")
        ),
    )

    # ---------------- seller_profiles ----------------
    op.create_table(
        "seller_profiles",
        _id_column(),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("display_name", sa.Unicode(200), nullable=False),
        sa.Column("seller_type", sa.Unicode(20), server_default=sa.text("'owner'"), nullable=False),
        sa.Column("contact_phone", sa.Unicode(32), nullable=False),
        sa.Column("whatsapp_number", sa.Unicode(32), nullable=True),
        sa.Column("bio", sa.Unicode(1000), nullable=True),
        *_timestamp_columns(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_seller_profiles")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_seller_profiles_user_id_users")
        ),
        sa.UniqueConstraint("user_id", name=op.f("uq_seller_profiles_user_id")),
        sa.CheckConstraint(
            "seller_type IN ('owner', 'agent')", name=op.f("ck_seller_profiles_seller_type_valid")
        ),
    )

    # ---------------- locations ----------------
    op.create_table(
        "locations",
        _id_column(),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("level", sa.Unicode(20), nullable=False),
        sa.Column("name_en", sa.Unicode(200), nullable=False),
        sa.Column("name_si", sa.Unicode(200), nullable=True),
        sa.Column("name_ta", sa.Unicode(200), nullable=True),
        sa.Column("slug", sa.Unicode(200), nullable=False),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("is_pilot", sa.Boolean(), server_default=sa.text("0"), nullable=False),
        *_timestamp_columns(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_locations")),
        sa.ForeignKeyConstraint(
            ["parent_id"], ["locations.id"], name=op.f("fk_locations_parent_id_locations")
        ),
        sa.UniqueConstraint("parent_id", "slug", name=op.f("uq_locations_parent_slug")),
        sa.CheckConstraint(
            "level IN ('province', 'district', 'town', 'area')",
            name=op.f("ck_locations_level_valid"),
        ),
        sa.CheckConstraint("latitude BETWEEN -90 AND 90", name=op.f("ck_locations_latitude_range")),
        sa.CheckConstraint(
            "longitude BETWEEN -180 AND 180", name=op.f("ck_locations_longitude_range")
        ),
        sa.CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL) "
            "OR (latitude IS NOT NULL AND longitude IS NOT NULL)",
            name=op.f("ck_locations_lat_lng_pair"),
        ),
    )
    # SQL Server's geography type has no SQLAlchemy equivalent, so it is added with plain SQL.
    op.execute("ALTER TABLE locations ADD center GEOGRAPHY NULL")
    op.create_index("ix_locations_parent_id", "locations", ["parent_id"])
    op.create_index("ix_locations_name_en", "locations", ["name_en"])


def downgrade() -> None:
    op.drop_table("locations")
    op.drop_table("seller_profiles")
    op.drop_table("users")
