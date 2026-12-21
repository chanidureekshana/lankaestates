"""Import every model here so Alembic and the tests can see all tables on Base.metadata."""

from app.db.models.analytics import AnalyticsEvent
from app.db.models.location import Location, LocationLevel
from app.db.models.media import Media, MediaStatus
from app.db.models.price_history import PriceChangeSource, PriceHistory
from app.db.models.property import (
    CoordinatePrecision,
    LandType,
    Property,
    PropertySource,
    PropertyStatus,
    RoadAccess,
)
from app.db.models.refresh_token import RefreshToken, RevokeReason
from app.db.models.user import Language, SellerProfile, SellerType, User, UserRole

__all__ = [
    "AnalyticsEvent",
    "CoordinatePrecision",
    "Language",
    "LandType",
    "Location",
    "LocationLevel",
    "Media",
    "MediaStatus",
    "PriceChangeSource",
    "PriceHistory",
    "Property",
    "PropertySource",
    "PropertyStatus",
    "RefreshToken",
    "RevokeReason",
    "RoadAccess",
    "SellerProfile",
    "SellerType",
    "User",
    "UserRole",
]
