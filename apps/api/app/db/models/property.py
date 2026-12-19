from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Computed,
    Connection,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Unicode,
    UnicodeText,
    Uuid,
    event,
    text,
)
from sqlalchemy.dialects.mssql import DATETIMEOFFSET
from sqlalchemy.orm import Mapped, Mapper, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, check_in
from app.db.types import Geography, point_or_none

# Price per perch is ALWAYS derived (pack 2.4). NULLIF turns a zero size into NULL, so the
# size_positive CHECK reports a clean constraint error instead of a divide-by-zero error.
PRICE_PER_PERCH_SQL = "CAST(ROUND(asking_price_lkr / NULLIF(size_perches, 0), 2) AS DECIMAL(18, 2))"


class LandType(StrEnum):
    residential = "residential"
    agricultural = "agricultural"
    commercial = "commercial"
    tourism = "tourism"
    mixed = "mixed"
    other = "other"


class RoadAccess(StrEnum):
    main_road = "main_road"
    tarred_road = "tarred_road"
    gravel_road = "gravel_road"
    footpath = "footpath"
    none = "none"


class CoordinatePrecision(StrEnum):
    exact = "exact"
    approximate = "approximate"


class PropertySource(StrEnum):
    seller_submitted = "seller_submitted"
    agent_import = "agent_import"
    field_collection = "field_collection"


class PropertyStatus(StrEnum):
    draft = "draft"
    pending_review = "pending_review"
    changes_requested = "changes_requested"
    active = "active"
    sold = "sold"
    withdrawn = "withdrawn"
    expired = "expired"
    rejected = "rejected"


class Property(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A land listing. All prices are ASKING prices in LKR; all sizes are in perches."""

    __tablename__ = "properties"

    seller_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("seller_profiles.id"), nullable=False
    )

    title: Mapped[str] = mapped_column(Unicode(200), nullable=False)
    description: Mapped[str | None] = mapped_column(UnicodeText)
    land_type: Mapped[str] = mapped_column(Unicode(20), nullable=False)

    size_perches: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    asking_price_lkr: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    price_per_perch: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2), Computed(PRICE_PER_PERCH_SQL, persisted=True)
    )

    town_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("locations.id"), nullable=False)
    area_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("locations.id"))
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    coordinate_precision: Mapped[str | None] = mapped_column(Unicode(20))
    # Derived from latitude/longitude by the listener below. Read back as WKT text.
    point: Mapped[str | None] = mapped_column(Geography(), deferred=True)

    road_access: Mapped[str | None] = mapped_column(Unicode(20))
    distance_to_main_road_m: Mapped[int | None] = mapped_column(Integer)
    has_electricity: Mapped[bool | None] = mapped_column(Boolean)  # NULL = unknown
    has_water: Mapped[bool | None] = mapped_column(Boolean)  # NULL = unknown
    deed_type: Mapped[str | None] = mapped_column(Unicode(100))  # as stated; not verified

    # Provenance (pack 2.4)
    source: Mapped[str] = mapped_column(Unicode(30), nullable=False)
    source_reference: Mapped[str | None] = mapped_column(Unicode(500))
    last_confirmed_at: Mapped[datetime] = mapped_column(
        DATETIMEOFFSET, nullable=False, server_default=text("SYSDATETIMEOFFSET()")
    )

    # Lifecycle (pack 8.2)
    status: Mapped[str] = mapped_column(Unicode(20), nullable=False, server_default=text("'draft'"))
    submitted_at: Mapped[datetime | None] = mapped_column(DATETIMEOFFSET)
    published_at: Mapped[datetime | None] = mapped_column(DATETIMEOFFSET)
    expires_at: Mapped[datetime | None] = mapped_column(DATETIMEOFFSET)

    # Verified flag: set only by an admin, never by the seller (enforced in the API)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("0"))
    verified_at: Mapped[datetime | None] = mapped_column(DATETIMEOFFSET)
    verified_by_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))

    __table_args__ = (
        CheckConstraint(check_in("land_type", LandType), name="land_type_valid"),
        CheckConstraint(check_in("road_access", RoadAccess), name="road_access_valid"),
        CheckConstraint(
            check_in("coordinate_precision", CoordinatePrecision), name="coordinate_precision_valid"
        ),
        CheckConstraint(check_in("source", PropertySource), name="source_valid"),
        CheckConstraint(check_in("status", PropertyStatus), name="status_valid"),
        CheckConstraint("size_perches > 0", name="size_positive"),
        CheckConstraint("asking_price_lkr > 0", name="price_positive"),
        CheckConstraint(
            "distance_to_main_road_m IS NULL OR distance_to_main_road_m >= 0",
            name="distance_not_negative",
        ),
        CheckConstraint("LEN(title) > 0", name="title_not_empty"),
        CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL AND coordinate_precision IS NULL) "
            "OR (latitude IS NOT NULL AND longitude IS NOT NULL "
            "AND coordinate_precision IS NOT NULL)",
            name="coordinates_complete",
        ),
        CheckConstraint(
            "latitude BETWEEN 5.5 AND 10.0 AND longitude BETWEEN 79.0 AND 82.5",
            name="coordinates_in_sri_lanka",
        ),
        CheckConstraint(
            "status <> 'active' OR (published_at IS NOT NULL AND expires_at IS NOT NULL)",
            name="active_has_dates",
        ),
        CheckConstraint(
            "is_verified = 0 OR (verified_at IS NOT NULL AND verified_by_id IS NOT NULL)",
            name="verified_has_audit",
        ),
        Index("ix_properties_seller_status", "seller_profile_id", "status"),
        Index("ix_properties_status_town_area", "status", "town_id", "area_id"),
        Index("ix_properties_status_published", "status", "published_at"),
        Index("ix_properties_status_price_per_perch", "status", "price_per_perch"),
        Index("ix_properties_status_expires", "status", "expires_at"),
        # The spatial index on `point` is created in the migration (see 0003).
    )


def _sync_point(_mapper: Mapper[Property], _connection: Connection, target: Property) -> None:
    target.point = point_or_none(target.latitude, target.longitude)


event.listen(Property, "before_insert", _sync_point)
event.listen(Property, "before_update", _sync_point)
