"""Host tests for firmware/components/lora_comms/lora_payload.c.

The receiver sends every LoRaWAN message as 5 bytes on FPort 2 (layout v2, documented in
lora_payload.h and docs/lorawan_test.md): type, room, sequence, value, detail.
"""
import ctypes
import re
from pathlib import Path

import pytest

import c_build

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / "firmware" / "components" / "lora_comms" / "lora_payload.h"
UPLINK_MESSAGES = ROOT / "firmware" / "detector" / "main" / "uplink" / "uplink_messages.h"

HEARTBEAT, DETECTED, ASSESSED = 0, 1, 2
NONE, UNKNOWN, RECOVERED, NO_RECOVERY = 0, 1, 2, 3
MODEL_LOADED, DETECTING, INCOMPATIBLE, WIFI_CONNECTED, BOOT = 1, 2, 4, 8, 16

Payload = ctypes.c_uint8 * 5


@pytest.fixture(scope="module")
def lib():
    if not c_build.available():
        pytest.skip(c_build.SKIP_REASON)
    library = ctypes.CDLL(str(c_build.build_library(
        "lora_payload", ("firmware/components/lora_comms/lora_payload.c",),
        ("lora_payload_detected", "lora_payload_assessed", "lora_payload_heartbeat",
         "lora_payload_confidence_percent"),
        ("firmware/components/lora_comms",))))
    u8 = ctypes.c_uint8
    library.lora_payload_detected.argtypes = (u8, u8, u8, Payload)
    library.lora_payload_assessed.argtypes = (u8, u8, u8, ctypes.c_int, Payload)
    library.lora_payload_heartbeat.argtypes = (u8, u8, ctypes.c_uint16, u8, Payload)
    library.lora_payload_confidence_percent.argtypes = (ctypes.c_uint16,)
    library.lora_payload_confidence_percent.restype = u8
    return library


def detected(lib, room, sequence, confidence):
    out = Payload()
    lib.lora_payload_detected(room, sequence, confidence, out)
    return list(out)


def assessed(lib, room, sequence, confidence, severity):
    out = Payload()
    lib.lora_payload_assessed(room, sequence, confidence, severity, out)
    return list(out)


def heartbeat(lib, room, sequence, rate_dhz, flags):
    out = Payload()
    lib.lora_payload_heartbeat(room, sequence, rate_dhz, flags, out)
    return list(out)


def test_detected_layout_and_confidence_cap(lib):
    assert detected(lib, 1, 7, 95) == [DETECTED, 1, 7, 95, NONE]
    assert detected(lib, 255, 255, 101) == [DETECTED, 255, 255, 100, NONE]


@pytest.mark.parametrize(("severity", "sent"), [
    (RECOVERED, RECOVERED), (NO_RECOVERY, NO_RECOVERY), (UNKNOWN, UNKNOWN),
    (NONE, UNKNOWN), (9, UNKNOWN),
])
def test_assessed_sends_only_real_severities(lib, severity, sent):
    assert assessed(lib, 3, 7, 95, severity) == [ASSESSED, 3, 7, 95, sent]


def test_detected_and_assessed_of_one_alarm_share_the_sequence(lib):
    assert detected(lib, 1, 42, 80)[2] == assessed(lib, 1, 42, 80, RECOVERED)[2] == 42


@pytest.mark.parametrize(("rate_dhz", "rate_hz"), [
    (0, 0), (4, 0), (5, 1), (994, 99), (995, 100), (2550, 255), (65535, 255),
])
def test_heartbeat_rounds_and_caps_the_csi_rate(lib, rate_dhz, rate_hz):
    assert heartbeat(lib, 1, 4, rate_dhz, 0)[3] == rate_hz


def test_heartbeat_layout_keeps_only_defined_flags(lib):
    flags = MODEL_LOADED | DETECTING | WIFI_CONNECTED
    assert heartbeat(lib, 2, 9, 1004, flags) == [HEARTBEAT, 2, 9, 100, flags]
    assert heartbeat(lib, 2, 9, 1004, 0xFF)[4] == MODEL_LOADED | DETECTING | INCOMPATIBLE | WIFI_CONNECTED | BOOT


@pytest.mark.parametrize(("permille", "percent"), [
    (0, 0), (4, 0), (5, 1), (945, 95), (994, 99), (995, 100), (1000, 100), (1500, 100),
])
def test_confidence_is_rounded_and_capped(lib, permille, percent):
    assert lib.lora_payload_confidence_percent(permille) == percent


def test_severity_values_match_the_backend_messages():
    """alert_transport.c maps uplink_severity_t to lora_severity_t by name; keep the numbers equal."""
    lora = dict(re.findall(r"LORA_SEVERITY_(\w+)\s*=\s*(\d+)", HEADER.read_text()))
    uplink = dict(re.findall(r"UPLINK_SEVERITY_(\w+)\s*=\s*(\d+)", UPLINK_MESSAGES.read_text()))
    for name in ("UNKNOWN", "RECOVERED", "NO_RECOVERY"):
        assert lora[name] == uplink[name]
