"""Comando para enviar notificações pendentes e detetar recetores offline."""

import logging

from sqlalchemy.orm import sessionmaker

from backend.app.database import Base, create_database_engine
from backend.app.notifications import run_worker_forever


def main() -> None:
    """Inicia o worker de notificações como processo separado da API HTTP."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    engine = create_database_engine()
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    try:
        run_worker_forever(session_factory)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
