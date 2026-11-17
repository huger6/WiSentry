import numpy as np
import pytest

from ml_pipeline.training.config import PostprocessConfig
from ml_pipeline.training.dataset import WindowIndex, build_windows
from ml_pipeline.training.evaluate import (average_precision, capture_alarms, choose_threshold, evaluate,
                                           match_capture, pool, summarize_reports, write_report)


def _windows(times_s, segments=None):
    n = len(times_s)
    return WindowIndex(np.zeros(n, np.int32), np.asarray(segments or [0] * n, np.int32), np.arange(n, dtype=np.int64),
                       np.zeros(n, np.int8), np.zeros(n, bool), np.asarray(times_s, float) * 1e6, 11, 400, 24, 4)


def test_average_precision_known_values():
    assert average_precision(np.array([1, 0, 1, 0]), np.array([0.9, 0.8, 0.7, 0.1])) == pytest.approx((1 + 2 / 3) / 2)
    assert average_precision(np.array([0, 0]), np.array([0.1, 0.2])) is None


def test_votes_and_refractory():
    cfg = PostprocessConfig(votes_needed=2, votes_window=3, refractory_s=10.0)
    times = np.arange(0, 30, 0.25)
    probs = np.zeros(times.size)
    probs[[4, 6]] = 0.9          # 2 of 3 hops -> alarm at t = 1.5 s.
    probs[[8, 9]] = 0.9          # Inside the refractory period: no second alarm.
    probs[[60, 61]] = 0.9        # 15 s: new alarm.
    probs[[100]] = 0.9           # Single hop: no alarm.
    alarms = capture_alarms(_windows(times), probs, 0.5, cfg)[0] / 1e6
    assert alarms.tolist() == [1.5, 15.25]


def test_votes_do_not_span_segment_gaps():
    cfg = PostprocessConfig(votes_needed=2, votes_window=3)
    times = [0.0, 0.25, 100.0, 100.25]
    alarms = capture_alarms(_windows(times, [0, 0, 1, 1]), np.array([0, 0.9, 0.9, 0]), 0.5, cfg)
    assert alarms[0].size == 0


def test_match_capture_and_metrics(small_dataset):
    cfg = PostprocessConfig()
    capture = small_dataset.captures[0]
    event_us = capture.events[0].time_us
    matches, false = match_capture(np.array([event_us + 2e6, event_us + 30e6]), capture, 4.0, cfg)
    assert matches[0][1] == pytest.approx(2.0) and false.size == 1


def test_evaluate_with_oracle_scores_detects_every_fall(small_dataset):
    windows = build_windows(small_dataset)
    probs = (windows.label == 1).astype(float)
    cfg = PostprocessConfig()
    threshold = choose_threshold(small_dataset, windows, probs, cfg, 4.0)
    result = evaluate(small_dataset, windows, probs, threshold, cfg, 4.0, stillness=None)
    assert result["fall_recall"] == 1.0 and result["fall_events"] == 6
    assert result["false_alarms_total"] == 0 and result["false_alarms_per_hour"] == 0
    assert result["window_ap"] == pytest.approx(1.0)
    assert result["false_alarms_per_event"] == {"sit_abrupt": 0.0}
    assert 0.5 <= result["latency_s"]["median"] <= 5.0
    pooled = pool([result, result])
    assert pooled["fall_events"] == 12 and pooled["fall_recall"] == 1.0


def test_false_alarms_per_hour_counts_state_captures(small_dataset):
    windows = build_windows(small_dataset)
    probs = np.zeros(len(windows))
    walking = [i for i, c in enumerate(small_dataset.captures) if c.label == "walking"][0]
    rows = np.flatnonzero(windows.capture == walking)[:3]
    probs[rows] = 1.0
    result = evaluate(small_dataset, windows, probs, 0.5, PostprocessConfig(), 4.0)
    assert result["false_alarms_by_label"]["walking"] == 1
    assert result["false_alarms_per_hour"] == pytest.approx(1 / result["state_hours"])
    assert result["fall_recall"] == 0.0


def test_report_and_summary_files(tmp_path, small_dataset):
    windows = build_windows(small_dataset)
    result = evaluate(small_dataset, windows, (windows.label == 1).astype(float), 0.5, PostprocessConfig(), 4.0)
    payload = {"run_id": "r1", "model": "baseline", "split": "capture", "seeds": [0],
               "dataset": {"key": "k", "config": {"band": "movement", "normalization": "none"}, "captures": 10,
                           "fall_events": 6},
               "window": {"window_s": 4.0, "hop_s": 0.25}, "gate": False,
               "folds": [{"fold": "fold 1/2", "seed": 0, "result": result}], "pooled": pool([result]),
               "cost": {}, "warnings": ["w"]}
    report = write_report("r1", payload, tmp_path)
    assert "Pooled results" in report.read_text(encoding="utf-8")
    assert "`r1`" in summarize_reports(tmp_path).read_text(encoding="utf-8")
    assert summarize_reports(tmp_path / "no_runs_yet").is_file()
