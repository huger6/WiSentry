"""Shared fixtures: synthetic in-memory datasets for the training stack."""
from pathlib import Path

import numpy as np
import pytest

from ml_pipeline.training.config import DatasetConfig
from ml_pipeline.training.dataset import CaptureData, Dataset, Event


def _burst(length: int, fs: float, frequency: float) -> np.ndarray:
    t = np.arange(length) / fs
    return np.sin(2 * np.pi * frequency * t) * np.hanning(length)


def synthetic_dataset(specs: list[dict], fs: float = 100.0, channels: int = 8, seed: int = 0) -> Dataset:
    """Captures with Gaussian noise; events add a 0.6 s burst (fall: 6 Hz, other: 2 Hz).

    spec keys: label, kind ('event'/'state'), seconds, events [(time_s, label, is_fall)],
    room, person, gap_at (seconds; splits the capture into two segments).
    """
    rng = np.random.default_rng(seed)
    captures = []
    for index, spec in enumerate(specs):
        n = int(spec["seconds"] * fs)
        signal = rng.normal(0, 0.3, size=(n, channels))
        events = []
        t0 = 1e9 * (index + 1)
        gap = int(spec["gap_at"] * fs) if spec.get("gap_at") else None
        bounds = [(0, gap), (gap, n)] if gap else [(0, n)]
        seg_t0 = [t0, t0 + (gap / fs + 5.0) * 1e6] if gap else [t0]
        for time_s, label, is_fall in spec.get("events", []):
            centre = int(time_s * fs)
            width = int(0.6 * fs)
            start = max(0, centre - width // 2)
            burst = _burst(min(width, n - start), fs, 6.0 if is_fall else 2.0)
            signal[start:start + burst.size] += 4.0 * burst[:, None]
            segment = 1 if gap and centre >= gap else 0
            time_us = seg_t0[segment] + (centre - bounds[segment][0]) * 1e6 / fs
            events.append(Event(centre, time_us, int(time_us + 1.5e6), 1.5, label, is_fall))
        captures.append(CaptureData(
            stem=f"test{index + 1}_synthetic", label=spec["label"], kind=spec["kind"],
            path=f"{spec['label']}/test{index + 1}_synthetic.csv", signal=signal.astype(np.float16),
            seg_bounds=np.asarray(bounds, dtype=np.int64), seg_t0_us=np.asarray(seg_t0, dtype=np.float64),
            fs=fs, events=events, room=spec.get("room"), person=spec.get("person"), generation=index + 1,
            sha1=f"{index:040x}"))
    return Dataset(DatasetConfig(), "synthetic", list(range(channels)), channels, captures, [], [], Path("."))


@pytest.fixture
def make_dataset():
    return synthetic_dataset


@pytest.fixture
def small_dataset():
    """Two rooms, falls, a confounder and continuous states; enough for every split."""
    specs = []
    for i in range(6):
        room = "kitchen" if i % 2 else "bedroom"
        specs.append({"label": "fall_forward", "kind": "event", "seconds": 20, "room": room,
                      "person": f"p{i % 3}", "events": [(10.0, "fall_forward", True)]})
    for i in range(2):
        specs.append({"label": "sit_abrupt", "kind": "event", "seconds": 20, "room": "kitchen",
                      "person": "p0", "events": [(10.0, "sit_abrupt", False)]})
    specs.append({"label": "empty_room", "kind": "state", "seconds": 60, "room": "bedroom", "person": "p1",
                  "gap_at": 30.0})
    specs.append({"label": "walking", "kind": "state", "seconds": 60, "room": "kitchen", "person": "p2"})
    return synthetic_dataset(specs)
