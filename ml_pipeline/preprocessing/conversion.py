"""Convert raw ESP32 CSI values into physical signal representations."""
from __future__ import annotations

import numpy as np


def iq_to_complex(raw: np.ndarray, imag_first: bool = True) -> np.ndarray:
    """Convert interleaved (samples, 2 * subcarriers) IQ values to complex CSI.

    ESP-IDF's CSI format stores each pair as (imaginary, real); verify this
    ordering against the firmware when its output format changes.
    """
    raw = np.asarray(raw, dtype=np.float64)
    if raw.ndim != 2 or raw.shape[1] % 2:
        raise ValueError("Expected a 2D matrix with an even number of IQ columns")
    first, second = raw[:, 0::2], raw[:, 1::2]
    imag, real = (first, second) if imag_first else (second, first)
    return real + 1j * imag


def null_subcarrier_mask(csi: np.ndarray) -> np.ndarray:
    """Return True for subcarriers containing at least one non-zero sample."""
    return np.any(csi != 0, axis=0)


def sanitize_phase(csi: np.ndarray, subcarrier_idx: np.ndarray) -> np.ndarray:
    """Remove per-sample linear phase ramp caused by CFO, SFO, or STO."""
    k = np.asarray(subcarrier_idx, dtype=float)
    if csi.ndim != 2 or csi.shape[1] != k.size or k.size < 2:
        raise ValueError("CSI columns and subcarrier indices must match (at least two)")
    phase = np.unwrap(np.angle(csi), axis=1)
    slope = (phase[:, -1] - phase[:, 0]) / (k[-1] - k[0])
    intercept = phase.mean(axis=1) - slope * k.mean()
    return phase - (slope[:, None] * k[None, :] + intercept[:, None])
