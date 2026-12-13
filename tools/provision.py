"""Set up a WiSentry receiver over the USB cable (docs/provisioning.md).

Works with the detector_ble firmware. Stop serial_collector.py and the ESP-IDF monitor
first: only one program can use the port.

    python tools/provision.py --port COM19 info
    python tools/provision.py --port COM19 label
    python tools/provision.py --port COM19 config --ssid Home --room-id sala-01 --room-name "Sala"
    python tools/provision.py --port COM19 model models/export/room.wsm
    python tools/provision.py --port COM19 firmware firmware/detector_ble/build/wisentry_detector_ble.bin

The receiver restarts into setup when needed, and restarts again to detect falls at the end.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import struct
import sys
import time
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml_pipeline.data_collection.protocol import FrameDecoder, UnsupportedProtocolVersion, encode_frame  # noqa: E402

SPEC = json.loads((ROOT / "provisioning_spec.json").read_text(encoding="utf-8"))
OPS: dict[str, int] = SPEC["ops"]
STATUS_NAMES = {value: name for name, value in SPEC["status_codes"].items()}
STATE_NAMES = {value: name for name, value in SPEC["states"].items()}
WIFI_ERROR_NAMES = {value: name for name, value in SPEC["wifi_errors"].items()}
BACKEND_ERROR_NAMES = {value: name for name, value in SPEC["backend_errors"].items()}
MODEL_SOURCE_NAMES = {value: name for name, value in SPEC["model_sources"].items()}
CONFIG_FIELD_NAMES = {value: name for name, value in SPEC["config_fields"].items()}
IN_PROGRESS = {"WIFI_CONNECTING", "WIFI_CONNECTED", "BACKEND_CHECKING"}
# Asking again is harmless: the receiver answers the same, or recognises a repeated chunk.
REPEATABLE = {"GET_INFO", "GET_STATUS", "SET_CONFIG", "UPLOAD_BEGIN", "UPLOAD_CHUNK", "ENTER_SETUP", "GET_LABEL"}
BUSY_WAIT_S = 45.0                 # Longer than a Wi-Fi test of the receiver.
ESP32C5_CHIP_ID = 0x17
APP_DESCRIPTION_OFFSET = 32        # Image header (24 bytes) and first segment header (8 bytes).
APP_DESCRIPTION_MAGIC = 0xABCD5432
PROJECT = "wisentry_detector_ble"


class SetupError(RuntimeError):
    """The receiver refused a request."""

    def __init__(self, op: str, code: int, payload: bytes = b"") -> None:
        self.op, self.code, self.payload = op, code, payload
        self.name = STATUS_NAMES.get(code, f"status {code}")
        detail = ""
        if self.name == "INVALID_FIELD" and payload:
            detail = f" ({CONFIG_FIELD_NAMES.get(payload[0], payload[0])})"
        super().__init__(f"{op}: {self.name}{detail}")


# ------------------------------------------------------------------------------------------
# Messages
# ------------------------------------------------------------------------------------------

def encode_tlvs(fields: dict[int, bytes]) -> bytes:
    for value in fields.values():
        if len(value) > 255:
            raise ValueError("a field is longer than 255 bytes")
    return b"".join(bytes([kind, len(value)]) + value for kind, value in fields.items())


def parse_tlvs(data: bytes) -> dict[int, bytes]:
    fields, offset = {}, 0
    while offset < len(data):
        if len(data) - offset < 2 or len(data) - offset - 2 < data[offset + 1]:
            raise ValueError("truncated field")
        kind, size = data[offset], data[offset + 1]
        fields[kind] = data[offset + 2:offset + 2 + size]
        offset += 2 + size
    return fields


def encode_request(op: str, request_id: int, payload: bytes = b"") -> bytes:
    return bytes([OPS[op], request_id]) + payload


def decode_response(op: str, request_id: int, response: bytes) -> bytes:
    """Return the payload of a successful response, or raise SetupError."""
    if len(response) < 3 or response[0] != OPS[op] | 0x80 or response[1] != request_id:
        raise ValueError("unexpected response")
    if response[2] != SPEC["status_codes"]["OK"]:
        raise SetupError(op, response[2], response[3:])
    return response[3:]


def config_fields(*, ssid: str | None = None, password: str | None = None, backend_url: str | None = None,
                  device_token: str | None = None, room_id: str | None = None, room_name: str | None = None,
                  heartbeat_interval_s: int | None = None) -> dict[int, bytes]:
    names = SPEC["config_fields"]
    texts = {"WIFI_SSID": ssid, "WIFI_PASSWORD": password, "BACKEND_URL": backend_url,
             "DEVICE_TOKEN": device_token, "ROOM_ID": room_id, "ROOM_NAME": room_name}
    fields = {names[name]: value.encode("utf-8") for name, value in texts.items() if value is not None}
    if heartbeat_interval_s is not None:
        fields[names["HEARTBEAT_INTERVAL"]] = struct.pack("<H", heartbeat_interval_s)
    return fields


def decode_info(payload: bytes) -> dict:
    names = SPEC["info_fields"]
    fields = parse_tlvs(payload)
    text = lambda name: fields.get(names[name], b"").decode("utf-8", errors="replace")  # noqa: E731
    number = lambda name: int.from_bytes(fields.get(names[name], b""), "little")  # noqa: E731
    return {
        "protocol_version": number("PROTOCOL_VERSION"),
        "device_id": text("DEVICE_ID"),
        "project": text("PROJECT_NAME"),
        "firmware": text("FIRMWARE_VERSION"),
        "setup_mode": bool(number("SETUP_MODE")),
        "configured": bool(number("CONFIGURED")),
        "model_id": text("MODEL_ID"),
        "model_source": MODEL_SOURCE_NAMES.get(number("MODEL_SOURCE"), "?"),
        "model_hash": fields.get(names["MODEL_HASH"], b"").hex(),
        "max_message": number("MAX_MESSAGE"),
        "max_model_size": number("MAX_MODEL_SIZE"),
        "max_firmware_size": number("MAX_FIRMWARE_SIZE"),
        "wifi_ssid": text("WIFI_SSID"),
        "room_id": text("ROOM_ID"),
        "room_name": text("ROOM_NAME"),
        "backend_url": text("BACKEND_URL"),
    }


def decode_status(payload: bytes) -> dict:
    names = SPEC["status_fields"]
    fields = parse_tlvs(payload)
    number = lambda name: int.from_bytes(fields.get(names[name], b""), "little")  # noqa: E731
    status = {
        "state": STATE_NAMES.get(number("STATE"), "?"),
        "wifi_error": WIFI_ERROR_NAMES.get(number("WIFI_ERROR"), "?"),
        "backend_http_status": number("BACKEND_HTTP_STATUS"),
        "backend_error": BACKEND_ERROR_NAMES.get(number("BACKEND_ERROR"), "?"),
    }
    if names["IPV4"] in fields:
        status["ipv4"] = ".".join(str(byte) for byte in fields[names["IPV4"]])
        status["rssi"] = int.from_bytes(fields[names["RSSI"]], "little", signed=True)
        status["wifi_channel"] = number("WIFI_CHANNEL")
    if names["UPLOAD_KIND"] in fields:
        status["upload_offset"] = number("UPLOAD_OFFSET")
        status["upload_size"] = number("UPLOAD_SIZE")
    return status


# ------------------------------------------------------------------------------------------
# Files
# ------------------------------------------------------------------------------------------

def firmware_identity(data: bytes) -> tuple[str, str]:
    """Return (project, version) of an ESP32-C5 application image, or raise ValueError."""
    if len(data) < APP_DESCRIPTION_OFFSET + 256 or data[0] != 0xE9:
        raise ValueError("this is not an ESP32 application image (.bin)")
    chip_id, = struct.unpack_from("<H", data, 12)
    if chip_id != ESP32C5_CHIP_ID:
        raise ValueError(f"this image is not for the ESP32-C5 (chip ID {chip_id:#x})")
    magic, = struct.unpack_from("<I", data, APP_DESCRIPTION_OFFSET)
    if magic != APP_DESCRIPTION_MAGIC:
        raise ValueError("this image is not an application (is it the bootloader or a merged image?)")
    version = data[APP_DESCRIPTION_OFFSET + 16:APP_DESCRIPTION_OFFSET + 48].split(b"\0")[0].decode("utf-8", "replace")
    project = data[APP_DESCRIPTION_OFFSET + 48:APP_DESCRIPTION_OFFSET + 80].split(b"\0")[0].decode("utf-8", "replace")
    return project, version


def check_firmware(data: bytes) -> str:
    project, version = firmware_identity(data)
    if project != PROJECT:
        raise ValueError(f"this image is {project or 'unknown'}: the receiver only accepts {PROJECT}")
    return version


def check_model(data: bytes) -> None:
    """Check the header and the SHA-256 at the end of a model package (docs/model_package.md)."""
    if len(data) < 64 or data[:4] != b"WSMP":
        raise ValueError("this is not a model package (.wsm)")
    if struct.unpack_from("<I", data, 8)[0] != len(data) or hashlib.sha256(data[:-32]).digest() != data[-32:]:
        raise ValueError("this model package is damaged or incomplete")


# ------------------------------------------------------------------------------------------
# Client
# ------------------------------------------------------------------------------------------

class Client:
    """Requests over any link that can exchange one message for its response."""

    def __init__(self, exchange: Callable[[bytes, float], bytes]) -> None:
        self._exchange = exchange
        self._last_id = 0

    def request(self, op: str, payload: bytes = b"", timeout: float = 5.0) -> bytes:
        self._last_id = self._last_id % 255 + 1  # 1-255.
        message = encode_request(op, self._last_id, payload)
        lost = 2 if op in REPEATABLE else 0  # Answers that may still get lost.
        busy_until = time.monotonic() + BUSY_WAIT_S
        while True:
            try:
                return decode_response(op, self._last_id, self._exchange(message, timeout))
            except TimeoutError:
                if lost == 0:
                    raise
                lost -= 1
            except SetupError as error:
                # The receiver may be trying its stored network: that ends on its own.
                if error.name != "BUSY" or time.monotonic() > busy_until:
                    raise
                time.sleep(0.5)

    def info(self, timeout: float = 5.0) -> dict:
        return decode_info(self.request("GET_INFO", timeout=timeout))

    def status(self) -> dict:
        return decode_status(self.request("GET_STATUS"))

    def set_config(self, **fields) -> None:
        # One field per message, so that every message also fits a small BLE packet.
        for kind, value in config_fields(**fields).items():
            self.request("SET_CONFIG", encode_tlvs({kind: value}))

    def commit(self, skip_test: bool = False) -> None:
        self.request("COMMIT_CONFIG", bytes([SPEC["commit_flags"]["SKIP_TEST"]]) if skip_test else b"")

    def wait_commit(self, timeout: float = 90.0, poll: float = 0.5,
                    on_state: Callable[[str], None] | None = None) -> dict:
        """Wait until the connection test ends and return the last status."""
        deadline, last = time.monotonic() + timeout, None
        while True:
            status = self.status()
            if status["state"] != last:
                last = status["state"]
                if on_state:
                    on_state(last)
            if last not in IN_PROGRESS or time.monotonic() > deadline:
                return status
            time.sleep(poll)

    def upload(self, kind: str, data: bytes, max_message: int,
               progress: Callable[[int, int], None] | None = None) -> str:
        """Send a model or a firmware. Returns the model ID or the firmware version."""
        digest = hashlib.sha256(data).digest()
        begin = struct.pack("<BI", SPEC["upload_kinds"][kind], len(data)) + digest
        max_chunk, offset = struct.unpack("<HI", self.request("UPLOAD_BEGIN", begin, timeout=10.0))
        size = min(max_chunk, max_message - SPEC["chunk_overhead"])
        while offset < len(data):
            chunk = data[offset:offset + size]
            try:
                reply = self.request("UPLOAD_CHUNK", struct.pack("<I", offset) + chunk)
            except SetupError as error:
                if error.name != "BAD_OFFSET":
                    raise
                reply = error.payload  # The receiver says where to continue.
            offset, = struct.unpack("<I", reply)
            if progress:
                progress(offset, len(data))
        reply = self.request("UPLOAD_COMMIT", timeout=30.0)
        return reply[1:1 + reply[0]].decode("utf-8", errors="replace")

    def use_default_model(self) -> None:
        self.request("USE_DEFAULT_MODEL")

    def finish(self) -> None:
        self.request("FINISH")

    def factory_reset(self) -> None:
        self.request("FACTORY_RESET", SPEC["factory_reset_guard"].encode("ascii"))

    def enter_setup(self) -> None:
        self.request("ENTER_SETUP")

    def label(self) -> str:
        return self.request("GET_LABEL").decode("ascii")


class UsbLink:
    """PROVISION frames over the receiver's USB serial port."""

    def __init__(self, port: str) -> None:
        import serial  # Only needed to talk to a real receiver.

        self._serial = serial.Serial()
        self._serial.port = port
        self._serial.timeout = 0.05
        self._serial.write_timeout = 5
        self._serial.dtr = False  # Asserting these on open resets the board.
        self._serial.rts = False
        self._serial.open()
        self._decoder = FrameDecoder()

    def exchange(self, request: bytes, timeout: float) -> bytes:
        self._serial.write(encode_frame("PROVISION", request))
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                frames = self._decoder.feed(self._serial.read(4096))
            except UnsupportedProtocolVersion:
                frames = []
            for frame in frames:
                # Boot text and frames of other kinds are skipped, and so is a late answer.
                if frame.type == "PROVISION_RESULT" and frame.payload[:2] == bytes([request[0] | 0x80, request[1]]):
                    return frame.payload
        raise TimeoutError("the receiver did not answer")

    def close(self) -> None:
        self._serial.close()


def open_in_setup(port: str, timeout: float = 30.0) -> tuple[UsbLink, Client, dict]:
    """Connect, restarting the receiver into setup if it is detecting."""
    link = UsbLink(port)
    client = Client(link.exchange)
    info = client.info()
    if info["setup_mode"]:
        return link, client, info
    print("Restarting the receiver into setup...")
    client.enter_setup()
    link.close()
    deadline = time.monotonic() + timeout
    time.sleep(2.0)
    while time.monotonic() < deadline:
        try:
            link = UsbLink(port)  # The port can disappear for a moment during the restart.
        except OSError:
            time.sleep(0.5)
            continue
        try:
            client = Client(link.exchange)
            info = client.info(timeout=1.0)
            if info["setup_mode"]:
                return link, client, info
        except (OSError, TimeoutError, ValueError):
            pass
        link.close()
        time.sleep(0.5)
    raise TimeoutError("the receiver did not come back in setup")


# ------------------------------------------------------------------------------------------
# Command line
# ------------------------------------------------------------------------------------------

def _progress(done: int, total: int) -> None:
    end = "\n" if done >= total else ""
    print(f"\r  {done / total:6.1%}  {done / 1024:.0f} of {total / 1024:.0f} KB", end=end, flush=True)


def _finish(client: Client, stay: bool) -> None:
    if stay:
        print("Setup stays open (--stay).")
    else:
        client.finish()
        print("Done. The receiver is restarting.")


def _run_config(client: Client, args: argparse.Namespace) -> int:
    password = args.password
    if args.ssid is not None and password is None:
        password = getpass.getpass("Wi-Fi password: ")
    token = args.device_token
    if args.backend_url and token is None:
        token = getpass.getpass("Device token: ")
    fields = {"ssid": args.ssid, "password": password, "backend_url": args.backend_url, "device_token": token,
              "room_id": args.room_id, "room_name": args.room_name, "heartbeat_interval_s": args.heartbeat}
    if all(value is None for value in fields.values()):
        print("Nothing to configure. See: provision.py config --help", file=sys.stderr)
        return 2
    client.set_config(**fields)
    client.commit(skip_test=args.no_test)
    status = client.wait_commit(on_state=lambda state: print(f"  {state}"))
    if status["state"] in ("ONLINE", "LOCAL_ONLY", "CONFIGURED"):
        _finish(client, args.stay)
        return 0
    if status["state"] == "WIFI_FAILED":
        print(f"Wi-Fi failed: {status['wifi_error']}. Nothing was saved.", file=sys.stderr)
    elif status["state"] == "BACKEND_FAILED":
        print(f"Wi-Fi works and the configuration is saved, but the backend check failed: "
              f"{status['backend_error']} (HTTP {status['backend_http_status']}).", file=sys.stderr)
    else:
        print(f"Not finished: {status['state']}.", file=sys.stderr)
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Set up a WiSentry receiver over USB.")
    parser.add_argument("--port", default="COM19")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("info", help="show the device, its model and its configuration")
    commands.add_parser("status", help="show the connection state")
    commands.add_parser("label", help="show the code to print on the device label")
    commands.add_parser("setup", help="restart the receiver into setup and leave it there")
    commands.add_parser("finish", help="leave setup and start detecting")
    config = commands.add_parser("config", help="change the Wi-Fi, room or backend settings")
    config.add_argument("--ssid")
    config.add_argument("--password", help="asked for when missing, so it stays out of the shell history")
    config.add_argument("--room-id")
    config.add_argument("--room-name")
    config.add_argument("--backend-url", help='"" removes the backend')
    config.add_argument("--device-token", help="asked for when missing")
    config.add_argument("--heartbeat", type=int, metavar="SECONDS")
    config.add_argument("--no-test", action="store_true", help="save without testing the Wi-Fi")
    model = commands.add_parser("model", help="install a model package (.wsm)")
    model.add_argument("file", type=Path, nargs="?")
    model.add_argument("--default", action="store_true", help="go back to the model built into the firmware")
    firmware = commands.add_parser("firmware", help="install a firmware (.bin)")
    firmware.add_argument("file", type=Path)
    reset = commands.add_parser("factory-reset", help="erase the stored configuration")
    reset.add_argument("--yes", action="store_true", required=True, help="confirm the reset")
    for command in (config, model, firmware):
        command.add_argument("--stay", action="store_true", help="keep setup open afterwards")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    data = b""
    if args.command == "model":
        if args.default == (args.file is not None):
            print("Give a .wsm file or --default.", file=sys.stderr)
            return 2
        if args.file:
            data = args.file.read_bytes()
            check_model(data)
    elif args.command == "firmware":
        data = args.file.read_bytes()
        print(f"Firmware version {check_firmware(data)}")

    if args.command in ("info", "status", "label"):  # These work without leaving detection.
        link = UsbLink(args.port)
        client = Client(link.exchange)
        try:
            if args.command == "label":
                print(client.label())
            else:
                for name, value in (client.info() if args.command == "info" else client.status()).items():
                    print(f"{name}: {value}")
        finally:
            link.close()
        return 0

    link, client, info = open_in_setup(args.port)
    try:
        if args.command == "setup":
            print(f"{info['device_id']} is in setup.")
        elif args.command == "finish":
            _finish(client, False)
        elif args.command == "config":
            return _run_config(client, args)
        elif args.command == "model":
            if args.default:
                client.use_default_model()
            else:
                print(f"Installed model {client.upload('MODEL', data, info['max_message'], _progress)}")
            _finish(client, args.stay)
        elif args.command == "firmware":
            print(f"Installed firmware {client.upload('FIRMWARE', data, info['max_message'], _progress)}")
            _finish(client, args.stay)
        elif args.command == "factory-reset":
            client.factory_reset()
            print("Configuration erased. The receiver is restarting.")
    finally:
        link.close()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, SetupError, TimeoutError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1) from error
