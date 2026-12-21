"""Shared FastAPI dependencies: database session, current user, role guards."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import TokenError, decode_access_token
from app.db.models import SellerProfile, User, UserRole
from app.db.session import get_session

SessionDep = Annotated[Session, Depends(get_session)]

_bearer = HTTPBearer(auto_error=False)
_WWW_AUTHENTICATE = {"WWW-Authenticate": "Bearer"}


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: SessionDep,
) -> User:
    """Identity comes from the access token, and the user is loaded fresh on every request,
    so a disabled account or changed role takes effect immediately."""
    if credentials is None:
        raise AppError(
            "not_authenticated",
            "Please sign in to continue.",
            status_code=401,
            headers=_WWW_AUTHENTICATE,
        )
    try:
        claims = decode_access_token(credentials.credentials)
    except TokenError as exc:
        message = (
            "Your session has expired."
            if exc.code == "token_expired"
            else "Your sign-in is not valid. Please sign in again."
        )
        raise AppError(exc.code, message, status_code=401, headers=_WWW_AUTHENTICATE) from exc

    user = session.get(User, claims.user_id)
    if user is None or not user.is_active:
        raise AppError(
            "not_authenticated",
            "Please sign in to continue.",
            status_code=401,
            headers=_WWW_AUTHENTICATE,
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: UserRole) -> Callable[..., User]:
    """Dependency factory: `Depends(require_roles(UserRole.admin))` returns the user or 403s."""
    allowed = {role.value for role in roles}

    def dependency(user: CurrentUser) -> User:
        if user.role not in allowed:
            raise AppError("forbidden", "You do not have access to this page.", status_code=403)
        return user

    return dependency


AdminUser = Annotated[User, Depends(require_roles(UserRole.admin))]


def require_seller_profile(
    user: Annotated[User, Depends(require_roles(UserRole.seller))],
) -> SellerProfile:
    """The signed-in seller's own profile, taken from the token and never from the URL.

    Every /seller/... route should depend on this, and filter its data by `profile.id`.
    When a seller asks for something that belongs to someone else, answer 404, not 403,
    so the response does not confirm the id exists.
    """
    profile = user.seller_profile
    if profile is None:
        raise AppError(
            "seller_profile_missing",
            "Your seller profile is not set up. Please contact support.",
            status_code=403,
        )
    return profile


SellerProfileDep = Annotated[SellerProfile, Depends(require_seller_profile)]
