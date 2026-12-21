from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import uuid4

import jwt
import pytest
from argon2 import PasswordHasher
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.api.deps import require_roles
from app.core.config import get_settings
from app.core.security import hash_refresh_token
from app.db.models import User, UserRole
from app.main import create_app
from tests.auth_helpers import (
    API,
    PASSWORD,
    TEST_DOMAIN,
    new_email,
    purge_test_users,
    refresh_with,
    register,
)

pytestmark = pytest.mark.integration


def _sql(engine: Engine, statement: str, **params: object) -> None:
    with engine.begin() as connection:
        connection.execute(text(statement), params)


def _scalar(engine: Engine, statement: str, **params: object) -> object:
    with engine.connect() as connection:
        return connection.execute(text(statement), params).scalar_one()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# ---------------- register ----------------


def test_register_buyer(api: TestClient, db_engine: Engine) -> None:
    email = new_email()
    response = register(api, email=email.upper())  # emails are normalised to lower case
    assert response.status_code == 201

    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == get_settings().access_token_minutes * 60
    assert body["user"]["email"] == email
    assert body["user"]["role"] == "buyer"
    assert body["user"]["seller_profile"] is None
    assert "password" not in response.text

    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "path=/api/v1/auth" in cookie
    assert response.headers["cache-control"] == "no-store"

    stored = _scalar(db_engine, "SELECT password_hash FROM users WHERE email = :e", e=email)
    assert str(stored).startswith("$argon2id$")

    events = _scalar(
        db_engine,
        "SELECT COUNT(*) FROM analytics_events WHERE event_name = 'registration_completed' "
        "AND source = 'server' AND user_id = (SELECT id FROM users WHERE email = :e)",
        e=email,
    )
    assert events == 1


def test_register_seller_creates_a_profile(api: TestClient) -> None:
    response = register(
        api, role="seller", phone="077 123 4567", display_name="Hill Lands", full_name="Nimal"
    )
    assert response.status_code == 201
    profile = response.json()["user"]["seller_profile"]
    assert profile["display_name"] == "Hill Lands"
    assert profile["contact_phone"] == "0771234567"
    assert profile["seller_type"] == "owner"


def test_seller_must_give_a_phone_number(api: TestClient) -> None:
    response = register(api, role="seller")
    assert response.status_code == 422
    fields = [detail["field"] for detail in response.json()["error"]["details"]]
    assert fields == ["phone"]


def test_admin_cannot_be_self_registered(api: TestClient) -> None:
    response = register(api, role="admin")
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "role"


def test_duplicate_email_is_rejected_ignoring_case(api: TestClient) -> None:
    email = new_email()
    assert register(api, email=email).status_code == 201
    second = register(api, email=email.upper())
    assert second.status_code == 409
    error = second.json()["error"]
    assert error["code"] == "email_taken"
    assert error["details"][0]["field"] == "email"


def test_short_password_is_rejected(api: TestClient) -> None:
    response = register(api, password="short")
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "password"


def test_invalid_email_is_rejected(api: TestClient) -> None:
    response = register(api, email="not-an-email")
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "email"


# ---------------- login ----------------


def test_login_succeeds_and_records_last_login(api: TestClient, db_engine: Engine) -> None:
    email = new_email()
    register(api, email=email)
    api.cookies.clear()

    response = api.post(f"{API}/auth/login", json={"email": email.upper(), "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["access_token"]
    assert "refresh_token=" in response.headers["set-cookie"]
    assert (
        _scalar(
            db_engine,
            "SELECT COUNT(*) FROM users WHERE email = :e AND last_login_at IS NOT NULL",
            e=email,
        )
        == 1
    )


def test_wrong_password_and_unknown_email_look_identical(api: TestClient) -> None:
    email = new_email()
    register(api, email=email)

    wrong = api.post(f"{API}/auth/login", json={"email": email, "password": "wrong-password-1"})
    unknown = api.post(
        f"{API}/auth/login", json={"email": new_email(), "password": "wrong-password-1"}
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["error"]["code"] == unknown.json()["error"]["code"] == "invalid_credentials"
    assert wrong.json()["error"]["message"] == unknown.json()["error"]["message"]


def test_disabled_account_cannot_log_in(api: TestClient, db_engine: Engine) -> None:
    email = new_email()
    register(api, email=email)
    _sql(db_engine, "UPDATE users SET is_active = 0 WHERE email = :e", e=email)

    right = api.post(f"{API}/auth/login", json={"email": email, "password": PASSWORD})
    assert right.status_code == 403
    assert right.json()["error"]["code"] == "account_disabled"

    wrong = api.post(f"{API}/auth/login", json={"email": email, "password": "wrong-password-1"})
    assert wrong.status_code == 401  # no hint about the account state without the right password


def test_login_upgrades_an_outdated_password_hash(api: TestClient, db_engine: Engine) -> None:
    email = new_email()
    register(api, email=email)
    weak = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1).hash(PASSWORD)
    _sql(db_engine, "UPDATE users SET password_hash = :h WHERE email = :e", h=weak, e=email)

    response = api.post(f"{API}/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200
    stored = _scalar(db_engine, "SELECT password_hash FROM users WHERE email = :e", e=email)
    assert stored != weak


# ---------------- /me and access tokens ----------------


def test_me_requires_a_token(api: TestClient) -> None:
    response = api.get(f"{API}/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_returns_the_signed_in_user(api: TestClient) -> None:
    email = new_email()
    token = register(api, email=email).json()["access_token"]
    response = api.get(f"{API}/me", headers=_auth(token))
    assert response.status_code == 200
    assert response.json()["email"] == email


def test_garbage_token_is_rejected(api: TestClient) -> None:
    response = api.get(f"{API}/me", headers=_auth("not.a.token"))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "token_invalid"


def test_expired_token_is_reported_so_the_client_can_refresh(api: TestClient) -> None:
    past = datetime.now(UTC) - timedelta(minutes=5)
    token = jwt.encode(
        {
            "iss": get_settings().jwt_issuer,
            "sub": str(uuid4()),
            "type": "access",
            "iat": past,
            "exp": past,
        },
        get_settings().jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    response = api.get(f"{API}/me", headers=_auth(token))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "token_expired"


def test_token_of_a_deactivated_user_stops_working_immediately(
    api: TestClient, db_engine: Engine
) -> None:
    email = new_email()
    token = register(api, email=email).json()["access_token"]
    assert api.get(f"{API}/me", headers=_auth(token)).status_code == 200

    _sql(db_engine, "UPDATE users SET is_active = 0 WHERE email = :e", e=email)
    assert api.get(f"{API}/me", headers=_auth(token)).status_code == 401


# ---------------- refresh ----------------


def test_refresh_without_a_cookie_is_refused(api: TestClient) -> None:
    api.cookies.clear()
    response = api.post(f"{API}/auth/refresh")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "refresh_token_missing"


def test_refresh_rotates_the_token(api: TestClient) -> None:
    first = register(api).cookies["refresh_token"]

    response = api.post(f"{API}/auth/refresh")  # the cookie jar sends the first token
    assert response.status_code == 200
    second = response.cookies["refresh_token"]
    assert second != first
    assert response.json()["access_token"]

    # The old token, replayed straight away (two tabs racing), is refused but harmless:
    replay = refresh_with(api, first)
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "refresh_token_invalid"
    assert refresh_with(api, second).status_code == 200  # the family is still alive


def test_replaying_an_old_token_revokes_the_whole_family(
    api: TestClient, db_engine: Engine
) -> None:
    first = register(api).cookies["refresh_token"]
    second = api.post(f"{API}/auth/refresh").cookies["refresh_token"]

    # Pretend the rotation happened a while ago, outside the grace window.
    _sql(
        db_engine,
        "UPDATE refresh_tokens SET revoked_at = DATEADD(minute, -5, SYSDATETIMEOFFSET()) "
        "WHERE token_hash = :h",
        h=hash_refresh_token(first),
    )

    assert refresh_with(api, first).status_code == 401  # theft detected
    assert refresh_with(api, second).status_code == 401  # the newer token is dead too
    reasons = _scalar(
        db_engine,
        "SELECT COUNT(*) FROM refresh_tokens WHERE token_hash = :h AND revoked_reason = 'reuse'",
        h=hash_refresh_token(second),
    )
    assert reasons == 1


def test_expired_refresh_token_is_refused(api: TestClient, db_engine: Engine) -> None:
    token = register(api).cookies["refresh_token"]
    _sql(
        db_engine,
        "UPDATE refresh_tokens SET expires_at = DATEADD(day, -1, SYSDATETIMEOFFSET()) "
        "WHERE token_hash = :h",
        h=hash_refresh_token(token),
    )
    assert refresh_with(api, token).status_code == 401


def test_refresh_fails_once_the_account_is_disabled(api: TestClient, db_engine: Engine) -> None:
    email = new_email()
    token = register(api, email=email).cookies["refresh_token"]
    _sql(db_engine, "UPDATE users SET is_active = 0 WHERE email = :e", e=email)
    assert refresh_with(api, token).status_code == 401


# ---------------- logout ----------------


def test_logout_revokes_the_session_and_clears_the_cookie(api: TestClient) -> None:
    token = register(api).cookies["refresh_token"]

    response = api.post(f"{API}/auth/logout")
    assert response.status_code == 204
    assert "refresh_token=" in response.headers["set-cookie"]

    assert refresh_with(api, token).status_code == 401


def test_logout_without_a_cookie_is_harmless(api: TestClient) -> None:
    api.cookies.clear()
    assert api.post(f"{API}/auth/logout").status_code == 204


# ---------------- role guards ----------------


@pytest.fixture
def guarded(db_engine: Engine):  # type: ignore[no-untyped-def]
    """An app with throwaway routes protected by the role guard."""
    purge_test_users(db_engine)
    app = create_app()

    @app.get("/_t/admin-only")
    def admin_only(
        user: Annotated[User, Depends(require_roles(UserRole.admin))],
    ) -> dict[str, str]:
        return {"id": str(user.id)}

    @app.get("/_t/sellers-and-admins")
    def sellers_and_admins(
        user: Annotated[User, Depends(require_roles(UserRole.seller, UserRole.admin))],
    ) -> dict[str, str]:
        return {"role": user.role}

    with TestClient(app) as test_client:
        yield test_client
    purge_test_users(db_engine)


def test_role_guard_blocks_the_wrong_roles(guarded: TestClient) -> None:
    buyer = register(guarded).json()["access_token"]
    seller = register(guarded, role="seller", phone="0771234567").json()["access_token"]

    assert guarded.get("/_t/admin-only").status_code == 401
    assert guarded.get("/_t/admin-only", headers=_auth(buyer)).status_code == 403
    assert guarded.get("/_t/admin-only", headers=_auth(seller)).status_code == 403
    assert guarded.get("/_t/sellers-and-admins", headers=_auth(buyer)).status_code == 403
    assert guarded.get("/_t/sellers-and-admins", headers=_auth(seller)).status_code == 200


def test_role_changes_apply_to_existing_tokens(guarded: TestClient, db_engine: Engine) -> None:
    email = new_email()
    token = register(guarded, email=email).json()["access_token"]
    assert guarded.get("/_t/admin-only", headers=_auth(token)).status_code == 403

    _sql(db_engine, "UPDATE users SET role = 'admin' WHERE email = :e", e=email)
    assert guarded.get("/_t/admin-only", headers=_auth(token)).status_code == 200


def test_test_emails_use_the_cleanup_domain() -> None:
    assert new_email().endswith(f"@{TEST_DOMAIN}")
