"""Host tests for firmware/components/lora_comms/lora_payload.c.

Every LoRaWAN message is 3 bytes on FPort 2 (lora_payload.h, docs/lorawan_test.md):
room ID, message type (0 heartbeat, 1 fall) and confidence in percent.
"""
import ctypes
import re
from pathlib import Path

import pytest

import c_build

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / "firmware" / "components" / "lora_comms" / "lora_payload.h"
DOC = ROOT / "docs" / "lorawan_test.md"

LENGTH, FPORT = 3, 2
HEARTBEAT, FALL = 0, 1

Payload = ctypes.c_uint8 * LENGTH


@pytest.fixture(scope="module")
def lib():
    if not c_build.available():
        pytest.skip(c_build.SKIP_REASON)
    library = ctypes.CDLL(str(c_build.build_library(
        "lora_payload", ("firmware/components/lora_comms/lora_payload.c",),
        ("lora_payload_detected", "lora_payload_heartbeat", "lora_payload_confidence_percent"),
        ("firmware/components/lora_comms",))))
    u8 = ctypes.c_uint8
    library.lora_payload_detected.argtypes = (u8, u8, Payload)
    library.lora_payload_heartbeat.argtypes = (u8, Payload)
    library.lora_payload_confidence_percent.argtypes = (ctypes.c_uint16,)
    library.lora_payload_confidence_percent.restype = u8
    return library


def fall(lib, room, confidence):
    out = Payload(0xAA, 0xAA, 0xAA)             # Every byte must be written.
    lib.lora_payload_detected(room, confidence, out)
    return list(out)


def heartbeat(lib, room):
    out = Payload(0xAA, 0xAA, 0xAA)
    lib.lora_payload_heartbeat(room, out)
    return list(out)


def test_header_constants_match_the_layout():
    defines = dict(re.findall(r"#define\s+(LORA_\w+)\s+(0x[0-9A-Fa-f]+|\d+)", HEADER.read_text()))
    assert int(defines["LORA_PAYLOAD_LENGTH"], 0) == LENGTH
    assert int(defines["LORA_PAYLOAD_FPORT"], 0) == FPORT
    assert int(defines["LORA_MESSAGE_HEARTBEAT"], 0) == HEARTBEAT
    assert int(defines["LORA_MESSAGE_FALL"], 0) == FALL


def test_fall_layout_and_confidence_cap(lib):
    assert fall(lib, 1, 95) == [1, FALL, 95]
    assert fall(lib, 255, 101) == [255, FALL, 100]


def test_heartbeat_layout(lib):
    assert heartbeat(lib, 7) == [7, HEARTBEAT, 0]


@pytest.mark.parametrize(("permille", "percent"), [
    (0, 0), (4, 0), (5, 1), (945, 95), (994, 99), (995, 100), (1000, 100), (1500, 100),
])
def test_confidence_is_rounded_and_capped(lib, permille, percent):
    assert lib.lora_payload_confidence_percent(permille) == percent


def test_the_documented_ttn_decoder_reads_this_layout():
    """docs/lorawan_test.md holds the TTN payload formatter: it must expect the same bytes."""
    doc = DOC.read_text(encoding="utf-8")
    assert f"input.fPort !== {FPORT}" in doc
    assert f"b.length !== {LENGTH}" in doc
