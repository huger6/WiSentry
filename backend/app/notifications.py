"""Fila persistente, limite de notificações e entrega através do Firebase FCM."""

from datetime import datetime, timedelta, timezone
import logging
import time
from typing import Callable

from firebase_admin import messaging
from firebase_admin.exceptions import FirebaseError
from fastapi import HTTPException
from google.api_core.exceptions import GoogleAPICallError
from google.auth.exceptions import DefaultCredentialsError
import requests
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, sessionmaker

from backend.app.caregiver_auth import _get_firebase_app
from backend.app.device_claims import delete_expired_claims
from backend.app.models import (
    CaregiverDevice,
    CaregiverFcmToken,
    Device,
    NotificationDelivery,
    NotificationOutbox,
)


logger = logging.getLogger(__name__)
MAX_ALERTS_PER_DEVICE_PER_HOUR = 60
WORKER_POLL_INTERVAL_S = 5
MAX_RETRY_DELAY_S = 60
MAX_NOTIFICATION_AGE = timedelta(hours=24)
STALE_DELIVERY_LEASE = timedelta(minutes=5)

FcmSender = Callable[[str, dict[str, str]], None]


class PermanentFcmError(Exception):
    """Falha definitiva de envio, como um token FCM revogado ou inválido."""


class TransientFcmError(Exception):
    """Falha temporária de rede ou configuração ao contactar o Firebase."""


def send_fcm_message(token: str, data: dict[str, str]) -> None:
    """Envia uma mensagem de dados para uma instalação através do Firebase Admin."""
    # Uma mensagem de dados com prioridade normal pode ficar retida com o telemóvel em
    # repouso. As atualizações que não mostram notificação ficam em "normal", porque o
    # Android despromove as apps que usam prioridade alta sem avisar o utilizador.
    silent = (
        data.get("type") == "severity_update" and data.get("severity") != "no_recovery"
    )
    try:
        app = _get_firebase_app()
        messaging.send(
            messaging.Message(
                token=token,
                data=data,
                android=messaging.AndroidConfig(
                    priority="normal" if silent else "high"
                ),
            ),
            app=app,
        )
    except (messaging.UnregisteredError, messaging.SenderIdMismatchError) as error:
        raise PermanentFcmError(type(error).__name__) from error
    except (
        FirebaseError,
        GoogleAPICallError,
        DefaultCredentialsError,
        HTTPException,
        requests.RequestException,
    ) as error:
        raise TransientFcmError(type(error).__name__) from error


def enqueue_notification(
    session: Session,
    device: Device,
    notification_key: str,
    message_type: str,
    data: dict[str, str],
    now: datetime,
) -> NotificationOutbox | None:
    """Guarda uma notificação e os destinatários; o limite horário aplica-se aos alertas."""
    token_ids = session.scalars(
        select(CaregiverFcmToken.token_id)
        .join(
            CaregiverDevice,
            CaregiverDevice.caregiver_uid == CaregiverFcmToken.caregiver_uid,
        )
        .where(
            CaregiverDevice.device_id == device.device_id,
            CaregiverFcmToken.active.is_(True),
        )
        .distinct()
    ).all()
    if not token_ids:
        return None

    existing = session.scalar(
        select(NotificationOutbox).where(
            NotificationOutbox.notification_key == notification_key
        )
    )
    if existing is not None:
        return existing

    # Só os alertas de queda contam: as atualizações seguem o respetivo alerta e há no
    # máximo um aviso offline por episódio, que não se pode perder. Uma queda sem
    # recuperação passa sempre.
    is_suppressed = False
    if message_type == "possible_fall" and data.get("severity") != "no_recovery":
        alert_count = session.scalar(
            select(func.count())
            .select_from(NotificationOutbox)
            .where(
                NotificationOutbox.device_id == device.device_id,
                NotificationOutbox.message_type == "possible_fall",
                NotificationOutbox.created_at >= now - timedelta(hours=1),
                NotificationOutbox.status != "suppressed",
            )
        )
        is_suppressed = (alert_count or 0) >= MAX_ALERTS_PER_DEVICE_PER_HOUR
    notification = NotificationOutbox(
        notification_key=notification_key,
        device_id=device.device_id,
        message_type=message_type,
        data=data,
        status="suppressed" if is_suppressed else "queued",
        created_at=now,
    )
    session.add(notification)
    session.flush()

    if not is_suppressed:
        session.add_all(
            NotificationDelivery(
                notification_id=notification.notification_id,
                token_id=token_id,
                next_attempt_at=now,
            )
            for token_id in token_ids
        )
    return notification


def enqueue_event_notification(
    session: Session,
    device: Device,
    event_id: str,
    stage: str,
    room_id: str,
    room_name: str,
    occurred_at: datetime,
    severity: str,
) -> NotificationOutbox | None:
    """Cria o payload FCM esperado pela app para uma etapa de uma queda."""
    alert_key = f"event:{event_id}:detected"
    alert = session.scalar(
        select(NotificationOutbox).where(
            NotificationOutbox.notification_key == alert_key
        )
    )
    if alert is None:
        # A app ainda não conhece o evento (primeira etapa, "detected" que nunca chegou ou
        # sem destinatários na altura): anuncia-o como queda, com a gravidade atual.
        notification_key = alert_key
        data = {
            "type": "possible_fall",
            "event_id": event_id,
            "room_id": room_id,
            "room_name": room_name,
            "occurred_at": occurred_at.astimezone(timezone.utc)
            .isoformat()
            .replace("+00:00", "Z"),
            "severity": severity,
        }
    elif stage == "detected":
        # O alerta já foi anunciado pela etapa "assessed".
        return alert
    elif alert.status == "suppressed" and severity != "no_recovery":
        return None
    else:
        notification_key = f"event:{event_id}:assessed"
        data = {
            "type": "severity_update",
            "event_id": event_id,
            "severity": severity,
        }

    return enqueue_notification(
        session=session,
        device=device,
        notification_key=notification_key,
        message_type=data["type"],
        data=data,
        now=datetime.now(timezone.utc),
    )


def enqueue_offline_notifications(
    session: Session,
    now: datetime,
) -> int:
    """Regista um único alerta por cada episódio em que um dispositivo fica offline."""
    devices = session.scalars(
        select(Device)
        .where(
            Device.last_seen.is_not(None),
            Device.offline_notified.is_(False),
        )
        .with_for_update()
    ).all()
    queued = 0
    for device in devices:
        if device.last_seen is None:
            continue
        if device.last_seen.tzinfo is None:
            last_seen = device.last_seen.replace(tzinfo=timezone.utc)
        else:
            last_seen = device.last_seen
        offline_after = timedelta(seconds=3 * device.heartbeat_interval_s)
        if last_seen + offline_after > now:
            continue

        notification = enqueue_notification(
            session=session,
            device=device,
            notification_key=f"offline:{device.device_id}:{last_seen.isoformat()}",
            message_type="device_offline",
            data={
                "type": "device_offline",
                "device_id": device.device_id,
                "room_id": device.room_id,
                "room_name": device.room_name,
            },
            now=now,
        )
        if notification is not None:
            device.offline_notified = True
            queued += 1
    return queued


def _claim_deliveries(
    session_factory: sessionmaker[Session],
    now: datetime,
    batch_size: int,
) -> list[tuple[str, str]]:
    """Marca entregas como em curso antes de contactar o serviço FCM."""
    with session_factory() as session:
        stale_before = now - STALE_DELIVERY_LEASE
        session.execute(
            update(NotificationDelivery)
            .where(
                NotificationDelivery.status == "sending",
                NotificationDelivery.claimed_at < stale_before,
            )
            .values(status="queued", claimed_at=None, next_attempt_at=now)
        )
        deliveries = session.scalars(
            select(NotificationDelivery)
            .where(
                NotificationDelivery.status == "queued",
                NotificationDelivery.next_attempt_at <= now,
            )
            .order_by(NotificationDelivery.next_attempt_at)
            .with_for_update(skip_locked=True)
            .limit(batch_size)
        ).all()
        claimed: list[tuple[str, str]] = []
        for delivery in deliveries:
            delivery.status = "sending"
            delivery.claimed_at = now
            delivery.attempts += 1
            claimed.append((delivery.notification_id, delivery.token_id))
        session.commit()
        return claimed


def _complete_outbox(
    session: Session,
    notification_id: str,
    now: datetime,
) -> None:
    """Marca a notificação concluída quando já não restam entregas pendentes."""
    pending_count = session.scalar(
        select(func.count())
        .select_from(NotificationDelivery)
        .where(
            NotificationDelivery.notification_id == notification_id,
            NotificationDelivery.status.in_(("queued", "sending")),
        )
    )
    if pending_count:
        return
    notification = session.get(NotificationOutbox, notification_id)
    if notification is not None and notification.status == "queued":
        notification.status = "completed"
        notification.completed_at = now


def _as_utc(value: datetime) -> datetime:
    """O SQLite devolve datas sem fuso; todas são guardadas em UTC."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _find_undelivered_alert(
    session: Session,
    update_notification: NotificationOutbox,
    token_id: str,
) -> tuple[NotificationOutbox, NotificationDelivery | None] | None:
    """Devolve o alerta de uma atualização se este telemóvel ainda não o recebeu."""
    alert_key = (
        update_notification.notification_key.removesuffix(":assessed") + ":detected"
    )
    alert = session.scalar(
        select(NotificationOutbox).where(
            NotificationOutbox.notification_key == alert_key
        )
    )
    if alert is None:
        return None
    delivery = session.get(NotificationDelivery, (alert.notification_id, token_id))
    if delivery is not None and delivery.status == "sent":
        return None
    return alert, delivery


def process_pending_notifications(
    session_factory: sessionmaker[Session],
    sender: FcmSender = send_fcm_message,
    now: datetime | None = None,
    batch_size: int = 100,
) -> int:
    """Entrega notificações pendentes e agenda nova tentativa em caso de falha."""
    current_time = now or datetime.now(timezone.utc)
    claimed = _claim_deliveries(session_factory, current_time, batch_size)
    processed = 0

    for notification_id, token_id in claimed:
        with session_factory() as session:
            delivery = session.get(
                NotificationDelivery, (notification_id, token_id)
            )
            token_record = session.get(CaregiverFcmToken, token_id)
            notification = session.get(NotificationOutbox, notification_id)
            # Uma entrega deste lote pode já ter sido substituída por uma atualização.
            if (
                delivery is None
                or notification is None
                or delivery.status != "sending"
            ):
                continue
            failure = None
            if token_record is None or not token_record.active:
                failure = "token_unavailable"
            elif (
                session.get(
                    CaregiverDevice,
                    (token_record.caregiver_uid, notification.device_id),
                )
                is None
            ):
                # O telemóvel mudou de conta, ou a associação foi removida, com a entrega
                # na fila: o alerta já não pertence a quem usa este telemóvel.
                failure = "not_linked"
            elif (
                _as_utc(current_time) - _as_utc(notification.created_at)
                > MAX_NOTIFICATION_AGE
            ):
                failure = "expired"
            if failure is not None:
                delivery.status = "failed"
                delivery.last_error = failure
                _complete_outbox(session, notification_id, current_time)
                session.commit()
                processed += 1
                continue

            data = notification.data
            pending_alert = None
            if notification.message_type == "severity_update":
                pending_alert = _find_undelivered_alert(session, notification, token_id)
                if pending_alert is not None:
                    # A app ignora atualizações de eventos que não conhece: envia o alerta
                    # completo, já com a nova gravidade, qualquer que seja a ordem de envio.
                    data = {**pending_alert[0].data, "severity": data["severity"]}

            try:
                sender(token_record.token, data)
            except PermanentFcmError as error:
                token_record.active = False
                delivery.status = "failed"
                delivery.last_error = str(error)[:64]
                _complete_outbox(session, notification_id, current_time)
                session.commit()
                logger.warning(
                    "Desativado token FCM inválido na notificação %s.",
                    notification_id,
                )
            except Exception as error:
                # Um erro inesperado é tratado como temporário para não parar as restantes.
                delay_s = min(2 ** min(delivery.attempts, 12), MAX_RETRY_DELAY_S)
                delivery.status = "queued"
                delivery.claimed_at = None
                delivery.next_attempt_at = current_time + timedelta(seconds=delay_s)
                delivery.last_error = type(error).__name__[:64]
                session.commit()
                logger.error(
                    "Falha temporária na notificação %s (%s); nova tentativa em %s s.",
                    notification_id,
                    type(error).__name__,
                    delay_s,
                )
            else:
                delivery.status = "sent"
                delivery.sent_at = current_time
                delivery.claimed_at = None
                delivery.last_error = None
                _complete_outbox(session, notification_id, current_time)
                if pending_alert is not None:
                    alert, alert_delivery = pending_alert
                    if alert_delivery is not None and alert_delivery.status in (
                        "queued",
                        "sending",
                    ):
                        # O alerta seguiu nesta mensagem; não o repetir sem a gravidade.
                        alert_delivery.status = "superseded"
                        _complete_outbox(session, alert.notification_id, current_time)
                session.commit()
            processed += 1
    return processed


def run_worker_once(
    session_factory: sessionmaker[Session],
    sender: FcmSender = send_fcm_message,
    now: datetime | None = None,
) -> tuple[int, int]:
    """Deteta recetores offline e processa um lote da fila persistente."""
    current_time = now or datetime.now(timezone.utc)
    with session_factory() as session:
        queued_offline = enqueue_offline_notifications(session, current_time)
        delete_expired_claims(session, current_time)
        session.commit()
    processed = process_pending_notifications(
        session_factory=session_factory,
        sender=sender,
        now=current_time,
    )
    return queued_offline, processed


def run_worker_forever(
    session_factory: sessionmaker[Session],
    sender: FcmSender = send_fcm_message,
) -> None:
    """Executa continuamente a deteção offline e a entrega da fila FCM."""
    logger.info(
        "Worker de notificações iniciado; intervalo de consulta: %s s.",
        WORKER_POLL_INTERVAL_S,
    )
    while True:
        try:
            run_worker_once(session_factory, sender)
        except Exception:
            # Uma falha da base de dados não pode terminar o worker.
            logger.exception(
                "Falha no ciclo do worker; nova tentativa em %s s.",
                WORKER_POLL_INTERVAL_S,
            )
        time.sleep(WORKER_POLL_INTERVAL_S)
