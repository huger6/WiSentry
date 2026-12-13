"""The placement experiment (tools/placement_experiment.py) and the collector's --data-dir."""
import sys
from pathlib import Path

import pytest

from ml_pipeline.data_collection import serial_collector
from ml_pipeline.training.check_recording import check_capture

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import placement_experiment as experiment  # noqa: E402


def _row(phase, height, angle="0", rssi="", strength="", kept="1"):
    row = dict.fromkeys(experiment.FIELDS, "")
    row.update(phase=phase, height_m=height, angle=angle, rssi_dbm=rssi, strength=strength, kept=kept)
    return row


def _args(tmp_path, *argv):
    args = experiment.parse_args([*argv])
    args.data_dir = tmp_path / "exp"
    args.results = args.data_dir / "results.csv"
    return args


def test_rotation_falls_go_to_the_best_and_worst_rssi_of_the_sweep_and_to_zero():
    rows = [_row("rotation-link", "0.65", "0", rssi="-50"),
            _row("rotation-link", "0.65", "90", rssi="-44"),
            _row("rotation-link", "0.65", "180", rssi="-58"),
            _row("rotation-link", "0.65", "270", rssi="-40", kept="0"),     # Recorded again: ignored.
            _row("rotation-link", "1.20", "30", rssi="-70")]                # Another height.
    assert experiment.pick_angles(rows, "0.65") == ["90", "180", "0"]
    assert experiment.pick_angles(rows, "0.650") == ["90", "180", "0"]
    assert experiment.pick_angles([_row("rotation-link", "0.65", "0", rssi="-50")], "0.65") == ["0"]
    assert experiment.pick_angles(rows, "0.15") == []


def _fake_recording(tmp_path, monkeypatch, answers):
    captures = iter(tmp_path / f"test{n}_x.csv" for n in range(1, 100))
    monkeypatch.setattr(experiment, "_record", lambda *a: next(captures))
    monkeypatch.setattr(experiment, "check_capture", lambda path: {
        "label": "fall_forward", "rssi_dbm": -50.0, "rate_hz": 100.0, "problems": [], "notes": [],
        "events": [{"strength": 12.0, "other": 2.0}]})
    monkeypatch.setattr(experiment, "format_report", lambda report: "")
    monkeypatch.setattr(experiment, "place_missing_marker", lambda path: "auto")
    monkeypatch.setattr(experiment, "PROJECT_DIR", tmp_path)
    answers = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))


def test_a_capture_recorded_again_is_kept_out_and_q_keeps_the_last_one(tmp_path, monkeypatch):
    args = _args(tmp_path, "height", "--port", "X")
    _fake_recording(tmp_path, monkeypatch, ["", "r", "", "", "", "q"])  # start, redo, start, keep, start, quit
    experiment._capture_step(args, "fall_forward", 20, 5, "height", "0.15", "0", "Fall", "this height")
    rows = experiment._read(args.results)
    assert [(row["capture"], row["kept"], row["marker"]) for row in rows] == \
        [("test1_x", "0", "auto"), ("test2_x", "1", "auto")]
    assert experiment._done(args, "height", "0.15", "0") == 1
    with pytest.raises(experiment.Quit):
        experiment._capture_step(args, "fall_forward", 20, 5, "height", "0.15", "0", "Fall", "this height")
    assert experiment._read(args.results)[-1]["kept"] == "1"


def test_s_skips_the_rest_of_a_height_and_a_rerun_skips_finished_heights(tmp_path, monkeypatch):
    args = _args(tmp_path, "height", "--port", "X", "--heights", "0", "0.6", "1.2", "--falls", "3",
                 "--reference-falls", "1")
    monkeypatch.setattr(experiment, "summarize", lambda args: None)
    for _ in range(3):                                   # 0.00 m done in an earlier run.
        experiment._append(args.results, _row("height", "0.00", strength="5"))
    # 0.60 m: one fall, then s; 1.20 m: three falls; reference: one fall.
    _fake_recording(tmp_path, monkeypatch, ["", "", "s"] + ["", ""] * 3 + ["", ""])
    experiment.run_height(args)
    done = [(row["phase"], row["height_m"]) for row in experiment._read(args.results)]
    assert done == [("height", "0.00")] * 3 + [("height", "0.60")] + [("height", "1.20")] * 3 + \
        [("height-ref", "0.00")]


def test_the_summary_compares_heights(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(experiment, "PROJECT_DIR", tmp_path)
    args = _args(tmp_path, "summary")
    for row in (_row("height", "0.15", strength="40"), _row("height", "0.15", strength="60"),
                _row("height", "0.15", strength="25"),
                _row("height", "1.20", strength="5"), _row("height", "1.20", strength="4"),
                _row("height-ref", "0.15", strength="45")):
        experiment._append(args.results, row)
    experiment.summarize(args)
    out = capsys.readouterr().out
    assert "0.15 m         3      40x      25-60x" in out
    assert "the strongest median is 8.9x the weakest" in out            # median 40 against 4.5
    assert "median 40x at the start, 45x at the end" in out


def test_results_with_the_old_point_column_keep_their_rows(tmp_path):
    results = tmp_path / "results.csv"
    old_fields = experiment.FIELDS[:5] + ["point"] + experiment.FIELDS[5:]
    results.write_text(",".join(old_fields) + "\n" + ",".join(["x"] * len(old_fields)) + "\n", encoding="utf-8")
    experiment._append(results, dict.fromkeys(experiment.FIELDS, "y"))
    rows = experiment._read(results)
    assert list(rows[0]) == experiment.FIELDS
    assert rows[0]["capture"] == "x" and rows[1]["capture"] == "y"


def test_captures_of_another_folder_get_their_own_numbers_and_logs(tmp_path, monkeypatch):
    raw, other = tmp_path / "raw", tmp_path / "experiments"
    (raw / "walking").mkdir(parents=True)
    (raw / "walking" / "test7_a.csv").touch()
    (other / "standing").mkdir(parents=True)
    (other / "standing" / "test12_b.csv").touch()
    monkeypatch.setattr(serial_collector, "DATA_DIR", raw)
    monkeypatch.setattr(serial_collector, "GENERATION_FILE", tmp_path / "generation.txt")
    (tmp_path / "generation.txt").write_text("5\n")
    assert serial_collector.get_next_generation() == 8
    assert serial_collector.get_next_generation(other) == 13
    assert (tmp_path / "generation.txt").read_text() == "13\n"
    assert serial_collector.get_next_generation() == 14


def test_logs_follow_the_capture_so_check_recording_finds_them():
    source = (ROOT / "ml_pipeline" / "data_collection" / "serial_collector.py").read_text(encoding="utf-8")
    assert "log_dir = output_path.parent / 'logs' / output_path.stem" in source
    assert "DATA_DIR / args.label" not in source


def test_a_fall_without_a_marker_gets_one_on_its_largest_movement(tmp_path):
    from test_check_recording import _write_capture
    from ml_pipeline.training.labels import read_markers

    capture = _write_capture(tmp_path / "fall_forward" / "test1_a.csv", 20, burst_at_s=9.0)
    assert experiment.place_missing_marker(capture) == "pressed"       # Its own marker is kept.

    events = capture.with_name(f"{capture.stem}.events.csv")
    events.write_text("host_time,device_timestamp_us,event,segment\n", encoding="utf-8")
    assert experiment.place_missing_marker(capture) == "auto"
    (marker,) = read_markers(events)
    assert (marker - 1_000_000) / 1e6 == pytest.approx(9.3, abs=0.4)   # The 0.6 s burst at 9.0 s.
    labels = tmp_path / "labels.md"
    labels.write_text("# Events\n\nfall_forward\n\n# Continuous states\n\nwalking\n", encoding="utf-8")
    report = check_capture(capture, labels_file=labels)
    (event,) = report["events"]
    assert event["lag_s"] == pytest.approx(0, abs=0.05) and event["strength"] >= 10


def test_the_automatic_marker_leaves_out_getting_into_position(tmp_path):
    from test_check_recording import _write_capture
    from ml_pipeline.training.check_recording import largest_peak_us

    capture = _write_capture(tmp_path / "fall_forward" / "test1_a.csv", 20, burst_at_s=1.5, burst_scale=1.5)
    late = _write_capture(tmp_path / "fall_forward" / "test2_a.csv", 20, burst_at_s=9.0)
    lines = capture.read_text().splitlines()
    lines[900:960] = late.read_text().splitlines()[900:960]            # The weaker fall at 9.0 s.
    capture.write_text("\n".join(lines) + "\n")
    assert (largest_peak_us(capture) - 1_000_000) / 1e6 < 3
    assert (largest_peak_us(capture, skip_s=3) - 1_000_000) / 1e6 == pytest.approx(9.3, abs=0.4)


def test_experiment_captures_never_reach_training():
    from ml_pipeline.training.config import RAW_DIR
    from ml_pipeline.training.dataset import discover_captures

    experiments = (ROOT / "dataset" / "experiments").resolve()
    assert RAW_DIR.resolve() == (ROOT / "dataset" / "raw").resolve()
    assert experiment.EXPERIMENTS_DIR.resolve() == experiments
    assert not experiments.is_relative_to(RAW_DIR.resolve())
    assert not any(path.resolve().is_relative_to(experiments) for path in discover_captures(RAW_DIR))
    # No experiment capture was copied into dataset/raw under the same name.
    raw_names = {path.name for path in RAW_DIR.rglob("test*.csv")}
    assert not raw_names & {path.name for path in experiments.rglob("test*.csv")}


def test_the_rotation_sweep_goes_every_15_degrees_both_ways_with_the_antenna_up():
    args = experiment.parse_args(["rotation-link", "--port", "X", "--height", "0.9"])
    assert args.angles == [str(a) for a in range(0, 181, 15)] + [str(a) for a in range(-15, -180, -15)]
    assert len(set(args.angles)) == 24                                  # The full circle, once.
    clockwise = experiment.parse_args(["rotation-link", "--port", "X", "--height", "0.9",
                                       "--angles", "-15", "-30", "345", "-180", "360"])
    assert clockwise.angles == ["-15", "-30", "-15", "180", "0"]        # One name per orientation.
    assert experiment.parse_args(["rotation-falls", "--port", "X", "--height", "0.9", "--angles", "45", "0"]).angles == ["45", "0"]
    with pytest.raises(SystemExit):
        experiment.parse_args(["rotation-link", "--port", "X", "--height", "0.9", "--angles", "flat"])
