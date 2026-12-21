import re
import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]

_PHONE_RE = re.compile(r"^\+?\d{9,15}$")


def clean_phone(value: str) -> str:
    cleaned = re.sub(r"[\s\-()]", "", value)
    if not _PHONE_RE.match(cleaned):
        raise ValueError("Enter a valid phone number, for example 0771234567.")
    return cleaned


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    # Not stripped: spaces may be part of a deliberate passphrase.
    password: str = Field(min_length=10, max_length=128)
    full_name: Name
    role: Literal["buyer", "seller"] = "buyer"  # admins are never created through the API
    phone: str | None = None  # required for sellers (checked in the service)
    display_name: Name | None = None  # sellers only; defaults to full_name

    @field_validator("email")
    @classmethod
    def _normalise_email(cls, value: str) -> str:
        return str(value).strip().lower()

    @field_validator("phone")
    @classmethod
    def _validate_phone(cls, value: str | None) -> str | None:
        return None if value is None or not value.strip() else clean_phone(value)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _normalise_email(cls, value: str) -> str:
        return str(value).strip().lower()


class SellerProfileOut(BaseModel):
    """Only ever returned to the seller themselves (in /me and auth responses)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    display_name: str
    seller_type: str
    contact_phone: str
    whatsapp_number: str | None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str
    role: str
    preferred_language: str
    phone: str | None
    seller_profile: SellerProfileOut | None


class AuthResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    expires_in: int  # seconds
    user: UserOut
