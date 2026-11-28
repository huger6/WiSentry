"""Shift the event markers of one capture by a fixed number of seconds.

Usage (from the repository root):
    python -m ml_pipeline.data_collection.shift_markers 14 -1        # 1 s earlier
    python -m ml_pipeline.data_collection.shift_markers 14 0.5 --dry-run

Both ``device_timestamp_us`` and ``host_time`` of the selected rows are shifted, so the
file stays coherent. The CSI capture itself is never modified.
"""

from __future__ import annotations

import argparse
import csv
import re
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[2] / "dataset" / "raw"


def find_events_file(test: int, raw_dir: Path = RAW_DIR) -> Path:
    """The unique ``test<N>_*.events.csv`` under ``raw_dir`` (``test2`` never matches ``test20``)."""
    pattern = re.compile(rf"^test{test}_.*\.events\.csv$")
    matches = sorted(p for p in raw_dir.glob("*/*.events.csv") if pattern.match(p.name))
    if not matches:
        raise FileNotFoundError(f"no events file for test{test} under {raw_dir}")
    if len(matches) > 1:
        raise ValueError(f"test{test} is ambiguous: {', '.join(str(p) for p in matches)}")
    return matches[0]


def capture_ranges_us(events_path: Path) -> list[tuple[int, int]] | None:
    """(first, last) device timestamps of the CSI capture next to the events file, if readable.

    Captures recorded before 2026-11-26 can switch clocks part-way through, where the
    timestamp jumps backwards. Each run between backward jumps is returned as its own range.
    """
    capture = events_path.with_name(events_path.name.removesuffix(".events.csv") + ".csv")
    if not capture.is_file():
        return None
    ranges: list[list[int]] = []
    with capture.open("r", newline="", encoding="utf-8-sig") as source:
        for line in source:
            parts = line.split(",", 2)
            if len(parts) < 3 or parts[0] != "CSI":
                continue
            try:
                stamp = int(parts[1])
            except ValueError:
                continue
            if ranges and stamp >= ranges[-1][1]:
                ranges[-1][1] = stamp
            else:
                ranges.append([stamp, stamp])
    return [(first, last) for first, last in ranges] or None


def _shift_host_time(value: str, delta_us: int) -> str:
    value = value.strip()
    if not value:
        return value
    moment = datetime.fromisoformat(value) + timedelta(microseconds=delta_us)
    return moment.isoformat(timespec="milliseconds")


def shift_rows(rows: list[dict], delta_us: int, event: str,
               bounds: list[tuple[int, int]] | None) -> list[tuple[str, str, str, str]]:
    """Shift matching rows in place; returns (old_device, new_device, old_host, new_host) per change."""
    changes = []
    for row in rows:
        stamp = (row.get("device_timestamp_us") or "").strip()
        if (row.get("event") or "").strip() != event or not stamp:
            continue
        new_stamp = int(float(stamp)) + delta_us
        if bounds is not None and not any(first <= new_stamp <= last for first, last in bounds):
            ranges = ", ".join(f"[{first}, {last}]" for first, last in bounds)
            raise ValueError(
                f"shifted marker {new_stamp} falls outside the capture range {ranges}; nothing was written")
        old_host = row.get("host_time") or ""
        new_host = _shift_host_time(old_host, delta_us)
        row["device_timestamp_us"] = str(new_stamp)
        row["host_time"] = new_host
        changes.append((stamp, str(new_stamp), old_host, new_host))
    return changes


def shift_file(path: Path, seconds: float, event: str = "marker", dry_run: bool = False,
               backup: bool = True) -> list[tuple[str, str, str, str]]:
    delta_us = round(seconds * 1_000_000)
    with path.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        fieldnames = reader.fieldnames
        rows = list(reader)
    if not fieldnames:
        raise ValueError(f"{path} is empty")

    changes = shift_rows(rows, delta_us, event, capture_ranges_us(path))
    if not changes:
        raise ValueError(f"no '{event}' rows with a device timestamp in {path}")
    if dry_run:
        return changes

    if backup:
        bak = path.with_name(path.name + ".bak")
        if not bak.exists():  # keep the first (original) backup
            shutil.copy2(path, bak)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)
    return changes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("test", type=int, help="test number (the N in test<N>_<timestamp>.csv)")
    parser.add_argument("seconds", type=float, help="seconds to add (negative subtracts); fractions allowed")
    parser.add_argument("--event", default="marker", help="event name to shift (default: marker)")
    parser.add_argument("--dry-run", action="store_true", help="print the changes without writing")
    parser.add_argument("--no-backup", action="store_true", help="do not write <file>.bak")
    args = parser.parse_args(argv)

    try:
        path = find_events_file(args.test)
        changes = shift_file(path, args.seconds, args.event, args.dry_run, not args.no_backup)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    print(f"{'[dry-run] ' if args.dry_run else ''}{path}  ({args.seconds:+g} s)")
    for old_dev, new_dev, old_host, new_host in changes:
        print(f"  device {old_dev} -> {new_dev}   host {old_host} -> {new_host}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
