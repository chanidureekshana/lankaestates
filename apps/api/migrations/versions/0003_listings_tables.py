"""listings tables: properties, media, price_history

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mssql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Written out in full on purpose: migrations never import app code.
PRICE_PER_PERCH = "CAST(ROUND(asking_price_lkr / NULLIF(size_perches, 0), 2) AS DECIMAL(18, 2))"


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
    # ---------------- properties ----------------
    op.create_table(
        "properties",
        _id_column(),
        sa.Column("seller_profile_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.Unicode(200), nullable=False),
        sa.Column("description", sa.UnicodeText(), nullable=True),
        sa.Column("land_type", sa.Unicode(20), nullable=False),
        sa.Column("size_perches", sa.Numeric(12, 2), nullable=False),
        sa.Column("asking_price_lkr", sa.Numeric(15, 2), nullable=False),
        sa.Column(
            "price_per_perch", sa.Numeric(18, 2), sa.Computed(PRICE_PER_PERCH, persisted=True)
        ),
        sa.Column("town_id", sa.Uuid(), nullable=False),
        sa.Column("area_id", sa.Uuid(), nullable=True),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("coordinate_precision", sa.Unicode(20), nullable=True),
        sa.Column("road_access", sa.Unicode(20), nullable=True),
        sa.Column("distance_to_main_road_m", sa.Integer(), nullable=True),
        sa.Column("has_electricity", sa.Boolean(), nullable=True),
        sa.Column("has_water", sa.Boolean(), nullable=True),
        sa.Column("deed_type", sa.Unicode(100), nullable=True),
        sa.Column("source", sa.Unicode(30), nullable=False),
        sa.Column("source_reference", sa.Unicode(500), nullable=True),
        sa.Column(
            "last_confirmed_at",
            mssql.DATETIMEOFFSET(),
            server_default=sa.text("SYSDATETIMEOFFSET()"),
            nullable=False,
        ),
        sa.Column("status", sa.Unicode(20), server_default=sa.text("'draft'"), nullable=False),
        sa.Column("submitted_at", mssql.DATETIMEOFFSET(), nullable=True),
        sa.Column("published_at", mssql.DATETIMEOFFSET(), nullable=True),
        sa.Column("expires_at", mssql.DATETIMEOFFSET(), nullable=True),
        sa.Column("is_verified", sa.Boolean(), server_default=sa.text("0"), nullable=False),
        sa.Column("verified_at", mssql.DATETIMEOFFSET(), nullable=True),
        sa.Column("verified_by_id", sa.Uuid(), nullable=True),
        *_timestamp_columns(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_properties")),
        sa.ForeignKeyConstraint(
            ["seller_profile_id"],
            ["seller_profiles.id"],
            name=op.f("fk_properties_seller_profile_id_seller_profiles"),
        ),
        sa.ForeignKeyConstraint(
            ["town_id"], ["locations.id"], name=op.f("fk_properties_town_id_locations")
        ),
        sa.ForeignKeyConstraint(
            ["area_id"], ["locations.id"], name=op.f("fk_properties_area_id_locations")
        ),
        sa.ForeignKeyConstraint(
            ["verified_by_id"], ["users.id"], name=op.f("fk_properties_verified_by_id_users")
        ),
        sa.CheckConstraint(
            "land_type IN ('residential', 'agricultural', 'commercial', 'tourism', 'mixed', 'other')",
            name=op.f("ck_properties_land_type_valid"),
        ),
        sa.CheckConstraint(
            "road_access IN ('main_road', 'tarred_road', 'gravel_road', 'footpath', 'none')",
            name=op.f("ck_properties_road_access_valid"),
        ),
        sa.CheckConstraint(
            "coordinate_precision IN ('exact', 'approximate')",
            name=op.f("ck_properties_coordinate_precision_valid"),
        ),
        sa.CheckConstraint(
            "source IN ('seller_submitted', 'agent_import', 'field_collection')",
            name=op.f("ck_properties_source_valid"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'pending_review', 'changes_requested', 'active', "
            "'sold', 'withdrawn', 'expired', 'rejected')",
            name=op.f("ck_properties_status_valid"),
        ),
        sa.CheckConstraint("size_perches > 0", name=op.f("ck_properties_size_positive")),
        sa.CheckConstraint("asking_price_lkr > 0", name=op.f("ck_properties_price_positive")),
        sa.CheckConstraint(
            "distance_to_main_road_m IS NULL OR distance_to_main_road_m >= 0",
            name=op.f("ck_properties_distance_not_negative"),
        ),
        sa.CheckConstraint("LEN(title) > 0", name=op.f("ck_properties_title_not_empty")),
        sa.CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL AND coordinate_precision IS NULL) "
            "OR (latitude IS NOT NULL AND longitude IS NOT NULL "
            "AND coordinate_precision IS NOT NULL)",
            name=op.f("ck_properties_coordinates_complete"),
        ),
        sa.CheckConstraint(
            "latitude BETWEEN 5.5 AND 10.0 AND longitude BETWEEN 79.0 AND 82.5",
            name=op.f("ck_properties_coordinates_in_sri_lanka"),
        ),
        sa.CheckConstraint(
            "status <> 'active' OR (published_at IS NOT NULL AND expires_at IS NOT NULL)",
            name=op.f("ck_properties_active_has_dates"),
        ),
        sa.CheckConstraint(
            "is_verified = 0 OR (verified_at IS NOT NULL AND verified_by_id IS NOT NULL)",
            name=op.f("ck_properties_verified_has_audit"),
        ),
    )
    # geography has no SQLAlchemy equivalent, so it is added with plain SQL.
    op.execute("ALTER TABLE properties ADD point GEOGRAPHY NULL")
    op.execute("CREATE SPATIAL INDEX six_properties_point ON properties (point)")
    op.create_index("ix_properties_seller_status", "properties", ["seller_profile_id", "status"])
    op.create_index(
        "ix_properties_status_town_area", "properties", ["status", "town_id", "area_id"]
    )
    op.create_index("ix_properties_status_published", "properties", ["status", "published_at"])
    op.create_index(
        "ix_properties_status_price_per_perch", "properties", ["status", "price_per_perch"]
    )
    op.create_index("ix_properties_status_expires", "properties", ["status", "expires_at"])

    # ---------------- media ----------------
    op.create_table(
        "media",
        _id_column(),
        sa.Column("property_id", sa.Uuid(), nullable=False),
        sa.Column("storage_key", sa.Unicode(400), nullable=False),
        sa.Column("content_type", sa.Unicode(100), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("position", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("is_cover", sa.Boolean(), server_default=sa.text("0"), nullable=False),
        sa.Column("alt_text", sa.Unicode(300), nullable=True),
        sa.Column("status", sa.Unicode(20), server_default=sa.text("'uploading'"), nullable=False),
        *_timestamp_columns(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_media")),
        sa.ForeignKeyConstraint(
            ["property_id"], ["properties.id"], name=op.f("fk_media_property_id_properties")
        ),
        sa.UniqueConstraint("storage_key", name=op.f("uq_media_storage_key")),
        sa.CheckConstraint(
            "status IN ('uploading', 'processing', 'ready', 'failed')",
            name=op.f("ck_media_status_valid"),
        ),
        sa.CheckConstraint("size_bytes > 0", name=op.f("ck_media_size_positive")),
    )
    op.create_index("ix_media_property_id", "media", ["property_id", "position"])
    op.create_index(
        "uq_media_property_cover",
        "media",
        ["property_id"],
        unique=True,
        mssql_where=sa.text("is_cover = 1"),
    )

    # ---------------- price_history ----------------
    op.create_table(
        "price_history",
        _id_column(),
        sa.Column("property_id", sa.Uuid(), nullable=False),
        sa.Column("asking_price_lkr", sa.Numeric(15, 2), nullable=False),
        sa.Column("size_perches", sa.Numeric(12, 2), nullable=False),
        sa.Column(
            "price_per_perch", sa.Numeric(18, 2), sa.Computed(PRICE_PER_PERCH, persisted=True)
        ),
        sa.Column(
            "recorded_at",
            mssql.DATETIMEOFFSET(),
            server_default=sa.text("SYSDATETIMEOFFSET()"),
            nullable=False,
        ),
        sa.Column("changed_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("change_source", sa.Unicode(20), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_price_history")),
        sa.ForeignKeyConstraint(
            ["property_id"], ["properties.id"], name=op.f("fk_price_history_property_id_properties")
        ),
        sa.ForeignKeyConstraint(
            ["changed_by_user_id"],
            ["users.id"],
            name=op.f("fk_price_history_changed_by_user_id_users"),
        ),
        sa.CheckConstraint(
            "change_source IN ('initial', 'seller_edit', 'admin_edit', 'import')",
            name=op.f("ck_price_history_change_source_valid"),
        ),
        sa.CheckConstraint("asking_price_lkr > 0", name=op.f("ck_price_history_price_positive")),
        sa.CheckConstraint("size_perches > 0", name=op.f("ck_price_history_size_positive")),
    )
    op.create_index(
        "ix_price_history_property_recorded", "price_history", ["property_id", "recorded_at"]
    )


def downgrade() -> None:
    # Dropping a table drops its indexes (including the spatial one).
    op.drop_table("price_history")
    op.drop_table("media")
    op.drop_table("properties")
