"""Inspect CSI CSV records and optionally remove anomalous records."""
from __future__ import annotations

import argparse
import csv
import os
import tempfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RecordCheck:
    line_number: int
    record_number: int
    row: list[str]
    start: int
    end: int
    width: int | None
    reason: str | None


def _check_segment(
    line_number: int,
    record_number: int,
    row: list[str],
    start: int,
    end: int,
) -> RecordCheck:
    segment = row[start:end]
    if start == 0:
        if len(segment) < 4:
            return RecordCheck(line_number, record_number, row, start, end, None, "incomplete CSI header")
        channel_index, values_start = 2, 3
    else:
        if len(segment) < 3:
            return RecordCheck(line_number, record_number, row, start, end, None, "incomplete CSI record")
        channel_index, values_start = 1, 2

    try:
        int(segment[channel_index])
        values = [int(value) for value in segment[values_start:]]
    except ValueError:
        return RecordCheck(line_number, record_number, row, start, end, None, "non-integer CSI value")
    if not values:
        return RecordCheck(line_number, record_number, row, start, end, 0, "empty CSI payload")
    if len(values) % 2:
        return RecordCheck(line_number, record_number, row, start, end, len(values), "odd number of IQ values")
    return RecordCheck(line_number, record_number, row, start, end, len(values), None)


def inspect_csv(path: Path) -> tuple[list[RecordCheck], int | None]:
    checks: list[RecordCheck] = []
    with path.open("r", newline="", encoding="utf-8-sig") as source:
        for line_number, row in enumerate(csv.reader(source), start=1):
            markers = [index for index, value in enumerate(row) if value.strip() == "CSI"]
            if not markers:
                checks.append(
                    RecordCheck(line_number, len(checks) + 1, row, 0, len(row), None, "missing CSI record")
                )
                continue
            for marker_index, marker in enumerate(markers):
                end = markers[marker_index + 1] if marker_index + 1 < len(markers) else len(row)
                checks.append(
                    _check_segment(line_number, len(checks) + 1, row, marker, end)
                )

    valid_widths = Counter(
        check.width for check in checks if check.reason is None and check.width is not None
    )
    dominant_width = None
    if valid_widths:
        dominant_width, dominant_count = valid_widths.most_common(1)[0]
        if sum(count == dominant_count for count in valid_widths.values()) > 1:
            dominant_width = None
    return checks, dominant_width


def _is_anomalous(check: RecordCheck, dominant_width: int | None) -> bool:
    return check.reason is not None or dominant_width is None or check.width != dominant_width


def remove_anomalies(path: Path, checks: list[RecordCheck], dominant_width: int) -> int:
    by_line: dict[int, list[RecordCheck]] = {}
    for check in checks:
        by_line.setdefault(check.line_number, []).append(check)

    fd, temporary_name = tempfile.mkstemp(
        prefix=f"{path.stem}.", suffix=".tmp", dir=path.parent
    )
    removed = 0
    try:
        with path.open("r", newline="", encoding="utf-8-sig") as source, os.fdopen(
            fd, "w", newline="", encoding="utf-8"
        ) as target:
            reader = csv.reader(source)
            writer = csv.writer(target)
            for line_number, row in enumerate(reader, start=1):
                line_checks = by_line.get(line_number, [])
                if not line_checks:
                    continue
                valid = [
                    check for check in line_checks
                    if not _is_anomalous(check, dominant_width)
                ]
                removed += len(line_checks) - len(valid)
                for check in valid:
                    writer.writerow(row[check.start:check.end])
        os.replace(temporary_name, path)
    except Exception:
        os.unlink(temporary_name)
        raise
    return removed


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check CSI CSV records and optionally remove anomalous records."
    )
    parser.add_argument("input", type=Path, help="CSV file to inspect")
    parser.add_argument(
        "--remove-anomalies",
        action="store_true",
        help="rewrite the CSV without anomalous records; disabled by default",
    )
    args = parser.parse_args()

    if not args.input.is_file():
        parser.error(f"CSV file not found: {args.input}")

    checks, dominant_width = inspect_csv(args.input)
    anomalies = [check for check in checks if _is_anomalous(check, dominant_width)]
    print(f"File: {args.input}")
    print(f"CSI records checked: {len(checks)}")
    print(f"Dominant IQ width: {dominant_width or 'ambiguous/not found'}")
    print(f"Anomalous records: {len(anomalies)}")
    for check in anomalies:
        location = f"line {check.line_number}, CSI record {check.record_number}"
        detail = check.reason or f"inconsistent IQ width (found {check.width})"
        print(f"  {location}: {detail}")

    if args.remove_anomalies:
        if dominant_width is None:
            raise ValueError("Cannot remove records because no unique dominant IQ width was found.")
        removed = remove_anomalies(args.input, checks, dominant_width)
        print(f"Removed records: {removed}")
    else:
        print("No changes made. Use --remove-anomalies to remove these records.")


if __name__ == "__main__":
    main()
