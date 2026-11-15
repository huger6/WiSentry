"""Shared device-clock to plot-time conversion helpers."""
from __future__ import annotations

import numpy as np

from ml_pipeline.preprocessing.sampling import timestamp_us


def time_axis_s(timestamps_us) -> np.ndarray:
    """Return seconds relative to the first timestamp, preserving actual gaps."""
    values = np.asarray([timestamp_us(value) for value in timestamps_us], dtype=np.int64)
    if values.size == 0:
        return np.asarray([], dtype=float)
    return (values - values[0]) / 1_000_000


def marker_time_s(marker_ts_us, t0) -> float:
    """Map a device-clock marker into seconds relative to capture start."""
    return (timestamp_us(marker_ts_us) - timestamp_us(t0)) / 1_000_000


def time_extent_s(timestamps_us) -> tuple[float, float]:
    """Return image extent edges around the shared sample-time axis."""
    times = time_axis_s(timestamps_us)
    if times.size == 0:
        return (0.0, 0.0)
    step = float(np.median(np.diff(times))) if times.size > 1 else 0.0
    half = max(0.0, step) / 2
    return float(times[0] - half), float(times[-1] + half)
