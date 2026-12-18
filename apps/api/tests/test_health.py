import pytest
from fastapi.testclient import TestClient


def test_health_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_response_carries_generated_request_id(client: TestClient) -> None:
    response = client.get("/health")
    assert len(response.headers["X-Request-ID"]) >= 8


def test_valid_incoming_request_id_is_echoed(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "abc-12345-xyz"})
    assert response.headers["X-Request-ID"] == "abc-12345-xyz"


def test_invalid_incoming_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "bad id with spaces!"})
    assert response.headers["X-Request-ID"] != "bad id with spaces!"


async def _redis_ok() -> None:
    return None


def _db_ok() -> None:
    return None


def _db_down() -> None:
    raise ConnectionError("database unreachable: host=secret-internal-name")


def test_ready_when_dependencies_are_up(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.api.health.check_database", _db_ok)
    monkeypatch.setattr("app.api.health.check_redis", _redis_ok)
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"database": "ok", "redis": "ok"}}


def test_ready_returns_503_when_database_is_down(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.api.health.check_database", _db_down)
    monkeypatch.setattr("app.api.health.check_redis", _redis_ok)
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["checks"] == {"database": "unavailable", "redis": "ok"}
    assert "secret-internal-name" not in response.text  # no internal details leaked


@pytest.mark.integration
def test_ready_against_real_services(client: TestClient) -> None:
    response = client.get("/ready")
    assert response.status_code == 200, response.text
