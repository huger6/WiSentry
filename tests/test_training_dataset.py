import numpy as np
import pytest

import ml_pipeline.training.dataset as dataset_module
from ml_pipeline.training.config import DatasetConfig, ModelConfig, WindowConfig
from ml_pipeline.training.dataset import build_dataset, build_windows, resample_uniform, split_segments, trailing_rms_normalize

SUBCARRIERS = 53
FS = 100


def _write_capture(path, timestamps, amplitude_scale, null_subcarriers):
    rng = np.random.default_rng(len(timestamps))
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for ts, scale in zip(timestamps, amplitude_scale):
        iq = np.clip(np.round(rng.normal(20, 2, size=2 * SUBCARRIERS) * scale), -127, 127).astype(int)
        for k in null_subcarriers:
            iq[2 * k:2 * k + 2] = 0
        lines.append("CSI," + str(int(ts)) + ",36," + ",".join(map(str, iq)))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


@pytest.fixture
def raw_tree(tmp_path):
    raw = tmp_path / "raw"
    labels = tmp_path / "labels.md"
    labels.write_text("# Events\n\nfall_forward\nsit_abrupt\n\n# Continuous states\n\nempty_room\n", encoding="utf-8")
    # Fall capture: 30 s with a 5 Hz amplitude modulation burst at 15.0-15.6 s; marker 1.5 s later.
    t = 1_000_000 + np.arange(30 * FS) * 10_000
    scale = np.ones(t.size)
    burst = slice(15 * FS, 15 * FS + 60)
    scale[burst] += 0.8 * np.sin(2 * np.pi * 5 * np.arange(60) / FS)
    _write_capture(raw / "fall_forward" / "test1_fall.csv", t, scale, null_subcarriers=[26])
    (raw / "fall_forward" / "test1_fall.events.csv").write_text(
        "host_time,device_timestamp_us,event,segment\nx,%d,marker,\n" % (1_000_000 + 16_800_000), encoding="utf-8")
    # State capture with a 1 s gap at 12 s (two segments) and an extra null subcarrier 0.
    t2 = 5_000_000 + np.arange(30 * FS) * 10_000
    t2[12 * FS:] += 1_000_000
    _write_capture(raw / "empty_room" / "test2_empty.csv", t2, np.ones(t2.size), null_subcarriers=[0, 26])
    # Unknown label and an event capture without a marker are excluded.
    _write_capture(raw / "mystery" / "test3_x.csv", t, np.ones(t.size), null_subcarriers=[26])
    _write_capture(raw / "sit_abrupt" / "test4_nomarker.csv", t, np.ones(t.size), null_subcarriers=[26])
    return raw, labels, tmp_path / "cache"


def test_build_dataset_global_mask_segments_alignment_and_exclusions(raw_tree):
    raw, labels, cache = raw_tree
    ds = build_dataset(DatasetConfig(), raw, cache, labels, log=lambda _: None)
    assert ds.subcarriers == [k for k in range(SUBCARRIERS) if k not in (0, 26)]
    assert ds.channels == SUBCARRIERS - 2
    reasons = {item["capture"]: item["reason"] for item in ds.excluded}
    assert "not in labels.md" in reasons["test3_x.csv"]
    assert "marker" in reasons["test4_nomarker.csv"]
    by_label = {capture.label: capture for capture in ds.captures}
    empty = by_label["empty_room"]
    assert empty.seg_bounds.shape == (2, 2)                       # Both segments kept, not only the longest.
    assert empty.signal.dtype == np.float16
    assert empty.signal.shape[0] == pytest.approx((12 - 1 + 18 - 1) * FS, abs=3)  # 1 s transient per segment.
    fall = by_label["fall_forward"]
    (event,) = fall.events
    burst_centre_us = 1_000_000 + 15.3e6
    assert abs(event.time_us - burst_centre_us) < 0.4e6
    assert event.offset_s == pytest.approx(1.5, abs=0.4)
    assert (cache / ds.key / "index.json").is_file()


def test_second_build_reuses_parsed_and_processed_cache(raw_tree, monkeypatch):
    raw, labels, cache = raw_tree
    first = build_dataset(DatasetConfig(), raw, cache, labels, log=lambda _: None)

    def fail(*args, **kwargs):
        raise AssertionError("CSV parsed again despite an unchanged file")
    monkeypatch.setattr(dataset_module, "read_csi_capture", fail)
    monkeypatch.setattr(dataset_module, "_process_capture", fail)
    second = build_dataset(DatasetConfig(), raw, cache, labels, log=lambda _: None)
    assert second.key == first.key
    assert [c.signal.shape for c in second.captures] == [c.signal.shape for c in first.captures]


def test_editing_markers_invalidates_the_processed_entry(raw_tree):
    raw, labels, cache = raw_tree
    build_dataset(DatasetConfig(), raw, cache, labels, log=lambda _: None)
    (raw / "sit_abrupt" / "test4_nomarker.events.csv").write_text(
        "host_time,device_timestamp_us,event,segment\nx,%d,marker,\n" % (1_000_000 + 10_000_000), encoding="utf-8")
    rebuilt = build_dataset(DatasetConfig(), raw, cache, labels, log=lambda _: None)
    assert "sit_abrupt" in {capture.label for capture in rebuilt.captures}


def test_band_preset_changes_key_but_reuses_parsed_cache(raw_tree, monkeypatch):
    raw, labels, cache = raw_tree
    first = build_dataset(DatasetConfig(), raw, cache, labels, log=lambda _: None)
    monkeypatch.setattr(dataset_module, "read_csi_capture",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("re-parsed")))
    wide = build_dataset(DatasetConfig(band="wideband"), raw, cache, labels, log=lambda _: None)
    assert wide.key != first.key


def test_windows_stay_inside_segments_and_are_stride_aligned(raw_tree):
    raw, labels, cache = raw_tree
    ds = build_dataset(DatasetConfig(), raw, cache, labels, log=lambda _: None)
    model = ModelConfig()
    windows = build_windows(ds, WindowConfig(), model)
    assert windows.input_length == model.margin + 400 == 411
    assert windows.hop % model.total_stride == 0
    for c, s, start in zip(windows.capture, windows.segment, windows.start):
        a, b = ds.captures[c].seg_bounds[s]
        assert a <= start and start + windows.input_length <= b
        assert (start - a) % model.total_stride == 0
    assert (windows.label == 1).sum() > 0


def test_split_segments_breaks_on_gaps_and_clock_resets():
    t = np.concatenate([np.arange(0, 100) * 10_000, 2_000_000 + np.arange(100) * 10_000, np.arange(50) * 10_000])
    assert split_segments(t, 5.0) == [(0, 100), (100, 200), (200, 250)]


def test_resample_uniform_drops_duplicates_and_interpolates():
    t = np.asarray([0, 10_000, 10_000, 30_000])
    x = np.asarray([[0.0], [1.0], [5.0], [3.0]])
    t0, y = resample_uniform(t, x, 100.0)
    assert t0 == 0 and y[:, 0].tolist() == [0.0, 1.0, 2.0, 3.0]


def test_trailing_rms_normalization_is_causal_and_adds_energy_channel():
    x = np.random.default_rng(0).normal(size=(500, 4))
    y = trailing_rms_normalize(x, 50)
    assert y.shape == (500, 5)
    changed = x.copy()
    changed[400:] *= 10
    assert np.allclose(trailing_rms_normalize(changed, 50)[:400], y[:400])
