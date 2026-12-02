"""Comando administrativo local para publicar um modelo ou um firmware.

Não há um endpoint para isto: quem publicasse um firmware controlaria todos os recetores.
"""

import argparse
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.artifacts import (
    KIND_FIRMWARE,
    KIND_MODEL,
    add_artifact,
    artifact_dir,
)
from backend.app.database import Base, create_database_engine


def main() -> None:
    """Valida o ficheiro e disponibiliza-o na app."""
    parser = argparse.ArgumentParser(
        description="Publish a model (.wsm) or a detector_ble firmware (.bin) for the app."
    )
    parser.add_argument("kind", choices=(KIND_MODEL, KIND_FIRMWARE))
    parser.add_argument("file", type=Path)
    parser.add_argument("--notes", default="", help="Short text shown in the app.")
    parser.add_argument(
        "--replace", action="store_true", help="Replace a file with the same name."
    )
    args = parser.parse_args()

    folder = artifact_dir()
    engine = create_database_engine()
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        try:
            artifact = add_artifact(
                session, args.kind, args.file.read_bytes(), folder, args.notes, args.replace
            )
        except (OSError, ValueError) as error:
            parser.error(str(error))
        print(f"{artifact.kind} {artifact.name}: {artifact.size} bytes, sha256 {artifact.sha256}")


if __name__ == "__main__":
    main()
