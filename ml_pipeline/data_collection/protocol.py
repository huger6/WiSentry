"""Protocol v2 frame codec and bounded incremental stream decoder."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import struct
import zlib

_SPEC = json.loads((Path(__file__).resolve().parents[2] / "protocol_spec.json").read_text(encoding="utf-8"))
SYNC = bytes(_SPEC["sync"])
VERSION = _SPEC["version"]
MAX_PAYLOAD = _SPEC["max_payload"]
MAX_CONFIG = _SPEC["max_config"]
MIN_HEARTBEAT_TIMEOUT_MS = _SPEC["min_heartbeat_timeout_ms"]
TYPES = {int(k): v for v, k in _SPEC["types"].items()}
TYPE_IDS = {v: k for k, v in TYPES.items()}
START_STATUS = _SPEC["start_status"]
DEVICE_STATE = _SPEC["device_state"]
STATUS_REASON = _SPEC["status_reason"]
HOST_DEFAULTS = _SPEC["host_defaults"]
_STATUS_FORMATS = {"u8": "B", "u16": "H", "u32": "I", "u64": "Q"}
STATUS_FORMAT = "<" + "".join(
    _STATUS_FORMATS[field.rsplit(":", 1)[1]] for field in _SPEC["payloads"]["STATUS"]
)
STATUS_PAYLOAD_SIZE = struct.calcsize(STATUS_FORMAT)


@dataclass(frozen=True)
class Frame:
    type: str
    payload: bytes


class UnsupportedProtocolVersion(ValueError):
    """A CRC-valid frame uses a version this collector cannot decode."""


class FrameDecoder:
    """Incremental, bounded decoder that resynchronizes after corruption."""
    def __init__(self, max_payload: int = MAX_PAYLOAD) -> None:
        if max_payload < 0 or max_payload > MAX_PAYLOAD:
            raise ValueError("max_payload outside protocol bounds")
        self.max_payload = max_payload
        self.buffer = bytearray()
        self.corrupt_frames = self.crc_errors = self.resyncs = 0
        self.version_errors = 0
        self.frames_by_type: dict[str, int] = {}

    def feed(self, data: bytes) -> list[Frame]:
        result: list[Frame] = []
        # Process incrementally so a single serial read cannot inflate retained memory.
        for byte in data:
            self.buffer.append(byte)
            if len(self.buffer) > self.max_payload + 10:
                del self.buffer[0]
                self.corrupt_frames += 1
                self.resyncs += 1
            while True:
                start = self.buffer.find(SYNC)
                if start < 0:
                    keep = 1 if self.buffer.endswith(SYNC[:1]) else 0
                    # A lone first sync byte is kept, not discarded: only count real loss.
                    if len(self.buffer) > keep:
                        self.resyncs += 1
                    self.buffer[:] = self.buffer[-1:] if keep else b""
                    break
                if start:
                    self.resyncs += 1
                    del self.buffer[:start]
                if len(self.buffer) < 6:
                    break
                version, kind, length = struct.unpack_from("<BBH", self.buffer, 2)
                if length > self.max_payload:
                    self.corrupt_frames += 1; self.resyncs += 1; del self.buffer[0]; continue
                size = length + 10
                if len(self.buffer) < size:
                    break
                expected, = struct.unpack_from("<I", self.buffer, size - 4)
                actual = zlib.crc32(self.buffer[2:size - 4])
                if expected != actual:
                    self.corrupt_frames += 1; self.crc_errors += 1; self.resyncs += 1; del self.buffer[0]; continue
                if version != VERSION:
                    del self.buffer[:size]
                    self.corrupt_frames += 1
                    self.version_errors += 1
                    raise UnsupportedProtocolVersion(
                        f"Firmware protocol v{version} detected; reflash the device with protocol v{VERSION}."
                    )
                if kind not in TYPES:
                    self.corrupt_frames += 1; self.resyncs += 1; del self.buffer[0]; continue
                frame_type = TYPES[kind]
                result.append(Frame(frame_type, bytes(self.buffer[6:size - 4])))
                self.frames_by_type[frame_type] = self.frames_by_type.get(frame_type, 0) + 1
                del self.buffer[:size]
        return result


def encode_frame(frame_type: int | str, payload: bytes, version: int = VERSION) -> bytes:
    kind = TYPE_IDS[frame_type] if isinstance(frame_type, str) else frame_type
    if kind not in TYPES or len(payload) > MAX_PAYLOAD:
        raise ValueError("invalid frame type or payload size")
    body = struct.pack("<BBH", version, kind, len(payload)) + payload
    return SYNC + body + struct.pack("<I", zlib.crc32(body))


def encode_start(session_id: int, heartbeat_timeout_ms: int, config: bytes = b"") -> bytes:
    if len(config) > MAX_CONFIG:
        raise ValueError("configuration blob exceeds protocol limit")
    if heartbeat_timeout_ms < MIN_HEARTBEAT_TIMEOUT_MS:
        raise ValueError("heartbeat timeout is below protocol minimum")
    return struct.pack("<IHB", session_id, heartbeat_timeout_ms, len(config)) + config


def decode_start(payload: bytes) -> tuple[int, int, bytes]:
    if len(payload) < 7:
        raise ValueError("short START payload")
    session_id, timeout_ms, config_len = struct.unpack_from("<IHB", payload)
    if len(payload) != 7 + config_len or config_len > MAX_CONFIG:
        raise ValueError("invalid START configuration length")
    return session_id, timeout_ms, payload[7:]


def encode_session_id(session_id: int) -> bytes:
    return struct.pack("<I", session_id)


def encode_start_ack(session_id: int, status: int, firmware_id: str, device_timestamp_us: int, config_len: int = 0) -> bytes:
    firmware = firmware_id.encode("utf-8")[:64]
    return struct.pack("<IBBBQ", session_id, status, VERSION, len(firmware), device_timestamp_us) + firmware + bytes([config_len])


def decode_start_ack(payload: bytes) -> dict:
    if len(payload) < 15:
        raise ValueError("short START_ACK payload")
    session_id, status, version, size, timestamp = struct.unpack_from("<IBBBQ", payload)
    if len(payload) != 15 + size + 1:
        raise ValueError("invalid START_ACK length")
    return {"session_id": session_id, "status": status, "protocol_version": version,
            "firmware_id": payload[15:15 + size].decode("utf-8", errors="replace"),
            "device_timestamp_us": timestamp, "config_len": payload[-1]}


def encode_status(state: int, wifi_connected: bool, uptime_us: int, reason: int,
                  session_id: int, rx_bytes: int, frames_ok: int, crc_errors: int,
                  version_errors: int, cmd_dropped: int, ack_send_fail: int) -> bytes:
    if state not in DEVICE_STATE.values() or (state == DEVICE_STATE["IDLE"] and session_id != 0):
        raise ValueError("invalid STATUS state/session ID")
    return struct.pack(STATUS_FORMAT, state, int(wifi_connected), uptime_us, reason, session_id,
                       rx_bytes, frames_ok, crc_errors, version_errors, cmd_dropped, ack_send_fail)


def decode_status(payload: bytes) -> dict:
    if len(payload) != STATUS_PAYLOAD_SIZE:
        raise ValueError("invalid STATUS payload")
    state, wifi, uptime, reason, session_id, rx_bytes, frames_ok, crc_errors, version_errors, cmd_dropped, ack_send_fail = struct.unpack(STATUS_FORMAT, payload)
    if (state not in DEVICE_STATE.values() or wifi not in (0, 1) or
            (state == DEVICE_STATE["IDLE"] and session_id != 0)):
        raise ValueError("invalid STATUS fields")
    return {"state": state, "wifi_connected": bool(wifi), "uptime_us": uptime,
            "reason": reason, "session_id": session_id, "rx_bytes": rx_bytes,
            "frames_ok": frames_ok, "crc_errors": crc_errors, "version_errors": version_errors,
            "cmd_dropped": cmd_dropped, "ack_send_fail": ack_send_fail}


def csi_fields(payload: bytes) -> tuple[int, int, int, int, bytes]:
    if len(payload) < 16:
        raise ValueError("short CSI payload")
    seq, timestamp, channel, rssi, count = struct.unpack_from("<IQBbH", payload)
    values = payload[16:]
    if count != len(values):
        raise ValueError("CSI byte count mismatch")
    return seq, timestamp, channel, rssi, values
