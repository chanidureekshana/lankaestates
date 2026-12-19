from __future__ import annotations

import uuid
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Unicode,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, check_in


class MediaStatus(StrEnum):
    uploading = "uploading"
    processing = "processing"
    ready = "ready"
    failed = "failed"


class Media(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A photo of a listing. The file itself lives in object storage; this row points to it."""

    __tablename__ = "media"

    property_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("properties.id"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(Unicode(400), nullable=False)
    content_type: Mapped[str] = mapped_column(Unicode(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    is_cover: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("0"))
    alt_text: Mapped[str | None] = mapped_column(Unicode(300))
    status: Mapped[str] = mapped_column(
        Unicode(20), nullable=False, server_default=text("'uploading'")
    )

    __table_args__ = (
        UniqueConstraint("storage_key"),
        CheckConstraint(check_in("status", MediaStatus), name="status_valid"),
        CheckConstraint("size_bytes > 0", name="size_positive"),
        Index("ix_media_property_id", "property_id", "position"),
        # At most one cover photo per listing
        Index(
            "uq_media_property_cover", "property_id", unique=True, mssql_where=text("is_cover = 1")
        ),
    )
