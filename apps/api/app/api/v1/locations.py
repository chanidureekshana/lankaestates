import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import SessionDep
from app.api.openapi_docs import LOCATIONS_EXAMPLE, rate_limited, success
from app.core.errors import AppError, ErrorDetail
from app.core.rate_limit import limit_by_ip
from app.db.models import LocationLevel
from app.schemas.location import LocationListResponse
from app.services import locations as location_service

router = APIRouter(prefix="/locations", tags=["locations"])


@router.get(
    "",
    response_model=LocationListResponse,
    summary="List or search locations",
    dependencies=[Depends(limit_by_ip("locations", 120, 60))],
    responses={200: success(LOCATIONS_EXAMPLE), 429: rate_limited()},
)
def list_locations(
    response: Response,
    session: SessionDep,
    q: Annotated[
        str | None,
        Query(
            min_length=2,
            max_length=100,
            description="Autocomplete text. Matches English, Sinhala and Tamil names.",
        ),
    ] = None,
    level: Annotated[LocationLevel | None, Query(description="Only this level")] = None,
    parent_id: Annotated[
        uuid.UUID | None, Query(description="Only direct children of this location")
    ] = None,
    pilot_only: Annotated[bool, Query(description="Only pilot-area locations")] = False,
    limit: Annotated[int, Query(ge=1, le=500, description="Maximum items returned")] = 200,
) -> LocationListResponse:
    """Public. Returns a flat list; each item carries `parent_id` and an `ancestors`
    breadcrumb (root first), so the client can build a tree or show "Ella, Badulla".

    Without `q`, items are ordered province, district, town, then by name. With `q`, names
    that start with the text come first. For autocomplete, pass a small `limit` such as 8.
    """
    term = q.strip() if q else None
    if term is not None and len(term) < 2:
        raise AppError(
            "validation_error",
            "Some fields are invalid. Please check them and try again.",
            status_code=422,
            details=[ErrorDetail(field="q", message="Type at least 2 characters.")],
        )

    response.headers["Cache-Control"] = "public, max-age=300"
    return location_service.list_locations(
        session,
        q=term,
        level=level,
        parent_id=parent_id,
        pilot_only=pilot_only,
        limit=limit,
    )
