"""Captures as the collector stores them in dataset/raw: ``<label>/<stem>.csv``, with the session's
metadata in ``<label>/logs/<stem>/<stem>.meta.json``."""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

# test<N>_<YYYYMMDD>_<HHMMSS>_<microseconds>: the collector's local clock when the capture started.
STEM_TIME = re.compile(r"_(\d{8}_\d{6})(?:_|$)")


def meta_path(capture: Path) -> Path:
    """Where the collector writes the .meta.json of a capture CSV."""
    return capture.parent / "logs" / capture.stem / f"{capture.stem}.meta.json"


def read_meta(path: Path) -> dict:
    """A .meta.json file, or {} when it is missing or unreadable."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def capture_metas(raw_dir: Path) -> Iterator[tuple[str, str, dict]]:
    """(label, stem, metadata) of every capture in ``raw_dir`` with a .meta.json, in name order."""
    for path in sorted(raw_dir.glob("*/logs/*/*.meta.json")):
        yield path.parents[2].name, path.parent.name, read_meta(path)


def recorded_at(stem: str, meta: dict | None = None) -> datetime | None:
    """When a capture started, in the recording computer's local time: from its name, else from the
    metadata's start_time. None when neither says."""
    match = STEM_TIME.search(stem)
    if match:
        return datetime.strptime(match.group(1), "%Y%m%d_%H%M%S")
    try:
        return datetime.fromisoformat(str((meta or {})["start_time"])).replace(tzinfo=None)
    except (KeyError, ValueError):
        return None


def mean_rssi(meta: dict) -> float | None:
    """Mean RSSI over the capture (dBm), as the receiver reported it, or None."""
    value = ((meta.get("channel_rssi_summary") or {}).get("end") or {}).get("rssi_mean_dbm")
    return float(value) if isinstance(value, (int, float)) else None


def channel(meta: dict) -> int | None:
    """Wi-Fi channel the capture was recorded on, or None."""
    summary = meta.get("channel_rssi_summary") or {}
    value = (summary.get("end") or {}).get("last_channel") or (summary.get("start") or {}).get("channel")
    return int(value) if isinstance(value, (int, float)) else None
