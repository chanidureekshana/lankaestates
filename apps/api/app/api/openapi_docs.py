"""Everything that shapes the published API contract (OpenAPI): examples, shared response
documentation, tag descriptions, and one fix to FastAPI's default 422 schema.

The mock server (Prism) answers with the examples defined here, so keep them realistic.
"""

from typing import Any

from fastapi import FastAPI

from app.core.errors import ErrorResponse

JSON = "application/json"
_REQUEST_ID = "9f1c2d3e4a5b6c7d8e9f0a1b2c3d4e5f"

API_DESCRIPTION = """\
Backend API for lankaestates.com.

* Base path `/api/v1`. JSON. Ids are UUIDs.
* Sizes are in perches. Prices are asking prices in LKR.
* Errors always look like `{"error": {"code", "message", "details", "request_id"}}`.
  Show `details` next to the matching form field. Translate by `code`, not by `message`.
* Signing in returns a short-lived access token (send `Authorization: Bearer ...`) and sets
  an httpOnly refresh cookie. Call `/auth/refresh` when an error has the code `token_expired`.
* Rate-limited endpoints answer 429 with a `Retry-After` header (in seconds).
"""

TAGS: list[dict[str, str]] = [
    {"name": "auth", "description": "Sign up, sign in, session refresh and the current user."},
    {"name": "locations", "description": "The province, district, town and area hierarchy."},
    {
        "name": "health",
        "description": "Liveness and readiness probes (used by OPS, not by the web app).",
    },
]

SET_COOKIE: dict[str, Any] = {
    "Set-Cookie": {
        "description": (
            "`refresh_token`: httpOnly, SameSite=Strict, Path=/api/v1/auth. "
            "Not readable by JavaScript. Send requests with credentials included."
        ),
        "schema": {"type": "string"},
    }
}

RETRY_AFTER: dict[str, Any] = {
    "Retry-After": {
        "description": "Seconds to wait before trying again.",
        "schema": {"type": "integer"},
    }
}

# ---------------- examples (served by the mock) ----------------

_UVA_ID = "0a1b2c3d-0000-4000-8000-000000000001"
_BADULLA_ID = "0a1b2c3d-0000-4000-8000-000000000002"
_ELLA_ID = "0a1b2c3d-0000-4000-8000-000000000003"

_UVA = {"id": _UVA_ID, "level": "province", "name_en": "Uva", "name_si": None, "name_ta": None}
_BADULLA = {
    "id": _BADULLA_ID,
    "level": "district",
    "name_en": "Badulla",
    "name_si": None,
    "name_ta": None,
}

USER_EXAMPLE: dict[str, Any] = {
    "id": "3f2b8f0e-6a52-4d3b-9d51-0c1f6f5a7a10",
    "email": "nimal@example.com",
    "full_name": "Nimal Perera",
    "role": "seller",
    "preferred_language": "en",
    "phone": "0771234567",
    "seller_profile": {
        "id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
        "display_name": "Hill Lands",
        "seller_type": "owner",
        "contact_phone": "0771234567",
        "whatsapp_number": None,
    },
}

AUTH_EXAMPLE: dict[str, Any] = {
    "access_token": "eyJhbGciOiJIUzI1NiJ9.mock-payload.mock-signature",
    "token_type": "bearer",
    "expires_in": 900,
    "user": USER_EXAMPLE,
}

LOCATIONS_EXAMPLE: dict[str, Any] = {
    "items": [
        {
            **_UVA,
            "slug": "uva",
            "parent_id": None,
            "latitude": None,
            "longitude": None,
            "is_pilot": False,
            "ancestors": [],
        },
        {
            **_BADULLA,
            "slug": "badulla",
            "parent_id": _UVA_ID,
            "latitude": 6.9934,
            "longitude": 81.055,
            "is_pilot": False,
            "ancestors": [_UVA],
        },
        {
            "id": _ELLA_ID,
            "level": "town",
            "name_en": "Ella",
            "name_si": None,
            "name_ta": None,
            "slug": "ella",
            "parent_id": _BADULLA_ID,
            "latitude": 6.8667,
            "longitude": 81.0466,
            "is_pilot": True,
            "ancestors": [_UVA, _BADULLA],
        },
    ],
    "truncated": False,
}

VALIDATION_EXAMPLE_DETAILS = [{"field": "email", "message": "value is not a valid email address"}]


# ---------------- response documentation helpers ----------------


def _error_body(
    code: str, message: str, details: list[dict[str, str]] | None = None
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
            "request_id": _REQUEST_ID,
        }
    }


def success(
    example: Any, description: str | None = None, headers: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Adds an example (and optionally headers) to a route's normal response."""
    doc: dict[str, Any] = {"content": {JSON: {"example": example}}}
    if description:
        doc["description"] = description
    if headers:
        doc["headers"] = headers
    return doc


def error(
    description: str,
    code: str,
    message: str,
    details: list[dict[str, str]] | None = None,
    headers: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Documents an error response in the standard error format, with an example."""
    doc: dict[str, Any] = {
        "model": ErrorResponse,
        "description": description,
        "content": {JSON: {"example": _error_body(code, message, details)}},
    }
    if headers:
        doc["headers"] = headers
    return doc


def rate_limited() -> dict[str, Any]:
    return error(
        "Too many requests",
        "rate_limited",
        "Too many attempts. Please wait a little and try again.",
        headers=RETRY_AFTER,
    )


# ---------------- fix-up of FastAPI's generated schema ----------------


def install_openapi_fixes(app: FastAPI) -> None:
    """FastAPI documents 422 with its own HTTPValidationError, but our API returns the
    standard ErrorResponse. This rewrites the contract so it tells the truth."""
    original = app.openapi

    def custom_openapi() -> dict[str, Any]:
        schema = original()
        for path_item in schema.get("paths", {}).values():
            for operation in path_item.values():
                if not isinstance(operation, dict):
                    continue
                response = operation.get("responses", {}).get("422")
                if response is not None:
                    response["description"] = "Validation error: see `details` for each field"
                    response["content"] = {
                        JSON: {
                            "schema": {"$ref": "#/components/schemas/ErrorResponse"},
                            "example": _error_body(
                                "validation_error",
                                "Some fields are invalid. Please check them and try again.",
                                VALIDATION_EXAMPLE_DETAILS,
                            ),
                        }
                    }
        schemas = schema.get("components", {}).get("schemas", {})
        for name in ("HTTPValidationError", "ValidationError"):
            schemas.pop(name, None)
        return schema

    app.openapi = custom_openapi  # type: ignore[method-assign]
