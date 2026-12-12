"""The SQL scripts of backend/sql must create exactly the schema of backend/app/models.py."""
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.pool import StaticPool

from backend.app import models  # noqa: F401  (registers the tables)
from backend.app.database import Base, check_schema
from backend.app.main import create_app

SCRIPTS = sorted((Path(__file__).resolve().parents[1] / "backend" / "sql").glob("[0-9]*.sql"))


def memory_engine() -> Engine:
    return create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


def run_scripts(engine: Engine, scripts: list[Path]) -> None:
    """Run PostgreSQL scripts on SQLite, without the statements SQLite does not have."""
    for script in scripts:
        lines = script.read_text(encoding="utf-8").splitlines()
        statements = "\n".join(line for line in lines if not line.startswith("--")).split(";")
        with engine.begin() as connection:
            for statement in map(str.strip, statements):
                if statement and not statement.startswith(("BEGIN", "SET ", "COMMIT")):
                    statement = statement.replace("IF NOT EXISTS ", "")
                    statement = statement.replace("TIMESTAMP WITH TIME ZONE", "DATETIME").replace("BYTEA", "BLOB")
                    connection.exec_driver_sql(statement)


def describe(engine: Engine) -> dict:
    inspector = inspect(engine)
    return {
        table: {
            "columns": {
                column["name"]: (str(column["type"]), column["nullable"])
                for column in inspector.get_columns(table)
            },
            "primary_key": inspector.get_pk_constraint(table)["constrained_columns"],
            "indexes": {(index["name"], tuple(index["column_names"])) for index in inspector.get_indexes(table)},
            "unique": {tuple(item["column_names"]) for item in inspector.get_unique_constraints(table)},
            "foreign_keys": {
                (tuple(key["constrained_columns"]), key["referred_table"], key["options"].get("ondelete"))
                for key in inspector.get_foreign_keys(table)
            },
        }
        for table in inspector.get_table_names()
    }


def test_sql_scripts_match_the_models() -> None:
    from_scripts, from_models = memory_engine(), memory_engine()
    run_scripts(from_scripts, SCRIPTS)
    Base.metadata.create_all(from_models)

    assert describe(from_scripts) == describe(from_models)
    check_schema(from_scripts)


def test_outdated_schema_is_reported() -> None:
    engine = memory_engine()
    run_scripts(engine, SCRIPTS[:1])
    with pytest.raises(RuntimeError, match="caregivers"):
        check_schema(engine)

    run_scripts(engine, SCRIPTS[1:2])
    with pytest.raises(RuntimeError, match=r"caregivers\.name"):
        check_schema(engine)

    run_scripts(engine, SCRIPTS[2:3])
    with pytest.raises(RuntimeError) as error:
        check_schema(engine)
    missing = str(error.value).split("Missing: ")[1].split(". ")[0].split(", ")
    assert sorted(missing) == ["artifact_contents", "artifacts", "caregivers.phone", "device_claim_attempts",
                               "device_claims", "device_labels", "device_rooms", "model_details", "model_rooms",
                               "training_rooms"]

    run_scripts(engine, SCRIPTS[3:4])
    with pytest.raises(RuntimeError, match="device_rooms"):
        check_schema(engine)

    catalog = "training_rooms, model_details, model_rooms"  # Script 009.
    run_scripts(engine, SCRIPTS[4:5])
    with pytest.raises(RuntimeError, match=rf"Missing: caregivers\.phone, training_rooms, artifact_contents, "
                                           rf"model_details, model_rooms\."):
        check_schema(engine)

    run_scripts(engine, SCRIPTS[5:6])
    with pytest.raises(RuntimeError, match=rf"Missing: caregivers\.phone, {catalog}\."):
        check_schema(engine)

    run_scripts(engine, SCRIPTS[6:8])
    with pytest.raises(RuntimeError, match=rf"Missing: {catalog}\."):
        check_schema(engine)

    run_scripts(engine, SCRIPTS[8:9])
    check_schema(engine)


def test_api_refuses_to_start_without_the_tables() -> None:
    from fastapi.testclient import TestClient

    engine = memory_engine()
    with pytest.raises(RuntimeError, match="out of date"):
        with TestClient(create_app(engine=engine)):
            pass
    assert inspect(engine).get_table_names() == []
