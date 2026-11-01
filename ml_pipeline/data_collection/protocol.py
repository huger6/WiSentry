"""Version 1 CSI telemetry framing and corruption-resynchronizing decoder."""
from __future__ import annotations

from dataclasses import dataclass
import struct
import zlib

SYNC = b"\xc3\x5a"
VERSION = 1
MAX_PAYLOAD = 1024
TYPES = {1: "CSI", 2: "STAT", 3: "LOG"}


@dataclass(frozen=True)
class Frame:
    type: str
    payload: bytes


def encode_frame(frame_type: int, payload: bytes) -> bytes:
    if frame_type not in TYPES or len(payload) > MAX_PAYLOAD:
        raise ValueError("invalid frame type or payload size")
    body = struct.pack("<BBH", VERSION, frame_type, len(payload)) + payload
    return SYNC + body + struct.pack("<I", zlib.crc32(body))


class FrameDecoder:
    """Incremental decoder. Invalid bytes are discarded until the next sync."""
    def __init__(self) -> None:
        self.buffer = bytearray()
        self.corrupt_frames = 0
        self.crc_errors = 0
        self.resyncs = 0

    def feed(self, data: bytes) -> list[Frame]:
        self.buffer.extend(data)
        result: list[Frame] = []
        while True:
            start = self.buffer.find(SYNC)
            if start < 0:
                keep = 1 if self.buffer.endswith(SYNC[:1]) else 0
                if len(self.buffer) > keep:
                    self.resyncs += 1
                    if keep:
                        del self.buffer[:-1]
                    else:
                        self.buffer.clear()
                break
            if start:
                self.resyncs += 1
                del self.buffer[:start]
            if len(self.buffer) < 6:
                break
            version, kind, length = struct.unpack_from("<BBH", self.buffer, 2)
            if version != VERSION or kind not in TYPES or length > MAX_PAYLOAD:
                self.corrupt_frames += 1
                self.resyncs += 1
                del self.buffer[0]
                continue
            size = 6 + length + 4
            if len(self.buffer) < size:
                break
            expected, = struct.unpack_from("<I", self.buffer, size - 4)
            actual = zlib.crc32(self.buffer[2:size - 4])
            if expected != actual:
                self.corrupt_frames += 1
                self.crc_errors += 1
                self.resyncs += 1
                del self.buffer[0]
                continue
            result.append(Frame(TYPES[kind], bytes(self.buffer[6:size - 4])))
            del self.buffer[:size]
        return result


def csi_fields(payload: bytes) -> tuple[int, int, int, int, bytes]:
    if len(payload) < 16:
        raise ValueError("short CSI payload")
    seq, timestamp, channel, rssi, count = struct.unpack_from("<IQBbH", payload)
    values = payload[16:]
    if count != len(values):
        raise ValueError("CSI byte count mismatch")
    return seq, timestamp, channel, rssi, values
