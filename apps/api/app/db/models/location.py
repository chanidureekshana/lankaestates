from __future__ import annotations

import uuid
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Connection,
    ForeignKey,
    Index,
    Numeric,
    Unicode,
    UniqueConstraint,
    Uuid,
    event,
    text,
)
from sqlalchemy.orm import Mapped, Mapper, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, check_in
from app.db.types import Geography, point_or_none


class LocationLevel(StrEnum):
    province = "province"
    district = "district"
    town = "town"
    area = "area"


class Location(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One hierarchy node: province > district > town > area."""

    __tablename__ = "locations"
    __mapper_args__ = {"batch": False}

    parent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("locations.id"))
    level: Mapped[str] = mapped_column(Unicode(20), nullable=False)
    name_en: Mapped[str] = mapped_column(Unicode(200), nullable=False)
    name_si: Mapped[str | None] = mapped_column(Unicode(200))
    name_ta: Mapped[str | None] = mapped_column(Unicode(200))
    slug: Mapped[str] = mapped_column(Unicode(200), nullable=False)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    # Derived from latitude/longitude by the listener below. Read back as WKT text.
    center: Mapped[str | None] = mapped_column(Geography(), deferred=True)
    is_pilot: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("0"))

    __table_args__ = (
        UniqueConstraint("parent_id", "slug", name="uq_locations_parent_slug"),
        CheckConstraint(check_in("level", LocationLevel), name="level_valid"),
        CheckConstraint("latitude BETWEEN -90 AND 90", name="latitude_range"),
        CheckConstraint("longitude BETWEEN -180 AND 180", name="longitude_range"),
        CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL) "
            "OR (latitude IS NOT NULL AND longitude IS NOT NULL)",
            name="lat_lng_pair",
        ),
        Index("ix_locations_parent_id", "parent_id"),
        Index("ix_locations_name_en", "name_en"),
    )


def _sync_center_on_insert(
    _mapper: Mapper[Location], _connection: Connection, target: Location
) -> None:
    center = point_or_none(target.latitude, target.longitude)
    if center is not None:
        target.center = center


def _sync_center_on_update(
    _mapper: Mapper[Location], _connection: Connection, target: Location
) -> None:
    target.center = point_or_none(target.latitude, target.longitude)


event.listen(Location, "before_insert", _sync_center_on_insert)
event.listen(Location, "before_update", _sync_center_on_update)
