import hashlib
from datetime import datetime, timedelta, timezone

import pytest
from firebase_admin.exceptions import InvalidArgumentError
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.app.main import create_app
from backend.app.link_caregiver import set_caregiver_device_link
from backend.app.models import (
    Caregiver,
    CaregiverDevice,
    CaregiverFcmToken,
    Device,
    DeviceEvent,
    NotificationDelivery,
    NotificationOutbox,
)
from backend.app.notifications import (
    RejectedFcmMessageError,
    TransientFcmError,
    run_worker_once,
    send_fcm_message,
)
from backend.app import notifications
from backend.app.register_device import register_device


DEVICE_ID = "wisentry-a0b1c2d3e4f5"
DEVICE_TOKEN = "test-device-token"
CAREGIVER_ID_TOKEN = "test-firebase-id-token"


@pytest.fixture
def backend() -> tuple[TestClient, Engine]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    def verify_test_caregiver(token: str) -> dict:
        if token != CAREGIVER_ID_TOKEN:
            raise HTTPException(status_code=401, detail="Invalid test identity token.")
        return {"uid": "firebase-user-123", "email": "caregiver@example.test"}

    app = create_app(engine=engine, caregiver_token_verifier=verify_test_caregiver)
    with TestClient(app) as client:
        with Session(engine) as session:
            session.add(
                Device(
                    device_id=DEVICE_ID,
                    token_hash=hashlib.sha256(DEVICE_TOKEN.encode()).hexdigest(),
                    room_id="sala-01",
                    room_name="Sala de estar",
                )
            )
            session.commit()
        yield client, engine


def event_payload(stage: str = "detected", severity: str = "pending") -> dict:
    return {
        "schema": 1,
        "device_id": DEVICE_ID,
        "event_id": f"{DEVICE_ID}-12-3",
        "stage": stage,
        "type": "possible_fall",
        "severity": severity,
        "age_ms": 840,
        "room_id": "sala-01",
        "room_name": "Sala de estar",
        "probability": 0.91,
        "model_id": "global_v1",
        "model_hash": "3fa2c1d4e5f60718",
        "firmware": "0.4.0",
    }


def heartbeat_payload() -> dict:
    return {
        "schema": 1,
        "device_id": DEVICE_ID,
        "firmware": "0.4.0",
        "boot_count": 12,
        "uptime_s": 3600,
        "reset_reason": "power_on",
        "state": "detecting",
        "room_id": "sala-01",
        "rssi": -48,
        "wifi_channel": 36,
        "csi_rate_hz": 99.6,
        "model_id": "global_v1",
        "model_hash": "3fa2c1d4e5f60718",
        "model_source": "default",
        "model_status": "ok",
        "warnings": [],
        "pending_events": 0,
        "last_error": "",
        "free_heap": 123456,
    }


def test_event_is_saved_once_and_assessed_stage_is_kept(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    headers = {"Authorization": f"Bearer {DEVICE_TOKEN}"}

    first = client.post("/v1/events", json=event_payload(), headers=headers)
    duplicate = client.post("/v1/events", json=event_payload(), headers=headers)
    assessed = client.post(
        "/v1/events",
        json=event_payload("assessed", "recovered"),
        headers=headers,
    )

    assert first.status_code == 200
    assert first.json() == {"accepted": True, "duplicate": False}
    assert duplicate.json() == {"accepted": True, "duplicate": True}
    assert assessed.status_code == 200
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(DeviceEvent)) == 2


def test_event_requires_matching_device_token(
    backend: tuple[TestClient, Engine],
) -> None:
    client, _ = backend

    response = client.post(
        "/v1/events",
        json=event_payload(),
        headers={"Authorization": "Bearer wrong-token"},
    )

    assert response.status_code == 401


def test_heartbeat_updates_device_status_and_returns_interval(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend

    response = client.post(
        "/v1/heartbeat",
        json=heartbeat_payload(),
        headers={"Authorization": f"Bearer {DEVICE_TOKEN}"},
    )

    assert response.status_code == 200
    assert response.json() == {"heartbeat_interval_s": 300}
    with Session(engine) as session:
        device = session.get(Device, DEVICE_ID)
        assert device is not None
        assert device.last_seen is not None
        assert device.last_heartbeat["state"] == "detecting"


def test_event_payload_rejects_non_pending_detected_severity(
    backend: tuple[TestClient, Engine],
) -> None:
    client, _ = backend

    response = client.post(
        "/v1/events",
        json=event_payload("detected", "recovered"),
        headers={"Authorization": f"Bearer {DEVICE_TOKEN}"},
    )

    assert response.status_code == 422


def test_device_request_body_is_limited_to_one_kilobyte(
    backend: tuple[TestClient, Engine],
) -> None:
    client, _ = backend
    payload = event_payload()
    payload["ignored_padding"] = "x" * 1024

    response = client.post(
        "/v1/events",
        json=payload,
        headers={"Authorization": f"Bearer {DEVICE_TOKEN}"},
    )

    assert response.status_code == 413


def test_device_registration_returns_token_but_persists_only_its_hash(
    backend: tuple[TestClient, Engine],
) -> None:
    _, engine = backend

    with Session(engine) as session:
        token = register_device(
            session,
            DEVICE_ID,
            "sala-02",
            "Quarto",
        )

    with Session(engine) as session:
        device = session.get(Device, DEVICE_ID)
        assert device is not None
        assert len(token) == 43
        assert device.token_hash == hashlib.sha256(token.encode()).hexdigest()
        assert device.room_id == "sala-02"


def test_caregiver_identity_endpoint_verifies_firebase_token(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend

    response = client.get(
        "/v1/caregivers/me",
        headers={"Authorization": f"Bearer {CAREGIVER_ID_TOKEN}"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "uid": "firebase-user-123",
        "email": "caregiver@example.test",
    }
    with Session(engine) as session:
        caregiver = session.get(Caregiver, "firebase-user-123")
        assert caregiver is not None
        assert caregiver.email == "caregiver@example.test"


def test_caregiver_identity_endpoint_rejects_invalid_token(
    backend: tuple[TestClient, Engine],
) -> None:
    client, _ = backend

    response = client.get(
        "/v1/caregivers/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_caregiver_can_register_refresh_and_remove_fcm_token(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    headers = {"Authorization": f"Bearer {CAREGIVER_ID_TOKEN}"}
    payload = {"token": "fcm-device-token-0123456789"}

    first = client.post(
        "/v1/caregivers/me/fcm-tokens", json=payload, headers=headers
    )
    refreshed = client.post(
        "/v1/caregivers/me/fcm-tokens", json=payload, headers=headers
    )

    assert first.status_code == 201
    assert refreshed.status_code == 201
    assert first.json() == refreshed.json()
    with Session(engine) as session:
        tokens = session.scalars(select(CaregiverFcmToken)).all()
        assert len(tokens) == 1
        token_id = tokens[0].token_id

    deleted = client.delete(
        f"/v1/caregivers/me/fcm-tokens/{token_id}", headers=headers
    )

    assert deleted.status_code == 204
    with Session(engine) as session:
        assert session.get(CaregiverFcmToken, token_id) is None


def test_caregiver_can_only_list_linked_devices(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    with Session(engine) as session:
        session.add(
            Caregiver(
                uid="firebase-user-123",
                email="caregiver@example.test",
            )
        )
        session.add(
            CaregiverDevice(
                caregiver_uid="firebase-user-123",
                device_id=DEVICE_ID,
            )
        )
        session.commit()

    response = client.get(
        "/v1/caregivers/me/devices",
        headers={"Authorization": f"Bearer {CAREGIVER_ID_TOKEN}"},
    )

    assert response.status_code == 200
    assert response.json()[0]["device_id"] == DEVICE_ID
    assert len(response.json()) == 1


def _associate_caregiver_with_fcm_token(
    engine: Engine,
    token: str = "fcm-device-token-0123456789",
) -> str:
    with Session(engine) as session:
        session.add(
            Caregiver(
                uid="firebase-user-123",
                email="caregiver@example.test",
            )
        )
        session.add(
            CaregiverDevice(
                caregiver_uid="firebase-user-123",
                device_id=DEVICE_ID,
            )
        )
        token_record = CaregiverFcmToken(
            caregiver_uid="firebase-user-123",
            token=token,
        )
        session.add(token_record)
        session.commit()
        return token_record.token_id


def test_new_event_stages_are_queued_once_for_fcm_delivery(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)
    headers = {"Authorization": f"Bearer {DEVICE_TOKEN}"}

    detected = client.post("/v1/events", json=event_payload(), headers=headers)
    duplicate = client.post("/v1/events", json=event_payload(), headers=headers)
    assessed = client.post(
        "/v1/events",
        json=event_payload("assessed", "no_recovery"),
        headers=headers,
    )

    assert detected.status_code == 200
    assert duplicate.json()["duplicate"] is True
    assert assessed.status_code == 200
    with Session(engine) as session:
        notifications = session.scalars(
            select(NotificationOutbox).order_by(NotificationOutbox.message_type)
        ).all()
        assert len(notifications) == 2
        by_type = {notification.message_type: notification for notification in notifications}
        assert by_type["possible_fall"].data["room_name"] == "Sala de estar"
        assert by_type["severity_update"].data["severity"] == "no_recovery"
        assert session.scalar(select(func.count()).select_from(NotificationDelivery)) == 2


def test_device_push_limit_suppresses_notifications_but_keeps_events(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)
    headers = {"Authorization": f"Bearer {DEVICE_TOKEN}"}

    for sequence in range(1, 32):
        payload = event_payload()
        payload["event_id"] = f"{DEVICE_ID}-12-{sequence}"
        response = client.post("/v1/events", json=payload, headers=headers)
        assert response.status_code == 200

    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(DeviceEvent)) == 31
        assert session.scalar(
            select(func.count())
            .select_from(NotificationOutbox)
            .where(NotificationOutbox.status == "queued")
        ) == 30
        assert session.scalar(
            select(func.count())
            .select_from(NotificationOutbox)
            .where(NotificationOutbox.status == "suppressed")
        ) == 1


def test_worker_detects_offline_device_and_sends_one_notification(
    backend: tuple[TestClient, Engine],
) -> None:
    _, engine = backend
    token = "fcm-device-token-0123456789"
    _associate_caregiver_with_fcm_token(engine, token)
    now = datetime.now(timezone.utc)
    with Session(engine) as session:
        device = session.get(Device, DEVICE_ID)
        assert device is not None
        device.last_seen = now - timedelta(seconds=901)
        session.commit()

    sent: list[tuple[str, dict[str, str]]] = []
    session_factory = backend[0].app.state.session_factory

    def sender(fcm_token: str, data: dict[str, str]) -> None:
        sent.append((fcm_token, data))

    first = run_worker_once(session_factory, sender=sender, now=now)
    second = run_worker_once(
        session_factory,
        sender=sender,
        now=now + timedelta(seconds=10),
    )

    assert first == (1, 1)
    assert second == (0, 0)
    assert sent == [
        (
            token,
            {
                "type": "device_offline",
                "device_id": DEVICE_ID,
                "room_id": "sala-01",
                "room_name": "Sala de estar",
            },
        )
    ]


def test_worker_retries_transient_fcm_failure(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)
    client.post(
        "/v1/events",
        json=event_payload(),
        headers={"Authorization": f"Bearer {DEVICE_TOKEN}"},
    )
    session_factory = client.app.state.session_factory
    now = datetime.now(timezone.utc)
    delivered: list[str] = []

    def failing_sender(_token: str, _data: dict[str, str]) -> None:
        raise TransientFcmError("temporary network failure")

    def successful_sender(token: str, _data: dict[str, str]) -> None:
        delivered.append(token)

    assert run_worker_once(session_factory, sender=failing_sender, now=now) == (0, 1)
    with Session(engine) as session:
        delivery = session.scalar(select(NotificationDelivery))
        assert delivery is not None
        assert delivery.status == "queued"
        assert delivery.attempts == 1
        retry_at = delivery.next_attempt_at

    assert run_worker_once(
        session_factory,
        sender=successful_sender,
        now=retry_at + timedelta(seconds=1),
    ) == (0, 1)
    assert delivered == ["fcm-device-token-0123456789"]


def test_fcm_invalid_argument_is_classified_as_message_rejection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(notifications, "_get_firebase_app", lambda: object())

    def reject_message(*_args, **_kwargs) -> None:
        raise InvalidArgumentError("FCM rejected the message.")

    monkeypatch.setattr(notifications.messaging, "send", reject_message)

    with pytest.raises(RejectedFcmMessageError):
        send_fcm_message("fcm-device-token-0123456789", {"type": "possible_fall"})


def test_worker_does_not_retry_rejected_fcm_message_or_disable_token(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)
    client.post(
        "/v1/events",
        json=event_payload(),
        headers={"Authorization": f"Bearer {DEVICE_TOKEN}"},
    )
    session_factory = client.app.state.session_factory
    now = datetime.now(timezone.utc)

    def reject_message(_token: str, _data: dict[str, str]) -> None:
        raise RejectedFcmMessageError("InvalidArgumentError")

    assert run_worker_once(
        session_factory,
        sender=reject_message,
        now=now,
    ) == (0, 1)
    assert run_worker_once(
        session_factory,
        sender=reject_message,
        now=now + timedelta(days=1),
    ) == (0, 0)

    with Session(engine) as session:
        delivery = session.scalar(select(NotificationDelivery))
        token = session.scalar(select(CaregiverFcmToken))
        assert delivery is not None
        assert delivery.status == "failed"
        assert delivery.last_error == "InvalidArgumentError"
        assert token is not None
        assert token.active is True


def test_administrative_caregiver_device_link_can_be_added_and_removed(
    backend: tuple[TestClient, Engine],
) -> None:
    _, engine = backend
    with Session(engine) as session:
        session.add(
            Caregiver(
                uid="firebase-user-123",
                email="caregiver@example.test",
            )
        )
        session.commit()

    with Session(engine) as session:
        set_caregiver_device_link(session, "firebase-user-123", DEVICE_ID)
    with Session(engine) as session:
        assert session.get(CaregiverDevice, ("firebase-user-123", DEVICE_ID))

    with Session(engine) as session:
        set_caregiver_device_link(
            session, "firebase-user-123", DEVICE_ID, linked=False
        )
    with Session(engine) as session:
        assert session.get(CaregiverDevice, ("firebase-user-123", DEVICE_ID)) is None
