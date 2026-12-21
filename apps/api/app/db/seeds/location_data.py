"""The location hierarchy to seed: province > district > town (> area, later).

To extend to more of Sri Lanka, add entries here and re-run the seed command. Nothing else
needs to change. Coordinates are approximate and only used for map framing; check them
against a map before launch. Sinhala and Tamil names (name_si, name_ta) are left empty until
a native speaker has verified them.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.db.models.location import LocationLevel


@dataclass(frozen=True)
class LocationSeed:
    level: LocationLevel
    name_en: str
    slug: str
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    is_pilot: bool = False
    name_si: str | None = None
    name_ta: str | None = None
    children: tuple["LocationSeed", ...] = ()


def _pilot_town(name: str, slug: str, latitude: str, longitude: str) -> LocationSeed:
    return LocationSeed(
        level=LocationLevel.town,
        name_en=name,
        slug=slug,
        latitude=Decimal(latitude),
        longitude=Decimal(longitude),
        is_pilot=True,
    )


LOCATION_SEED: tuple[LocationSeed, ...] = (
    LocationSeed(
        level=LocationLevel.province,
        name_en="Uva",
        slug="uva",
        children=(
            LocationSeed(
                level=LocationLevel.district,
                name_en="Badulla",
                slug="badulla",
                latitude=Decimal("6.9934"),
                longitude=Decimal("81.0550"),
                children=(
                    _pilot_town("Badulla", "badulla", "6.9934", "81.0550"),
                    _pilot_town("Bandarawela", "bandarawela", "6.8300", "80.9870"),
                    _pilot_town("Ella", "ella", "6.8667", "81.0466"),
                    _pilot_town("Haputale", "haputale", "6.7667", "80.9500"),
                ),
            ),
            LocationSeed(
                level=LocationLevel.district,
                name_en="Monaragala",
                slug="monaragala",
                latitude=Decimal("6.8728"),
                longitude=Decimal("81.3507"),
            ),
        ),
    ),
)
