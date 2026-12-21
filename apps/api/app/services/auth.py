"""Authentication business logic: registration, login, refresh rotation, logout."""

import json
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, ErrorDetail
from app.core.security import (
    burn_password_time,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    password_needs_rehash,
    verify_password,
)
from app.db.models import AnalyticsEvent, RefreshToken, RevokeReason, SellerProfile, User
from app.schemas.auth import RegisterRequest

# Two browser tabs may refresh at the same moment. A token rotated less than this long ago is
# refused quietly (the client retries with the new cookie) instead of being treated as theft.
ROTATION_GRACE = timedelta(seconds=10)


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _invalid_refresh() -> AppError:
    return AppError(
        "refresh_token_invalid", "Your session has ended. Please sign in again.", status_code=401
    )


def _new_refresh_row(
    session: Session, user_id: uuid.UUID, family_id: uuid.UUID, user_agent: str | None
) -> str:
    raw = new_refresh_token()
    session.add(
        RefreshToken(
            user_id=user_id,
            family_id=family_id,
            token_hash=hash_refresh_token(raw),
            expires_at=_now() + timedelta(days=get_settings().refresh_token_days),
            user_agent=(user_agent or "")[:300] or None,
        )
    )
    return raw


def _revoke_family(session: Session, family_id: uuid.UUID, reason: RevokeReason) -> None:
    session.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_now(), revoked_reason=reason.value)
    )


def _find_refresh_token(session: Session, raw: str) -> RefreshToken | None:
    return session.execute(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw))
    ).scalar_one_or_none()


# ---------------- register ----------------


def register_user(
    session: Session, data: RegisterRequest, user_agent: str | None
) -> tuple[User, str]:
    """Create the account and seller profile, then return the first refresh token."""
    if data.role == "seller" and not data.phone:
        raise AppError(
            "validation_error",
            "Some fields are invalid. Please check them and try again.",
            status_code=422,
            details=[
                ErrorDetail(field="phone", message="Sellers must give a contact phone number.")
            ],
        )

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        phone=data.phone,
        role=data.role,
    )
    session.add(user)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise AppError(
            "email_taken",
            "An account with this email already exists.",
            status_code=409,
            details=[ErrorDetail(field="email", message="This email is already registered.")],
        ) from exc

    if data.role == "seller" and data.phone:
        session.add(
            SellerProfile(
                user_id=user.id,
                display_name=data.display_name or data.full_name,
                contact_phone=data.phone,
            )
        )

    session.add(
        AnalyticsEvent(
            event_name="registration_completed",
            source="server",
            user_id=user.id,
            properties=json.dumps({"role": data.role}),
        )
    )
    raw = _new_refresh_row(session, user.id, uuid.uuid4(), user_agent)
    session.commit()
    return user, raw


# ---------------- login ----------------


def login_user(
    session: Session, email: str, password: str, user_agent: str | None
) -> tuple[User, str]:
    invalid = AppError("invalid_credentials", "Incorrect email or password.", status_code=401)

    user = session.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None:
        burn_password_time(password)  # same response time as a wrong password
        raise invalid
    if not verify_password(user.password_hash, password):
        raise invalid
    if not user.is_active:  # only revealed to someone who knew the correct password
        raise AppError("account_disabled", "This account has been disabled.", status_code=403)

    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    user.last_login_at = _now()
    raw = _new_refresh_row(session, user.id, uuid.uuid4(), user_agent)
    session.commit()
    return user, raw


# ---------------- refresh ----------------


def rotate_refresh_token(session: Session, raw: str, user_agent: str | None) -> tuple[User, str]:
    row = _find_refresh_token(session, raw)
    if row is None:
        raise _invalid_refresh()

    now = _now()
    if row.revoked_at is not None:
        just_rotated = (
            row.revoked_reason == RevokeReason.rotated.value
            and now - _aware(row.revoked_at) <= ROTATION_GRACE
        )
        if not just_rotated:
            # An old token came back: someone may have copied it. End the whole session family.
            _revoke_family(session, row.family_id, RevokeReason.reuse)
            session.commit()
        raise _invalid_refresh()

    if _aware(row.expires_at) <= now:
        raise _invalid_refresh()

    user = session.get(User, row.user_id)
    if user is None or not user.is_active:
        _revoke_family(session, row.family_id, RevokeReason.admin)
        session.commit()
        raise _invalid_refresh()

    row.revoked_at = now
    row.revoked_reason = RevokeReason.rotated.value
    new_raw = _new_refresh_row(session, user.id, row.family_id, user_agent)
    session.commit()
    return user, new_raw


# ---------------- logout ----------------


def logout_user(session: Session, raw: str | None) -> None:
    if not raw:
        return
    row = _find_refresh_token(session, raw)
    if row is not None:
        _revoke_family(session, row.family_id, RevokeReason.logout)
        session.commit()
