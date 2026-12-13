"""Export a trained run as a model package for the receiver (docs/model_package.md).

    python -m ml_pipeline.training.export build <run> [--output PATH] [--model-id ID]
                                                     [--float-reference] [--evaluate]
    python -m ml_pipeline.training.export inspect <package.wsm>

``build`` folds and quantizes the network, calibrating activations on the run's training
captures (processed with the run's own subcarrier mask). It then reports the logit error of
the integer network against the float one, and writes the package (by default
``<run>/model.wsm``). ``--evaluate`` also compares event-level recall and false alarms of
the float and integer networks on every capture. ``--float-reference`` adds the float
weights, which the firmware needs to measure float inference on the device.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Callable

import numpy as np
from scipy import signal as sps

from ml_pipeline.preprocessing import filters
from ml_pipeline.shared.rooms import Room, current_room_name, find_setup, load_rooms

from .config import CACHE_DIR, RAW_DIR, REGISTRY_DIR, REPORT_DIR
from .dataset import Dataset, build_dataset, build_windows, load_parsed
from .package import BAND_2G4, BAND_5G, BAND_ANY, FilterSpec, InputSpec, ModelPackage, PostprocessSpec, sha256_hex
from .quantize import (FloatEngine, IntEngine, compare_logits, fold_network, quantize_input, quantize_network,
                       sigmoid)
from .registry import SavedRun, load_run

EXPORTER_VERSION = 1
CATALOG_VERSION = 1
ARCHIVE_DIR = RAW_DIR.parent / "archive"
CV_KEYS = ("fall_events", "fall_detected", "fall_recall", "state_hours", "false_alarms_per_hour")


# --------------------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------------------

def run_dataset(run: SavedRun, log: Callable[[str], None]) -> Dataset:
    """Every capture, processed with the run's subcarrier mask (the network's input columns)."""
    dataset = build_dataset(run.dataset_config, log=log)
    if list(dataset.subcarriers) == list(run.card["subcarriers"]):
        return dataset

    # Captures added after the run changed the global mask: reprocess with the run's mask.
    from .evaluate import _replay_dataset

    log("The global subcarrier mask changed since the run; reprocessing captures with the run's mask.")
    captures = []
    for capture in dataset.captures:
        try:
            replayed = _replay_dataset(run, RAW_DIR / capture.path, run.path).captures[0]
        except ValueError as exc:
            log(f"  skipped {capture.stem}: {exc}")
            continue
        replayed.room = capture.room
        captures.append(replayed)
    return Dataset(run.dataset_config, f"{dataset.key}-run-mask", list(run.card["subcarriers"]), run.channels,
                   captures, dataset.excluded, dataset.warnings, run.path)


def training_captures(run: SavedRun, dataset: Dataset) -> list:
    stems = {c["stem"] for c in run.card.get("training_captures", [])}
    return [c for c in dataset.captures if c.stem in stems] or list(dataset.captures)


def segments_of(captures: list) -> list[np.ndarray]:
    return [c.signal[a:b].astype(np.float32) for c in captures for a, b in c.seg_bounds]


def capture_channel(path: Path) -> int:
    """Wi-Fi channel recorded in the first CSI row of a raw capture (0 if unknown)."""
    with path.open(newline="", encoding="utf-8-sig") as source:
        for row in csv.reader(source):
            if row and row[0].strip() == "CSI" and len(row) > 2:
                try:
                    return int(row[2])
                except ValueError:
                    return 0
    return 0


# --------------------------------------------------------------------------------------
# Package sections
# --------------------------------------------------------------------------------------

def input_spec(run: SavedRun, capture, wifi_channel: int | None, bandwidth_mhz: int) -> InputSpec:
    cfg = run.dataset_config
    path = RAW_DIR / capture.path
    parsed = load_parsed(path, RAW_DIR, CACHE_DIR, cfg.max_discarded_fraction)
    channel = capture_channel(path) if wifi_channel is None else wifi_channel
    band = BAND_ANY if channel == 0 else (BAND_5G if channel >= 32 else BAND_2G4)
    period = round(1e6 / cfg.target_fs)
    return InputSpec(
        csi_len=2 * int(parsed.amplitudes.shape[1]),
        subcarriers=[int(s) for s in run.card["subcarriers"]],
        wifi_band=band,
        wifi_channel=channel,
        bandwidth_mhz=bandwidth_mhz,
        sample_period_us=period,
        gap_us=round(cfg.segment_gap_factor * period),
        trim_samples=round(cfg.transient_s * cfg.target_fs),
    )


def filter_spec(run: SavedRun) -> FilterSpec:
    cfg = run.dataset_config
    sos = filters.design_bandpass(cfg.band_config, cfg.target_fs)
    return FilterSpec(
        hampel_half_window=cfg.hampel_window // 2 if cfg.hampel_window else 0,
        hampel_sigmas=cfg.hampel_sigmas,
        hampel_min_scale=cfg.hampel_min_scale,
        sos=sos,
        zi=sps.sosfilt_zi(sos),
    )


def postprocess_spec(run: SavedRun, threshold: float | None = None) -> PostprocessSpec:
    """Alarm rule of the package; ``threshold`` overrides the run's trained threshold."""
    post, fs = run.postprocess_config, run.dataset_config.target_fs
    chosen = float(run.card["threshold"]) if threshold is None else float(threshold)
    probability = min(max(chosen, 1e-7), 1 - 1e-7)
    return PostprocessSpec(
        threshold_probability=probability,
        threshold_logit=math.log(probability / (1 - probability)),
        votes_needed=post.votes_needed,
        votes_window=post.votes_window,
        refractory_ms=round(post.refractory_s * 1000),
        gate_threshold=run.card.get("gate_threshold"),
        stillness_threshold=run.card.get("stillness_threshold"),
        energy_window_samples=round(post.gate_window_s * fs),
        severity_window_samples=round(post.severity_window_s * fs),
        severity_min_samples=round(post.severity_min_s * fs),
    )


def default_model_id(run: SavedRun) -> str:
    name = run.path.name if run.path.parent.resolve() == REGISTRY_DIR.resolve() else run.card["run_id"]
    return re.sub(r"[^A-Za-z0-9._-]", "-", str(name))[:47]


# --------------------------------------------------------------------------------------
# Catalog: what the backend needs to choose a model for a room
# --------------------------------------------------------------------------------------

def capture_session(label: str, stem: str) -> dict | None:
    """Session fields of a capture's metadata, also when it was archived after the run."""
    paths = [RAW_DIR / label / "logs" / stem / f"{stem}.meta.json",
             *sorted(ARCHIVE_DIR.glob(f"*/{label}/logs/{stem}/{stem}.meta.json"))]
    for path in paths:
        if path.is_file():
            try:
                return json.loads(path.read_text(encoding="utf-8-sig")).get("session") or {}
            except (OSError, ValueError, AttributeError):
                return None
    return None


def _point_at(points: list | None, threshold: float) -> dict | None:
    """The cross-validation results at one threshold, from a report's operating points."""
    for point in points or ():
        if isinstance(point, dict) and abs(float(point.get("threshold", -1.0)) - threshold) < 1e-6:
            return {key: point.get(key) for key in CV_KEYS}
    return None


def _setup_name(rooms: dict[str, Room], capture: dict) -> str:
    session = capture_session(str(capture.get("label", "")), str(capture.get("stem", "")))
    if session is None:
        return "unknown"
    try:
        return find_setup(rooms, {**session, "room": current_room_name(str(session.get("room") or ""))})[1].name
    except LookupError:
        return "unknown"


def catalog_details(run: SavedRun, threshold: float, report: dict | None = None,
                    rooms: dict[str, Room] | None = None) -> dict:
    """Where the model was trained and how it did there, for the backend's choice of a model.

    Per training room: its captures, fall captures and captures per setup, a fingerprint of those
    captures, and the cross-validation results on that room's test captures at ``threshold`` (the
    package's). Two models with the same fingerprint for a room were tested on the same captures
    of it, so their results there can be compared. ``report`` and ``rooms`` default to the run's
    training report and ``dataset/rooms.json``.
    """
    card = run.card
    if report is None:
        path = REPORT_DIR / f"{card['run_id']}.json"
        report = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    if rooms is None:
        try:
            rooms = load_rooms()
        except (OSError, ValueError):
            rooms = {}
    train = card.get("train_config") or {}
    # The final model of a distilled run is a student, so its results are the students'.
    results = (report.get("distilled") if train.get("distill") else report) or {}
    by_room = {current_room_name(name): points
               for name, points in (results.get("operating_points_by_room") or {}).items()}

    captures = card.get("training_captures") or []
    per_room: dict[str, dict] = {}
    fingerprints: dict[str, list[str]] = {}
    for capture in captures:
        room = current_room_name(str(capture.get("room") or "unknown"))
        entry = per_room.setdefault(room, {"captures": 0, "fall_captures": 0, "setups": {}})
        entry["captures"] += 1
        entry["fall_captures"] += str(capture.get("label", "")).startswith("fall_")
        setup = _setup_name(rooms, capture)
        entry["setups"][setup] = entry["setups"].get(setup, 0) + 1
        fingerprints.setdefault(room, []).append(f"{capture.get('stem')}:{capture.get('sha1')}")
    if len(per_room) == 1 and not by_room:
        # Reports split the results by room only when there are several.
        by_room = {room: results.get("operating_points") for room in per_room}
    for room, entry in per_room.items():
        entry["data"] = hashlib.sha256("\n".join(sorted(fingerprints[room])).encode()).hexdigest()
        entry["cv"] = _point_at(by_room.get(room), threshold)

    return {
        "version": CATALOG_VERSION,
        "trained": card.get("created"),
        # Git commit of the training code: the runs of one training round share it.
        "code": (card.get("git") or {}).get("commit"),
        "split": card.get("split"),
        "distilled": bool(train.get("distill")),
        "seeds": len(train.get("seeds") or []),
        "threshold": threshold,
        "captures": len(captures),
        "fall_captures": sum(entry["fall_captures"] for entry in per_room.values()),
        "cv": _point_at(results.get("operating_points"), threshold),
        "rooms": per_room,
    }


# --------------------------------------------------------------------------------------
# Checks and evaluation
# --------------------------------------------------------------------------------------

def check_fold(run: SavedRun, engine: FloatEngine, segments: list[np.ndarray], steps: int, hop: int) -> float:
    """Largest logit difference between the folded numpy network and the PyTorch model."""
    import torch

    from .models import stream_logits

    cfg = run.model_config
    needed = cfg.margin + steps * cfg.total_stride + 8 * hop * cfg.total_stride
    segment = next((s for s in segments if s.shape[0] >= needed), None)
    if segment is None:
        return 0.0
    starts = np.arange(0, segment.shape[0] - cfg.margin - steps * cfg.total_stride + 1, hop * cfg.total_stride)
    torch_logits = stream_logits(run.model, torch.from_numpy(segment), starts, steps).numpy()
    numpy_logits = engine.segment_logits(segment, steps, hop)
    return float(np.abs(torch_logits.astype(np.float64) - numpy_logits).max())


def _summary(result: dict) -> dict:
    keys = ("fall_events", "fall_detected", "fall_recall", "false_alarms_total", "false_alarms_per_hour",
            "state_hours", "window_ap", "window_f1", "latency_s", "severity")
    return {key: result.get(key) for key in keys}


def evaluate_quantized(run: SavedRun, dataset: Dataset, engine: IntEngine, threshold: float) -> dict:
    """Event-level metrics of the float (PyTorch) and integer networks on every capture."""
    from .evaluate import evaluate

    windows = build_windows(dataset, run.window_config, run.model_config)
    float_probs = run.predict(dataset, windows, np.ones(len(windows), dtype=bool))
    int_probs = np.zeros(len(windows), dtype=np.float64)
    stride = engine.net.total_stride

    for c in np.unique(windows.capture):
        rows_c = np.flatnonzero(windows.capture == c)
        capture = dataset.captures[c]
        for s in np.unique(windows.segment[rows_c]):
            rows = rows_c[windows.segment[rows_c] == s]
            a, b = (int(v) for v in capture.seg_bounds[s])
            features = engine.front_end(quantize_input(capture.signal[a:b], engine.net.input_scale))[-1]
            int_probs[rows] = sigmoid(engine.logits(features, (windows.start[rows] - a) // stride))

    post, window_s = run.postprocess_config, run.window_config.window_s
    stillness = run.card.get("stillness_threshold")
    return {
        "note": "final model on every current capture, its training captures included: "
                "compare float with int, not with cross-validation",
        "captures": len(dataset.captures),
        "windows": int(len(windows)),
        "window_decision_agreement": float(np.mean((float_probs >= threshold) == (int_probs >= threshold))),
        "float": _summary(evaluate(dataset, windows, float_probs, threshold, post, window_s, stillness)),
        "int": _summary(evaluate(dataset, windows, int_probs, threshold, post, window_s, stillness)),
    }


# --------------------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------------------

def build_package(run: SavedRun, dataset: Dataset, model_id: str | None = None, float_reference: bool = False,
                  evaluate: bool = False, wifi_channel: int | None = None, bandwidth_mhz: int = 0,
                  log: Callable[[str], None] = print, threshold: float | None = None) -> ModelPackage:
    if run.card["model"] != "cnn_gru" or run.model_config.arch != "cnn_gru":
        raise ValueError("only cnn_gru runs can be exported to the receiver")
    if run.dataset_config.normalization != "none":
        raise ValueError("the receiver does not implement trailing_rms normalization")

    fs, stride = run.dataset_config.target_fs, run.model_config.total_stride
    core, hop = run.window_config.samples(fs, stride)
    steps, hop_steps = core // stride, hop // stride

    captures = training_captures(run, dataset)
    calibration = segments_of(captures)
    float_net = fold_network(run.model)
    fold_error = check_fold(run, FloatEngine(float_net), calibration, steps, hop_steps)
    if fold_error > 1e-3:
        raise RuntimeError(f"folded network differs from the PyTorch model by {fold_error:.3g} (logit)")

    log(f"Calibrating on {len(captures)} training captures ({sum(s.shape[0] for s in calibration)} samples)")
    int_net, calibration_report = quantize_network(float_net, calibration, steps, hop_steps)
    post = postprocess_spec(run, threshold)
    log("Comparing integer and float logits")
    comparison = compare_logits(float_net, int_net, calibration, post.threshold_logit)

    metadata = {
        "exporter_version": EXPORTER_VERSION,
        "created": datetime.now().isoformat(timespec="seconds"),
        "run_id": run.card["run_id"],
        "arch": run.card["model"],
        "split": run.card.get("split"),
        "rooms": run.card.get("rooms", []),
        "dataset_key": run.card.get("dataset_key"),
        "git": run.card.get("git"),
        "threshold": post.threshold_probability,
        "trained_threshold": run.card["threshold"],
        "cv": {key: (run.card.get("cv_pooled") or {}).get(key)
               for key in ("fall_events", "fall_recall", "false_alarms_per_hour", "state_hours")},
        "window": {"window_s": run.window_config.window_s, "hop_s": run.window_config.hop_s,
                   "steps": steps, "hop_steps": hop_steps},
        "quantization": {"fold_error": fold_error, **calibration_report, **comparison},
        "catalog": catalog_details(run, post.threshold_probability),
    }
    if evaluate:
        log("Evaluating float and integer networks on every capture")
        metadata["evaluation"] = evaluate_quantized(run, dataset, IntEngine(int_net), post.threshold_probability)

    return ModelPackage(
        model_id=model_id or default_model_id(run),
        input=input_spec(run, captures[0], wifi_channel, bandwidth_mhz),
        filter=filter_spec(run),
        network=int_net,
        postprocess=post,
        float_network=float_net if float_reference else None,
        metadata=metadata,
    )


def describe(package: ModelPackage, data: bytes) -> list[str]:
    spec, net, post = package.input, package.network, package.postprocess
    band = {BAND_ANY: "any", BAND_2G4: "2.4 GHz", BAND_5G: "5 GHz"}[spec.wifi_band]
    layers = ", ".join(f"{layer.out_channels}x(k{layer.kernel},s{layer.stride})" for layer in net.layers)
    lines = [
        f"model_id    {package.model_id}  ({len(data)} bytes, sha256 {sha256_hex(data)}...)",
        f"input       csi_len={spec.csi_len} channels={len(spec.subcarriers)} band={band} "
        f"wifi_channel={spec.wifi_channel} period={spec.sample_period_us} us gap={spec.gap_us} us "
        f"trim={spec.trim_samples}",
        f"filter      hampel h={package.filter.hampel_half_window} band-pass sections={len(package.filter.sos)}",
        f"network     layers {layers}; GRU {net.input_dim}->{net.hidden}; window {net.window_steps} steps, "
        f"hop {net.hop_steps}; float reference {'yes' if package.float_network is not None else 'no'}",
        f"alarm       p>={post.threshold_probability:.4g} (logit {post.threshold_logit:.3f}), "
        f"{post.votes_needed} of {post.votes_window} windows, refractory {post.refractory_ms} ms, "
        f"gate {post.gate_threshold}, stillness {post.stillness_threshold}",
    ]
    quant = package.metadata.get("quantization", {})
    if quant.get("windows"):
        lines.append(f"quantization logit error mean {quant['logit_error_mean']:.4f}, p99 "
                     f"{quant['logit_error_p99']:.4f}, max {quant['logit_error_max']:.4f}; decisions agree "
                     f"{100 * quant['decision_agreement']:.2f}% of {quant['windows']} windows")
    evaluation = package.metadata.get("evaluation")
    if evaluation:
        for name in ("float", "int"):
            result = evaluation[name]
            lines.append(f"{name:5s} recall {result['fall_recall']}  false alarms/h "
                         f"{result['false_alarms_per_hour']}  ({result['fall_detected']}/{result['fall_events']} falls)")
    return lines


# --------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export trained runs as receiver model packages.")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="Write a model package from a run")
    build.add_argument("run", help="Run directory, or run id under models/runs or models/registry")
    build.add_argument("--output", type=Path, help="Package path (default: <run>/model.wsm)")
    build.add_argument("--model-id", help="Identifier reported by the receiver (default: registry name or run id)")
    build.add_argument("--float-reference", action="store_true",
                       help="Include float weights (needed to measure float inference on the device)")
    build.add_argument("--evaluate", action="store_true",
                       help="Compare float and integer recall and false alarms on every capture")
    build.add_argument("--wifi-channel", type=int, help="Channel the model expects (default: from the data)")
    build.add_argument("--bandwidth", type=int, default=0, help="Bandwidth in MHz to check (default: 0, unchecked)")
    build.add_argument("--threshold", type=float,
                       help="Alarm threshold on p(fall) for the package instead of the run's trained threshold")

    inspect = sub.add_parser("inspect", help="Describe a model package")
    inspect.add_argument("package", type=Path)

    args = parser.parse_args(argv)

    if args.command == "inspect":
        data = args.package.read_bytes()
        for line in describe(ModelPackage.from_bytes(data), data):
            print(line)
        return 0

    if args.threshold is not None and not 0 < args.threshold < 1:
        parser.error("--threshold must be in (0, 1)")

    run = load_run(args.run)
    dataset = run_dataset(run, print)
    package = build_package(run, dataset, args.model_id, args.float_reference, args.evaluate,
                            args.wifi_channel, args.bandwidth, threshold=args.threshold)
    data = package.to_bytes()
    target = args.output or run.path / "model.wsm"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    for line in describe(package, data):
        print(line)
    print(f"Package written to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
