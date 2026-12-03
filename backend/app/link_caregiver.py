"""Comando administrativo local para associar cuidadores a recetores."""

import argparse

from sqlalchemy.orm import Session

from backend.app.database import check_schema, create_database_engine
from backend.app.device_rooms import delete_room_without_caregivers
from backend.app.models import Caregiver, CaregiverDevice, Device


def set_caregiver_device_link(
    session: Session,
    caregiver_uid: str,
    device_id: str,
    linked: bool = True,
) -> None:
    """Cria ou remove uma associação após confirmação administrativa da identidade."""
    caregiver = session.get(Caregiver, caregiver_uid)
    if caregiver is None:
        raise ValueError("O cuidador ainda não iniciou sessão na app.")
    if session.get(Device, device_id) is None:
        raise ValueError("O dispositivo não está registado.")

    link_key = (caregiver_uid, device_id)
    link = session.get(CaregiverDevice, link_key)
    if linked and link is None:
        session.add(
            CaregiverDevice(
                caregiver_uid=caregiver_uid,
                device_id=device_id,
            )
        )
    elif not linked and link is not None:
        session.delete(link)
        delete_room_without_caregivers(session, device_id)
    session.commit()


def main() -> None:
    """Lê os identificadores e altera a associação sem expor uma rota pública de emparelhamento."""
    parser = argparse.ArgumentParser(
        description="Associar ou desassociar um cuidador autenticado de um recetor."
    )
    parser.add_argument("--caregiver-uid", required=True)
    parser.add_argument("--device-id", required=True)
    parser.add_argument(
        "--unlink",
        action="store_true",
        help="Remover a associação em vez de a criar.",
    )
    args = parser.parse_args()

    engine = create_database_engine()
    check_schema(engine)
    with Session(engine) as session:
        set_caregiver_device_link(
            session,
            caregiver_uid=args.caregiver_uid,
            device_id=args.device_id,
            linked=not args.unlink,
        )
    action = "removida" if args.unlink else "criada"
    print(f"Associação {action}: {args.caregiver_uid} <-> {args.device_id}")


if __name__ == "__main__":
    main()
