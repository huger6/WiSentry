"""Capture CSI and device diagnostics from the ESP32 serial stream."""
from __future__ import annotations

import argparse
from array import array
import csv
import ctypes
import ctypes.wintypes
import json
import queue
import re
import struct
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import serial
from ml_pipeline.data_collection.protocol import VERSION, FrameDecoder, UnsupportedProtocolVersion, csi_fields
from ml_pipeline.data_collection.host_session import HostSession
from ml_pipeline.dataset_status import update_dataset_status
from ml_pipeline.preprocessing.config import DEFAULT_SEGMENT_GAP_FACTOR
from ml_pipeline.preprocessing.sampling import (capture_segments, estimate_sampling,
    gap_threshold_us, is_timestamp_gap)
from ml_pipeline.shared.rooms import ROOMS_FILE, find_setup, load_rooms

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / 'dataset' / 'raw'
GENERATION_FILE = PROJECT_DIR / 'generation.txt'
FIRMWARE_DIR = PROJECT_DIR / 'firmware'
DATASET_FIRMWARE = 'detector'  # firmware/<project> that records datasets; its sdkconfig is read until START_ACK.
DEFAULT_PORT = 'COM7'
STAT_HEADER = [
    'uptime_us', 'rx', 'wrong_mac', 'wrong_len', 'queued', 'queue_full',
    'pool_exhausted', 'ping_ok', 'ping_timeout', 'tx_drops', 'timestamp_source',
    'timer_jitter_us', 'rx_jitter_us', 'heap_free_start',
]
COUNTER_FIELDS = ('rx', 'wrong_mac', 'wrong_len', 'queued', 'queue_full',
                  'pool_exhausted', 'ping_ok', 'ping_timeout', 'tx_drops')
SESSION_FIELDS = ('room', 'setup', 'esp32_position', 'router_position', 'esp32_router_distance',
                  'person_position', 'activity', 'notes')
EVENT_HEADER = ['host_time', 'device_timestamp_us', 'event', 'segment']
WM_QUIT, WM_USER, WM_HOTKEY = 0x0012, 0x0400, 0x0312
PM_NOREMOVE, MOD_NOREPEAT = 0x0000, 0x4000
HOTKEY_ID = 1
STOP = object()


def parse_args():
    parser = argparse.ArgumentParser(description='Capture CSI and diagnostics from ESP32 USB serial.')
    parser.add_argument('--port', default=DEFAULT_PORT)
    parser.add_argument('--label', required=True)
    parser.add_argument('--start-delay', type=float, default=0, help='Seconds to wait before capture starts.')
    parser.add_argument('--duration', type=float, help='Capture duration in seconds; stops and closes files automatically.')
    parser.add_argument('--notes', help='Session notes.')
    parser.add_argument('--room', help='Room name in dataset/rooms.json.')
    parser.add_argument('--setup', help='Board placement: a setup of the room in dataset/rooms.json.')
    parser.add_argument('--esp32-position')
    parser.add_argument('--router-position')
    parser.add_argument('--esp32-router-distance', type=float)
    parser.add_argument('--person-position')
    parser.add_argument('--activity')
    parser.add_argument('--form', action='store_true', help='Prompt for session metadata before the countdown.')
    parser.add_argument('--hotkey', default='F9', help='Global function key for event markers (default: F9). '
                        'Windows only: elsewhere each Enter in the terminal is a marker.')
    parser.add_argument('--segment-plan', type=Path, help='CSV with name,duration columns for sequential segments.')
    parser.add_argument('--output', type=Path, help='Capture CSV path; its logs go to logs/<stem>/ next to it.')
    parser.add_argument('--data-dir', type=Path, default=DATA_DIR,
                        help='Folder that holds <label>/test<N>_....csv and their logs (default: dataset/raw). '
                             'Training reads only dataset/raw, so captures elsewhere stay out of it.')
    parser.add_argument('--raw-dump', type=Path,
                        help='Optional file for the exact bytes read from the serial port (no dataset default).')
    parser.add_argument('--firmware-config', type=Path,
                        help='sdkconfig path (default: firmware/detector/sdkconfig, or the sdkconfig '
                             'of the project named in the receiver\'s firmware ID).')
    parser.add_argument('--session-file', type=Path, help='JSON with room, positions, and distances.')
    parser.add_argument('--subcarrier-mask', help='Optional mask identifier or description for metadata.')
    return parser.parse_args()


def _read_firmware_config(path: Path) -> dict[str, int]:
    keys = ('WIFI_CONNECT_TIMEOUT_MS', 'CSI_SESSION_HEARTBEAT_TIMEOUT_MS',
            'CSI_SESSION_MAX_CONFIG', 'PING_INTERVAL_MS', 'PING_TIMEOUT_MS',
            'PING_PAYLOAD_SIZE', 'CSI_EXPECTED_LEN', 'TELEMETRY_STATS_PERIOD_MS')
    values = {}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('CONFIG_') and '=' in line:
            key, value = line[7:].split('=', 1)
            if key in keys:
                values[key.lower()] = int(value.strip().strip('"'))
    missing = [key for key in keys if key.lower() not in values]
    if missing:
        raise ValueError(f'{path} is missing firmware values: {", ".join(missing)}')
    return values


def _declared_config(path: Path) -> dict:
    """Declared firmware values plus the rates derived from them."""
    declared = _read_firmware_config(path)
    expected_ping_rate = (1000 / declared['ping_interval_ms']
                          if declared['ping_interval_ms'] > 0 else None)
    declared['expected_ping_replies_per_second'] = expected_ping_rate
    declared['expected_csi_sampling_hz'] = expected_ping_rate
    declared['csi_expected_len_bytes'] = declared['csi_expected_len']
    return declared


def firmware_project(firmware_id: str | None) -> str | None:
    """Firmware project folder named by a firmware ID such as 'wisentry_collector/7551e61'.

    Builds from before the firmware/<project> layout send only the version: None.
    """
    if not firmware_id or '/' not in firmware_id:
        return None
    return firmware_id.split('/', 1)[0].removeprefix('wisentry_') or None


def _session_context(args) -> dict:
    context = {}
    if args.session_file:
        context = json.loads(args.session_file.read_text(encoding='utf-8-sig'))
        if not isinstance(context, dict):
            raise ValueError('--session-file must contain a JSON object')
    context = {key: context.get(key) for key in SESSION_FIELDS if key in context}
    for key in SESSION_FIELDS:
        value = getattr(args, key)
        if value is not None:
            context[key] = value
    return context


def room_warning(session: dict, path: Path = ROOMS_FILE) -> str | None:
    """Why this session's board placement is unknown, or None. It never stops a recording."""
    try:
        find_setup(load_rooms(path), session)
    except LookupError as error:
        return f'{error}. Add it to {path.name} or use --setup (docs/rooms.md)'
    except (OSError, ValueError) as error:
        return f'{path.name} cannot be read: {error}'
    return None


def iso_now(timespec: str = 'seconds') -> str:
    return datetime.now().astimezone().isoformat(timespec=timespec)


def _function_key_to_vk(key: str) -> int:
    if not key.upper().startswith('F') or not key[1:].isdigit() or not 1 <= int(key[1:]) <= 24:
        raise ValueError('--hotkey must be a function key such as F9')

    return 0x70 + int(key[1:]) - 1


class _MarkerSource:
    """Event marker presses, timed when they happen and collected by the capture loop."""

    def __init__(self):
        self._presses: queue.Queue = queue.Queue()

    def drain(self) -> list[datetime]:
        """Return and clear all press times (wall clock, captured at the key press)."""
        presses = []
        while True:
            try:
                presses.append(self._presses.get_nowait())
            except queue.Empty:
                return presses


class GlobalHotkey(_MarkerSource):
    """Register and pump on the SAME thread; WM_HOTKEY goes to the registering thread."""

    def __init__(self, key: str):
        super().__init__()
        self.key = key
        self._vk = _function_key_to_vk(key)
        self._ready = threading.Event()
        self._error: OSError | None = None
        self._thread_id: int | None = None
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> 'GlobalHotkey':
        self._thread.start()
        self._ready.wait()
        if self._error:
            raise self._error
        return self

    def stop(self) -> None:
        if self._thread_id is not None:
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
        self._thread.join(timeout=1)

    def _run(self) -> None:
        user32 = ctypes.windll.user32
        message = ctypes.wintypes.MSG()
        self._thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        user32.PeekMessageW(ctypes.byref(message), None, WM_USER, WM_USER, PM_NOREMOVE)
        if not user32.RegisterHotKey(None, HOTKEY_ID, MOD_NOREPEAT, self._vk):
            self._error = OSError(f'Could not register global hotkey {self.key}; it may already be in use')
            self._ready.set()
            return
        self._ready.set()
        try:
            while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
                if message.message == WM_HOTKEY:
                    self._presses.put(datetime.now().astimezone())
        finally:
            user32.UnregisterHotKey(None, HOTKEY_ID)


class TerminalMarker(_MarkerSource):
    """Markers typed in the collector's own terminal: each Enter is one marker.

    Used where GlobalHotkey cannot work, because it relies on the Windows API (macOS, Linux).
    The terminal must have the keyboard focus.
    """

    def __init__(self, stream=None):
        super().__init__()
        self._stream = stream if stream is not None else sys.stdin
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> 'TerminalMarker':
        # Enter pressed during the countdown would otherwise become markers at the start.
        if self._stream is sys.stdin and sys.stdin.isatty():
            import termios
            termios.tcflush(sys.stdin, termios.TCIFLUSH)
        self._thread.start()
        return self

    def stop(self) -> None:
        pass                                  # A blocked read cannot be interrupted; the thread is a daemon.

    def _run(self) -> None:
        while self._stream.readline():        # One line per Enter; empty at end of input.
            self._presses.put(datetime.now().astimezone())


def event_markers(key: str) -> _MarkerSource:
    """The marker source of this platform: the global function key on Windows, Enter elsewhere."""
    return GlobalHotkey(key) if sys.platform == 'win32' else TerminalMarker()


def marker_hint(key: str) -> str:
    """How to mark an event on this platform, for the start message."""
    return f'Press global {key}' if sys.platform == 'win32' else 'Press Enter in this terminal'


class EventLog:
    def __init__(self, path: Path):
        self._file = path.open('w', newline='', encoding='utf-8')
        self._writer = csv.writer(self._file)
        self._writer.writerow(EVENT_HEADER)

    def write(self, event: str, segment: str = '', device_timestamp='',
              when: datetime | None = None) -> None:
        stamp = when.isoformat(timespec='milliseconds') if when else iso_now('milliseconds')
        self._writer.writerow([stamp, device_timestamp, event, segment])
        self._file.flush()

    def close(self) -> None:
        self._file.close()


def _beep():
    try:
        import winsound
        winsound.MessageBeep()
    except (ImportError, RuntimeError):
        print('\a', end='', flush=True)


def _metadata_form(args):
    for field in SESSION_FIELDS:
        value = getattr(args, field)
        answer = input(f'{field.replace("_", " ").title()} [{value or ""}]: ').strip()
        if answer:
            setattr(args, field, float(answer) if field == 'esp32_router_distance' else answer)


def _segments(path):
    if path is None:
        return []
    with path.open(newline='', encoding='utf-8-sig') as source:
        rows = list(csv.DictReader(source))
    result = []
    for row in rows:
        name = (row.get('name') or '').strip()
        duration = float(row.get('duration', ''))
        if not name or duration <= 0:
            raise ValueError('Each segment-plan row needs a name and positive duration')
        result.append((name, duration))
    return result


def _unique_path(path: Path) -> Path:
    def available(candidate):
        companion = candidate.parent / 'logs' / candidate.stem
        return (not candidate.exists() and
                not candidate.with_name(f'{candidate.stem}.events.csv').exists() and
                not companion.exists())
    if available(path):
        return path
    for index in range(1, 10000):
        candidate = path.with_name(f'{path.stem}_{index}{path.suffix}')
        if available(candidate):
            return candidate
    raise FileExistsError(f'Could not find an unused capture name for {path}')


def get_next_generation(data_dir: Path | None = None):
    """Reserve the next capture number. It counts captures in dataset/raw and in ``data_dir``,
    so captures recorded elsewhere (--data-dir) never share a number with dataset ones."""
    data_dir = data_dir or DATA_DIR
    data_dir.mkdir(parents=True, exist_ok=True)
    try:
        current_generation = int(GENERATION_FILE.read_text(encoding='utf-8-sig').strip())
    except FileNotFoundError:
        current_generation = 0
    except ValueError as exc:
        raise ValueError(f"'{GENERATION_FILE}' does not contain a valid generation number") from exc
    generations = []
    pattern = re.compile(r'^test(\d+)_.*\.csv$')
    for folder in {DATA_DIR, data_dir}:
        for path in folder.rglob('*.csv') if folder.is_dir() else ():
            match = pattern.match(path.name)
            if match:
                generations.append(int(match.group(1)))
    next_generation = max(current_generation, max(generations, default=0)) + 1
    GENERATION_FILE.write_text(f'{next_generation}\n', encoding='utf-8')
    return next_generation


def open_serial_port(port, platform=sys.platform):
    # Opening the port must not reset the receiver: its USB Serial/JTAG resets the chip when
    # RTS is asserted while DTR is not. Windows opens with both lines in the state set here.
    # macOS and Linux assert both lines when the port opens, and pyserial then releases DTR
    # before RTS, which resets the board (every capture on the Mac started with a reboot):
    # there, keep both asserted through open() and release RTS first.
    connection = serial.Serial()
    connection.port = port
    connection.timeout = 0.2
    if platform == 'win32':
        connection.dtr = False
        connection.rts = False
        connection.open()
    else:
        connection.dtr = True
        connection.rts = True
        connection.open()
        connection.rts = False
        connection.dtr = False
    try:
        connection.set_buffer_size(rx_size=1024 * 1024)
    except (AttributeError, serial.SerialException, OSError):
        pass  # Driver does not expose a configurable RX buffer; chunked reads still apply.
    return connection


def _write_metadata(path: Path, value: dict) -> None:
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


class _ReadDiagnostics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.rx_bytes = 0
        self.last_bytes = bytearray()

    def record(self, data: bytes) -> None:
        with self._lock:
            self.rx_bytes += len(data)
            self.last_bytes.extend(data)
            del self.last_bytes[:-32]

    def snapshot(self) -> tuple[int, bytes]:
        with self._lock:
            return self.rx_bytes, bytes(self.last_bytes)


def _format_handshake_timeout(exc: TimeoutError, decoder: FrameDecoder,
                              read_diagnostics: _ReadDiagnostics,
                              host_session: HostSession) -> str:
    frames = ', '.join(f'{kind}={count}' for kind, count in sorted(decoder.frames_by_type.items())) or 'none'
    rx_bytes, raw_tail = read_diagnostics.snapshot()
    tail = raw_tail.hex(' ') or 'none'
    return (f'{exc}; received_bytes={rx_bytes}; frames=[{frames}]; '
            f'crc_errors={decoder.crc_errors}; version_errors={decoder.version_errors}; '
            f'discarded_before_ack={host_session.discarded_before_ack}; last32_hex={tail}')


def _record_status_frame(frame, metadata: dict) -> None:
    if frame.type != 'STATUS':
        return
    metadata['status_count'] += 1
    try:
        metadata['last_status'] = HostSession.status(frame.payload)
    except ValueError:
        metadata['last_status'] = {'invalid_payload_hex': frame.payload.hex()}


def _receive_session_frame(chunks: queue.Queue, decoder: FrameDecoder, pending_frames: list,
                           reader_result: dict, metadata: dict, timeout: float):
    """Return the next decoded frame for the handshake, or None when no bytes arrive in time.

    Every chunk taken from the queue must be fed to the decoder: a chunk may hold
    only part of a frame, and dropping it loses the bytes for good.
    """
    while not pending_frames:
        try:
            chunk = chunks.get(timeout=max(.01, timeout))
        except queue.Empty:
            if reader_result.get('error'):
                raise reader_result['error']
            return None
        if chunk is STOP:
            raise reader_result.get('error') or serial.SerialException('serial reader stopped')
        pending_frames.extend(decoder.feed(chunk))
    frame = pending_frames.pop(0)
    _record_status_frame(frame, metadata)
    return frame


def _reader(connection, chunks: queue.Queue, stop: threading.Event, result: dict,
            diagnostics: _ReadDiagnostics, raw_dump=None) -> None:
    """Dedicated serial reader; data is handed off in chunks for decode and disk work."""
    try:
        while not stop.is_set():
            data = connection.read(64 * 1024)
            if data:
                diagnostics.record(data)
                if raw_dump is not None:
                    raw_dump.write(data)
                chunks.put(data)
    except Exception as exc:
        # Closing the port from the main thread can interrupt an in-flight read.
        # Treat exceptions during requested shutdown as an expected reader exit.
        if not stop.is_set():
            result['error'] = exc
    finally:
        chunks.put(STOP)


def _disk_writer(path: Path, stats_path: Path, log_path: Path, writes: queue.Queue,
                 finished: threading.Event) -> None:
    with path.open('w', newline='', encoding='utf-8') as csv_file, \
            stats_path.open('w', newline='', encoding='utf-8') as stats_file, \
            log_path.open('w', encoding='utf-8', errors='replace') as log_file:
        csi_writer, stats_writer = csv.writer(csv_file), csv.writer(stats_file)
        stats_writer.writerow(STAT_HEADER)
        while True:
            item = writes.get()
            try:
                if item is STOP:
                    break
                kind, value = item
                if kind == 'CSI':
                    csi_writer.writerow(value)
                elif kind == 'STAT':
                    stats_writer.writerow(value)
                elif kind == 'LOG':
                    log_file.write(value)
                if kind in ('CSI', 'STAT', 'LOG'):
                    (csv_file if kind == 'CSI' else stats_file if kind == 'STAT' else log_file).flush()
            finally:
                writes.task_done()
    finished.set()


def _counter_delta(previous: list[int] | None, current: list[int]) -> list[int]:
    if previous is None:
        return [0] * len(current)
    return [(new - old) & 0xFFFFFFFF for old, new in zip(previous, current)]


def _stat_ping_replies(stat_samples: list[list[int]]) -> tuple[float, int]:
    """Seconds covered by the STAT rows, and the ping replies counted in them.

    STAT's uptime is ``esp_timer_get_time()`` cut to 32 bits, so it wraps every 71.6 minutes
    while the counters keep growing. A reboot also sends the uptime back, but restarts the
    counters too: ``rx`` counts every CSI callback, about 100 per second, so it tells them apart.
    """
    uptime, rx, ping_ok = (STAT_HEADER.index(name) for name in ('uptime_us', 'rx', 'ping_ok'))
    elapsed_us = replies = 0
    for previous, current in zip(stat_samples, stat_samples[1:]):
        if current[uptime] < previous[uptime] and current[rx] < previous[rx]:
            replies += current[ping_ok]  # Reboot: count from the new counter epoch.
            continue
        elapsed_us += (current[uptime] - previous[uptime]) & 0xFFFFFFFF
        replies += (current[ping_ok] - previous[ping_ok]) & 0xFFFFFFFF
    return elapsed_us / 1_000_000, replies


def _update_csi_baseline(previous_seq: int | None, previous_counters: list[int] | None,
                         previous_timestamp: int | None, seq: int, timestamp: int,
                         max_gap_us: float, row: int = 0) -> tuple[int | None, list[int] | None, int, dict | None]:
    """Reset sequence/stat baselines across a timestamp discontinuity."""
    jump = None
    missing = 0
    if previous_timestamp is not None and is_timestamp_gap(previous_timestamp, timestamp, max_gap_us):
        seq_missing = ((seq - previous_seq - 1) & 0xFFFFFFFF) if previous_seq is not None else 0
        if seq_missing >= 0x80000000:
            seq_missing = 0
        jump = {'before_us': previous_timestamp, 'after_us': timestamp,
                'duration_s': (timestamp - previous_timestamp) / 1_000_000,
                'row': row, 'seq_missing': seq_missing}
        previous_seq = previous_counters = None
    elif previous_seq is not None:
        missing = (seq - previous_seq - 1) & 0xFFFFFFFF
        if missing >= 0x80000000:
            missing = 0
    return seq, previous_counters, missing, jump


def _capture_sampling_metadata(timestamps: array) -> tuple[float | None, dict]:
    if len(timestamps) < 2:
        return None, {'rows': len(timestamps), 'duration_s': 0.0,
                      'start_timestamp_us': int(timestamps[0]) if timestamps else None}
    _, _, segment = capture_segments(timestamps, DEFAULT_SEGMENT_GAP_FACTOR)
    selected = timestamps[segment.start:segment.end]
    stats = estimate_sampling(selected)
    return stats.frequency_hz, {'rows': segment.rows, 'duration_s': segment.duration_s,
                                'start_timestamp_us': int(selected[0])}


def main():
    args = parse_args()
    if args.start_delay < 0 or (args.duration is not None and args.duration <= 0):
        raise ValueError('--start-delay must be nonnegative and --duration must be positive')
    firmware_path = args.firmware_config or FIRMWARE_DIR / DATASET_FIRMWARE / 'sdkconfig'
    declared = _declared_config(firmware_path)
    expected_ping_rate = declared['expected_ping_replies_per_second']
    session_context = _session_context(args)
    for key, value in session_context.items():
        if getattr(args, key) is None:
            setattr(args, key, value)
    segments = _segments(args.segment_plan)
    if args.form:
        _metadata_form(args)
    warning = room_warning(_session_context(args))
    if warning:
        print(f'WARNING: {warning}', flush=True)
    generation = get_next_generation(args.data_dir)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output_path = _unique_path(args.output or args.data_dir / args.label / f'test{generation}_{timestamp}.csv')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Logs sit next to the CSV, where _unique_path, check_recording and training look for them.
    log_dir = output_path.parent / 'logs' / output_path.stem
    log_dir.mkdir(parents=True, exist_ok=True)
    stats_path = log_dir / f'{output_path.stem}.stats.csv'
    log_path = log_dir / f'{output_path.stem}.log'
    metadata_path = log_dir / f'{output_path.stem}.meta.json'
    events_path = output_path.with_name(f'{output_path.stem}.events.csv')
    started_at = iso_now()
    metadata = {
        'protocol_version': VERSION,
        'session_id': None,
        'firmware_id': None,
        'start_ack': None,
        'discarded_before_ack': 0,
        'session_restarts': 0,
        'status_count': 0,
        'last_status': None,
        'port': args.port,
        'subcarrier_mask': args.subcarrier_mask,
        'session': _session_context(args),
        'firmware_config': {'path': str(firmware_path), 'declared': declared},
        'start_time': started_at,
        'start_delay_seconds': args.start_delay,
        'disconnect_gaps': [],
    }
    _write_metadata(metadata_path, metadata)
    countdown_deadline = time.monotonic() + args.start_delay
    shown = None
    while time.monotonic() < countdown_deadline:
        remaining = int(countdown_deadline - time.monotonic() + .999)
        if remaining != shown:
            print(f'Capture starts in {remaining}...', flush=True)
            _beep()
            shown = remaining
        time.sleep(min(.1, max(0, countdown_deadline - time.monotonic())))
    _beep()
    metadata['start_time'] = iso_now()
    _write_metadata(metadata_path, metadata)
    print(f'Listening on {args.port}; saving CSI to {output_path}. {marker_hint(args.hotkey)} to mark events; Ctrl+C stops capture.')
    hotkey = event_markers(args.hotkey).start()
    events = EventLog(events_path)
    writes: queue.Queue = queue.Queue(maxsize=8192)
    writer_done = threading.Event()
    writer = threading.Thread(target=_disk_writer,
                              args=(output_path, stats_path, log_path, writes, writer_done), daemon=True)
    writer.start()
    sequence_gaps = device_loss = unexplained_loss = total_samples = 0
    total_frames = crc_errors = resyncs = 0
    previous_seq = None
    previous_counters = None
    session_started = time.monotonic()
    capture_duration = args.duration if args.duration is not None else (sum(d for _, d in segments) if segments else None)
    session_deadline = session_started + capture_duration if capture_duration is not None else None
    last_device_timestamp = ''
    last_channel = last_rssi = None
    summaries = {}
    csi_timestamp_values = array('Q')
    timestamp_jumps = []
    csi_lengths = {}
    stat_samples = []
    segment_index = 0
    segment_deadline = session_started + segments[0][1] if segments else None
    def current_segment():
        return segments[segment_index][0] if segments else ''

    def drain_markers():
        for pressed_at in hotkey.drain():
            events.write('marker', current_segment(), last_device_timestamp, pressed_at)
            _beep()

    if segments:
        _beep()
        events.write('segment_start', segments[0][0])
    rate_window = session_started
    window_frames = window_samples = 0
    disconnect_start = None
    capture_start_monotonic = None
    raw_dump = args.raw_dump.open('wb') if args.raw_dump else None
    try:
        while True:
            if session_deadline is not None and time.monotonic() >= session_deadline:
                if capture_start_monotonic is not None:
                    _beep()  # Duration over while reconnecting.
                break
            drain_markers()
            connection = None
            reader_thread = None
            reader_stop = threading.Event()
            chunks: queue.Queue = queue.Queue(maxsize=128)
            reader_result: dict = {}
            read_diagnostics = _ReadDiagnostics()
            try:
                connection = open_serial_port(args.port)
                connection.reset_input_buffer()
                metadata['serial_port_opened_at'] = iso_now()
                _write_metadata(metadata_path, metadata)
                if disconnect_start is not None:
                    end = iso_now()
                    metadata['disconnect_gaps'].append({'start': disconnect_start, 'end': end})
                    disconnect_start = None
                    _write_metadata(metadata_path, metadata)
                    # Device counters and sequence numbers can restart after reset.
                    previous_seq = previous_counters = None
                decoder = FrameDecoder()
                pending_frames = []
                reader_thread = threading.Thread(target=_reader,
                    args=(connection, chunks, reader_stop, reader_result, read_diagnostics, raw_dump), daemon=True)
                reader_thread.start()
                print(f'Connected to {args.port}.')
                def receive_session_frame(timeout):
                    return _receive_session_frame(chunks, decoder, pending_frames,
                                                  reader_result, metadata, timeout)

                host_session = HostSession(
                    connection.write, receive_session_frame,
                    heartbeat_timeout_ms=declared['csi_session_heartbeat_timeout_ms'],
                    start_timeout_s=declared['wifi_connect_timeout_ms'] / 1000,
                )
                try:
                    ack = host_session.start()
                except TimeoutError as exc:
                    raise TimeoutError(_format_handshake_timeout(
                        exc, decoder, read_diagnostics, host_session)) from exc
                ack_host_time = iso_now('milliseconds')
                first_start_ack = metadata['start_ack'] is None
                metadata.update({
                    'session_id': host_session.session_id,
                    'firmware_id': host_session.firmware_id,
                    'start_ack': {'host_time': ack_host_time,
                                  'device_timestamp_us': ack['device_timestamp_us'],
                                  'status': ack['status']},
                    'discarded_before_ack': metadata['discarded_before_ack'] + host_session.discarded_before_ack,
                    'session_restarts': metadata['session_restarts'] + (0 if first_start_ack else 1),
                })
                _write_metadata(metadata_path, metadata)
                if first_start_ack:
                    metadata['start_time'] = ack_host_time
                    # Say which firmware project is flashed, and read the declared values
                    # from that project's sdkconfig unless --firmware-config chose one.
                    project = firmware_project(host_session.firmware_id)
                    print(f'Receiver firmware: {host_session.firmware_id}', flush=True)
                    project_config = FIRMWARE_DIR / project / 'sdkconfig' if project else None
                    if (args.firmware_config is None and project_config is not None
                            and project_config != firmware_path and project_config.is_file()):
                        firmware_path = project_config
                        declared = _declared_config(firmware_path)
                        expected_ping_rate = declared['expected_ping_replies_per_second']
                        metadata['firmware_config'] = {'path': str(firmware_path), 'declared': declared}
                    _write_metadata(metadata_path, metadata)
                # The ACK establishes a fresh sequence/counter epoch and starts planned duration.
                previous_seq = previous_counters = None
                last_device_timestamp = str(ack['device_timestamp_us'])
                if first_start_ack:
                    capture_start_monotonic = time.monotonic()
                    session_started = capture_start_monotonic
                    session_deadline = session_started + capture_duration if capture_duration is not None else None
                    segment_deadline = session_started + segments[0][1] if segments else None
                    rate_window = session_started
                while True:
                    now = time.monotonic()
                    host_session.heartbeat_if_due()
                    if session_deadline is not None and now >= session_deadline:
                        _beep()  # The planned duration is over: tell the person recording.
                        raise StopIteration
                    if segments and segment_index + 1 < len(segments) and now >= segment_deadline:
                        segment_index += 1
                        segment_deadline += segments[segment_index][1]
                        _beep()
                        events.write('segment_start', segments[segment_index][0], last_device_timestamp)
                    drain_markers()
                    if pending_frames:
                        frames, pending_frames = pending_frames, []
                    else:
                        try:
                            data = chunks.get(timeout=min(.2, max(.01, session_deadline - now)) if session_deadline else .2)
                        except queue.Empty:
                            if reader_result.get('error'):
                                raise reader_result['error']
                            continue
                        if data is STOP:
                            raise reader_result.get('error') or serial.SerialException('serial reader stopped')
                        frames = decoder.feed(data)
                    for frame in frames:
                        total_frames += 1
                        window_frames += 1
                        if frame.type == 'CSI':
                            try:
                                seq, timestamp_us, channel, rssi, csi = csi_fields(frame.payload)
                            except ValueError:
                                continue
                            max_timestamp_gap_us = gap_threshold_us(declared['ping_interval_ms'] * 1000,
                                                                     DEFAULT_SEGMENT_GAP_FACTOR)
                            previous_seq, previous_counters, missing, jump = _update_csi_baseline(
                                previous_seq, previous_counters,
                                int(last_device_timestamp) if last_device_timestamp else None,
                                seq, int(timestamp_us), max_timestamp_gap_us, total_samples + 1)
                            if jump is not None:
                                timestamp_jumps.append(jump)
                            else:
                                sequence_gaps += missing
                            last_device_timestamp = timestamp_us
                            csi_timestamp_values.append(int(timestamp_us))
                            csi_lengths[len(csi)] = csi_lengths.get(len(csi), 0) + 1
                            last_channel, last_rssi = channel, rssi
                            if 'start' not in summaries:
                                summaries['start'] = {'device_timestamp_us': timestamp_us,
                                                      'channel': channel, 'rssi_dbm': rssi}
                            bucket = summaries.setdefault('active', {'channels': {}, 'rssi': []})
                            bucket['channels'][str(channel)] = bucket['channels'].get(str(channel), 0) + 1
                            bucket['rssi'].append(rssi)
                            total_samples += 1
                            values = [value if value < 128 else value - 256 for value in csi]
                            writes.put(('CSI', ['CSI', timestamp_us, channel, *values]))
                            window_samples += 1
                        elif frame.type == 'STAT' and len(frame.payload) == 56:
                            row = list(struct.unpack('<14I', frame.payload))
                            stat_samples.append(row)
                            writes.put(('STAT', row))
                            deltas = _counter_delta(previous_counters, row)
                            if previous_counters is not None:
                                idx = {name: i for i, name in enumerate(STAT_HEADER)}
                                device_loss += sum(deltas[idx[name]] for name in
                                                   ('queue_full', 'pool_exhausted', 'tx_drops'))
                                unexplained_loss = sequence_gaps - min(sequence_gaps, device_loss)
                            previous_counters = row
                        elif frame.type == 'LOG':
                            writes.put(('LOG', frame.payload.decode('utf-8', errors='replace')))
                        elif frame.type == 'STATUS':
                            _record_status_frame(frame, metadata)
                            host_session.check_status(frame.payload)
                    now = time.monotonic()
                    if now - rate_window >= 1:
                        elapsed = now - rate_window
                        frames_rate = window_frames / elapsed
                        sample_rate = window_samples / elapsed
                        print(f'frames/s={frames_rate:.1f} effective_sampling_hz={sample_rate:.1f} '
                              f'CRC={crc_errors + decoder.crc_errors} '
                              f'resyncs={resyncs + decoder.resyncs} seq_gaps={sequence_gaps} '
                              f'device_loss_explained={min(sequence_gaps, device_loss)} '
                              f'unexplained={unexplained_loss}', flush=True)
                        rate_window, window_frames, window_samples = now, 0, 0
                    crc_errors += decoder.crc_errors
                    resyncs += decoder.resyncs
                    decoder.crc_errors = decoder.resyncs = 0
            except (KeyboardInterrupt, StopIteration):
                break
            except UnsupportedProtocolVersion as exc:
                print(str(exc))
                break
            except TimeoutError as exc:
                if metadata['start_ack'] is None:
                    print(f'Session handshake timed out ({exc}); capture was not started.')
                    break
                if disconnect_start is None:
                    disconnect_start = iso_now()
                print(f'Session handshake timed out ({exc}); retrying in 2 seconds.')
                time.sleep(2)
            except (serial.SerialException, OSError) as exc:
                if disconnect_start is None:
                    disconnect_start = iso_now()
                print(f'Serial port unavailable ({exc}); retrying in 2 seconds.')
                time.sleep(2)
            finally:
                if connection is not None:
                    if 'host_session' in locals() and host_session.session_id is not None:
                        try:
                            host_session.stop()
                        except (serial.SerialException, OSError):
                            pass
                    reader_stop.set()
                    try:
                        connection.close()
                    except (serial.SerialException, OSError):
                        pass
                    if reader_thread is not None:
                        reader_thread.join(timeout=1)
    finally:
        hotkey.stop()
        drain_markers()
        events.close()
        if raw_dump is not None:
            raw_dump.close()
        if disconnect_start is not None:
            metadata['disconnect_gaps'].append({'start': disconnect_start, 'end': None})
        writes.put(STOP)
        writer_done.wait()
        measured_sampling_hz, segment_meta = _capture_sampling_metadata(csi_timestamp_values)
        stat_elapsed, ping_delta = _stat_ping_replies(stat_samples)
        stat_elapsed = stat_elapsed or None
        measured_ping_rate = ping_delta / stat_elapsed if stat_elapsed else None
        dominant_csi_length = max(csi_lengths, key=csi_lengths.get) if csi_lengths else None
        measured = {'effective_sampling_hz': measured_sampling_hz,
                    'ping_replies_per_second': measured_ping_rate,
                    'ping_replies': ping_delta if stat_elapsed else None,
                    'stat_elapsed_seconds': stat_elapsed,
                    'dominant_csi_length_bytes': dominant_csi_length,
                    'csi_length_counts': csi_lengths}
        warnings_out = []
        if expected_ping_rate and measured_ping_rate is not None and abs(measured_ping_rate - expected_ping_rate) / expected_ping_rate > .05:
            warnings_out.append(f"Measured ping replies/s ({measured_ping_rate:.3g}) differs from declared interval rate ({expected_ping_rate:.3g}) by more than 5%.")
        if expected_ping_rate and measured_sampling_hz is not None and abs(measured_sampling_hz - expected_ping_rate) / expected_ping_rate > .05:
            warnings_out.append(f"Measured CSI sampling rate ({measured_sampling_hz:.3g} Hz) differs from declared ping interval rate ({expected_ping_rate:.3g} Hz) by more than 5%.")
        expected_csi_length = declared['csi_expected_len_bytes']
        if expected_csi_length and dominant_csi_length is not None and abs(dominant_csi_length - expected_csi_length) / expected_csi_length > .05:
            warnings_out.append(f"Dominant CSI length ({dominant_csi_length}) differs from declared length ({expected_csi_length}) by more than 5%.")
        for warning in warnings_out:
            print(f'Warning: {warning}', flush=True)
        metadata.update({
            'end_time': iso_now(),
            'frames': total_frames,
            'crc_errors': crc_errors,
            'resyncs': resyncs,
            'status_count': metadata['status_count'],
            'last_status': metadata['last_status'],
            'sequence_gaps': sequence_gaps,
            'timestamp_jumps': timestamp_jumps,
            'segment': segment_meta,
            'device_loss_counters': device_loss,
            'device_loss_explained': min(sequence_gaps, device_loss),
            'unexplained_sequence_gaps': sequence_gaps - min(sequence_gaps, device_loss),
            'channel_rssi_summary': {
                'start': summaries.get('start', {}),
                'end': {'last_channel': last_channel, 'last_rssi_dbm': last_rssi,
                        'channels_seen': summaries.get('active', {}).get('channels', {}),
                        'rssi_min_dbm': min(summaries.get('active', {}).get('rssi', [0])) if last_rssi is not None else None,
                        'rssi_max_dbm': max(summaries.get('active', {}).get('rssi', [0])) if last_rssi is not None else None,
                        'rssi_mean_dbm': (sum(summaries.get('active', {}).get('rssi', [])) / len(summaries['active']['rssi'])) if summaries.get('active', {}).get('rssi') else None},
            },
            'measured': measured,
            'firmware_config_warnings': warnings_out,
            'planned_duration_seconds': capture_duration,
        })
        _write_metadata(metadata_path, metadata)
        update_dataset_status()
        elapsed = max(0.001, time.monotonic() - session_started)
        print(f'Saved capture. frames={total_frames} CRC={crc_errors} resyncs={resyncs} '
              f'seq_gaps={sequence_gaps} device_loss_explained={min(sequence_gaps, device_loss)} '
              f'unexplained={sequence_gaps - min(sequence_gaps, device_loss)} '
              f'average_samples/s={total_samples / elapsed:.2f}')


if __name__ == '__main__':
    main()
