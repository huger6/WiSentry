"""Load processed CSI captures and pair them with preprocessing's raw reader."""
from __future__ import annotations

import csv
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ml_pipeline.preprocessing.config import MOVEMENT
from ml_pipeline.preprocessing.pipeline import _read_capture
from ml_pipeline.preprocessing.sampling import estimate_sampling


@dataclass
class Capture:
    path: Path
    label: str
    timestamps: list[str]
    signal: np.ndarray
    subcarrier_indices: np.ndarray
    fs: float


@dataclass
class CapturePair:
    processed: Capture
    raw: Capture | None = None
    warning: str | None = None


def _fs(timestamps: list[str]) -> float:
    try:
        fs = estimate_sampling(timestamps).frequency_hz
        if abs(fs - MOVEMENT.fs) / MOVEMENT.fs > 0.05:
            warnings.warn(f"Estimated sampling rate {fs:.3g} Hz differs from configured {MOVEMENT.fs:.3g} Hz by more than 5%.", RuntimeWarning)
        return fs
    except (ValueError, OverflowError):
        warnings.warn(f"Could not estimate sampling rate; using configured {MOVEMENT.fs:g} Hz.", RuntimeWarning)
        return MOVEMENT.fs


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
    return Capture(path, label or path.parent.name, timestamps, signal, indices, _fs(timestamps))


def load_pair(processed_path: Path, raw_path: Path | None = None, label: str | None = None) -> CapturePair:
    """Load a processed capture and timestamp-align raw data when available."""
    processed = read_processed(processed_path, label)
    if raw_path is None or not raw_path.exists():
        return CapturePair(processed, warning=f"Raw capture unavailable for {processed_path.name}; showing processed data only.")
    try:
        metadata, raw_values, skipped_widths = _read_capture(raw_path)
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
        # Processed columns are the retained raw columns, numbered by the writer.
        raw = Capture(raw_path, processed.label, processed.timestamps.copy(), aligned_r,
                      np.arange(aligned_r.shape[1]), _fs(processed.timestamps))
        note = None
        if skipped_widths:
            note = f"Raw capture {raw_path.name}: preprocessing reader skipped {skipped_widths} inconsistent-width packet(s); comparing the retained timestamp-aligned rows."
            warnings.warn(note, RuntimeWarning)
        return CapturePair(processed, raw, note)
    except Exception as exc:
        message = f"Raw capture {raw_path.name} could not be aligned/read ({exc}); showing processed data only."
        warnings.warn(message, RuntimeWarning)
        return CapturePair(processed, warning=message)
