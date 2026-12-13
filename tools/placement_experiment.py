"""Placement experiment: how the emitter's height and rotation change how strongly a fall shows up.

Captures go to dataset/experiments/<name>/<label>/, in the layout of dataset/raw but outside it,
so training never reads them. The labels are the normal ones (fall_forward, standing) because
check_recording measures fall strength only for fall labels of dataset/labels.md. After each
capture the script runs that same check, shows it, and appends a row to <name>/results.csv.
A fall recorded without a marker (Enter not pressed) gets one on its largest movement.
A stopped run resumes where it stopped, and 's' at the start prompt skips the current height or angle.

    python tools/placement_experiment.py height --port /dev/cu.usbmodem11101
    python tools/placement_experiment.py rotation-link --port /dev/cu.usbmodem11101 --height 0.65
    python tools/placement_experiment.py rotation-falls --port /dev/cu.usbmodem11101 --height 0.65
    python tools/placement_experiment.py summary

The protocol is in dataset/experiments/README.md.
"""
from __future__ import annotations

import argparse
import csv
import re
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from ml_pipeline.training.check_recording import check_capture, format_report, largest_peak_us  # noqa: E402
from ml_pipeline.training.labels import read_markers  # noqa: E402

EXPERIMENTS_DIR = PROJECT_DIR / "dataset" / "experiments"
GENERATION = re.compile(r"^test(\d+)_")
# Rotation sweep, antenna always up: positive angles turn counter-clockwise seen from above,
# negative ones clockwise, so the full circle is 0..180 one way and -15..-165 the other.
ANGLES = list(range(0, 181, 15)) + list(range(-15, -180, -15))


def _angle(degrees: int) -> str:
    """One name per orientation, in (-180, 180]: 345 and -15 are the same angle."""
    degrees %= 360
    return str(degrees - 360 if degrees > 180 else degrees)
AUTO_MARKER_SKIP_S = 3.0  # Getting into position; check_recording wants falls 4 s or more in.
FIELDS = ["time", "capture", "path", "phase", "height_m", "angle", "label", "rssi_dbm",
          "rate_hz", "strength", "other", "activity", "marker", "problems", "kept"]


class Quit(Exception):
    """The user asked to stop."""


class Skip(Exception):
    """The user asked to skip the current height or angle."""


# --------------------------------------------------------------------------------------
# Recording

def _ask(prompt: str) -> str:
    answer = input(f"{prompt} ").strip().lower()
    if answer == "q":
        raise Quit
    if answer == "s":
        raise Skip
    return answer


def _captures(folder: Path) -> set[Path]:
    return {path for path in folder.glob("test*.csv") if not path.name.endswith(".events.csv")}


def _generation(path: Path) -> int:
    match = GENERATION.match(path.name)
    return int(match.group(1)) if match else -1


def _record(args, label: str, seconds: float, delay: float, notes: str) -> Path | None:
    """Run the collector for one capture and return its CSV, or None if it failed."""
    folder = args.data_dir / label
    before = _captures(folder) if folder.is_dir() else set()
    command = [sys.executable, "-m", "ml_pipeline.data_collection.serial_collector",
               "--port", args.port, "--label", label, "--duration", f"{seconds:g}",
               "--start-delay", f"{delay:g}", "--data-dir", str(args.data_dir),
               "--room", args.room, "--notes", notes]
    process = subprocess.Popen(command, cwd=PROJECT_DIR)
    while True:
        try:
            code = process.wait()
            break
        except KeyboardInterrupt:
            continue  # The collector got the same Ctrl+C and is saving its capture.
    new = sorted(_captures(folder) - before, key=_generation) if folder.is_dir() else []
    if not new:
        print(f"!! the collector saved no capture (exit code {code})")
        return None
    return new[-1]


def place_missing_marker(path: Path) -> str:
    """'pressed' if the capture has a marker; otherwise put one on its largest movement: 'auto'."""
    events = path.with_name(f"{path.stem}.events.csv")
    if read_markers(events):
        return "pressed"
    peak = largest_peak_us(path, skip_s=AUTO_MARKER_SKIP_S)
    if peak is None:
        return "none"
    new = not events.is_file() or not events.read_text(encoding="utf-8-sig").strip()
    with events.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new:
            writer.writerow(["host_time", "device_timestamp_us", "event", "segment"])
        writer.writerow([datetime.now(timezone.utc).isoformat(timespec="milliseconds"), peak, "marker", ""])
    return "auto"


def _row(path: Path, report: dict, phase: str, height: str, angle: str) -> dict:
    event = report["events"][0] if report["events"] else {}
    return {
        "time": datetime.now().isoformat(timespec="seconds"),
        "capture": path.stem,
        "path": path.relative_to(PROJECT_DIR).as_posix(),
        "phase": phase,
        "height_m": height,
        "angle": angle,
        "label": report["label"],
        "rssi_dbm": "" if report["rssi_dbm"] is None else f"{report['rssi_dbm']:.1f}",
        "rate_hz": "" if report["rate_hz"] is None else f"{report['rate_hz']:.1f}",
        "strength": event.get("strength", ""),
        "other": event.get("other", ""),
        "activity": report.get("activity", ""),
        "marker": "",
        "problems": " | ".join(report["problems"]),
        "kept": 1,
    }


def _append(results: Path, row: dict) -> None:
    new = not results.is_file()
    if not new:
        with results.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            old = list(reader)
            fields = reader.fieldnames
        if fields != FIELDS:                     # Written by an older version: add the new columns.
            with results.open("w", newline="", encoding="utf-8") as out:
                writer = csv.DictWriter(out, fieldnames=FIELDS, restval="")
                writer.writeheader()
                writer.writerows({key: value for key, value in item.items() if key in FIELDS} for item in old)
    results.parent.mkdir(parents=True, exist_ok=True)
    with results.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if new:
            writer.writeheader()
        writer.writerow(row)


def _capture_step(args, label: str, seconds: float, delay: float, phase: str, height: str,
                  angle: str, instructions: str, skip: str) -> None:
    """Record one capture, check it, and keep it or record it again. Raises Skip on 's'."""
    notes = f"exp={args.name} phase={phase} height={height} angle={angle}"
    if args.person:
        notes += f" person={args.person}"
    while True:
        _ask(f"\n{instructions}\n  Enter to start, s to skip {skip}, q to quit:")
        path = _record(args, label, seconds, delay, notes)
        if path is None:
            if _ask("  r to try again, Enter to skip:") == "r":
                continue
            return
        marker = place_missing_marker(path) if label.startswith("fall_") else ""
        if marker == "auto":
            print("  No marker: placed on the largest movement of the capture.")
        report = check_capture(path)
        print(format_report(report))
        row = _row(path, report, phase, height, angle)
        row["marker"] = marker
        hint = " (a weak fall is a result, not a reason to redo)" if label.startswith("fall_") else ""
        answer = input(f"  Enter keeps it{hint}, r records it again, q keeps it and quits: ").strip().lower()
        row["kept"] = 0 if answer == "r" else 1
        _append(args.results, row)
        if answer == "q":
            raise Quit
        if answer != "r":
            return


def _done(args, phase: str, height: str, angle: str) -> int:
    """How many captures of this step results.csv already keeps, so a stopped run can resume."""
    return sum(1 for row in _read(args.results) if row["kept"] == "1" and row["phase"] == phase
               and row["height_m"] == height and row["angle"] == angle)


def _fall_series(args, phase: str, height: str, angle: str, count: int, header: str, what: str,
                 skip: str) -> None:
    """``count`` falls of one configuration, minus those already kept; 's' skips the rest."""
    done = _done(args, phase, height, angle)
    if done >= count:
        print(f"\n{header}: {done} falls already recorded, skipped")
        return
    print(f"\n=== {header} ===")
    try:
        for fall in range(done + 1, count + 1):
            _capture_step(args, args.fall_label, args.fall_seconds, args.start_delay, phase, height, angle,
                          f"{what}: fall {fall}/{count}.\n  During the countdown ({args.start_delay:g} s) get "
                          f"onto the mat. Then stand still about 6 s, fall, and stay still until the capture "
                          f"ends ({args.fall_seconds:g} s). Enter at the impact is optional: without it the "
                          f"marker goes on the largest movement, so keep still before and after the fall.",
                          skip)
    except Skip:
        print(f"  Skipped {skip}.")


# --------------------------------------------------------------------------------------
# Phases

def run_height(args) -> None:
    heights = [f"{height:.2f}" for height in args.heights]
    for height in heights:
        _fall_series(args, "height", height, "0", args.falls,
                     f"Emitter at {height} m (antenna height from the floor)", f"{height} m", "this height")
    if args.reference_falls:
        height = heights[0]
        _fall_series(args, "height-ref", height, "0", args.reference_falls,
                     f"Reference: emitter back at {height} m, to see whether anything drifted",
                     f"Reference at {height} m", "the reference")
    summarize(args)


def run_rotation_link(args) -> None:
    height = f"{args.height:.2f}"
    print(f"\n=== Link sweep at {height} m: no falls, one short capture per angle ===")
    print("    The antenna stays up. Turn the board about its antenna, not about the board's centre, "
          "together with its cable and power bank. 0 = the orientation of the height phase; positive "
          "angles turn counter-clockwise seen from above, negative ones clockwise.")
    for angle in args.angles:
        if _done(args, "rotation-link", height, angle):
            print(f"Angle {angle}: already recorded, skipped")
            continue
        try:
            _capture_step(args, args.state_label, args.state_seconds, args.state_delay, "rotation-link",
                          height, angle,
                          f"Angle {angle}: turn the emitter to {angle} degrees. During the countdown go to your "
                          f"fixed spot, off the line between the boards, and stay still for "
                          f"{args.state_seconds:g} s.", "this angle")
        except Skip:
            print(f"  Skipped angle {angle}.")
    summarize(args)


def best_and_worst(rows: list[dict], height: str) -> tuple[str, str] | None:
    """The angles with the best and the worst RSSI in the link sweep at ``height``."""
    sweep = [row for row in rows if row["phase"] == "rotation-link" and row["kept"] == "1"
             and row["rssi_dbm"] and abs(float(row["height_m"]) - float(height)) < 0.005]
    if not sweep:
        return None
    best = max(sweep, key=lambda row: float(row["rssi_dbm"]))["angle"]
    worst = min(sweep, key=lambda row: float(row["rssi_dbm"]))["angle"]
    return best, worst


def pick_angles(rows: list[dict], height: str) -> list[str]:
    """Where to fall in rotation-falls: the best and the worst angle of the link sweep, then 0."""
    found = best_and_worst(rows, height)
    return list(dict.fromkeys([*found, "0"])) if found else []


def run_rotation_falls(args) -> None:
    height = f"{args.height:.2f}"
    angles = args.angles or pick_angles(_read(args.results), height)
    if not angles:
        sys.exit(f"no link sweep at {height} m in {args.results}: run rotation-link first or give --angles")
    print(f"\nFalls at {height} m, angles {', '.join(angles)}")
    for angle in angles:
        _fall_series(args, "rotation-falls", height, angle, args.falls,
                     f"Emitter at {height} m turned to {angle}", f"Angle {angle}", "this angle")
    summarize(args)


# --------------------------------------------------------------------------------------
# Summary

def _read(results: Path) -> list[dict]:
    if not results.is_file():
        return []
    with results.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


def _cell(value: float | None, unit: str = "") -> str:
    return "-" if value is None else f"{value:.0f}{unit}"


def _table(rows: list[dict], keys: tuple[str, ...]) -> list[tuple[tuple[str, ...], list[float], list[float]]]:
    """Kept rows grouped by ``keys``, in recording order: (key, strengths, RSSIs)."""
    groups: dict[tuple[str, ...], tuple[list[float], list[float]]] = {}
    for row in rows:
        strengths, rssi = groups.setdefault(tuple(row[key] for key in keys), ([], []))
        if row["strength"]:
            strengths.append(float(row["strength"]))
        if row["rssi_dbm"]:
            rssi.append(float(row["rssi_dbm"]))
    return [(key, strengths, rssi) for key, (strengths, rssi) in groups.items()]


def summarize(args) -> None:
    rows = [row for row in _read(args.results) if row["kept"] == "1"]
    if not rows:
        print(f"no results yet in {args.results}")
        return
    print(f"\nResults: {args.results.relative_to(PROJECT_DIR).as_posix()} ({len(rows)} captures kept)")

    # The height comparison uses the normal orientation (angle 0); others are listed apart.
    height_rows = [row for row in rows if row["phase"] == "height" and row["angle"] == "0"]
    other_rows = [row for row in rows if row["phase"] == "height" and row["angle"] != "0"]
    if height_rows:
        print("\nHeight         falls  median   range         RSSI")
        groups = sorted(_table(height_rows, ("height_m",)), key=lambda item: float(item[0][0]))
        for (height,), strengths, rssi in groups:
            spread = f"{min(strengths):g}-{max(strengths):g}x" if strengths else "-"
            print(f"{height + ' m':<14} {len(strengths):<6} {_cell(_median(strengths), 'x'):<8} "
                  f"{spread:<13} {_cell(_median(rssi), ' dBm')}")
        for (height, angle), strengths, rssi in _table(other_rows, ("height_m", "angle")):
            spread = f"{min(strengths):g}-{max(strengths):g}x" if strengths else "-"
            print(f"{height + ' m ' + angle:<14} {len(strengths):<6} {_cell(_median(strengths), 'x'):<8} "
                  f"{spread:<13} {_cell(_median(rssi), ' dBm')}  (other orientation, not compared)")
        medians = [_median(strengths) for _, strengths, _ in groups if strengths]
        if len(medians) > 1 and min(medians) > 0:
            print(f"\nBetween heights: the strongest median is {max(medians) / min(medians):.1f}x the weakest.")
        reference = [row for row in rows if row["phase"] == "height-ref" and row["strength"]]
        if reference:
            height = reference[0]["height_m"]
            first = [float(row["strength"]) for row in height_rows if row["height_m"] == height and row["strength"]]
            end = [float(row["strength"]) for row in reference]
            print(f"Reference at {height} m: median {_cell(_median(first), 'x')} at the start, "
                  f"{_cell(_median(end), 'x')} at the end (more than 2x apart means the session drifted).")

    sweep = [row for row in rows if row["phase"] == "rotation-link"]
    if sweep:
        print("\nLink sweep     angle  RSSI      rate")
        for row in sweep:
            rssi = f"{float(row['rssi_dbm']):.0f} dBm" if row["rssi_dbm"] else "-"
            rate = f"{float(row['rate_hz']):.0f} Hz" if row["rate_hz"] else "-"
            print(f"{row['height_m'] + ' m':<14} {row['angle']:<6} {rssi:<9} {rate}")
        for height in dict.fromkeys(row["height_m"] for row in sweep):
            found = best_and_worst(rows, height)
            if found:
                print(f"At {height} m: best RSSI at {found[0]}, worst at {found[1]}.")

    fall_rows = [row for row in rows if row["phase"] == "rotation-falls"]
    if fall_rows:
        print("\nRotation falls angle  falls  median   range         RSSI")
        for (height, angle), strengths, rssi in _table(fall_rows, ("height_m", "angle")):
            spread = f"{min(strengths):g}-{max(strengths):g}x" if strengths else "-"
            print(f"{height + ' m':<14} {angle:<6} {len(strengths):<6} {_cell(_median(strengths), 'x'):<8} "
                  f"{spread:<13} {_cell(_median(rssi), ' dBm')}")


# --------------------------------------------------------------------------------------

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--name", default="room_hugo_placement",
                        help="Experiment folder under dataset/experiments (default: %(default)s)")
    common.add_argument("--room", default="room_hugo", help="Room written to the captures' metadata")
    common.add_argument("--person", help="Who falls, written to the captures' notes")

    recording = argparse.ArgumentParser(add_help=False, parents=[common])
    recording.add_argument("--port", required=True, help="Receiver port, e.g. /dev/cu.usbmodem11101 or COM19")
    recording.add_argument("--fall-label", default="fall_forward")
    recording.add_argument("--fall-seconds", type=float, default=20)
    recording.add_argument("--start-delay", type=float, default=10,
                           help="Countdown before each fall capture, to get onto the mat (default: 10 s)")

    parser = argparse.ArgumentParser(description="Emitter height and rotation experiment (fall strength).")
    commands = parser.add_subparsers(dest="command", required=True)

    height = commands.add_parser("height", parents=[recording], help="Falls at several emitter heights")
    height.add_argument("--heights", type=float, nargs="+", default=[0.15, 0.65, 1.20],
                        help="Antenna heights in metres, in recording order (default: %(default)s)")
    height.add_argument("--falls", type=int, default=4, help="Falls per height (default: 4)")
    height.add_argument("--reference-falls", type=int, default=2,
                        help="Falls back at the first height at the end (default: 2; 0 for none)")
    height.set_defaults(run=run_height)

    link = commands.add_parser("rotation-link", parents=[recording], help="Link sweep over angles, no falls")
    link.add_argument("--height", type=float, required=True, help="Antenna height in metres")
    link.add_argument("--angles", type=int, nargs="+", default=ANGLES,
                      help="Angles in degrees, antenna up; positive = counter-clockwise seen from above, "
                           "negative = clockwise (default: every 15 degrees, 0 to 180 and -15 to -165)")
    link.add_argument("--state-label", default="standing")
    link.add_argument("--state-seconds", type=float, default=20)
    link.add_argument("--state-delay", type=float, default=8)
    link.set_defaults(run=run_rotation_link)

    falls = commands.add_parser("rotation-falls", parents=[recording], help="Falls at a few angles")
    falls.add_argument("--height", type=float, required=True, help="Antenna height in metres")
    falls.add_argument("--angles", type=int, nargs="+",
                       help="Angles to fall at (default: best and worst RSSI of the link sweep, and 0)")
    falls.add_argument("--falls", type=int, default=3, help="Falls per angle (default: 3)")
    falls.set_defaults(run=run_rotation_falls)

    summary = commands.add_parser("summary", parents=[common], help="Group results.csv")
    summary.set_defaults(run=summarize)

    args = parser.parse_args(argv)
    if getattr(args, "angles", None):
        args.angles = [_angle(angle) for angle in args.angles]  # results.csv keeps angles as text.
    args.data_dir = EXPERIMENTS_DIR / args.name
    args.results = args.data_dir / "results.csv"
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        args.run(args)
    except (Quit, KeyboardInterrupt, EOFError):
        print("\nStopped. Every kept capture is in results.csv; the same command continues where this "
              "one stopped.")
        summarize(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
