"""Capture CSI and device diagnostics from the ESP32 serial stream."""
from __future__ import annotations

import argparse
import csv
import json
import queue
import re
import struct
import threading
import time
from datetime import datetime
from pathlib import Path

import serial
from ml_pipeline.data_collection.protocol import FrameDecoder, csi_fields

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / 'dataset' / 'raw'
GENERATION_FILE = PROJECT_DIR / 'generation.txt'
DEFAULT_PORT = 'COM19'
STAT_HEADER = [
    'uptime_us', 'rx', 'wrong_mac', 'wrong_len', 'queued', 'queue_full',
    'pool_exhausted', 'ping_ok', 'ping_timeout', 'tx_drops', 'timestamp_source',
    'timer_jitter_us', 'rx_jitter_us', 'heap_free_start',
]
COUNTER_FIELDS = ('rx', 'wrong_mac', 'wrong_len', 'queued', 'queue_full',
                  'pool_exhausted', 'ping_ok', 'ping_timeout', 'tx_drops')
STOP = object()


def parse_args():
    parser = argparse.ArgumentParser(description='Capture CSI and diagnostics from ESP32 USB serial.')
    parser.add_argument('--port', default=DEFAULT_PORT)
    parser.add_argument('--label', default='empty_room')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--ping-interval-ms', type=int, default=1000)
    parser.add_argument('--ping-timeout-ms', type=int, default=500)
    parser.add_argument('--ping-payload-size', type=int, default=16)
    parser.add_argument('--wifi-connect-timeout-ms', type=int, default=30000)
    parser.add_argument('--csi-expected-len', type=int, default=0)
    parser.add_argument('--stats-period-ms', type=int, default=1000)
    parser.add_argument('--subcarrier-mask', help='Optional mask identifier or description for metadata.')
    parser.add_argument('--transport', choices=('uart0', 'usb_serial_jtag'), default='usb_serial_jtag')
    return parser.parse_args()


def get_next_generation():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    try:
        current_generation = int(GENERATION_FILE.read_text(encoding='utf-8-sig').strip())
    except FileNotFoundError:
        current_generation = 0
    except ValueError as exc:
        raise ValueError(f"'{GENERATION_FILE}' does not contain a valid generation number") from exc
    generations = []
    pattern = re.compile(r'^test(\d+)_.*\.csv$')
    for path in DATA_DIR.rglob('*.csv'):
        match = pattern.match(path.name)
        if match:
            generations.append(int(match.group(1)))
    next_generation = max(current_generation, max(generations, default=0)) + 1
    GENERATION_FILE.write_text(f'{next_generation}\n', encoding='utf-8')
    return next_generation


def open_serial_port(port):
    # Ordering is deliberate: some ESP32 boards reset when these are asserted on open.
    connection = serial.Serial()
    connection.port = port
    connection.timeout = 0.2
    connection.dtr = False
    connection.rts = False
    connection.open()
    try:
        connection.set_buffer_size(rx_size=1024 * 1024)
    except (AttributeError, serial.SerialException, OSError):
        pass  # Driver does not expose a configurable RX buffer; chunked reads still apply.
    return connection


def _write_metadata(path: Path, value: dict) -> None:
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


def _reader(connection, chunks: queue.Queue, stop: threading.Event, result: dict) -> None:
    """Dedicated serial reader; data is handed off in chunks for decode and disk work."""
    try:
        while not stop.is_set():
            data = connection.read(64 * 1024)
            if data:
                chunks.put(data)
    except (serial.SerialException, OSError) as exc:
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


def main():
    args = parse_args()
    generation = get_next_generation()
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output_path = args.output or DATA_DIR / args.label / f'test{generation}_{timestamp}.csv'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    log_dir = DATA_DIR / args.label / 'logs' / output_path.stem
    log_dir.mkdir(parents=True, exist_ok=True)
    stats_path = log_dir / f'{output_path.stem}.stats.csv'
    log_path = log_dir / f'{output_path.stem}.log'
    metadata_path = log_dir / f'{output_path.stem}.meta.json'
    started_at = datetime.now().astimezone().isoformat(timespec='seconds')
    metadata = {
        'protocol_version': 1,
        'transport': args.transport,
        'port': args.port,
        'subcarrier_mask': args.subcarrier_mask,
        'firmware_config': {
            'wifi_connect_timeout_ms': args.wifi_connect_timeout_ms,
            'ping_interval_ms': args.ping_interval_ms,
            'ping_timeout_ms': args.ping_timeout_ms,
            'ping_payload_size': args.ping_payload_size,
            'csi_expected_len': args.csi_expected_len,
            'telemetry_stats_period_ms': args.stats_period_ms,
        },
        'start_time': started_at,
        'disconnect_gaps': [],
    }
    _write_metadata(metadata_path, metadata)
    print(f'Listening on {args.port}; saving CSI to {output_path}. Ctrl+C stops capture.')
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
    rate_window = session_started
    window_frames = window_samples = 0
    disconnect_start = None
    try:
        while True:
            connection = None
            reader_thread = None
            reader_stop = threading.Event()
            chunks: queue.Queue = queue.Queue(maxsize=128)
            reader_result: dict = {}
            try:
                connection = open_serial_port(args.port)
                if disconnect_start is not None:
                    end = datetime.now().astimezone().isoformat(timespec='seconds')
                    metadata['disconnect_gaps'].append({'start': disconnect_start, 'end': end})
                    disconnect_start = None
                    _write_metadata(metadata_path, metadata)
                    # Device counters and sequence numbers can restart after reset.
                    previous_seq = previous_counters = None
                decoder = FrameDecoder()
                reader_thread = threading.Thread(target=_reader,
                    args=(connection, chunks, reader_stop, reader_result), daemon=True)
                reader_thread.start()
                print(f'Connected to {args.port}.')
                while True:
                    try:
                        data = chunks.get(timeout=0.5)
                    except queue.Empty:
                        if reader_result.get('error'):
                            raise reader_result['error']
                        continue
                    if data is STOP:
                        raise reader_result.get('error') or serial.SerialException('serial reader stopped')
                    for frame in decoder.feed(data):
                        total_frames += 1
                        window_frames += 1
                        if frame.type == 'CSI':
                            try:
                                seq, timestamp_us, channel, _rssi, csi = csi_fields(frame.payload)
                            except ValueError:
                                continue
                            if previous_seq is not None:
                                missing = (seq - previous_seq - 1) & 0xFFFFFFFF
                                if missing < 0x80000000:
                                    sequence_gaps += missing
                            previous_seq = seq
                            total_samples += 1
                            values = [value if value < 128 else value - 256 for value in csi]
                            writes.put(('CSI', ['CSI', timestamp_us, channel, *values]))
                            window_samples += 1
                        elif frame.type == 'STAT' and len(frame.payload) == 56:
                            row = list(struct.unpack('<14I', frame.payload))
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
            except KeyboardInterrupt:
                break
            except (serial.SerialException, OSError) as exc:
                if disconnect_start is None:
                    disconnect_start = datetime.now().astimezone().isoformat(timespec='seconds')
                print(f'Serial port unavailable ({exc}); retrying in 2 seconds.')
                time.sleep(2)
            finally:
                if connection is not None:
                    reader_stop.set()
                    try:
                        connection.close()
                    except (serial.SerialException, OSError):
                        pass
                    if reader_thread is not None:
                        reader_thread.join(timeout=1)
    finally:
        if disconnect_start is not None:
            metadata['disconnect_gaps'].append({'start': disconnect_start, 'end': None})
        writes.put(STOP)
        writer_done.wait()
        metadata.update({
            'end_time': datetime.now().astimezone().isoformat(timespec='seconds'),
            'frames': total_frames,
            'crc_errors': crc_errors,
            'resyncs': resyncs,
            'sequence_gaps': sequence_gaps,
            'device_loss_counters': device_loss,
            'device_loss_explained': min(sequence_gaps, device_loss),
            'unexplained_sequence_gaps': sequence_gaps - min(sequence_gaps, device_loss),
        })
        _write_metadata(metadata_path, metadata)
        elapsed = max(0.001, time.monotonic() - session_started)
        print(f'Saved capture. frames={total_frames} CRC={crc_errors} resyncs={resyncs} '
              f'seq_gaps={sequence_gaps} device_loss_explained={min(sequence_gaps, device_loss)} '
              f'unexplained={sequence_gaps - min(sequence_gaps, device_loss)} '
              f'average_samples/s={total_samples / elapsed:.2f}')


if __name__ == '__main__':
    main()
