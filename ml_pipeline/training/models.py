"""1D-CNN + GRU (and CNN + TCN) fall detectors with exact cached-feature streaming.

The front end uses unpadded causal convolutions. For a segment ``x``, front-end
output ``m`` depends only on ``x[stride*m : stride*m + receptive_field]``, so the
features of any stride-aligned window equal a slice of the features computed once
over the whole segment. Streaming inference therefore runs the convolutions once per
segment and only re-runs the temporal head (GRU/TCN) for every hop.

Shapes used in the comments below (defaults):
    B  = batch size
    C  = input channels (52 subcarriers, +1 with trailing_rms normalization)
    L  = input samples per window (411 = 400 window + 11 margin)
    C' = front-end output channels (32)
    T  = front-end output steps per window (100)
"""
from __future__ import annotations

import copy
import time

import numpy as np
import torch
from torch import nn

from .config import ModelConfig
from .dataset import Dataset, WindowIndex


# --------------------------------------------------------------------------------------
# Network building blocks
# --------------------------------------------------------------------------------------

class FrontEnd(nn.Module):
    """Input normalization, 1x1 subcarrier mixing and strided causal convolutions."""

    def __init__(self, in_channels: int, cfg: ModelConfig):
        super().__init__()

        # Normalization statistics are buffers: saved in model.pt but not trained.
        self.register_buffer("mean", torch.zeros(in_channels))
        self.register_buffer("std", torch.ones(in_channels))

        # Kernel size 1: combines subcarriers at each instant (no time context).
        self.mix = nn.Conv1d(in_channels, cfg.mix_channels, 1)

        # Strided convolutions without padding (required for exact streaming).
        layers: list[nn.Module] = []
        channels = cfg.mix_channels
        for out, kernel, stride in zip(cfg.conv_channels, cfg.kernels, cfg.strides):
            layers += [
                nn.Conv1d(channels, out, kernel, stride=stride),
                nn.BatchNorm1d(out),
                nn.ReLU(),
            ]
            channels = out

        self.convs = nn.Sequential(*layers)
        self.out_channels = channels

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """(B, C, L) -> (B, C', T)."""
        x = (x - self.mean[None, :, None]) / self.std[None, :, None]

        return self.convs(self.mix(x))


class GruHead(nn.Module):
    """Reads the front-end steps in order; classifies from the final hidden state."""

    def __init__(self, channels: int, cfg: ModelConfig):
        super().__init__()
        self.gru = nn.GRU(channels, cfg.gru_hidden, batch_first=True)
        self.dropout = nn.Dropout(cfg.dropout)
        self.out = nn.Linear(cfg.gru_hidden, 1)

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        """(B, C', T) -> (B,) logits."""
        output, _ = self.gru(features.transpose(1, 2))     # GRU expects (B, T, C').
        last = output[:, -1]                               # State after the whole window.

        return self.out(self.dropout(last)).squeeze(-1)


class CausalBlock(nn.Module):
    """Residual dilated causal convolution, left-padded inside the window."""

    def __init__(self, channels: int, kernel: int, dilation: int, dropout: float):
        super().__init__()
        self.pad = (kernel - 1) * dilation                 # Left padding keeps the output causal.
        self.conv = nn.Conv1d(channels, channels, kernel, dilation=dilation)
        self.norm = nn.BatchNorm1d(channels)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        y = self.conv(nn.functional.pad(x, (self.pad, 0)))

        return x + self.dropout(torch.relu(self.norm(y)))


class TcnHead(nn.Module):
    """Optional alternative to the GRU: stacked dilated causal convolutions."""

    def __init__(self, channels: int, cfg: ModelConfig):
        super().__init__()
        self.inp = nn.Conv1d(channels, cfg.tcn_channels, 1)
        self.blocks = nn.Sequential(*[
            CausalBlock(cfg.tcn_channels, cfg.tcn_kernel, dilation, cfg.dropout)
            for dilation in cfg.tcn_dilations
        ])
        self.out = nn.Linear(cfg.tcn_channels, 1)

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        """(B, C', T) -> (B,) logits, read from the last time step."""
        hidden = self.blocks(self.inp(features))

        return self.out(hidden[:, :, -1]).squeeze(-1)


# --------------------------------------------------------------------------------------
# Full model
# --------------------------------------------------------------------------------------

class FallDetector(nn.Module):
    """Front end + temporal head. ``arch`` selects CnnGru (default) or CnnTcn."""

    def __init__(self, in_channels: int, cfg: ModelConfig = ModelConfig()):
        super().__init__()
        self.cfg = cfg
        self.in_channels = in_channels

        self.front = FrontEnd(in_channels, cfg)
        head = GruHead if cfg.arch == "cnn_gru" else TcnHead
        self.head = head(self.front.out_channels, cfg)

        self._front_frozen = False

    # The two halves are exposed separately so streaming can call them independently.
    def features(self, x: torch.Tensor) -> torch.Tensor:
        return self.front(x)

    def temporal(self, features: torch.Tensor) -> torch.Tensor:
        return self.head(features)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.head(self.front(x))

    def set_normalization(self, mean: np.ndarray, std: np.ndarray) -> None:
        """Store per-channel statistics of the training data (floor on std avoids /0)."""
        self.front.mean.copy_(torch.as_tensor(mean, dtype=torch.float32))
        self.front.std.copy_(torch.as_tensor(np.maximum(std, 1e-6), dtype=torch.float32))

    def freeze_front(self) -> None:
        """Fine-tuning: keep convolutions and their BatchNorm statistics fixed."""
        self._front_frozen = True

        for parameter in self.front.parameters():
            parameter.requires_grad_(False)

        self.front.eval()

    def train(self, mode: bool = True) -> "FallDetector":
        super().train(mode)

        # A frozen front end stays in eval mode so BatchNorm statistics never update.
        if self._front_frozen:
            self.front.eval()

        return self


# --------------------------------------------------------------------------------------
# Data on the training device
# --------------------------------------------------------------------------------------

class DeviceData:
    """Every capture's signal concatenated into one float16 tensor on the training device.

    Windows are gathered by index arithmetic, so batches need no DataLoader workers and
    no per-epoch host-to-device copies.
    """

    def __init__(self, dataset: Dataset, device: torch.device):
        sizes = [capture.signal.shape[0] for capture in dataset.captures]

        # Where each capture starts inside the concatenated tensor.
        self.offsets = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int64)
        self.seg_bounds = [capture.seg_bounds for capture in dataset.captures]

        signal = np.concatenate([capture.signal for capture in dataset.captures])
        self.tensor = torch.from_numpy(signal).to(device)    # (total samples, C) float16.
        self.device = device

    def gather(self, windows: WindowIndex, rows: np.ndarray) -> torch.Tensor:
        """Model inputs (B, C, input_length) as float32."""
        start = self.offsets[windows.capture[rows]] + windows.start[rows]
        start = torch.from_numpy(start).to(self.device)

        # (B, L) matrix of sample indices -> one advanced-indexing gather on the device.
        index = start[:, None] + torch.arange(windows.input_length, device=self.device)[None, :]

        return self.tensor[index].permute(0, 2, 1).float()

    def segment(self, capture: int, start: int, end: int) -> torch.Tensor:
        """Samples ``[start, end)`` of one capture, shaped (samples, C)."""
        offset = int(self.offsets[capture])

        return self.tensor[offset + start:offset + end]


# --------------------------------------------------------------------------------------
# Inference
# --------------------------------------------------------------------------------------

@torch.no_grad()
def stream_logits(model: FallDetector, segment: torch.Tensor, starts: np.ndarray, steps: int,
                  chunk: int = 2048) -> torch.Tensor:
    """Logits for windows starting at ``starts`` (relative to the segment, stride aligned).

    Convolutions run once over ``segment`` (samples, channels); the head runs per window
    on a slice of those cached features.
    """
    stride = model.cfg.total_stride
    if np.any(np.asarray(starts) % stride):
        raise ValueError("window starts must be multiples of the model stride")

    # 1. Front end once over the whole segment: (1, C, samples) -> (C', steps in segment).
    features = model.features(segment.float().T.unsqueeze(0))[0]

    # 2. Window k starting at sample s uses feature steps [s / stride, s / stride + steps).
    first = torch.as_tensor(np.asarray(starts) // stride, device=features.device)
    if first.numel() and int(first.max()) + steps > features.shape[1]:
        raise ValueError("a window extends beyond the segment")

    # 3. Temporal head per window, in chunks to bound memory.
    offsets = torch.arange(steps, device=features.device)
    out = []
    for i in range(0, first.numel(), chunk):
        index = first[i:i + chunk, None] + offsets[None, :]         # (n, steps)
        batch = features[:, index].permute(1, 0, 2)                  # (n, C', steps)
        out.append(model.temporal(batch).float())

    if not out:
        return torch.zeros(0, device=features.device)

    return torch.cat(out)


@torch.no_grad()
def predict_network(model: FallDetector, data: DeviceData, windows: WindowIndex, mask: np.ndarray) -> np.ndarray:
    """Fall probabilities for ``windows[mask]`` using cached-feature streaming per segment."""
    model.eval()

    selected = np.flatnonzero(mask)
    probs = np.zeros(selected.size, dtype=np.float32)
    steps = windows.core // windows.stride

    # Streaming works per contiguous segment, so group the windows by capture and segment.
    for c in np.unique(windows.capture[selected]):
        rows_c = selected[windows.capture[selected] == c]

        for s in np.unique(windows.segment[rows_c]):
            rows = rows_c[windows.segment[rows_c] == s]
            a, b = (int(v) for v in data.seg_bounds[c][s])

            logits = stream_logits(model, data.segment(int(c), a, b), windows.start[rows] - a, steps)
            probs[np.searchsorted(selected, rows)] = torch.sigmoid(logits).cpu().numpy()

    return probs


# --------------------------------------------------------------------------------------
# Cost measurements (reported in every run)
# --------------------------------------------------------------------------------------

def count_cost(model: FallDetector, input_length: int) -> dict:
    """Parameter count and multiply-accumulates (MACs) for one window, via forward hooks."""
    macs = [0]

    def conv_hook(module, inputs, output):
        # Each output value costs (input channels per group) x (kernel size) MACs.
        per_output = (module.in_channels // module.groups) * module.kernel_size[0]
        macs[0] += output.shape[1] * output.shape[2] * per_output

    def linear_hook(module, inputs, output):
        macs[0] += module.in_features * module.out_features

    def gru_hook(module, inputs, output):
        # Three gates, each an input and a recurrent matrix-vector product per step.
        steps = inputs[0].shape[1]
        macs[0] += steps * 3 * (module.input_size * module.hidden_size + module.hidden_size ** 2)

    # Measure on a CPU copy so the caller's model and device are untouched.
    probe = copy.deepcopy(model).cpu().eval()
    hooks = []
    for module in probe.modules():
        if isinstance(module, nn.Conv1d):
            hooks.append(module.register_forward_hook(conv_hook))
        elif isinstance(module, nn.Linear):
            hooks.append(module.register_forward_hook(linear_hook))
        elif isinstance(module, nn.GRU):
            hooks.append(module.register_forward_hook(gru_hook))

    with torch.no_grad():
        probe(torch.zeros(1, model.in_channels, input_length))

    for hook in hooks:
        hook.remove()

    return {
        "parameters": int(sum(p.numel() for p in model.parameters())),
        "macs_per_window": int(macs[0]),
    }


def hop_latency_ms(model: FallDetector, margin: int, hop: int, steps: int, repeats: int = 100) -> float:
    """Median single-stream CPU latency of one hop: front end on new samples + head over the window."""
    probe = copy.deepcopy(model).cpu().eval()
    new_samples = torch.randn(1, model.in_channels, margin + hop)
    window_features = torch.randn(1, probe.front.out_channels, steps)

    warmup = 10
    timings = []
    with torch.no_grad():
        for i in range(repeats + warmup):
            begin = time.perf_counter()
            probe.features(new_samples)
            probe.temporal(window_features)

            if i >= warmup:
                timings.append((time.perf_counter() - begin) * 1000)

    return float(np.median(timings))
