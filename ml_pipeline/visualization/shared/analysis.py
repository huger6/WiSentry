"""Pure signal analysis functions used by CSI plots."""
from __future__ import annotations
import numpy as np
from scipy import signal

def estimate_fs(timestamps: list[str], fallback: float) -> float:
    from ml_pipeline.preprocessing.sampling import estimate_sampling
    try: return estimate_sampling(timestamps).frequency_hz
    except (ValueError, OverflowError): return fallback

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
