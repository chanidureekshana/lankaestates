"""Seed the location hierarchy. Safe to run any number of times.

    docker compose exec api python -m app.db.seeds.locations

Creates missing rows and updates changed ones. Never deletes anything.
"""

import sys
import uuid
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.engine import dispose_engine, get_engine
from app.db.models.location import Location, LocationLevel
from app.db.seeds.location_data import LOCATION_SEED, LocationSeed

# Each level may only contain the next one down.
_CHILD_LEVEL: dict[LocationLevel, LocationLevel] = {
    LocationLevel.province: LocationLevel.district,
    LocationLevel.district: LocationLevel.town,
    LocationLevel.town: LocationLevel.area,
}

# Same bounding box the database enforces on property coordinates.
_LAT_RANGE = (Decimal("5.5"), Decimal("10.0"))
_LNG_RANGE = (Decimal("79.0"), Decimal("82.5"))


@dataclass
class SeedResult:
    created: int = 0
    updated: int = 0
    unchanged: int = 0

    @property
    def total(self) -> int:
        return self.created + self.updated + self.unchanged


def iter_seed(roots: Iterable[LocationSeed]) -> Iterator[LocationSeed]:
    for node in roots:
        yield node
        yield from iter_seed(node.children)


def validate_seed(nodes: Iterable[LocationSeed], parent_level: LocationLevel | None = None) -> None:
    """Raises ValueError if the seed data is malformed. Runs before the database is touched."""
    seen_slugs: set[str] = set()
    for node in nodes:
        expected = (
            LocationLevel.province if parent_level is None else _CHILD_LEVEL.get(parent_level)
        )
        if node.level != expected:
            raise ValueError(
                f"'{node.name_en}' is a {node.level} but must be a {expected} at this position"
            )
        if node.slug in seen_slugs:
            raise ValueError(f"Duplicate slug '{node.slug}' among siblings of '{node.name_en}'")
        seen_slugs.add(node.slug)

        if (node.latitude is None) != (node.longitude is None):
            raise ValueError(f"'{node.name_en}' needs both latitude and longitude, or neither")
        if node.latitude is not None and node.longitude is not None:
            if not _LAT_RANGE[0] <= node.latitude <= _LAT_RANGE[1]:
                raise ValueError(f"'{node.name_en}' latitude {node.latitude} is outside Sri Lanka")
            if not _LNG_RANGE[0] <= node.longitude <= _LNG_RANGE[1]:
                raise ValueError(
                    f"'{node.name_en}' longitude {node.longitude} is outside Sri Lanka"
                )

        validate_seed(node.children, node.level)


def _desired_values(node: LocationSeed) -> dict[str, object]:
    values: dict[str, object] = {
        "level": node.level.value,
        "name_en": node.name_en,
        "latitude": node.latitude,
        "longitude": node.longitude,
        "is_pilot": node.is_pilot,
    }
    # Translations are only written when the seed provides them, so a name added by hand
    # in the database is never wiped by a re-seed.
    if node.name_si is not None:
        values["name_si"] = node.name_si
    if node.name_ta is not None:
        values["name_ta"] = node.name_ta
    return values


def _find(session: Session, slug: str, parent_id: uuid.UUID | None) -> Location | None:
    statement = select(Location).where(Location.slug == slug)
    if parent_id is None:
        statement = statement.where(Location.parent_id.is_(None))
    else:
        statement = statement.where(Location.parent_id == parent_id)
    return session.execute(statement).scalar_one_or_none()


def _upsert(
    session: Session, node: LocationSeed, parent_id: uuid.UUID | None, result: SeedResult
) -> None:
    desired = _desired_values(node)
    row = _find(session, node.slug, parent_id)

    if row is None:
        row = Location(parent_id=parent_id, slug=node.slug, **desired)
        session.add(row)
        session.flush()  # children need this row's id
        result.created += 1
    else:
        changed = [field for field, value in desired.items() if getattr(row, field) != value]
        for field in changed:
            setattr(row, field, desired[field])
        if changed:
            session.flush()
            result.updated += 1
        else:
            result.unchanged += 1

    for child in node.children:
        _upsert(session, child, row.id, result)


def seed_locations(session: Session, roots: tuple[LocationSeed, ...] = LOCATION_SEED) -> SeedResult:
    """Validates, then creates or updates every location in `roots`. Flushes; caller commits."""
    validate_seed(roots)
    result = SeedResult()
    for root in roots:
        _upsert(session, root, None, result)
    return result


def main() -> int:
    try:
        with Session(get_engine()) as session:
            result = seed_locations(session)
            session.commit()
    finally:
        dispose_engine()
    print(  # noqa: T201
        f"Locations seeded: {result.created} created, {result.updated} updated, "
        f"{result.unchanged} unchanged ({result.total} total)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
