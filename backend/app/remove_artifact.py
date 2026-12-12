"""Comando administrativo local para apagar modelos ou firmwares publicados.

Para apagar de uma vez os modelos de rondas de treino antigas: python tools/publish_models.py
--remove-old.
"""

import argparse

from sqlalchemy.orm import Session

from backend.app.artifacts import KIND_FIRMWARE, KIND_MODEL, remove_artifact
from backend.app.database import check_schema, create_database_engine


def main() -> None:
    """Apaga cada ficheiro e os detalhes dele; a app deixa de o mostrar."""
    parser = argparse.ArgumentParser(
        description="Remove published models (.wsm) or firmwares (.bin), with their details."
    )
    parser.add_argument("kind", choices=(KIND_MODEL, KIND_FIRMWARE))
    parser.add_argument("names", nargs="+", help="Model IDs or firmware versions.")
    args = parser.parse_args()

    engine = create_database_engine()
    check_schema(engine)
    missing = []
    with Session(engine) as session:
        for name in args.names:
            if remove_artifact(session, args.kind, name):
                print(f"removed {args.kind} {name}")
            else:
                missing.append(name)
    if missing:
        parser.exit(1, f"not published: {', '.join(missing)}\n")


if __name__ == "__main__":
    main()
