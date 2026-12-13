"""Registo de recetores pela app (docs/backend_api.md, "Registering a receiver from the app").

O device_id não é secreto, por isso não chega para registar um recetor. Quem regista tem de
provar que conhece o código da etiqueta, que só se lê na etiqueta ou pelo cabo USB.
"""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.device_rooms import delete_room_without_caregivers
from backend.app.models import (
    Caregiver,
    CaregiverDevice,
    Device,
    DeviceClaim,
    DeviceClaimAttempt,
    DeviceLabel,
)


CLAIM_VALIDITY = timedelta(minutes=30)
MAX_CLAIMS_PER_HOUR = 10
CLAIM_WINDOW = timedelta(hours=1)


class ClaimRateLimitError(Exception):
    """O cuidador já fez demasiados pedidos na última hora."""


class ClaimNotAllowedError(Exception):
    """O recetor pertence a outra pessoa e o código da etiqueta não confere."""


def hash_secret(secret: str) -> str:
    """Guarda-se sempre o SHA-256, para uma leitura da base de dados não dar acesso."""
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def _as_utc(value: datetime) -> datetime:
    """O SQLite dos testes devolve datas sem fuso; o PostgreSQL devolve-as em UTC."""
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def _may_claim(
    session: Session, device_id: str, caregiver_uid: str, proof_hash: str
) -> bool:
    """Decide se este cuidador pode ficar com o recetor."""
    label = session.get(DeviceLabel, device_id)
    if label is not None and label.proof_hash is not None:
        if hmac.compare_digest(label.proof_hash, proof_hash):
            return True
    elif label is not None or session.get(Device, device_id) is None:
        # Nunca foi registado, ou um administrador libertou-o.
        return True
    # O único cuidador pode registar de novo um recetor seu, por exemplo depois de a
    # memória ser apagada e a etiqueta mudar. Não prejudica mais ninguém.
    linked = session.scalars(
        select(CaregiverDevice.caregiver_uid).where(
            CaregiverDevice.device_id == device_id
        )
    ).all()
    return list(linked) == [caregiver_uid]


def create_claim(
    session: Session,
    caregiver: Caregiver,
    device_id: str,
    room_id: str,
    room_name: str,
    label_proof: str,
    now: datetime | None = None,
) -> tuple[str, datetime]:
    """Cria um registo pendente e devolve o token, que só existe nesta resposta.

    O token atual do recetor continua a funcionar até ele usar o novo.
    """
    current_time = now or datetime.now(timezone.utc)
    caregiver_uid = caregiver.uid
    # Serializa os pedidos do mesmo cuidador, para o limite não ser contornado em paralelo.
    session.scalar(
        select(Caregiver.uid).where(Caregiver.uid == caregiver_uid).with_for_update()
    )
    recent = session.scalar(
        select(func.count())
        .select_from(DeviceClaimAttempt)
        .where(
            DeviceClaimAttempt.caregiver_uid == caregiver_uid,
            DeviceClaimAttempt.created_at > current_time - CLAIM_WINDOW,
        )
    )
    if recent >= MAX_CLAIMS_PER_HOUR:
        session.rollback()
        raise ClaimRateLimitError
    session.add(
        DeviceClaimAttempt(caregiver_uid=caregiver_uid, created_at=current_time)
    )

    proof_hash = hash_secret(label_proof)
    if not _may_claim(session, device_id, caregiver_uid, proof_hash):
        session.commit()  # As tentativas recusadas também contam para o limite.
        raise ClaimNotAllowedError

    # Um novo pedido do mesmo cuidador para o mesmo recetor substitui o anterior.
    session.execute(
        delete(DeviceClaim).where(
            DeviceClaim.device_id == device_id,
            DeviceClaim.caregiver_uid == caregiver_uid,
        )
    )
    token = secrets.token_urlsafe(32)
    expires_at = current_time + CLAIM_VALIDITY
    session.add(
        DeviceClaim(
            device_id=device_id,
            caregiver_uid=caregiver_uid,
            token_hash=hash_secret(token),
            proof_hash=proof_hash,
            room_id=room_id,
            room_name=room_name,
            created_at=current_time,
            expires_at=expires_at,
        )
    )
    session.commit()
    return token, expires_at


def activate_claim(
    session: Session,
    device_id: str,
    token_hash: str,
    now: datetime | None = None,
) -> Device | None:
    """Ativa o registo pendente cujo token o recetor acabou de usar, se existir."""
    current_time = now or datetime.now(timezone.utc)
    claim = session.scalar(
        select(DeviceClaim)
        .where(
            DeviceClaim.device_id == device_id, DeviceClaim.token_hash == token_hash
        )
        .with_for_update()
    )
    if claim is None or _as_utc(claim.expires_at) <= current_time:
        session.rollback()
        return None
    # Serializa ativações do mesmo recetor antes de repetir a verificação.
    device = session.scalar(
        select(Device).where(Device.device_id == device_id).with_for_update()
    )
    # A situação pode ter mudado desde o pedido: outra pessoa pode ter registado o recetor.
    if not _may_claim(session, device_id, claim.caregiver_uid, claim.proof_hash):
        session.rollback()
        return None

    if device is None:
        device = Device(
            device_id=device_id,
            token_hash=claim.token_hash,
            room_id=claim.room_id,
            room_name=claim.room_name,
        )
        session.add(device)
    else:
        device.token_hash = claim.token_hash
        device.room_id = claim.room_id
        device.room_name = claim.room_name
    try:
        session.flush()
        label = session.get(DeviceLabel, device_id)
        if label is None:
            session.add(DeviceLabel(device_id=device_id, proof_hash=claim.proof_hash))
        else:
            label.proof_hash = claim.proof_hash
        if session.get(CaregiverDevice, (claim.caregiver_uid, device_id)) is None:
            session.add(
                CaregiverDevice(
                    caregiver_uid=claim.caregiver_uid, device_id=device_id
                )
            )
        session.delete(claim)
        session.commit()
    except IntegrityError:
        # Outro pedido ativou o mesmo recetor ao mesmo tempo.
        session.rollback()
        return None
    return device


def unlink_device(session: Session, caregiver_uid: str, device_id: str) -> bool:
    """Remove só a associação deste cuidador, e o registo que ele tivesse pendente."""
    session.execute(
        delete(DeviceClaim).where(
            DeviceClaim.device_id == device_id,
            DeviceClaim.caregiver_uid == caregiver_uid,
        )
    )
    link = session.get(CaregiverDevice, (caregiver_uid, device_id))
    if link is not None:
        session.delete(link)
        delete_room_without_caregivers(session, device_id)
    session.commit()
    return link is not None


def release_device(session: Session, device_id: str) -> None:
    """Liberta um recetor: remove os cuidadores e deixa a próxima pessoa registá-lo."""
    device = session.get(Device, device_id)
    if device is None:
        raise ValueError("O dispositivo não está registado.")
    # O token antigo deixa de funcionar; ninguém conhece o novo.
    device.token_hash = hash_secret(secrets.token_urlsafe(32))
    session.execute(
        delete(CaregiverDevice).where(CaregiverDevice.device_id == device_id)
    )
    delete_room_without_caregivers(session, device_id)
    session.execute(delete(DeviceClaim).where(DeviceClaim.device_id == device_id))
    label = session.get(DeviceLabel, device_id)
    if label is None:
        session.add(DeviceLabel(device_id=device_id, proof_hash=None))
    else:
        label.proof_hash = None
    session.commit()


def delete_expired_claims(session: Session, now: datetime | None = None) -> int:
    """Apaga registos pendentes fora de prazo e tentativas que já não contam."""
    current_time = now or datetime.now(timezone.utc)
    expired = session.execute(
        delete(DeviceClaim).where(DeviceClaim.expires_at <= current_time)
    )
    session.execute(
        delete(DeviceClaimAttempt).where(
            DeviceClaimAttempt.created_at <= current_time - CLAIM_WINDOW
        )
    )
    return expired.rowcount
