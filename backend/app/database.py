"""Configuração do engine PostgreSQL e base declarativa partilhada do SQLAlchemy."""

import os

from sqlalchemy import create_engine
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
