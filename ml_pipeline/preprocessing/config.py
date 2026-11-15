"""Central configuration for reusable preprocessing presets."""
from __future__ import annotations

from dataclasses import dataclass

from ml_pipeline.data_collection.csi_reader import DEFAULT_MAX_DISCARDED_FRACTION
from .sampling import DEFAULT_SEGMENT_GAP_FACTOR


@dataclass(frozen=True)
class BandConfig:
    low_hz: float
    high_hz: float
    order: int = 4


@dataclass(frozen=True)
class PreprocessConfig:
    # Used by direct array workflows; capture processing replaces this with the
    # frequency estimated from that capture's timestamps.
    fs: float
    band: BandConfig
    causal: bool = True
    hampel_window: int = 7  # Odd; set to 0 to disable Hampel filtering.
    hampel_sigmas: float = 3.0
    hampel_min_scale: float = 1.0
    pca_components: int = 3
    pca_skip: int = 1
    max_discarded_fraction: float = DEFAULT_MAX_DISCARDED_FRACTION
    segment_gap_factor: float = DEFAULT_SEGMENT_GAP_FACTOR


# Base preset; capture processing derives the effective fs for each CSV file.
MOVEMENT = PreprocessConfig(fs=100.0, band=BandConfig(0.5, 20.0)) # 100 is a placeholder
