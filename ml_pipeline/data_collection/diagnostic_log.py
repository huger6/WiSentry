"""Parsing and summaries for cumulative ``csi_diag`` ESP-IDF log lines."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Iterable

from ml_pipeline.preprocessing.sampling import capture_segments

_DIAGNOSTIC_RE = re.compile(r"csi_diag\s+([ABC])(?:\s+(.*?))?\s*$")
_UPTIME_RE = re.compile(r"\b[A-Z]\s+\((\d+)\)")
_COUNTER_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_]*)=(\d+)$")


@dataclass(frozen=True)
class CsiDiagRecord:
    """One cumulative histogram snapshot from a firmware LOG frame."""

    uptime_ms: int | None
    histogram: str
    counts: dict[str, int]


def parse_csi_diag_lines(lines: Iterable[str] | str) -> list[CsiDiagRecord]:
    """Parse complete csi_diag lines with generic counters.

    Optional newer counters such as ``type_rejected`` remain absent from older
    records; blank, malformed, and truncated rows are skipped.
    """
    if isinstance(lines, str):
        lines = lines.splitlines()
    records = []
    for raw_line in lines:
        match = _DIAGNOSTIC_RE.search(raw_line.strip())
        if match is None:
            continue
        histogram, payload = match.groups()
        counts: dict[str, int] = {}
        malformed = False
        for token in (payload or "").split():
            counter = _COUNTER_RE.fullmatch(token)
            if counter is None:
                malformed = True
                break
            key, raw_value = counter.groups()
            value = int(raw_value)
            if value > 0xFFFFFFFF:
                malformed = True
                break
            counts[key] = value
        if malformed:
            continue
        uptime_match = _UPTIME_RE.search(raw_line)
        uptime_ms = int(uptime_match.group(1)) if uptime_match else None
        records.append(CsiDiagRecord(uptime_ms, histogram, counts))
    return records


def read_csi_diag_log(path: Path) -> list[CsiDiagRecord]:
    """Read and parse csi_diag records from a collector .log file."""
    with path.open("r", encoding="utf-8", errors="replace") as source:
        return parse_csi_diag_lines(source)


def _longest_log_segment(records: list[CsiDiagRecord]) -> list[CsiDiagRecord]:
    """Apply the capture's timestamp-gap segmentation to one histogram stream."""
    if len(records) < 2 or any(record.uptime_ms is None for record in records):
        return records
    times_us = [int(record.uptime_ms) * 1000 for record in records]
    try:
        segments, _, selected = capture_segments(times_us)
    except ValueError:
        return records
    selected_index = segments.index(selected)
    segment = segments[selected_index]
    return records[segment.start:segment.end]


def summarize_csi_diag(
    records: Iterable[CsiDiagRecord],
) -> dict[str, dict[str, dict[str, float | int | list[float] | None]]]:
    """Summarize the selected timestamp segment of cumulative histogram rows.

    Totals are the last cumulative values in the selected segment. Rates and
    deltas use differences between snapshots divided by elapsed log seconds.
    """
    grouped: dict[str, list[CsiDiagRecord]] = {}
    for record in records:
        grouped.setdefault(record.histogram, []).append(record)

    summaries: dict[str, dict[str, dict[str, float | int | list[float] | None]]] = {}
    for histogram, rows in grouped.items():
        selected = _longest_log_segment(rows)
        if not selected:
            continue
        times_ms = [
            record.uptime_ms if record.uptime_ms is not None else index * 1000
            for index, record in enumerate(selected)
        ]
        keys = list(dict.fromkeys(key for record in selected for key in record.counts))
        histogram_summary = {}
        for key in keys:
            values = []
            previous = 0
            for record in selected:
                previous = record.counts.get(key, previous)
                values.append(previous)
            deltas_per_second = []
            for index in range(1, len(selected)):
                delta = values[index] - values[index - 1]
                if delta < 0:  # Counters can restart if the device reboots.
                    delta = values[index]
                elapsed_s = (times_ms[index] - times_ms[index - 1]) / 1000
                if elapsed_s <= 0:
                    elapsed_s = 1.0
                deltas_per_second.append(delta / elapsed_s)
            elapsed_s = (times_ms[-1] - times_ms[0]) / 1000 if len(selected) > 1 else 0.0
            if len(selected) > 1 and elapsed_s > 0:
                total_delta = values[-1] - values[0]
                if total_delta < 0:
                    total_delta = values[-1]
                mean_per_s: float | None = total_delta / elapsed_s
            else:
                mean_per_s = None
            histogram_summary[key] = {
                "total": int(values[-1]),
                "mean_per_s": mean_per_s,
                "deltas_per_s": deltas_per_second,
            }
        summaries[histogram] = histogram_summary
    return summaries
