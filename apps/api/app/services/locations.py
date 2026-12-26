import uuid
from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from sqlalchemy import case, or_, select
from sqlalchemy.orm import Session

from app.db.models import Location, LocationLevel
from app.schemas.location import LocationListResponse, LocationOut, LocationRef

MAX_DEPTH = 4  # province > district > town > area
LIKE_ESCAPE = "/"


def _escape_like(term: str) -> str:
    """Makes %, _ and [ match themselves instead of acting as wildcards."""
    for char in (LIKE_ESCAPE, "%", "_", "["):
        term = term.replace(char, f"{LIKE_ESCAPE}{char}")
    return term


def _float(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


def _ref(location: Location) -> LocationRef:
    return LocationRef(
        id=location.id,
        level=LocationLevel(location.level),
        name_en=location.name_en,
        name_si=location.name_si,
        name_ta=location.name_ta,
    )


def _load_known(session: Session, rows: Sequence[Location]) -> dict[uuid.UUID, Location]:
    """The matched rows plus all of their ancestors, loaded level by level."""
    known = {row.id: row for row in rows}
    missing = {r.parent_id for r in rows if r.parent_id and r.parent_id not in known}
    for _ in range(MAX_DEPTH):
        if not missing:
            break
        fetched = session.scalars(select(Location).where(Location.id.in_(missing))).all()
        for location in fetched:
            known[location.id] = location
        missing = {loc.parent_id for loc in fetched if loc.parent_id and loc.parent_id not in known}
    return known


def _ancestors(location: Location, known: dict[uuid.UUID, Location]) -> list[Location]:
    chain: list[Location] = []
    current = location
    for _ in range(MAX_DEPTH):
        parent = known.get(current.parent_id) if current.parent_id else None
        if parent is None:
            break
        chain.append(parent)
        current = parent
    chain.reverse()
    return chain


def list_locations(
    session: Session,
    *,
    q: str | None,
    level: LocationLevel | None,
    parent_id: uuid.UUID | None,
    pilot_only: bool,
    limit: int,
) -> LocationListResponse:
    level_order = case(
        (Location.level == "province", 0),
        (Location.level == "district", 1),
        (Location.level == "town", 2),
        else_=3,
    )

    statement = select(Location)
    if q:
        escaped = _escape_like(q)
        contains = f"%{escaped}%"
        statement = statement.where(
            or_(
                Location.name_en.like(contains, escape=LIKE_ESCAPE),
                Location.name_si.like(contains, escape=LIKE_ESCAPE),
                Location.name_ta.like(contains, escape=LIKE_ESCAPE),
            )
        )
        starts_with = case((Location.name_en.like(f"{escaped}%", escape=LIKE_ESCAPE), 0), else_=1)
        order: tuple[Any, ...] = (starts_with, level_order, Location.name_en, Location.id)
    else:
        order = (level_order, Location.name_en, Location.id)

    if level is not None:
        statement = statement.where(Location.level == level.value)
    if parent_id is not None:
        statement = statement.where(Location.parent_id == parent_id)
    if pilot_only:
        statement = statement.where(Location.is_pilot.is_(True))

    rows = list(session.scalars(statement.order_by(*order).limit(limit + 1)).all())
    truncated = len(rows) > limit
    rows = rows[:limit]

    known = _load_known(session, rows)
    items = [
        LocationOut(
            **_ref(row).model_dump(),
            slug=row.slug,
            parent_id=row.parent_id,
            latitude=_float(row.latitude),
            longitude=_float(row.longitude),
            is_pilot=row.is_pilot,
            ancestors=[_ref(a) for a in _ancestors(row, known)],
        )
        for row in rows
    ]
    return LocationListResponse(items=items, truncated=truncated)
