import hashlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.app.main import create_app
from backend.app.models import Device, DeviceEvent
from backend.app.register_device import register_device


DEVICE_ID = "wisentry-a0b1c2d3e4f5"
DEVICE_TOKEN = "test-device-token"


@pytest.fixture
def backend() -> tuple[TestClient, Engine]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    app = create_app(engine=engine)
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
