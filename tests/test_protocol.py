import json
import ctypes
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from ml_pipeline.data_collection.protocol import (FrameDecoder, TYPES, TYPE_IDS,
    UnsupportedProtocolVersion, encode_frame, encode_status, decode_status)

VECTORS = json.loads((Path(__file__).resolve().parents[1] / 'docs' / 'protocol_golden_vectors.json').read_text())['vectors']
ROOT = Path(__file__).resolve().parents[1]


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
    assert spec['payloads']['STATUS'][-2:] == ['session_id:u32', 'commands_dropped:u32']
    assert 'PROTOCOL_STATUS_PAYLOAD_SIZE = 19' in header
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
    broken = bytearray(encode_frame('LOG', b'ok'))
    broken[-1] ^= 1
    assert decoder.feed(bytes(broken)) == []
    assert decoder.crc_errors == 1


def test_c_session_fsm_transitions_are_pure_and_cover_events():
    compiler = shutil.which('clang')
    if not compiler:
        pytest.skip('clang is unavailable; C FSM remains independently compilable')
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
    compiler = shutil.which('clang')
    if not compiler:
        pytest.skip('clang is unavailable; C FSM remains independently compilable')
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
    compiler = shutil.which('clang')
    if not compiler:
        pytest.skip('clang is unavailable; C codec remains independently compilable')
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
    compiler = shutil.which('clang')
    if not compiler:
        pytest.skip('clang is unavailable; C stream decoder remains independently compilable')
    with tempfile.TemporaryDirectory() as directory:
        library = Path(directory) / ('decoder.dll' if __import__('os').name == 'nt' else 'decoder.so')
        subprocess.run([compiler, '-shared', '-o', str(library),
                        str(ROOT / 'firmware/main/protocol_codec.c'),
                        '-I', str(ROOT / 'firmware/main')], check=True)
        codec = ctypes.CDLL(str(library))
        class Decoder(ctypes.Structure):
            _fields_ = [('bytes', ctypes.c_uint8 * 1034), ('used', ctypes.c_size_t)]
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
        valid = bytes.fromhex(VECTORS[-1]['frame'])
        broken = bytearray(valid); broken[-1] ^= 0x01
        stream = b'noise' + bytes(broken) + valid
        for byte in stream:
            one = ctypes.create_string_buffer(bytes([byte]))
            codec.protocol_decoder_feed(ctypes.byref(decoder), one, 1, callback, None)
            assert decoder.used <= 1034
        assert received == [(TYPE_IDS[VECTORS[-1]['type']], bytes.fromhex(VECTORS[-1]['payload']))]
        legacy = encode_frame('LOG', b'v1', version=1)
        packet = ctypes.create_string_buffer(legacy)
        result = codec.protocol_decoder_feed(ctypes.byref(decoder), packet, len(legacy), callback, None)
        assert result == 2  # PROTOCOL_DECODE_UNSUPPORTED_VERSION


def test_c_status_codec_roundtrips_session_and_dropped_command_fields():
    compiler = shutil.which('clang')
    if not compiler:
        pytest.skip('clang is unavailable; C codec remains independently compilable')
    with tempfile.TemporaryDirectory() as directory:
        library = Path(directory) / ('status.dll' if __import__('os').name == 'nt' else 'status.so')
        subprocess.run([compiler, '-shared', '-o', str(library),
                        str(ROOT / 'firmware/main/protocol_codec.c'),
                        '-I', str(ROOT / 'firmware/main')], check=True)
        codec = ctypes.CDLL(str(library))
        class Status(ctypes.Structure):
            _fields_ = [('state', ctypes.c_uint8), ('wifi_connected', ctypes.c_uint8),
                        ('uptime_us', ctypes.c_uint64), ('reason', ctypes.c_uint8),
                        ('session_id', ctypes.c_uint32), ('commands_dropped', ctypes.c_uint32)]
        codec.protocol_status_encode.argtypes = [ctypes.POINTER(Status), ctypes.c_void_p, ctypes.c_size_t]
        codec.protocol_status_encode.restype = ctypes.c_size_t
        codec.protocol_status_decode.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(Status)]
        codec.protocol_status_decode.restype = ctypes.c_bool
        value = Status(1, 1, 0x0102030405060708, 2, 0x12345678, 9)
        expected = encode_status(1, True, value.uptime_us, 2, value.session_id, value.commands_dropped)
        payload = ctypes.create_string_buffer(19)
        assert codec.protocol_status_encode(ctypes.byref(value), payload, 19) == 19
        assert payload.raw == expected
        decoded = Status()
        assert codec.protocol_status_decode(payload, 19, ctypes.byref(decoded))
        assert (decoded.state, decoded.wifi_connected, decoded.uptime_us, decoded.reason,
                decoded.session_id, decoded.commands_dropped) == (
                    1, 1, value.uptime_us, 2, value.session_id, value.commands_dropped)
        assert decode_status(payload.raw) == {
            'state': 1, 'wifi_connected': True, 'uptime_us': value.uptime_us, 'reason': 2,
            'session_id': value.session_id, 'commands_dropped': value.commands_dropped}
