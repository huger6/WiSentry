"""Train and evaluate fall detectors with grouped cross-validation.

For every fold:
    inner validation split (grouped by capture)
      -> fit the model
      -> choose the alarm threshold on the validation captures (target event recall),
         unless --threshold fixes it
      -> streaming replay of the held-out captures
      -> event-level metrics

With several seeds, each fold's test captures are also scored with the mean probability
of its seed models (seed ensemble). With ``--distill``, each fold also trains one student
per seed on that mean probability, and the students are evaluated like the seed models.

A final model is then trained on all selected captures (with ``--distill``: its teachers,
then the student) and saved with its model card under ``models/runs/<run_id>/``; the report
goes to ``docs/generated/training/``.
"""
from __future__ import annotations

import argparse
import copy
import math
import time
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from typing import Callable

import numpy as np

from .config import (REPORT_DIR, RUNS_DIR, AugmentConfig, DatasetConfig, ModelConfig, PostprocessConfig,
                     TrainConfig, WindowConfig, config_hash)
from .dataset import Dataset, WindowIndex, build_dataset, build_windows
from .evaluate import (average_precision, capture_seconds, choose_threshold, evaluate, operating_points,
                       operating_points_by_room, pool, pool_by_room, pool_operating_points, seed_spread,
                       write_report)
from .features import BaselineModel, fit_gate, window_peak_energy
from .labels import read_label_catalog
from .registry import git_commit, library_versions, load_run, save_run
from .splits import SPLITS, make_folds, validation_split

MODELS = ("baseline", "cnn_gru", "cnn_tcn")


# --------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------

def capture_mask(windows: WindowIndex, captures: np.ndarray) -> np.ndarray:
    """Boolean mask of the windows that belong to ``captures``."""
    return np.isin(windows.capture, np.asarray(captures))


def channel_stats(dataset: Dataset, captures: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per-channel mean and standard deviation over the given captures (float64 sums)."""
    total = np.zeros(dataset.channels)
    squares = np.zeros(dataset.channels)
    count = 0

    for c in captures:
        data = dataset.captures[c].signal.astype(np.float64)
        total += data.sum(axis=0)
        squares += (data * data).sum(axis=0)
        count += data.shape[0]

    mean = total / max(count, 1)
    variance = np.maximum(squares / max(count, 1) - mean * mean, 0.0)

    return mean, np.sqrt(variance)


def resolve_device(name: str):
    import torch

    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")

    return torch.device(name)


def require_packages(model: str) -> None:
    """Fail early with an install hint instead of an ImportError mid-run."""
    import importlib.util

    needed = ["sklearn"] if model == "baseline" else ["torch"]
    missing = [name for name in needed if importlib.util.find_spec(name) is None]

    if missing:
        raise SystemExit(f"missing {', '.join(missing)}; install the training dependencies:\n"
                         "  python -m pip install torch --index-url https://download.pytorch.org/whl/cu130\n"
                         "  python -m pip install -r ml_pipeline\\requirements-training.txt")


# --------------------------------------------------------------------------------------
# Network training
# --------------------------------------------------------------------------------------

@dataclass
class _BatchSampler:
    """Builds balanced batches: n_pos falls + n_neg non-falls (hard negatives weighted)."""

    positives: np.ndarray
    negatives: np.ndarray               # Window rows, sorted.
    base_weights: np.ndarray            # Confounder weighting, before any mining boost.
    negative_weights: np.ndarray        # Normalized sampling probabilities of `negatives`.
    n_pos: int
    n_neg: int
    rng: np.random.Generator

    def sample(self) -> np.ndarray:
        # Positives with replacement (they are rare); negatives drawn by weight.
        return np.concatenate([
            self.rng.choice(self.positives, self.n_pos),
            self.rng.choice(self.negatives, self.n_neg, p=self.negative_weights),
        ])

    def boost(self, boosted: np.ndarray, weight: float) -> None:
        """Draw the negatives flagged in ``boosted`` ``weight`` times more often (replaces any earlier boost)."""
        weights = self.base_weights * np.where(boosted, weight, 1.0)
        self.negative_weights = weights / weights.sum()


def _make_sampler(windows: WindowIndex, train_mask: np.ndarray, cfg: TrainConfig,
                  rng: np.random.Generator) -> _BatchSampler:
    positives = np.flatnonzero(train_mask & (windows.label == 1))
    negatives = np.flatnonzero(train_mask & (windows.label == 0))
    if not positives.size or not negatives.size:
        raise ValueError("training captures need both fall and non-fall windows")

    n_pos = max(1, round(cfg.batch_size * cfg.positive_fraction))
    n_neg = cfg.batch_size - n_pos

    # Windows around confounder events (sit_abrupt, ...) are drawn more often.
    weights = np.where(windows.hard[negatives], cfg.hard_negative_weight, 1.0)

    return _BatchSampler(positives, negatives, weights, weights / weights.sum(), n_pos, n_neg, rng)


HARD_NEGATIVE_MOMENTS_KEPT = 100        # Strongest mined moments kept per trained model (JSON report).


def fall_capture_windows(dataset: Dataset, windows: WindowIndex) -> np.ndarray:
    """Per window: whether its capture contains a fall event."""
    has_fall = np.asarray([any(event.is_fall for event in capture.events) for capture in dataset.captures],
                          dtype=bool)
    return has_fall[windows.capture]


def mine_hard_negatives(model, data, windows: WindowIndex, sampler: _BatchSampler, cfg: TrainConfig,
                        candidates: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Score the training negatives and boost the hardest ones in ``sampler``.

    ``candidates`` (one flag per entry of ``sampler.negatives``) limits which negatives can be
    mined; all of them by default. Returns the mined window rows and their probabilities.
    """
    from .models import predict_network

    eligible = np.arange(sampler.negatives.size) if candidates is None else np.flatnonzero(candidates)
    boosted = np.zeros(sampler.negatives.size, dtype=bool)
    if not eligible.size:
        sampler.boost(boosted, cfg.mining_weight)
        return np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.float32)

    # predict_network returns the selected rows in index order, the order of sampler.negatives[eligible].
    mask = np.zeros(len(windows), dtype=bool)
    mask[sampler.negatives[eligible]] = True
    probs = predict_network(model, data, windows, mask)

    count = min(probs.size, max(1, int(round(cfg.mining_fraction * probs.size))))
    top = np.argpartition(-probs, count - 1)[:count]
    top = top[probs[top] >= cfg.mining_min_prob]

    boosted[eligible[top]] = True
    sampler.boost(boosted, cfg.mining_weight)

    return sampler.negatives[eligible[top]], probs[top]


class _WeightAverage:
    """Exponential moving average of a network's weights over about ``horizon`` optimizer steps.

    Until ``horizon`` steps have passed it is the plain mean of every step so far, so the random
    initial weights do not linger. Float tensors (weights and BatchNorm statistics) are averaged;
    integer buffers are copied.
    """

    def __init__(self, model, horizon: float):
        import torch

        self.model = copy.deepcopy(model)
        for parameter in self.model.parameters():
            parameter.requires_grad_(False)
        # A deep copy leaves the cuDNN GRU weights in separate blocks, which cuDNN would then
        # compact on every call (with a warning). Put them back in one block, once.
        for module in self.model.modules():
            if isinstance(module, torch.nn.RNNBase):
                module.flatten_parameters()
        self.decay = 1.0 - 1.0 / max(horizon, 1.0)
        self.updates = 0
        # The parameter and buffer objects themselves (keep_vars), not detached views: the in-place
        # updates then follow them even if PyTorch moves their storage (flatten_parameters does).
        self._pairs = list(zip(self.model.state_dict(keep_vars=True).values(),
                               model.state_dict(keep_vars=True).values()))

    def update(self) -> None:
        import torch

        weight = 1.0 - min(self.decay, self.updates / (self.updates + 1))
        with torch.no_grad():
            for average, current in self._pairs:
                if average.is_floating_point():
                    average.lerp_(current, weight)
                else:
                    average.copy_(current)
        self.updates += 1


def mined_moments(dataset: Dataset, windows: WindowIndex, rows: np.ndarray, probs: np.ndarray,
                  merge_s: float = 1.0, limit: int = HARD_NEGATIVE_MOMENTS_KEPT) -> list[dict]:
    """Mined windows grouped into moments per capture, for the report.

    Mined windows whose ends are less than ``merge_s`` apart form one moment, placed at the
    end of its highest-scoring window. Only the ``limit`` strongest moments are kept. Times
    are seconds since the capture start, on the axis of the figures and of the false-alarm table.
    """
    moments = []                        # (probability, capture, window end in µs)

    for c in np.unique(windows.capture[rows]):
        mine = windows.capture[rows] == c
        order = np.argsort(windows.end_time_us[rows[mine]])
        ends, scores = windows.end_time_us[rows[mine]][order], probs[mine][order]

        first = 0
        for i in range(1, ends.size + 1):
            if i == ends.size or ends[i] - ends[i - 1] >= merge_s * 1e6:
                best = first + int(np.argmax(scores[first:i]))
                moments.append((float(scores[best]), int(c), float(ends[best])))
                first = i

    by_capture: dict[int, list[tuple[float, float]]] = {}
    for score, c, end in sorted(moments, reverse=True)[:limit]:
        by_capture.setdefault(c, []).append((capture_seconds(dataset, dataset.captures[c], end), score))

    entries = []
    for c, items in by_capture.items():
        capture = dataset.captures[c]
        items.sort()
        entries.append({"capture": capture.stem, "label": capture.label, "room": capture.room,
                        "times_s": [round(t, 2) for t, _ in items],
                        "probabilities": [round(p, 3) for _, p in items]})

    return entries


def _train_epoch(model, data, windows: WindowIndex, sampler: _BatchSampler, targets, optimizer, scheduler,
                 scaler, steps: int, cfg: TrainConfig, generator, energy_channel: bool, use_amp: bool,
                 device, average: _WeightAverage | None = None, teachers: list | None = None) -> float:
    """One epoch of ``steps`` batches, updating ``average`` after each. Returns the mean training loss.

    With ``teachers``, each batch's target blends the label with the teachers' mean probability
    on the same augmented windows (``cfg.distill_weight``).
    """
    import torch
    import torch.nn.functional as F

    from .augment import augment_batch

    model.train()
    loss_sum = torch.zeros((), device=device)

    for _ in range(steps):
        rows = sampler.sample()

        # Gather the windows from the on-device tensor, then augment them on the device.
        x = data.gather(windows, rows)
        if cfg.augment:
            x = augment_batch(x, cfg.augment_config, generator, energy_channel)

        target = targets[torch.from_numpy(rows).to(device)]
        if teachers:
            # The teachers see exactly the student's input, so their target fits the augmentation.
            with torch.no_grad(), torch.autocast(device_type=device.type, dtype=torch.float16, enabled=use_amp):
                soft = torch.stack([torch.sigmoid(teacher(x).float()) for teacher in teachers]).mean(dim=0)
            target = (1 - cfg.distill_weight) * target + cfg.distill_weight * soft

        with torch.autocast(device_type=device.type, dtype=torch.float16, enabled=use_amp):
            logits = model(x)
        loss = F.binary_cross_entropy_with_logits(logits.float(), target)

        optimizer.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
        scheduler.step()
        if average is not None:
            average.update()

        loss_sum += loss.detach()       # Stays on the device: one host sync per epoch, not per step.

    return float(loss_sum) / steps


def _validation_score(model, data, windows: WindowIndex, val_mask: np.ndarray,
                      train_loss: float) -> tuple[float, float | None]:
    """Early-stopping score: validation PR-AUC, or -train_loss if validation has no falls."""
    from .models import predict_network

    val_labels = windows.label[val_mask]
    scored = val_labels != -1

    if not scored.any() or not (val_labels[scored] == 1).any():
        return -train_loss, None

    probs = predict_network(model, data, windows, val_mask)
    val_ap = average_precision(val_labels[scored] == 1, probs[scored])

    return val_ap, val_ap


def fit_network(dataset: Dataset, windows: WindowIndex, data, train_caps: np.ndarray, val_caps: np.ndarray,
                model_cfg: ModelConfig, cfg: TrainConfig, seed: int, device, init_state: dict | None = None,
                freeze_front: bool = False, log: Callable[[str], None] = print, teachers: list | None = None):
    """Train a FallDetector with balanced batches, on-device augmentation and early stopping.

    With ``teachers`` (trained FallDetectors), the model is a distillation student: see ``_train_epoch``.
    """
    import torch

    from .models import FallDetector

    for teacher in teachers or []:
        teacher.eval()                                  # Fixed BatchNorm statistics, no dropout.

    # --- Reproducibility ---------------------------------------------------------------
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    generator = torch.Generator(device=device)          # Seeds the augmentations.
    generator.manual_seed(seed)

    train_mask = capture_mask(windows, train_caps)
    val_mask = capture_mask(windows, val_caps)
    sampler = _make_sampler(windows, train_mask, cfg, rng)

    # --- Model -------------------------------------------------------------------------
    model = FallDetector(dataset.channels, model_cfg).to(device)
    if init_state is not None:
        model.load_state_dict(init_state)               # Fine-tuning keeps the pre-trained normalization.
    else:
        model.set_normalization(*channel_stats(dataset, train_caps))
    if freeze_front:
        model.freeze_front()

    # --- Optimizer and schedule --------------------------------------------------------
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],
                                  lr=cfg.lr, weight_decay=cfg.weight_decay)

    # One epoch ~ one pass over the negatives, clipped to a sensible range.
    steps = int(np.clip(math.ceil(sampler.negatives.size / sampler.n_neg),
                        cfg.min_steps_per_epoch, cfg.max_steps_per_epoch))
    scheduler = torch.optim.lr_scheduler.OneCycleLR(optimizer, max_lr=cfg.lr, total_steps=cfg.max_epochs * steps)

    # Targets for every window, with label smoothing (1 -> 0.975, 0 -> 0.025 by default).
    targets = torch.from_numpy((windows.label == 1).astype(np.float32)).to(device)
    targets = targets * (1 - cfg.label_smoothing) + 0.5 * cfg.label_smoothing

    use_amp = cfg.amp and device.type == "cuda"
    scaler = torch.amp.GradScaler(device.type, enabled=use_amp)
    energy_channel = dataset.config.normalization == "trailing_rms"

    # The weight average (when on) is the model that is validated, mined with and kept.
    average = _WeightAverage(model, cfg.ema_epochs * steps) if cfg.ema_epochs > 0 else None
    evaluated = average.model if average is not None else model

    # Mining candidates: by default only negatives from captures without a fall.
    candidates = None if cfg.mining_fall_captures else ~fall_capture_windows(dataset, windows)[sampler.negatives]

    # --- Training loop with early stopping ---------------------------------------------
    best_score, best_state, best_epoch, stale = -np.inf, None, 0, 0
    history, seen, train_seconds = [], 0, 0.0
    mined_rows, mined_probs, passes = np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.float32), 0

    for epoch in range(cfg.max_epochs):
        started = time.perf_counter()
        train_loss = _train_epoch(model, data, windows, sampler, targets, optimizer, scheduler, scaler,
                                  steps, cfg, generator, energy_channel, use_amp, device, average, teachers)
        train_seconds += time.perf_counter() - started
        seen += steps * cfg.batch_size

        score, val_ap = _validation_score(evaluated, data, windows, val_mask, train_loss)
        history.append({"epoch": epoch + 1, "train_loss": round(train_loss, 5), "val_ap": val_ap})

        if score > best_score + 1e-6:
            # New best: remember these weights.
            best_score, best_epoch, stale = score, epoch + 1, 0
            best_state = {key: value.detach().clone() for key, value in evaluated.state_dict().items()}
        else:
            stale += 1
            if stale >= cfg.patience:
                break

        # Hard-negative mining: the next epochs draw more often the negatives this model finds hardest.
        if cfg.mining_every and (epoch + 1) % cfg.mining_every == 0 and epoch + 1 < cfg.max_epochs:
            mined_rows, mined_probs = mine_hard_negatives(evaluated, data, windows, sampler, cfg, candidates)
            history[-1]["mined"] = int(mined_rows.size)
            passes += 1

    # --- Restore the best epoch --------------------------------------------------------
    if best_state is None:  # Every score was NaN (diverged); keep the last weights and say so.
        log("    warning: no finite validation score; keeping the final epoch's weights")
        best_state = evaluated.state_dict()
    model.load_state_dict(best_state)
    model.eval()

    throughput = seen / max(train_seconds, 1e-9)
    mining = f"; last mining pass boosted {mined_rows.size} negatives" if passes else ""
    student = f" from {len(teachers)} teachers" if teachers else ""
    log(f"    trained{student} {len(history)} epochs (best {best_epoch}, score {best_score:.4f}), "
        f"{throughput:.0f} windows/s{mining}")

    info = {
        "teachers": len(teachers or []),
        "epochs": len(history),
        "best_epoch": best_epoch,
        "best_score": best_score,
        "steps_per_epoch": steps,
        "train_windows_per_s": throughput,
        "history": history,
        "mining_passes": passes,
        # The negatives boosted by the last mining pass, as capture moments.
        "hard_negatives": mined_moments(dataset, windows, mined_rows, mined_probs),
    }

    return model, info


# --------------------------------------------------------------------------------------
# Model-agnostic fit/predict
# --------------------------------------------------------------------------------------

class Runner:
    """Fits one model type and predicts window probabilities; shared by folds and the final fit."""

    def __init__(self, kind: str, dataset: Dataset, windows: WindowIndex, model_cfg: ModelConfig,
                 train_cfg: TrainConfig, init_state: dict | None, freeze_front: bool, log):
        self.kind = kind
        self.dataset = dataset
        self.windows = windows
        self.model_cfg = model_cfg
        self.train_cfg = train_cfg
        self.init_state = init_state
        self.freeze_front = freeze_front
        self.log = log
        self.data = None
        self.device = None

        # Networks: move the whole dataset to the device once, reused by every fold.
        if kind != "baseline":
            from .models import DeviceData

            self.device = resolve_device(train_cfg.device)
            self.data = DeviceData(dataset, self.device)
            log(f"Training device: {self.device}; dataset tensor {tuple(self.data.tensor.shape)} float16")

    def fit(self, train_caps: np.ndarray, val_caps: np.ndarray, seed: int, teachers: list | None = None):
        if self.kind == "baseline":
            mask = capture_mask(self.windows, train_caps)
            model = BaselineModel.fit(self.dataset, self.windows, mask, seed, self.train_cfg.hard_negative_weight)
            return model, {}

        return fit_network(self.dataset, self.windows, self.data, train_caps, val_caps, self.model_cfg,
                           self.train_cfg, seed, self.device, self.init_state, self.freeze_front, self.log,
                           teachers)

    def predict(self, model, mask: np.ndarray) -> np.ndarray:
        if not mask.any():
            return np.zeros(0, dtype=np.float32)

        if self.kind == "baseline":
            return model.predict(self.dataset, self.windows, mask)

        from .models import predict_network
        return predict_network(model, self.data, self.windows, mask)


# --------------------------------------------------------------------------------------
# Run steps
# --------------------------------------------------------------------------------------

def _resolve_configs(args: argparse.Namespace, init):
    """Configurations from the CLI, or from the initial run when fine-tuning."""
    if init is not None:
        # Fine-tuning must reuse the original preprocessing, windows and architecture.
        dataset_cfg, window_cfg, model_cfg = init.dataset_config, init.window_config, init.model_config
        args.model = init.card["model"]
    else:
        dataset_cfg = DatasetConfig(band=args.band, normalization=args.normalization)
        window_cfg = WindowConfig(window_s=args.window_s, hop_s=args.hop_s)
        # The baseline has no architecture, but uses the CnnGru margin so both models
        # see identical windows.
        model_cfg = ModelConfig(arch=args.model if args.model != "baseline" else "cnn_gru")

    train_cfg = TrainConfig(max_epochs=args.epochs, patience=args.patience, seeds=tuple(args.seeds),
                            augment=not args.no_augment, amp=args.amp, device=args.device,
                            mining_every=args.mining_every, ema_epochs=args.ema_epochs,
                            distill=args.distill, distill_weight=args.distill_weight)
    augment_cfg = replace(train_cfg.augment_config, time_stretch=args.time_stretch,
                          global_gain_sigma=args.gain_sigma, noise_fraction=args.noise_fraction)
    train_cfg = replace(train_cfg, augment_config=augment_cfg)

    return dataset_cfg, window_cfg, model_cfg, train_cfg


def _select_captures(dataset: Dataset, rooms: list[str] | None,
                     exclude_labels: list[str] | None = None) -> np.ndarray:
    """The captures recorded in ``rooms`` (all rooms if None), minus those labeled ``exclude_labels``.

    Excluded captures are left out of training and of evaluation.
    """
    unknown = sorted(set(exclude_labels or []) - {c.label for c in dataset.captures})
    if unknown:
        raise ValueError(f"no captures labeled {unknown}")

    selected = np.asarray([i for i, c in enumerate(dataset.captures)
                           if (not rooms or c.room in set(rooms)) and c.label not in set(exclude_labels or [])],
                          dtype=np.int64)
    if not selected.size:
        raise ValueError(f"no captures left in rooms {rooms or 'all'} after excluding {exclude_labels or []}")

    return selected


def _short_capture_warnings(dataset: Dataset, windows: WindowIndex, pool_caps: np.ndarray) -> list[str]:
    """Captures too short to produce a single window cannot be evaluated: say so."""
    windowed = set(np.unique(windows.capture).tolist())
    warnings = []

    for c in pool_caps:
        if int(c) not in windowed:
            capture = dataset.captures[c]
            warnings.append(f"{capture.stem}: shorter than one window ({capture.duration_s:.1f} s); "
                            f"not evaluated ({len(capture.events)} event(s) ignored)")

    return warnings


def _apply_gate(probs: np.ndarray, peak: np.ndarray, gate: float | None, enabled: bool):
    """Zero the probability of windows the motion gate keeps closed. Returns (probs, open fraction)."""
    if not enabled or gate is None:
        return probs, None

    is_open = peak >= gate
    open_fraction = float(is_open.mean()) if is_open.size else None

    return np.where(is_open, probs, 0.0), open_fraction


def _run_fold(fold, seed: int, args, dataset: Dataset, windows: WindowIndex, runner: Runner, peak: np.ndarray,
              train_cfg: TrainConfig, post_cfg: PostprocessConfig, window_s: float, log,
              teachers: list | None = None) -> tuple[dict, np.ndarray, object]:
    """Train on one fold, choose the threshold on validation, evaluate on the test captures.

    With ``teachers`` the model is a distillation student. Returns the fold record, the test
    window probabilities (for the seed ensemble) and the trained model (a teacher for students).
    """
    # 1. Inner validation split (the sanity split validates on its own training data).
    if args.split == "self":
        inner, val = fold.train, fold.train
    else:
        inner, val = validation_split(dataset, fold.train, train_cfg.validation_fraction, seed)

    # 2. Train (raises ValueError when the fold has no falls to learn from).
    model, info = runner.fit(inner, val, seed, teachers)

    inner_mask = capture_mask(windows, inner)
    val_mask = capture_mask(windows, val)
    test_mask = capture_mask(windows, fold.test)

    # 3. Gate/stillness threshold from the training windows only.
    gate = fit_gate(peak[inner_mask], windows.label[inner_mask], post_cfg.gate_recall, post_cfg.gate_margin)

    # 4. Predict validation and test windows (optionally gated).
    val_probs, _ = _apply_gate(runner.predict(model, val_mask), peak[val_mask], gate, args.gate)
    test_probs, gate_open = _apply_gate(runner.predict(model, test_mask), peak[test_mask], gate, args.gate)

    # 5. Threshold on validation, metrics on test.
    threshold = choose_threshold(dataset, windows.subset(val_mask), val_probs, post_cfg, window_s)
    result = evaluate(dataset, windows.subset(test_mask), test_probs, threshold, post_cfg, window_s, gate)
    curve = operating_points(dataset, windows.subset(test_mask), test_probs, post_cfg, window_s)
    room_curves = operating_points_by_room(dataset, windows.subset(test_mask), test_probs, post_cfg, window_s)

    log(f"    recall {result['fall_recall']} ({result['fall_detected']}/{result['fall_events']}), "
        f"FA/h {result['false_alarms_per_hour']}, window AP {result['window_ap']}")

    record = {
        "fold": fold.name,
        "seed": seed,
        "test_captures": [dataset.captures[c].stem for c in fold.test],
        "gate_threshold": gate,
        "gate_open_fraction": gate_open,
        "result": result,
        "operating_points": curve,
        "operating_points_by_room": room_curves,
        "training": info,
    }
    if teachers:
        record["distilled"] = True

    return record, test_probs, model


STUDENT_SEED_OFFSET = 1000      # Students train with their seed + this, so they differ from their teachers.


def _pool_records(records: list[dict], dataset: Dataset) -> tuple[dict, list[dict], dict]:
    """Pooled results, operating points and per-room operating points of fold records."""
    pooled = pool([record["result"] for record in records])
    tested = {stem for record in records for stem in record["test_captures"]}
    pooled["state_hours_distinct"] = sum(c.duration_s for c in dataset.captures
                                         if c.kind == "state" and c.stem in tested) / 3600
    pooled["seed_spread"] = seed_spread(records)
    curve = pool_operating_points([record["operating_points"] for record in records])
    by_room = pool_by_room([record["operating_points_by_room"] for record in records])

    return pooled, curve, by_room


def _seed_ensemble(fold_probs: dict, dataset: Dataset, windows: WindowIndex, post_cfg: PostprocessConfig,
                   window_s: float) -> dict | None:
    """Score each fold's test captures with the mean probability of its seed models.

    ``fold_probs`` maps a fold name to (fold, [test probabilities per seed]). Folds with a
    single trained seed are left out. Returns None when no fold has two seeds.
    """
    folds, curves, room_curves = [], [], []

    for name, (fold, probs) in fold_probs.items():
        if len(probs) < 2:
            continue

        # Every seed scores the same test windows in the same order, so the mean is per window.
        test = windows.subset(capture_mask(windows, fold.test))
        mean = np.mean(probs, axis=0)
        labeled = test.label != -1

        curves.append(operating_points(dataset, test, mean, post_cfg, window_s))
        room_curves.append(operating_points_by_room(dataset, test, mean, post_cfg, window_s))
        folds.append({"fold": name, "seeds": len(probs),
                      "window_ap": average_precision(test.label[labeled] == 1, mean[labeled])})

    if not curves:
        return None

    return {"folds": folds, "operating_points": pool_operating_points(curves),
            "operating_points_by_room": pool_by_room(room_curves)}


def _train_final(args, dataset: Dataset, windows: WindowIndex, runner: Runner, peak: np.ndarray,
                 pool_caps: np.ndarray, train_cfg: TrainConfig, post_cfg: PostprocessConfig, window_s: float,
                 log: Callable[[str], None] = print):
    """Final model on all selected captures. Returns (model, info, threshold, stillness).

    With distillation, one teacher per seed is trained on the same captures first, and the
    final model is their student.
    """
    def split(seed: int):
        if args.split == "self":
            return pool_caps, pool_caps
        return validation_split(dataset, pool_caps, train_cfg.validation_fraction, seed)

    teachers, teacher_info = [], []
    if train_cfg.distill:
        for teacher_seed in train_cfg.seeds:
            log(f"  teacher, seed {teacher_seed}")
            teacher, info = runner.fit(*split(teacher_seed), teacher_seed)
            teachers.append(teacher)
            teacher_info.append({"seed": teacher_seed, "epochs": info["epochs"], "best_epoch": info["best_epoch"],
                                 "best_score": info["best_score"]})
        seed = train_cfg.seeds[0] + STUDENT_SEED_OFFSET
        log(f"  student, seed {seed}")
    else:
        seed = train_cfg.seeds[0]

    inner, val = split(seed)
    model, info = runner.fit(inner, val, seed, teachers or None)
    if teachers:
        info["teacher_models"] = teacher_info

    inner_mask = capture_mask(windows, inner)
    val_mask = capture_mask(windows, val)

    stillness = fit_gate(peak[inner_mask], windows.label[inner_mask], post_cfg.gate_recall, post_cfg.gate_margin)
    val_probs, _ = _apply_gate(runner.predict(model, val_mask), peak[val_mask], stillness, args.gate)
    threshold = choose_threshold(dataset, windows.subset(val_mask), val_probs, post_cfg, window_s)

    return model, info, threshold, stillness


def _measure_cost(args, model, windows: WindowIndex, info: dict) -> dict:
    """Parameters, MACs, per-hop latency and throughput (networks only)."""
    if args.model == "baseline":
        return {}

    from .models import count_cost, hop_latency_ms

    cost = count_cost(model, windows.input_length)
    cost["hop_latency_ms"] = hop_latency_ms(model, windows.margin, windows.hop, windows.core // windows.stride)
    cost["train_windows_per_s"] = info.get("train_windows_per_s")

    return cost


def _build_card(run_id: str, created: datetime, args, init, dataset: Dataset, captures_used: list,
                configs: dict, threshold: float, stillness: float | None, pooled: dict, cost: dict,
                final_model) -> dict:
    """Model card: everything needed to reproduce the run and to select the model later."""
    catalog = read_label_catalog()

    card = {
        "run_id": run_id,
        "created": created.isoformat(timespec="seconds"),
        "model": args.model,
        "split": args.split,

        # Input definition.
        "channels": dataset.channels,
        "subcarriers": dataset.subcarriers,
        "dataset_key": dataset.key,
        **configs,

        # Decision rule.
        "threshold": threshold,
        "gate_threshold": stillness if args.gate else None,
        "stillness_threshold": stillness,
        "fall_labels": list(catalog.fall_labels),
        "normalization": None,

        # Training data (rooms drive room-aware model selection).
        "training_captures": [{"stem": c.stem, "label": c.label, "sha1": c.sha1, "room": c.room}
                              for c in captures_used],
        "rooms": sorted({c.room for c in captures_used if c.room}),
        "excluded_labels": sorted(args.exclude_labels or []),
        "init_from": str(init.path) if init is not None else None,
        "freeze_front": args.freeze_front,

        # Results and provenance.
        "cv_pooled": pooled,
        "cost": cost,
        "versions": library_versions(),
        "git": git_commit(),
    }

    if args.model != "baseline":
        card["normalization"] = {
            "mean": final_model.front.mean.cpu().tolist(),
            "std": final_model.front.std.cpu().tolist(),
        }

    return card


# --------------------------------------------------------------------------------------
# Main entry point
# --------------------------------------------------------------------------------------

def run(args: argparse.Namespace, log: Callable[[str], None] = print) -> dict:
    """Full run: dataset -> cross-validation -> final model -> model card -> report."""
    require_packages("cnn_gru" if args.init_from else args.model)

    # --- Configuration -----------------------------------------------------------------
    init = load_run(args.init_from) if args.init_from else None
    if init is not None and init.card["model"] == "baseline":
        raise ValueError("--init-from requires a network run")

    dataset_cfg, window_cfg, model_cfg, train_cfg = _resolve_configs(args, init)
    post_cfg = replace(PostprocessConfig(), target_recall=args.target_recall, fixed_threshold=args.threshold)

    # --- Data --------------------------------------------------------------------------
    dataset = build_dataset(dataset_cfg, log=log)
    if init is not None and dataset.subcarriers != init.card["subcarriers"]:
        raise ValueError("the dataset's global subcarrier mask differs from the initial run's mask")

    windows = build_windows(dataset, window_cfg, model_cfg)
    window_s = windows.core / dataset_cfg.target_fs
    pool_caps = _select_captures(dataset, args.rooms, args.exclude_labels)
    folds = make_folds(dataset, args.split, args.folds, train_cfg.seeds[0], pool_caps)
    log(f"{len(windows)} windows ({int(np.sum(windows.label == 1))} fall); {len(folds)} fold(s); model {args.model}")

    # Motion energy per window: computed once, used by the gate and the severity check.
    peak = window_peak_energy(dataset, windows, post_cfg.gate_window_s)

    init_state = init.model.state_dict() if init is not None else None
    runner = Runner(args.model, dataset, windows, model_cfg, train_cfg, init_state, args.freeze_front, log)

    warnings = list(dataset.warnings) + _short_capture_warnings(dataset, windows, pool_caps)

    # --- Cross-validation --------------------------------------------------------------
    records, student_records = [], []
    fold_probs: dict[str, tuple] = {}      # Fold name -> (fold, test probabilities per seed).
    for fold in folds:
        teachers = []
        for seed in train_cfg.seeds:
            log(f"  {fold.name}, seed {seed}: {fold.train.size} train / {fold.test.size} test captures")
            try:
                record, test_probs, model = _run_fold(fold, seed, args, dataset, windows, runner, peak,
                                                      train_cfg, post_cfg, window_s, log)
                records.append(record)
                fold_probs.setdefault(fold.name, (fold, []))[1].append(test_probs)
                if train_cfg.distill:
                    teachers.append(model)
            except ValueError as exc:
                warnings.append(f"{fold.name} seed {seed}: skipped ({exc})")
                log(f"    skipped: {exc}")

        # Distillation: one student per seed learns from this fold's seed models.
        for seed in train_cfg.seeds if teachers else ():
            student_seed = seed + STUDENT_SEED_OFFSET
            log(f"  {fold.name}, student {student_seed} of {len(teachers)} teachers")
            try:
                record, _, _ = _run_fold(fold, student_seed, args, dataset, windows, runner, peak,
                                         train_cfg, post_cfg, window_s, log, teachers)
                student_records.append(record)
            except ValueError as exc:
                warnings.append(f"{fold.name} student {student_seed}: skipped ({exc})")
                log(f"    skipped: {exc}")

    if not records:
        raise RuntimeError("no fold could be trained; see warnings: " + "; ".join(warnings))
    pooled, curve, by_room = _pool_records(records, dataset)
    ensemble = _seed_ensemble(fold_probs, dataset, windows, post_cfg, window_s)

    distilled = None
    if student_records:
        student_pooled, student_curve, student_by_room = _pool_records(student_records, dataset)
        distilled = {
            "weight": train_cfg.distill_weight,
            "teachers": len(train_cfg.seeds),
            "pooled": student_pooled,
            "operating_points": student_curve,
            "operating_points_by_room": student_by_room if len(student_by_room) > 1 else None,
            "folds": student_records,
        }

    # --- Final model -------------------------------------------------------------------
    log("Training final model on all selected captures")
    final_model, final_info, threshold, stillness = _train_final(
        args, dataset, windows, runner, peak, pool_caps, train_cfg, post_cfg, window_s, log)
    cost = _measure_cost(args, final_model, windows, final_info)

    # --- Save the run and the report ---------------------------------------------------
    created = datetime.now()
    # Excluded labels join the hash only when used, so runs without them keep their earlier ids.
    selection = [args.rooms] + ([sorted(args.exclude_labels)] if args.exclude_labels else [])
    config_id = config_hash([asdict(dataset_cfg), asdict(window_cfg), asdict(model_cfg), *selection])[:6]
    run_id = f"{created:%Y%m%d_%H%M%S}_{args.model}_{args.split}_{config_id}"

    captures_used = [dataset.captures[c] for c in pool_caps]
    configs = {
        "dataset_config": asdict(dataset_cfg),
        "window_config": asdict(window_cfg),
        "model_config": asdict(model_cfg),
        "train_config": asdict(train_cfg),
        "postprocess": asdict(post_cfg),
    }

    # The card describes the saved model: with distillation, a student.
    card_pooled = distilled["pooled"] if distilled else pooled
    card = _build_card(run_id, created, args, init, dataset, captures_used, configs,
                       threshold, stillness, card_pooled, cost, final_model)
    run_dir = save_run(RUNS_DIR / run_id, card, final_model)

    payload = {
        "run_id": run_id,
        "model": args.model,
        "split": args.split,
        "seeds": list(train_cfg.seeds),
        "dataset": {
            "key": dataset.key,
            "config": asdict(dataset_cfg),
            "captures": len(captures_used),
            "fall_events": sum(e.is_fall for c in captures_used for e in c.events),
            "summary": dataset.summary(),
        },
        "window": asdict(window_cfg),
        "model_config": asdict(model_cfg),
        "train_config": asdict(train_cfg),
        "postprocess": asdict(post_cfg),
        "gate": args.gate,
        "rooms": args.rooms,
        "exclude_labels": args.exclude_labels,
        "init_from": card["init_from"],
        "folds": records,
        "pooled": pooled,
        "operating_points": curve,
        "operating_points_by_room": by_room if len(by_room) > 1 else None,   # A single room repeats the pooled table.
        "ensemble": ensemble,
        "distilled": distilled,
        "cost": cost,
        "final": {
            "threshold": threshold,
            "stillness_threshold": stillness,
            "training": final_info,
            "run_dir": str(run_dir),
        },
        "warnings": warnings,
        "versions": card["versions"],
        "git": card["git"],
    }

    report = write_report(run_id, payload, REPORT_DIR)
    log(f"Run saved to {run_dir}; report {report}")

    return payload


# --------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    defaults_window, defaults_train = WindowConfig(), TrainConfig()
    parser = argparse.ArgumentParser(description="Train and evaluate a fall detector with grouped cross-validation.")

    # What to train and how to split.
    parser.add_argument("--model", choices=MODELS, default="cnn_gru")
    parser.add_argument("--split", choices=SPLITS, default="capture",
                        help="capture: stratified k-fold over captures; room: leave one room out; self: sanity only")
    parser.add_argument("--folds", type=int, default=5)

    # Data and windows.
    parser.add_argument("--band", default=DatasetConfig.band, help="movement (0.5-20 Hz) or wideband (0.3-45 Hz)")
    parser.add_argument("--normalization", default=DatasetConfig.normalization, help="none or trailing_rms")
    parser.add_argument("--window-s", type=float, default=defaults_window.window_s)
    parser.add_argument("--hop-s", type=float, default=defaults_window.hop_s)

    # Training.
    parser.add_argument("--seeds", type=int, nargs="+", default=list(defaults_train.seeds))
    parser.add_argument("--epochs", type=int, default=defaults_train.max_epochs)
    parser.add_argument("--patience", type=int, default=defaults_train.patience)
    parser.add_argument("--device", default="auto", help="auto, cpu or cuda")
    parser.add_argument("--amp", action="store_true", help="float16 autocast on CUDA (kept only if it helps)")
    parser.add_argument("--no-augment", action="store_true")
    parser.add_argument("--time-stretch", type=float, default=0.0, help="e.g. 0.1 for +/-10%% stretch")
    parser.add_argument("--gain-sigma", type=float, default=AugmentConfig.global_gain_sigma, metavar="SIGMA",
                        help="Spread of the random log-normal gain applied to each training window, so that a "
                             "window's overall level says little about a fall (networks). 0.7 covers about "
                             "1/4x to 4x (default %(default)s)")
    parser.add_argument("--noise-fraction", type=float, default=AugmentConfig.noise_fraction, metavar="F",
                        help="Gaussian noise added to each training window, relative to the window's RMS; larger "
                             "values make strong falls look more like weak ones (networks; default %(default)s)")
    parser.add_argument("--mining-every", type=int, default=defaults_train.mining_every, metavar="EPOCHS",
                        help="Epochs between hard-negative mining passes (networks); 0 disables (default %(default)s)")
    parser.add_argument("--ema-epochs", type=float, default=defaults_train.ema_epochs, metavar="EPOCHS",
                        help="Horizon of the weight moving average (networks); 0 disables (default %(default)s)")
    parser.add_argument("--distill", action="store_true",
                        help="Also train one student per seed on the mean probability of each fold's seed models; "
                             "the final model is a student (networks; about twice the training time)")
    parser.add_argument("--distill-weight", type=float, default=defaults_train.distill_weight, metavar="W",
                        help="Share of the student's target taken from the teachers, the rest from the labels "
                             "(default %(default)s)")
    parser.add_argument("--gate", action="store_true", help="Run the classifier only when the motion gate is open")

    # Alarm threshold: chosen on validation for a target event recall, or fixed.
    decision = parser.add_mutually_exclusive_group()
    decision.add_argument("--target-recall", type=float, default=PostprocessConfig.target_recall,
                          help="Highest threshold reaching this event recall on validation (default %(default)s)")
    decision.add_argument("--threshold", type=float,
                          help="Fixed alarm threshold on p(fall), used in every fold and in the final model")

    # Fine-tuning and room selection.
    parser.add_argument("--init-from", help="Fine-tune from a saved network run (id or path)")
    parser.add_argument("--freeze-front", action="store_true", help="With --init-from: train only the temporal head")
    parser.add_argument("--rooms", nargs="+", help="Restrict captures to these rooms (session metadata)")
    parser.add_argument("--exclude-labels", nargs="+", metavar="LABEL",
                        help="Leave captures with these labels out of training and evaluation")

    args = parser.parse_args(argv)
    if args.freeze_front and not args.init_from:
        parser.error("--freeze-front requires --init-from")
    if not 0 < args.target_recall <= 1:
        parser.error("--target-recall must be in (0, 1]")
    if args.threshold is not None and not 0 < args.threshold < 1:
        parser.error("--threshold must be in (0, 1)")
    if args.mining_every < 0:
        parser.error("--mining-every must be 0 (off) or a number of epochs")
    if args.ema_epochs < 0:
        parser.error("--ema-epochs must be 0 (off) or a number of epochs")
    if args.distill and args.model == "baseline" and not args.init_from:
        parser.error("--distill trains networks; it does not apply to the baseline")
    if not 0 < args.distill_weight <= 1:
        parser.error("--distill-weight must be in (0, 1]")
    if args.time_stretch < 0:
        parser.error("--time-stretch must be 0 (off) or a positive fraction")
    if args.gain_sigma < 0:
        parser.error("--gain-sigma must be 0 or more")
    if args.noise_fraction < 0:
        parser.error("--noise-fraction must be 0 (off) or more")

    return args


def main(argv: list[str] | None = None) -> int:
    run(parse_args(argv))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
