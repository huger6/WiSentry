"""Setup messages (docs/provisioning.md).

- The pure-C code of firmware/components/provisioning runs against a fake device
  (tests/c/provisioning_harness.c), driven by the PC tool's own client (tools/provision.py).
- The C header and the app's Dart constants are checked against provisioning_spec.json.
- docs/provisioning_golden_vectors.json holds exact messages that C, Python and Dart share.
"""
import ctypes
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

import pytest

import c_build

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import provision  # noqa: E402

SPEC = json.loads((ROOT / "provisioning_spec.json").read_text(encoding="utf-8"))
VECTORS = json.loads((ROOT / "docs/provisioning_golden_vectors.json").read_text(encoding="utf-8"))["vectors"]
HEADER = (ROOT / "firmware/components/provisioning/prov_protocol.h").read_text(encoding="utf-8")
SOURCES = ("firmware/components/provisioning/prov_protocol.c", "firmware/components/provisioning/config_rules.c",
           "firmware/components/provisioning/button_gesture.c", "tests/c/provisioning_harness.c")
EXPORTS = ("harness_reset", "harness_handle", "harness_take_action", "harness_set_state", "harness_set_connected",
           "harness_set_results", "harness_counter", "harness_flash", "harness_config",
           "harness_pending_password_cleared", "harness_button_reset", "harness_button", "harness_button_preview",
           "harness_allow_label_over_ble", "harness_root_hint")
BLE, USB = 0, 1
BEGINS, ABORTS, FINISHES, COMMITS, RESETS, DEFAULTS, WRITTEN, FIELDS, SKIP_TEST = range(9)
NONE, RESTART, RESTART_TO_SETUP = range(3)
STATUS = SPEC["status_codes"]
TOKEN = "dev-token-0123456789"
UsbLink = provision.UsbLink  # Kept here: one test replaces it in the module.


@pytest.fixture(scope="module")
def library():
    if not c_build.available():
        pytest.skip(c_build.SKIP_REASON)
    lib = ctypes.CDLL(str(c_build.build_library("provisioning", SOURCES, EXPORTS,
                                                ("firmware/components/provisioning",))))
    lib.harness_handle.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]
    lib.harness_handle.restype = ctypes.c_size_t
    lib.harness_counter.restype = ctypes.c_uint32
    lib.harness_flash.restype = ctypes.POINTER(ctypes.c_uint8)
    lib.harness_config.restype = ctypes.c_char_p
    lib.harness_button.argtypes = [ctypes.c_int, ctypes.c_uint32]
    lib.harness_button_preview.argtypes = [ctypes.c_uint32]
    lib.harness_root_hint.argtypes = [ctypes.c_char_p, ctypes.c_size_t]
    return lib


class Device:
    """The C code with a fake device behind it."""

    def __init__(self, lib, transport=USB, setup=True, allow_http=False, provisioned=True):
        self.lib, self.transport = lib, transport
        lib.harness_reset(int(setup), int(allow_http), int(provisioned))
        self.client = provision.Client(lambda request, timeout: self.raw(request))

    def raw(self, request: bytes, transport=None) -> bytes:
        response = ctypes.create_string_buffer(SPEC["max_response"])
        size = self.lib.harness_handle(self.transport if transport is None else transport, request, len(request),
                                       response, SPEC["max_response"])
        return response.raw[:size]

    def status_of(self, op: str, payload: bytes = b"", transport=None) -> str:
        return provision.STATUS_NAMES[self.raw(provision.encode_request(op, 7, payload), transport)[2]]

    def counter(self, which):
        return self.lib.harness_counter(which)

    def action(self):
        return self.lib.harness_take_action()

    def config(self, field):
        return self.lib.harness_config(SPEC["config_fields"][field]).decode()

    def flash(self, size):
        return bytes(self.lib.harness_flash()[:size])


@pytest.fixture
def device(library):
    return Device(library)


def begin(kind, data):
    return struct.pack("<BI", SPEC["upload_kinds"][kind], len(data)) + hashlib.sha256(data).digest()


# ------------------------------------------------------------------------------------------
# The three implementations agree
# ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("group, prefix", [("ops", "PROV_OP_"), ("status_codes", "PROV_STATUS_"),
                                           ("config_fields", "PROV_CONFIG_"), ("info_fields", "PROV_INFO_"),
                                           ("status_fields", "PROV_FIELD_"), ("states", "PROV_STATE_"),
                                           ("wifi_errors", "PROV_WIFI_ERROR_"), ("upload_kinds", "PROV_UPLOAD_"),
                                           ("backend_errors", "PROV_BACKEND_ERROR_"),
                                           ("model_sources", "PROV_MODEL_")])
def test_c_header_matches_the_spec(group, prefix):
    for name, value in SPEC[group].items():
        assert re.search(rf"\b{prefix}{name} = {value},", HEADER), f"{prefix}{name}"


def test_c_header_limits_match_the_spec():
    for name, value in (("PROV_PROTOCOL_VERSION", SPEC["version"]), ("PROV_MAX_REQUEST_BLE", SPEC["max_request"]["BLE"]),
                        ("PROV_MAX_REQUEST_USB", SPEC["max_request"]["USB"]),
                        ("PROV_MAX_RESPONSE", SPEC["max_response"]), ("PROV_CHUNK_OVERHEAD", SPEC["chunk_overhead"]),
                        ("PROV_LABEL_CODE_LENGTH", SPEC["label_code_length"])):
        assert re.search(rf"#define {name} {value}\b", HEADER), name
    usb = json.loads((ROOT / "protocol_spec.json").read_text(encoding="utf-8"))
    assert SPEC["max_request"]["USB"] == usb["max_payload"]


@pytest.mark.parametrize("group, enum", [("ops", "ProvOp"), ("status_codes", "ProvStatus"),
                                         ("config_fields", "ProvConfigField"), ("info_fields", "ProvInfoField"),
                                         ("status_fields", "ProvStatusField"), ("states", "ProvState"),
                                         ("wifi_errors", "ProvWifiError"), ("backend_errors", "ProvBackendError"),
                                         ("upload_kinds", "ProvUploadKind"), ("model_sources", "ProvModelSource")])
def test_dart_constants_match_the_spec(group, enum):
    source = (ROOT / "mobile/lib/services/provisioning_protocol.dart").read_text(encoding="utf-8")
    body = re.search(rf"\benum {enum} \{{(.*?);", source, re.DOTALL).group(1)
    found = {name: int(value) for name, value in re.findall(r"(\w+)\((\d+)\)", body)}
    camel = {re.sub(r"_(\w)", lambda m: m.group(1).upper(), name.lower()): value for name, value in SPEC[group].items()}
    assert found == camel


@pytest.mark.parametrize("vector", [v for v in VECTORS if "request" in v], ids=lambda v: v["name"])
def test_golden_requests_match_python(vector):
    payload = bytes.fromhex(vector["payload"])
    assert provision.encode_request(vector["op"], vector["request_id"], payload).hex() == vector["request"]
    if "fields" in vector:
        fields = provision.config_fields(**vector["fields"])
        assert provision.encode_tlvs(fields).hex() == vector["payload"]


@pytest.mark.parametrize("vector", [v for v in VECTORS if "request" in v], ids=lambda v: v["name"])
def test_golden_responses_come_from_the_c_code(library, vector):
    device = Device(library, transport=USB if vector.get("transport") == "USB" else BLE,
                    setup=vector.get("setup", True), provisioned=vector.get("provisioned", True))
    if vector.get("connected"):
        library.harness_set_connected()
        library.harness_set_state(SPEC["states"]["ONLINE"])
    assert device.raw(bytes.fromhex(vector["request"])).hex() == vector["response"]


# ------------------------------------------------------------------------------------------
# Information
# ------------------------------------------------------------------------------------------

def test_info_fits_one_response_and_never_holds_secrets(library):
    device = Device(library)
    device.client.set_config(ssid="S" * 32, password="p" * 64, backend_url="https://" + "h" * 120,
                             device_token="t" * 128, room_id="r" * 36, room_name="n" * 48)
    device.client.commit()
    raw = device.raw(provision.encode_request("GET_INFO", 1))
    assert len(raw) <= SPEC["max_response"] and raw[2] == STATUS["OK"]
    assert b"pppp" not in raw and b"tttt" not in raw
    info = device.client.info()
    assert info["device_id"] == "wisentry-a0b1c2d3e4f5" and info["project"] == "wisentry_detector_ble"
    assert info["setup_mode"] and info["configured"] and info["model_source"] == "BUILT_IN"
    assert info["room_name"] == "n" * 48 and info["backend_url"] == "https://" + "h" * 120
    assert info["model_hash"] == "0102030405060708"


def test_info_hides_the_settings_of_an_unconfigured_receiver(library):
    info = Device(library, provisioned=False).client.info()
    assert not info["configured"] and info["wifi_ssid"] == "" and info["room_id"] == ""


def test_message_size_depends_on_the_transport(library):
    assert Device(library, transport=BLE).client.info()["max_message"] == 512
    assert Device(library, transport=USB).client.info()["max_message"] == 1024


def test_status_reports_the_link(device, library):
    library.harness_set_connected()
    library.harness_set_state(SPEC["states"]["ONLINE"])
    status = device.client.status()
    assert status["state"] == "ONLINE" and status["ipv4"] == "192.168.4.2"
    assert status["rssi"] == -48 and status["wifi_channel"] == 36


# ------------------------------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------------------------------

def test_commit_stores_the_new_fields_and_forgets_the_password(device, library):
    device.client.set_config(ssid="Casa", password="segredo123", room_id="sala-01", room_name="Sala de estar")
    assert device.config("WIFI_SSID") == "OldNet"  # Nothing changes before the commit.
    device.client.commit()
    assert device.config("WIFI_SSID") == "Casa" and device.config("ROOM_NAME") == "Sala de estar"
    assert library.harness_pending_password_cleared()
    assert device.counter(FIELDS) == 0b110011 and device.counter(SKIP_TEST) == 0


def test_commit_keeps_the_fields_that_were_not_sent(device):
    device.client.set_config(room_id="quarto")
    device.client.commit(skip_test=True)
    assert device.config("WIFI_SSID") == "OldNet" and device.config("ROOM_ID") == "quarto"
    assert device.config("ROOM_NAME") == "quarto"  # A new room without a name uses its ID.
    assert device.counter(SKIP_TEST) == 1


@pytest.mark.parametrize("field, value", [
    ("WIFI_SSID", b""), ("WIFI_SSID", b"x" * 33), ("WIFI_PASSWORD", b"short"), ("WIFI_PASSWORD", b"x" * 65),
    ("BACKEND_URL", b"http://192.168.1.2:8080"), ("BACKEND_URL", b"https://a.example/"), ("DEVICE_TOKEN", b"short"),
    ("ROOM_ID", "açores".encode()), ("ROOM_NAME", b"a\nb"), ("HEARTBEAT_INTERVAL", b"\x01"),
    ("HEARTBEAT_INTERVAL", struct.pack("<H", 30)), ("WIFI_SSID", b"a\0b"),
])
def test_invalid_fields_are_named_and_change_nothing(device, field, value):
    kind = SPEC["config_fields"][field]
    request = provision.encode_tlvs({SPEC["config_fields"]["ROOM_ID"]: b"good"}) + bytes([kind, len(value)]) + value
    response = device.raw(provision.encode_request("SET_CONFIG", 9, request))
    assert response[2] == STATUS["INVALID_FIELD"] and response[3] == kind
    device.client.commit()
    assert device.config("ROOM_ID") == "old-room"


def test_laboratory_builds_accept_http(library):
    device = Device(library, allow_http=True)
    device.client.set_config(backend_url="http://192.168.1.2:8080", device_token=TOKEN)
    device.client.commit()
    assert device.config("BACKEND_URL") == "http://192.168.1.2:8080"


def test_backend_needs_both_its_url_and_its_token(device):
    device.client.set_config(backend_url="https://api.example.com")
    with pytest.raises(provision.SetupError, match="INVALID_FIELD .DEVICE_TOKEN"):
        device.client.commit()
    device.client.set_config(device_token=TOKEN)
    device.client.commit()
    device.client.set_config(backend_url="", device_token="")  # Empty values remove the backend.
    device.client.commit()
    assert device.config("BACKEND_URL") == "" and device.config("DEVICE_TOKEN") == ""


def test_commit_on_a_new_receiver_needs_the_wifi(library):
    device = Device(library, provisioned=False)
    device.client.set_config(room_id="sala")
    with pytest.raises(provision.SetupError, match="INVALID_FIELD .WIFI_SSID"):
        device.client.commit()


def test_a_refused_commit_keeps_the_pending_fields(device, library, monkeypatch):
    monkeypatch.setattr(provision, "BUSY_WAIT_S", 0.0)
    library.harness_set_results(STATUS["BUSY"], 0, 0, 0)
    device.client.set_config(ssid="Casa", password="segredo123")
    with pytest.raises(provision.SetupError, match="BUSY"):
        device.client.commit()
    library.harness_set_results(0, 0, 0, 0)
    device.client.commit()
    assert device.config("WIFI_SSID") == "Casa"


def test_malformed_requests_are_refused(device):
    assert device.status_of("SET_CONFIG") == "BAD_REQUEST"
    assert device.status_of("SET_CONFIG", b"\x01\x05ab") == "BAD_REQUEST"
    assert device.status_of("SET_CONFIG", b"\x63\x01a") == "INVALID_FIELD"
    assert device.status_of("COMMIT_CONFIG", b"\x02") == "BAD_REQUEST"
    assert device.status_of("GET_INFO", b"x") == "BAD_REQUEST"
    assert device.raw(b"") == bytes([0x80, 0, STATUS["BAD_REQUEST"]])
    assert device.raw(b"\x01") == bytes([0x81, 0, STATUS["BAD_REQUEST"]])
    assert device.raw(b"\x7f\x05") == bytes([0xFF, 5, STATUS["UNKNOWN_OP"]])
    assert device.raw(b"\x05\x05" + bytes(511), BLE)[2] == STATUS["BAD_REQUEST"]  # Longer than BLE allows.


# ------------------------------------------------------------------------------------------
# Uploads
# ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("transport", [BLE, USB])
@pytest.mark.parametrize("kind, size", [("MODEL", 2048), ("FIRMWARE", 4096), ("MODEL", 1), ("FIRMWARE", 1018)])
def test_upload_arrives_intact(library, transport, kind, size):
    device = Device(library, transport=transport)
    data = bytes((7 * i + i // 251) % 256 for i in range(size))
    seen = []
    message = device.client.info()["max_message"]
    assert device.client.upload(kind, data, message, lambda done, total: seen.append((done, total))) == "room_v2"
    assert device.flash(size) == data and device.counter(WRITTEN) == size
    assert seen[-1] == (size, size) and device.counter(FINISHES) == 1
    assert device.status_of("UPLOAD_COMMIT") == "NOT_ALLOWED"  # The upload is closed.


def test_upload_works_with_a_small_bluetooth_packet(library):
    device = Device(library, transport=BLE)
    data = bytes(range(256)) * 4
    device.client.upload("MODEL", data, 182)
    assert device.flash(len(data)) == data


def test_a_lost_response_can_be_retried(device):
    data = bytes(300)
    device.raw(provision.encode_request("UPLOAD_BEGIN", 1, begin("MODEL", data)))
    chunk = provision.encode_request("UPLOAD_CHUNK", 2, struct.pack("<I", 0) + data[:200])
    first = device.raw(chunk)
    assert device.raw(chunk) == first and first[3:] == struct.pack("<I", 200)
    assert device.counter(WRITTEN) == 200


def test_wrong_offsets_report_the_expected_one(device):
    data = bytes(300)
    device.raw(provision.encode_request("UPLOAD_BEGIN", 1, begin("MODEL", data)))
    response = device.raw(provision.encode_request("UPLOAD_CHUNK", 2, struct.pack("<I", 100) + data[:10]))
    assert response[2] == STATUS["BAD_OFFSET"] and response[3:] == struct.pack("<I", 0)
    assert device.raw(provision.encode_request("UPLOAD_COMMIT", 3))[2:] == bytes([STATUS["BAD_OFFSET"]]) + bytes(4)
    too_long = provision.encode_request("UPLOAD_CHUNK", 4, struct.pack("<I", 0) + bytes(301))
    assert device.raw(too_long)[2] == STATUS["BAD_REQUEST"]


def test_the_same_file_resumes_and_another_one_starts_over(device):
    data = bytes(range(200)) * 2
    device.raw(provision.encode_request("UPLOAD_BEGIN", 1, begin("FIRMWARE", data)))
    device.raw(provision.encode_request("UPLOAD_CHUNK", 2, struct.pack("<I", 0) + data[:150]))
    again = device.raw(provision.encode_request("UPLOAD_BEGIN", 3, begin("FIRMWARE", data)))
    assert struct.unpack("<HI", again[3:]) == (1018, 150) and device.counter(BEGINS) == 1
    status = device.client.status()
    assert status["upload_offset"] == 150 and status["upload_size"] == 400
    other = device.raw(provision.encode_request("UPLOAD_BEGIN", 4, begin("FIRMWARE", data[::-1])))
    assert struct.unpack("<HI", other[3:]) == (1018, 0)
    assert device.counter(BEGINS) == 2 and device.counter(ABORTS) == 1


def test_upload_limits(device):
    assert device.status_of("UPLOAD_BEGIN", begin("MODEL", bytes(2049))) == "TOO_LARGE"
    assert device.status_of("UPLOAD_BEGIN", begin("FIRMWARE", bytes(4097))) == "TOO_LARGE"
    assert device.status_of("UPLOAD_BEGIN", struct.pack("<BI", 3, 10) + bytes(32)) == "BAD_REQUEST"
    assert device.status_of("UPLOAD_BEGIN", struct.pack("<BI", 1, 0) + bytes(32)) == "BAD_REQUEST"
    assert device.status_of("UPLOAD_BEGIN", b"\x01") == "BAD_REQUEST"
    assert device.status_of("UPLOAD_CHUNK", bytes(5)) == "NOT_ALLOWED"


def test_failed_uploads_are_closed(device, library):
    data = bytes(64)
    library.harness_set_results(0, 0, STATUS["STORAGE_ERROR"], 0)
    with pytest.raises(provision.SetupError, match="STORAGE_ERROR"):
        device.client.upload("MODEL", data, 1024)
    assert device.counter(ABORTS) == 1 and device.status_of("UPLOAD_CHUNK", bytes(5)) == "NOT_ALLOWED"
    library.harness_set_results(0, 0, 0, STATUS["BAD_HASH"])
    with pytest.raises(provision.SetupError, match="BAD_HASH"):
        device.client.upload("MODEL", data, 1024)
    assert device.status_of("UPLOAD_COMMIT") == "NOT_ALLOWED"
    library.harness_set_results(0, STATUS["STORAGE_ERROR"], 0, 0)
    assert device.status_of("UPLOAD_BEGIN", begin("MODEL", data)) == "STORAGE_ERROR"
    assert device.status_of("UPLOAD_CHUNK", bytes(5)) == "NOT_ALLOWED"


def test_abort_and_default_model_close_a_model_upload(device):
    data = bytes(64)
    device.raw(provision.encode_request("UPLOAD_BEGIN", 1, begin("MODEL", data)))
    device.client.request("UPLOAD_ABORT")
    assert device.counter(ABORTS) == 1
    device.raw(provision.encode_request("UPLOAD_BEGIN", 1, begin("MODEL", data)))
    device.client.use_default_model()
    assert device.counter(ABORTS) == 2 and device.counter(DEFAULTS) == 1


# ------------------------------------------------------------------------------------------
# Who may do what
# ------------------------------------------------------------------------------------------

def test_while_detecting_only_four_requests_work(library):
    device = Device(library, setup=False)
    allowed = {"GET_INFO", "GET_STATUS", "ENTER_SETUP", "GET_LABEL"}
    for op in SPEC["ops"]:
        assert (device.status_of(op) == "SETUP_REQUIRED") == (op not in allowed), op
    assert device.action() == RESTART_TO_SETUP
    assert not device.client.info()["setup_mode"]


def test_label_and_enter_setup_need_the_cable(library):
    device = Device(library, transport=BLE)
    assert device.status_of("GET_LABEL") == "NOT_ALLOWED" and device.status_of("ENTER_SETUP") == "NOT_ALLOWED"
    device = Device(library, transport=USB)
    assert device.client.label() == "0123456789abcdef01234567"
    device.client.enter_setup()
    assert device.action() == NONE  # Already in setup.


def test_the_test_code_lets_the_phone_read_the_label_and_nothing_else(library):
    device = Device(library, transport=BLE)
    library.harness_allow_label_over_ble()
    assert device.client.label() == "0123456789abcdef01234567"
    assert device.status_of("ENTER_SETUP") == "NOT_ALLOWED"
    assert Device(library, transport=BLE).status_of("GET_LABEL") == "NOT_ALLOWED"  # Off by default.


def test_the_hint_of_the_test_code(library):
    hint = bytes.fromhex(SPEC["root_hint"])
    # An unknown protobuf field (15, bytes) with the code, so Security 1 ignores it.
    assert hint == bytes([15 << 3 | 2, len(SPEC["root_code"])]) + SPEC["root_code"].encode()
    for message, expected in ((hint, True), (b"session" + hint, True), (hint + b"x", False), (hint[1:], False),
                              (b"session", False), (b"", False)):
        assert bool(library.harness_root_hint(message, len(message))) is expected, message


def test_the_test_code_is_the_same_everywhere_and_off_by_default():
    assert f'#define PROV_ROOT_CODE "{SPEC["root_code"]}"' in HEADER
    assert r'#define PROV_ROOT_HINT "\x7a\x04root"' in HEADER
    dart = (ROOT / "mobile/lib/services/provisioning_protocol.dart").read_text(encoding="utf-8")
    assert f"const rootCode = '{SPEC['root_code']}';" in dart
    dart_test = (ROOT / "mobile/test/provisioning_protocol_test.dart").read_text(encoding="utf-8")
    assert f"'{SPEC['root_hint']}'" in dart_test
    kconfig = (ROOT / "firmware/detector_ble/main/Kconfig.projbuild").read_text(encoding="utf-8")
    option = kconfig.split("config WISENTRY_SETUP_ROOT_CODE\n")[1].split("\nconfig ")[0]
    assert "default n" in option
    defaults = (ROOT / "firmware/detector_ble/sdkconfig.defaults").read_text(encoding="utf-8")
    assert "WISENTRY_SETUP_ROOT_CODE" not in defaults


def test_finish_restarts_and_closes_an_open_upload(device):
    device.raw(provision.encode_request("UPLOAD_BEGIN", 1, begin("MODEL", bytes(64))))
    device.client.finish()
    assert device.action() == RESTART and device.action() == NONE
    assert device.counter(ABORTS) == 1


@pytest.mark.parametrize("state", ["WIFI_CONNECTING", "WIFI_CONNECTED"])
def test_restarts_wait_for_a_running_commit(device, library, state):
    library.harness_set_state(SPEC["states"][state])
    assert device.status_of("FINISH") == "BUSY" and device.status_of("FACTORY_RESET", b"RSET") == "BUSY"
    assert device.action() == NONE and device.counter(RESETS) == 0


def test_factory_reset_needs_its_guard(device):
    assert device.status_of("FACTORY_RESET") == "BAD_REQUEST"
    assert device.status_of("FACTORY_RESET", b"rset") == "BAD_REQUEST"
    assert device.counter(RESETS) == 0
    device.client.factory_reset()
    assert device.counter(RESETS) == 1 and device.action() == RESTART


# ------------------------------------------------------------------------------------------
# BOOT button
# ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("held_ms, action", [(200, 0), (2900, 0), (3100, 1), (4900, 1), (5100, 2), (9900, 2),
                                             (10100, 3), (20000, 3)])
def test_button_actions(library, held_ms, action):
    library.harness_button_reset()
    actions, now = [], 1000
    for sample in [1] * (held_ms // 50 + 1) + [0] * 10:
        actions.append(library.harness_button(sample, now))
        now += 50
    assert [value for value in actions if value] == ([action] if action else [])


def test_button_ignores_noise_and_previews_the_action(library):
    library.harness_button_reset()
    for step in range(200):  # One-sample spikes never count as a press.
        assert library.harness_button(step % 2, step * 50) == 0
    library.harness_button_reset()
    preview = []
    for step in range(210):
        library.harness_button(1, step * 50)
        preview.append(library.harness_button_preview(step * 50))
    assert preview[40] == 0 and preview[70] == 1 and preview[150] == 2 and preview[-1] == 0


# ------------------------------------------------------------------------------------------
# Files and the command line of tools/provision.py
# ------------------------------------------------------------------------------------------

def image(project="wisentry_detector_ble", chip=0x17, magic=0xABCD5432, version="v1"):
    data = bytearray(400)
    data[0] = 0xE9
    struct.pack_into("<H", data, 12, chip)
    struct.pack_into("<I", data, 32, magic)
    data[48:48 + len(version)] = version.encode()
    data[80:80 + len(project)] = project.encode()
    return bytes(data)


def test_firmware_files_are_checked_before_sending():
    assert provision.check_firmware(image()) == "v1"
    with pytest.raises(ValueError, match="wisentry_collector"):
        provision.check_firmware(image(project="wisentry_collector"))
    for bad in (b"", b"x" * 400, image(chip=0x05), image(magic=0)):
        with pytest.raises(ValueError):
            provision.check_firmware(bad)


def test_model_files_are_checked_before_sending():
    default = (ROOT / "firmware/components/detector_app/model/default_model.wsm").read_bytes()
    provision.check_model(default)
    for bad in (b"", default[:-1], default[:100] + b"\xff" + default[101:], b"NOPE" + default[4:]):
        with pytest.raises(ValueError):
            provision.check_model(bad)


def test_project_name_is_the_one_the_tools_expect():
    cmake = (ROOT / "firmware/detector_ble/CMakeLists.txt").read_text(encoding="utf-8")
    assert re.search(rf"^project\({provision.PROJECT}\)$", cmake, re.MULTILINE)


class FakeSerial:
    """Serial port that answers PROVISION frames with the C code, after some boot text."""

    def __init__(self, device):
        self.device, self.out = device, b"I (312) boot: text\r\n"
        self.decoder = provision.FrameDecoder()

    def write(self, data):
        for frame in self.decoder.feed(data):
            self.out += b"log line\r\n" + provision.encode_frame("PROVISION_RESULT", self.device.raw(frame.payload))

    def read(self, size):
        data, self.out = self.out[:7], self.out[7:]  # Small pieces, as a real port delivers.
        return data

    def close(self):
        pass


def usb_link(device):
    link = UsbLink.__new__(UsbLink)
    link._serial, link._decoder = FakeSerial(device), provision.FrameDecoder()
    return link


def test_usb_link_skips_boot_text(library):
    link = usb_link(Device(library))
    client = provision.Client(link.exchange)
    assert client.info()["device_id"] == "wisentry-a0b1c2d3e4f5"
    data = bytes(range(256)) * 6
    assert client.upload("FIRMWARE", data, 1024) == "room_v2"


def test_repeatable_requests_are_sent_again_after_a_timeout():
    calls = []

    def exchange(request, timeout):
        calls.append(request)
        if len(calls) < 3:
            raise TimeoutError
        return bytes([request[0] | 0x80, request[1], 0]) + b"0123456789abcdef01234567"

    assert provision.Client(exchange).label() == "0123456789abcdef01234567"
    assert len(calls) == 3 and len(set(calls)) == 1
    calls.clear()
    with pytest.raises(TimeoutError):
        provision.Client(exchange).request("UPLOAD_COMMIT")
    assert len(calls) == 1


def test_a_busy_receiver_is_asked_again(monkeypatch):
    monkeypatch.setattr(provision.time, "sleep", lambda seconds: None)
    answers = [STATUS["BUSY"], STATUS["BUSY"], STATUS["OK"]]
    client = provision.Client(lambda request, timeout: bytes([request[0] | 0x80, request[1], answers.pop(0)]))
    client.commit()
    assert not answers


@pytest.mark.parametrize("arguments, code", [(["model"], 2), (["model", "x.wsm", "--default"], 2)])
def test_command_line_rejects_ambiguous_models(arguments, code, capsys):
    assert provision.main(arguments) == code


def test_command_line_config_and_info(library, monkeypatch, capsys):
    device = Device(library)
    monkeypatch.setattr(provision, "UsbLink", lambda port: usb_link(device))
    monkeypatch.setattr(provision.getpass, "getpass", lambda prompt: "segredo123")
    library.harness_set_state(SPEC["states"]["LOCAL_ONLY"])
    assert provision.main(["config", "--ssid", "Casa", "--room-id", "sala-01"]) == 0
    assert device.config("WIFI_SSID") == "Casa" and device.config("WIFI_PASSWORD") == "segredo123"
    assert device.action() == RESTART
    assert provision.main(["info"]) == 0
    output = capsys.readouterr().out
    assert "wifi_ssid: Casa" in output and "segredo123" not in output
