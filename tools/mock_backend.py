"""Mock WiSentry backend for testing the receiver firmware without the real one.

    python tools/mock_backend.py --token dev-token-0123456789 [--port 8080]
        [--heartbeat-interval 60] [--fail 503 --fail-count 3 --retry-after 5] [--log events.jsonl]

Implements the device-facing part of docs/backend_api.md:
- `POST /v1/events` and `POST /v1/heartbeat` with a bearer token;
- validation of every contract field and type (400 when one is wrong or missing);
- idempotency by (event_id, stage);
- occurred_at = time received - age_ms.

It prints the push notifications a real backend would send to the app instead of sending
them. `--fail` answers the first `--fail-count` requests with an error status (and
`--retry-after`), to exercise the receiver's retry rules.

Plain HTTP only: build the receiver with CONFIG_WISENTRY_ALLOW_HTTP and give it
`http://<this PC's IP>:<port>` as its backend URL. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import socket
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

NUMBER = (int, float)
EVENT_FIELDS = {
    "schema": int, "device_id": str, "event_id": str, "stage": str, "type": str, "severity": str,
    "age_ms": int, "room_id": str, "room_name": str, "probability": NUMBER, "model_id": str,
    "model_hash": str, "firmware": str,
}
HEARTBEAT_FIELDS = {
    "schema": int, "device_id": str, "firmware": str, "boot_count": int, "uptime_s": int, "reset_reason": str,
    "state": str, "room_id": str, "rssi": int, "wifi_channel": int, "csi_rate_hz": NUMBER, "model_id": str,
    "model_hash": str, "model_source": str, "model_status": str, "warnings": list, "pending_events": int,
    "last_error": str, "free_heap": int,
}
SEVERITIES = {"detected": {"pending"}, "assessed": {"no_recovery", "recovered", "unknown"}}
STATES = {"provisioning", "warming_up", "detecting", "no_model", "model_incompatible"}
RESET_REASONS = {"power_on", "software", "panic", "watchdog", "brownout", "other"}
MODEL_SOURCES = {"default", "uploaded", "none"}
WARNINGS = {"channel_mismatch", "bandwidth_mismatch", "low_csi_rate", "queue_full"}


def _type_errors(payload: dict, fields: dict) -> list[str]:
    errors = []
    for name, kind in fields.items():
        if name not in payload:
            errors.append(f"missing {name}")
        elif isinstance(payload[name], bool) or not isinstance(payload[name], kind):
            errors.append(f"{name} has the wrong type")
    return errors


def validate_event(payload: dict) -> list[str]:
    errors = _type_errors(payload, EVENT_FIELDS)
    if errors:
        return errors
    if payload["schema"] != 1:
        errors.append("schema must be 1")
    if payload["type"] != "possible_fall":
        errors.append("type must be possible_fall")
    if payload["severity"] not in SEVERITIES.get(payload["stage"], ()):
        errors.append(f"severity {payload['severity']!r} is invalid for stage {payload['stage']!r}")
    if not payload["event_id"].startswith(payload["device_id"] + "-"):
        errors.append("event_id must start with the device_id")
    if not 0 <= payload["probability"] <= 1 or payload["age_ms"] < 0:
        errors.append("probability must be 0-1 and age_ms >= 0")
    return errors


def validate_heartbeat(payload: dict) -> list[str]:
    errors = _type_errors(payload, HEARTBEAT_FIELDS)
    if errors:
        return errors
    checks = [
        (payload["schema"] == 1, "schema must be 1"),
        (payload["state"] in STATES, f"unknown state {payload['state']!r}"),
        (payload["reset_reason"] in RESET_REASONS, f"unknown reset_reason {payload['reset_reason']!r}"),
        (payload["model_source"] in MODEL_SOURCES, f"unknown model_source {payload['model_source']!r}"),
        (payload["model_status"] in {"ok", "incompatible", "none"}, "unknown model_status"),
        (all(w in WARNINGS for w in payload["warnings"]), "unknown warning"),
    ]
    return [message for ok, message in checks if not ok]


class MockBackend:
    """The contract's state and rules, independent of HTTP (also used by the tests)."""

    def __init__(self, token: str, heartbeat_interval: int | None = None, fail_status: int | None = None,
                 fail_count: int = 0, retry_after: int | None = None, log_path: Path | None = None,
                 echo=print):
        self.token = token
        self.heartbeat_interval = heartbeat_interval
        self.fail_status, self.fail_count, self.retry_after = fail_status, fail_count, retry_after
        self.log_path = log_path
        self.echo = echo
        self.events: dict[tuple[str, str], dict] = {}
        self.heartbeats: list[dict] = []
        self.pushes: list[dict] = []
        self.requests = 0
        self.lock = threading.Lock()

    def handle(self, path: str, authorization: str | None, body: bytes) -> tuple[int, dict, dict]:
        """Returns (status, JSON response, extra headers)."""
        with self.lock:
            self.requests += 1
            if self.fail_status and self.fail_count > 0:
                self.fail_count -= 1
                headers = {"Retry-After": str(self.retry_after)} if self.retry_after else {}
                return self.fail_status, {"error": "injected failure"}, headers
            if authorization != f"Bearer {self.token}":
                return 401, {"error": "invalid token"}, {}
            try:
                payload = json.loads(body)
            except (ValueError, UnicodeDecodeError):
                return 400, {"error": "body is not JSON"}, {}
            if not isinstance(payload, dict):
                return 400, {"error": "body must be a JSON object"}, {}
            if path.endswith("/v1/events"):
                return self._event(payload)
            if path.endswith("/v1/heartbeat"):
                return self._heartbeat(payload)
            return 404, {"error": f"unknown path {path}"}, {}

    def _event(self, payload: dict) -> tuple[int, dict, dict]:
        errors = validate_event(payload)
        if errors:
            self.echo(f"REJECTED event: {'; '.join(errors)}")
            return 400, {"errors": errors}, {}
        key = (payload["event_id"], payload["stage"])
        if key in self.events:
            self.echo(f"duplicate {payload['stage']} {payload['event_id']} (answered 200, no push)")
            return 200, {"duplicate": True}, {}
        received = datetime.now(timezone.utc)
        occurred = (received - timedelta(milliseconds=payload["age_ms"])).isoformat(timespec="seconds")
        occurred = occurred.replace("+00:00", "Z")
        self.events[key] = {**payload, "occurred_at": occurred, "received_at": received.isoformat()}
        self._log("event", self.events[key])
        self.echo(f"EVENT {payload['stage']:8s} {payload['event_id']}  severity={payload['severity']}  "
                  f"p={payload['probability']}  occurred_at={occurred}  room={payload['room_name']}")

        if payload["stage"] == "assessed" and (payload["event_id"], "detected") in self.events:
            push = {"type": "severity_update", "event_id": payload["event_id"], "severity": payload["severity"]}
        else:
            # A `detected` message, or an `assessed` one whose `detected` never arrived: the
            # contract asks the backend to create the event from it.
            push = {"type": "possible_fall", "event_id": payload["event_id"], "room_id": payload["room_id"],
                    "room_name": payload["room_name"], "occurred_at": occurred, "severity": payload["severity"]}
        self.pushes.append(push)
        self.echo(f"  PUSH -> app: {json.dumps(push, ensure_ascii=False)}")
        return 201, {"accepted": True}, {}

    def _heartbeat(self, payload: dict) -> tuple[int, dict, dict]:
        errors = validate_heartbeat(payload)
        if errors:
            self.echo(f"REJECTED heartbeat: {'; '.join(errors)}")
            return 400, {"errors": errors}, {}
        self.heartbeats.append(payload)
        self._log("heartbeat", payload)
        self.echo(f"HEARTBEAT {payload['device_id']} state={payload['state']} rssi={payload['rssi']} "
                  f"ch={payload['wifi_channel']} csi={payload['csi_rate_hz']} Hz model={payload['model_id']} "
                  f"({payload['model_source']}) pending={payload['pending_events']} "
                  f"last_error={payload['last_error']!r} heap={payload['free_heap']} warnings={payload['warnings']}")
        response = {"heartbeat_interval_s": self.heartbeat_interval} if self.heartbeat_interval else {}
        return 200, response, {}

    def _log(self, kind: str, payload: dict) -> None:
        if self.log_path:
            with self.log_path.open("a", encoding="utf-8") as target:
                target.write(json.dumps({"kind": kind, **payload}, ensure_ascii=False) + "\n")


def make_handler(backend: MockBackend):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"          # Keep-alive, as the receiver reuses its connection.

        def do_POST(self):                     # noqa: N802 (http.server naming)
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else b""
            status, response, headers = backend.handle(self.path, self.headers.get("Authorization"), body)
            data = json.dumps(response).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format, *args):  # Our own lines are more useful.
            pass

    return Handler


def serve(backend: MockBackend, host: str = "0.0.0.0", port: int = 8080) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(backend))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mock WiSentry backend (docs/backend_api.md).")
    parser.add_argument("--token", required=True, help="Device token the receiver sends as Bearer")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--heartbeat-interval", type=int, help="heartbeat_interval_s to return (60-3600)")
    parser.add_argument("--fail", type=int, help="HTTP status for injected failures (e.g. 503)")
    parser.add_argument("--fail-count", type=int, default=0, help="Requests to fail before answering normally")
    parser.add_argument("--retry-after", type=int, help="Retry-After seconds sent with injected failures")
    parser.add_argument("--log", type=Path, help="Append every accepted event and heartbeat as JSON lines")
    args = parser.parse_args(argv)

    backend = MockBackend(args.token, args.heartbeat_interval, args.fail, args.fail_count, args.retry_after, args.log)
    server = serve(backend, port=args.port)
    addresses = sorted({ip for ip in socket.gethostbyname_ex(socket.gethostname())[2] if not ip.startswith("127.")})
    print(f"Mock backend on port {args.port}; receiver backend URL: "
          + " or ".join(f"http://{ip}:{args.port}" for ip in addresses or ["<this PC's IP>"]))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
