"""Reusable host-side START/ACK, heartbeat and STOP session control."""
from __future__ import annotations

import secrets
import time
from collections.abc import Callable

from .protocol import (DEVICE_STATE, HOST_DEFAULTS, MIN_HEARTBEAT_TIMEOUT_MS, START_STATUS, VERSION, Frame,
                       decode_start_ack, decode_status,
                       encode_frame, encode_session_id, encode_start)


class HostSession:
    def __init__(self, send: Callable[[bytes], None], receive: Callable[[float], Frame | None], *,
                 heartbeat_timeout_ms: int, ack_timeout_s: float | None = None,
                 retry_interval_s: float | None = None, start_timeout_s: float = 30.0,
                 session_id_factory: Callable[[], int] | None = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        ack_timeout_s = HOST_DEFAULTS["start_ack_timeout_ms"] / 1000 if ack_timeout_s is None else ack_timeout_s
        retry_interval_s = HOST_DEFAULTS["start_retry_interval_ms"] / 1000 if retry_interval_s is None else retry_interval_s
        if heartbeat_timeout_ms < MIN_HEARTBEAT_TIMEOUT_MS or ack_timeout_s <= 0 or retry_interval_s <= 0 or start_timeout_s <= 0:
            raise ValueError("session timeouts must be positive")
        self.send, self.receive = send, receive
        self.heartbeat_timeout_ms = heartbeat_timeout_ms
        self.ack_timeout_s, self.retry_interval_s, self.start_timeout_s = ack_timeout_s, retry_interval_s, start_timeout_s
        self.session_id_factory = session_id_factory or (lambda: secrets.randbits(32))
        self.clock = clock
        self.session_id: int | None = None
        self.firmware_id: str | None = None
        self.start_ack: dict | None = None
        self.discarded_before_ack = 0
        self.last_heartbeat = 0.0

    def start(self, config: bytes = b"", session_id: int | None = None) -> dict:
        sid = self.session_id_factory() if session_id is None else session_id
        payload = encode_start(sid, self.heartbeat_timeout_ms, config)
        deadline = self.clock() + self.start_timeout_s
        next_send = 0.0
        probe_sent = False
        while self.clock() < deadline:
            now = self.clock()
            if now >= next_send:
                self.send(encode_frame("START", payload))
                if not probe_sent:
                    self.send(encode_frame("HEARTBEAT", encode_session_id(0)))
                    probe_sent = True
                next_send = now + self.retry_interval_s
            frame = self.receive(min(self.ack_timeout_s, max(0.0, deadline - self.clock())))
            if frame is None:
                continue
            if frame.type != "START_ACK":
                self.discarded_before_ack += 1
                continue
            try:
                ack = decode_start_ack(frame.payload)
            except ValueError:
                self.discarded_before_ack += 1
                continue
            if ack["session_id"] != sid:
                self.discarded_before_ack += 1
                continue
            if ack["protocol_version"] != VERSION or ack["config_len"] != len(config):
                self.discarded_before_ack += 1
                continue
            if ack["status"] == START_STATUS["NOT_READY"]:
                next_send = min(next_send, self.clock() + self.retry_interval_s)
                continue
            if ack["status"] != START_STATUS["OK"]:
                raise RuntimeError(f"START rejected with status {ack['status']}")
            self.session_id, self.firmware_id, self.start_ack = sid, ack["firmware_id"], ack
            self.last_heartbeat = self.clock()
            return ack
        raise TimeoutError("Timed out waiting for START_ACK; check Wi-Fi and reflash protocol v2 firmware")

    def heartbeat_if_due(self) -> bool:
        if self.session_id is None:
            return False
        interval = self.heartbeat_timeout_ms / (1000 * HOST_DEFAULTS["heartbeat_divisor"])
        now = self.clock()
        if now - self.last_heartbeat < interval:
            return False
        self.send(encode_frame("HEARTBEAT", encode_session_id(self.session_id)))
        self.last_heartbeat = now
        return True

    def stop(self) -> None:
        if self.session_id is not None:
            self.send(encode_frame("STOP", encode_session_id(self.session_id)))
            self.session_id = None

    @staticmethod
    def status(payload: bytes) -> dict:
        return decode_status(payload)

    def check_status(self, payload: bytes) -> dict:
        status = decode_status(payload)
        if status["state"] == DEVICE_STATE["RUNNING"] and status["session_id"] != self.session_id:
            raise TimeoutError("Device STATUS reports a different active session")
        return status
