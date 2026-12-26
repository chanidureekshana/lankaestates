import uuid

from pydantic import BaseModel

from app.db.models import LocationLevel


class LocationRef(BaseModel):
    """A location as it appears in a breadcrumb."""

    id: uuid.UUID
    level: LocationLevel
    name_en: str
    name_si: str | None
    name_ta: str | None


class LocationOut(LocationRef):
    slug: str
    parent_id: uuid.UUID | None
    latitude: float | None
    longitude: float | None
    is_pilot: bool
    ancestors: list[LocationRef]  # root first, for example Uva > Badulla for the town Ella


class LocationListResponse(BaseModel):
    items: list[LocationOut]
    truncated: bool  # true when more results exist than `limit` allowed
