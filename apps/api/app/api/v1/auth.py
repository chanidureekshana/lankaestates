from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Request, Response

from app.api.deps import CurrentUser, SessionDep
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.rate_limit import hit, key_fingerprint, limit_by_ip
from app.core.security import create_access_token
from app.db.models import User
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserOut
from app.services import auth as auth_service

REFRESH_COOKIE = "refresh_token"
COOKIE_PATH = "/api/v1/auth"  # the cookie is only ever sent to the auth endpoints

router = APIRouter(prefix="/auth", tags=["auth"])
me_router = APIRouter(tags=["auth"])


def _set_refresh_cookie(response: Response, raw: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=raw,
        max_age=settings.refresh_token_days * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path=COOKIE_PATH,
    )


def _auth_response(user: User, response: Response, raw_refresh: str) -> AuthResponse:
    token, expires_in = create_access_token(user.id)
    _set_refresh_cookie(response, raw_refresh)
    response.headers["Cache-Control"] = "no-store"
    return AuthResponse(
        access_token=token, expires_in=expires_in, user=UserOut.model_validate(user)
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=201,
    dependencies=[Depends(limit_by_ip("register", 10, 3600))],
)
def register(
    body: RegisterRequest, request: Request, response: Response, session: SessionDep
) -> AuthResponse:
    user, raw = auth_service.register_user(session, body, request.headers.get("user-agent"))
    return _auth_response(user, response, raw)


@router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(limit_by_ip("login", 30, 300))],
)
def login(
    body: LoginRequest, request: Request, response: Response, session: SessionDep
) -> AuthResponse:
    hit(f"login:email:{key_fingerprint(body.email)}", 8, 900)
    user, raw = auth_service.login_user(
        session, body.email, body.password, request.headers.get("user-agent")
    )
    return _auth_response(user, response, raw)


@router.post(
    "/refresh",
    response_model=AuthResponse,
    dependencies=[Depends(limit_by_ip("refresh", 60, 60))],
)
def refresh(
    request: Request,
    response: Response,
    session: SessionDep,
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> AuthResponse:
    if not refresh_token:
        raise AppError("refresh_token_missing", "Please sign in to continue.", status_code=401)
    user, raw = auth_service.rotate_refresh_token(
        session, refresh_token, request.headers.get("user-agent")
    )
    return _auth_response(user, response, raw)


@router.post("/logout", status_code=204)
def logout(
    session: SessionDep,
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> Response:
    """Works even if the access token has expired: only the refresh cookie matters."""
    auth_service.logout_user(session, refresh_token)
    response = Response(status_code=204)
    settings = get_settings()
    response.delete_cookie(
        key=REFRESH_COOKIE,
        path=COOKIE_PATH,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )
    return response


@me_router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
