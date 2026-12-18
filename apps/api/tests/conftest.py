import os

# Set before the app is imported. Tests always use the separate *_test database.
os.environ["APP_ENV"] = "test"
os.environ["DB_NAME"] = "lankaestates_test"
os.environ.setdefault("DB_PASSWORD", "LankaLocal_Pass123")
os.environ.setdefault("JWT_SECRET", "test-secret-not-for-production")

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as test_client:
        yield test_client
