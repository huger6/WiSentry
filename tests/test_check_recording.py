import json

import numpy as np
import pytest

from ml_pipeline.training.check_recording import _latest, check_capture, check_falls, format_report, main

SUBCARRIERS = 53
FS = 100


def _write_capture(path, seconds, burst_at_s=None, burst_scale=0.8, marker_after_s=1.0, room="room_x"):
    """A raw capture with an optional 5 Hz burst (0.6 s) and one F9 marker after it."""
    rng = np.random.default_rng(int(seconds * 10 + burst_scale * 100))
    t = 1_000_000 + np.arange(int(seconds * FS)) * 10_000
    scale = np.ones(t.size)
    if burst_at_s is not None:
        start = int(burst_at_s * FS)
        scale[start:start + 60] += burst_scale * np.sin(2 * np.pi * 5 * np.arange(60) / FS)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for ts, s in zip(t, scale):
        iq = np.clip(np.round(rng.normal(20, 2, size=2 * SUBCARRIERS) * s), -127, 127).astype(int)
        iq[52:54] = 0                                    # One null subcarrier.
        lines.append(f"CSI,{int(ts)},36," + ",".join(map(str, iq)))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if burst_at_s is not None:
        marker = 1_000_000 + int((burst_at_s + 0.3 + marker_after_s) * 1e6)
        path.with_name(f"{path.stem}.events.csv").write_text(
            f"host_time,device_timestamp_us,event,segment\nx,{marker},marker,\n", encoding="utf-8")
    logs = path.parent / "logs" / path.stem
    logs.mkdir(parents=True, exist_ok=True)
    meta = {"session": {"room": room, "setup": "corner"},
            "measured": {"effective_sampling_hz": 100.0},
            "channel_rssi_summary": {"end": {"rssi_mean_dbm": -53.4}}}
    (logs / f"{path.stem}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return path


@pytest.fixture
def labels(tmp_path):
    path = tmp_path / "labels.md"
    path.write_text("# Events\n\nfall_forward\nsit_abrupt\n\n# Continuous states\n\nwalking\n", encoding="utf-8")
    return path


def test_strong_fall_with_f9_at_impact_passes(tmp_path, labels):
    capture = _write_capture(tmp_path / "raw" / "fall_forward" / "test1_a.csv", 20, burst_at_s=7.0)
    report = check_capture(capture, labels_file=labels)
    (event,) = report["events"]
    assert event["strength"] >= 10
    assert event["at_s"] == pytest.approx(7.3, abs=0.4)
    assert event["lag_s"] == pytest.approx(1.0, abs=0.4)
    assert report["problems"] == []
    assert report["rssi_dbm"] == -53.4
    text = format_report(report)
    assert "STRONG" in text and "setup corner" in text and text.endswith("OK")


def test_weak_late_and_early_falls_are_flagged(tmp_path, labels):
    weak = _write_capture(tmp_path / "raw" / "fall_forward" / "test1_weak.csv", 20, burst_at_s=7.0, burst_scale=0.1)
    report = check_capture(weak, labels_file=labels)
    assert report["events"][0]["strength"] < 6
    assert any("weak fall" in problem for problem in report["problems"])

    # F9 pressed 2.3 s after the movement: alignment stops at the edge of its window, on the burst's tail.
    late = _write_capture(tmp_path / "raw" / "fall_forward" / "test2_late.csv", 20, burst_at_s=7.0, marker_after_s=2.3)
    assert any("start of the search window" in problem for problem in check_capture(late, labels_file=labels)["problems"])

    # A fall in the first seconds leaves too little signal before it.
    early = _write_capture(tmp_path / "raw" / "fall_forward" / "test3_early.csv", 20, burst_at_s=2.0)
    assert any("after the start" in problem for problem in check_capture(early, labels_file=labels)["problems"])


def test_check_falls_reports_the_fall_captures_only(tmp_path, labels):
    raw = tmp_path / "raw"
    _write_capture(raw / "fall_forward" / "test1_f.csv", 20, burst_at_s=7.0)
    _write_capture(raw / "sit_abrupt" / "test2_s.csv", 20, burst_at_s=7.0)
    reports = check_falls(raw, labels)
    assert [report["capture"] for report in reports] == ["test1_f"]
    assert reports[0]["events"][0]["strength"] >= 10


def test_label_typo_missing_marker_and_short_state_are_flagged(tmp_path, labels):
    typo = _write_capture(tmp_path / "raw" / "fal_forward" / "test1_t.csv", 20, burst_at_s=7.0)
    assert any("not in dataset/labels.md" in problem for problem in check_capture(typo, labels_file=labels)["problems"])

    unmarked = _write_capture(tmp_path / "raw" / "sit_abrupt" / "test2_u.csv", 30)
    assert any("no usable F9 marker" in problem for problem in check_capture(unmarked, labels_file=labels)["problems"])

    short = _write_capture(tmp_path / "raw" / "walking" / "test3_s.csv", 30)
    report = check_capture(short, labels_file=labels)
    assert any("state captures last 2-5 min" in problem for problem in report["problems"])
    assert report["activity"] > 0


def test_latest_orders_by_generation_and_skips_marker_files(tmp_path):
    raw = tmp_path / "raw"
    for name in ("walking/test9_a.csv", "fall_forward/test10_b.csv", "fall_forward/test10_b.events.csv",
                 "walking/test2_c.csv", "walking/test11_d.csv.bak"):
        (raw / name).parent.mkdir(parents=True, exist_ok=True)
        (raw / name).write_text("", encoding="utf-8")
    assert [p.name for p in _latest(raw, 2, None)] == ["test9_a.csv", "test10_b.csv"]
    assert [p.name for p in _latest(raw, None, 9)] == ["test9_a.csv", "test10_b.csv"]
    assert [p.name for p in _latest(raw, None, None)] == ["test10_b.csv"]


def test_main_returns_nonzero_when_a_capture_has_problems(tmp_path, capsys, monkeypatch):
    raw = tmp_path / "raw"
    _write_capture(raw / "walking" / "test1_s.csv", 30)
    assert main(["--raw-dir", str(raw)]) == 1
    assert "!!" in capsys.readouterr().out
