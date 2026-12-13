"""Comando administrativo local para emitir ou renovar tokens de recetores."""

import argparse
import hashlib
import re
import secrets

from sqlalchemy.orm import Session

from backend.app.database import check_schema, create_database_engine
from backend.app.models import DEFAULT_HEARTBEAT_INTERVAL_S, Device


MIN_HEARTBEAT_INTERVAL_S = 60
MAX_HEARTBEAT_INTERVAL_S = 3600


def register_device(
    session: Session,
    device_id: str,
    room_id: str,
    room_name: str,
    heartbeat_interval_s: int = DEFAULT_HEARTBEAT_INTERVAL_S,
) -> str:
    """Cria ou atualiza o registo do dispositivo e devolve o token Bearer uma única vez."""
    if not re.fullmatch(r"wisentry-[0-9a-f]{12}", device_id):
        raise ValueError("device_id must be wisentry- followed by 12 lowercase hex digits")
    if not room_id or not room_name:
        raise ValueError("room_id and room_name must not be empty")
    # O recetor limita o intervalo a esta gama; fora dela, a deteção offline ficaria errada.
    if not MIN_HEARTBEAT_INTERVAL_S <= heartbeat_interval_s <= MAX_HEARTBEAT_INTERVAL_S:
        raise ValueError(
            f"heartbeat_interval_s must be between {MIN_HEARTBEAT_INTERVAL_S} "
            f"and {MAX_HEARTBEAT_INTERVAL_S}"
        )

    # Os 32 bytes aleatórios geram o token base64url de 43 caracteres exigido pelo contrato.
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    device = session.get(Device, device_id)
    if device is None:
        device = Device(
            device_id=device_id,
            token_hash=token_hash,
            room_id=room_id,
            room_name=room_name,
            heartbeat_interval_s=heartbeat_interval_s,
        )
        session.add(device)
    else:
        # Um novo registo renova as credenciais sem guardar o token em bruto.
        device.token_hash = token_hash
        device.room_id = room_id
        device.room_name = room_name
        device.heartbeat_interval_s = heartbeat_interval_s

    session.commit()
    return token


def main() -> None:
    """Lê os argumentos de configuração local e só apresenta o token após a confirmação."""
    parser = argparse.ArgumentParser(
        description="Create a receiver record and issue its device bearer token."
    )
    parser.add_argument("--device-id", required=True)
    parser.add_argument("--room-id", required=True)
    parser.add_argument("--room-name", required=True)
    parser.add_argument("--heartbeat-interval-s", type=int, default=DEFAULT_HEARTBEAT_INTERVAL_S)
    args = parser.parse_args()

    engine = create_database_engine()
    check_schema(engine)
    with Session(engine) as session:
        token = register_device(
            session,
            args.device_id,
            args.room_id,
            args.room_name,
            args.heartbeat_interval_s,
        )
    # Este é o único momento em que o token em bruto é apresentado; guarde-o em segurança.
    print(f"device_id: {args.device_id}")
    print(f"device_token: {token}")
    print("Save this token securely; it is only shown once.")


if __name__ == "__main__":
    main()
