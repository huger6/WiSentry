"""Network tests; skipped when PyTorch is not installed (see ml_pipeline/requirements-training.txt)."""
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
