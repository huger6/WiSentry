import json
import ctypes
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from ml_pipeline.data_collection.protocol import (FrameDecoder, STATUS_PAYLOAD_SIZE, TYPES, TYPE_IDS,
    UnsupportedProtocolVersion, encode_frame, encode_status, decode_status)

VECTORS = json.loads((Path(__file__).resolve().parents[1] / 'docs' / 'protocol_golden_vectors.json').read_text())['vectors']
ROOT = Path(__file__).resolve().parents[1]


def _c_compiler():
    requested = os.environ.get('WISENTRY_C_COMPILER')
    if requested:
        return shutil.which(requested) or (requested if Path(requested).is_file() else None)
    return next((shutil.which(name) for name in ('clang', 'gcc', 'mingw32-gcc')
                 if shutil.which(name)), None)


@pytest.mark.parametrize('vector', VECTORS, ids=lambda v: v['name'])
def test_shared_golden_vectors(vector):
    kind = TYPE_IDS[vector['type']]
    payload = bytes.fromhex(vector['payload'])
    expected = bytes.fromhex(vector['frame'])
    assert encode_frame(kind, payload) == expected
    decoder = FrameDecoder()
    frames = decoder.feed(expected)
    assert [(frame.type, frame.payload) for frame in frames] == [(vector['type'], payload)]


def test_decoder_resynchronizes_after_corruption():
    valid = bytes.fromhex(VECTORS[2]['frame'])
    broken = bytearray(bytes.fromhex(VECTORS[0]['frame']))
    broken[-1] ^= 0x80
    decoder = FrameDecoder()
    frames = decoder.feed(b'noise' + broken + valid)
    assert len(frames) == 1 and frames[0].type == 'LOG'
    assert decoder.corrupt_frames >= 1


def test_v2_frame_types_roundtrip_fragmented_and_spec_matches_header():
    spec = json.loads((ROOT / 'protocol_spec.json').read_text())
    assert {name: int(value) for name, value in spec['types'].items()} == TYPE_IDS
    header = (ROOT / 'firmware/main/protocol_codec.h').read_text()
    for name, value in TYPE_IDS.items():
        assert f'PROTOCOL_{name} = {value}' in header
    assert spec['version'] == 2 and len(TYPES) == 8
    assert spec['payloads']['STATUS'][-6:] == ['rx_bytes:u32', 'frames_ok:u32', 'crc_errors:u32',
                                               'version_errors:u32', 'cmd_dropped:u32', 'ack_send_fail:u32']
    assert f'PROTOCOL_STATUS_PAYLOAD_SIZE = {STATUS_PAYLOAD_SIZE}' in header
    for kind in TYPE_IDS.values():
        encoded = encode_frame(kind, b'v2')
        decoder = FrameDecoder()
        frames = []
        for byte in encoded:
            frames.extend(decoder.feed(bytes([byte])))
        assert len(frames) == 1 and frames[0].type == TYPES[kind]
    assert '#define PROTOCOL_VERSION 2' in header
    assert f'#define PROTOCOL_MAX_PAYLOAD {spec["max_payload"]}' in header
    for group, prefix in [('start_status', 'PROTOCOL_START_'),
                          ('device_state', 'PROTOCOL_STATE_'),
                          ('status_reason', 'PROTOCOL_REASON_')]:
        for name, value in spec[group].items():
            assert f'{prefix}{name} = {value}' in header
    kconfig = (ROOT / 'firmware/main/Kconfig.projbuild').read_text()
    assert f'default {spec["default_heartbeat_timeout_ms"]}' in kconfig
    assert f'default {spec["min_heartbeat_timeout_ms"]}' in kconfig
    assert f'default {spec["max_config"]}' in kconfig


def test_decoder_distinguishes_crc_valid_legacy_version_from_corruption():
    legacy = encode_frame('LOG', b'legacy', version=1)
    decoder = FrameDecoder()
    with pytest.raises(UnsupportedProtocolVersion, match='reflash'):
        decoder.feed(legacy)
    unknown = encode_frame('LOG', b'unknown', version=3)
    with pytest.raises(UnsupportedProtocolVersion, match='protocol v3'):
        FrameDecoder().feed(unknown)
    version_decoder = FrameDecoder()
    with pytest.raises(UnsupportedProtocolVersion):
        version_decoder.feed(unknown)
    assert version_decoder.version_errors == 1
    broken = bytearray(encode_frame('LOG', b'ok'))
    broken[-1] ^= 1
    assert decoder.feed(bytes(broken)) == []
    assert decoder.crc_errors == 1


def test_c_session_fsm_transitions_are_pure_and_cover_events():
    compiler = _c_compiler()
    if not compiler:
        pytest.skip('no C compiler: set WISENTRY_C_COMPILER or provide clang, gcc, or mingw32-gcc in PATH')
    with tempfile.TemporaryDirectory() as directory:
        library = Path(directory) / ('fsm.dll' if __import__('os').name == 'nt' else 'fsm.so')
        subprocess.run([compiler, '-shared', '-o', str(library),
                        str(ROOT / 'firmware/main/session_fsm.c'),
                        '-I', str(ROOT / 'firmware/main')], check=True)
        fsm = ctypes.CDLL(str(library))
        class Transition(ctypes.Structure):
            _fields_ = [('state', ctypes.c_int), ('actions', ctypes.c_uint)]
        fsm.session_fsm_transition.argtypes = [ctypes.c_int, ctypes.c_int]
        fsm.session_fsm_transition.restype = Transition
        transition = fsm.session_fsm_transition(0, 0)
        assert (transition.state, transition.actions) == (1, 9)
        transition = fsm.session_fsm_transition(0, 1)
        assert (transition.state, transition.actions) == (0, 4)
        transition = fsm.session_fsm_transition(1, 3)  # Matching HEARTBEAT renews.
        assert (transition.state, transition.actions) == (1, 24)
        transition = fsm.session_fsm_transition(1, 4)  # Wrong ID still requests STATUS only.
        assert (transition.state, transition.actions) == (1, 16)
        transition = fsm.session_fsm_transition(0, 3)  # No active session cannot renew.
        assert (transition.state, transition.actions) == (0, 16)
        for event in (7, 8):  # Other frame and queue-full drop do not renew.
            transition = fsm.session_fsm_transition(1, event)
            assert (transition.state, transition.actions) == (1, 0)
        for event in (2, 5, 6):
            transition = fsm.session_fsm_transition(1, event)
            assert (transition.state, transition.actions) == (0, 2)


def test_simulated_watchdog_renews_only_for_accepted_session_commands():
    compiler = _c_compiler()
    if not compiler:
        pytest.skip('no C compiler: set WISENTRY_C_COMPILER or provide clang, gcc, or mingw32-gcc in PATH')
    with tempfile.TemporaryDirectory() as directory:
        library = Path(directory) / ('fsm.dll' if __import__('os').name == 'nt' else 'fsm.so')
        subprocess.run([compiler, '-shared', '-o', str(library),
                        str(ROOT / 'firmware/main/session_fsm.c'),
                        '-I', str(ROOT / 'firmware/main')], check=True)
        fsm = ctypes.CDLL(str(library))
        class Transition(ctypes.Structure):
            _fields_ = [('state', ctypes.c_int), ('actions', ctypes.c_uint)]
        fsm.session_fsm_transition.argtypes = [ctypes.c_int, ctypes.c_int]
        fsm.session_fsm_transition.restype = Transition

        renew = 8
        timeout_ms = 1000
        state, last_renewal = 0, 0
        start = fsm.session_fsm_transition(state, 0)
        state = start.state
        if start.actions & renew:
            last_renewal = 100
        # Wrong-session HEARTBEAT, other frames and commands dropped at queue
        # admission never reach an action that renews the watchdog.
        for event in (4, 7, 8):
            action = fsm.session_fsm_transition(state, event)
            if action.actions & renew:
                last_renewal = 900
        assert last_renewal == 100
        assert 1200 - last_renewal >= timeout_ms
        correct = fsm.session_fsm_transition(state, 3)
        if correct.actions & renew:
            last_renewal = 1200
        assert 1200 - last_renewal < timeout_ms
        assert 2200 - last_renewal >= timeout_ms
        wrong = fsm.session_fsm_transition(state, 4)
        assert wrong.actions & 16  # Mismatched heartbeat still receives STATUS.
        assert not (wrong.actions & renew)


def test_pure_c_codec_matches_shared_golden_vectors():
    compiler = _c_compiler()
    if not compiler:
        pytest.skip('no C compiler: set WISENTRY_C_COMPILER or provide clang, gcc, or mingw32-gcc in PATH')
    with tempfile.TemporaryDirectory() as directory:
        library = Path(directory) / ('codec.dll' if __import__('os').name == 'nt' else 'codec.so')
        subprocess.run([compiler, '-shared', '-o', str(library),
                        str(ROOT / 'firmware/main/protocol_codec.c'),
                        '-I', str(ROOT / 'firmware/main')], check=True)
        codec = ctypes.CDLL(str(library))
        codec.protocol_encode.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_uint16,
                                           ctypes.c_void_p, ctypes.c_size_t]
        codec.protocol_encode.restype = ctypes.c_size_t
        for vector in VECTORS:
            kind = TYPE_IDS[vector['type']]
            payload = bytes.fromhex(vector['payload'])
            expected = bytes.fromhex(vector['frame'])
            payload_buffer = ctypes.create_string_buffer(payload)
            output = ctypes.create_string_buffer(len(expected))
            size = codec.protocol_encode(kind, payload_buffer, len(payload), output, len(expected))
            assert output.raw[:size] == expected


def test_pure_c_stream_decoder_is_incremental_bounded_and_reports_version_errors():
    compiler = _c_compiler()
    if not compiler:
        pytest.skip('no C compiler: set WISENTRY_C_COMPILER or provide clang, gcc, or mingw32-gcc in PATH')
    with tempfile.TemporaryDirectory() as directory:
        library = Path(directory) / ('decoder.dll' if __import__('os').name == 'nt' else 'decoder.so')
        subprocess.run([compiler, '-shared', '-o', str(library),
                        str(ROOT / 'firmware/main/protocol_codec.c'),
                        '-I', str(ROOT / 'firmware/main')], check=True)
        codec = ctypes.CDLL(str(library))
        class Decoder(ctypes.Structure):
            _fields_ = [('bytes', ctypes.c_uint8 * 1034), ('used', ctypes.c_size_t),
                        ('crc_errors', ctypes.c_uint32), ('version_errors', ctypes.c_uint32)]
        class Frame(ctypes.Structure):
            _fields_ = [('type', ctypes.c_uint8), ('length', ctypes.c_uint16),
                        ('payload', ctypes.c_uint8 * 1024)]
        callback_type = ctypes.CFUNCTYPE(None, ctypes.POINTER(Frame), ctypes.c_void_p)
        codec.protocol_decoder_init.argtypes = [ctypes.POINTER(Decoder)]
        codec.protocol_decoder_feed.argtypes = [ctypes.POINTER(Decoder), ctypes.c_void_p,
                                                 ctypes.c_size_t, callback_type, ctypes.c_void_p]
        codec.protocol_decoder_feed.restype = ctypes.c_int
        decoder = Decoder()
        codec.protocol_decoder_init(ctypes.byref(decoder))
        received = []
        def collect(frame, _context):
            received.append((frame.contents.type, bytes(frame.contents.payload[:frame.contents.length])))
        callback = callback_type(collect)
        shared_frames = [v for v in VECTORS if v['type'] in ('START', 'HEARTBEAT')]
        valid = b''.join(bytes.fromhex(v['frame']) for v in shared_frames)
        expected = [(TYPE_IDS[v['type']], bytes.fromhex(v['payload'])) for v in shared_frames]
        broken = bytearray(encode_frame('LOG', b'bad')); broken[-1] ^= 0x01
        stream = b'noise' + bytes(broken) + valid
        for byte in stream:
            one = ctypes.create_string_buffer(bytes([byte]))
            codec.protocol_decoder_feed(ctypes.byref(decoder), one, 1, callback, None)
            assert decoder.used <= 1034
        assert received == expected
        assert decoder.crc_errors == 1
        legacy = encode_frame('LOG', b'v1', version=1)
        packet = ctypes.create_string_buffer(legacy)
        result = codec.protocol_decoder_feed(ctypes.byref(decoder), packet, len(legacy), callback, None)
        assert result == 2  # PROTOCOL_DECODE_UNSUPPORTED_VERSION
        assert decoder.version_errors == 1


def test_c_status_codec_roundtrips_session_and_dropped_command_fields():
    compiler = _c_compiler()
    if not compiler:
        pytest.skip('no C compiler: set WISENTRY_C_COMPILER or provide clang, gcc, or mingw32-gcc in PATH')
    with tempfile.TemporaryDirectory() as directory:
        library = Path(directory) / ('status.dll' if __import__('os').name == 'nt' else 'status.so')
        subprocess.run([compiler, '-shared', '-o', str(library),
                        str(ROOT / 'firmware/main/protocol_codec.c'),
                        '-I', str(ROOT / 'firmware/main')], check=True)
        codec = ctypes.CDLL(str(library))
        class Status(ctypes.Structure):
            _fields_ = [('state', ctypes.c_uint8), ('wifi_connected', ctypes.c_uint8),
                        ('uptime_us', ctypes.c_uint64), ('reason', ctypes.c_uint8),
                        ('session_id', ctypes.c_uint32), ('rx_bytes', ctypes.c_uint32),
                        ('frames_ok', ctypes.c_uint32), ('crc_errors', ctypes.c_uint32),
                        ('version_errors', ctypes.c_uint32), ('cmd_dropped', ctypes.c_uint32),
                        ('ack_send_fail', ctypes.c_uint32)]
        codec.protocol_status_encode.argtypes = [ctypes.POINTER(Status), ctypes.c_void_p, ctypes.c_size_t]
        codec.protocol_status_encode.restype = ctypes.c_size_t
        codec.protocol_status_decode.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(Status)]
        codec.protocol_status_decode.restype = ctypes.c_bool
        value = Status(1, 1, 0x0102030405060708, 2, 0x12345678, 100, 7, 2, 1, 3, 4)
        expected = encode_status(1, True, value.uptime_us, 2, value.session_id, value.rx_bytes,
                                 value.frames_ok, value.crc_errors, value.version_errors,
                                 value.cmd_dropped, value.ack_send_fail)
        payload = ctypes.create_string_buffer(STATUS_PAYLOAD_SIZE)
        assert codec.protocol_status_encode(ctypes.byref(value), payload, STATUS_PAYLOAD_SIZE) == STATUS_PAYLOAD_SIZE
        assert payload.raw == expected
        decoded = Status()
        assert codec.protocol_status_decode(payload, STATUS_PAYLOAD_SIZE, ctypes.byref(decoded))
        assert (decoded.state, decoded.wifi_connected, decoded.uptime_us, decoded.reason,
                decoded.session_id, decoded.rx_bytes, decoded.frames_ok, decoded.crc_errors,
                decoded.version_errors, decoded.cmd_dropped, decoded.ack_send_fail) == (
                    1, 1, value.uptime_us, 2, value.session_id, value.rx_bytes, value.frames_ok,
                    value.crc_errors, value.version_errors, value.cmd_dropped, value.ack_send_fail)
        assert decode_status(payload.raw) == {
            'state': 1, 'wifi_connected': True, 'uptime_us': value.uptime_us, 'reason': 2,
            'session_id': value.session_id, 'rx_bytes': value.rx_bytes, 'frames_ok': value.frames_ok,
            'crc_errors': value.crc_errors, 'version_errors': value.version_errors,
            'cmd_dropped': value.cmd_dropped, 'ack_send_fail': value.ack_send_fail}


def test_resyncs_count_only_discarded_bytes():
    """Regression: every frame's first sync byte was counted as a resync."""
    from ml_pipeline.data_collection.protocol import FrameDecoder, encode_frame
    stream = b''.join(encode_frame('LOG', bytes([65 + i])) for i in range(50))

    clean = FrameDecoder()
    assert len(clean.feed(stream)) == 50
    assert clean.resyncs == 0

    noisy = FrameDecoder()
    assert len(noisy.feed(b'boot text' + stream[:11] + b'xy' + stream[11:])) == 50
    assert noisy.resyncs == len(b'boot text') + len(b'xy')  # One per discarded byte.
