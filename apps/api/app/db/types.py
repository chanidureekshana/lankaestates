"""SQL Server GEOGRAPHY support.

SQLAlchemy has no built-in mapping for the geography type, so this module provides:
  - Geography: the column type (reads come back as WKT text, e.g. "POINT (80.78 6.94)")
  - GeographyPoint(latitude, longitude): a SQL expression used to WRITE a point
  - point_or_none(): the same, tolerant of missing coordinates

Remember the order: geography::Point takes (LATITUDE, LONGITUDE), but WKT text is
"POINT (LONGITUDE LATITUDE)".
"""

from decimal import Decimal
from typing import Any

from sqlalchemy import BindParameter, ColumnElement, Text, cast
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.compiler import SQLCompiler
from sqlalchemy.sql.expression import FunctionElement
from sqlalchemy.types import UserDefinedType

SRID = 4326  # WGS 84, the coordinate system used by GPS and OpenStreetMap


class Geography(UserDefinedType[Any]):
    cache_ok = True

    def get_col_spec(self, **kw: Any) -> str:
        return "GEOGRAPHY"

    def bind_expression(self, bindvalue: BindParameter[Any]) -> ColumnElement[Any]:
        return cast(bindvalue, Geography())

    def column_expression(self, colexpr: ColumnElement[Any]) -> ColumnElement[Any]:
        # pyodbc cannot read the raw geography type, so always select it as text.
        return GeographyAsText(colexpr)


class GeographyAsText(FunctionElement[str]):
    inherit_cache = True
    name = "geography_as_text"
    type = Text()


@compiles(GeographyAsText, "mssql")
def _compile_as_text(element: GeographyAsText, compiler: SQLCompiler, **kw: Any) -> str:
    return f"{compiler.process(element.clauses, **kw)}.STAsText()"


class GeographyPoint(FunctionElement[Any]):
    inherit_cache = True
    name = "geography_point"
    type = Geography()


@compiles(GeographyPoint, "mssql")
def _compile_point(element: GeographyPoint, compiler: SQLCompiler, **kw: Any) -> str:
    latitude, longitude = list(element.clauses)
    return (
        f"geography::Point({compiler.process(latitude, **kw)}, "
        f"{compiler.process(longitude, **kw)}, {SRID})"
    )


def point_or_none(
    latitude: float | Decimal | None, longitude: float | Decimal | None
) -> GeographyPoint | None:
    if latitude is None or longitude is None:
        return None
    return GeographyPoint(float(latitude), float(longitude))
