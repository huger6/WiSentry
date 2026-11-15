"""Signal operations used only by visualization; robust packet stats are shared."""
from __future__ import annotations

import numpy as np
from scipy import signal

from ml_pipeline.shared.stats import (
    _apply_robust_scale, _median_and_scale, detect_outlier_packets, interval_stats,
    robust_zscore,
)


def median_psd(matrix: np.ndarray, fs: float, nperseg: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    nperseg = max(2, min(int(nperseg), matrix.shape[0]))
    f, p = signal.welch(matrix, fs=fs, nperseg=nperseg, axis=0)
    return f, np.median(p, axis=1), np.percentile(p, 25, axis=1), np.percentile(p, 75, axis=1)


def rolling_variance(matrix: np.ndarray, window: int) -> np.ndarray:
    x = np.asarray(matrix, dtype=float)
    window = max(1, int(window))
    result = np.zeros(x.shape[0])
    for end in range(x.shape[0]):
        result[end] = float(np.mean(np.var(x[max(0, end-window+1):end+1], axis=0)))
    return result


def spike_times(t: np.ndarray, x: np.ndarray, k: float = 8.0, min_gap_s: float = 0.3) -> tuple[np.ndarray, np.ndarray]:
    times, values = np.asarray(t, dtype=float), np.asarray(x, dtype=float)
    if times.ndim != 1 or values.ndim != 1 or times.size != values.size:
        raise ValueError("t and x must be one-dimensional arrays of equal length")
    if min_gap_s < 0:
        raise ValueError("min_gap_s must be nonnegative")
    if values.size < 3:
        return np.asarray([], dtype=float), np.asarray([], dtype=float)
    median, scale = _median_and_scale(values, axis=0)
    robust_scale = float(np.asarray(scale).item())
    if robust_scale == 0:
        return np.asarray([], dtype=float), np.asarray([], dtype=float)
    positive_steps = np.diff(times); positive_steps = positive_steps[positive_steps > 0]
    if positive_steps.size == 0:
        raise ValueError("t must contain at least one increasing interval")
    distance = max(1, int(np.ceil(min_gap_s / float(np.median(positive_steps)))))
    peaks, _ = signal.find_peaks(-(values-float(np.asarray(median).item())), height=k*robust_scale, distance=distance)
    found = times[peaks]
    return found, np.diff(found)


def spike_coverage(amp: np.ndarray, k: float = 8.0) -> np.ndarray:
    values = np.asarray(amp, dtype=float)
    if values.ndim != 2:
        raise ValueError("amp must be a 2D (samples, subcarriers) matrix")
    median, scale = _median_and_scale(values, axis=0)
    valid = np.asarray(scale).reshape(-1) > 0
    if not np.any(valid):
        return np.zeros(values.shape[0], dtype=float)
    return np.mean(_apply_robust_scale(values, median, scale)[:, valid] < -k, axis=1)
