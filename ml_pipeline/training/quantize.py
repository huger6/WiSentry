"""Folding, quantization and numpy reference engines for the on-device CnnGru.

- ``fold_network`` turns a trained ``FallDetector`` into plain float tensors, with the
  input normalization and every BatchNorm folded into the convolutions.
- ``quantize_network`` derives the int8/int16 tensors of the model package from that
  network and calibration signals.
- ``FloatEngine`` and ``IntEngine`` run those tensors over whole segments with exactly the
  arithmetic of firmware/components/fall_inference/fall_model.c. ``IntEngine`` is bit-exact with the
  C integer engine, which lets the exporter measure the quantization error (and the tests
  check the C code) without a device.

Arithmetic and formats: docs/model_package.md.
"""
from __future__ import annotations

import math

import numpy as np

from .package import (ACTIVATION_NONE, ACTIVATION_RELU, FloatLayer, FloatNetwork, GruBlock, QuantizedLayer,
                      QuantizedNetwork)

INT32_MIN, INT32_MAX = -(2 ** 31), 2 ** 31 - 1
Q12 = 4096.0
Q15 = 32768.0

# The firmware's constant table (fixed_math.c): T[i] = round(32767 * tanh((i - 256) / 32)).
TANH_TABLE = np.floor(32767 * np.tanh((np.arange(513) - 256) / 32) + 0.5).astype(np.int64)


# --------------------------------------------------------------------------------------
# Folding
# --------------------------------------------------------------------------------------

def fold_network(model) -> FloatNetwork:
    """Float tensors of a trained CnnGru with normalization and BatchNorm folded in."""
    if getattr(model.cfg, "arch", None) != "cnn_gru":
        raise ValueError("only the cnn_gru architecture can run on the receiver")

    def array(tensor) -> np.ndarray:
        return tensor.detach().cpu().double().numpy()

    front = model.front
    mean, std = array(front.mean), array(front.std)

    # Layer 0: 1x1 mix of the normalized input, (x - mean) / std folded into W and b.
    mix_w = array(front.mix.weight)[:, :, 0]                       # (M, C)
    mix_b = array(front.mix.bias)
    layers = [FloatLayer((mix_w / std[None, :])[:, None, :].astype(np.float32),
                         (mix_b - (mix_w * (mean / std)[None, :]).sum(axis=1)).astype(np.float32),
                         1, 1, ACTIVATION_NONE)]

    # Strided convolutions, each followed by BatchNorm (eval statistics) and ReLU.
    modules = list(front.convs)
    for conv, norm in zip(modules[0::3], modules[1::3]):
        scale = array(norm.weight) / np.sqrt(array(norm.running_var) + norm.eps)
        weight = array(conv.weight) * scale[:, None, None]          # (out, in, k)
        bias = (array(conv.bias) - array(norm.running_mean)) * scale + array(norm.bias)
        layers.append(FloatLayer(weight.transpose(0, 2, 1).astype(np.float32), bias.astype(np.float32),
                                 int(conv.kernel_size[0]), int(conv.stride[0]), ACTIVATION_RELU))

    gru = model.head.gru
    return FloatNetwork(
        layers=layers,
        w_ih=array(gru.weight_ih_l0).astype(np.float32),
        b_ih=array(gru.bias_ih_l0).astype(np.float32),
        w_hh=array(gru.weight_hh_l0).astype(np.float32),
        b_hh=array(gru.bias_hh_l0).astype(np.float32),
        w_out=array(model.head.out.weight)[0].astype(np.float32),
        out_bias=float(array(model.head.out.bias)[0]),
    )


# --------------------------------------------------------------------------------------
# Shared helpers
# --------------------------------------------------------------------------------------

def _windows(a: np.ndarray, kernel: int, stride: int) -> np.ndarray:
    """(outputs, kernel * in) matrix of each output's last ``kernel`` inputs (oldest first)."""
    count = (a.shape[0] - kernel) // stride + 1
    if count <= 0:
        return np.zeros((0, kernel * a.shape[1]), dtype=a.dtype)
    index = np.arange(count)[:, None] * stride + np.arange(kernel)[None, :]
    return a[index].reshape(count, kernel * a.shape[1])


def window_starts(features: int, steps: int, hop: int) -> np.ndarray:
    """Feature index of every window that fits a segment of ``features`` front-end steps."""
    return np.arange(0, features - steps + 1, hop, dtype=np.int64) if features >= steps else np.zeros(0, np.int64)


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


# --------------------------------------------------------------------------------------
# Float engine
# --------------------------------------------------------------------------------------

class FloatEngine:
    """The folded float network over whole segments (calibration and reference)."""

    def __init__(self, net: FloatNetwork):
        self.net = net

    def front_end(self, x: np.ndarray) -> list[np.ndarray]:
        """Outputs of every front-end layer for one segment (samples, C)."""
        outputs, a = [], np.asarray(x, dtype=np.float64)
        for layer in self.net.layers:
            out = layer.weight.shape[0]
            a = _windows(a, layer.kernel, layer.stride) @ layer.weight.reshape(out, -1).T.astype(np.float64)
            a = a + layer.bias.astype(np.float64)
            if layer.activation == ACTIVATION_RELU:
                a = np.maximum(a, 0.0)
            outputs.append(a)
        return outputs

    def logits(self, features: np.ndarray, starts: np.ndarray, steps: int) -> np.ndarray:
        net, h_size = self.net, self.net.hidden
        gi_all = features @ net.w_ih.T.astype(np.float64) + net.b_ih
        h = np.zeros((starts.size, h_size))
        for t in range(steps):
            gi = gi_all[starts + t]
            gh = h @ net.w_hh.T.astype(np.float64) + net.b_hh
            r = sigmoid(gi[:, :h_size] + gh[:, :h_size])
            z = sigmoid(gi[:, h_size:2 * h_size] + gh[:, h_size:2 * h_size])
            n = np.tanh(gi[:, 2 * h_size:] + r * gh[:, 2 * h_size:])
            h = (1.0 - z) * n + z * h
        return h @ net.w_out.astype(np.float64) + net.out_bias

    def segment_logits(self, x: np.ndarray, steps: int, hop: int) -> np.ndarray:
        features = self.front_end(x)[-1]
        return self.logits(features, window_starts(features.shape[0], steps, hop), steps)


# --------------------------------------------------------------------------------------
# Integer engine (bit-exact with fall_model.c)
# --------------------------------------------------------------------------------------

def requant(acc: np.ndarray, multiplier: np.ndarray, shift: np.ndarray) -> np.ndarray:
    """(acc * m + 2^(s - 1)) >> s with 64-bit products, saturated to int32."""
    acc = np.asarray(acc, dtype=np.int64)
    m = np.asarray(multiplier, dtype=np.int64)
    s = np.asarray(shift, dtype=np.int64)
    value = (acc * m + np.left_shift(np.int64(1), s - 1)) >> s
    return np.clip(value, INT32_MIN, INT32_MAX)


def tanh_q12(x: np.ndarray) -> np.ndarray:
    u = np.clip(x, -32768, 32767) + 32768
    i, f = u >> 7, u & 127
    a, b = TANH_TABLE[i], TANH_TABLE[i + 1]
    return a + (((b - a) * f + 64) >> 7)


def sigmoid_q12(x: np.ndarray) -> np.ndarray:
    return (32768 + tanh_q12(x >> 1)) >> 1


def quantize_input(x: np.ndarray, scale: float) -> np.ndarray:
    """floor(x / scale + 0.5) in float32, as the firmware does, saturated to int16."""
    value = np.floor(np.asarray(x, dtype=np.float32) / np.float32(scale) + np.float32(0.5))
    return np.clip(value, -32768, 32767).astype(np.int16)


def _int_matmul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Exact integer matrix product through float64 (all sums stay far below 2^53)."""
    return np.rint(a.astype(np.float64) @ b.astype(np.float64)).astype(np.int64)


class IntEngine:
    """The quantized network with the firmware's integer arithmetic."""

    def __init__(self, net: QuantizedNetwork):
        self.net = net

    def front_end(self, q: np.ndarray) -> list[np.ndarray]:
        """Outputs (int16) of every front-end layer for one segment of int16 inputs."""
        outputs, a = [], np.asarray(q, dtype=np.int64)
        for layer in self.net.layers:
            acc = _int_matmul(_windows(a, layer.kernel, layer.stride),
                              layer.weight.reshape(layer.out_channels, -1).T) + layer.bias.astype(np.int64)
            a = np.clip(requant(acc, layer.multiplier, layer.shift), -32768, 32767)
            if layer.activation == ACTIVATION_RELU:
                a = np.maximum(a, 0)
            outputs.append(a.astype(np.int16))
        return outputs

    def logits(self, features: np.ndarray, starts: np.ndarray) -> np.ndarray:
        net, h_size = self.net, self.net.hidden
        ih, hh = net.gru_ih, net.gru_hh
        gi_all = requant(_int_matmul(features, ih.weight.T) + ih.bias.astype(np.int64), ih.multiplier, ih.shift)
        h = np.zeros((starts.size, h_size), dtype=np.int64)
        for t in range(net.window_steps):
            gi = gi_all[starts + t]
            gh = requant(_int_matmul(h, hh.weight.T) + hh.bias.astype(np.int64), hh.multiplier, hh.shift)
            r = sigmoid_q12(gi[:, :h_size] + gh[:, :h_size])
            z = sigmoid_q12(gi[:, h_size:2 * h_size] + gh[:, h_size:2 * h_size])
            n = tanh_q12(gi[:, 2 * h_size:] + ((r * gh[:, 2 * h_size:]) >> 15))
            h = np.clip(n + ((z * (h - n)) >> 15), -32767, 32767)
        acc = _int_matmul(h, net.w_out.astype(np.int64))
        step = np.float32(net.w_out_scale) / np.float32(32768.0)
        return acc.astype(np.float32) * step + np.float32(net.out_bias)

    def segment_logits(self, x: np.ndarray) -> np.ndarray:
        """Window logits of one segment of float signal (quantized like the firmware)."""
        features = self.front_end(quantize_input(x, self.net.input_scale))[-1]
        return self.logits(features, window_starts(features.shape[0], self.net.window_steps, self.net.hop_steps))


# --------------------------------------------------------------------------------------
# Quantization
# --------------------------------------------------------------------------------------

def multiplier_shift(real: float) -> tuple[int, int]:
    """Represent a positive real multiplier as m * 2^-s, m in [2^30, 2^31), s in [1, 62]."""
    if real == 0.0:
        return 0, 1
    if not 2.0 ** -32 < real <= 2.0 ** 29:
        raise ValueError(f"requantization multiplier {real:g} is outside (2^-32, 2^29]")
    exponent = math.floor(math.log2(real))
    mantissa = round(real * 2.0 ** (30 - exponent))
    if mantissa >= 2 ** 31:
        mantissa //= 2
        exponent += 1
    return int(mantissa), 30 - exponent


def _quantize_rows(weight: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Symmetric int8 per output row: returns (int8 weights, scale per row)."""
    flat = weight.reshape(weight.shape[0], -1).astype(np.float64)
    peak = np.abs(flat).max(axis=1)
    scale = np.where(peak > 0, peak / 127.0, 1.0)
    q = np.clip(np.rint(flat / scale[:, None]), -127, 127).astype(np.int8)
    return q.reshape(weight.shape), scale


def _requant_params(real: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    pairs = [multiplier_shift(float(value)) for value in real]
    return np.asarray([p[0] for p in pairs], dtype=np.int32), np.asarray([p[1] for p in pairs], dtype=np.uint8)


def _bias(real: np.ndarray, unit: np.ndarray, weight: np.ndarray, input_peak: int, what: str) -> np.ndarray:
    """Bias in accumulator units, checking that no accumulator can leave int32."""
    q = np.rint(real.astype(np.float64) / unit)
    worst = np.abs(weight.reshape(weight.shape[0], -1).astype(np.int64)).sum(axis=1) * input_peak + np.abs(q)
    if np.any(worst >= 2 ** 31):
        raise ValueError(f"{what}: an accumulator could overflow int32 (rescale the model)")
    return q.astype(np.int32)


def quantize_network(net: FloatNetwork, calibration: list[np.ndarray], window_steps: int, hop_steps: int,
                     headroom: float = 1.25) -> tuple[QuantizedNetwork, dict]:
    """Quantize ``net`` with activation ranges measured on ``calibration`` segments."""
    engine = FloatEngine(net)
    input_peak = 0.0
    layer_peaks = np.zeros(len(net.layers))
    for segment in calibration:
        if segment.shape[0] == 0:
            continue
        input_peak = max(input_peak, float(np.abs(segment).max()))
        for i, output in enumerate(engine.front_end(segment)):
            if output.size:
                layer_peaks[i] = max(layer_peaks[i], float(np.abs(output).max()))
    if input_peak == 0.0:
        raise ValueError("calibration signal is empty or all zero")

    input_scale = input_peak * headroom / 32767.0
    in_scale, layers = input_scale, []
    for layer, peak in zip(net.layers, layer_peaks):
        output_scale = max(peak, 1e-6) * headroom / 32767.0
        weight, weight_scale = _quantize_rows(layer.weight)
        unit = in_scale * weight_scale
        bias = _bias(layer.bias, unit, weight, 32768, "front-end layer")
        multiplier, shift = _requant_params(unit / output_scale)
        layers.append(QuantizedLayer(layer.kernel, layer.stride, layer.activation, weight, bias,
                                     multiplier, shift, float(output_scale)))
        in_scale = output_scale

    # GRU: x in the last front-end scale, h in Q15; pre-activations requantized to Q12.
    w_ih, s_ih = _quantize_rows(net.w_ih)
    unit_ih = in_scale * s_ih
    m_ih, sh_ih = _requant_params(unit_ih * Q12)
    gru_ih = GruBlock(w_ih, _bias(net.b_ih, unit_ih, w_ih, 32768, "GRU input weights"), m_ih, sh_ih)

    w_hh, s_hh = _quantize_rows(net.w_hh)
    unit_hh = s_hh / Q15
    m_hh, sh_hh = _requant_params(unit_hh * Q12)
    gru_hh = GruBlock(w_hh, _bias(net.b_hh, unit_hh, w_hh, 32767, "GRU hidden weights"), m_hh, sh_hh)

    peak_out = float(np.abs(net.w_out).max())
    w_out_scale = peak_out / 127.0 if peak_out > 0 else 1.0
    w_out = np.clip(np.rint(net.w_out / w_out_scale), -127, 127).astype(np.int8)

    quantized = QuantizedNetwork(float(input_scale), layers, gru_ih, gru_hh, w_out, float(w_out_scale),
                                 float(net.out_bias), window_steps, hop_steps)
    calibration_report = {
        "headroom": headroom,
        "input_peak": input_peak,
        "layer_peaks": layer_peaks.tolist(),
        "segments": len(calibration),
        "samples": int(sum(segment.shape[0] for segment in calibration)),
    }
    return quantized, calibration_report


def compare_logits(float_net: FloatNetwork, int_net: QuantizedNetwork, segments: list[np.ndarray],
                   threshold_logit: float, max_windows: int = 20000) -> dict:
    """Logit error of the integer network against the float network on ``segments``."""
    float_engine, int_engine = FloatEngine(float_net), IntEngine(int_net)
    steps, hop = int_net.window_steps, int_net.hop_steps
    reference, quantized = [], []
    total = 0
    for segment in segments:
        f = float_engine.segment_logits(segment, steps, hop)
        q = int_engine.segment_logits(segment)
        reference.append(f)
        quantized.append(q.astype(np.float64))
        total += f.size
        if total >= max_windows:
            break
    if not total:
        return {"windows": 0}
    f, q = np.concatenate(reference), np.concatenate(quantized)
    error = np.abs(q - f)
    return {
        "windows": int(f.size),
        "logit_error_max": float(error.max()),
        "logit_error_mean": float(error.mean()),
        "logit_error_p99": float(np.quantile(error, 0.99)),
        "probability_error_max": float(np.abs(sigmoid(q) - sigmoid(f)).max()),
        "decision_agreement": float(np.mean((f >= threshold_logit) == (q >= threshold_logit))),
        "float_logit_range": [float(f.min()), float(f.max())],
    }
