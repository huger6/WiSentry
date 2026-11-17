"""Vectorized signal helpers shared by visualization and training."""
from __future__ import annotations

import numpy as np


def trailing_variance(matrix: np.ndarray, window: int) -> np.ndarray:
    """Return the subcarrier-mean variance over a trailing window for every sample.

    Equivalent to ``mean(var(x[max(0, i - window + 1):i + 1], axis=0))`` per sample
    (population variance), computed in O(samples * subcarriers) with cumulative sums.
    """
    x = np.asarray(matrix, dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    if x.ndim != 2:
        raise ValueError("matrix must be one- or two-dimensional")
    if x.shape[0] == 0:
        return np.zeros(0)
    window = max(1, int(window))
    # Variance is shift invariant; centering limits cancellation in the sums.
    x = x - x.mean(axis=0, keepdims=True)
    zero = np.zeros((1, x.shape[1]))
    first = np.concatenate([zero, np.cumsum(x, axis=0)])
    second = np.concatenate([zero, np.cumsum(x * x, axis=0)])
    end = np.arange(1, x.shape[0] + 1)
    start = np.maximum(0, end - window)
    count = (end - start)[:, None].astype(np.float64)
    mean = (first[end] - first[start]) / count
    variance = (second[end] - second[start]) / count - mean * mean
    return np.maximum(variance, 0.0).mean(axis=1)
