"""Locate dataset roots and matching raw captures."""
from __future__ import annotations
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[3]
RAW_DIR = PROJECT_DIR / "dataset" / "raw"
PROCESSED_DIR = PROJECT_DIR / "dataset" / "processed"

def pair_path(processed: Path, processed_root: Path = PROCESSED_DIR, raw_root: Path = RAW_DIR) -> Path | None:
    """Find the raw capture with the same label-relative path."""
    try:
        relative = processed.relative_to(processed_root)
    except ValueError:
        return None
    candidate = raw_root / relative
    return candidate if candidate.is_file() else None
