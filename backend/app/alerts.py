"""Histórico de alertas de um cuidador, lido dos eventos que os recetores enviaram."""

from datetime import timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models import CaregiverDevice, Device, DeviceEvent
from backend.app.schemas import AlertSummary

# Chega para meses de uso normal; a app guarda os mais antigos.
MAX_ALERTS = 200


def list_alerts(
    session: Session, caregiver_uid: str, limit: int = MAX_ALERTS
) -> list[AlertSummary]:
    """Alertas mais recentes dos recetores do cuidador, do mais novo para o mais antigo.

    Só inclui os que chegaram depois de o recetor estar na conta: os anteriores podem ser de
    outra família.
    """
    latest = func.max(DeviceEvent.occurred_at)
    event_ids = list(
        session.scalars(
            select(DeviceEvent.event_id)
            .join(CaregiverDevice, CaregiverDevice.device_id == DeviceEvent.device_id)
            .where(
                CaregiverDevice.caregiver_uid == caregiver_uid,
                DeviceEvent.received_at >= CaregiverDevice.created_at,
            )
            .group_by(DeviceEvent.event_id)
            .order_by(latest.desc(), DeviceEvent.event_id)
            .limit(limit)
        )
    )
    stages: dict[str, dict[str, tuple[DeviceEvent, Device]]] = {}
    for event, device in session.execute(
        select(DeviceEvent, Device)
        .join(Device, Device.device_id == DeviceEvent.device_id)
        .where(DeviceEvent.event_id.in_(event_ids))
    ):
        stages.setdefault(event.event_id, {})[event.stage] = (event, device)

    alerts = []
    for event_id in event_ids:
        found = stages[event_id]
        # A hora é a da deteção; a avaliação só serve quando a primeira mensagem se perdeu.
        event, device = found.get("detected") or found["assessed"]
        assessed = found.get("assessed")
        occurred_at = event.occurred_at
        if occurred_at.tzinfo is None:  # SQLite, nos testes.
            occurred_at = occurred_at.replace(tzinfo=timezone.utc)
        alerts.append(
            AlertSummary(
                event_id=event_id,
                device_id=device.device_id,
                room_id=device.room_id,
                room_name=device.room_name,
                occurred_at=occurred_at,
                severity="pending"
                if assessed is None
                else assessed[0].payload["severity"],
            )
        )
    return sorted(alerts, key=lambda alert: alert.occurred_at, reverse=True)
