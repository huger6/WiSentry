"""Comando administrativo local para publicar um modelo, um firmware ou as salas de treino.

Não há um endpoint para isto: quem publicasse um firmware controlaria todos os recetores.
Para publicar todos os modelos treinados de uma vez: python tools/publish_models.py.
"""

import argparse
import json
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.artifacts import KIND_FIRMWARE, KIND_MODEL, publish, save_training_rooms
from backend.app.database import check_schema, create_database_engine
from ml_pipeline.shared.rooms import ROOMS_FILE, RoomError

KIND_ROOMS = "rooms"


def main() -> None:
    """Valida o ficheiro e guarda-o na base de dados, para a app o instalar."""
    parser = argparse.ArgumentParser(
        description=(
            "Publish a model (.wsm), a detector_ble firmware (.bin), or the training rooms "
            "(dataset/rooms.json) for the app. Publishing a model also publishes the rooms."
        )
    )
    parser.add_argument("kind", choices=(KIND_MODEL, KIND_FIRMWARE, KIND_ROOMS))
    parser.add_argument(
        "file", type=Path, nargs="?", help="The file. For rooms: dataset/rooms.json by default."
    )
    parser.add_argument("--notes", default="", help="Short text shown in the app.")
    parser.add_argument(
        "--replace", action="store_true", help="Replace a file with the same name."
    )
    parser.add_argument(
        "--rooms", type=Path, default=ROOMS_FILE, help="Room descriptions (default: %(default)s)."
    )
    args = parser.parse_args()
    if args.kind != KIND_ROOMS and args.file is None:
        parser.error(f"give the {args.kind} file")

    engine = create_database_engine()
    check_schema(engine)
    with Session(engine) as session:
        try:
            if args.kind in (KIND_MODEL, KIND_ROOMS):
                path = args.file if args.kind == KIND_ROOMS and args.file else args.rooms
                rooms = save_training_rooms(
                    session, json.loads(path.read_text(encoding="utf-8-sig"))
                )
                session.commit()
                print(f"training rooms: {', '.join(room.room for room in rooms)}")
            if args.kind == KIND_ROOMS:
                return
            published = publish(
                session, args.kind, args.file.read_bytes(), args.notes, args.replace
            )
        except (OSError, ValueError, RoomError) as error:
            parser.error(str(error))
        artifact = published.artifact
        print(f"{artifact.kind} {artifact.name}: {artifact.size} bytes, sha256 {artifact.sha256}")
        if published.unknown_rooms:
            print(
                "warning: not training rooms, so not used to choose it: "
                + ", ".join(published.unknown_rooms)
            )


if __name__ == "__main__":
    main()
