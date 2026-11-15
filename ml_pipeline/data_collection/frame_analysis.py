"""Read-only CSI packet and companion STAT analysis used by the CLI."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ml_pipeline.data_collection.csi_reader import read_csi_capture
from ml_pipeline.preprocessing.sampling import capture_segments, timestamp_us
from ml_pipeline.visualization.shared.analysis import detect_outlier_packets, interval_stats


@dataclass(frozen=True)
class CaptureFrameAnalysis:
    segment_index: int
    segment_count: int
    sample_count: int
    duration_s: float
    peak_indices: np.ndarray
    intervals: dict[str, dict[str, float | int | None]]


@dataclass(frozen=True)
class RxPingRate:
    segment_index: int
    segment_count: int
    duration_s: float
    rx_delta: int
    queued_delta: int
    ping_ok_delta: int
    excess_rate_per_s: float
    queued_excess_rate_per_s: float


def _selected_segment(timestamps: list[int]):
    segments, jumps, selected = capture_segments(timestamps)
    selected_index = segments.index(selected)
    return segments, jumps, selected_index, selected


def analyze_raw_capture(
    path: Path,
    z_thresh: float = 5.0,
    min_frac: float = 0.1,
) -> CaptureFrameAnalysis:
    """Select the longest timestamp segment and detect packet-level outliers."""
    capture = read_csi_capture(path)
    timestamps = [timestamp_us(row[1]) for row in capture.metadata]
    segments, _, selected_index, selected = _selected_segment(timestamps)
    amp = capture.amplitudes[selected.start:selected.end]
    selected_times = np.asarray(timestamps[selected.start:selected.end], dtype=np.int64)
    peaks = detect_outlier_packets(amp, z_thresh=z_thresh, min_frac=min_frac)
    return CaptureFrameAnalysis(
        segment_index=selected_index,
        segment_count=len(segments),
        sample_count=selected.rows,
        duration_s=selected.duration_s,
        peak_indices=peaks,
        intervals=interval_stats(peaks, selected_times),
    )


def analyze_rx_ping_stats(path: Path) -> RxPingRate:
    """Compute ``rx - ping_ok`` and ``queued - ping_ok`` rates per STAT segment."""
    rows = []
    with path.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        required = {"uptime_us", "rx", "queued", "ping_ok"}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError(f"{path} must contain columns: {', '.join(sorted(required))}")
        for row in reader:
            try:
                rows.append((int(row["uptime_us"]), int(row["rx"]) & 0xFFFFFFFF,
                             int(row["queued"]) & 0xFFFFFFFF,
                             int(row["ping_ok"]) & 0xFFFFFFFF))
            except (TypeError, ValueError):
                continue
    if not rows:
        raise ValueError(f"No valid STAT rows found in {path}")

    segments, _, selected_index, selected = _selected_segment([row[0] for row in rows])
    values = rows[selected.start:selected.end]
    if len(values) < 2:
        raise ValueError(f"Selected STAT segment in {path} has fewer than two rows")
    duration_s = (values[-1][0] - values[0][0]) / 1_000_000
    if duration_s <= 0:
        raise ValueError(f"Selected STAT segment in {path} has no positive duration")
    rx_delta = (values[-1][1] - values[0][1]) & 0xFFFFFFFF
    queued_delta = (values[-1][2] - values[0][2]) & 0xFFFFFFFF
    ping_ok_delta = (values[-1][3] - values[0][3]) & 0xFFFFFFFF
    return RxPingRate(
        segment_index=selected_index,
        segment_count=len(segments),
        duration_s=duration_s,
        rx_delta=rx_delta,
        queued_delta=queued_delta,
        ping_ok_delta=ping_ok_delta,
        excess_rate_per_s=(rx_delta - ping_ok_delta) / duration_s,
        queued_excess_rate_per_s=(queued_delta - ping_ok_delta) / duration_s,
    )
