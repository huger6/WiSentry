"""Load processed CSI captures and pair them with preprocessing's raw reader."""
from __future__ import annotations

import csv
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ml_pipeline.data_collection.csi_reader import read_csi_capture
from ml_pipeline.preprocessing.config import MOVEMENT
from ml_pipeline.preprocessing.sampling import capture_segments, estimate_sampling, timestamp_us
from .time_axis import marker_time_s


@dataclass
class Capture:
    path: Path
    label: str
    timestamps: list[str]
    signal: np.ndarray
    subcarrier_indices: np.ndarray
    fs: float
    ping_timeout_times: np.ndarray | None = None


@dataclass
class CapturePair:
    """Processed capture and optional timestamp-aligned raw capture.

    Each capture's ``subcarrier_indices`` describes its signal columns. The
    loader assigns retained-column IDs after null subcarriers are removed;
    visualizations map columns by these IDs instead of assuming equal offsets.
    """

    processed: Capture
    raw: Capture | None = None
    warning: str | None = None
    events: list[tuple[float, str]] | None = None

    def __post_init__(self) -> None:
        for name, capture in (("processed", self.processed), ("raw", self.raw)):
            if capture is None:
                continue
            if capture.signal.ndim != 2:
                raise ValueError(f"{name} signal must be a 2D matrix")
            if (
                capture.subcarrier_indices.ndim != 1
                or len(capture.subcarrier_indices) != capture.signal.shape[1]
            ):
                raise ValueError(
                    f"{name} subcarrier_indices must contain one ID per signal column"
                )


def _fs(timestamps: list[str]) -> float:
    """Single bridge from visualization data loading to shared sampling logic."""
    return estimate_sampling(timestamps).frequency_hz


def read_processed(path: Path, label: str | None = None) -> Capture:
    """Read a processed CSV while preserving timestamps and channel indices."""
    timestamps: list[str] = []
    rows: list[list[float]] = []
    with path.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.reader(source)
        header = next(reader, [])
        columns = [i for i, name in enumerate(header) if name.startswith("subcarrier_")]
        indices = np.asarray([int(header[i].rsplit("_", 1)[1]) for i in columns], dtype=int)
        for line, row in enumerate(reader, start=2):
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"{path}:{line}: row has {len(row)} fields; expected {len(header)}")
            if row[0].strip() != "CSI":
                continue
            try:
                rows.append([float(row[i]) for i in columns])
            except ValueError as exc:
                raise ValueError(f"{path}:{line}: invalid processed signal value") from exc
            timestamps.append(row[1])
    if not rows or not columns:
        raise ValueError(f"No processed CSI samples found in {path}")
    signal = np.asarray(rows, dtype=float)
    _, _, selected = capture_segments(timestamps, MOVEMENT.segment_gap_factor)
    timestamps = timestamps[selected.start:selected.end]
    signal = signal[selected.start:selected.end]
    return Capture(path, label or path.parent.name, timestamps, signal, indices, _fs(timestamps))


def load_pair(processed_path: Path, raw_path: Path | None = None, label: str | None = None) -> CapturePair:
    """Load a processed capture and timestamp-align raw data when available."""
    processed = read_processed(processed_path, label)
    if raw_path is None or not raw_path.exists():
        return CapturePair(processed, warning=f"Raw capture unavailable for {processed_path.name}; showing processed data only.")
    try:
        raw_capture = read_csi_capture(raw_path)
        metadata, raw_values = raw_capture.metadata, raw_capture.amplitudes
        _, _, selected = capture_segments((row[1] for row in metadata), MOVEMENT.segment_gap_factor)
        metadata = metadata[selected.start:selected.end]
        raw_values = raw_values[selected.start:selected.end]
        raw_times = [row[1] for row in metadata]
        # _read_capture has already applied preprocessing's null-subcarrier mask.
        raw_rows = {timestamp: row for timestamp, row in zip(raw_times, raw_values, strict=True)}
        common = [(timestamp, raw_rows[timestamp], i) for i, timestamp in enumerate(processed.timestamps) if timestamp in raw_rows]
        if not common:
            raise ValueError("raw and processed captures have no matching timestamps")
        p_rows = [i for i, timestamp in enumerate(processed.timestamps) if timestamp in raw_rows]
        aligned_p = processed.signal[p_rows]
        aligned_r = np.vstack([item[1] for item in common])
        if aligned_p.shape[1] != aligned_r.shape[1]:
            raise ValueError(f"raw has {aligned_r.shape[1]} active subcarriers but processed has {aligned_p.shape[1]}")
        processed.timestamps = [item[0] for item in common]
        processed.signal = aligned_p
        processed.fs = _fs(processed.timestamps)
        event_path = raw_path.with_name(f"{raw_path.stem}.events.csv")
        aligned_events: list[tuple[float, str]] = []
        if event_path.is_file():
            try:
                with event_path.open("r", newline="", encoding="utf-8-sig") as source:
                    for event in csv.DictReader(source):
                        stamp = (event.get("device_timestamp_us") or "").strip()
                        if not stamp:
                            continue
                        t0 = processed.timestamps[0]
                        sample_us = np.asarray([timestamp_us(value) for value in processed.timestamps], dtype=np.int64)
                        event_us = timestamp_us(stamp)
                        if event_us < sample_us.min() or event_us > sample_us.max():
                            warnings.warn(f"Marker at {stamp} is outside the selected capture segment; it will not be drawn.", RuntimeWarning)
                            continue
                        seconds = marker_time_s(stamp, t0)
                        name = (event.get("event") or "event").strip()
                        segment = (event.get("segment") or "").strip()
                        aligned_events.append((seconds, f"{name}: {segment}" if segment else name))
            except (OSError, ValueError):
                aligned_events = []
        stats_path = raw_path.parent / "logs" / raw_path.stem / f"{raw_path.stem}.stats.csv"
        ping_times = None
        if stats_path.is_file():
            try:
                with stats_path.open("r", newline="", encoding="utf-8-sig") as source:
                    rows = csv.DictReader(source)
                    previous = 0
                    events = []
                    for row in rows:
                        current = int(row["ping_timeout"])
                        if current > previous:
                            events.append(float(row["uptime_us"]) / 1_000_000)
                        previous = current
                ping_times = np.asarray(events, dtype=float)
            except (KeyError, TypeError, ValueError):
                ping_times = None
        raw = Capture(raw_path, processed.label, processed.timestamps.copy(), aligned_r,
                      np.arange(aligned_r.shape[1]), _fs(processed.timestamps), ping_times)
        note = None
        if raw_capture.discarded_rows:
            note = (f"Raw capture {raw_path.name}: shared reader kept {raw_capture.kept_rows} rows, "
                    f"discarded {raw_capture.discarded_rows} ({raw_capture.discarded_by_reason}); "
                    "comparing the retained timestamp-aligned rows.")
            warnings.warn(note, RuntimeWarning)
        return CapturePair(processed, raw, note, aligned_events)
    except Exception as exc:
        message = f"Raw capture {raw_path.name} could not be aligned/read ({exc}); showing processed data only."
        warnings.warn(message, RuntimeWarning)
        return CapturePair(processed, warning=message)
