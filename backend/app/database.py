"""Configuração do engine PostgreSQL e base declarativa partilhada do SQLAlchemy."""

import os

from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase


DATABASE_URL_ENV = "WISENTRY_DATABASE_URL"


class Base(DeclarativeBase):
    """Classe base de todas as tabelas do esquema do backend."""

    pass


def create_database_engine(database_url: str | None = None) -> Engine:
    """Cria um engine a partir de um URL ou da variável de ambiente obrigatória."""
    url = database_url or os.environ.get(DATABASE_URL_ENV)
    if not url:
        raise RuntimeError(
            f"Set {DATABASE_URL_ENV} to connect the backend to PostgreSQL."
        )
    # Descarta ligações antigas do conjunto para não as entregar a um pedido da API.
    # Os parâmetros das consultas incluem tokens FCM, que não podem aparecer nos erros.
    return create_engine(url, pool_pre_ping=True, hide_parameters=True)


def check_schema(engine: Engine) -> None:
    """Falha com uma mensagem clara se faltarem tabelas ou colunas na base de dados."""
    # Regista as tabelas em Base.metadata, seja qual for o comando que chama esta função.
    from backend.app import models  # noqa: F401

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    missing: list[str] = []
    for table in Base.metadata.sorted_tables:
        if table.name not in existing_tables:
            missing.append(table.name)
            continue
        existing_columns = {
            column["name"] for column in inspector.get_columns(table.name)
        }
        missing += [
            f"{table.name}.{column.name}"
            for column in table.columns
            if column.name not in existing_columns
        ]
    if missing:
        raise RuntimeError(
            "The database schema is out of date. Missing: "
            f"{', '.join(missing)}. Run the pending scripts of backend/sql in order."
        )
