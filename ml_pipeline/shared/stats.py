"""Shared robust statistics used by collection analysis and visualizations."""
from __future__ import annotations

import numpy as np


def _median_and_scale(x: np.ndarray, axis: int = 0) -> tuple[np.ndarray, np.ndarray]:
    values = np.asarray(x, dtype=float)
    median = np.median(values, axis=axis, keepdims=True)
    mad = np.median(np.abs(values - median), axis=axis, keepdims=True)
    return median, 1.4826 * mad


def _apply_robust_scale(values: np.ndarray, median: np.ndarray, scale: np.ndarray) -> np.ndarray:
    centered = values - median
    result = centered.copy()
    np.divide(centered, scale, out=result, where=scale > 0)
    return result


def robust_zscore(x: np.ndarray, axis: int = 0) -> np.ndarray:
    values = np.asarray(x, dtype=float)
    median, scale = _median_and_scale(values, axis=axis)
    return _apply_robust_scale(values, median, scale)


def detect_outlier_packets(amp: np.ndarray, z_thresh: float = 5.0, min_frac: float = 0.1) -> np.ndarray:
    values = np.asarray(amp, dtype=float)
    if values.ndim != 2:
        raise ValueError("amp must be a 2D (samples, subcarriers) matrix")
    if z_thresh <= 0:
        raise ValueError("z_thresh must be positive")
    if not 0 <= min_frac <= 1:
        raise ValueError("min_frac must be between 0 and 1")
    if values.shape[1] == 0:
        return np.asarray([], dtype=int)
    z = robust_zscore(values, axis=0)
    valid = np.std(values, axis=0) > 0
    if not np.any(valid):
        return np.asarray([], dtype=int)
    outlier_fraction = np.mean(np.abs(z[:, valid]) >= z_thresh, axis=1)
    return np.flatnonzero(outlier_fraction >= min_frac)


def interval_stats(peak_indices: np.ndarray, timestamps_us: np.ndarray) -> dict[str, dict[str, float | int | None]]:
    peaks = np.asarray(peak_indices, dtype=int)
    times = np.asarray(timestamps_us, dtype=np.int64)
    if peaks.ndim != 1 or times.ndim != 1:
        raise ValueError("peak_indices and timestamps_us must be one-dimensional")
    if np.any(peaks < 0) or np.any(peaks >= times.size):
        raise ValueError("peak index is outside timestamps_us")
    if peaks.size > 1 and np.any(np.diff(peaks) <= 0):
        raise ValueError("peak_indices must be strictly increasing")
    sample_intervals = np.diff(peaks).astype(float)
    time_intervals = np.diff(times[peaks]).astype(float)

    def summarize(intervals: np.ndarray) -> dict[str, float | int | None]:
        if not intervals.size:
            return {"n_intervals": 0, "median": None, "mad": None, "p5": None,
                    "p25": None, "p75": None, "p95": None, "near_2x_median": 0}
        median = float(np.median(intervals))
        p = np.percentile(intervals, (5, 25, 75, 95))
        return {"n_intervals": int(intervals.size), "median": median,
                "mad": float(np.median(np.abs(intervals - median))), "p5": float(p[0]),
                "p25": float(p[1]), "p75": float(p[2]), "p95": float(p[3]),
                "near_2x_median": int(np.count_nonzero(np.abs(intervals - 2 * median) <= .2 * median))}
    return {"samples": summarize(sample_intervals), "microseconds": summarize(time_intervals)}
