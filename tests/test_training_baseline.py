"""Baseline tests; skipped when scikit-learn is not installed."""
import numpy as np
import pytest

pytest.importorskip("sklearn")

from ml_pipeline.training.dataset import build_windows  # noqa: E402
from ml_pipeline.training.features import BaselineModel  # noqa: E402


def test_baseline_separates_synthetic_falls(small_dataset):
    windows = build_windows(small_dataset)
    train = np.isin(windows.capture, np.arange(len(small_dataset.captures)))
    model = BaselineModel.fit(small_dataset, windows, train, seed=0)
    probs = model.predict(small_dataset, windows, train)
    labeled = windows.label != -1
    assert probs[labeled & (windows.label == 1)].mean() > probs[labeled & (windows.label == 0)].mean() + 0.5


def test_baseline_cli_end_to_end(small_dataset, tmp_path, monkeypatch):
    import ml_pipeline.training.train as train_module
    from ml_pipeline.training.registry import load_run

    monkeypatch.setattr(train_module, "build_dataset", lambda cfg, log=print: small_dataset)
    monkeypatch.setattr(train_module, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(train_module, "REPORT_DIR", tmp_path / "reports")
    payload = train_module.run(train_module.parse_args(["--model", "baseline", "--split", "room"]),
                               log=lambda _: None)
    assert len(payload["folds"]) == 2
    assert load_run(payload["final"]["run_dir"]).card["model"] == "baseline"


def test_fixed_threshold_is_used_in_every_fold_and_the_final_model(small_dataset, tmp_path, monkeypatch):
    import ml_pipeline.training.train as train_module
    from ml_pipeline.training.evaluate import OPERATING_THRESHOLDS

    monkeypatch.setattr(train_module, "build_dataset", lambda cfg, log=print: small_dataset)
    monkeypatch.setattr(train_module, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(train_module, "REPORT_DIR", tmp_path / "reports")
    payload = train_module.run(train_module.parse_args(["--model", "baseline", "--split", "room",
                                                        "--threshold", "0.7"]), log=lambda _: None)
    assert payload["final"]["threshold"] == 0.7
    assert all(fold["result"]["threshold"] == 0.7 for fold in payload["folds"])
    assert [p["threshold"] for p in payload["operating_points"]] == list(OPERATING_THRESHOLDS)
    report = (tmp_path / "reports" / f"{payload['run_id']}.md").read_text(encoding="utf-8")
    assert "fixed 0.7" in report and "## Operating points" in report
    assert payload["ensemble"] is None and "## Seed ensemble" not in report     # One seed: nothing to average.


def test_excluded_labels_leave_training_and_evaluation(small_dataset, tmp_path, monkeypatch):
    import ml_pipeline.training.train as train_module
    from ml_pipeline.training.evaluate import summarize_reports
    from ml_pipeline.training.registry import load_run

    monkeypatch.setattr(train_module, "build_dataset", lambda cfg, log=print: small_dataset)
    monkeypatch.setattr(train_module, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(train_module, "REPORT_DIR", tmp_path / "reports")
    args = train_module.parse_args(["--model", "baseline", "--split", "room", "--exclude-labels", "sit_abrupt"])
    payload = train_module.run(args, log=lambda _: None)

    tested = {stem for fold in payload["folds"] for stem in fold["test_captures"]}
    labels = {c.stem: c.label for c in small_dataset.captures}
    assert tested and "sit_abrupt" not in {labels[stem] for stem in tested}
    card = load_run(payload["final"]["run_dir"]).card
    assert card["excluded_labels"] == ["sit_abrupt"]
    assert "sit_abrupt" not in {c["label"] for c in card["training_captures"]}
    assert payload["dataset"]["captures"] == len(small_dataset.captures) - 2
    assert "without sit_abrupt" in (tmp_path / "reports" / f"{payload['run_id']}.md").read_text(encoding="utf-8")
    assert "all; without sit_abrupt" in summarize_reports(tmp_path / "reports").read_text(encoding="utf-8")

    with pytest.raises(ValueError, match="no captures labeled"):
        train_module.run(train_module.parse_args(["--model", "baseline", "--exclude-labels", "fall_typo"]),
                         log=lambda _: None)


def test_several_seeds_add_a_seed_ensemble(small_dataset, tmp_path, monkeypatch):
    import ml_pipeline.training.train as train_module

    monkeypatch.setattr(train_module, "build_dataset", lambda cfg, log=print: small_dataset)
    monkeypatch.setattr(train_module, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(train_module, "REPORT_DIR", tmp_path / "reports")
    payload = train_module.run(train_module.parse_args(["--model", "baseline", "--split", "room",
                                                        "--seeds", "0", "1"]), log=lambda _: None)

    ensemble = payload["ensemble"]
    assert [f["seeds"] for f in ensemble["folds"]] == [2, 2]
    # The ensemble counts each test fall once; the single-model table counts it once per seed.
    single, mean = payload["operating_points"][6], ensemble["operating_points"][6]
    assert single["fall_events"] == 2 * mean["fall_events"]
    report = (tmp_path / "reports" / f"{payload['run_id']}.md").read_text(encoding="utf-8")
    assert "## Seed ensemble" in report

    # Per-room tables: the rooms' falls add up to the pooled falls, for single models and the ensemble.
    by_room, ensemble_by_room = payload["operating_points_by_room"], ensemble["operating_points_by_room"]
    assert sorted(by_room) == sorted(ensemble_by_room) == ["bedroom", "kitchen"]
    assert sum(points[6]["fall_events"] for points in by_room.values()) == single["fall_events"]
    assert sum(points[6]["fall_events"] for points in ensemble_by_room.values()) == mean["fall_events"]
    assert "## Operating points by room" in report and "### kitchen" in report
