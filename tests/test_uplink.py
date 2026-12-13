"""Backend contract tests (docs/backend_api.md).

- The pure-C message code of the receiver (firmware/components/detector_app/uplink) is compiled and checked:
  JSON bodies, status classification, retry delays, heartbeat response, queue policy.
- tools/mock_backend.py is checked against the same contract, including bodies produced
  by the C code.
"""
import ctypes
import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

import c_build

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import mock_backend  # noqa: E402

SOURCES = ("firmware/components/detector_app/uplink/uplink_messages.c",
           "firmware/components/detector_app/uplink/uplink_queue.c",
           "firmware/components/provisioning/config_rules.c")
EXPORTS = ("uplink_format_event_id", "uplink_format_event", "uplink_format_heartbeat", "uplink_classify",
           "uplink_retry_delay_ms", "uplink_parse_heartbeat_interval", "uplink_queue_init", "uplink_queue_push",
           "uplink_queue_front", "uplink_queue_pop", "uplink_entry_age_ms", "config_valid_ssid",
           "config_valid_password", "config_valid_backend_url", "config_valid_token", "config_valid_room_id",
           "config_valid_room_name", "config_next_boot_count")
TOKEN = "dev-token-0123456789"
DEVICE = "wisentry-a0b1c2d3e4f5"


class EventFields(ctypes.Structure):
    _fields_ = [("device_id", ctypes.c_char_p), ("boot", ctypes.c_uint32), ("sequence", ctypes.c_uint32),
                ("stage", ctypes.c_int), ("severity", ctypes.c_int), ("age_ms", ctypes.c_uint32),
                ("room_id", ctypes.c_char_p), ("room_name", ctypes.c_char_p),
                ("probability_permille", ctypes.c_uint16), ("model_id", ctypes.c_char_p),
                ("model_hash", ctypes.c_char_p), ("firmware", ctypes.c_char_p)]


class HeartbeatFields(ctypes.Structure):
    _fields_ = [("device_id", ctypes.c_char_p), ("firmware", ctypes.c_char_p), ("boot_count", ctypes.c_uint32),
                ("uptime_s", ctypes.c_uint32), ("reset_reason", ctypes.c_char_p), ("state", ctypes.c_char_p),
                ("room_id", ctypes.c_char_p), ("rssi", ctypes.c_int8), ("wifi_channel", ctypes.c_uint8),
                ("csi_rate_dhz", ctypes.c_uint16), ("model_id", ctypes.c_char_p), ("model_hash", ctypes.c_char_p),
                ("model_source", ctypes.c_char_p), ("model_status", ctypes.c_char_p),
                ("warnings", ctypes.c_uint32), ("pending_events", ctypes.c_uint32),
                ("last_error", ctypes.c_char_p), ("free_heap", ctypes.c_uint32)]


class Entry(ctypes.Structure):
    _fields_ = [("stage", ctypes.c_uint8), ("severity", ctypes.c_uint8), ("probability_permille", ctypes.c_uint16),
                ("boot", ctypes.c_uint32), ("sequence", ctypes.c_uint32), ("detected_us", ctypes.c_int64),
                ("age_offset_ms", ctypes.c_uint32), ("attempts", ctypes.c_uint32),
                ("next_attempt_us", ctypes.c_int64), ("nvs_slot", ctypes.c_int8)]


class Queue(ctypes.Structure):
    _fields_ = [("entries", Entry * 16), ("count", ctypes.c_uint8), ("evicted", ctypes.c_uint32)]


@pytest.fixture(scope="module")
def lib():
    if not c_build.available():
        pytest.skip(c_build.SKIP_REASON)
    library = ctypes.CDLL(str(c_build.build_library("uplink", SOURCES, EXPORTS,
                                                    ("firmware/components/detector_app/uplink",
                                                     "firmware/components/provisioning"))))
    library.uplink_format_event.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(EventFields)]
    library.uplink_format_heartbeat.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(HeartbeatFields)]
    library.uplink_format_event_id.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_uint32,
                                               ctypes.c_uint32]
    library.uplink_format_event_id.restype = ctypes.c_size_t
    library.uplink_classify.argtypes = [ctypes.c_int]
    library.uplink_retry_delay_ms.argtypes = [ctypes.c_int, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32]
    library.uplink_retry_delay_ms.restype = ctypes.c_uint32
    library.uplink_parse_heartbeat_interval.argtypes = [ctypes.c_char_p, ctypes.c_size_t]
    library.uplink_parse_heartbeat_interval.restype = ctypes.c_uint32
    library.uplink_queue_init.argtypes = [ctypes.POINTER(Queue)]
    library.uplink_queue_push.argtypes = [ctypes.POINTER(Queue), ctypes.POINTER(Entry), ctypes.POINTER(Entry)]
    library.uplink_queue_push.restype = ctypes.c_bool
    library.uplink_queue_front.argtypes = [ctypes.POINTER(Queue)]
    library.uplink_queue_front.restype = ctypes.POINTER(Entry)
    library.uplink_queue_pop.argtypes = [ctypes.POINTER(Queue)]
    library.uplink_entry_age_ms.argtypes = [ctypes.POINTER(Entry), ctypes.c_int64]
    library.uplink_entry_age_ms.restype = ctypes.c_uint32
    for name in ("ssid", "password", "token", "room_id", "room_name"):
        function = getattr(library, f"config_valid_{name}")
        function.argtypes, function.restype = [ctypes.c_char_p], ctypes.c_bool
    library.config_valid_backend_url.argtypes = [ctypes.c_char_p, ctypes.c_bool]
    library.config_valid_backend_url.restype = ctypes.c_bool
    library.config_next_boot_count.argtypes = [ctypes.c_bool, ctypes.c_uint32, ctypes.c_uint32]
    library.config_next_boot_count.restype = ctypes.c_uint32
    return library


def event_body(lib, stage=0, severity=0, room_name="Sala de estar", capacity=1024, **overrides):
    values = dict(device_id=DEVICE.encode(), boot=12, sequence=3, stage=stage, severity=severity, age_ms=840,
                  room_id=b"sala-01", room_name=room_name.encode("utf-8"), probability_permille=910,
                  model_id=b"global_v1", model_hash=b"3fa2c1d4e5f60718", firmware=b"0.4.0")
    values.update(overrides)
    out = ctypes.create_string_buffer(capacity)
    length = lib.uplink_format_event(out, capacity, ctypes.byref(EventFields(**values)))
    return length, out.raw[:max(length, 0)]


def heartbeat_body(lib, **overrides):
    values = dict(device_id=DEVICE.encode(), firmware=b"0.4.0", boot_count=12, uptime_s=3600,
                  reset_reason=b"power_on", state=b"detecting", room_id=b"sala-01", rssi=-48, wifi_channel=36,
                  csi_rate_dhz=996, model_id=b"global_v1", model_hash=b"3fa2c1d4e5f60718", model_source=b"default",
                  model_status=b"ok", warnings=0b1001, pending_events=2, last_error=b"http_503", free_heap=123456)
    values.update(overrides)
    out = ctypes.create_string_buffer(1024)
    length = lib.uplink_format_heartbeat(out, 1024, ctypes.byref(HeartbeatFields(**values)))
    return length, out.raw[:max(length, 0)]


# --------------------------------------------------------------------------------------
# Messages
# --------------------------------------------------------------------------------------

def test_event_body_matches_the_contract(lib):
    length, body = event_body(lib)
    payload = json.loads(body)
    assert length == len(body) <= 1024
    assert list(payload) == list(mock_backend.EVENT_FIELDS)        # Contract order and fields.
    assert payload["event_id"] == f"{DEVICE}-12-3" and payload["stage"] == "detected"
    assert payload["severity"] == "pending" and payload["probability"] == 0.91 and payload["age_ms"] == 840
    assert mock_backend.validate_event(payload) == []

    for severity, name in ((1, "unknown"), (2, "recovered"), (3, "no_recovery")):
        assessed = json.loads(event_body(lib, stage=1, severity=severity)[1])
        assert (assessed["stage"], assessed["severity"]) == ("assessed", name)
        assert mock_backend.validate_event(assessed) == []
    assert json.loads(event_body(lib, probability_permille=1000)[1])["probability"] == 1.0
    assert json.loads(event_body(lib, probability_permille=5)[1])["probability"] == 0.005


def test_event_body_escapes_room_names(lib):
    tricky = 'Sala "grande" \\ 2.Âº andar\nÃ§Ã£o\t\x01'
    payload = json.loads(event_body(lib, room_name=tricky)[1].decode("utf-8"))
    assert payload["room_name"] == tricky


def test_bodies_report_overflow_instead_of_truncating(lib):
    assert event_body(lib, capacity=40)[0] == -1
    full = event_body(lib)[0]
    assert event_body(lib, capacity=full + 1)[0] == full
    assert event_body(lib, capacity=full)[0] == -1
    out = ctypes.create_string_buffer(8)
    assert lib.uplink_format_event_id(out, 8, DEVICE.encode(), 1, 2) == 0


def test_heartbeat_body_matches_the_contract(lib):
    length, body = heartbeat_body(lib)
    payload = json.loads(body)
    assert list(payload) == list(mock_backend.HEARTBEAT_FIELDS)
    assert payload["warnings"] == ["channel_mismatch", "queue_full"] and payload["csi_rate_hz"] == 99.6
    assert payload["rssi"] == -48 and payload["last_error"] == "http_503"
    assert mock_backend.validate_heartbeat(payload) == []
    assert json.loads(heartbeat_body(lib, warnings=0, model_id=b"", model_source=b"none",
                                     model_status=b"none", state=b"no_model")[1])["warnings"] == []


def test_status_classification_and_retry_delays(lib):
    delivered, retry, auth, drop = 0, 1, 2, 3
    table = {200: delivered, 201: delivered, 204: delivered, 401: auth, 403: auth, 408: retry, 429: retry,
             500: retry, 503: retry, 400: drop, 404: drop, 409: drop, 413: drop, 422: drop, 0: retry, -1: retry}
    assert {status: lib.uplink_classify(status) for status in table} == table

    for attempt, base in ((1, 2000), (2, 4000), (3, 8000), (8, 256000), (9, 300000), (40, 300000)):
        delays = [lib.uplink_retry_delay_ms(retry, attempt, 0, r) for r in range(0, 41)]
        assert min(delays) == base * 80 // 100 and max(delays) == base * 120 // 100
    assert lib.uplink_retry_delay_ms(retry, 1, 5, 7) == 5000                # Retry-After honoured...
    assert lib.uplink_retry_delay_ms(retry, 1, 100000, 7) == 300000         # ...up to 300 s.
    assert lib.uplink_retry_delay_ms(auth, 3, 0, 0) == 900000               # 15 minutes.
    assert lib.uplink_retry_delay_ms(drop, 1, 0, 0) == 0


def test_heartbeat_interval_response(lib):
    cases = {b'{"heartbeat_interval_s": 120}': 120, b'{"heartbeat_interval_s":5}': 60,
             b'{"x":1,"heartbeat_interval_s" :\n 9999}': 3600, b'{}': 0, b'{"heartbeat_interval_s": "60"}': 0,
             b'{"heartbeat_interval_s": 12345678}': 0, b'': 0}
    for body, expected in cases.items():
        assert lib.uplink_parse_heartbeat_interval(body, len(body)) == expected, body


def test_configuration_rules_follow_the_provisioning_contract(lib):
    url = lib.config_valid_backend_url
    assert url(b"https://api.example.com", False) and url(b"https://api.example.com:8443/wisentry", False)
    assert not url(b"https://api.example.com/", False)              # No trailing slash.
    assert not url(b"http://192.168.1.20:8080", False) and url(b"http://192.168.1.20:8080", True)
    assert not url(b"ftp://x", True) and not url(b"https://", False) and not url(b"https:///path", False)
    assert not url(b"https://a b.com", False) and not url(b"https://x.com?q=1", False)
    assert not url(b"https://" + b"a" * 121, False) and url(b"https://" + b"a" * 120, False)

    assert lib.config_valid_token(b"0123456789abcdef") and not lib.config_valid_token(b"0123456789abcde")
    assert not lib.config_valid_token(b"0123456789 abcdef") and not lib.config_valid_token(b'0123456789"abcdef')
    assert lib.config_valid_room_id(b"sala-01_a.b") and not lib.config_valid_room_id(b"sala 01")
    assert not lib.config_valid_room_id(b"") and not lib.config_valid_room_id(b"a" * 37)
    assert lib.config_valid_room_name("Sala de estar ção".encode()) and not lib.config_valid_room_name(b"a\nb")
    assert lib.config_valid_ssid(b"x" * 32) and not lib.config_valid_ssid(b"x" * 33) and not lib.config_valid_ssid(b"")
    assert lib.config_valid_password(b"12345678") and not lib.config_valid_password(b"1234567")
    assert lib.config_valid_password(b"p" * 64) and not lib.config_valid_password(b"p" * 65)


# --------------------------------------------------------------------------------------
# Queue
# --------------------------------------------------------------------------------------

def test_queue_keeps_order_and_evicts_assessed_first(lib):
    queue = Queue()
    lib.uplink_queue_init(ctypes.byref(queue))
    evicted = Entry()
    for sequence in range(1, 17):              # Fill with alternating detected/assessed.
        entry = Entry(stage=sequence % 2 == 0, sequence=sequence, nvs_slot=-1)
        assert not lib.uplink_queue_push(ctypes.byref(queue), ctypes.byref(entry), ctypes.byref(evicted))
    assert queue.count == 16
    # Full: the oldest assessed (sequence 2) goes first.
    assert lib.uplink_queue_push(ctypes.byref(queue), ctypes.byref(Entry(sequence=17)), ctypes.byref(evicted))
    assert evicted.sequence == 2 and queue.evicted == 1
    assert [queue.entries[i].sequence for i in range(16)][:3] == [1, 3, 4]
    assert lib.uplink_queue_front(ctypes.byref(queue)).contents.sequence == 1
    lib.uplink_queue_pop(ctypes.byref(queue))
    assert lib.uplink_queue_front(ctypes.byref(queue)).contents.sequence == 3 and queue.count == 15

    # Only detected messages: the oldest one is evicted.
    lib.uplink_queue_init(ctypes.byref(queue))
    for sequence in range(1, 18):
        lib.uplink_queue_push(ctypes.byref(queue), ctypes.byref(Entry(sequence=sequence)), ctypes.byref(evicted))
    assert evicted.sequence == 1 and queue.entries[0].sequence == 2 and queue.entries[15].sequence == 17


def test_entry_age_counts_time_before_a_reboot(lib):
    entry = Entry(detected_us=5_000_000, age_offset_ms=1500)
    assert lib.uplink_entry_age_ms(ctypes.byref(entry), 7_250_000) == 2250 + 1500
    assert lib.uplink_entry_age_ms(ctypes.byref(entry), 1_000_000) == 1500


# --------------------------------------------------------------------------------------
# Mock backend
# --------------------------------------------------------------------------------------

@pytest.fixture
def server():
    backend = mock_backend.MockBackend(TOKEN, heartbeat_interval=120, echo=lambda *_: None)
    httpd = mock_backend.serve(backend, host="127.0.0.1", port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield backend, f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def post(url, payload, token=TOKEN):
    data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    request = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read() or b"{}"), dict(response.headers)
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"{}"), dict(error.headers)


def sample_event(stage="detected", severity="pending", event_id=f"{DEVICE}-1-1"):
    return {"schema": 1, "device_id": DEVICE, "event_id": event_id, "stage": stage, "type": "possible_fall",
            "severity": severity, "age_ms": 1500, "room_id": "sala-01", "room_name": "Sala", "probability": 0.5,
            "model_id": "m", "model_hash": "00" * 8, "firmware": "0.4.0"}


def test_mock_backend_follows_the_contract(server):
    backend, url = server
    assert post(f"{url}/v1/events", sample_event())[0] == 201
    assert post(f"{url}/v1/events", sample_event())[:2] == (200, {"duplicate": True})   # Idempotent.
    assert post(f"{url}/v1/events", sample_event("assessed", "no_recovery"))[0] == 201
    assert [p["type"] for p in backend.pushes] == ["possible_fall", "severity_update"]
    stored = backend.events[(f"{DEVICE}-1-1", "detected")]
    assert stored["occurred_at"].endswith("Z")

    # An assessed message whose detected message never arrived creates the event.
    assert post(f"{url}/v1/events", sample_event("assessed", "recovered", f"{DEVICE}-1-2"))[0] == 201
    assert backend.pushes[-1]["type"] == "possible_fall" and backend.pushes[-1]["severity"] == "recovered"

    assert post(f"{url}/v1/events", sample_event(), token="wrong")[0] == 401
    broken = sample_event()
    del broken["age_ms"]
    assert post(f"{url}/v1/events", broken)[0] == 400
    assert post(f"{url}/v1/events", sample_event("detected", "recovered"))[0] == 400
    assert post(f"{url}/v1/events", b"not json")[0] == 400
    assert post(f"{url}/v1/unknown", sample_event())[0] == 404


def test_mock_backend_failure_injection(server):
    backend, url = server
    backend.fail_status, backend.fail_count, backend.retry_after = 503, 2, 7
    first = post(f"{url}/v1/events", sample_event())
    assert first[0] == 503 and first[2].get("Retry-After") == "7"
    assert post(f"{url}/v1/events", sample_event())[0] == 503
    assert post(f"{url}/v1/events", sample_event())[0] == 201


def test_mock_backend_accepts_the_firmware_bodies(lib, server):
    backend, url = server
    assert post(f"{url}/v1/events", event_body(lib)[1])[0] == 201
    assert post(f"{url}/v1/events", event_body(lib, stage=1, severity=3)[1])[0] == 201
    status, response, _ = post(f"{url}/v1/heartbeat", heartbeat_body(lib)[1])
    assert (status, response) == (200, {"heartbeat_interval_s": 120})
    assert lib.uplink_parse_heartbeat_interval(json.dumps(response).encode(), len(json.dumps(response))) == 120
    assert len(backend.heartbeats) == 1 and backend.pushes[-1]["type"] == "severity_update"


def test_boot_count_continues_or_starts_at_a_random_value(lib):
    next_count = lib.config_next_boot_count
    assert next_count(True, 12, 999) == 13
    assert next_count(True, 0, 999) == 1
    # Nothing stored (first boot or erased NVS): the random value decides, within 1..2^31-1.
    assert next_count(False, 0, 999) == 1000
    for random_value in (0, 0x7FFFFFFE, 0x7FFFFFFF, 0xFFFFFFFF):
        assert 1 <= next_count(False, 0, random_value) <= 0x7FFFFFFF
    assert 1 <= next_count(True, 0xFFFFFFFF, 5) <= 0x7FFFFFFF  # No wrap to 0.
