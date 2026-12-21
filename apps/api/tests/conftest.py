import os

# Set before the app is imported. Tests always use the separate *_test database.
os.environ["APP_ENV"] = "test"
os.environ["DB_NAME"] = "lankaestates_test"
os.environ["RATE_LIMIT_ENABLED"] = "false"  # the rate-limit tests switch it on themselves
os.environ["JWT_SECRET"] = "test-secret-not-for-production-use-0123456789"

from collections.abc import Iterator  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import Engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.engine import get_engine  # noqa: E402
from app.main import create_app  # noqa: E402
from tests.auth_helpers import purge_test_users  # noqa: E402

API_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "migrations"))
    return config


@pytest.fixture(scope="session")
def db_engine(alembic_config: Config) -> Engine:
    """Engine for the test database, migrated to the latest revision.

    Refuses to run against anything that is not a *_test database, because the migration
    tests downgrade the schema.
    """
    db_name = get_settings().db_name
    assert db_name.endswith("_test"), f"Refusing to run DB tests against '{db_name}'"
    command.upgrade(alembic_config, "head")
    return get_engine()


@pytest.fixture
def db_session(db_engine: Engine) -> Iterator[Session]:
    """A session whose work is always rolled back, so tests leave no data behind."""
    with Session(db_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def api(client: TestClient, db_engine: Engine) -> Iterator[TestClient]:
    """API client for tests that really commit (registration, login). Cleans up its users."""
    purge_test_users(db_engine)
    yield client
    purge_test_users(db_engine)
