from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, Unicode, Uuid, text
from sqlalchemy.dialects.mssql import DATETIMEOFFSET
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin, check_in


class RevokeReason(StrEnum):
    rotated = "rotated"  # replaced by a newer token in the same family
    logout = "logout"
    reuse = "reuse"  # an old token was replayed: the whole family is revoked
    admin = "admin"  # account disabled or removed


class RefreshToken(UUIDPrimaryKeyMixin, Base):
    """One refresh token. Tokens that descend from the same login share a family_id."""

    __tablename__ = "refresh_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False)
    family_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    token_hash: Mapped[str] = mapped_column(Unicode(64), nullable=False)  # SHA-256, hex
    created_at: Mapped[datetime] = mapped_column(
        DATETIMEOFFSET, nullable=False, server_default=text("SYSDATETIMEOFFSET()")
    )
    expires_at: Mapped[datetime] = mapped_column(DATETIMEOFFSET, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DATETIMEOFFSET)
    revoked_reason: Mapped[str | None] = mapped_column(Unicode(20))
    user_agent: Mapped[str | None] = mapped_column(Unicode(300))

    __table_args__ = (
        CheckConstraint(check_in("revoked_reason", RevokeReason), name="revoked_reason_valid"),
        CheckConstraint(
            "(revoked_at IS NULL AND revoked_reason IS NULL) "
            "OR (revoked_at IS NOT NULL AND revoked_reason IS NOT NULL)",
            name="revoked_pair",
        ),
        Index("uq_refresh_tokens_token_hash", "token_hash", unique=True),
        Index("ix_refresh_tokens_user_id", "user_id"),
        Index("ix_refresh_tokens_family_id", "family_id"),
    )
