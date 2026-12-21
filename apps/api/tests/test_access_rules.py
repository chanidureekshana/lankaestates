"""Checks the access table in pack section 2.3 at the API level."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.api.deps import AdminUser, SellerProfileDep
from app.cli.create_admin import create_admin
from app.core.security import create_access_token
from app.db.models import User
from app.main import create_app
from tests.auth_helpers import API, new_email, purge_test_users, register

pytestmark = pytest.mark.integration

ADMIN_PASSWORD = "an-admin-password-1"


@pytest.fixture
def guarded(db_engine: Engine) -> Iterator[TestClient]:
    """An app with throwaway routes that use the shared guards."""
    purge_test_users(db_engine)
    app = create_app()

    @app.get("/_t/admin")
    def admin_route(user: AdminUser) -> dict[str, str]:
        return {"user_id": str(user.id)}

    @app.get("/_t/seller")
    def seller_route(profile: SellerProfileDep) -> dict[str, str]:
        return {"profile_id": str(profile.id), "user_id": str(profile.user_id)}

    with TestClient(app) as test_client:
        yield test_client
    purge_test_users(db_engine)


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _admin_token(client: TestClient, engine: Engine) -> str:
    email = new_email()
    with Session(engine) as session:
        create_admin(session, email, "Ada Admin", ADMIN_PASSWORD)
        session.commit()
    response = client.post(f"{API}/auth/login", json={"email": email, "password": ADMIN_PASSWORD})
    return str(response.json()["access_token"])


def test_anonymous_visitors_are_turned_away(guarded: TestClient) -> None:
    assert guarded.get("/_t/admin").status_code == 401
    assert guarded.get("/_t/seller").status_code == 401


def test_buyers_reach_neither_area(guarded: TestClient) -> None:
    token = register(guarded).json()["access_token"]
    assert guarded.get("/_t/admin", headers=_bearer(token)).status_code == 403
    assert guarded.get("/_t/seller", headers=_bearer(token)).status_code == 403


def test_sellers_reach_only_the_seller_area(guarded: TestClient) -> None:
    body = register(guarded, role="seller", phone="0771234567").json()
    token = body["access_token"]

    assert guarded.get("/_t/admin", headers=_bearer(token)).status_code == 403
    response = guarded.get("/_t/seller", headers=_bearer(token))
    assert response.status_code == 200
    assert response.json()["profile_id"] == body["user"]["seller_profile"]["id"]


def test_admins_reach_only_the_admin_area(guarded: TestClient, db_engine: Engine) -> None:
    token = _admin_token(guarded, db_engine)
    assert guarded.get("/_t/admin", headers=_bearer(token)).status_code == 200
    assert guarded.get("/_t/seller", headers=_bearer(token)).status_code == 403


def test_each_seller_gets_their_own_profile_from_their_token(guarded: TestClient) -> None:
    first = register(guarded, role="seller", phone="0771111111").json()
    second = register(guarded, role="seller", phone="0772222222").json()

    got_first = guarded.get("/_t/seller", headers=_bearer(first["access_token"])).json()
    got_second = guarded.get("/_t/seller", headers=_bearer(second["access_token"])).json()

    assert got_first["profile_id"] == first["user"]["seller_profile"]["id"]
    assert got_second["profile_id"] == second["user"]["seller_profile"]["id"]
    assert got_first["profile_id"] != got_second["profile_id"]


def test_a_seller_without_a_profile_is_refused_clearly(
    guarded: TestClient, db_engine: Engine
) -> None:
    with Session(db_engine) as session:
        user = User(email=new_email(), password_hash="x", full_name="No Profile", role="seller")
        session.add(user)
        session.commit()
        token, _ = create_access_token(user.id)

    response = guarded.get("/_t/seller", headers=_bearer(token))
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "seller_profile_missing"
