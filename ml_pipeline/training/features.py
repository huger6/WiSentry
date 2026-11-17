"""Hand-crafted window features for the baseline, and the motion-energy gate.

The baseline model is gradient-boosted trees on a fixed set of per-window features.
The motion gate uses the same energy statistic to decide when the classifier needs
to run at all (host prototype of wake-on-motion).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal as sp_signal
from scipy import stats

from ml_pipeline.preprocessing.config import MOVEMENT
from ml_pipeline.preprocessing.filters import PCAProjector
from ml_pipeline.shared.signal import trailing_variance

from .dataset import CaptureData, Dataset, WindowIndex

BLOCKS = 8          # Sub-blocks per window for the motion-energy profile (0.5 s each at 4 s).
EPS = 1e-12         # Avoids log(0) and division by zero.


# --------------------------------------------------------------------------------------
# Feature definitions
# --------------------------------------------------------------------------------------

def feature_bands(high_hz: float) -> list[tuple[float, float]]:
    """Frequency bands (Hz) for PCA band powers; the wideband preset adds 20-45 Hz."""
    bands = [(0.5, 2.0), (2.0, 5.0), (5.0, 10.0), (10.0, 20.0)]
    if high_hz > 20.0:
        bands.append((20.0, 45.0))

    return bands


def feature_names(bands: list[tuple[float, float]], components: int) -> list[str]:
    """Column names, in the same order as ``window_features`` produces them."""
    names = [
        # Spread across subcarriers.
        "std_mean", "std_max", "std_p90", "mad_mean",
        # Motion-energy profile over the window's sub-blocks.
        "block_energy_mean", "block_energy_max", "block_energy_std",
        "energy_half_log_ratio", "energy_peak_pos",
    ]

    for pc in range(components):
        names += [f"pc{pc + 1}_band_{lo:g}_{hi:g}" for lo, hi in bands]

    return names + ["pc1_spectral_entropy", "pc1_kurtosis", "pc1_skew"]


def window_features(x: np.ndarray, pcs: np.ndarray, fs: float, bands: list[tuple[float, float]]) -> np.ndarray:
    """Features for windows ``x`` (n, samples, subcarriers) and their PCA series ``pcs`` (n, samples, k).

    All features are computed for a whole batch of windows at once (no Python loop
    over windows).
    """
    n, length, _ = x.shape

    # Spread: how much each subcarrier varies within the window.
    std = x.std(axis=1)
    median = np.median(x, axis=1, keepdims=True)
    mad = np.median(np.abs(x - median), axis=1).mean(axis=1)

    # Energy profile: variance in each of BLOCKS sub-blocks, averaged over subcarriers.
    block = length // BLOCKS
    energy = x[:, :block * BLOCKS].reshape(n, BLOCKS, block, -1).var(axis=2).mean(axis=2)

    # A fall is a burst followed by stillness: compare the two halves of the window.
    half = BLOCKS // 2
    first_half = energy[:, :half].mean(axis=1)
    second_half = energy[:, half:].mean(axis=1)
    ratio = np.log((first_half + EPS) / (second_half + EPS))

    columns = [
        std.mean(axis=1),
        std.max(axis=1),
        np.percentile(std, 90, axis=1),
        mad,
        energy.mean(axis=1),
        energy.max(axis=1),
        energy.std(axis=1),
        ratio,
        np.argmax(energy, axis=1) / (BLOCKS - 1),     # Where the burst is (0 = start, 1 = end).
    ]

    # Spectrum of each PCA component: log power per band.
    freqs, power = sp_signal.welch(pcs, fs=fs, nperseg=min(128, length), axis=1)  # (n, freqs, k)
    for pc in range(pcs.shape[2]):
        for lo, hi in bands:
            in_band = (freqs >= lo) & (freqs < hi)
            columns.append(np.log10(power[:, in_band, pc].sum(axis=1) + EPS))

    # Spectral entropy of PC1: low for a clean periodic motion, high for broadband noise.
    spectrum = power[:, :, 0] / (power[:, :, 0].sum(axis=1, keepdims=True) + EPS)
    entropy = -(spectrum * np.log(spectrum + EPS)).sum(axis=1) / np.log(spectrum.shape[1])
    columns.append(entropy)

    # Shape of the PC1 distribution (impulsive events give heavy tails).
    columns.append(np.nan_to_num(stats.kurtosis(pcs[:, :, 0], axis=1)))
    columns.append(np.nan_to_num(stats.skew(pcs[:, :, 0], axis=1)))

    return np.column_stack(columns).astype(np.float32)


# --------------------------------------------------------------------------------------
# Feature extraction over the dataset
# --------------------------------------------------------------------------------------

def fit_pca(dataset: Dataset, capture_ids: np.ndarray, max_rows: int = 200_000) -> PCAProjector:
    """Fit the preprocessing PCA projector on training captures only (subsampled rows)."""
    rows = np.concatenate([dataset.captures[c].signal for c in capture_ids]).astype(np.float32)

    # Subsample long datasets: PCA only needs the covariance structure.
    step = max(1, rows.shape[0] // max_rows)

    return PCAProjector(MOVEMENT.pca_components, MOVEMENT.pca_skip).fit(rows[::step])


def capture_features(capture: CaptureData, starts: np.ndarray, windows: WindowIndex,
                     projector: PCAProjector, bands: list[tuple[float, float]], chunk: int = 512) -> np.ndarray:
    """Features of one capture's windows (core samples only), computed in bounded chunks."""
    data = capture.signal.astype(np.float32)
    pcs = projector.transform(data).astype(np.float32)   # Project the whole capture once.
    offsets = np.arange(windows.core)

    out = []
    # Chunks bound memory: each chunk materializes (chunk, core, subcarriers) floats.
    for i in range(0, starts.size, chunk):
        index = (starts[i:i + chunk] + windows.margin)[:, None] + offsets[None, :]
        out.append(window_features(data[index], pcs[index], capture.fs, bands))

    if not out:
        return np.zeros((0, len(feature_names(bands, pcs.shape[1]))), dtype=np.float32)

    return np.concatenate(out)


def dataset_features(dataset: Dataset, windows: WindowIndex, mask: np.ndarray, projector: PCAProjector) -> np.ndarray:
    """Feature matrix for ``windows[mask]``, rows in the same order as the mask."""
    bands = feature_bands(dataset.config.band_config.high_hz)
    width = len(feature_names(bands, projector.n_components))

    selected = np.flatnonzero(mask)
    result = np.zeros((selected.size, width), dtype=np.float32)

    # Group by capture so each capture is converted and projected only once.
    for c in np.unique(windows.capture[selected]):
        rows = selected[windows.capture[selected] == c]
        result[np.searchsorted(selected, rows)] = capture_features(
            dataset.captures[c], windows.start[rows], windows, projector, bands)

    return result


# --------------------------------------------------------------------------------------
# Motion gate
# --------------------------------------------------------------------------------------

def window_peak_energy(dataset: Dataset, windows: WindowIndex, window_s: float) -> np.ndarray:
    """Maximum trailing motion energy inside each window core (the gate statistic)."""
    peak = np.zeros(len(windows))

    for c in np.unique(windows.capture):
        capture = dataset.captures[c]
        rows = np.flatnonzero(windows.capture == c)

        # Energy per sample, computed per segment so it never mixes samples across gaps.
        energy = np.zeros(capture.signal.shape[0])
        for a, b in capture.seg_bounds:
            energy[a:b] = trailing_variance(capture.signal[a:b].astype(np.float32), round(window_s * capture.fs))

        # Max over each window core, via a zero-copy sliding view.
        view = np.lib.stride_tricks.sliding_window_view(energy, windows.core)
        peak[rows] = view[windows.start[rows] + windows.margin].max(axis=1)

    return peak


def fit_gate(peak_energy: np.ndarray, labels: np.ndarray, recall: float, margin: float) -> float | None:
    """Gate threshold keeping ``recall`` of positive training windows open (scaled by ``margin``).

    Also used as the stillness threshold for severity: energy below it means "not moving".
    """
    positive = peak_energy[labels == 1]
    if not positive.size:
        return None

    return float(np.quantile(positive, 1.0 - recall) * margin)


# --------------------------------------------------------------------------------------
# Baseline model
# --------------------------------------------------------------------------------------

@dataclass
class BaselineModel:
    """Gradient-boosted trees on window features (PCA fitted on the training fold only)."""

    classifier: object
    projector: PCAProjector

    @classmethod
    def fit(cls, dataset: Dataset, windows: WindowIndex, train_mask: np.ndarray, seed: int = 0,
            hard_weight: float = 3.0) -> "BaselineModel":
        from sklearn.ensemble import HistGradientBoostingClassifier   # Optional dependency.

        # Ignored windows (partial falls) are not used for training.
        mask = train_mask & (windows.label != -1)

        projector = fit_pca(dataset, np.unique(windows.capture[mask]))
        x = dataset_features(dataset, windows, mask, projector)
        y = (windows.label[mask] == 1).astype(int)

        if y.size == 0 or y.min() == y.max():
            raise ValueError("baseline training windows must contain both fall and non-fall windows")

        classifier = HistGradientBoostingClassifier(
            max_iter=200,
            learning_rate=0.05,
            max_leaf_nodes=15,
            l2_regularization=1.0,
            class_weight="balanced",      # Falls are rare: weight classes equally.
            early_stopping=False,         # Its internal split would mix windows of one capture.
            random_state=seed,
        )

        # Hard negatives (confounder events) count more, as in network training.
        sample_weight = np.where(windows.hard[mask], hard_weight, 1.0)
        classifier.fit(x, y, sample_weight=sample_weight)

        return cls(classifier, projector)

    def predict(self, dataset: Dataset, windows: WindowIndex, mask: np.ndarray) -> np.ndarray:
        x = dataset_features(dataset, windows, mask, self.projector)
        if not len(x):
            return np.zeros(0)

        return self.classifier.predict_proba(x)[:, 1]
