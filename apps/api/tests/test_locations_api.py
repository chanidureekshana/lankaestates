import uuid
from collections.abc import Iterator
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Location
from app.db.seeds.locations import seed_locations
from app.db.session import get_session
from app.main import create_app
from tests.auth_helpers import API

pytestmark = pytest.mark.integration


@pytest.fixture
def loc_client(db_session: Session) -> Iterator[TestClient]:
    """An API client that reads through the test's own session, so seeded data does not
    need to be committed (and is rolled back afterwards)."""
    app = create_app()
    app.dependency_overrides[get_session] = lambda: db_session
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def seeded(db_session: Session) -> None:
    seed_locations(db_session)


def _get(client: TestClient, **params: Any) -> Response:
    return cast(Response, client.get(f"{API}/locations", params=params))


def _names(response: Response) -> list[str]:
    return [item["name_en"] for item in response.json()["items"]]


def test_empty_database_returns_an_empty_list(loc_client: TestClient) -> None:
    response = _get(loc_client)
    assert response.status_code == 200
    assert response.json() == {"items": [], "truncated": False}


def test_default_lists_provinces_then_districts_then_towns(
    loc_client: TestClient, seeded: None
) -> None:
    response = _get(loc_client)
    assert response.status_code == 200
    items = response.json()["items"]
    assert [(i["level"], i["name_en"]) for i in items] == [
        ("province", "Uva"),
        ("district", "Badulla"),
        ("district", "Monaragala"),
        ("town", "Badulla"),
        ("town", "Bandarawela"),
        ("town", "Ella"),
        ("town", "Haputale"),
    ]
    assert response.json()["truncated"] is False
    assert response.headers["cache-control"] == "public, max-age=300"


def test_every_item_carries_its_breadcrumb(loc_client: TestClient, seeded: None) -> None:
    items = _get(loc_client).json()["items"]
    ella = next(i for i in items if i["name_en"] == "Ella")
    uva = next(i for i in items if i["name_en"] == "Uva")

    assert [a["name_en"] for a in ella["ancestors"]] == ["Uva", "Badulla"]
    assert [a["level"] for a in ella["ancestors"]] == ["province", "district"]
    assert uva["ancestors"] == []
    assert ella["latitude"] == pytest.approx(6.8667)
    assert ella["is_pilot"] is True


def test_filter_by_level_and_pilot(loc_client: TestClient, seeded: None) -> None:
    towns = _get(loc_client, level="town")
    assert _names(towns) == ["Badulla", "Bandarawela", "Ella", "Haputale"]
    assert _names(_get(loc_client, pilot_only=True)) == _names(towns)
    assert _names(_get(loc_client, level="district")) == ["Badulla", "Monaragala"]


def test_children_of_a_location(loc_client: TestClient, seeded: None) -> None:
    districts = _get(loc_client, level="district").json()["items"]
    badulla = next(d for d in districts if d["name_en"] == "Badulla")

    children = _get(loc_client, parent_id=badulla["id"]).json()["items"]
    assert [c["name_en"] for c in children] == ["Badulla", "Bandarawela", "Ella", "Haputale"]
    assert all(c["parent_id"] == badulla["id"] for c in children)

    assert _get(loc_client, parent_id=str(uuid.uuid4())).json()["items"] == []


# ---------------- autocomplete ----------------


def test_autocomplete_ignores_case_and_returns_the_breadcrumb(
    loc_client: TestClient, seeded: None
) -> None:
    for text in ("ell", "ELLA"):
        response = _get(loc_client, q=text)
        assert _names(response) == ["Ella"]

    ella = _get(loc_client, q="ella").json()["items"][0]
    assert [a["name_en"] for a in ella["ancestors"]] == ["Uva", "Badulla"]


def test_names_that_start_with_the_text_come_first(loc_client: TestClient, seeded: None) -> None:
    # "el" starts "Ella" but is only inside "Bandarawela"
    assert _names(_get(loc_client, q="el")) == ["Ella", "Bandarawela"]
    assert _names(_get(loc_client, q="ba")) == ["Badulla", "Badulla", "Bandarawela"]


def test_autocomplete_matches_sinhala_names_too(
    loc_client: TestClient, db_session: Session, seeded: None
) -> None:
    ella = db_session.execute(select(Location).where(Location.slug == "ella")).scalar_one()
    ella.name_si = "TEST-SI"
    db_session.flush()

    assert _names(_get(loc_client, q="TEST-S")) == ["Ella"]


@pytest.mark.parametrize("text", ["%%", "__", "[a", "//"])
def test_wildcard_characters_are_matched_literally(
    loc_client: TestClient, seeded: None, text: str
) -> None:
    assert _get(loc_client, q=text).json()["items"] == []


def test_one_character_is_not_enough(loc_client: TestClient) -> None:
    for text in ("a", " a ", "   "):
        response = _get(loc_client, q=text)
        assert response.status_code == 422
        assert response.json()["error"]["details"][0]["field"] == "q"


# ---------------- limits and validation ----------------


def test_limit_truncates_and_says_so(loc_client: TestClient, seeded: None) -> None:
    short = _get(loc_client, limit=2).json()
    assert len(short["items"]) == 2
    assert short["truncated"] is True

    exact = _get(loc_client, limit=7).json()
    assert len(exact["items"]) == 7
    assert exact["truncated"] is False


@pytest.mark.parametrize(
    ("param", "value"),
    [("limit", 0), ("limit", 501), ("level", "galaxy"), ("parent_id", "not-a-uuid")],
)
def test_bad_parameters_use_the_standard_error_format(
    loc_client: TestClient, param: str, value: object
) -> None:
    response = _get(loc_client, **{param: value})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == param
