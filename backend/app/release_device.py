"""Comando administrativo local para libertar um recetor que mudou de dono ou de etiqueta."""

import argparse

from sqlalchemy.orm import Session

from backend.app.database import Base, create_database_engine
from backend.app.device_claims import release_device


def main() -> None:
    """Remove os cuidadores do recetor, que tem depois de ser configurado outra vez."""
    parser = argparse.ArgumentParser(
        description="Libertar um recetor para ser registado de novo na app."
    )
    parser.add_argument("--device-id", required=True)
    args = parser.parse_args()

    engine = create_database_engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        release_device(session, args.device_id)
    print(f"Recetor libertado: {args.device_id}. Configure-o de novo na app.")


if __name__ == "__main__":
    main()
