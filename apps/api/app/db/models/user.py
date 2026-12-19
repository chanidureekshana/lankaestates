from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Unicode, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.mssql import DATETIMEOFFSET
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, check_in


class UserRole(StrEnum):
    buyer = "buyer"
    seller = "seller"
    admin = "admin"


class Language(StrEnum):
    en = "en"
    si = "si"
    ta = "ta"


class SellerType(StrEnum):
    owner = "owner"
    agent = "agent"


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"

    # SQL Server's default collation is case-insensitive, so the unique constraint treats
    # "A@x.com" and "a@x.com" as the same address. The API still lower-cases on the way in.
    email: Mapped[str] = mapped_column(Unicode(320), nullable=False)
    password_hash: Mapped[str] = mapped_column(Unicode(255), nullable=False)
    full_name: Mapped[str] = mapped_column(Unicode(200), nullable=False)
    phone: Mapped[str | None] = mapped_column(Unicode(32))
    role: Mapped[str] = mapped_column(Unicode(20), nullable=False, server_default=text("'buyer'"))
    preferred_language: Mapped[str] = mapped_column(
        Unicode(5), nullable=False, server_default=text("'en'")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("1"))
    last_login_at: Mapped[datetime | None] = mapped_column(DATETIMEOFFSET)

    seller_profile: Mapped[SellerProfile | None] = relationship(
        back_populates="user", uselist=False
    )

    __table_args__ = (
        UniqueConstraint("email"),
        CheckConstraint(check_in("role", UserRole), name="role_valid"),
        CheckConstraint(check_in("preferred_language", Language), name="language_valid"),
    )


class SellerProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "seller_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False)
    display_name: Mapped[str] = mapped_column(Unicode(200), nullable=False)
    seller_type: Mapped[str] = mapped_column(
        Unicode(20), nullable=False, server_default=text("'owner'")
    )
    # Contact privacy: these two columns must never be selected by list/bulk endpoints.
    contact_phone: Mapped[str] = mapped_column(Unicode(32), nullable=False)
    whatsapp_number: Mapped[str | None] = mapped_column(Unicode(32))
    bio: Mapped[str | None] = mapped_column(Unicode(1000))

    user: Mapped[User] = relationship(back_populates="seller_profile")

    __table_args__ = (
        UniqueConstraint("user_id"),
        CheckConstraint(check_in("seller_type", SellerType), name="seller_type_valid"),
    )
