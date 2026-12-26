from typing import Any

from app.main import create_app

M0_OPERATIONS = {
    ("get", "/health"): "health",
    ("get", "/ready"): "ready",
    ("post", "/api/v1/auth/register"): "register",
    ("post", "/api/v1/auth/login"): "login",
    ("post", "/api/v1/auth/refresh"): "refresh",
    ("post", "/api/v1/auth/logout"): "logout",
    ("get", "/api/v1/me"): "me",
    ("get", "/api/v1/locations"): "list_locations",
}

HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def _spec() -> dict[str, Any]:
    return create_app().openapi()


def _operations(spec: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    return [
        (method, path, operation)
        for path, item in spec["paths"].items()
        for method, operation in item.items()
        if method in HTTP_METHODS
    ]


def test_all_m0_operations_are_in_the_contract_with_clean_ids() -> None:
    found = {(method, path): op["operationId"] for method, path, op in _operations(_spec())}
    assert M0_OPERATIONS.items() <= found.items()


def test_operation_ids_are_unique() -> None:
    ids = [op["operationId"] for _, _, op in _operations(_spec())]
    assert len(ids) == len(set(ids))


def test_validation_errors_are_documented_in_our_format() -> None:
    spec = _spec()
    assert "HTTPValidationError" not in spec["components"]["schemas"]
    assert "ErrorResponse" in spec["components"]["schemas"]
    for method, path, operation in _operations(spec):
        response = operation["responses"].get("422")
        if response:
            ref = response["content"]["application/json"]["schema"]["$ref"]
            assert ref.endswith("/ErrorResponse"), f"{method} {path}"


def test_secured_operations_document_401() -> None:
    for method, path, operation in _operations(_spec()):
        if operation.get("security"):
            assert "401" in operation["responses"], f"{method} {path}"


def test_every_api_response_with_a_body_has_an_example_for_the_mock() -> None:
    for method, path, operation in _operations(_spec()):
        if not path.startswith("/api/v1"):
            continue
        for status, response in operation["responses"].items():
            content = response.get("content")
            if status.startswith(("2", "4")) and content:
                assert "example" in content["application/json"], f"{method} {path} {status}"
