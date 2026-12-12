from array import array
import io
import queue
import struct
import threading

import pytest

from ml_pipeline.data_collection.serial_collector import (
    STOP,
    _ReadDiagnostics,
    _capture_sampling_metadata,
    _format_handshake_timeout,
    _reader,
    _receive_session_frame,
    _record_status_frame,
    _stat_ping_replies,
    _update_csi_baseline,
    open_serial_port,
)
from ml_pipeline.data_collection import serial_collector
from ml_pipeline.preprocessing.sampling import gap_threshold_us
from ml_pipeline.data_collection.protocol import (DEVICE_STATE, STATUS_PAYLOAD_SIZE, Frame, FrameDecoder,
    csi_fields, encode_frame, encode_start_ack, encode_status)
from ml_pipeline.data_collection.host_session import HostSession


def test_timestamp_jump_resets_sequence_and_counter_baselines():
    threshold = gap_threshold_us(10_000, 5)
    frames = []
    for seq, timestamp in [(100, 1_000_000), (8_620, 48_150_000), (8_621, 48_160_000)]:
        payload = struct.pack('<IQBbH', seq, timestamp, 1, -40, 2) + b'\x01\x02'
        frames.append(encode_frame(1, payload))
    decoder = FrameDecoder()
    decoded = decoder.feed(b''.join(frames))
    previous_seq, previous_counters, previous_timestamp = 100, [4, 5], None
    sequence_gaps = 0
    timestamp_jumps = []
    for row, frame in enumerate(decoded, start=1):
        seq, stamp, *_ = csi_fields(frame.payload)
        previous_seq, previous_counters, missing, jump = _update_csi_baseline(
            previous_seq, previous_counters, previous_timestamp, seq, stamp, threshold, row=row
        )
        sequence_gaps += missing
        if jump:
            timestamp_jumps.append(jump)
        previous_timestamp = stamp
    assert sequence_gaps == 0
    assert timestamp_jumps == [{
        'before_us': 1_000_000, 'after_us': 48_150_000,
        'duration_s': 47.15, 'row': 2, 'seq_missing': 8_519,
    }]
    assert previous_seq == 8_621
    assert previous_counters is None


def test_backward_timestamp_step_is_recorded_as_jump():
    # Old receiver firmware stepped the CSI clock back about 2**32 us after 63 frames.
    threshold = gap_threshold_us(10_000, 5)
    before, after = 5_084_033_903, 788_994_570
    seq, counters, missing, jump = _update_csi_baseline(62, [1], before, 63, after, threshold, row=64)
    assert missing == 0 and counters is None and seq == 63
    assert jump == {'before_us': before, 'after_us': after,
                    'duration_s': (after - before) / 1_000_000, 'row': 64, 'seq_missing': 0}


def test_collector_sampling_metadata_uses_longest_segment():
    times = array('Q', [i * 10_000 for i in range(10)] +
                  [47_230_000 + i * 10_000 for i in range(994)])
    fs, segment = _capture_sampling_metadata(times)
    assert fs == pytest.approx(100)
    assert segment['rows'] == 994
    assert segment['duration_s'] == pytest.approx(9.93)
    assert segment['start_timestamp_us'] == 47_230_000


def _stat_row(uptime_us, rx, ping_ok):
    row = [0] * 14
    row[0], row[1], row[7] = uptime_us, rx, ping_ok
    return row


def test_stat_ping_replies_spans_the_32_bit_uptime_wrap():
    # test854: STAT uptime is esp_timer_get_time() cut to 32 bits; the counters kept growing.
    # Treating the wrap as a reboot counted ping_ok twice (190 replies/s at 100 Hz).
    start = 2**32 - 2_500_000
    rows = [_stat_row((start + i * 1_000_000) & 0xFFFFFFFF, 26_000 + 100 * i, 25_000 + 100 * i)
            for i in range(6)]
    assert rows[3][0] < rows[2][0]  # The wrap happens inside the capture.
    elapsed, replies = _stat_ping_replies(rows)
    assert elapsed == pytest.approx(5.0)
    assert replies == 500


def test_stat_ping_replies_counts_a_reboot_from_the_new_epoch():
    rows = [_stat_row(60_000_000, 6_000, 5_900), _stat_row(61_000_000, 6_100, 6_000),
            _stat_row(4_000_000, 300, 250), _stat_row(5_000_000, 400, 350)]
    elapsed, replies = _stat_ping_replies(rows)
    assert elapsed == pytest.approx(2.0)  # The interval across the reboot is unknown.
    assert replies == 100 + 250 + 100


def test_handshake_timeout_reports_shared_decoder_and_raw_reader_diagnostics():
    decoder = FrameDecoder()
    valid = encode_frame('STATUS', bytes(STATUS_PAYLOAD_SIZE))
    corrupt = bytearray(encode_frame('LOG', b'bad'))
    corrupt[-1] ^= 1
    received = bytes(corrupt) + valid
    assert len(decoder.feed(received)) == 1
    reader = _ReadDiagnostics()
    reader.record(received)
    host = HostSession(lambda _: None, lambda _: None, heartbeat_timeout_ms=5000)
    host.discarded_before_ack = 2
    message = _format_handshake_timeout(TimeoutError('handshake expired'), decoder, reader, host)
    assert f'received_bytes={len(received)}' in message
    assert 'frames=[STATUS=1]' in message
    assert 'crc_errors=1' in message and 'version_errors=0' in message
    assert 'discarded_before_ack=2' in message
    assert message.endswith(f'last32_hex={received[-32:].hex(" ")}')


def test_serial_reader_writes_exact_received_bytes_to_optional_raw_dump():
    stop = threading.Event()
    payload = b'\x00\xc3\x5a\xffdiagnostic-bytes'

    class FakeSerial:
        def read(self, _size):
            stop.set()
            return payload

    chunks = queue.Queue()
    raw_dump = io.BytesIO()
    _reader(FakeSerial(), chunks, stop, {}, _ReadDiagnostics(), raw_dump)
    assert raw_dump.getvalue() == payload
    assert chunks.get_nowait() == payload
    assert chunks.get_nowait() is STOP


def test_last_status_metadata_keeps_all_fields_and_counts_each_status():
    metadata = {'status_count': 0, 'last_status': None}
    payload = encode_status(DEVICE_STATE['IDLE'], True, 123, 0, 0, 10, 4, 1, 2, 3, 5)
    frame = Frame('STATUS', payload)
    _record_status_frame(frame, metadata)
    _record_status_frame(frame, metadata)
    assert metadata['status_count'] == 2
    assert metadata['last_status'] == {
        'state': DEVICE_STATE['IDLE'], 'wifi_connected': True, 'uptime_us': 123, 'reason': 0,
        'session_id': 0, 'rx_bytes': 10, 'frames_ok': 4, 'crc_errors': 1,
        'version_errors': 2, 'cmd_dropped': 3, 'ack_send_fail': 5,
    }


def _metadata():
    return {'status_count': 0, 'last_status': None}


def test_handshake_receiver_decodes_every_chunk_even_when_frames_span_chunks():
    """Regression: chunks taken while no frame was pending were silently dropped."""
    csi = encode_frame('CSI', struct.pack('<IQBbH', 1, 2, 6, -40, 2) + bytes([1, 2]))
    ack = encode_frame('START_ACK', encode_start_ack(0x1234, 0, 'fw', 99))
    stream = b'boot text\r\n' + csi + ack
    chunks = queue.Queue()
    for offset in range(0, len(stream), 5):  # No chunk holds a complete frame.
        chunks.put(stream[offset:offset + 5])
    decoder, pending = FrameDecoder(), []

    received = []
    while (frame := _receive_session_frame(chunks, decoder, pending, {}, _metadata(), .01)) is not None:
        received.append(frame.type)

    assert received == ['CSI', 'START_ACK']
    assert decoder.frames_by_type == {'CSI': 1, 'START_ACK': 1}


def test_handshake_receiver_completes_host_session_start():
    chunks, decoder, pending, sent = queue.Queue(), FrameDecoder(), [], []

    def send(data):
        sent.append(data)
        if len(sent) == 1:  # Device answers the first START in two partial reads.
            ack = encode_frame('START_ACK', encode_start_ack(7, 0, 'fw', 1))
            chunks.put(ack[:4])
            chunks.put(ack[4:])

    session = HostSession(send, lambda t: _receive_session_frame(chunks, decoder, pending, {}, _metadata(), t),
                          heartbeat_timeout_ms=5000, ack_timeout_s=.05, retry_interval_s=1, start_timeout_s=1,
                          session_id_factory=lambda: 7)

    assert session.start()['session_id'] == 7


def test_handshake_receiver_returns_none_on_timeout_and_raises_when_reader_stops():
    chunks = queue.Queue()
    assert _receive_session_frame(chunks, FrameDecoder(), [], {}, _metadata(), .01) is None
    chunks.put(STOP)
    with pytest.raises(Exception, match='serial reader stopped'):
        _receive_session_frame(chunks, FrameDecoder(), [], {}, _metadata(), .01)


class _ControlLines:
    """Fake pyserial port that records the (DTR, RTS) states the board sees."""

    def __init__(self, platform):
        self.platform = platform
        self.port = self.timeout = None
        self.is_open = False
        self.seen = []
        self._dtr = self._rts = True  # pyserial's defaults

    def _changed(self):
        if self.is_open:
            self.seen.append((self._dtr, self._rts))

    @property
    def dtr(self):
        return self._dtr

    @dtr.setter
    def dtr(self, value):
        self._dtr = value
        self._changed()

    @property
    def rts(self):
        return self._rts

    @rts.setter
    def rts(self, value):
        self._rts = value
        self._changed()

    def open(self):
        self.is_open = True
        if self.platform == 'win32':
            self.seen.append((self._dtr, self._rts))  # Both lines applied at once.
        else:
            # The kernel asserts both lines at open; pyserial then applies DTR, then RTS.
            self.seen += [(True, True), (self._dtr, True), (self._dtr, self._rts)]

    def set_buffer_size(self, **kwargs):
        pass


@pytest.mark.parametrize('platform', ['win32', 'darwin', 'linux'])
def test_opening_the_port_never_resets_the_receiver(monkeypatch, platform):
    lines = _ControlLines(platform)
    monkeypatch.setattr(serial_collector.serial, 'Serial', lambda: lines)
    open_serial_port('port', platform=platform)
    # USB Serial/JTAG resets the chip while RTS is asserted and DTR is not.
    assert (False, True) not in lines.seen
    assert lines.seen[-1] == (False, False)
