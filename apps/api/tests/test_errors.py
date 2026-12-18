from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.errors import AppError, ErrorDetail
from app.main import create_app


def _client() -> TestClient:
    app = create_app()

    @app.get("/_t/items/{item_id}")
    def get_item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    @app.get("/_t/app-error")
    def raise_app_error() -> None:
        raise AppError(
            "listing_locked",
            "This listing cannot be edited right now.",
            status_code=409,
            details=[ErrorDetail(field="status", message="Listing is pending review")],
        )

    @app.get("/_t/forbidden")
    def raise_forbidden() -> None:
        raise HTTPException(status_code=403, detail="Not allowed")

    @app.get("/_t/crash")
    def crash() -> None:
        raise RuntimeError("secret internal detail")

    return TestClient(app)


def test_unknown_path_uses_standard_format() -> None:
    response = _client().get("/nope")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "not_found"
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_validation_error_has_field_details() -> None:
    response = _client().get("/_t/items/not-a-number")
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == "item_id"


def test_app_error_is_returned_as_declared() -> None:
    response = _client().get("/_t/app-error")
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "listing_locked"
    assert error["details"] == [{"field": "status", "message": "Listing is pending review"}]


def test_http_exception_is_mapped_to_a_code() -> None:
    response = _client().get("/_t/forbidden")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_unhandled_error_returns_500_without_leaking_details() -> None:
    response = _client().get("/_t/crash")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret internal detail" not in response.text
    assert "X-Request-ID" in response.headers


def test_openapi_contract_is_published() -> None:
    response = _client().get("/api/v1/openapi.json")
    assert response.status_code == 200
    assert response.json()["info"]["title"] == "lankaestates API"
