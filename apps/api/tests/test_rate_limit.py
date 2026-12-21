from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.redis import get_redis
from tests.auth_helpers import API, new_email, register

pytestmark = pytest.mark.integration


def _flush_rate_limits() -> None:
    redis = get_redis()
    for key in redis.scan_iter("rl:*"):
        redis.delete(key)


@pytest.fixture
def limits_on(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(get_settings(), "rate_limit_enabled", True)
    _flush_rate_limits()
    yield
    _flush_rate_limits()


def test_login_is_limited_per_email(api: TestClient, limits_on: None) -> None:
    email = new_email()
    register(api, email=email)

    for _ in range(8):
        wrong = api.post(f"{API}/auth/login", json={"email": email, "password": "wrong-password-1"})
        assert wrong.status_code == 401

    blocked = api.post(f"{API}/auth/login", json={"email": email, "password": "wrong-password-1"})
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limited"
    assert int(blocked.headers["retry-after"]) > 0

    # Even the correct password is held back while the limit is active.
    assert (
        api.post(
            f"{API}/auth/login", json={"email": email, "password": "correct-horse-battery"}
        ).status_code
        == 429
    )

    # Another account is not affected.
    other = api.post(
        f"{API}/auth/login", json={"email": new_email(), "password": "wrong-password-1"}
    )
    assert other.status_code == 401


def test_registration_is_limited_per_ip(api: TestClient, limits_on: None) -> None:
    for _ in range(10):
        assert register(api).status_code == 201
    blocked = register(api)
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limited"


def test_limits_can_be_switched_off(api: TestClient) -> None:
    # RATE_LIMIT_ENABLED=false in the test environment: nothing is counted.
    for _ in range(12):
        assert register(api).status_code == 201
