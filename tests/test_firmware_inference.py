"""Parity tests: on-device inference (firmware/components/fall_inference) against the training code.

The pure-C modules are compiled into a shared library (tests/c_build.py) and driven through
tests/c/inference_harness.c. Each stage is compared with the Python code it reimplements:
model package format, fixed-point helpers, signal path (training/dataset.py), float and
integer networks (training/quantize.py, PyTorch), and post-processing (training/evaluate.py).
"""
import ctypes
import math
import re
from pathlib import Path

import numpy as np
import pytest
from scipy import signal as sps

import c_build
from ml_pipeline.preprocessing import filters
from ml_pipeline.preprocessing.conversion import iq_to_complex
from ml_pipeline.shared.signal import trailing_variance
from ml_pipeline.training import package as wsm
from ml_pipeline.training.config import DatasetConfig, PostprocessConfig
from ml_pipeline.training.dataset import CaptureData, ParsedCapture, WindowIndex, _filter_segments
from ml_pipeline.training.evaluate import capture_alarms, severity
from ml_pipeline.training.quantize import (TANH_TABLE, FloatEngine, IntEngine, multiplier_shift, quantize_input,
                                           quantize_network, requant, sigmoid, sigmoid_q12, tanh_q12,
                                           window_starts)

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("tests/c/inference_harness.c",) + tuple(
    f"firmware/components/fall_inference/{name}.c"
    for name in ("model_package", "csi_dsp", "fall_model", "fall_alarm", "fall_detector", "fixed_math"))
EXPORTS = ("harness_parse", "harness_arena_size", "harness_tanh_table", "harness_tanh", "harness_sigmoid",
           "harness_requant", "harness_dsp_run", "harness_network_run", "harness_network_run_quantized",
           "harness_alarm_run", "harness_detector_run")

PAIRS = 12                                  # Subcarriers in the synthetic raw CSI.
SUBCARRIERS = [0, 1, 3, 4, 6, 8, 9, 11]     # The package's mask (C = 8).
STEPS, HOP = 20, 3                          # Small window: 80 samples, hop 12 samples.
P = ctypes.c_void_p
U32, U64, I32 = ctypes.c_uint32, ctypes.c_uint64, ctypes.c_int32


# --------------------------------------------------------------------------------------
# Library and helpers
# --------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def lib():
    if not c_build.available():
        pytest.skip(c_build.SKIP_REASON)
    library = ctypes.CDLL(str(c_build.build_library("inference", SOURCES, EXPORTS, ("firmware/components/fall_inference",))))
    signatures = {
        "harness_parse": ([P, U32, P, P, P], I32),
        "harness_arena_size": ([P, U32, I32], ctypes.c_int64),
        "harness_tanh_table": ([P], None),
        "harness_tanh": ([I32], I32),
        "harness_sigmoid": ([I32], I32),
        "harness_requant": ([I32, I32, ctypes.c_uint8], I32),
        "harness_dsp_run": ([P, U32, P, P, P, U32, U32, P, P, P, U32, P], ctypes.c_int64),
        "harness_network_run": ([P, U32, I32, P, U32, P, U32], ctypes.c_int64),
        "harness_network_run_quantized": ([P, U32, P, U32, P, U32], ctypes.c_int64),
        "harness_alarm_run": ([P, U32, P, P, P, P, P, U32, P, P, P, U32, P, P, U32, P, P, P, U32, P],
                              ctypes.c_int64),
        "harness_detector_run": ([P, U32, I32, P, P, P, U32, U32, U64, P, P, P, U32, P, P, U32, P, P, P, U32, P],
                                 ctypes.c_int64),
    }
    for name, (argtypes, restype) in signatures.items():
        function = getattr(library, name)
        function.argtypes, function.restype = argtypes, restype
    return library


def ptr(array: np.ndarray):
    return array.ctypes.data_as(P)


def aligned(data: bytes) -> np.ndarray:
    return np.frombuffer(data, dtype=np.uint8).copy()   # numpy buffers are at least 16-byte aligned.


def random_network(rng, channels=len(SUBCARRIERS), mix=4, convs=((8, 5, 2), (8, 3, 2)), hidden=6):
    f32 = np.float32
    layers = [wsm.FloatLayer(rng.normal(0, 0.6, (mix, 1, channels)).astype(f32),
                             rng.normal(0, 0.1, mix).astype(f32), 1, 1, wsm.ACTIVATION_NONE)]
    in_channels = mix
    for out, kernel, stride in convs:
        weight = rng.normal(0, 1 / math.sqrt(kernel * in_channels), (out, kernel, in_channels)).astype(f32)
        layers.append(wsm.FloatLayer(weight, rng.normal(0, 0.1, out).astype(f32), kernel, stride,
                                     wsm.ACTIVATION_RELU))
        in_channels = out
    return wsm.FloatNetwork(
        layers=layers,
        w_ih=rng.normal(0, 0.5, (3 * hidden, in_channels)).astype(f32),
        b_ih=rng.normal(0, 0.2, 3 * hidden).astype(f32),
        w_hh=rng.normal(0, 0.5, (3 * hidden, hidden)).astype(f32),
        b_hh=rng.normal(0, 0.2, 3 * hidden).astype(f32),
        w_out=rng.normal(0, 1.0, hidden).astype(f32),
        out_bias=float(rng.normal(0, 0.3)),
    )


def postprocess(**overrides) -> wsm.PostprocessSpec:
    values = dict(threshold_probability=0.5, threshold_logit=0.0, votes_needed=2, votes_window=3,
                  refractory_ms=10000, gate_threshold=None, stillness_threshold=0.06, energy_window_samples=50,
                  severity_window_samples=2000, severity_min_samples=500)
    values.update(overrides)
    return wsm.PostprocessSpec(**values)


def make_package(net, calibration, post=None, float_reference=True, model_id="test-model_1.0"):
    quantized, _ = quantize_network(net, calibration, STEPS, HOP)
    sos = filters.design_bandpass(DatasetConfig().band_config, 100.0)
    package = wsm.ModelPackage(
        model_id=model_id,
        input=wsm.InputSpec(2 * PAIRS, list(SUBCARRIERS), wsm.BAND_5G, 36, 20, 10000, 50000, 100),
        filter=wsm.FilterSpec(3, 3.0, 1.0, sos, sps.sosfilt_zi(sos)),
        network=quantized,
        postprocess=post or postprocess(),
        float_network=net if float_reference else None,
        metadata={"purpose": "test"},
    )
    return package, package.to_bytes()


def synthetic_frames(seed=0, durations=(8.0, 6.0, 5.0)):
    """Raw CSI frames with jitter, a 30 ms dropout, a duplicate timestamp, a wrong-length frame,
    a 200 ms gap (new segment), a clock reset (new segment), an outlier and some motion."""
    rng = np.random.default_rng(seed)
    times, amplitudes, start = [], [], 1_000_000_000
    for index, duration in enumerate(durations):
        n = int(duration * 100)
        steps = 10_000 + rng.integers(-1500, 1501, size=n)
        steps[0] = 0
        t = start + np.cumsum(steps)
        if index == 0:
            t[200:] += 20_000                # Two lost packets: still the same segment.
            t[300] = t[299]                  # Duplicate timestamp.
        k = np.arange(n)[:, None] / 100.0
        moving = (k > duration / 2) & (k < duration / 2 + 1.5)
        frequency = rng.uniform(0.7, 4.0, PAIRS)
        motion = 8 * np.sin(2 * np.pi * frequency * k + rng.uniform(0, 2 * np.pi, PAIRS)) * moving
        values = rng.uniform(15, 45, PAIRS) + motion + rng.normal(0, 0.8, (n, PAIRS))
        values[n // 3, 2] += 40              # Outlier for the Hampel filter.
        times.append(t)
        amplitudes.append(values)
        start = int(t[-1]) + (200_000 if index == 0 else -5_000_000)
    t = np.concatenate(times).astype(np.uint64)
    amps = np.vstack(amplitudes)
    phase = rng.uniform(0, 2 * np.pi, amps.shape)
    frames = np.empty((t.size, 2 * PAIRS), dtype=np.int8)
    frames[:, 0::2] = np.clip(np.rint(amps * np.sin(phase)), -128, 127)   # Imaginary first, as ESP-IDF.
    frames[:, 1::2] = np.clip(np.rint(amps * np.cos(phase)), -128, 127)
    lengths = np.full(t.size, 2 * PAIRS, dtype=np.uint16)
    lengths[150] = 2 * PAIRS - 2             # Rejected by both pipelines.
    return t, frames, lengths


def python_segments(t, frames, lengths):
    """The training signal path on the same frames: (pieces, segment start times)."""
    keep = lengths == 2 * PAIRS
    amplitudes = np.abs(iq_to_complex(frames[keep].astype(np.int16))).astype(np.float32)
    parsed = ParsedCapture(amplitudes, t[keep].astype(np.int64), np.ones(PAIRS, dtype=bool), "0" * 40)
    pieces, _, t0s, _ = _filter_segments(parsed, np.asarray(SUBCARRIERS), DatasetConfig())
    return pieces, t0s


def run_dsp(lib, data, t, frames, lengths):
    package = aligned(data)
    capacity = t.size * 4
    out = np.zeros((capacity, len(SUBCARRIERS)), dtype=np.float32)
    out_t = np.zeros(capacity, dtype=np.uint64)
    segment = np.zeros(capacity, dtype=np.uint32)
    stats = np.zeros(5, dtype=np.uint32)
    count = lib.harness_dsp_run(ptr(package), len(data), ptr(t), ptr(frames), ptr(lengths), t.size, frames.shape[1],
                                ptr(out), ptr(out_t), ptr(segment), capacity, ptr(stats))
    assert 0 <= count <= capacity
    return out[:count], out_t[:count], segment[:count], stats


def run_network(lib, data, x=None, q=None, mode=1):
    package = aligned(data)
    logits = np.zeros(10_000, dtype=np.float32)
    if q is not None:
        q = np.ascontiguousarray(q, dtype=np.int16)
        count = lib.harness_network_run_quantized(ptr(package), len(data), ptr(q), q.shape[0], ptr(logits), logits.size)
    else:
        x = np.ascontiguousarray(x, dtype=np.float32)
        count = lib.harness_network_run(ptr(package), len(data), mode, ptr(x), x.shape[0], ptr(logits), logits.size)
    assert 0 <= count <= logits.size
    return logits[:count]


class Events:
    def __init__(self, capacity=20_000):
        self.window_t = np.zeros(capacity, np.uint64)
        self.window_logit = np.zeros(capacity, np.float32)
        self.window_gated = np.zeros(capacity, np.uint8)
        self.alarm_t = np.zeros(256, np.uint64)
        self.alarm_p = np.zeros(256, np.float32)
        self.severity_t = np.zeros(256, np.uint64)
        self.severity_value = np.zeros(256, np.int32)
        self.severity_samples = np.zeros(256, np.uint32)
        self.counts = np.zeros(3, np.uint32)

    def args(self):
        return [ptr(self.window_t), ptr(self.window_logit), ptr(self.window_gated), self.window_t.size,
                ptr(self.alarm_t), ptr(self.alarm_p), self.alarm_t.size, ptr(self.severity_t),
                ptr(self.severity_value), ptr(self.severity_samples), self.severity_t.size, ptr(self.counts)]

    def windows(self):
        n = int(self.counts[0])
        return self.window_t[:n], self.window_logit[:n], self.window_gated[:n].astype(bool)

    def alarms(self):
        n = int(self.counts[1])
        return self.alarm_t[:n], self.alarm_p[:n]

    def severities(self):
        n = int(self.counts[2])
        return {int(t): (int(v), int(s)) for t, v, s in zip(self.severity_t[:n], self.severity_value[:n],
                                                            self.severity_samples[:n])}


@pytest.fixture(scope="module")
def setup():
    """A random network, calibrated on the Python signal path of a synthetic capture."""
    t, frames, lengths = synthetic_frames(seed=11)
    pieces, _ = python_segments(t, frames, lengths)
    return random_network(np.random.default_rng(5)), pieces


# --------------------------------------------------------------------------------------
# Format and fixed-point helpers
# --------------------------------------------------------------------------------------

def test_package_constants_match_firmware_header():
    header = (ROOT / "firmware/components/fall_inference/wsm_format.h").read_text()
    defined = {name: int(value, 0) for name, value in re.findall(r"#define WSM_(\w+) (0x[0-9A-Fa-f]+|\d+)", header)}
    for name, value in wsm.C_CONSTANTS.items():
        assert defined.get(name) == value, name
    assert bytes(defined[f"MAGIC_{i}"] for i in range(4)) == wsm.MAGIC


def test_package_roundtrip_in_python_and_c(lib, setup):
    net, calibration = setup
    for float_reference in (False, True):
        package, data = make_package(net, calibration, float_reference=float_reference)
        again = wsm.ModelPackage.from_bytes(data)
        assert again.model_id == package.model_id and again.input == package.input
        assert np.array_equal(again.network.layers[1].weight, package.network.layers[1].weight)
        assert np.array_equal(again.network.gru_hh.shift, package.network.gru_hh.shift)
        assert (again.float_network is not None) == float_reference
        assert again.to_bytes() == data

        ints = np.zeros(24, np.int64)
        floats = np.zeros(12, np.float32)
        model_id = ctypes.create_string_buffer(48)
        buffer = aligned(data)
        assert lib.harness_parse(ptr(buffer), len(data), ptr(ints), ptr(floats), model_id) == 0
        assert model_id.value.decode() == package.model_id
        net_q = package.network
        assert ints.tolist() == [
            2 * PAIRS, len(SUBCARRIERS), wsm.BAND_5G, 36, 20, 10000, 50000, 100, 3, len(package.filter.sos),
            len(net_q.layers), net_q.hidden, net_q.input_dim, STEPS, HOP, net_q.total_stride, 2, 3, 10000, 50,
            2000, 500, int(float_reference), ints[23]]
        assert floats[2] == np.float32(net_q.input_scale) and floats[3] == np.float32(net_q.w_out_scale)
        assert math.isnan(floats[7]) and floats[8] == np.float32(0.06)
        assert int(floats[11]) == len(data) - wsm.TRAILER_SIZE


def _section_offsets(data: bytes) -> dict[int, int]:
    offsets, offset = {}, wsm.HEADER_SIZE
    for _ in range(int.from_bytes(data[12:14], "little")):
        kind = int.from_bytes(data[offset:offset + 2], "little")
        length = int.from_bytes(data[offset + 4:offset + 8], "little")
        offsets[kind] = offset
        offset += 8 + length
        offset += -offset % 4
    return offsets


def test_c_parser_rejects_invalid_packages(lib, setup):
    net, calibration = setup
    _, data = make_package(net, calibration, float_reference=False)
    sections = _section_offsets(data)

    def status(blob: bytes, misalign: bool = False) -> int:
        ints, floats = np.zeros(24, np.int64), np.zeros(12, np.float32)
        model_id = ctypes.create_string_buffer(48)
        buffer = np.zeros(len(blob) + 8, np.uint8)
        start = 1 if misalign else 0
        buffer[start:start + len(blob)] = np.frombuffer(blob, np.uint8)
        return lib.harness_parse(P(buffer.ctypes.data + start), len(blob), ptr(ints), ptr(floats), model_id)

    def patched(offset: int, value: bytes) -> bytes:
        blob = bytearray(data)
        blob[offset:offset + len(value)] = value
        return bytes(blob)

    assert status(data) == 0
    assert status(data, misalign=True) == 1                                  # ARGUMENT
    assert status(data[:-4]) == 2                                            # SIZE (total_size differs)
    assert status(patched(0, b"XSMP")) == 3                                  # MAGIC
    assert status(patched(4, (2).to_bytes(2, "little"))) == 4                # VERSION
    input_at = sections[wsm.SECTION_INPUT]
    assert status(patched(input_at + 4, (10 ** 6).to_bytes(4, "little"))) == 5    # SECTION: payload overflows
    assert status(patched(input_at, (wsm.SECTION_IDENTITY).to_bytes(2, "little"))) == 5  # Duplicate IDENTITY
    assert status(patched(sections[wsm.SECTION_FILTER], (99).to_bytes(2, "little"))) == 5  # FILTER missing
    assert status(patched(sections[wsm.SECTION_METADATA], (77).to_bytes(2, "little"))) == 0  # Unknown: skipped
    last_subcarrier = input_at + 8 + wsm.INPUT_FIXED_SIZE + 2 * (len(SUBCARRIERS) - 1)
    assert status(patched(last_subcarrier, (PAIRS).to_bytes(2, "little"))) == 7   # LIMIT: index >= csi_len / 2
    assert status(patched(sections[wsm.SECTION_NETWORK] + 8, b"\x02")) == 8  # UNSUPPORTED arch
    assert status(patched(sections[wsm.SECTION_NETWORK] + 10, b"\x0b")) == 8  # UNSUPPORTED gate format
    post_at = sections[wsm.SECTION_POSTPROCESS] + 8
    assert status(patched(post_at + 8, b"\x04")) == 7                        # LIMIT: votes_needed > window


def test_fixed_point_helpers_match_numpy(lib):
    table = np.zeros(513, np.int16)
    lib.harness_tanh_table(ptr(table))
    assert np.array_equal(table.astype(np.int64), TANH_TABLE)
    for x in list(range(-40000, 40001, 97)) + [-2 ** 31, 2 ** 31 - 1, -32769, 32767, 0, 1, -1]:
        assert lib.harness_tanh(x) == int(tanh_q12(np.int64(x))), x
        assert lib.harness_sigmoid(x) == int(sigmoid_q12(np.int64(x))), x
    rng = np.random.default_rng(1)
    for _ in range(3000):
        acc = int(rng.integers(-2 ** 31, 2 ** 31))
        mantissa, shift = multiplier_shift(float(10 ** rng.uniform(-9, 3)))
        assert lib.harness_requant(acc, mantissa, shift) == int(requant(acc, mantissa, shift)), (acc, mantissa, shift)
    assert multiplier_shift(1.0) == (2 ** 30, 30) and multiplier_shift(0.0) == (0, 1)
    with pytest.raises(ValueError):
        multiplier_shift(2.0 ** 30)


# --------------------------------------------------------------------------------------
# Signal path
# --------------------------------------------------------------------------------------

def test_c_signal_path_matches_training_pipeline(lib, setup):
    net, calibration = setup
    _, data = make_package(net, calibration)
    t, frames, lengths = synthetic_frames(seed=0)
    out, out_t, segment, stats = run_dsp(lib, data, t, frames, lengths)
    pieces, t0s = python_segments(t, frames, lengths)

    assert stats.tolist()[:4] == [t.size, 1, 1, 2]            # Frames, wrong length, duplicate, breaks.
    assert sorted(set(segment.tolist())) == list(range(len(pieces)))
    for index, (piece, t0) in enumerate(zip(pieces, t0s)):
        mine = out[segment == index]
        times = out_t[segment == index]
        assert mine.shape[0] == piece.shape[0] - 3            # The last h Hampel outputs never come online.
        assert np.array_equal(times, (t0 + 10_000 * np.arange(mine.shape[0])).astype(np.uint64))
        error = np.abs(mine - piece[:mine.shape[0]])
        assert error.max() < 2e-3 * max(1.0, np.abs(piece).max()), (index, error.max())


# --------------------------------------------------------------------------------------
# Networks
# --------------------------------------------------------------------------------------

def test_c_float_network_matches_numpy(lib, setup):
    net, calibration = setup
    _, data = make_package(net, calibration)
    engine = FloatEngine(net)
    for piece in calibration:
        expected = engine.segment_logits(piece, STEPS, HOP)
        mine = run_network(lib, data, x=piece, mode=1)
        assert mine.size == expected.size > 0
        assert np.abs(mine - expected).max() < 1e-4


def test_c_integer_network_is_bit_exact_with_numpy_reference(lib, setup):
    net, calibration = setup
    package, data = make_package(net, calibration)
    engine = IntEngine(package.network)
    for piece in calibration:
        q = quantize_input(piece, package.network.input_scale)
        features = engine.front_end(q)[-1]
        expected = engine.logits(features, window_starts(features.shape[0], STEPS, HOP))
        mine = run_network(lib, data, q=q)
        assert mine.size == expected.size > 0
        assert np.array_equal(mine, expected)
        # Quantizing inside the firmware gives the same result from the float signal.
        assert np.array_equal(run_network(lib, data, x=piece.astype(np.float32), mode=0), expected)


def _dequantized(net, quantized):
    """The float network with its weights replaced by the int8 weights times their scales."""
    def rows(weight, q):
        scale = np.abs(weight.reshape(weight.shape[0], -1)).max(axis=1) / 127
        return (q.reshape(q.shape[0], -1) * scale[:, None]).reshape(weight.shape).astype(np.float32)

    layers = [wsm.FloatLayer(rows(layer.weight, q.weight), layer.bias, layer.kernel, layer.stride, layer.activation)
              for layer, q in zip(net.layers, quantized.layers)]
    return wsm.FloatNetwork(layers, rows(net.w_ih, quantized.gru_ih.weight), net.b_ih,
                            rows(net.w_hh, quantized.gru_hh.weight), net.b_hh,
                            (quantized.w_out * quantized.w_out_scale).astype(np.float32), net.out_bias)


def test_integer_network_stays_close_to_float(setup):
    net, calibration = setup
    package, _ = make_package(net, calibration)

    def logits(engine_logits):
        return np.concatenate([engine_logits(p) for p in calibration]).astype(np.float64)

    expected = logits(lambda p: FloatEngine(net).segment_logits(p, STEPS, HOP))
    weights_only = logits(lambda p: FloatEngine(_dequantized(net, package.network)).segment_logits(p, STEPS, HOP))
    quantized = logits(IntEngine(package.network).segment_logits)
    spread = expected.std()
    # Nearly all of the error comes from rounding the weights to int8...
    total = np.abs(quantized - expected)
    assert total.mean() < 0.05 * spread and total.max() < 0.25 * spread, (total.mean(), total.max(), spread)
    # ...while the fixed-point arithmetic itself (int16 activations, Q12 gates, tanh table) adds very little.
    arithmetic = np.abs(quantized - weights_only)
    assert arithmetic.mean() < 0.002 * spread and arithmetic.max() < 0.01 * spread, (arithmetic.mean(), spread)


def test_folded_network_matches_pytorch_streaming(lib):
    torch = pytest.importorskip("torch")
    from ml_pipeline.training.config import ModelConfig
    from ml_pipeline.training.models import FallDetector, stream_logits
    from ml_pipeline.training.quantize import fold_network

    torch.manual_seed(0)
    cfg = ModelConfig(mix_channels=4, conv_channels=(8, 8), kernels=(5, 3), strides=(2, 2), gru_hidden=6)
    model = FallDetector(len(SUBCARRIERS), cfg)
    rng = np.random.default_rng(2)
    model.set_normalization(rng.normal(0, 0.2, len(SUBCARRIERS)), rng.uniform(0.5, 2.0, len(SUBCARRIERS)))
    with torch.no_grad():
        for module in model.front.convs:
            if isinstance(module, torch.nn.BatchNorm1d):
                module.running_mean.uniform_(-0.5, 0.5)
                module.running_var.uniform_(0.5, 2.0)
                module.weight.uniform_(0.5, 1.5)
                module.bias.uniform_(-0.2, 0.2)
    model.eval()

    t, frames, lengths = synthetic_frames(seed=4)
    pieces, _ = python_segments(t, frames, lengths)
    folded = fold_network(model)
    _, data = make_package(folded, pieces)
    for piece in pieces:
        starts = np.arange(0, piece.shape[0] - cfg.margin - STEPS * cfg.total_stride + 1, HOP * cfg.total_stride)
        expected = stream_logits(model, torch.from_numpy(piece.astype(np.float32)), starts, STEPS).numpy()
        assert np.abs(FloatEngine(folded).segment_logits(piece, STEPS, HOP) - expected).max() < 1e-4
        assert np.abs(run_network(lib, data, x=piece, mode=1) - expected).max() < 1e-4


# --------------------------------------------------------------------------------------
# Post-processing
# --------------------------------------------------------------------------------------

SEVERITY = {"unknown": 0, "recovered": 1, "no_recovery": 2}


def _alarm_scenario(seed=3):
    """Two segments of still/moving signal and window logits that cross the threshold."""
    rng = np.random.default_rng(seed)
    channels, lengths = len(SUBCARRIERS), (4000, 2600)
    still = lambda n: rng.normal(0, 0.05, (n, channels))       # noqa: E731
    moving = lambda n: rng.normal(0, 1.0, (n, channels))       # noqa: E731
    first = np.vstack([moving(600), still(1200), moving(400), moving(1800)])  # Alarms at ~600, ~1500, ~1800, ~3700.
    second = np.vstack([moving(1900), still(700)])
    signal = np.vstack([first, second]).astype(np.float32)
    bounds = np.asarray([[0, lengths[0]], [lengths[0], lengths[0] + lengths[1]]])
    seg_t0 = np.asarray([1e9, 1e9 + lengths[0] * 10_000 + 5e6])
    segment = np.repeat([0, 1], lengths).astype(np.int32)
    local = np.concatenate([np.arange(n) for n in lengths])
    t = (seg_t0[segment] + local * 10_000).astype(np.uint64)

    due = (local >= 100) & ((local - 100) % 24 == 0)
    logits = np.full(signal.shape[0], -3.0, dtype=np.float32)
    for centre in (600, 1500, 1800, 3700, 4000 + 1900):
        near = due & (np.abs(np.arange(signal.shape[0]) - centre) <= 30)
        logits[near] = 2.0
    return signal, bounds, seg_t0, segment, t, due.astype(np.uint8), logits


def test_c_alarms_and_severity_match_training_postprocessing(lib, setup):
    net, calibration = setup
    post_cfg = PostprocessConfig()
    stillness = 0.05
    _, data = make_package(net, calibration, post=postprocess(stillness_threshold=stillness))
    signal, bounds, seg_t0, segment, t, due, logits = _alarm_scenario()

    events = Events()
    package = aligned(data)
    assert lib.harness_alarm_run(ptr(package), len(data), ptr(signal), ptr(t), ptr(segment), ptr(due), ptr(logits),
                                 signal.shape[0], *events.args()) == 0

    rows = np.flatnonzero(due)
    windows = WindowIndex(capture=np.zeros(rows.size, np.int32), segment=segment[rows], start=rows,
                          label=np.zeros(rows.size, np.int8), hard=np.zeros(rows.size, bool),
                          end_time_us=t[rows].astype(np.float64), margin=0, core=1, hop=24, stride=1)
    expected = capture_alarms(windows, sigmoid(logits[rows].astype(np.float64)), 0.5, post_cfg)[0]
    alarm_t, alarm_p = events.alarms()
    assert alarm_t.tolist() == expected.astype(np.uint64).tolist()
    assert len(expected) == 4                                   # The alarm at ~1500 falls in the refractory period.
    assert np.allclose(alarm_p, sigmoid(2.0))

    capture = CaptureData(stem="scenario", label="fall_forward", kind="event", path="", signal=signal,
                          seg_bounds=bounds, seg_t0_us=seg_t0, fs=100.0)
    verdicts = events.severities()
    expected_verdicts = {int(a): SEVERITY[severity(capture, float(a), stillness, post_cfg)] for a in expected}
    assert {a: v for a, (v, _) in verdicts.items()} == expected_verdicts
    # Still after ~600, moving after ~1800, too close to the segment end at ~3700, still at the end.
    assert [expected_verdicts[int(a)] for a in expected] == [2, 1, 0, 2]


def test_c_motion_gate_matches_window_peak_energy(lib, setup):
    net, calibration = setup
    gate = 0.1
    _, data = make_package(net, calibration, post=postprocess(gate_threshold=gate))
    signal, bounds, _, segment, t, due, logits = _alarm_scenario(seed=8)

    events = Events()
    package = aligned(data)
    assert lib.harness_alarm_run(ptr(package), len(data), ptr(signal), ptr(t), ptr(segment), ptr(due), ptr(logits),
                                 signal.shape[0], *events.args()) == 0
    _, window_logit, gated = events.windows()

    core = STEPS * 4
    expected = []
    for a, b in bounds:
        energy = trailing_variance(signal[a:b], 50)
        for i in np.flatnonzero(due[a:b]):
            expected.append(energy[max(0, i - core + 1):i + 1].max() < gate)
    assert gated.tolist() == expected
    assert 0 < gated.sum() < gated.size
    assert np.all(np.isneginf(window_logit[gated]))


# --------------------------------------------------------------------------------------
# Complete detector
# --------------------------------------------------------------------------------------

def run_detector(lib, data, t, frames, lengths, mode, final_tick=0):
    events = Events()
    package = aligned(data)
    arena = lib.harness_detector_run(ptr(package), len(data), mode, ptr(t), ptr(frames), ptr(lengths), t.size,
                                     frames.shape[1], final_tick, *events.args())
    assert arena > 0, arena
    return events, arena


def test_c_detector_matches_python_pipeline(lib, setup):
    net, calibration = setup
    package, data = make_package(net, calibration)
    t, frames, lengths = synthetic_frames(seed=21)
    pieces, t0s = python_segments(t, frames, lengths)
    margin = net.receptive_field - net.total_stride
    int_engine = IntEngine(package.network)

    for mode, engine_logits, tolerance in (
            (1, lambda p: FloatEngine(net).segment_logits(p, STEPS, HOP), 1e-3),
            (0, int_engine.segment_logits, 1e-2)):
        events, _ = run_detector(lib, data, t, frames, lengths, mode)
        window_t, window_logit, gated = events.windows()
        assert not gated.any()
        cursor = 0
        for piece, t0 in zip(pieces, t0s):
            values = engine_logits(piece)
            last = np.arange(values.size) * HOP * net.total_stride + margin + STEPS * net.total_stride - 1
            # Online windows are the training windows, minus any ending in the segment's last h
            # samples (which the centred Hampel filter only emits once the segment continues).
            online = last <= piece.shape[0] - 1 - 3
            count = int(online.sum())
            assert np.array_equal(window_t[cursor:cursor + count], (t0 + last[online] * 10_000).astype(np.uint64))
            assert np.abs(window_logit[cursor:cursor + count] - values[online]).max() < tolerance
            cursor += count
        assert cursor == window_t.size

    float_arena = lib.harness_arena_size(ptr(aligned(data)), len(data), 1)
    int_arena = lib.harness_arena_size(ptr(aligned(data)), len(data), 0)
    assert 0 < int_arena < float_arena


def test_c_detector_reports_alarms_and_flushes_severity_on_tick(lib, setup):
    net, calibration = setup
    # A threshold low enough that the random network raises alarms on this capture.
    float_logits = np.concatenate([FloatEngine(net).segment_logits(p, STEPS, HOP) for p in calibration])
    threshold = float(np.quantile(float_logits, 0.6))
    post = postprocess(threshold_logit=threshold, threshold_probability=float(sigmoid(threshold)), refractory_ms=3000)
    _, data = make_package(net, calibration, post=post)
    t, frames, lengths = synthetic_frames(seed=11)

    events, _ = run_detector(lib, data, t, frames, lengths, mode=0, final_tick=int(t.max()) + 1_000_000)
    alarm_t, _ = events.alarms()
    assert alarm_t.size >= 1
    assert np.all(np.diff(alarm_t.astype(np.int64)) >= 3_000_000)
    verdicts = events.severities()
    assert sorted(verdicts) == sorted(int(a) for a in alarm_t)  # Every alarm got exactly one verdict.
