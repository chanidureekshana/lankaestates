import uuid
from typing import Any, cast

from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import Engine, text

API = "/api/v1"
PASSWORD = "correct-horse-battery"
TEST_DOMAIN = "authtest.example.com"


def new_email() -> str:
    return f"{uuid.uuid4().hex[:10]}@{TEST_DOMAIN}"


def register(client: TestClient, **overrides: Any) -> Response:
    body: dict[str, Any] = {
        "email": new_email(),
        "password": PASSWORD,
        "full_name": "Test Person",
    }
    body.update(overrides)
    return cast(Response, client.post(f"{API}/auth/register", json=body))


def refresh_with(client: TestClient, token: str) -> Response:
    """Calls /auth/refresh presenting exactly this cookie value."""
    client.cookies.clear()
    client.cookies.set("refresh_token", token, path="/api/v1/auth")
    return cast(Response, client.post(f"{API}/auth/refresh"))


def purge_test_users(engine: Engine) -> None:
    email_pattern = f"%@{TEST_DOMAIN}"
    with engine.begin() as connection:
        connection.execute(
            text(
                "DELETE FROM refresh_tokens WHERE user_id IN "
                "(SELECT id FROM users WHERE email LIKE :email_pattern)"
            ),
            {"email_pattern": email_pattern},
        )
        connection.execute(
            text(
                "DELETE FROM analytics_events WHERE user_id IN "
                "(SELECT id FROM users WHERE email LIKE :email_pattern)"
            ),
            {"email_pattern": email_pattern},
        )
        connection.execute(
            text(
                "DELETE FROM seller_profiles WHERE user_id IN "
                "(SELECT id FROM users WHERE email LIKE :email_pattern)"
            ),
            {"email_pattern": email_pattern},
        )
        connection.execute(
            text("DELETE FROM users WHERE email LIKE :email_pattern"),
            {"email_pattern": email_pattern},
        )
