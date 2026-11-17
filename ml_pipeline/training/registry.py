"""Run folders, model cards, promotion, and loading saved runs.

A run folder holds ``model.pt`` (network state dict) or ``model.pkl`` (baseline) and
``model_card.json``, which records everything needed to reproduce and to select the
model later: configurations, subcarrier mask, normalization, training captures with
their rooms and people, threshold, metrics, library versions and git commit.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import pickle
import platform
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .config import (PROJECT_DIR, REGISTRY_DIR, RUNS_DIR, AugmentConfig, DatasetConfig, ModelConfig,
                     PostprocessConfig, TrainConfig, WindowConfig)
from .dataset import Dataset, WindowIndex

MODEL_FILES = ("model.pt", "model.pkl")


# --------------------------------------------------------------------------------------
# Provenance (recorded in every model card)
# --------------------------------------------------------------------------------------

def git_commit() -> dict:
    """Current commit and whether the working tree has uncommitted changes."""
    def git(*args):
        try:
            result = subprocess.run(["git", *args], cwd=PROJECT_DIR, capture_output=True, text=True, timeout=10)
            return result.stdout.strip() if result.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            return None

    status = git("status", "--porcelain")

    return {
        "commit": git("rev-parse", "HEAD"),
        "dirty": bool(status) if status is not None else None,
    }


def library_versions() -> dict:
    versions = {"python": platform.python_version()}

    for name in ("numpy", "scipy", "torch", "sklearn"):
        try:
            versions[name] = __import__(name).__version__
        except ImportError:
            versions[name] = None

    return versions


def from_dict(cls, data: dict):
    """Rebuild a frozen config dataclass from JSON (lists back to tuples, nested configs)."""
    names = {field.name for field in dataclasses.fields(cls)}
    kwargs = {}

    for key, value in data.items():
        if key not in names:
            continue                                # Ignore fields removed since the run was saved.

        if key == "augment_config" and isinstance(value, dict):
            value = from_dict(AugmentConfig, value)
        elif isinstance(value, list):
            value = tuple(value)                    # JSON has no tuples.

        kwargs[key] = value

    return cls(**kwargs)


# --------------------------------------------------------------------------------------
# Saving and loading
# --------------------------------------------------------------------------------------

def resolve_run(name: str | Path) -> Path:
    """Accept a path, a run id under models/runs, or a name under models/registry."""
    for candidate in (Path(name), RUNS_DIR / str(name), REGISTRY_DIR / str(name)):
        if (candidate / "model_card.json").is_file():
            return candidate

    raise FileNotFoundError(f"no run named {name!r} (looked in the path, {RUNS_DIR} and {REGISTRY_DIR})")


def save_run(run_dir: Path, card: dict, model: object) -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)

    if card["model"] == "baseline":
        with (run_dir / "model.pkl").open("wb") as target:
            pickle.dump(model, target)
    else:
        import torch
        torch.save(model.state_dict(), run_dir / "model.pt")   # Weights only, not the class.

    (run_dir / "model_card.json").write_text(json.dumps(card, indent=2, default=str), encoding="utf-8")

    return run_dir


@dataclass
class SavedRun:
    """A loaded run: its folder, model card and ready-to-use model."""

    path: Path
    card: dict
    model: object

    @property
    def dataset_config(self) -> DatasetConfig:
        return from_dict(DatasetConfig, self.card["dataset_config"])

    @property
    def window_config(self) -> WindowConfig:
        return from_dict(WindowConfig, self.card["window_config"])

    @property
    def model_config(self) -> ModelConfig:
        return from_dict(ModelConfig, self.card["model_config"])

    @property
    def train_config(self) -> TrainConfig:
        return from_dict(TrainConfig, self.card["train_config"])

    @property
    def postprocess_config(self) -> PostprocessConfig:
        return from_dict(PostprocessConfig, self.card["postprocess"])

    @property
    def channels(self) -> int:
        return int(self.card["channels"])

    def predict(self, dataset: Dataset, windows: WindowIndex, mask: np.ndarray) -> np.ndarray:
        if self.card["model"] == "baseline":
            return self.model.predict(dataset, windows, mask)

        import torch
        from .models import DeviceData, predict_network

        return predict_network(self.model, DeviceData(dataset, torch.device("cpu")), windows, mask)


def load_run(path: str | Path) -> SavedRun:
    run_dir = resolve_run(path)
    card = json.loads((run_dir / "model_card.json").read_text(encoding="utf-8"))

    if card["model"] == "baseline":
        with (run_dir / "model.pkl").open("rb") as source:
            model = pickle.load(source)  # Only load run folders you created yourself.
    else:
        import torch
        from .models import FallDetector

        # Rebuild the architecture from the card, then load the weights into it.
        model = FallDetector(int(card["channels"]), from_dict(ModelConfig, card["model_config"]))
        model.load_state_dict(torch.load(run_dir / "model.pt", map_location="cpu", weights_only=True))
        model.eval()

    return SavedRun(run_dir, card, model)


# --------------------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------------------

def promote(run: str | Path, name: str, force: bool = False) -> Path:
    """Copy a run's model and card to ``models/registry/<name>/`` (committed)."""
    source = resolve_run(run)
    target = REGISTRY_DIR / name

    if target.exists() and not force:
        raise FileExistsError(f"{target} exists; pass --force to replace it")

    target.mkdir(parents=True, exist_ok=True)
    for filename in (*MODEL_FILES, "model_card.json"):
        if (source / filename).is_file():
            shutil.copy2(source / filename, target / filename)

    return target


# --------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manage trained fall-detection runs.")
    sub = parser.add_subparsers(dest="command", required=True)

    prom = sub.add_parser("promote", help="Copy a run to models/registry/<name>")
    prom.add_argument("run")
    prom.add_argument("--name", required=True)
    prom.add_argument("--force", action="store_true")

    sub.add_parser("list", help="List runs and registered models")

    args = parser.parse_args(argv)

    if args.command == "promote":
        print(f"Promoted to {promote(args.run, args.name, args.force)}")
        return 0

    # "list": one line per run with its headline metrics.
    for root in (RUNS_DIR, REGISTRY_DIR):
        for card_path in sorted(root.glob("*/model_card.json")):
            card = json.loads(card_path.read_text(encoding="utf-8"))
            pooled = card.get("cv_pooled") or {}
            print(f"{root.name}/{card_path.parent.name}: {card['model']} split={card.get('split')} "
                  f"rooms={card.get('rooms')} recall={pooled.get('fall_recall')} "
                  f"fa_per_h={pooled.get('false_alarms_per_hour')}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
