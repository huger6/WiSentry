"""Stateless filters operating on (samples, subcarriers) matrices."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal

from .config import BandConfig


def hampel(x, window=7, n_sigmas=3.0, min_scale=1.0, return_mask=False):
    """Replace outliers with the local median using a centered window."""
    if window < 3 or window % 2 == 0:
        raise ValueError("window must be odd and >= 3")
    half = window // 2
    xp = np.pad(x, ((half, half), (0, 0)), mode="edge")
    # The centered window and edge padding define how boundary outliers are handled.
    win = np.lib.stride_tricks.sliding_window_view(xp, window, axis=0)
    med = np.median(win, axis=-1)
    mad = 1.4826 * np.median(np.abs(win - med[..., None]), axis=-1)
    mask = np.abs(x - med) > n_sigmas * np.maximum(mad, min_scale)
    out = np.where(mask, med, x)
    return (out, mask) if return_mask else out


def design_bandpass(band: BandConfig, fs: float) -> np.ndarray:
    if not 0 < band.low_hz < band.high_hz < fs / 2:
        raise ValueError(f"Invalid band {band} for fs={fs} Hz")
    return signal.butter(band.order, [band.low_hz, band.high_hz], btype="bandpass", fs=fs, output="sos")


def apply_sos(sos: np.ndarray, x: np.ndarray, causal: bool = True) -> np.ndarray:
    """Apply causal MCU-compatible filtering or zero-phase offline filtering."""
    if not causal:
        return signal.sosfiltfilt(sos, x, axis=0)
    # Initialize from the first sample to reduce the filter startup transient.
    zi = signal.sosfilt_zi(sos)[:, :, None] * x[0][None, None, :]
    y, _ = signal.sosfilt(sos, x, axis=0, zi=zi)
    return y


@dataclass
class PCAProjector:
    """PCA across subcarriers; fitted components can be exported to firmware."""
    n_components: int = 3
    skip: int = 0
    mean_: np.ndarray | None = None
    components_: np.ndarray | None = None  # Shape: (components, subcarriers).

    def fit(self, x: np.ndarray) -> "PCAProjector":
        # Fit only on training data to prevent information leakage.
        self.mean_ = x.mean(axis=0)
        _, _, vt = np.linalg.svd(x - self.mean_, full_matrices=False)
        self.components_ = vt[self.skip:self.skip + self.n_components]
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        if self.components_ is None or self.mean_ is None:
            raise RuntimeError("Call fit() first using training data only.")
        return (x - self.mean_) @ self.components_.T

    def to_npz(self, path: str) -> None:
        np.savez(path, mean=self.mean_, components=self.components_)
