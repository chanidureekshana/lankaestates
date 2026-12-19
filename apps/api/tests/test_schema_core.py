from decimal import Decimal

import pytest
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import Location, LocationLevel, SellerProfile, User, UserRole

pytestmark = pytest.mark.integration


def _user(email: str = "buyer@example.com", role: UserRole = UserRole.buyer) -> User:
    return User(email=email, password_hash="x", full_name="Test User", role=role)


def _location(slug: str, level: LocationLevel, parent: Location | None = None) -> Location:
    return Location(
        level=level,
        name_en=slug.title(),
        slug=slug,
        parent_id=parent.id if parent else None,
    )


@pytest.mark.filterwarnings("ignore:Did not recognize type")
def test_every_model_table_exists_with_the_same_columns(db_engine: Engine) -> None:
    inspector = inspect(db_engine)
    existing_tables = set(inspector.get_table_names())
    for table in Base.metadata.sorted_tables:
        assert table.name in existing_tables, f"missing table {table.name}"
        db_columns = {column["name"] for column in inspector.get_columns(table.name)}
        assert db_columns == {column.name for column in table.columns}, table.name


# ---------------- users ----------------


def test_user_gets_defaults_and_a_uuid(db_session: Session) -> None:
    user = _user()
    db_session.add(user)
    db_session.flush()
    db_session.refresh(user)
    assert user.id is not None
    assert user.role == "buyer"
    assert user.is_active is True
    assert user.preferred_language == "en"
    assert user.created_at is not None


def test_email_is_unique_ignoring_case(db_session: Session) -> None:
    db_session.add_all([_user("Buyer@Example.com"), _user("buyer@example.com")])
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_unknown_role_is_rejected(db_session: Session) -> None:
    db_session.add(User(email="x@example.com", password_hash="x", full_name="X", role="superuser"))
    with pytest.raises(IntegrityError):
        db_session.flush()


# ---------------- seller profiles ----------------


def test_user_can_have_only_one_seller_profile(db_session: Session) -> None:
    user = _user("seller@example.com", UserRole.seller)
    db_session.add(user)
    db_session.flush()
    db_session.add_all(
        [
            SellerProfile(user_id=user.id, display_name="A", contact_phone="0711234567"),
            SellerProfile(user_id=user.id, display_name="B", contact_phone="0717654321"),
        ]
    )
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_seller_profile_requires_a_contact_phone(db_session: Session) -> None:
    user = _user("seller2@example.com", UserRole.seller)
    db_session.add(user)
    db_session.flush()
    db_session.add(SellerProfile(user_id=user.id, display_name="A"))
    with pytest.raises(IntegrityError):
        db_session.flush()


# ---------------- locations ----------------


def test_sibling_locations_cannot_share_a_slug(db_session: Session) -> None:
    province = _location("uva", LocationLevel.province)
    db_session.add(province)
    db_session.flush()
    db_session.add_all(
        [
            _location("badulla", LocationLevel.district, province),
            _location("badulla", LocationLevel.district, province),
        ]
    )
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_same_slug_is_allowed_under_different_parents(db_session: Session) -> None:
    province = _location("uva", LocationLevel.province)
    other = _location("central", LocationLevel.province)
    db_session.add_all([province, other])
    db_session.flush()
    db_session.add_all(
        [
            _location("central-town", LocationLevel.district, province),
            _location("central-town", LocationLevel.district, other),
        ]
    )
    db_session.flush()


def test_unknown_location_level_is_rejected(db_session: Session) -> None:
    db_session.add(Location(level="galaxy", name_en="Nowhere", slug="nowhere"))
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_latitude_and_longitude_must_come_together(db_session: Session) -> None:
    db_session.add(
        Location(level=LocationLevel.town, name_en="Ella", slug="ella", latitude=Decimal("6.8667"))
    )
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_center_is_derived_from_latitude_and_longitude(db_session: Session) -> None:
    town = Location(
        level=LocationLevel.town,
        name_en="Ella",
        slug="ella",
        latitude=Decimal("6.866700"),
        longitude=Decimal("81.046600"),
    )
    db_session.add(town)
    db_session.flush()

    distance = db_session.execute(
        text(
            "SELECT center.STDistance(geography::Point(6.8667, 81.0466, 4326)) "
            "FROM locations WHERE id = :id"
        ),
        {"id": town.id},
    ).scalar_one()
    assert distance == pytest.approx(0, abs=1)  # metres

    db_session.expire(town)
    assert town.center is not None
    assert town.center.startswith("POINT (")


def test_location_without_coordinates_has_no_center(db_session: Session) -> None:
    province = _location("uva", LocationLevel.province)
    db_session.add(province)
    db_session.flush()
    db_session.expire(province)
    assert province.center is None
