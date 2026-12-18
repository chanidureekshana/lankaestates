from contextlib import contextmanager

import pytest
from sqlalchemy import Column, Engine, Integer, MetaData, Table, text
from sqlalchemy.dialects import mssql
from sqlalchemy.schema import CreateTable

from app.db.base import NAMING_CONVENTION
from app.db.session import get_session


def test_naming_convention_gives_primary_keys_stable_names() -> None:
    table = Table(
        "demo",
        MetaData(naming_convention=NAMING_CONVENTION),
        Column("id", Integer, primary_key=True),
    )
    dialect = mssql.dialect()  # type: ignore[no-untyped-call]
    ddl = str(CreateTable(table).compile(dialect=dialect))
    assert "CONSTRAINT pk_demo PRIMARY KEY" in ddl


@pytest.mark.integration
def test_session_dependency_yields_a_working_session(db_engine: Engine) -> None:
    with contextmanager(get_session)() as session:
        assert session.execute(text("SELECT 1")).scalar_one() == 1


@pytest.mark.integration
def test_spatial_geography_type_works(db_engine: Engine) -> None:
    sql = text(
        "SELECT geography::Point(6.9497, 80.7891, 4326)"
        ".STDistance(geography::Point(6.8500, 80.8000, 4326))"
    )
    with db_engine.connect() as connection:
        distance_in_metres = connection.execute(sql).scalar_one()
    assert distance_in_metres > 0
