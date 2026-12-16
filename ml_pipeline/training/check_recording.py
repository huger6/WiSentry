"""Quick check of freshly recorded captures, meant to run right after each recording.

For each capture it reports what training will see: where each F9 marker lands after
alignment, how strongly each fall stands out, other movements in the capture, and the link
(RSSI, CSI rate, gaps). One capture is processed with the training filters and its own
subcarrier mask, so a check takes about a second and writes nothing.

    python -m ml_pipeline.training.check_recording              # the latest capture
    python -m ml_pipeline.training.check_recording --last 5
    python -m ml_pipeline.training.check_recording --from 855   # every capture from test855 on
    python -m ml_pipeline.training.check_recording dataset\\raw\\fall_forward\\test800_....csv

Fall strength is the fall's motion-energy peak divided by the capture's median. Falls in a
usable placement reach about 10x or more (dataset/data_per_label.md, "Board placement").
Times are seconds since the first CSI frame, as in the figures and `evaluate replay`.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from ml_pipeline.preprocessing.sampling import timestamp_us
from ml_pipeline.shared.captures import mean_rssi, meta_path, read_meta
from ml_pipeline.shared.csi_reader import read_csi_capture

from .config import LABELS_FILE, RAW_DIR, DatasetConfig
from .dataset import GENERATION, ParsedCapture, _align_markers, _filter_segments, discover_captures
from .labels import read_label_catalog, read_markers

STRONG_FALL = 10.0        # Fall peak / capture median that a good placement reaches.
WEAK_FALL = 6.0           # Below this a fall is about as strong as walking.
EVENT_SPAN_S = 1.5        # "Other movement" is looked for outside this span around each event.
LATE_MARKER_S = 1.7       # F9 this long after the peak is close to the alignment limit.
MIN_BEFORE_S = 4.0        # A fall needs 1 s of filter start-up plus 3 s of signal before it.
MIN_AFTER_S = 3.5         # ... and this much after it for full positive windows.
MIN_STATE_S = 120.0       # State captures last 2-5 min (random 5-10 min).
EVENT_SPACING_S = 15.0    # Events of one capture closer than this get merged.
MIN_RATE_HZ = 90.0        # The receiver should deliver about 100 CSI frames per second.


def check_capture(path: Path, cfg: DatasetConfig = DatasetConfig(), labels_file: Path = LABELS_FILE) -> dict:
    """Check one raw capture. Returns a report with ``problems`` (fix or re-record) and ``notes``."""
    path = Path(path)
    label = path.parent.name
    meta = read_meta(meta_path(path))
    rssi = mean_rssi(meta)
    report = {
        "capture": path.stem,
        "label": label,
        "kind": None,
        "session": meta.get("session") or {},
        "rssi_dbm": rssi,
        "rate_hz": (meta.get("measured") or {}).get("effective_sampling_hz"),
        "duration_s": None,
        "events": [],
        "problems": [],
        "notes": [],
    }
    problems, notes = report["problems"], report["notes"]

    # Label and metadata.
    catalog = read_label_catalog(labels_file)
    try:
        report["kind"] = catalog.kind(label)
    except KeyError:
        problems.append(f"label '{label}' is not in dataset/labels.md: training excludes this capture")
    if not meta:
        notes.append("no .meta.json found")
    elif not report["session"].get("room"):
        problems.append("no room in the session metadata")
    gaps =len(meta.get("disconnect_gaps") or []) + int(meta.get("unexplained_sequence_gaps") or 0)
    if gaps:
        notes.append(f"{gaps} disconnection(s) or unexplained sequence gap(s) in the metadata")

    # Signal, with the training filters.
    try:
        read = read_csi_capture(path, cfg.max_discarded_fraction, drop_null=False)
    except (OSError, ValueError) as error:
        problems.append(f"unreadable capture: {error}")
        return report
    stamps = np.asarray([timestamp_us(row[1]) for row in read.metadata], dtype=np.int64)
    if stamps.size < 2:
        problems.append("almost no CSI frames")
        return report
    parsed = ParsedCapture(read.amplitudes.astype(np.float32), stamps, np.asarray(read.active_mask, dtype=bool), "")
    pieces, bounds, t0s, energies = _filter_segments(parsed, np.flatnonzero(parsed.active), cfg)
    report["duration_s"] = round(float(stamps[-1] - stamps[0]) / 1e6, 1)
    # Frames per second over the whole capture. The metadata's rate comes from the longest
    # gap-free stretch, which reads absurdly high when the link only delivers bursts.
    if report["duration_s"] > 0:
        report["rate_hz"] = (stamps.size - 1) / (float(stamps[-1] - stamps[0]) / 1e6)
        if report["rate_hz"] < MIN_RATE_HZ:
            problems.append(f"only {report['rate_hz']:.0f} CSI frames per second (expected about 100): "
                            f"the link is failing, fix it before recording more")
    if not pieces:
        problems.append(f"no stretch of at least {cfg.min_segment_s + cfg.transient_s:g} s without gaps")
        return report
    if len(pieces) > 1:
        notes.append(f"{len(pieces)} segments: the CSI has gaps")

    energy = np.concatenate(energies)
    median = max(float(np.median(energy)), 1e-12)
    span = int(round(EVENT_SPAN_S * cfg.target_fs))

    if report["kind"] == "state":
        if report["duration_s"] < MIN_STATE_S:
            problems.append(f"only {report['duration_s']:g} s: state captures last 2-5 min")
        if read_markers(path.with_name(f"{path.stem}.events.csv")):
            notes.append("F9 markers are ignored in state captures")
        report["activity"] = round(float(np.percentile(energy, 99)) / median, 1)
        return report
    if report["kind"] != "event":
        return report

    # Events: the same marker alignment as training.
    seg_bounds = np.asarray(bounds, dtype=np.int64)
    seg_t0 = np.asarray(t0s, dtype=np.float64)
    events, dropped = _align_markers(path, label, catalog, seg_bounds, seg_t0, energies, cfg)
    is_fall = catalog.is_fall(label)
    if dropped:
        problems.append(f"{dropped} F9 marker(s) in a gap or in the first second: ignored by training")
    if not events:
        problems.append("no usable F9 marker: training excludes this capture")
        return report
    if is_fall and len(events) + dropped > 1:
        problems.append(f"{len(events) + dropped} F9 markers: a fall capture holds one fall and one marker")

    outside = np.ones(energy.size, dtype=bool)
    for event in events:
        outside[max(0, event.sample - span):event.sample + span + 1] = False
    other = float(energy[outside].max()) / median if outside.any() else 0.0
    # In fall_recovered the person gets up after the fall, often with more movement than the
    # fall itself; only movement before the fall competes with it.
    rival = other
    if label == "fall_recovered":
        before = outside.copy()
        before[min(event.sample for event in events):] = False
        rival = float(energy[before].max()) / median if before.any() else 0.0

    for event in events:
        item = {
            "at_s": round((event.time_us - stamps[0]) / 1e6, 2),
            "marker_s": round((event.marker_us - stamps[0]) / 1e6, 2),
            "lag_s": round(event.offset_s, 2),          # Positive: F9 after the peak.
            "strength": round(float(energy[event.sample]) / median, 1),
            "other": round(other, 1),
        }
        report["events"].append(item)
        where = f"event at {item['at_s']:.1f} s"

        if item["lag_s"] >= cfg.marker_before_s - 0.05:
            problems.append(f"{where}: the peak is at the start of the search window, so the movement may "
                            f"be more than {cfg.marker_before_s:g} s before F9 (press at impact)")
        elif item["lag_s"] >= LATE_MARKER_S:
            notes.append(f"{where}: F9 {item['lag_s']:.1f} s after the peak, close to the "
                         f"{cfg.marker_before_s:g} s limit (press at impact)")
        if item["lag_s"] <= -(cfg.marker_after_s - 0.05):
            problems.append(f"{where}: the peak is at the end of the search window (F9 too early?)")

        if not is_fall:
            continue
        if item["strength"] < WEAK_FALL:
            problems.append(f"{where}: weak fall ({item['strength']:g}x the capture median; aim for "
                            f"{STRONG_FALL:g}x or more)")
        elif item["strength"] < STRONG_FALL:
            notes.append(f"{where}: borderline fall ({item['strength']:g}x; aim for {STRONG_FALL:g}x or more)")
        if rival >= item["strength"]:
            problems.append(f"{where}: another movement in this capture ({rival:.0f}x) is as strong as the fall "
                            f"(keep still before and after it)")
        if item["at_s"] < MIN_BEFORE_S:
            problems.append(f"{where}: only {item['at_s']:.1f} s after the start (stand still for 6 s first)")
        if report["duration_s"] - item["at_s"] < MIN_AFTER_S:
            problems.append(f"{where}: too close to the end of the capture")

    times = [item["at_s"] for item in report["events"]]
    if not is_fall and any(b - a < EVENT_SPACING_S for a, b in zip(times, times[1:])):
        notes.append(f"events less than {EVENT_SPACING_S:g} s apart get merged")
    return report


def check_falls(raw_dir: Path = RAW_DIR, labels_file: Path = LABELS_FILE) -> list[dict]:
    """check_capture's report of every fall capture in ``raw_dir``, in name order."""
    catalog = read_label_catalog(labels_file)
    return [check_capture(path, labels_file=labels_file) for path in discover_captures(raw_dir)
            if catalog.is_fall(path.parent.name)]


def largest_peak_us(path: Path, cfg: DatasetConfig = DatasetConfig(), skip_s: float = 0.0) -> int | None:
    """Device time of the capture's largest motion-energy peak after its first ``skip_s``
    seconds, or None if nothing is usable.

    For event captures recorded without a marker (F9 or Enter not pressed): with the person
    still before and after the event, this peak is the event, and a marker placed on it gives
    the same alignment as one pressed at the impact. ``skip_s`` leaves out getting into position.
    """
    try:
        read = read_csi_capture(Path(path), cfg.max_discarded_fraction, drop_null=False)
    except (OSError, ValueError):
        return None
    stamps = np.asarray([timestamp_us(row[1]) for row in read.metadata], dtype=np.int64)
    if stamps.size < 2:
        return None
    parsed = ParsedCapture(read.amplitudes.astype(np.float32), stamps, np.asarray(read.active_mask, dtype=bool), "")
    _, _, t0s, energies = _filter_segments(parsed, np.flatnonzero(parsed.active), cfg)
    period = 1e6 / cfg.target_fs
    best = None                                   # (energy, device time)
    for t0, energy in zip(t0s, energies):
        times = t0 + np.arange(energy.size) * period
        usable = np.flatnonzero(times >= stamps[0] + skip_s * 1e6)
        if usable.size:
            index = usable[int(np.argmax(energy[usable]))]
            if best is None or energy[index] > best[0]:
                best = (float(energy[index]), int(round(times[index])))
    if best is None and skip_s and energies:
        return largest_peak_us(path, cfg)         # Nothing after skip_s (a short or reset capture).
    return None if best is None else best[1]


def format_report(report: dict) -> str:
    """Human-readable lines for one capture report."""
    session = report["session"]
    place = session.get("room") or "no room"
    if session.get("setup"):
        place += f" / setup {session['setup']}"
    elif session.get("router_position") or session.get("esp32_position"):
        place += f" / receiver '{session.get('esp32_position', '?')}', emitter '{session.get('router_position', '?')}'"
    link = []
    if report["duration_s"] is not None:
        link.append(f"{report['duration_s']:g} s")
    if report["rssi_dbm"] is not None:
        link.append(f"RSSI {report['rssi_dbm']:.0f} dBm")
    if report["rate_hz"] is not None:
        link.append(f"{report['rate_hz']:.0f} Hz")
    lines = [f"{report['capture']}  {report['label']}  {place}  ({', '.join(link)})"]

    fall = report["label"].startswith("fall_")
    for item in report["events"]:
        verdict = ""
        if fall:
            verdict = ("STRONG" if item["strength"] >= STRONG_FALL else
                       "borderline" if item["strength"] >= WEAK_FALL else "WEAK")
            verdict = f"  -> {verdict}"
        lines.append(f"  {'fall' if fall else 'event'} at {item['at_s']:.1f} s (F9 at {item['marker_s']:.1f} s, "
                     f"{item['lag_s']:+.1f} s): {item['strength']:g}x the capture median; largest other "
                     f"movement {item['other']:g}x{verdict}")
    if "activity" in report:
        lines.append(f"  activity (99th percentile / median): {report['activity']:g}x")
    lines += [f"  !! {problem}" for problem in report["problems"]]
    lines += [f"  -- {note}" for note in report["notes"]]
    if not report["problems"]:
        lines.append("  OK")
    return "\n".join(lines)


def _latest(raw_dir: Path, last: int | None, first_generation: int | None) -> list[Path]:
    """Captures under ``raw_dir`` ordered by generation: the last ``last``, or from ``first_generation`` on."""
    found = []
    for path in raw_dir.glob("*/test*.csv"):
        match = GENERATION.match(path.stem)
        if match and not path.name.endswith(".events.csv"):
            found.append((int(match.group(1)), path))
    found.sort()
    if first_generation is not None:
        return [path for generation, path in found if generation >= first_generation]
    return [path for _, path in found[-(last or 1):]]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check freshly recorded captures: fall strength, F9 timing, link.")
    parser.add_argument("captures", nargs="*", type=Path, help="Capture CSVs (default: the latest one)")
    parser.add_argument("--last", type=int, metavar="N", help="Check the latest N captures")
    parser.add_argument("--from", dest="first", type=int, metavar="GEN",
                        help="Check every capture from test<GEN> on")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    args = parser.parse_args(argv)

    paths = args.captures or _latest(args.raw_dir, args.last, args.first)
    if not paths:
        print(f"no captures found under {args.raw_dir}")
        return 1

    reports = []
    for path in paths:
        report = check_capture(path)
        reports.append(report)
        print(format_report(report))
        print()

    strengths = [item["strength"] for r in reports if r["label"].startswith("fall_") for item in r["events"]]
    if len(reports) > 1:
        flagged = sum(1 for r in reports if r["problems"])
        line = f"{len(reports)} captures, {flagged} with problems"
        if strengths:
            weak = sum(1 for s in strengths if s < WEAK_FALL)
            line += (f"; {len(strengths)} falls, median strength {np.median(strengths):.0f}x "
                     f"(range {min(strengths):g}-{max(strengths):g}x), {weak} weak")
        print(line)
    return 1 if any(r["problems"] for r in reports) else 0


if __name__ == "__main__":
    raise SystemExit(main())
