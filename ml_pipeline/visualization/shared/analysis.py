"""Pure signal analysis functions used by CSI plots."""
from __future__ import annotations
import numpy as np
from scipy import signal

def median_psd(matrix: np.ndarray, fs: float, nperseg: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return frequency, median PSD, and its 25th/75th percentile across columns."""
    nperseg = max(2, min(int(nperseg), matrix.shape[0]))
    f, p = signal.welch(matrix, fs=fs, nperseg=nperseg, axis=0)
    return f, np.median(p, axis=1), np.percentile(p, 25, axis=1), np.percentile(p, 75, axis=1)

def rolling_variance(matrix: np.ndarray, window: int) -> np.ndarray:
    """Compute trailing sample variance, averaged over channels."""
    x = np.asarray(matrix, dtype=float)
    window = max(1, int(window))
    result = np.zeros(x.shape[0])
    for end in range(x.shape[0]):
        chunk = x[max(0, end - window + 1):end + 1]
        result[end] = float(np.mean(np.var(chunk, axis=0)))
    return result


def _median_and_scale(x: np.ndarray, axis: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Return median and 1.4826-scaled MAD while preserving reduced axes."""
    values = np.asarray(x, dtype=float)
    median = np.median(values, axis=axis, keepdims=True)
    mad = np.median(np.abs(values - median), axis=axis, keepdims=True)
    return median, 1.4826 * mad


def _apply_robust_scale(
    values: np.ndarray,
    median: np.ndarray,
    scale: np.ndarray,
) -> np.ndarray:
    """Center and scale values, leaving zero-scale axes unscaled."""
    centered = values - median
    result = centered.copy()
    np.divide(centered, scale, out=result, where=scale > 0)
    return result


def robust_zscore(x: np.ndarray, axis: int = 0) -> np.ndarray:
    """Center by the median and scale by 1.4826 MAD.

    Columns with zero MAD are left centered but unscaled.
    """
    values = np.asarray(x, dtype=float)
    median, scale = _median_and_scale(values, axis=axis)
    return _apply_robust_scale(values, median, scale)


def spike_times(
    t: np.ndarray,
    x: np.ndarray,
    k: float = 8.0,
    min_gap_s: float = 0.3,
) -> tuple[np.ndarray, np.ndarray]:
    """Return times of narrow negative outliers and the intervals between them."""
    times = np.asarray(t, dtype=float)
    values = np.asarray(x, dtype=float)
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
    step_sizes = np.diff(times)
    positive_steps = step_sizes[step_sizes > 0]
    if positive_steps.size == 0:
        raise ValueError("t must contain at least one increasing interval")
    distance = max(1, int(np.ceil(min_gap_s / float(np.median(positive_steps)))))
    peaks, _ = signal.find_peaks(
        -(values - float(np.asarray(median).item())),
        height=k * robust_scale,
        distance=distance,
    )
    found = times[peaks]
    return found, np.diff(found)


def spike_coverage(amp: np.ndarray, k: float = 8.0) -> np.ndarray:
    """Return each sample's fraction of valid SCs with a negative outlier."""
    values = np.asarray(amp, dtype=float)
    if values.ndim != 2:
        raise ValueError("amp must be a 2D (samples, subcarriers) matrix")
    median, scale = _median_and_scale(values, axis=0)
    valid = np.asarray(scale).reshape(-1) > 0
    if not np.any(valid):
        return np.zeros(values.shape[0], dtype=float)
    z = _apply_robust_scale(values, median, scale)[:, valid]
    return np.mean(z < -k, axis=1)


def detect_outlier_packets(
    amp: np.ndarray,
    z_thresh: float = 5.0,
    min_frac: float = 0.1,
) -> np.ndarray:
    """Return packet row indices with robust outliers on enough subcarriers.

    This packet-level detector is only reliable in a static room: movement and
    changing multipath can make many ordinary packets look like outliers.
    """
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


def interval_stats(
    peak_indices: np.ndarray,
    timestamps_us: np.ndarray,
) -> dict[str, dict[str, float | int | None]]:
    """Summarize consecutive peak intervals in samples and microseconds.

    Each summary includes median, raw MAD, p5/p25/p75/p95, and the number of
    intervals within 10% of twice that unit's median.
    """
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
        if intervals.size == 0:
            return {
                "n_intervals": 0,
                "median": None,
                "mad": None,
                "p5": None,
                "p25": None,
                "p75": None,
                "p95": None,
                "near_2x_median": 0,
            }
        median_value = float(np.median(intervals))
        percentiles = np.percentile(intervals, (5, 25, 75, 95))
        target = 2 * median_value
        near_double = np.abs(intervals - target) <= 0.1 * target
        return {
            "n_intervals": int(intervals.size),
            "median": median_value,
            "mad": float(np.median(np.abs(intervals - median_value))),
            "p5": float(percentiles[0]),
            "p25": float(percentiles[1]),
            "p75": float(percentiles[2]),
            "p95": float(percentiles[3]),
            "near_2x_median": int(np.count_nonzero(near_double)),
        }

    return {
        "samples": summarize(sample_intervals),
        "microseconds": summarize(time_intervals),
    }
