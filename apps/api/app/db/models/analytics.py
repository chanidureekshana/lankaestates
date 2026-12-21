from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Unicode, UnicodeText, Uuid, text
from sqlalchemy.dialects.mssql import DATETIMEOFFSET
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class AnalyticsEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "analytics_events"

    event_name: Mapped[str] = mapped_column(Unicode(100), nullable=False)
    source: Mapped[str] = mapped_column(Unicode(20), nullable=False)
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    properties: Mapped[str | None] = mapped_column(UnicodeText)
    created_at: Mapped[datetime] = mapped_column(
        DATETIMEOFFSET, nullable=False, server_default=text("SYSDATETIMEOFFSET()")
    )
