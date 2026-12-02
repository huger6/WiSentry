"""Configuration presets for the fall-detection training stack.

Everything that changes the cached signal lives in ``DatasetConfig`` and is part of
the cache key. Window, model, training and post-processing settings are cheap to
change without rebuilding the cache.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ml_pipeline.preprocessing.config import BandConfig


# --------------------------------------------------------------------------------------
# Project paths
# --------------------------------------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_DIR / "dataset" / "raw"
CACHE_DIR = PROJECT_DIR / "dataset" / "cache"
LABELS_FILE = PROJECT_DIR / "dataset" / "labels.md"
RUNS_DIR = PROJECT_DIR / "models" / "runs"            # Every training run (gitignored).
REGISTRY_DIR = PROJECT_DIR / "models" / "registry"    # Promoted runs (committed).
REPORT_DIR = PROJECT_DIR / "docs" / "generated" / "training"


# --------------------------------------------------------------------------------------
# Fixed signal-processing options
# --------------------------------------------------------------------------------------

# Band-pass presets applied before the model sees the signal.
#   "movement" matches preprocessing/config.py (0.5-20 Hz).
#   "wideband" keeps faster fall dynamics: torso speeds of 2-3 m/s modulate 5 GHz CSI
#   amplitude well above 20 Hz, which "movement" would remove.
BAND_PRESETS: dict[str, BandConfig] = {
    "movement": BandConfig(0.5, 20.0),
    "wideband": BandConfig(0.3, 45.0),
}

# "trailing_rms" divides the signal by its recent energy (removes gain differences)
# and appends log(RMS) as an extra channel so the energy level is not lost.
NORMALIZATIONS = ("none", "trailing_rms")


def config_hash(value: object, length: int = 10) -> str:
    """Short, stable fingerprint of any JSON-serializable configuration.

    Keys are sorted so the same configuration always produces the same hash. Used to
    name cache folders and runs, so different settings never share cached results.
    """
    payload = json.dumps(value, sort_keys=True, default=str).encode("utf-8")

    return hashlib.sha1(payload).hexdigest()[:length]


# --------------------------------------------------------------------------------------
# Dataset (part of the cache key)
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class DatasetConfig:
    """How raw CSV captures become the uniformly sampled, filtered training signal."""

    band: str = "movement"
    target_fs: float = 100.0              # Uniform grid every capture is resampled onto.
    fs_tolerance: float = 0.05            # Report captures whose fs differs by more than this fraction.

    # Timestamp segmentation (gaps split a capture into independent segments).
    segment_gap_factor: float = 5.0       # Same default as preprocessing's segment split.
    min_segment_s: float = 2.0            # Shorter segments are dropped after trimming.
    transient_s: float = 1.0              # Causal band-pass start-up removed from each segment.

    # Hampel outlier filter (same parameters as preprocessing).
    hampel_window: int = 7
    hampel_sigmas: float = 3.0
    hampel_min_scale: float = 1.0

    # Optional causal energy normalization.
    normalization: str = "none"           # "trailing_rms" adds a log-RMS channel.
    rms_window_s: float = 2.0

    # Marker alignment: F9 may be pressed mid-fall, late or early, so the motion-energy
    # peak is searched in [marker - before, marker + after].
    marker_before_s: float = 2.0
    marker_after_s: float = 3.0
    energy_window_s: float = 0.5          # Motion-energy window used for the search.

    max_discarded_fraction: float = 0.10  # Reject captures with more malformed rows than this.

    def __post_init__(self) -> None:
        if self.band not in BAND_PRESETS:
            raise ValueError(f"unknown band preset {self.band!r}; choose from {sorted(BAND_PRESETS)}")

        if self.normalization not in NORMALIZATIONS:
            raise ValueError(f"unknown normalization {self.normalization!r}; choose from {NORMALIZATIONS}")

        if BAND_PRESETS[self.band].high_hz >= self.target_fs / 2:
            raise ValueError("band upper edge must be below the Nyquist frequency")

    @property
    def band_config(self) -> BandConfig:
        return BAND_PRESETS[self.band]

    def key(self) -> str:
        """Cache-folder key: changes whenever any field changes."""
        return config_hash(asdict(self))


# --------------------------------------------------------------------------------------
# Model architecture
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class ModelConfig:
    """Network shape. The front end is shared; ``arch`` selects the temporal head."""

    arch: str = "cnn_gru"                 # "cnn_gru" or "cnn_tcn".

    # Front end: 1x1 subcarrier mixing followed by strided causal convolutions.
    mix_channels: int = 16                # Learned PCA-like projection of the subcarriers.
    conv_channels: tuple[int, ...] = (32, 32)
    kernels: tuple[int, ...] = (7, 5)
    strides: tuple[int, ...] = (2, 2)

    # Temporal heads.
    gru_hidden: int = 48
    tcn_channels: int = 32
    tcn_dilations: tuple[int, ...] = (1, 2, 4, 8, 16, 32)  # Receptive field 127 steps > a 4 s window.
    tcn_kernel: int = 3

    dropout: float = 0.25

    def __post_init__(self) -> None:
        if self.arch not in ("cnn_gru", "cnn_tcn"):
            raise ValueError(f"unknown architecture {self.arch!r}")

        if not len(self.conv_channels) == len(self.kernels) == len(self.strides):
            raise ValueError("conv_channels, kernels and strides must have the same length")

    @property
    def total_stride(self) -> int:
        """Input samples between consecutive front-end outputs (4 by default)."""
        return math.prod(self.strides)

    @property
    def receptive_field(self) -> int:
        """Input samples behind one front-end output (unpadded causal convolutions).

        Each layer widens the field by (kernel - 1) times the stride accumulated so far.
        Default: 1 + (7 - 1) * 1 + (5 - 1) * 2 = 15 samples.
        """
        field_size, jump = 1, 1

        for kernel, stride in zip(self.kernels, self.strides):
            field_size += (kernel - 1) * jump
            jump *= stride

        return field_size

    @property
    def margin(self) -> int:
        """Extra past samples prepended to each window so outputs cover the full window.

        Default: 15 - 4 = 11, so a 400-sample window becomes a 411-sample input that
        yields exactly 400 / 4 = 100 front-end steps.
        """
        return self.receptive_field - self.total_stride


# --------------------------------------------------------------------------------------
# Windows and labels
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class WindowConfig:
    """Window length, hop, and where a fall must lie for the window to be positive."""

    window_s: float = 4.0
    hop_s: float = 0.25

    # A window is a fall window when the event lies in [start + after_start, end - before_end].
    positive_after_start_s: float = 0.5
    positive_before_end_s: float = 1.0
    # A window that ends less than this before a fall is ignored, not negative: the event is
    # the impact peak, and the descent before it may already be inside the window.
    ignore_before_fall_s: float = 1.5
    # Likewise for a window that starts less than this after a fall: it still holds the end of
    # the fall, and an alarm at its end detects the fall (PostprocessConfig.match_after_s).
    ignore_after_fall_s: float = 1.0

    def samples(self, fs: float, stride: int) -> tuple[int, int]:
        """Window and hop lengths in samples, rounded to multiples of the model stride.

        Stride alignment keeps cached streaming features identical to window features
        (0.25 s at 100 Hz becomes 24 samples, not 25).
        """
        window = max(stride, int(round(self.window_s * fs / stride)) * stride)
        hop = max(stride, int(round(self.hop_s * fs / stride)) * stride)

        return window, hop


# --------------------------------------------------------------------------------------
# Training
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class AugmentConfig:
    """Random variations applied to every training batch (network only)."""

    global_gain_sigma: float = 0.2        # Log-normal gain shared by all subcarriers.
    subcarrier_gain_sigma: float = 0.15   # Log-normal gain per subcarrier.
    noise_fraction: float = 0.05          # Gaussian noise relative to the window RMS.
    max_mask_fraction: float = 0.10       # Up to this fraction of subcarriers zeroed.
    time_stretch: float = 0.0             # e.g. 0.1 for +/-10 %; 0 disables.


@dataclass(frozen=True)
class TrainConfig:
    """Optimizer, batch composition, early stopping and run options."""

    # Optimizer (AdamW + OneCycle schedule).
    lr: float = 3e-3
    weight_decay: float = 1e-2

    # Batches and epochs.
    batch_size: int = 256
    max_epochs: int = 60
    patience: int = 10                    # Epochs without improvement before early stopping.
    min_steps_per_epoch: int = 20
    max_steps_per_epoch: int = 400

    # Class balance: falls are rare, so batches are composed explicitly.
    positive_fraction: float = 0.25       # 1 positive : 3 negatives per batch.
    hard_negative_weight: float = 3.0     # Sampling weight of windows around non-fall events.
    label_smoothing: float = 0.05

    # Hard-negative mining (networks only). Every `mining_every` epochs the model scores the
    # training negatives; the hardest ones (the top `mining_fraction`, with p(fall) at least
    # `mining_min_prob`) are drawn `mining_weight` times more often until the next pass.
    mining_every: int = 2                 # Epochs between passes; 0 disables mining.
    mining_fraction: float = 0.02
    mining_min_prob: float = 0.5
    mining_weight: float = 5.0
    # Captures that contain a fall are left out of mining: their hardest negatives were the
    # windows just after the ignored zone, which still hold the end of the fall (2026-11-29).
    # Mining then targets continuous states and non-fall events, the main false-alarm sources.
    mining_fall_captures: bool = False

    # Weight averaging (networks only): validation, mining and the saved model use an
    # exponential moving average of the weights over about `ema_epochs` epochs, which
    # smooths out the step-to-step noise of a single run. 0 disables it.
    ema_epochs: float = 2.0

    # Distillation (networks only, `train --distill`). In each fold the seed models become
    # teachers, and one student per seed learns from their mean probability, computed on the
    # same augmented batch the student sees. The student's target is
    # (1 - distill_weight) * label + distill_weight * teachers. The final model is a student of
    # teachers trained on every selected capture: one network on the receiver, closer to the ensemble.
    distill: bool = False
    distill_weight: float = 0.7

    validation_fraction: float = 0.2      # Share of training captures held out for validation.
    seeds: tuple[int, ...] = (0,)
    augment: bool = True
    amp: bool = False                     # float16 autocast on CUDA.
    device: str = "auto"
    augment_config: AugmentConfig = field(default_factory=AugmentConfig)


# --------------------------------------------------------------------------------------
# Post-processing and evaluation
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class PostprocessConfig:
    """Turning window probabilities into alarms, and how alarms are scored."""

    # Alarm rule: votes_needed of the last votes_window hops above the threshold,
    # then no new alarm for refractory_s.
    votes_needed: int = 2
    votes_window: int = 3
    refractory_s: float = 10.0
    target_recall: float = 0.95           # Threshold chosen to reach this event recall.
    fixed_threshold: float | None = None  # Use this threshold instead of target_recall.

    # An alarm matches a fall in [event - match_before, event + window + match_after].
    # The event is the impact peak; an alarm during the descent before it is a detection
    # (same span as WindowConfig.ignore_before_fall_s).
    match_before_s: float = 1.5
    match_after_s: float = 1.0

    # Severity: is the person still after the alarm?
    severity_window_s: float = 20.0       # Stillness check after an alarm.
    severity_min_s: float = 5.0           # Minimum post-alarm data for a severity verdict.

    # Motion gate (also used as the stillness threshold).
    gate_window_s: float = 0.5
    gate_recall: float = 0.99             # Positive windows kept open by the gate.
    gate_margin: float = 0.5              # Safety factor applied to the gate threshold.
