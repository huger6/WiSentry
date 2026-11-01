import json
import ctypes
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from ml_pipeline.data_collection.protocol import FrameDecoder, encode_frame

VECTORS = json.loads((Path(__file__).resolve().parents[1] / 'docs' / 'protocol_golden_vectors.json').read_text())['vectors']
ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('vector', VECTORS, ids=lambda v: v['name'])
def test_shared_golden_vectors(vector):
    kind = {'CSI': 1, 'STAT': 2, 'LOG': 3}[vector['type']]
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
            kind = {'CSI': 1, 'STAT': 2, 'LOG': 3}[vector['type']]
            payload = bytes.fromhex(vector['payload'])
            expected = bytes.fromhex(vector['frame'])
            payload_buffer = ctypes.create_string_buffer(payload)
            output = ctypes.create_string_buffer(len(expected))
            size = codec.protocol_encode(kind, payload_buffer, len(payload), output, len(expected))
            assert output.raw[:size] == expected
