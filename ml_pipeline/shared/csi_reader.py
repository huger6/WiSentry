"""Shared validation and quality metrics for raw CSI serial captures."""
from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from ml_pipeline.preprocessing.conversion import iq_to_complex, null_subcarrier_mask

DEFAULT_MAX_DISCARDED_FRACTION = 0.10


@dataclass(frozen=True)
class CaptureQuality:
    duration_s: float | None
    median_interval_ms: float | None
    mean_interval_ms: float | None
    gap_percentage: float | None
    row_count: int
    dominant_row_width: int


@dataclass
class CaptureReadResult:
    metadata: list[list[str]]
    amplitudes: np.ndarray
    kept_rows: int
    discarded_rows: int
    discarded_by_reason: dict[str, int]
    quality: CaptureQuality
    # Per-capture non-null subcarrier mask over the full CSI width (True = active).
    active_mask: np.ndarray | None = None


def capture_quality(metadata: list[list[str]], dominant_row_width: int) -> CaptureQuality:
    timestamps = []
    for row in metadata:
        try:
            timestamps.append(float(row[1]))
        except (IndexError, TypeError, ValueError):
            continue
    intervals = np.diff(np.asarray(timestamps, dtype=float))
    intervals = intervals[intervals > 0]
    # Sum of forward intervals: a backward clock step would make last - first meaningless.
    duration = float(intervals.sum()) / 1_000_000 if len(timestamps) >= 2 else None
    if intervals.size:
        median_ms, mean_ms = float(np.median(intervals) / 1000), float(np.mean(intervals) / 1000)
        gap_pct = float(np.mean(intervals > np.median(intervals) * 1.5) * 100)
    else:
        median_ms = mean_ms = gap_pct = None
    return CaptureQuality(duration, median_ms, mean_ms, gap_pct, len(metadata), dominant_row_width)


def read_csi_capture(path: Path, max_discarded_fraction: float = DEFAULT_MAX_DISCARDED_FRACTION,
                     drop_null: bool = True) -> CaptureReadResult:
    """Read a raw capture as amplitudes.

    ``drop_null=True`` (default) removes this capture's all-zero subcarriers, so
    column positions can differ between captures. ``drop_null=False`` keeps every
    CSI subcarrier so callers can apply one mask across many captures; the
    per-capture mask is always returned in ``active_mask``.
    """
    if not 0 <= max_discarded_fraction <= 1:
        raise ValueError("max_discarded_fraction must be between 0 and 1")
    valid, reasons, csi_rows = [], Counter(), 0
    with path.open("r", newline="", encoding="utf-8-sig") as source:
        for row in csv.reader(source):
            if not row:
                continue
            if row[0].strip() != "CSI":
                reasons["non_csi_line"] += 1
                continue
            csi_rows += 1
            if len(row) < 5:
                reasons["too_few_columns"] += 1
                continue
            try:
                channel = int(row[2]); values = np.asarray([int(v) for v in row[3:]], dtype=np.int16)
            except ValueError:
                reasons["invalid_value"] += 1
                continue
            if values.size == 0 or values.size % 2:
                reasons["invalid_iq_width"] += 1
                continue
            valid.append((["CSI", row[1], str(channel)], values))
    if not valid:
        raise ValueError(f"No valid CSI samples found in {path}; discarded rows: {dict(reasons)}")
    widths = Counter(v.size for _, v in valid)
    dominant_width, dominant_count = widths.most_common(1)[0]
    if sum(count == dominant_count for count in widths.values()) > 1:
        raise ValueError(f"{path}: CSI rows have tied dominant widths {dict(widths)}")
    if len(valid) != dominant_count:
        reasons["wrong_width"] += len(valid) - dominant_count
    kept = [(meta, values) for meta, values in valid if values.size == dominant_width]
    discarded = csi_rows - len(kept)
    if csi_rows and discarded / csi_rows > max_discarded_fraction:
        raise ValueError(f"{path}: discarded {discarded}/{csi_rows} CSI rows ({discarded / csi_rows:.1%}), above limit {max_discarded_fraction:.1%}; reasons: {dict(reasons)}")
    metadata = [meta for meta, _ in kept]
    amplitudes = np.abs(iq_to_complex(np.vstack([values for _, values in kept])))
    active = null_subcarrier_mask(amplitudes)
    if not np.any(active):
        raise ValueError(f"{path}: all subcarriers are zero")
    if drop_null:
        amplitudes = amplitudes[:, active]
    return CaptureReadResult(metadata, amplitudes, len(kept), discarded, dict(reasons),
                             capture_quality(metadata, dominant_width + 3), active)
