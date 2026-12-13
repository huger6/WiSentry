"""Descrição da sala de um recetor (docs/backend_api.md, "Room description").

A planta de uma casa é privada: só a veem os cuidadores associados, e apaga-se quando deixa
de haver algum.
"""

from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models import CaregiverDevice, DeviceRoom
from ml_pipeline.shared.rooms import parse_description


def get_room(session: Session, device_id: str) -> DeviceRoom | None:
    """Descrição guardada, ou None se ainda ninguém descreveu a sala."""
    return session.get(DeviceRoom, device_id)


def save_room(session: Session, device_id: str, description: object) -> DeviceRoom:
    """Valida e guarda a descrição. Lança RoomError com tudo o que está errado."""
    parse_description(description)
    room = session.get(DeviceRoom, device_id)
    if room is None:
        session.add(DeviceRoom(device_id=device_id, description=description))
        try:
            session.commit()
            return session.get(DeviceRoom, device_id)
        except IntegrityError:
            # Outro cuidador guardou a primeira descrição ao mesmo tempo: substitui-a.
            session.rollback()
            room = session.get(DeviceRoom, device_id)
            if room is None:
                raise
    room.description = description
    # Guardar a mesma descrição também conta como uma confirmação.
    room.updated_at = datetime.now(timezone.utc)
    session.commit()
    return room


def delete_room_without_caregivers(session: Session, device_id: str) -> None:
    """Apaga a descrição se já não há cuidadores, para o próximo dono não a ver."""
    session.flush()
    linked = session.scalar(
        select(CaregiverDevice.caregiver_uid)
        .where(CaregiverDevice.device_id == device_id)
        .limit(1)
    )
    if linked is None:
        session.execute(delete(DeviceRoom).where(DeviceRoom.device_id == device_id))
