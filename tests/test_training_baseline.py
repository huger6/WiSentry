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
