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


def capture_quality(metadata: list[list[str]], dominant_row_width: int) -> CaptureQuality:
    """Calculate duration and packet timing from retained device timestamps."""
    timestamps: list[float] = []
    for row in metadata:
        try:
            timestamps.append(float(row[1]))
        except (IndexError, TypeError, ValueError):
            continue
    intervals = np.diff(np.asarray(timestamps, dtype=float))
    intervals = intervals[intervals > 0]
    if len(timestamps) >= 2:
        duration = max(0.0, timestamps[-1] - timestamps[0]) / 1_000_000
    else:
        duration = None
    if intervals.size == 0:
        median_ms = mean_ms = gap_pct = None
    else:
        median_ms = float(np.median(intervals) / 1000)
        mean_ms = float(np.mean(intervals) / 1000)
        gap_pct = float(np.mean(intervals > np.median(intervals) * 1.5) * 100)
    return CaptureQuality(duration, median_ms, mean_ms, gap_pct,
                          len(metadata), dominant_row_width)


def read_csi_capture(
    path: Path,
    max_discarded_fraction: float = DEFAULT_MAX_DISCARDED_FRACTION,
) -> CaptureReadResult:
    """Skip non-CSI records and retain only valid rows at the dominant width."""
    if not 0 <= max_discarded_fraction <= 1:
        raise ValueError("max_discarded_fraction must be between 0 and 1")

    valid: list[tuple[list[str], np.ndarray]] = []
    reasons: Counter[str] = Counter()
    csi_rows = 0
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
                channel = int(row[2])
                values = np.asarray([int(value) for value in row[3:]], dtype=np.int16)
            except ValueError:
                reasons["invalid_value"] += 1
                continue
            if values.size == 0 or values.size % 2:
                reasons["invalid_iq_width"] += 1
                continue
            valid.append((["CSI", row[1], str(channel)], values))

    if not valid:
        raise ValueError(f"No valid CSI samples found in {path}; discarded rows: {dict(reasons)}")

    widths = Counter(values.size for _, values in valid)
    dominant_width, dominant_count = widths.most_common(1)[0]
    if sum(count == dominant_count for count in widths.values()) > 1:
        raise ValueError(f"{path}: CSI rows have tied dominant widths {dict(widths)}")
    wrong_width = len(valid) - dominant_count
    if wrong_width:
        reasons["wrong_width"] += wrong_width
    kept = [(meta, values) for meta, values in valid if values.size == dominant_width]
    discarded = csi_rows - len(kept)
    if csi_rows and discarded / csi_rows > max_discarded_fraction:
        raise ValueError(
            f"{path}: discarded {discarded}/{csi_rows} CSI rows "
            f"({discarded / csi_rows:.1%}), above limit {max_discarded_fraction:.1%}; "
            f"reasons: {dict(reasons)}"
        )

    metadata = [meta for meta, _ in kept]
    iq = np.vstack([values for _, values in kept])
    amplitudes = np.abs(iq_to_complex(iq))
    active = null_subcarrier_mask(amplitudes)
    if not np.any(active):
        raise ValueError(f"{path}: all subcarriers are zero")
    amplitudes = amplitudes[:, active]
    return CaptureReadResult(
        metadata=metadata,
        amplitudes=amplitudes,
        kept_rows=len(kept),
        discarded_rows=discarded,
        discarded_by_reason=dict(reasons),
        quality=capture_quality(metadata, dominant_width + 3),
    )
