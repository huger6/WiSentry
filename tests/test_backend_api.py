import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app import notifications
from backend.app.database import Base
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
    TransientFcmError,
    run_worker_once,
)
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

    Base.metadata.create_all(engine)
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
        "name": None,
        "phone": None,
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

    for sequence in range(1, 62):
        payload = event_payload()
        payload["event_id"] = f"{DEVICE_ID}-12-{sequence}"
        response = client.post("/v1/events", json=payload, headers=headers)
        assert response.status_code == 200

    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(DeviceEvent)) == 61
        assert session.scalar(
            select(func.count())
            .select_from(NotificationOutbox)
            .where(NotificationOutbox.status == "queued")
        ) == 60
        assert session.scalar(
            select(func.count())
            .select_from(NotificationOutbox)
            .where(NotificationOutbox.status == "suppressed")
        ) == 1


def _post_event(
    client: TestClient, sequence: int, stage: str = "detected", severity: str = "pending"
):
    payload = event_payload(stage, severity)
    payload["event_id"] = f"{DEVICE_ID}-12-{sequence}"
    return client.post(
        "/v1/events",
        json=payload,
        headers={"Authorization": f"Bearer {DEVICE_TOKEN}"},
    )


def _outbox(engine: Engine) -> dict[str, NotificationOutbox]:
    with Session(engine) as session:
        return {
            item.notification_key: item
            for item in session.scalars(select(NotificationOutbox))
        }


def test_assessed_without_detected_announces_the_fall_once(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)

    _post_event(client, 1, "assessed", "no_recovery")
    _post_event(client, 1)

    queued = list(_outbox(engine).values())
    assert len(queued) == 1
    assert queued[0].data["type"] == "possible_fall"
    assert queued[0].data["severity"] == "no_recovery"
    assert queued[0].data["room_name"] == "Sala de estar"


def test_push_limit_counts_alerts_but_not_updates_or_offline(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)

    for sequence in range(1, 61):
        _post_event(client, sequence)
        _post_event(client, sequence, "assessed", "recovered")
    # Acima do limite: um alerta recuperado, um sem recuperação e um só com "assessed".
    _post_event(client, 61)
    _post_event(client, 61, "assessed", "recovered")
    _post_event(client, 62)
    _post_event(client, 62, "assessed", "no_recovery")
    _post_event(client, 63, "assessed", "no_recovery")
    now = datetime.now(timezone.utc)
    with Session(engine) as session:
        device = session.get(Device, DEVICE_ID)
        device.last_seen = now - timedelta(seconds=901)
        session.commit()
    sent: list[dict[str, str]] = []
    for _ in range(2):  # Há mais entregas do que as que cabem num lote.
        run_worker_once(
            client.app.state.session_factory,
            sender=lambda _token, data: sent.append(data),
            now=now,
        )

    outbox = _outbox(engine)
    event = f"event:{DEVICE_ID}-12"
    assert outbox[f"{event}-60:detected"].status != "suppressed"
    assert outbox[f"{event}-60:assessed"].status != "suppressed"
    assert outbox[f"{event}-61:detected"].status == "suppressed"
    assert f"{event}-61:assessed" not in outbox
    assert outbox[f"{event}-62:detected"].status == "suppressed"
    above_limit = {
        data["event_id"].rsplit("-", 1)[1]: (data["type"], data["severity"])
        for data in sent
        if data.get("event_id", "").endswith(("-61", "-62", "-63"))
    }
    assert above_limit == {
        "62": ("possible_fall", "no_recovery"),
        "63": ("possible_fall", "no_recovery"),
    }
    assert [data["type"] for data in sent].count("device_offline") == 1


def test_update_overtaking_a_failed_alert_is_sent_as_the_alert(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)
    session_factory = client.app.state.session_factory

    def failing_sender(_token: str, _data: dict[str, str]) -> None:
        raise TransientFcmError("temporary network failure")

    _post_event(client, 1)
    run_worker_once(session_factory, sender=failing_sender)
    _post_event(client, 1, "assessed", "recovered")

    sent: list[dict[str, str]] = []
    # Primeiro só a atualização está pronta; mais tarde venceria a nova tentativa do alerta.
    for delay_s in (1, 10):
        run_worker_once(
            session_factory,
            sender=lambda _token, data: sent.append(data),
            now=datetime.now(timezone.utc) + timedelta(seconds=delay_s),
        )

    assert [(data["type"], data["severity"]) for data in sent] == [
        ("possible_fall", "recovered")
    ]
    assert {item.status for item in _outbox(engine).values()} == {"completed"}


def test_alert_and_update_of_the_same_batch_are_sent_in_order(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)
    _post_event(client, 1)
    _post_event(client, 1, "assessed", "no_recovery")

    sent: list[str] = []
    run_worker_once(
        client.app.state.session_factory,
        sender=lambda _token, data: sent.append(data["type"]),
    )

    assert sent == ["possible_fall", "severity_update"]


def test_unexpected_sender_error_is_retried_and_does_not_block_others(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)
    _post_event(client, 1)
    _post_event(client, 2)
    sent: list[str] = []

    def sender(_token: str, data: dict[str, str]) -> None:
        if data["event_id"].endswith("-1"):
            raise ValueError("unexpected")
        sent.append(data["event_id"])

    assert run_worker_once(client.app.state.session_factory, sender=sender) == (0, 2)

    assert sent == [f"{DEVICE_ID}-12-2"]
    with Session(engine) as session:
        statuses = session.scalars(select(NotificationDelivery.status)).all()
        assert sorted(statuses) == ["queued", "sent"]


def test_delivery_expires_and_retry_delay_is_capped(
    backend: tuple[TestClient, Engine],
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)
    _post_event(client, 1)
    session_factory = client.app.state.session_factory
    attempts: list[str] = []

    def failing_sender(token: str, _data: dict[str, str]) -> None:
        attempts.append(token)
        raise TransientFcmError("temporary network failure")

    now = datetime.now(timezone.utc)
    for _ in range(10):
        run_worker_once(session_factory, sender=failing_sender, now=now)
        with Session(engine) as session:
            next_attempt = session.scalar(select(NotificationDelivery)).next_attempt_at
        next_attempt = next_attempt.replace(tzinfo=timezone.utc)
        assert next_attempt - now <= timedelta(seconds=60)
        now = next_attempt

    run_worker_once(session_factory, sender=failing_sender, now=now + timedelta(days=1))

    assert len(attempts) == 10
    with Session(engine) as session:
        delivery = session.scalar(select(NotificationDelivery))
        assert (delivery.status, delivery.last_error) == ("failed", "expired")


def test_worker_loop_survives_a_failed_cycle(monkeypatch: pytest.MonkeyPatch) -> None:
    class StopLoop(BaseException):
        pass

    cycles: list[int] = []

    def run_once(*_args) -> None:
        cycles.append(1)
        if len(cycles) == 1:
            raise RuntimeError("database unavailable")
        raise StopLoop

    monkeypatch.setattr(notifications, "run_worker_once", run_once)
    monkeypatch.setattr(notifications.time, "sleep", lambda _seconds: None)

    with pytest.raises(StopLoop):
        notifications.run_worker_forever(session_factory=None)

    assert len(cycles) == 2


@pytest.mark.parametrize(
    ("data", "priority"),
    [
        ({"type": "possible_fall", "severity": "pending"}, "high"),
        ({"type": "severity_update", "severity": "no_recovery"}, "high"),
        ({"type": "severity_update", "severity": "recovered"}, "normal"),
        ({"type": "device_offline"}, "high"),
    ],
)
def test_fcm_android_priority(
    monkeypatch: pytest.MonkeyPatch, data: dict[str, str], priority: str
) -> None:
    sent = []
    monkeypatch.setattr(notifications, "_get_firebase_app", lambda: None)
    monkeypatch.setattr(
        notifications.messaging, "send", lambda message, app: sent.append(message)
    )

    notifications.send_fcm_message("fcm-device-token-0123456789", data)

    assert sent[0].android.priority == priority


def test_concurrent_duplicate_event_is_acknowledged(
    backend: tuple[TestClient, Engine], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, engine = backend
    _associate_caregiver_with_fcm_token(engine)
    _post_event(client, 1)
    original_get = Session.get
    missed: list[bool] = []

    def stale_get(self, entity, ident, *args, **kwargs):
        # A primeira consulta não vê o evento, como numa inserção concorrente.
        if entity is DeviceEvent and not missed:
            missed.append(True)
            return None
        return original_get(self, entity, ident, *args, **kwargs)

    monkeypatch.setattr(Session, "get", stale_get)

    response = _post_event(client, 1)

    assert response.status_code == 200
    assert response.json()["duplicate"] is True


@pytest.mark.parametrize("interval", [59, 3601])
def test_registration_rejects_heartbeat_interval_outside_device_range(
    backend: tuple[TestClient, Engine], interval: int
) -> None:
    _, engine = backend
    with Session(engine) as session, pytest.raises(ValueError):
        register_device(session, DEVICE_ID, "sala-01", "Sala", interval)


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


def test_unknown_payload_fields_are_kept(backend: tuple[TestClient, Engine]) -> None:
    client, engine = backend
    headers = {
        "Authorization": f"Bearer {DEVICE_TOKEN}",
        "Content-Type": "application/json",
    }
    event = event_payload() | {"future": {"a": [1, 2]}, "not_a_number": float("nan")}

    # O json da biblioteca padrão escreve NaN, que o PostgreSQL não aceita em JSON.
    response = client.post("/v1/events", content=json.dumps(event), headers=headers)
    heartbeat = client.post(
        "/v1/heartbeat", json=heartbeat_payload() | {"future": "x"}, headers=headers
    )

    assert response.status_code == heartbeat.status_code == 200
    with Session(engine) as session:
        stored = session.scalar(select(DeviceEvent)).payload
        assert stored == event | {"not_a_number": None}
        assert session.get(Device, DEVICE_ID).last_heartbeat["future"] == "x"


def test_caregiver_name_follows_the_token_but_is_never_erased(
    backend: tuple[TestClient, Engine],
) -> None:
    _, engine = backend
    claims: dict = {"uid": "named-user", "email": "caregiver@example.test"}
    app = create_app(engine=engine, caregiver_token_verifier=lambda _token: claims)
    with TestClient(app) as client:

        def stored_name() -> str | None:
            response = client.get(
                "/v1/caregivers/me", headers={"Authorization": "Bearer x"}
            )
            assert response.status_code == 200
            with Session(engine) as session:
                name = session.get(Caregiver, "named-user").name
            assert response.json()["name"] == name
            return name

        assert stored_name() is None
        claims["name"] = "  Ana Silva "
        assert stored_name() == "Ana Silva"
        claims["name"] = "   "
        assert stored_name() == "Ana Silva"
        del claims["name"]
        assert stored_name() == "Ana Silva"
        claims["name"] = "x" * 300
        assert stored_name() == "x" * 128


@pytest.mark.parametrize("new_account_linked", [False, True])
def test_pending_alert_after_phone_changes_account(
    backend: tuple[TestClient, Engine], new_account_linked: bool
) -> None:
    client, engine = backend
    token_id = _associate_caregiver_with_fcm_token(engine)
    _post_event(client, 1)
    with Session(engine) as session:
        session.add(Caregiver(uid="other-user"))
        session.flush()
        if new_account_linked:
            session.add(CaregiverDevice(caregiver_uid="other-user", device_id=DEVICE_ID))
        session.get(CaregiverFcmToken, token_id).caregiver_uid = "other-user"
        session.commit()

    delivered: list[str] = []
    run_worker_once(
        sessionmaker(bind=engine, expire_on_commit=False),
        sender=lambda token, _data: delivered.append(token),
    )

    assert len(delivered) == (1 if new_account_linked else 0)
    with Session(engine) as session:
        delivery = session.scalar(select(NotificationDelivery))
        assert delivery.status == ("sent" if new_account_linked else "failed")
        assert delivery.last_error == (None if new_account_linked else "not_linked")
        assert session.scalar(select(NotificationOutbox)).status == "completed"
