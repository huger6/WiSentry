"""Model package format (``.wsm``): constants, writer and reader.

The layout is documented in docs/model_package.md. The firmware parser is
firmware/components/fall_inference/model_package.c and its constants live in
firmware/components/fall_inference/wsm_format.h; tests/test_firmware_inference.py checks that the
constants below match that header.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import struct
from dataclasses import dataclass, field

import numpy as np

# --------------------------------------------------------------------------------------
# Constants (mirrored in wsm_format.h as WSM_<name>)
# --------------------------------------------------------------------------------------

MAGIC = b"WSMP"
FORMAT_VERSION = 1
HEADER_SIZE = 32
SECTION_HEADER_SIZE = 8
TRAILER_SIZE = 32
MAX_PACKAGE_SIZE = 262144

SECTION_IDENTITY = 1
SECTION_METADATA = 2
SECTION_INPUT = 3
SECTION_FILTER = 4
SECTION_NETWORK = 5
SECTION_POSTPROCESS = 6
SECTION_NETWORK_F32 = 7

ARCH_CNN_GRU = 1
ACTIVATION_NONE = 0
ACTIVATION_RELU = 1
BAND_ANY = 0
BAND_2G4 = 1
BAND_5G = 2

INPUT_FIXED_SIZE = 20
FILTER_FIXED_SIZE = 12
NETWORK_FIXED_SIZE = 16
LAYER_DESCRIPTOR_SIZE = 8
POSTPROCESS_SIZE = 32

MAX_ID_LEN = 47
MAX_CSI_LEN = 1008
MAX_CHANNELS = 64
MAX_HAMPEL_HALF = 7
MAX_SOS_SECTIONS = 8
MAX_LAYERS = 4
MAX_LAYER_CHANNELS = 64
MAX_KERNEL = 15
MAX_STRIDE = 4
MAX_HIDDEN = 64
MAX_WINDOW_STEPS = 128
MAX_VOTES = 8
MIN_SHIFT = 1
MAX_SHIFT = 62
GATE_FRAC_BITS = 12

# Every integer constant shared with wsm_format.h, by its name without the WSM_ prefix.
C_CONSTANTS = {
    name: value for name, value in globals().items()
    if name.isupper() and isinstance(value, int) and name != "C_CONSTANTS"
}

_MODEL_ID = re.compile(r"^[A-Za-z0-9._-]{1,47}$")

_INPUT = struct.Struct("<HHBBBxIIHxx")          # 20 bytes, then u16 subcarriers.
_FILTER = struct.Struct("<BBxxff")               # 12 bytes, then f32 sos and zi.
_NETWORK = struct.Struct("<BBBxHHHxxf")          # 16 bytes, then layer descriptors.
_LAYER = struct.Struct("<HBBBxxx")               # 8 bytes per layer descriptor.
_POSTPROCESS = struct.Struct("<ffBBxxIffHHHxx")  # 32 bytes.
_HEADER = struct.Struct("<4sHHIHH16x")           # 32 bytes.
_SECTION = struct.Struct("<HHI")                 # 8 bytes.

assert _INPUT.size == INPUT_FIXED_SIZE and _FILTER.size == FILTER_FIXED_SIZE
assert _NETWORK.size == NETWORK_FIXED_SIZE and _LAYER.size == LAYER_DESCRIPTOR_SIZE
assert _POSTPROCESS.size == POSTPROCESS_SIZE and _HEADER.size == HEADER_SIZE


# --------------------------------------------------------------------------------------
# Package content
# --------------------------------------------------------------------------------------

@dataclass
class QuantizedLayer:
    """One front-end layer of the integer network; weights are [out][kernel][in]."""

    kernel: int
    stride: int
    activation: int
    weight: np.ndarray              # int8 (out, kernel, in).
    bias: np.ndarray                # int32 (out,), accumulator units.
    multiplier: np.ndarray          # int32 (out,).
    shift: np.ndarray               # uint8 (out,).
    output_scale: float

    @property
    def out_channels(self) -> int:
        return int(self.weight.shape[0])

    @property
    def in_channels(self) -> int:
        return int(self.weight.shape[2])


@dataclass
class GruBlock:
    """GRU rows (r, z, n) of one weight matrix, requantized to Q12 pre-activations."""

    weight: np.ndarray              # int8 (3H, cols).
    bias: np.ndarray                # int32 (3H,).
    multiplier: np.ndarray          # int32 (3H,).
    shift: np.ndarray               # uint8 (3H,).


@dataclass
class QuantizedNetwork:
    input_scale: float
    layers: list[QuantizedLayer]
    gru_ih: GruBlock
    gru_hh: GruBlock
    w_out: np.ndarray               # int8 (H,).
    w_out_scale: float
    out_bias: float
    window_steps: int
    hop_steps: int

    @property
    def hidden(self) -> int:
        return int(self.w_out.size)

    @property
    def input_dim(self) -> int:
        return self.layers[-1].out_channels

    @property
    def total_stride(self) -> int:
        return math.prod(layer.stride for layer in self.layers)


@dataclass
class FloatLayer:
    weight: np.ndarray              # float32 (out, kernel, in).
    bias: np.ndarray                # float32 (out,).
    kernel: int
    stride: int
    activation: int


@dataclass
class FloatNetwork:
    """Float network with the input normalization and BatchNorm folded in."""

    layers: list[FloatLayer]
    w_ih: np.ndarray                # float32 (3H, I).
    b_ih: np.ndarray                # float32 (3H,).
    w_hh: np.ndarray                # float32 (3H, H).
    b_hh: np.ndarray                # float32 (3H,).
    w_out: np.ndarray               # float32 (H,).
    out_bias: float

    @property
    def hidden(self) -> int:
        return int(self.w_out.size)

    @property
    def total_stride(self) -> int:
        return math.prod(layer.stride for layer in self.layers)

    @property
    def receptive_field(self) -> int:
        size, jump = 1, 1
        for layer in self.layers:
            size += (layer.kernel - 1) * jump
            jump *= layer.stride
        return size


@dataclass
class InputSpec:
    csi_len: int
    subcarriers: list[int]
    wifi_band: int
    wifi_channel: int
    bandwidth_mhz: int
    sample_period_us: int
    gap_us: int
    trim_samples: int


@dataclass
class FilterSpec:
    hampel_half_window: int
    hampel_sigmas: float
    hampel_min_scale: float
    sos: np.ndarray                 # (S, 6).
    zi: np.ndarray                  # (S, 2).


@dataclass
class PostprocessSpec:
    threshold_probability: float
    threshold_logit: float
    votes_needed: int
    votes_window: int
    refractory_ms: int
    gate_threshold: float | None
    stillness_threshold: float | None
    energy_window_samples: int
    severity_window_samples: int
    severity_min_samples: int


@dataclass
class ModelPackage:
    model_id: str
    input: InputSpec
    filter: FilterSpec
    network: QuantizedNetwork
    postprocess: PostprocessSpec
    float_network: FloatNetwork | None = None
    metadata: dict = field(default_factory=dict)

    # ----------------------------------------------------------------------------------

    def validate(self) -> None:
        """Raise ValueError for anything the firmware parser would reject."""
        net, spec = self.network, self.input
        checks = [
            (_MODEL_ID.match(self.model_id) is not None, f"model id {self.model_id!r} must match [A-Za-z0-9._-]{{1,47}}"),
            (1 <= len(spec.subcarriers) <= MAX_CHANNELS, "1-64 subcarriers"),
            (2 <= spec.csi_len <= MAX_CSI_LEN and spec.csi_len % 2 == 0, "csi_len must be even and <= 1008"),
            (all(0 <= s < spec.csi_len // 2 for s in spec.subcarriers), "subcarrier index beyond csi_len / 2"),
            (spec.sample_period_us > 0 and spec.gap_us > spec.sample_period_us, "gap_us must exceed the period"),
            (0 <= self.filter.hampel_half_window <= MAX_HAMPEL_HALF, "Hampel half window <= 7"),
            (1 <= len(self.filter.sos) <= MAX_SOS_SECTIONS, "1-8 band-pass sections"),
            (1 <= len(net.layers) <= MAX_LAYERS, "1-4 front-end layers"),
            (net.layers[0].in_channels == len(spec.subcarriers), "layer 0 input differs from the subcarrier count"),
            (1 <= net.hidden <= MAX_HIDDEN, "GRU hidden size 1-64"),
            (1 <= net.window_steps <= MAX_WINDOW_STEPS and net.hop_steps >= 1, "window_steps 1-128, hop >= 1"),
            (1 <= self.postprocess.votes_needed <= self.postprocess.votes_window <= MAX_VOTES, "votes"),
            (self.postprocess.energy_window_samples >= 1, "energy window"),
        ]
        for layer in net.layers:
            checks += [
                (1 <= layer.out_channels <= MAX_LAYER_CHANNELS, "layer channels 1-64"),
                (1 <= layer.kernel <= MAX_KERNEL and 1 <= layer.stride <= MAX_STRIDE, "kernel 1-15, stride 1-4"),
                (np.all((layer.shift >= MIN_SHIFT) & (layer.shift <= MAX_SHIFT)), "layer shift outside 1-62"),
            ]
        for block in (net.gru_ih, net.gru_hh):
            checks.append((np.all((block.shift >= MIN_SHIFT) & (block.shift <= MAX_SHIFT)), "GRU shift outside 1-62"))
        for ok, message in checks:
            if not ok:
                raise ValueError(f"invalid model package: {message}")

    # ----------------------------------------------------------------------------------

    def to_bytes(self) -> bytes:
        self.validate()
        sections = [
            (SECTION_IDENTITY, bytes([len(self.model_id)]) + self.model_id.encode("ascii")),
            (SECTION_METADATA, json.dumps(self.metadata, sort_keys=True, default=_json_default).encode("utf-8")),
            (SECTION_INPUT, _input_payload(self.input)),
            (SECTION_FILTER, _filter_payload(self.filter)),
            (SECTION_NETWORK, _network_payload(self.network)),
            (SECTION_POSTPROCESS, _postprocess_payload(self.postprocess)),
        ]
        if self.float_network is not None:
            sections.append((SECTION_NETWORK_F32, _float_payload(self.float_network)))

        body = bytearray()
        for kind, payload in sections:
            body += _SECTION.pack(kind, 0, len(payload)) + payload
            body += b"\0" * (-len(body) % 4)

        total = HEADER_SIZE + len(body) + TRAILER_SIZE
        if total > MAX_PACKAGE_SIZE:
            raise ValueError(f"package is {total} bytes, above the {MAX_PACKAGE_SIZE}-byte model partition")
        data = _HEADER.pack(MAGIC, FORMAT_VERSION, HEADER_SIZE, total, len(sections), 0) + bytes(body)

        return data + hashlib.sha256(data).digest()

    @classmethod
    def from_bytes(cls, data: bytes) -> "ModelPackage":
        """Parse a package written by ``to_bytes`` (used by ``inspect`` and the tests)."""
        if len(data) < HEADER_SIZE + TRAILER_SIZE:
            raise ValueError("package too small")
        magic, version, header_size, total, count, _ = _HEADER.unpack_from(data)
        if magic != MAGIC or version != FORMAT_VERSION or header_size != HEADER_SIZE or total != len(data):
            raise ValueError("not a version 1 model package")
        if hashlib.sha256(data[:-TRAILER_SIZE]).digest() != data[-TRAILER_SIZE:]:
            raise ValueError("SHA-256 trailer mismatch")

        sections, offset = {}, HEADER_SIZE
        for _ in range(count):
            kind, _, length = _SECTION.unpack_from(data, offset)
            sections[kind] = data[offset + SECTION_HEADER_SIZE:offset + SECTION_HEADER_SIZE + length]
            offset += SECTION_HEADER_SIZE + length
            offset += -offset % 4

        identity = sections[SECTION_IDENTITY]
        input_spec = _read_input(sections[SECTION_INPUT])
        network = _read_network(sections[SECTION_NETWORK], len(input_spec.subcarriers))
        float_network = None
        if SECTION_NETWORK_F32 in sections:
            float_network = _read_float(sections[SECTION_NETWORK_F32], network)

        return cls(
            model_id=identity[1:1 + identity[0]].decode("ascii"),
            input=input_spec,
            filter=_read_filter(sections[SECTION_FILTER]),
            network=network,
            postprocess=_read_postprocess(sections[SECTION_POSTPROCESS]),
            float_network=float_network,
            metadata=json.loads(sections[SECTION_METADATA]) if SECTION_METADATA in sections else {},
        )


def sha256_hex(data: bytes, length: int = 8) -> str:
    """Start of a package's SHA-256 trailer in hex, as the receiver reports it."""
    return data[-TRAILER_SIZE:][:length].hex()


# --------------------------------------------------------------------------------------
# Writer helpers
# --------------------------------------------------------------------------------------

def _json_default(value):
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    return str(value)


def _optional(value: float | None) -> float:
    return math.nan if value is None else float(value)


class _Tensors:
    """Payload builder: every tensor starts at a multiple of 4 bytes."""

    def __init__(self, prefix: bytes = b""):
        self.data = bytearray(prefix)

    def add(self, array, dtype: str) -> None:
        self.data += b"\0" * (-len(self.data) % 4)
        self.data += np.ascontiguousarray(array, dtype=np.dtype(dtype).newbyteorder("<")).tobytes()


def _input_payload(spec: InputSpec) -> bytes:
    head = _INPUT.pack(spec.csi_len, len(spec.subcarriers), spec.wifi_band, spec.wifi_channel,
                       spec.bandwidth_mhz, spec.sample_period_us, spec.gap_us, spec.trim_samples)
    return head + np.asarray(spec.subcarriers, dtype="<u2").tobytes()


def _filter_payload(spec: FilterSpec) -> bytes:
    sos = np.asarray(spec.sos, dtype="<f4").reshape(-1, 6)
    zi = np.asarray(spec.zi, dtype="<f4").reshape(-1, 2)
    head = _FILTER.pack(spec.hampel_half_window, len(sos), spec.hampel_sigmas, spec.hampel_min_scale)
    return head + sos.tobytes() + zi.tobytes()


def _network_payload(net: QuantizedNetwork) -> bytes:
    head = _NETWORK.pack(ARCH_CNN_GRU, len(net.layers), GATE_FRAC_BITS, net.hidden, net.window_steps,
                         net.hop_steps, net.input_scale)
    head += b"".join(_LAYER.pack(layer.out_channels, layer.kernel, layer.stride, layer.activation)
                     for layer in net.layers)
    out = _Tensors(head)
    for layer in net.layers:
        out.add(layer.weight, "i1")
        out.add(layer.bias, "i4")
        out.add(layer.multiplier, "i4")
        out.add(layer.shift, "u1")
        out.add([layer.output_scale], "f4")
    for block in (net.gru_ih, net.gru_hh):
        out.add(block.weight, "i1")
        out.add(block.bias, "i4")
        out.add(block.multiplier, "i4")
        out.add(block.shift, "u1")
    out.add(net.w_out, "i1")
    out.add([net.w_out_scale, net.out_bias], "f4")
    return bytes(out.data)


def _float_payload(net: FloatNetwork) -> bytes:
    out = _Tensors()
    for layer in net.layers:
        out.add(layer.weight, "f4")
        out.add(layer.bias, "f4")
    for array in (net.w_ih, net.b_ih, net.w_hh, net.b_hh, net.w_out, [net.out_bias]):
        out.add(array, "f4")
    return bytes(out.data)


def _postprocess_payload(spec: PostprocessSpec) -> bytes:
    return _POSTPROCESS.pack(spec.threshold_probability, spec.threshold_logit, spec.votes_needed, spec.votes_window,
                             spec.refractory_ms, _optional(spec.gate_threshold), _optional(spec.stillness_threshold),
                             spec.energy_window_samples, spec.severity_window_samples, spec.severity_min_samples)


# --------------------------------------------------------------------------------------
# Reader helpers
# --------------------------------------------------------------------------------------

class _Reader:
    def __init__(self, data: bytes, offset: int = 0):
        self.data, self.offset = data, offset

    def take(self, dtype: str, count: int) -> np.ndarray:
        self.offset += -self.offset % 4
        dt = np.dtype(dtype).newbyteorder("<")
        array = np.frombuffer(self.data, dtype=dt, count=count, offset=self.offset)
        self.offset += dt.itemsize * count
        return array.astype(dt.newbyteorder("="))


def _read_input(data: bytes) -> InputSpec:
    csi_len, channels, band, channel, bandwidth, period, gap, trim = _INPUT.unpack_from(data)
    subcarriers = np.frombuffer(data, dtype="<u2", count=channels, offset=INPUT_FIXED_SIZE).tolist()
    return InputSpec(csi_len, subcarriers, band, channel, bandwidth, period, gap, trim)


def _read_filter(data: bytes) -> FilterSpec:
    half, sections, sigmas, min_scale = _FILTER.unpack_from(data)
    values = np.frombuffer(data, dtype="<f4", offset=FILTER_FIXED_SIZE).astype(np.float64)
    return FilterSpec(half, sigmas, min_scale, values[:6 * sections].reshape(sections, 6),
                      values[6 * sections:8 * sections].reshape(sections, 2))


def _read_network(data: bytes, channels: int) -> QuantizedNetwork:
    _, count, _, hidden, steps, hop, input_scale = _NETWORK.unpack_from(data)
    descriptors = [_LAYER.unpack_from(data, NETWORK_FIXED_SIZE + LAYER_DESCRIPTOR_SIZE * i) for i in range(count)]
    reader = _Reader(data, NETWORK_FIXED_SIZE + LAYER_DESCRIPTOR_SIZE * count)
    layers, in_channels = [], channels
    for out, kernel, stride, activation in descriptors:
        weight = reader.take("i1", out * kernel * in_channels).reshape(out, kernel, in_channels)
        bias, multiplier = reader.take("i4", out), reader.take("i4", out)
        shift = reader.take("u1", out)
        scale = float(reader.take("f4", 1)[0])
        layers.append(QuantizedLayer(kernel, stride, activation, weight, bias, multiplier, shift, scale))
        in_channels = out
    blocks = []
    for cols in (in_channels, hidden):
        weight = reader.take("i1", 3 * hidden * cols).reshape(3 * hidden, cols)
        bias, multiplier = reader.take("i4", 3 * hidden), reader.take("i4", 3 * hidden)
        blocks.append(GruBlock(weight, bias, multiplier, reader.take("u1", 3 * hidden)))
    w_out = reader.take("i1", hidden)
    w_out_scale, out_bias = (float(v) for v in reader.take("f4", 2))
    return QuantizedNetwork(input_scale, layers, blocks[0], blocks[1], w_out, w_out_scale, out_bias, steps, hop)


def _read_float(data: bytes, net: QuantizedNetwork) -> FloatNetwork:
    reader = _Reader(data)
    layers = []
    for layer in net.layers:
        shape = layer.weight.shape
        weight = reader.take("f4", int(np.prod(shape))).reshape(shape)
        layers.append(FloatLayer(weight, reader.take("f4", shape[0]), layer.kernel, layer.stride, layer.activation))
    h, i = net.hidden, net.input_dim
    w_ih = reader.take("f4", 3 * h * i).reshape(3 * h, i)
    b_ih = reader.take("f4", 3 * h)
    w_hh = reader.take("f4", 3 * h * h).reshape(3 * h, h)
    b_hh = reader.take("f4", 3 * h)
    w_out = reader.take("f4", h)
    return FloatNetwork(layers, w_ih, b_ih, w_hh, b_hh, w_out, float(reader.take("f4", 1)[0]))


def _read_postprocess(data: bytes) -> PostprocessSpec:
    (probability, logit, needed, window, refractory, gate, stillness,
     energy, severity, severity_min) = _POSTPROCESS.unpack(data)
    return PostprocessSpec(probability, logit, needed, window, refractory, None if math.isnan(gate) else gate,
                           None if math.isnan(stillness) else stillness, energy, severity, severity_min)
