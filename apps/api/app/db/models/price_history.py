from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, Computed, ForeignKey, Index, Numeric, Unicode, Uuid, text
from sqlalchemy.dialects.mssql import DATETIMEOFFSET
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin, check_in
from app.db.models.property import PRICE_PER_PERCH_SQL


class PriceChangeSource(StrEnum):
    initial = "initial"
    seller_edit = "seller_edit"
    admin_edit = "admin_edit"
    import_ = "import"


class PriceHistory(UUIDPrimaryKeyMixin, Base):
    """Append-only: one row for the first price and size, and one per later change.

    Never update or delete rows here (pack 2.4, "No overwriting"). The service layer has no
    update path for this table; production database permissions should deny UPDATE/DELETE too.
    """

    __tablename__ = "price_history"

    property_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("properties.id"), nullable=False
    )
    asking_price_lkr: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    size_perches: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    price_per_perch: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2), Computed(PRICE_PER_PERCH_SQL, persisted=True)
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DATETIMEOFFSET, nullable=False, server_default=text("SYSDATETIMEOFFSET()")
    )
    changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    change_source: Mapped[str] = mapped_column(Unicode(20), nullable=False)

    __table_args__ = (
        CheckConstraint(check_in("change_source", PriceChangeSource), name="change_source_valid"),
        CheckConstraint("asking_price_lkr > 0", name="price_positive"),
        CheckConstraint("size_perches > 0", name="size_positive"),
        Index("ix_price_history_property_recorded", "property_id", "recorded_at"),
    )
