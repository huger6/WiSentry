import struct

import pytest

from ml_pipeline.data_collection.host_session import HostSession
from ml_pipeline.data_collection.protocol import (DEVICE_STATE, STATUS_PAYLOAD_SIZE, Frame, decode_start,
    decode_status, encode_frame, encode_start_ack, encode_status)


class FakeClock:
    def __init__(self): self.now = 0.0
    def __call__(self): return self.now


def test_handshake_discards_old_frames_wrong_sid_and_retries_not_ready():
    clock = FakeClock()
    sent = []
    replies = [
        Frame("CSI", b"old"),
        Frame("STAT", b"old"),
        Frame("LOG", b"old"),
        Frame("START_ACK", encode_start_ack(7, 0, "old", 100)),
        Frame("START_ACK", encode_start_ack(42, 1, "fw", 200)),
    ]
    # The simulated device loses the first OK ACK and only answers the retry.
    def send(packet):
        sent.append(packet)
        if len(sent) == 3:
            replies.append(Frame("START_ACK", encode_start_ack(42, 0, "fw", 300, 3)))
    def receive(timeout):
        if replies: return replies.pop(0)
        clock.now += min(timeout, .2)
        return None
    host = HostSession(send, receive, heartbeat_timeout_ms=4000, session_id_factory=lambda: 42,
                       clock=clock, retry_interval_s=.1, start_timeout_s=3)
    ack = host.start(b"abc")
    assert ack["device_timestamp_us"] == 300
    assert host.discarded_before_ack == 5
    starts = [FrameDecoderSingle(data) for data in sent]
    assert len(starts) >= 3
    assert starts[0].type == 'START' and decode_start(starts[0].payload) == (42, 4000, b'abc')
    assert starts[1].type == 'HEARTBEAT' and starts[1].payload == struct.pack('<I', 0)
    assert all(frame.type == "START" and decode_start(frame.payload) == (42, 4000, b"abc")
               for frame in starts[2:])


class FrameDecoderSingle:
    def __new__(cls, raw):
        from ml_pipeline.data_collection.protocol import FrameDecoder
        return FrameDecoder().feed(raw)[0]


def test_heartbeat_and_stop_are_session_scoped():
    clock = FakeClock(); sent = []
    host = HostSession(sent.append, lambda _: None, heartbeat_timeout_ms=4000,
                       session_id_factory=lambda: 0x1234, clock=clock)
    host.session_id = 0x1234
    assert not host.heartbeat_if_due()
    clock.now = 1.0
    assert host.heartbeat_if_due()
    host.stop()
    from ml_pipeline.data_collection.protocol import FrameDecoder
    frames = []
    decoder = FrameDecoder()
    for packet in sent: frames += decoder.feed(packet)
    assert [(x.type, x.payload) for x in frames] == [
        ("HEARTBEAT", struct.pack("<I", 0x1234)), ("STOP", struct.pack("<I", 0x1234))]
    assert host.session_id is None


def test_start_rejects_invalid_timeouts():
    with pytest.raises(ValueError):
        HostSession(lambda _: None, lambda _: None, heartbeat_timeout_ms=0)


def test_status_roundtrip_includes_active_session_and_queue_drops():
    payload = encode_status(DEVICE_STATE['RUNNING'], True, 123456, 0, 0x1234,
                            100, 20, 3, 1, 9, 2)
    assert len(payload) == STATUS_PAYLOAD_SIZE
    assert decode_status(payload) == {
        'state': DEVICE_STATE['RUNNING'], 'wifi_connected': True, 'uptime_us': 123456,
        'reason': 0, 'session_id': 0x1234, 'rx_bytes': 100, 'frames_ok': 20,
        'crc_errors': 3, 'version_errors': 1, 'cmd_dropped': 9, 'ack_send_fail': 2,
    }
    idle = decode_status(encode_status(DEVICE_STATE['IDLE'], False, 5, 2, 0, 5, 0, 0, 0, 0, 0))
    assert idle['session_id'] == 0


def test_collector_detects_status_mismatch_and_restarts_handshake():
    clock = FakeClock()
    replies = []
    sent = []
    old_session = HostSession(sent.append, lambda _: None, heartbeat_timeout_ms=4000,
                              session_id_factory=lambda: 41, clock=clock)
    old_session.session_id = 41
    mismatch = encode_status(DEVICE_STATE['RUNNING'], True, 100, 0, 40, 1, 1, 0, 0, 0, 0)
    with pytest.raises(TimeoutError, match='different active session'):
        old_session.check_status(mismatch)

    def send(packet):
        sent.append(packet)
        replies.append(Frame('START_ACK', encode_start_ack(42, 0, 'fw', 200)))
    restarted = HostSession(send, lambda _: replies.pop(0) if replies else None,
                            heartbeat_timeout_ms=4000, session_id_factory=lambda: 42,
                            clock=clock)
    ack = restarted.start()
    assert ack['session_id'] == 42 and restarted.session_id == 42
