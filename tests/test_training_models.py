"""Network tests; skipped when PyTorch is not installed (see ml_pipeline/requirements-training.txt)."""
from dataclasses import replace

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from ml_pipeline.training.augment import augment_batch  # noqa: E402
from ml_pipeline.training.config import AugmentConfig, ModelConfig, TrainConfig  # noqa: E402
from ml_pipeline.training.dataset import build_windows  # noqa: E402
from ml_pipeline.training.models import (DeviceData, FallDetector, count_cost, predict_network,  # noqa: E402
                                         stream_logits)
from ml_pipeline.training.train import fit_network  # noqa: E402


def test_cnn_gru_geometry_and_cost():
    cfg = ModelConfig()
    assert (cfg.receptive_field, cfg.total_stride, cfg.margin) == (15, 4, 11)
    model = FallDetector(52, cfg)
    assert model(torch.zeros(3, 52, 411)).shape == (3,)
    assert model.features(torch.zeros(1, 52, 411)).shape == (1, 32, 100)
    cost = count_cost(model, 411)
    assert 20_000 < cost["parameters"] < 23_000
    assert 2_000_000 < cost["macs_per_window"] < 3_500_000


@pytest.mark.parametrize("arch", ["cnn_gru", "cnn_tcn"])
def test_streaming_with_cached_features_equals_windowed_forward(arch):
    torch.manual_seed(0)
    model = FallDetector(6, ModelConfig(arch=arch)).eval()
    segment = torch.randn(1500, 6)
    starts = np.arange(0, 1500 - 411 + 1, 24)
    streamed = stream_logits(model, segment, starts, steps=100)
    with torch.no_grad():
        windowed = torch.stack([model(segment[s:s + 411].T.unsqueeze(0))[0] for s in starts])
    assert torch.allclose(streamed, windowed, atol=1e-5)


def test_stream_rejects_unaligned_starts():
    model = FallDetector(4).eval()
    with pytest.raises(ValueError):
        stream_logits(model, torch.randn(800, 4), np.array([3]), steps=100)


def test_augment_batch_shapes_and_energy_channel():
    x = torch.randn(5, 7, 411)
    generator = torch.Generator().manual_seed(0)
    out = augment_batch(x, AugmentConfig(time_stretch=0.1), generator, energy_channel=True)
    assert out.shape == x.shape and torch.isfinite(out).all()


def test_frozen_front_keeps_batchnorm_statistics():
    model = FallDetector(4)
    model.freeze_front()
    before = model.front.convs[1].running_mean.clone()
    model.train()
    model(torch.randn(8, 4, 411) * 5 + 3).sum().backward()
    assert torch.equal(before, model.front.convs[1].running_mean)
    assert all(not p.requires_grad for p in model.front.parameters())


def test_fit_network_and_predict_end_to_end(small_dataset):
    windows = build_windows(small_dataset)
    cfg = TrainConfig(max_epochs=2, patience=5, batch_size=32, min_steps_per_epoch=3, max_steps_per_epoch=3)
    device = torch.device("cpu")
    data = DeviceData(small_dataset, device)
    train_caps = np.arange(len(small_dataset.captures))
    model, info = fit_network(small_dataset, windows, data, train_caps, train_caps[:3], ModelConfig(), cfg,
                              seed=0, device=device, log=lambda _: None)
    assert info["epochs"] == 2 and info["train_windows_per_s"] > 0
    probs = predict_network(model, data, windows, np.ones(len(windows), dtype=bool))
    assert probs.shape == (len(windows),) and np.all((probs >= 0) & (probs <= 1))


def test_mining_boosts_the_hardest_negatives(small_dataset):
    from ml_pipeline.training.train import _make_sampler, mine_hard_negatives

    windows = build_windows(small_dataset)
    cfg = TrainConfig(mining_fraction=0.05, mining_min_prob=0.0, mining_weight=5.0)
    sampler = _make_sampler(windows, np.ones(len(windows), dtype=bool), cfg, np.random.default_rng(0))
    before = sampler.negative_weights.copy()

    model = FallDetector(small_dataset.channels, ModelConfig())
    data = DeviceData(small_dataset, torch.device("cpu"))
    model.set_normalization(np.zeros(small_dataset.channels), np.ones(small_dataset.channels))
    rows, probs = mine_hard_negatives(model, data, windows, sampler, cfg)

    # The top 5 % of the negatives by p(fall), each now 5x as likely as before (relative to the rest).
    assert rows.size == round(0.05 * sampler.negatives.size) and np.all(windows.label[rows] == 0)
    all_probs = predict_network(model, data, windows, np.isin(np.arange(len(windows)), sampler.negatives))
    assert probs.min() >= np.sort(all_probs)[-rows.size]
    boosted = np.isin(sampler.negatives, rows)
    ratio = sampler.negative_weights / before
    assert np.allclose(ratio[boosted] / ratio[~boosted][0], 5.0) and np.allclose(ratio[~boosted], ratio[~boosted][0])

    # A probability floor above every score boosts nothing and restores the base weights.
    rows, _ = mine_hard_negatives(model, data, windows, sampler, replace(cfg, mining_min_prob=1.1))
    assert rows.size == 0 and np.allclose(sampler.negative_weights, before)

    # Candidates limit the mining to negatives from captures without a fall.
    from ml_pipeline.training.train import fall_capture_windows

    in_fall_capture = fall_capture_windows(small_dataset, windows)
    assert in_fall_capture.any() and not in_fall_capture.all()
    candidates = ~in_fall_capture[sampler.negatives]
    rows, probs = mine_hard_negatives(model, data, windows, sampler, cfg, candidates)
    assert rows.size == round(0.05 * candidates.sum()) and not in_fall_capture[rows].any()
    ratio = sampler.negative_weights / before
    boosted = np.isin(sampler.negatives, rows)
    assert np.allclose(ratio[~candidates], ratio[candidates & ~boosted][0])  # Fall captures keep their weight.
    rows, _ = mine_hard_negatives(model, data, windows, sampler, cfg, np.zeros_like(candidates))
    assert rows.size == 0 and np.allclose(sampler.negative_weights, before)


def test_weight_average_is_a_running_mean_then_an_exponential_average():
    from ml_pipeline.training.train import _WeightAverage

    model = torch.nn.Linear(1, 1, bias=False)
    with torch.no_grad():
        model.weight.fill_(0.0)
    average = _WeightAverage(model, horizon=4)                   # Decay 0.75.

    values = [2.0, 4.0, 6.0, 8.0, 10.0]
    expected = []
    for step, value in enumerate(values):
        with torch.no_grad():
            model.weight.fill_(value)
        average.update()
        mean = np.mean(values[:step + 1])
        expected.append(mean if step < 4 else 0.75 * expected[-1] + 0.25 * value)
        assert average.model.weight.item() == pytest.approx(expected[-1])
    assert expected[3] == 5.0 and expected[4] == pytest.approx(6.25)
    assert not average.model.weight.requires_grad and model.weight.item() == 10.0


def test_mined_windows_become_moments_on_the_figure_time_axis(small_dataset):
    from ml_pipeline.training.train import mined_moments

    windows = build_windows(small_dataset)
    walking = next(i for i, c in enumerate(small_dataset.captures) if c.label == "walking")
    rows = np.flatnonzero(windows.capture == walking)
    rows = rows[np.argsort(windows.end_time_us[rows])]
    picked = np.concatenate([rows[3:6], rows[40:41]])          # Three neighbours, then one far away.
    probs = np.array([0.6, 0.9, 0.7, 0.8])

    (entry,) = mined_moments(small_dataset, windows, picked, probs)
    capture = small_dataset.captures[walking]
    expected = [(windows.end_time_us[r] - capture.seg_t0_us[0]) / 1e6 + small_dataset.config.transient_s
                for r in (rows[4], rows[40])]
    assert entry["capture"] == capture.stem and entry["probabilities"] == [0.9, 0.8]
    assert entry["times_s"] == pytest.approx(expected, abs=0.01)
    assert mined_moments(small_dataset, windows, picked, probs, limit=1)[0]["times_s"] == [round(expected[0], 2)]


def test_fit_network_records_its_mining_passes(small_dataset):
    windows = build_windows(small_dataset)
    cfg = TrainConfig(max_epochs=3, patience=5, batch_size=32, min_steps_per_epoch=2, max_steps_per_epoch=2,
                      mining_every=1, mining_min_prob=0.0)
    device = torch.device("cpu")
    train_caps = np.arange(len(small_dataset.captures))
    _, info = fit_network(small_dataset, windows, DeviceData(small_dataset, device), train_caps, train_caps[:3],
                          ModelConfig(), cfg, seed=0, device=device, log=lambda _: None)
    assert info["mining_passes"] == 2                              # Not after the last epoch.
    assert [("mined" in h) for h in info["history"]] == [True, True, False]
    no_fall = {c.stem for c in small_dataset.captures if not any(e.is_fall for e in c.events)}
    assert info["hard_negatives"] and {e["capture"] for e in info["hard_negatives"]} <= no_fall

    # Without mining and without the weight average.
    _, info = fit_network(small_dataset, windows, DeviceData(small_dataset, device), train_caps, train_caps[:3],
                          ModelConfig(), replace(cfg, mining_every=0, ema_epochs=0), seed=0, device=device,
                          log=lambda _: None)
    assert info["mining_passes"] == 0 and info["hard_negatives"] == []


def test_fit_network_keeps_the_weight_average(small_dataset, monkeypatch):
    import ml_pipeline.training.train as train_module

    created = []
    original = train_module._WeightAverage

    def recording(model, horizon):
        created.append(original(model, horizon))
        return created[-1]

    monkeypatch.setattr(train_module, "_WeightAverage", recording)
    # Every epoch scores better than the last, so the last epoch is kept.
    validated = []
    monkeypatch.setattr(train_module, "_validation_score",
                        lambda model, *_: (validated.append(model) or float(len(validated)), None))
    windows = build_windows(small_dataset)
    cfg = TrainConfig(max_epochs=2, patience=5, batch_size=32, min_steps_per_epoch=3, max_steps_per_epoch=3,
                      mining_every=0, ema_epochs=1.0)
    device = torch.device("cpu")
    train_caps = np.arange(len(small_dataset.captures))
    model, info = fit_network(small_dataset, windows, DeviceData(small_dataset, device), train_caps, train_caps[:3],
                              ModelConfig(), cfg, seed=0, device=device, log=lambda _: None)

    (average,) = created
    assert average.decay == pytest.approx(1 - 1 / 3) and average.updates == 6       # 1 epoch = 3 steps.
    assert validated == [average.model, average.model] and info["best_epoch"] == 2
    for kept, averaged in zip(model.state_dict().values(), average.model.state_dict().values()):
        assert torch.equal(kept, averaged)                                           # The average is kept.


class _ConstantTeacher(torch.nn.Module):
    """A stand-in teacher: the same logit for every window; records what it was shown."""

    def __init__(self, logit: float):
        super().__init__()
        self.logit = logit
        self.inputs = []

    def forward(self, x):
        self.inputs.append(x)
        return torch.full((x.shape[0],), self.logit, device=x.device)


def test_distillation_target_blends_the_label_with_the_teachers_mean(small_dataset, monkeypatch):
    import torch.nn.functional as F

    seen = []                           # The loss target of every training step.
    original = F.binary_cross_entropy_with_logits

    def recording(logits, target, *args, **kwargs):
        seen.append(target.detach().clone())
        return original(logits, target, *args, **kwargs)

    monkeypatch.setattr(F, "binary_cross_entropy_with_logits", recording)
    teachers = [_ConstantTeacher(0.0), _ConstantTeacher(float(np.log(0.8 / 0.2)))]   # p = 0.5 and 0.8.
    windows = build_windows(small_dataset)
    cfg = TrainConfig(max_epochs=1, patience=5, batch_size=32, min_steps_per_epoch=3, max_steps_per_epoch=3,
                      mining_every=0, distill_weight=0.7)
    device = torch.device("cpu")
    train_caps = np.arange(len(small_dataset.captures))
    _, info = fit_network(small_dataset, windows, DeviceData(small_dataset, device), train_caps, train_caps[:3],
                          ModelConfig(), cfg, seed=0, device=device, log=lambda _: None, teachers=teachers)

    # Labels are smoothed to 0.025 / 0.975; the teachers' mean is 0.65 everywhere.
    low, high = 0.3 * 0.025 + 0.7 * 0.65, 0.3 * 0.975 + 0.7 * 0.65
    assert len(seen) == 3 and info["teachers"] == 2
    for target in seen:
        is_low, is_high = torch.isclose(target, torch.tensor(low)), torch.isclose(target, torch.tensor(high))
        assert torch.all(is_low | is_high) and int(is_high.sum()) == 8           # 8 of 32 are falls.
    # Both teachers saw each (augmented) batch the student trained on, in evaluation mode.
    assert len(teachers[0].inputs) == 3 and all(a is b for a, b in zip(teachers[0].inputs, teachers[1].inputs))
    assert not teachers[0].training


def test_training_cli_with_distillation(small_dataset, tmp_path, monkeypatch):
    import ml_pipeline.training.train as train_module

    monkeypatch.setattr(train_module, "build_dataset", lambda cfg, log=print: small_dataset)
    monkeypatch.setattr(train_module, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(train_module, "REPORT_DIR", tmp_path / "reports")
    args = train_module.parse_args(["--model", "cnn_gru", "--folds", "2", "--epochs", "1", "--device", "cpu",
                                    "--seeds", "0", "1", "--distill"])
    payload = train_module.run(args, log=lambda _: None)

    distilled = payload["distilled"]
    students = distilled["folds"]
    assert distilled["teachers"] == 2 and distilled["weight"] == TrainConfig.distill_weight
    assert len(students) == 4 and sorted({r["seed"] for r in students}) == [1000, 1001]
    assert all(r["distilled"] and r["training"]["teachers"] == 2 for r in students)
    assert not any(r.get("distilled") for r in payload["folds"])
    assert distilled["pooled"]["fall_events"] == payload["pooled"]["fall_events"]
    assert distilled["pooled"]["seed_spread"]["folds"] == 2

    # The final model is a student of two teachers trained on every capture.
    final = payload["final"]["training"]
    assert final["teachers"] == 2 and [t["seed"] for t in final["teacher_models"]] == [0, 1]
    text = (tmp_path / "reports" / f"{payload['run_id']}.md").read_text(encoding="utf-8")
    assert "## Distilled students" in text and "1000 (student)" in text


def test_training_cli_end_to_end_with_saved_run(small_dataset, tmp_path, monkeypatch):
    import ml_pipeline.training.train as train_module
    from ml_pipeline.training.registry import load_run

    monkeypatch.setattr(train_module, "build_dataset", lambda cfg, log=print: small_dataset)
    monkeypatch.setattr(train_module, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(train_module, "REPORT_DIR", tmp_path / "reports")
    args = train_module.parse_args(["--model", "cnn_gru", "--split", "capture", "--folds", "2",
                                    "--epochs", "1", "--device", "cpu"])
    payload = train_module.run(args, log=lambda _: None)
    assert payload["pooled"]["fall_events"] == 6
    run = load_run(payload["final"]["run_dir"])
    assert run.card["subcarriers"] == small_dataset.subcarriers and run.card["rooms"] == ["bedroom", "kitchen"]
    windows = build_windows(small_dataset)
    probs = run.predict(small_dataset, windows, np.ones(len(windows), dtype=bool))
    assert probs.shape == (len(windows),)
