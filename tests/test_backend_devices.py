"""Registering receivers from the app, and the model and firmware files it installs."""
import hashlib
import json
import struct
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.app import device_claims
from backend.app.alerts import list_alerts
from backend.app.artifacts import add_artifact, list_artifacts, read_firmware, read_model
from backend.app.database import Base
from backend.app.device_claims import activate_claim, hash_secret, release_device
from backend.app.link_caregiver import set_caregiver_device_link
from backend.app.main import create_app
from backend.app.models import (Artifact, ArtifactContent, Caregiver, CaregiverDevice, Device, DeviceClaim,
                                DeviceClaimAttempt, DeviceLabel, DeviceRoom)
from backend.app.notifications import run_worker_once
from backend.app.register_device import register_device
from tools import provision

DEVICE_ID = "wisentry-a0b1c2d3e4f5"
OTHER_DEVICE = "wisentry-0123456789ab"
LABEL = "0123456789abcdef01234567"
WRONG_LABEL = "ffffffffffffffffffffffff"
URL = "/v1/caregivers/me/devices"
ROOM_URL = f"{URL}/{DEVICE_ID}/room"
ROOM = json.loads((Path(__file__).resolve().parents[1] / "docs/room_description_example.json").read_text("utf-8"))


def label_proof(label: str = LABEL, device_id: str = DEVICE_ID) -> str:
    return hashlib.sha256(f"wisentry-label-v1:{device_id}:{label}".encode()).hexdigest()


class Backend:
    def __init__(self, client, engine):
        self.client, self.engine = client, engine

    def claim(self, who="ana", label=LABEL, device_id=DEVICE_ID, **fields):
        body = {"device_id": device_id, "room_id": "sala-01", "room_name": "Sala",
                "label_proof": label_proof(label, device_id), **fields}
        return self.client.post(URL, json=body, headers=caregiver(who))

    def token(self, who="ana", **arguments):
        response = self.claim(who, **arguments)
        assert response.status_code == 201, response.text
        return response.json()["device_token"]

    def heartbeat(self, token, device_id=DEVICE_ID):
        body = {"schema": 1, "device_id": device_id, "firmware": "0.4.0", "boot_count": 1, "uptime_s": 5,
                "reset_reason": "software", "state": "provisioning", "room_id": "sala-01", "rssi": -48,
                "wifi_channel": 36, "csi_rate_hz": 0, "model_id": "", "model_hash": "", "model_source": "none",
                "model_status": "none", "warnings": [], "pending_events": 0, "last_error": "", "free_heap": 90000}
        return self.client.post("/v1/heartbeat", json=body, headers={"Authorization": f"Bearer {token}"}).status_code

    def register(self, who="ana", **arguments):
        """Claim a receiver and let it use its token, as the app does."""
        token = self.token(who, **arguments)
        assert self.heartbeat(token) == 200
        return token

    def devices(self, who="ana"):
        return [item["device_id"] for item in self.client.get(URL, headers=caregiver(who)).json()]

    def session(self):
        return Session(self.engine)


def caregiver(who):
    return {"Authorization": f"Bearer id-token-{who}"}


@pytest.fixture
def backend():
    engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)

    def verify(token):
        if not token.startswith("id-token-"):
            raise HTTPException(status_code=401, detail="Invalid test identity token.")
        who = token.removeprefix("id-token-")
        return {"uid": who, "email": f"{who}@example.test"}

    Base.metadata.create_all(engine)
    with TestClient(create_app(engine=engine, caregiver_token_verifier=verify)) as client:
        yield Backend(client, engine)


# ------------------------------------------------------------------------------------------
# Claiming and activating
# ------------------------------------------------------------------------------------------

def test_claim_is_pending_until_the_receiver_uses_the_token(backend):
    token = backend.token()
    assert len(token) == 43 and backend.devices() == []
    with backend.session() as session:
        assert session.get(Device, DEVICE_ID) is None
        claim = session.scalar(select(DeviceClaim))
        assert claim.token_hash == hash_secret(token) and token not in str(vars(claim))

    assert backend.heartbeat(token) == 200
    assert backend.devices() == [DEVICE_ID]
    with backend.session() as session:
        device = session.get(Device, DEVICE_ID)
        assert (device.room_id, device.room_name, device.heartbeat_interval_s) == ("sala-01", "Sala", 60)
        assert session.scalar(select(func.count()).select_from(DeviceClaim)) == 0
    assert backend.heartbeat(token) == 200  # It stays the receiver's token.


def test_an_event_also_activates_a_claim(backend):
    token = backend.token()
    event = {"schema": 1, "device_id": DEVICE_ID, "event_id": f"{DEVICE_ID}-1-1", "stage": "detected",
             "type": "possible_fall", "severity": "pending", "age_ms": 10, "room_id": "x", "room_name": "x",
             "probability": 0.9, "model_id": "m", "model_hash": "h", "firmware": "f"}
    response = backend.client.post("/v1/events", json=event, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200 and backend.devices() == [DEVICE_ID]


def test_old_token_works_until_the_new_one_is_used(backend):
    old = backend.register()
    new = backend.token(room_name="Quarto")
    assert backend.heartbeat(old) == 200
    assert backend.heartbeat(new) == 200
    assert backend.heartbeat(old) == 401
    with backend.session() as session:
        assert session.get(Device, DEVICE_ID).room_name == "Quarto"


def test_expired_unknown_and_foreign_tokens_get_401(backend):
    token = backend.token()
    assert backend.heartbeat(token, OTHER_DEVICE) == 401
    assert backend.heartbeat("not-a-token") == 401
    with backend.session() as session:
        session.scalar(select(DeviceClaim)).expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        session.commit()
    assert backend.heartbeat(token) == 401 and backend.devices() == []


def test_a_new_claim_replaces_the_previous_one(backend):
    first, second = backend.token(), backend.token()
    assert backend.heartbeat(first) == 401
    assert backend.heartbeat(second) == 200


def test_only_the_caregiver_whose_token_is_used_is_linked(backend):
    ana, rui = backend.token("ana"), backend.token("rui")
    assert backend.heartbeat(rui) == 200
    assert (backend.devices("ana"), backend.devices("rui")) == ([], [DEVICE_ID])
    assert ana != rui


def test_a_second_caregiver_with_the_label_keeps_the_first(backend):
    backend.register("ana")
    backend.register("rui")
    assert backend.devices("ana") == backend.devices("rui") == [DEVICE_ID]


def test_parallel_requests_with_a_new_token_are_both_accepted(backend, monkeypatch):
    # The other request wins the race: this one finds no claim, but the token is now valid.
    token = backend.token()
    original = device_claims.activate_claim

    def lost_race(session, device_id, token_hash):
        with backend.session() as other:
            assert original(other, device_id, token_hash) is not None
        return None

    monkeypatch.setattr("backend.app.main.activate_claim", lost_race)
    assert backend.heartbeat(token) == 200


# ------------------------------------------------------------------------------------------
# Nobody can take over a receiver by knowing its device_id
# ------------------------------------------------------------------------------------------

def test_a_stranger_without_the_label_cannot_claim_a_registered_receiver(backend):
    token = backend.register("ana")
    assert backend.claim("eva", label=WRONG_LABEL).status_code == 403
    assert backend.heartbeat(token) == 200 and backend.devices("eva") == []


def test_a_claim_made_before_the_owner_registered_cannot_be_used_later(backend):
    stolen = backend.token("eva", label=WRONG_LABEL)  # The receiver was still free.
    token = backend.register("ana")
    assert backend.heartbeat(stolen) == 401
    assert backend.heartbeat(token) == 200 and backend.devices("eva") == []


def test_an_administrators_receiver_is_not_free(backend):
    with backend.session() as session:
        token = register_device(session, DEVICE_ID, "sala-01", "Sala")
    assert backend.claim("eva").status_code == 403
    assert backend.heartbeat(token) == 200


def test_the_only_caregiver_can_register_again_after_the_label_changed(backend):
    backend.register("ana")
    backend.register("ana", label=WRONG_LABEL)  # idf.py erase-flash makes a new label code.
    assert backend.claim("rui", label=LABEL).status_code == 403
    backend.register("rui", label=WRONG_LABEL)


def test_one_of_several_caregivers_needs_the_label(backend):
    token = backend.register("ana")
    with backend.session() as session:
        session.add(Caregiver(uid="rui"))
        session.commit()
        set_caregiver_device_link(session, "rui", DEVICE_ID)
    assert backend.claim("rui", label=WRONG_LABEL).status_code == 403
    assert backend.heartbeat(token) == 200


def test_released_receiver_can_be_claimed_by_anyone_once(backend):
    old = backend.register("ana")
    with backend.session() as session:
        release_device(session, DEVICE_ID)
    assert backend.heartbeat(old) == 401 and backend.devices("ana") == []
    backend.register("rui", label=WRONG_LABEL)
    assert backend.claim("ana", label=LABEL).status_code == 403
    with backend.session() as session, pytest.raises(ValueError):
        release_device(session, OTHER_DEVICE)


def test_the_app_computes_the_same_proof():
    # mobile/test/provisioning_client_test.dart expects this value.
    assert label_proof() == "5b634e932045a20789442f417969ed9423bc3fdb915bf6302c1039d80e04ab73"


def test_only_a_hash_of_the_proof_is_stored(backend):
    backend.register()
    with backend.session() as session:
        assert session.get(DeviceLabel, DEVICE_ID).proof_hash == hash_secret(label_proof())


def test_rate_limit_counts_refused_claims(backend):
    backend.register("ana")
    for _ in range(device_claims.MAX_CLAIMS_PER_HOUR):
        assert backend.claim("eva", label=WRONG_LABEL).status_code == 403
    limited = backend.claim("eva")
    assert limited.status_code == 429 and limited.headers["Retry-After"] == "3600"
    assert backend.claim("ana").status_code == 201  # Other caregivers are not affected.


@pytest.mark.parametrize("fields", [
    {"device_id": "wisentry-XYZ"}, {"room_id": "sala 1"}, {"room_id": "a" * 37}, {"room_name": ""},
    {"room_name": "á" * 25}, {"room_name": "a\nb"}, {"label_proof": "0" * 63}, {"label_proof": LABEL}])
def test_claims_follow_the_receivers_own_rules(backend, fields):
    assert backend.claim(**fields).status_code == 422


@pytest.mark.parametrize("method, url", [
    ("POST", URL), ("DELETE", f"{URL}/{DEVICE_ID}"), ("PATCH", f"{URL}/{DEVICE_ID}"), ("GET", "/v1/models"),
    ("GET", "/v1/firmware"), ("GET", "/v1/models/a/file"), ("GET", "/v1/firmware/a/file")])
def test_every_endpoint_needs_a_signed_in_caregiver(backend, method, url):
    body = {"device_id": DEVICE_ID, "room_id": "a", "room_name": "a", "label_proof": label_proof()}
    arguments = {} if method in ("GET", "DELETE") else {"json": body}
    assert backend.client.request(method, url, **arguments).status_code == 401
    wrong = {"Authorization": "Bearer wrong"}
    assert backend.client.request(method, url, headers=wrong, **arguments).status_code == 401


# ------------------------------------------------------------------------------------------
# Unlinking, renaming, cleaning up
# ------------------------------------------------------------------------------------------

def test_unlinking_one_caregiver_keeps_the_others_and_the_receiver(backend):
    backend.register("ana")
    token = backend.register("rui")
    assert backend.client.delete(f"{URL}/{DEVICE_ID}", headers=caregiver("ana")).status_code == 204
    assert (backend.devices("ana"), backend.devices("rui")) == ([], [DEVICE_ID])
    assert backend.client.delete(f"{URL}/{DEVICE_ID}", headers=caregiver("ana")).status_code == 404
    assert backend.heartbeat(token) == 200


def test_unlinking_also_cancels_a_pending_claim(backend):
    token = backend.token("ana")
    assert backend.client.delete(f"{URL}/{DEVICE_ID}", headers=caregiver("ana")).status_code == 404
    assert backend.heartbeat(token) == 401


def test_renaming_needs_a_link(backend):
    backend.register("ana")
    change = {"room_name": "Cozinha"}
    assert backend.client.patch(f"{URL}/{DEVICE_ID}", json=change, headers=caregiver("eva")).status_code == 404
    assert backend.client.patch(f"{URL}/{DEVICE_ID}", json=change, headers=caregiver("ana")).status_code == 204
    assert backend.client.get(URL, headers=caregiver("ana")).json()[0]["room_name"] == "Cozinha"
    empty = backend.client.patch(f"{URL}/{DEVICE_ID}", json={"room_name": ""}, headers=caregiver("ana"))
    assert empty.status_code == 422


def test_worker_deletes_expired_claims_and_old_attempts(backend):
    backend.token("ana")
    factory = lambda: Session(backend.engine, expire_on_commit=False)  # noqa: E731
    now = datetime.now(timezone.utc)

    def count(table):
        with backend.session() as session:
            return session.scalar(select(func.count()).select_from(table))

    run_worker_once(factory, now=now + timedelta(minutes=5))
    assert (count(DeviceClaim), count(DeviceClaimAttempt)) == (1, 1)
    run_worker_once(factory, now=now + timedelta(minutes=31))
    assert (count(DeviceClaim), count(DeviceClaimAttempt)) == (0, 1)
    run_worker_once(factory, now=now + timedelta(minutes=61))
    assert count(DeviceClaimAttempt) == 0


def test_activation_rechecks_the_expiry_at_that_moment(backend):
    token = backend.token()
    with backend.session() as session:
        later = datetime.now(timezone.utc) + device_claims.CLAIM_VALIDITY + timedelta(seconds=1)
        assert activate_claim(session, DEVICE_ID, hash_secret(token), now=later) is None
        assert session.scalar(select(func.count()).select_from(CaregiverDevice)) == 0


# ------------------------------------------------------------------------------------------
# Model and firmware files
# ------------------------------------------------------------------------------------------

def model_file(model_id="sala-01_v3", rooms=("sala-01",), payload=b"weights"):
    def section(kind, body):
        return struct.pack("<HHI", kind, 0, len(body)) + body + bytes(-len(body) % 4)

    identity = bytes([len(model_id)]) + model_id.encode()
    sections = [section(1, identity), section(2, json.dumps({"rooms": list(rooms)}).encode()), section(3, payload)]
    size = 32 + sum(map(len, sections)) + 32
    body = struct.pack("<4sHHIHH16x", b"WSMP", 1, 32, size, len(sections), 0) + b"".join(sections)
    return body + hashlib.sha256(body).digest()


def firmware_file(version="v1.4.0", project="wisentry_detector_ble", chip=0x17):
    data = bytearray(1024)
    data[0] = 0xE9
    struct.pack_into("<H", data, 12, chip)
    struct.pack_into("<I", data, 32, 0xABCD5432)
    data[32 + 16:32 + 16 + len(version)] = version.encode()
    data[32 + 48:32 + 48 + len(project)] = project.encode()
    return bytes(data)


def test_models_are_listed_and_downloaded(backend):
    data = model_file()
    with backend.session() as session:
        add_artifact(session, "model", data, notes="Melhor na sala")
    [item] = backend.client.get("/v1/models", headers=caregiver("ana")).json()
    digest = hashlib.sha256(data).hexdigest()
    assert (item["model_id"], item["sha256"], item["size"], item["rooms"], item["notes"]) == (
        "sala-01_v3", digest, len(data), ["sala-01"], "Melhor na sala")
    response = backend.client.get("/v1/models/sala-01_v3/file", headers=caregiver("ana"))
    assert response.content == data and response.headers["X-Content-SHA256"] == digest
    assert response.headers["Content-Disposition"] == 'attachment; filename="sala-01_v3.wsm"'


def test_firmwares_are_listed_and_downloaded(backend):
    data = firmware_file()
    with backend.session() as session:
        add_artifact(session, "firmware", data)
    [item] = backend.client.get("/v1/firmware", headers=caregiver("ana")).json()
    assert (item["version"], item["size"]) == ("v1.4.0", len(data))
    assert backend.client.get("/v1/firmware/v1.4.0/file", headers=caregiver("ana")).content == data


def test_missing_files_and_other_kinds_are_404(backend):
    with backend.session() as session:
        add_artifact(session, "model", model_file())
    for url in ("/v1/models/unknown/file", "/v1/firmware/sala-01_v3/file", "/v1/models/..%2F..%2Fsecret/file"):
        assert backend.client.get(url, headers=caregiver("ana")).status_code == 404


def test_a_file_published_before_script_006_is_hidden_until_it_is_published_again(backend):
    with backend.session() as session:
        add_artifact(session, "model", model_file())
        session.delete(session.get(ArtifactContent, ("model", "sala-01_v3")))
        session.commit()
        assert session.get(Artifact, ("model", "sala-01_v3")) is not None
    assert backend.client.get("/v1/models", headers=caregiver("ana")).json() == []
    assert backend.client.get("/v1/models/sala-01_v3/file", headers=caregiver("ana")).status_code == 404
    with backend.session() as session:
        add_artifact(session, "model", model_file())
    assert backend.client.get("/v1/models/sala-01_v3/file", headers=caregiver("ana")).content == model_file()


def test_a_refused_file_leaves_nothing_behind(backend):
    with backend.session() as session:
        with pytest.raises(ValueError):
            add_artifact(session, "model", model_file() + b"extra")
        assert list_artifacts(session, "model") == []
        assert session.scalar(select(func.count()).select_from(ArtifactContent)) == 0


def test_the_largest_firmware_the_receiver_accepts_is_kept_whole(backend):
    data = firmware_file() + bytes(range(256)) * ((0x1C0000 - 1024) // 256)
    assert len(data) == 0x1C0000
    with backend.session() as session:
        add_artifact(session, "firmware", data)
        with pytest.raises(ValueError, match="larger"):
            add_artifact(session, "firmware", data + b"x")
    assert backend.client.get("/v1/firmware/v1.4.0/file", headers=caregiver("ana")).content == data


def test_replacing_a_file_must_be_explicit(backend):
    with backend.session() as session:
        add_artifact(session, "model", model_file())
        add_artifact(session, "model", model_file())  # The same content again is fine.
        with pytest.raises(ValueError, match="--replace"):
            add_artifact(session, "model", model_file(payload=b"other"))
        add_artifact(session, "model", model_file(payload=b"other"), replace=True)
    assert len(backend.client.get("/v1/models", headers=caregiver("ana")).json()) == 1
    downloaded = backend.client.get("/v1/models/sala-01_v3/file", headers=caregiver("ana")).content
    assert downloaded == model_file(payload=b"other")


@pytest.mark.parametrize("check, pc_check, data", [
    (read_model, provision.check_model, b"too short"),
    (read_model, provision.check_model, model_file()[:-1] + b"x"),
    (read_model, provision.check_model, model_file() + b"extra"),
    (read_firmware, provision.check_firmware, b"\xe9" * 40),
    (read_firmware, provision.check_firmware, firmware_file(project="wisentry_collector")),
    (read_firmware, provision.check_firmware, firmware_file(chip=0x0D))])
def test_bad_files_are_refused_like_the_pc_tool_does(check, pc_check, data):
    with pytest.raises(ValueError):
        check(data)
    with pytest.raises(ValueError):
        pc_check(data)


def test_good_files_are_accepted_by_both():
    model, firmware = model_file(), firmware_file()
    provision.check_model(model)
    assert read_model(model).name == "sala-01_v3"
    assert read_firmware(firmware).name == provision.check_firmware(firmware) == "v1.4.0"
    shipped = read_model((provision.ROOT / "firmware/components/detector_app/model/default_model.wsm").read_bytes())
    # The shipped package was exported before the rooms got English names (2026-12-12), and a
    # package cannot be edited (SHA-256 trailer), so it still carries the old names; the backend
    # reads them as today's.
    assert shipped.metadata["rooms"] == ["academy_3", "cozinha_mateus", "sala_hugo", "sala_rodrigo"]
    assert shipped.rooms == ["academy_3", "kitchen_mateus", "room_hugo", "room_rodrigo"]


def test_a_name_can_never_be_a_path():
    with pytest.raises(ValueError, match="unsupported name"):
        read_model(model_file(model_id="../secret"))


# ------------------------------------------------------------------------------------------
# Room description
# ------------------------------------------------------------------------------------------

def read_room(backend, who="ana"):
    return backend.client.get(ROOM_URL, headers=caregiver(who))


def write_room(backend, body, who="ana"):
    return backend.client.put(ROOM_URL, json=body, headers=caregiver(who))


def test_a_caregiver_describes_the_room(backend):
    backend.register()
    assert read_room(backend).json() == {"description": None, "updated_at": None}

    response = write_room(backend, ROOM)
    assert response.status_code == 200 and response.json()["description"] == ROOM
    first = read_room(backend).json()
    assert first["description"] == ROOM and first["updated_at"]

    smaller = ROOM | {"ceiling": None, "walls": None, "furniture": [], "fall_area": None}
    assert write_room(backend, smaller).status_code == 200
    second = read_room(backend).json()
    assert second["description"] == smaller and second["updated_at"] >= first["updated_at"]


def test_only_linked_caregivers_see_or_change_the_room(backend):
    backend.register()
    assert write_room(backend, ROOM).status_code == 200
    assert read_room(backend, "bruno").status_code == write_room(backend, ROOM, "bruno").status_code == 404
    assert backend.client.get(ROOM_URL).status_code == backend.client.put(ROOM_URL, json=ROOM).status_code == 401
    assert backend.client.get(ROOM_URL.replace(DEVICE_ID, OTHER_DEVICE), headers=caregiver("ana")).status_code == 404


@pytest.mark.parametrize("change, message", [
    ({"size": [0, 4]}, "room.size"),
    ({"size": [5]}, "room.size"),
    ({"schema": 1}, "schema must be 2"),
    ({"kind": "sala"}, "room.kind"),
    ({"extra": 1}, "unknown field 'extra'"),
    ({"receiver": None}, "room.setups.main.receiver"),
    ({"receiver": {"x": 9, "y": 1, "height": 1, "on": "chair"}}, "receiver.x"),
    ({"receiver": {"x": None, "y": 1, "height": None, "on": "chair"}}, "not measured: receiver.x, receiver.height"),
    ({"emitter": {"x": 1, "y": 1, "height": 5, "on": "chair"}}, "emitter.height"),
    ({"emitter": {"x": 10 ** 400, "y": 1, "height": 1, "on": "chair"}}, "emitter.x"),
    ({"note": "x" * 201}, "room.note"),
    ({"note": "a\u0000b"}, "room.note"),
    ({"furniture": [ROOM["furniture"][0]] * 41}, "at most 40"),
])
def test_wrong_descriptions_are_refused_and_nothing_changes(backend, change, message):
    backend.register()
    write_room(backend, ROOM)
    response = write_room(backend, ROOM | change)
    assert response.status_code == 422 and message in response.json()["detail"]
    assert read_room(backend).json()["description"] == ROOM


@pytest.mark.parametrize("body", ["null", "[]", "3", "{}", '{"size": [NaN, 4]}', '"text"'])
def test_bodies_that_are_not_a_description_are_refused(backend, body):
    backend.register()
    response = backend.client.put(ROOM_URL, content=body,
                                  headers=caregiver("ana") | {"Content-Type": "application/json"})
    assert response.status_code == 422
    assert read_room(backend).json()["description"] is None


def test_a_missing_field_is_reported(backend):
    backend.register()
    for name in ROOM:
        response = write_room(backend, {key: value for key, value in ROOM.items() if key != name})
        assert response.status_code == 422, name


def test_the_room_is_deleted_with_the_last_caregiver(backend):
    backend.register("ana")
    backend.register("bruno")
    write_room(backend, ROOM)
    assert backend.client.delete(f"{URL}/{DEVICE_ID}", headers=caregiver("ana")).status_code == 204
    assert read_room(backend, "bruno").json()["description"] == ROOM  # Someone still uses it.

    assert backend.client.delete(f"{URL}/{DEVICE_ID}", headers=caregiver("bruno")).status_code == 204
    backend.register("carla")
    assert read_room(backend, "carla").json()["description"] is None


@pytest.mark.parametrize("how", ["release", "administrator unlink"])
def test_the_room_is_deleted_by_the_administrator_commands(backend, how):
    backend.register()
    write_room(backend, ROOM)
    with backend.session() as session:
        if how == "release":
            release_device(session, DEVICE_ID)
        else:
            set_caregiver_device_link(session, "ana", DEVICE_ID, linked=False)
        assert session.get(DeviceRoom, DEVICE_ID) is None


# ------------------------------------------------------------------------------------------
# Alert history
# ------------------------------------------------------------------------------------------

def send_event(backend, token, sequence, stage="detected", severity="pending", age_ms=0, device_id=DEVICE_ID):
    event = {"schema": 1, "device_id": device_id, "event_id": f"{device_id}-1-{sequence}", "stage": stage,
             "type": "possible_fall", "severity": severity, "age_ms": age_ms, "room_id": "x", "room_name": "x",
             "probability": 0.9, "model_id": "m", "model_hash": "h", "firmware": "f"}
    response = backend.client.post("/v1/events", json=event, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200, response.text


def alerts(backend, who="ana"):
    response = backend.client.get("/v1/caregivers/me/alerts", headers=caregiver(who))
    assert response.status_code == 200, response.text
    return response.json()


def test_the_history_joins_both_stages_of_a_fall_and_starts_with_the_newest(backend):
    token = backend.register()
    send_event(backend, token, 1, age_ms=60_000)
    send_event(backend, token, 1, "assessed", "no_recovery", age_ms=60_000)
    send_event(backend, token, 2)
    send_event(backend, token, 3, "assessed", "recovered", age_ms=120_000)  # Its first stage was lost.

    history = alerts(backend)
    assert [(item["event_id"][-1], item["severity"]) for item in history] == [
        ("2", "pending"), ("1", "no_recovery"), ("3", "recovered")]
    assert history[0] == {"event_id": f"{DEVICE_ID}-1-2", "device_id": DEVICE_ID, "room_id": "sala-01",
                          "room_name": "Sala", "occurred_at": history[0]["occurred_at"], "severity": "pending"}
    occurred = datetime.fromisoformat(history[1]["occurred_at"])
    assert timedelta(seconds=59) < datetime.now(timezone.utc) - occurred < timedelta(seconds=70)


def test_the_history_shows_the_current_room_name(backend):
    token = backend.register()
    send_event(backend, token, 1)
    backend.client.patch(f"{URL}/{DEVICE_ID}", json={"room_name": "Quarto"}, headers=caregiver("ana"))
    assert alerts(backend)[0]["room_name"] == "Quarto"


def test_the_history_never_shows_falls_of_other_people(backend):
    token = backend.register("ana")
    send_event(backend, token, 1)
    assert len(alerts(backend)) == 1 and alerts(backend, "bruno") == []

    # The receiver changes hands: the new family starts with an empty history.
    with backend.session() as session:
        release_device(session, DEVICE_ID)
    token = backend.register("bruno")
    assert alerts(backend, "bruno") == [] and alerts(backend) == []
    send_event(backend, token, 2)
    assert [item["event_id"][-1] for item in alerts(backend, "bruno")] == ["2"]


def test_the_history_is_limited_to_the_newest_falls(backend):
    token = backend.register()
    for sequence in range(1, 6):
        send_event(backend, token, sequence, age_ms=60_000 - sequence * 1000)
    with backend.session() as session:
        newest = list_alerts(session, "ana", limit=2)
    assert [item.event_id[-1] for item in newest] == ["5", "4"]


def test_the_history_needs_a_caregiver(backend):
    assert backend.client.get("/v1/caregivers/me/alerts").status_code == 401


# ------------------------------------------------------------------------------------------
# Caregivers of a receiver
# ------------------------------------------------------------------------------------------

def set_phone(backend, who, phone):
    return backend.client.patch("/v1/caregivers/me", json={"phone": phone}, headers=caregiver(who))


def test_a_caregiver_writes_and_clears_their_own_phone(backend):
    response = set_phone(backend, "ana", " +351 912 345 678 ")
    assert response.status_code == 200 and response.json()["phone"] == "+351 912 345 678"
    assert backend.client.get("/v1/caregivers/me", headers=caregiver("ana")).json()["phone"] == "+351 912 345 678"
    for empty in ("", None):
        assert set_phone(backend, "ana", "912345678").status_code == 200
        assert set_phone(backend, "ana", empty).json()["phone"] is None


@pytest.mark.parametrize("phone", ["abc", "12345", "+351 912 345 678 999 999 99", "912345678; drop"])
def test_something_that_is_not_a_phone_is_refused(backend, phone):
    assert set_phone(backend, "ana", phone).status_code == 422


def test_each_caregiver_sees_the_others_of_the_same_receiver_but_not_their_email(backend):
    backend.register("ana")
    backend.register("bruno")
    set_phone(backend, "bruno", "912345678")
    # Carla has another receiver: neither her name nor her phone may appear.
    set_phone(backend, "carla", "934567890")
    with backend.session() as session:
        session.get(Caregiver, "bruno").name = "Bruno"
        session.commit()

    ana = backend.client.get(URL, headers=caregiver("ana")).json()
    assert ana[0]["other_caregivers"] == [{"name": "Bruno", "phone": "912345678"}]
    bruno = backend.client.get(URL, headers=caregiver("bruno")).json()
    assert bruno[0]["other_caregivers"] == [{"name": None, "phone": None}]
    assert "example.test" not in str(ana) + str(bruno)


def test_a_single_caregiver_has_no_one_else(backend):
    backend.register("ana")
    assert backend.client.get(URL, headers=caregiver("ana")).json()[0]["other_caregivers"] == []
