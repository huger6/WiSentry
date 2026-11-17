import numpy as np
import pytest

from ml_pipeline.shared.signal import trailing_variance
from ml_pipeline.training.dataset import build_windows
from ml_pipeline.training.features import (dataset_features, feature_bands, feature_names, fit_gate, fit_pca,
                                           window_features, window_peak_energy)
from ml_pipeline.visualization.shared.analysis import rolling_variance


def _reference(matrix, window):
    x = np.asarray(matrix, dtype=float)
    x = x[:, None] if x.ndim == 1 else x
    return np.asarray([np.mean(np.var(x[max(0, i - window + 1):i + 1], axis=0)) for i in range(x.shape[0])])


@pytest.mark.parametrize("shape,window", [((300, 5), 25), ((40,), 7), ((10, 3), 50), ((5, 2), 1)])
def test_trailing_variance_matches_the_previous_loop(shape, window):
    x = 30 + np.random.default_rng(1).normal(size=shape)   # Large offset checks numerical stability.
    assert np.allclose(trailing_variance(x, window), _reference(x, window), rtol=1e-9, atol=1e-10)
    assert np.allclose(rolling_variance(x, window), _reference(x, window), rtol=1e-9, atol=1e-10)


def test_window_features_shape_and_finite():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(6, 400, 8)).astype(np.float32)
    pcs = rng.normal(size=(6, 400, 3)).astype(np.float32)
    bands = feature_bands(45.0)
    out = window_features(x, pcs, 100.0, bands)
    assert out.shape == (6, len(feature_names(bands, 3)))
    assert np.isfinite(out).all()


def test_burst_then_stillness_shows_in_energy_ratio():
    x = np.random.default_rng(0).normal(0, 0.1, size=(2, 400, 4)).astype(np.float32)
    x[0, :100] += 3 * np.sin(np.linspace(0, 40, 100))[:, None]   # Burst at the start of window 0.
    out = window_features(x, x[:, :, :3], 100.0, feature_bands(20.0))
    ratio = feature_names(feature_bands(20.0), 3).index("energy_half_log_ratio")
    assert out[0, ratio] > 2 and abs(out[1, ratio]) < 1


def test_dataset_features_and_gate_on_synthetic_dataset(small_dataset):
    windows = build_windows(small_dataset)
    mask = np.zeros(len(windows), dtype=bool)
    mask[::7] = True
    mask |= windows.label == 1
    projector = fit_pca(small_dataset, np.arange(len(small_dataset.captures)))
    features = dataset_features(small_dataset, windows, mask, projector)
    assert features.shape[0] == mask.sum() and np.isfinite(features).all()
    peak = window_peak_energy(small_dataset, windows, 0.5)
    assert peak[windows.label == 1].min() > np.median(peak[windows.label == 0])
    gate = fit_gate(peak, windows.label, recall=0.99, margin=0.5)
    assert gate is not None and np.mean(peak[windows.label == 1] >= gate) >= 0.99
    assert fit_gate(peak, np.zeros_like(windows.label), 0.99, 0.5) is None
