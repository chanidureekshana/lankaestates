from dataclasses import replace
from decimal import Decimal

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import Location, LocationLevel
from app.db.seeds.location_data import LOCATION_SEED, LocationSeed
from app.db.seeds.locations import iter_seed, seed_locations, validate_seed

EXPECTED_ROWS = 7
PILOT_TOWNS = {"Badulla", "Bandarawela", "Ella", "Haputale"}


# ---------------- the seed data itself (no database needed) ----------------


def test_shipped_seed_data_is_valid() -> None:
    validate_seed(LOCATION_SEED)


def test_seed_has_the_expected_shape() -> None:
    nodes = list(iter_seed(LOCATION_SEED))
    assert len(nodes) == EXPECTED_ROWS
    towns = {n.name_en for n in nodes if n.level == LocationLevel.town and n.is_pilot}
    assert towns == PILOT_TOWNS
    districts = {n.name_en for n in nodes if n.level == LocationLevel.district}
    assert districts == {"Badulla", "Monaragala"}


def test_a_town_cannot_sit_directly_under_a_province() -> None:
    town = LocationSeed(level=LocationLevel.town, name_en="Ella", slug="ella")
    province = LocationSeed(
        level=LocationLevel.province, name_en="Uva", slug="uva", children=(town,)
    )
    with pytest.raises(ValueError, match="must be a district"):
        validate_seed((province,))


def test_duplicate_sibling_slugs_are_rejected() -> None:
    district = LocationSeed(level=LocationLevel.district, name_en="A", slug="a")
    province = LocationSeed(
        level=LocationLevel.province,
        name_en="Uva",
        slug="uva",
        children=(district, replace(district, name_en="B")),
    )
    with pytest.raises(ValueError, match="Duplicate slug"):
        validate_seed((province,))


def test_coordinates_must_come_in_pairs() -> None:
    province = LocationSeed(
        level=LocationLevel.province, name_en="Uva", slug="uva", latitude=Decimal("6.9")
    )
    with pytest.raises(ValueError, match="both latitude and longitude"):
        validate_seed((province,))


def test_coordinates_outside_sri_lanka_are_rejected() -> None:
    province = LocationSeed(
        level=LocationLevel.province,
        name_en="Uva",
        slug="uva",
        latitude=Decimal("81.0"),  # swapped with longitude
        longitude=Decimal("6.9"),
    )
    with pytest.raises(ValueError, match="outside Sri Lanka"):
        validate_seed((province,))


# ---------------- against the database ----------------


@pytest.mark.integration
def test_seed_creates_the_hierarchy(db_session: Session) -> None:
    result = seed_locations(db_session)
    assert result.total == EXPECTED_ROWS

    pilot_towns = set(
        db_session.execute(
            select(Location.name_en).where(
                Location.level == LocationLevel.town,
                Location.is_pilot == True,  # noqa: E712
            )
        ).scalars()
    )
    assert pilot_towns == PILOT_TOWNS


@pytest.mark.integration
def test_seed_is_repeatable(db_session: Session) -> None:
    seed_locations(db_session)
    rows_after_first = db_session.scalar(select(func.count()).select_from(Location))

    second = seed_locations(db_session)
    rows_after_second = db_session.scalar(select(func.count()).select_from(Location))

    assert second.created == 0
    assert second.updated == 0
    assert second.unchanged == EXPECTED_ROWS
    assert rows_after_second == rows_after_first


@pytest.mark.integration
def test_every_town_has_a_district_parent_and_a_map_point(db_session: Session) -> None:
    seed_locations(db_session)
    rows = db_session.execute(
        text(
            "SELECT t.name_en, d.level, t.center.STAsText() "
            "FROM locations t JOIN locations d ON t.parent_id = d.id "
            "WHERE t.level = 'town' AND t.is_pilot = 1"
        )
    ).all()
    assert len(rows) == len(PILOT_TOWNS)
    for _name, parent_level, point in rows:
        assert parent_level == "district"
        assert point.startswith("POINT (")


@pytest.mark.integration
def test_the_tree_is_queryable(db_session: Session) -> None:
    seed_locations(db_session)
    paths = (
        db_session.execute(
            text(
                """
            WITH tree AS (
                SELECT id, CAST(name_en AS NVARCHAR(1000)) AS path
                FROM locations
                WHERE parent_id IS NULL AND slug = 'uva'
                UNION ALL
                SELECT l.id, CAST(t.path + N' > ' + l.name_en AS NVARCHAR(1000))
                FROM locations l JOIN tree t ON l.parent_id = t.id
            )
            SELECT path FROM tree ORDER BY path
            """
            )
        )
        .scalars()
        .all()
    )

    assert "Uva > Badulla" in paths
    assert "Uva > Monaragala" in paths
    assert "Uva > Badulla > Ella" in paths
    assert "Uva > Badulla > Haputale" in paths
    assert len(paths) == EXPECTED_ROWS


@pytest.mark.integration
def test_reseeding_repairs_drift_and_refreshes_the_map_point(db_session: Session) -> None:
    seed_locations(db_session)
    ella = db_session.execute(select(Location).where(Location.slug == "ella")).scalar_one()
    ella.latitude = Decimal("7.500000")
    ella.is_pilot = False
    db_session.flush()

    result = seed_locations(db_session)
    assert result.updated == 1
    assert result.unchanged == EXPECTED_ROWS - 1

    assert ella.is_pilot is True
    near_true_position = db_session.execute(
        text(
            "SELECT COUNT(*) FROM locations WHERE id = :id "
            "AND center.STDistance(geography::Point(6.8667, 81.0466, 4326)) < 5"
        ),
        {"id": ella.id},
    ).scalar_one()
    assert near_true_position == 1


@pytest.mark.integration
def test_reseeding_keeps_translations_added_by_hand(db_session: Session) -> None:
    seed_locations(db_session)
    ella = db_session.execute(select(Location).where(Location.slug == "ella")).scalar_one()
    ella.name_si = "TEST-SI"
    db_session.flush()

    seed_locations(db_session)
    assert ella.name_si == "TEST-SI"
