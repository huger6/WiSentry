"""Event-level evaluation, post-processing, reports, and the replay/summary CLI.

Window probabilities -> alarms (votes + refractory period) -> matched against the
aligned fall events -> recall, false alarms per hour, latency and severity.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from ml_pipeline.shared.signal import trailing_variance

from .config import REPORT_DIR, PostprocessConfig
from .dataset import CaptureData, Dataset, WindowIndex


# --------------------------------------------------------------------------------------
# Window-level metric
# --------------------------------------------------------------------------------------

def average_precision(labels: np.ndarray, scores: np.ndarray) -> float | None:
    """Area under the precision-recall curve (step interpolation, as scikit-learn)."""
    y = np.asarray(labels, dtype=bool)
    if not y.any():
        return None

    # Rank by score; precision at every rank where a positive appears, then average.
    order = np.argsort(-np.asarray(scores, dtype=float), kind="mergesort")
    hits = y[order]
    precision = np.cumsum(hits) / np.arange(1, hits.size + 1)

    return float(precision[hits].sum() / hits.sum())


# --------------------------------------------------------------------------------------
# Post-processing: probabilities -> alarms
# --------------------------------------------------------------------------------------

def capture_alarms(windows: WindowIndex, probs: np.ndarray, threshold: float,
                   cfg: PostprocessConfig) -> dict[int, np.ndarray]:
    """Alarm times (device µs) per capture.

    An alarm needs ``votes_needed`` of the last ``votes_window`` hops above
    ``threshold``; after an alarm, no new one for ``refractory_s``. Votes never span a
    segment gap.
    """
    alarms: dict[int, np.ndarray] = {}

    for c in np.unique(windows.capture):
        rows = np.flatnonzero(windows.capture == c)
        rows = rows[np.argsort(windows.end_time_us[rows], kind="mergesort")]

        times: list[float] = []
        last = -np.inf          # Refractory state carries across segments of one capture.

        for s in np.unique(windows.segment[rows]):
            seg = rows[windows.segment[rows] == s]
            above = (probs[seg] >= threshold).astype(int)

            # votes[i] = number of hops above threshold among the last `votes_window`.
            votes = np.convolve(above, np.ones(cfg.votes_window, dtype=int))[:above.size]

            for i in np.flatnonzero(votes >= cfg.votes_needed):
                t = float(windows.end_time_us[seg[i]])
                if t - last >= cfg.refractory_s * 1e6:
                    times.append(t)
                    last = t

        alarms[int(c)] = np.asarray(times)

    return alarms


def match_capture(alarm_times: np.ndarray, capture: CaptureData, window_s: float,
                  cfg: PostprocessConfig) -> tuple[list[tuple[str, float | None, float | None]], np.ndarray]:
    """Match alarms to fall events.

    Returns ``([(label, latency_s, alarm_us), ...], false_alarm_times)``; latency and
    alarm are None for a missed fall. Each alarm matches at most one fall.
    """
    used = np.zeros(alarm_times.size, dtype=bool)
    results = []

    falls = sorted((e for e in capture.events if e.is_fall), key=lambda e: e.time_us)
    for event in falls:
        # An alarm counts if it fires between the descent before the impact peak and
        # shortly after the last window that still contains it. An alarm during the
        # descent has a negative latency.
        lo = event.time_us - cfg.match_before_s * 1e6
        hi = event.time_us + (window_s + cfg.match_after_s) * 1e6

        candidates = np.flatnonzero(~used & (alarm_times >= lo) & (alarm_times <= hi))
        if candidates.size:
            used[candidates[0]] = True
            alarm = float(alarm_times[candidates[0]])
            results.append((event.label, (alarm - event.time_us) / 1e6, alarm))
        else:
            results.append((event.label, None, None))

    return results, alarm_times[~used]


# --------------------------------------------------------------------------------------
# Severity (stillness after a detected fall)
# --------------------------------------------------------------------------------------

def _index_of(capture: CaptureData, time_us: float) -> int | None:
    """Signal index of a device time, or None if it falls in a gap."""
    period = 1e6 / capture.fs

    for (a, b), t0 in zip(capture.seg_bounds, capture.seg_t0_us):
        if t0 <= time_us <= t0 + (b - a - 1) * period:
            return int(a + round((time_us - t0) / period))

    return None


def capture_seconds(dataset: Dataset, capture: CaptureData, time_us: float) -> float:
    """Seconds since the start of the capture, on the time axis of the visualization figures.

    The training signal starts after the filter start-up (``transient_s``) has been removed.
    """
    return (time_us - float(capture.seg_t0_us[0])) / 1e6 + dataset.config.transient_s


def severity(capture: CaptureData, alarm_us: float, stillness: float | None, cfg: PostprocessConfig) -> str:
    """'no_recovery' when motion stays below the stillness threshold after the alarm.

    Never suppresses an alarm; it only labels how serious it looks.
    """
    index = _index_of(capture, alarm_us)
    if stillness is None or index is None:
        return "unknown"

    # Look at up to severity_window_s after the alarm, within the same segment.
    segment = int(np.searchsorted(capture.seg_bounds[:, 0], index, side="right") - 1)
    end = min(int(capture.seg_bounds[segment, 1]), index + int(round(cfg.severity_window_s * capture.fs)))
    if end - index < cfg.severity_min_s * capture.fs:
        return "unknown"            # Capture ends too soon after the alarm.

    energy = trailing_variance(capture.signal[index:end].astype(np.float32), round(cfg.gate_window_s * capture.fs))

    return "no_recovery" if float(np.median(energy)) <= stillness else "recovered"


# --------------------------------------------------------------------------------------
# Threshold selection (validation captures only)
# --------------------------------------------------------------------------------------

def event_recall(dataset: Dataset, windows: WindowIndex, probs: np.ndarray, threshold: float,
                 cfg: PostprocessConfig, window_s: float) -> float | None:
    alarms = capture_alarms(windows, probs, threshold, cfg)
    hits = total = 0

    for c, times in alarms.items():
        matches, _ = match_capture(times, dataset.captures[c], window_s, cfg)
        for _, latency, _ in matches:
            total += 1
            hits += latency is not None

    return hits / total if total else None


def choose_threshold(dataset: Dataset, windows: WindowIndex, probs: np.ndarray,
                     cfg: PostprocessConfig, window_s: float) -> float:
    """Highest threshold whose event recall on validation captures reaches the target.

    Returns ``cfg.fixed_threshold`` when it is set. Falls back to 0.5 without validation
    falls, or to the best-recall threshold if the target is never reached.
    """
    if cfg.fixed_threshold is not None:
        return float(cfg.fixed_threshold)

    has_falls = any(e.is_fall for c in np.unique(windows.capture) for e in dataset.captures[c].events)
    if not len(windows) or not has_falls:
        return 0.5

    # Candidates: quantiles of the validation scores, tried from high to low.
    grid = np.unique(np.concatenate([np.quantile(probs, np.linspace(0, 1, 201)), [0.5]]))
    grid = grid[(grid > 0) & (grid < 1)][::-1]

    best, best_recall = 0.5, -1.0
    for threshold in grid:
        recall = event_recall(dataset, windows, probs, float(threshold), cfg, window_s) or 0.0
        if recall >= cfg.target_recall:
            return float(threshold)
        if recall > best_recall:
            best, best_recall = float(threshold), recall

    return best


# --------------------------------------------------------------------------------------
# Metrics
# --------------------------------------------------------------------------------------

def evaluate(dataset: Dataset, windows: WindowIndex, probs: np.ndarray, threshold: float,
             cfg: PostprocessConfig, window_s: float, stillness: float | None = None) -> dict:
    """Event-level and window-level metrics for the captures present in ``windows``."""
    alarms = capture_alarms(windows, probs, threshold, cfg)

    per_label: dict[str, list[int]] = {}        # Fall label -> [detected, total].
    latencies: list[float] = []
    severities: dict[str, Counter] = {}
    false_alarms: Counter[str] = Counter()      # Capture label -> false alarms.
    by_capture: list[dict] = []                 # Captures with false alarms, and when they fired.
    event_counts: Counter[str] = Counter()      # Non-fall event label -> occurrences.
    state_hours = 0.0
    state_fa = 0

    for c, times in alarms.items():
        capture = dataset.captures[c]
        matches, false_times = match_capture(times, capture, window_s, cfg)
        if false_times.size:
            by_capture.append({"capture": capture.stem, "label": capture.label, "room": capture.room,
                               "times_s": [round(capture_seconds(dataset, capture, t), 2) for t in false_times]})

        # Detected and missed falls.
        for label, latency, alarm in matches:
            stats = per_label.setdefault(label, [0, 0])
            stats[1] += 1
            if latency is not None:
                stats[0] += 1
                latencies.append(latency)
                severities.setdefault(label, Counter())[severity(capture, alarm, stillness, cfg)] += 1

        # False alarms; the per-hour rate only uses continuous-state captures.
        false_alarms[capture.label] += int(false_times.size)
        if capture.kind == "state":
            state_hours += capture.duration_s / 3600
            state_fa += int(false_times.size)

        for event in capture.events:
            if not event.is_fall:
                event_counts[event.label] += 1

    detected = sum(v[0] for v in per_label.values())
    total = sum(v[1] for v in per_label.values())

    # Window-level metrics on labeled windows (ignored windows excluded).
    labeled = windows.label != -1
    y = windows.label[labeled] == 1
    predicted = probs[labeled] >= threshold
    tp = int(np.sum(predicted & y))
    fp = int(np.sum(predicted & ~y))
    fn = int(np.sum(~predicted & y))

    latency = None
    if latencies:
        latency = {"median": float(np.median(latencies)), "mean": float(np.mean(latencies))}

    return {
        "threshold": threshold,
        "fall_events": total,
        "fall_detected": detected,
        "fall_recall": detected / total if total else None,
        "recall_per_label": {k: {"detected": v[0], "total": v[1]} for k, v in sorted(per_label.items())},
        "latency_s": latency,
        "false_alarms_by_label": dict(sorted(false_alarms.items())),
        "false_alarms_by_capture": by_capture,
        "false_alarms_total": int(sum(false_alarms.values())),
        "state_hours": state_hours,
        "false_alarms_per_hour": state_fa / state_hours if state_hours else None,
        "false_alarms_per_event": {label: false_alarms.get(label, 0) / n
                                   for label, n in sorted(event_counts.items())},
        "events_by_label": dict(sorted(event_counts.items())),     # So that test runs can be pooled.
        "severity": {k: dict(v) for k, v in sorted(severities.items())},
        "window_ap": average_precision(y, probs[labeled]),
        "window_f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
        "windows": int(len(windows)),
    }


# Fixed thresholds of the operating-point table in every run report.
OPERATING_THRESHOLDS = (0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95)


def operating_points(dataset: Dataset, windows: WindowIndex, probs: np.ndarray, cfg: PostprocessConfig,
                     window_s: float, thresholds: tuple[float, ...] = OPERATING_THRESHOLDS) -> list[dict]:
    """Event counts at each fixed threshold, kept as counts so folds can be summed.

    Per threshold: falls detected and total; false alarms and hours on state captures;
    false alarms and events on confounder captures (event captures without a fall); and
    false alarms inside fall captures, so every alarm is counted once.
    """
    points = []

    for threshold in thresholds:
        point = {"threshold": float(threshold), "fall_events": 0, "fall_detected": 0,
                 "state_hours": 0.0, "state_false_alarms": 0,
                 "confounder_events": 0, "confounder_false_alarms": 0,
                 "fall_capture_false_alarms": 0}

        for c, times in capture_alarms(windows, probs, threshold, cfg).items():
            capture = dataset.captures[c]
            matches, false_times = match_capture(times, capture, window_s, cfg)

            point["fall_events"] += len(matches)
            point["fall_detected"] += sum(latency is not None for _, latency, _ in matches)

            if capture.kind == "state":
                point["state_hours"] += capture.duration_s / 3600
                point["state_false_alarms"] += int(false_times.size)
            elif not matches:
                point["confounder_events"] += len(capture.events)
                point["confounder_false_alarms"] += int(false_times.size)
            else:
                point["fall_capture_false_alarms"] += int(false_times.size)

        points.append(point)

    return points


def pool_operating_points(curves: list[list[dict]]) -> list[dict]:
    """Sum the fold counts at each threshold, then derive recall, false-alarm rates and
    the share of alarms that were falls (alarm precision)."""
    pooled = []

    for points in zip(*curves):
        total = {key: sum(p[key] for p in points) for key in points[0] if key != "threshold"}
        total["threshold"] = points[0]["threshold"]
        total["fall_recall"] = total["fall_detected"] / total["fall_events"] if total["fall_events"] else None
        total["false_alarms_per_hour"] = (total["state_false_alarms"] / total["state_hours"]
                                          if total["state_hours"] else None)
        total["false_alarms_per_confounder"] = (total["confounder_false_alarms"] / total["confounder_events"]
                                                if total["confounder_events"] else None)

        # Every alarm either matched a fall or is a false alarm in one of the three capture kinds.
        total["alarms"] = (total["fall_detected"] + total["state_false_alarms"]
                           + total["confounder_false_alarms"] + total["fall_capture_false_alarms"])
        total["alarm_precision"] = total["fall_detected"] / total["alarms"] if total["alarms"] else None
        pooled.append(total)

    return pooled


def operating_points_by_room(dataset: Dataset, windows: WindowIndex, probs: np.ndarray, cfg: PostprocessConfig,
                             window_s: float) -> dict[str, list[dict]]:
    """``operating_points`` for each room present in ``windows`` ('unknown' for captures without one)."""
    rooms = np.array([dataset.captures[c].room or "unknown" for c in windows.capture])

    return {room: operating_points(dataset, windows.subset(rooms == room), probs[rooms == room], cfg, window_s)
            for room in sorted(set(rooms.tolist()))}


def pool_by_room(curves_by_room: list[dict[str, list[dict]]]) -> dict[str, list[dict]]:
    """Pool per-room curves across folds and seeds, room by room."""
    rooms = sorted({room for curves in curves_by_room for room in curves})

    return {room: pool_operating_points([curves[room] for curves in curves_by_room if room in curves])
            for room in rooms}


def pool(results: list[dict]) -> dict:
    """Pool fold results: sum event counts, keep fold mean/std of rates."""
    def values(key):
        return [r[key] for r in results if r.get(key) is not None]

    events = sum(r["fall_events"] for r in results)
    detected = sum(r["fall_detected"] for r in results)
    hours = sum(r["state_hours"] for r in results)
    state_fa = sum((r["false_alarms_per_hour"] or 0) * r["state_hours"] for r in results)

    summary = {
        "fall_events": events,
        "fall_detected": detected,
        "fall_recall": detected / events if events else None,
        "false_alarms_per_hour": state_fa / hours if hours else None,
        "state_hours": hours,
        "false_alarms_total": sum(r["false_alarms_total"] for r in results),
    }

    # Spread across folds shows how stable the result is.
    for key in ("fall_recall", "window_ap", "window_f1"):
        data = values(key)
        summary[f"{key}_fold_mean"] = float(np.mean(data)) if data else None
        summary[f"{key}_fold_std"] = float(np.std(data)) if data else None

    latencies = [r["latency_s"]["median"] for r in results if r.get("latency_s")]
    summary["latency_median_s"] = float(np.median(latencies)) if latencies else None

    return summary


SPREAD_KEYS = ("fall_recall", "false_alarms_per_hour", "window_ap")


def seed_spread(records: list[dict]) -> dict | None:
    """How much models of the same fold disagree: the standard deviation across seeds, averaged over folds.

    Only folds with at least two seeds count. None when there are none.
    """
    by_fold: dict[str, list[dict]] = {}
    for record in records:
        by_fold.setdefault(record["fold"], []).append(record["result"])

    groups = [results for results in by_fold.values() if len(results) >= 2]
    if not groups:
        return None

    spread: dict = {"folds": len(groups)}
    for key in SPREAD_KEYS:
        stds = [float(np.std(values)) for values in
                ([r[key] for r in results if r.get(key) is not None] for results in groups) if len(values) >= 2]
        spread[key] = float(np.mean(stds)) if stds else None

    return spread


# --------------------------------------------------------------------------------------
# Reports
# --------------------------------------------------------------------------------------

def _fmt(value, digits: int = 3) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.{digits}g}"
    return str(value)


def threshold_rule(postprocess: dict | None) -> str:
    """How a run chose its alarm threshold: 'recall 0.95' or 'fixed 0.9'."""
    post = postprocess or {}
    if post.get("fixed_threshold") is not None:
        return f"fixed {_fmt(float(post['fixed_threshold']))}"
    return f"recall {_fmt(float(post.get('target_recall', PostprocessConfig.target_recall)))}"


def _selection(payload: dict) -> str:
    """The run's rooms ('all' if unrestricted), plus any labels left out."""
    text = ", ".join(payload.get("rooms") or []) or "all"
    excluded = payload.get("exclude_labels")
    return f"{text}; without {', '.join(excluded)}" if excluded else text


def _report_header(run_id: str, payload: dict) -> list[str]:
    dataset = payload["dataset"]
    final_threshold = (payload.get("final") or {}).get("threshold")
    lines = [
        f"# Training run `{run_id}`",
        "",
        f"- Model: `{payload['model']}`; split: `{payload['split']}`; seeds: {payload['seeds']}",
        f"- Dataset: `{dataset['key']}` (band `{dataset['config']['band']}`, "
        f"normalization `{dataset['config']['normalization']}`), "
        f"{dataset['captures']} captures, {dataset['fall_events']} fall events",
        f"- Rooms: {_selection(payload)}",
        f"- Window {payload['window']['window_s']} s, hop {payload['window']['hop_s']} s; gate: {payload['gate']}",
        f"- Threshold: {threshold_rule(payload.get('postprocess'))}; final model {_fmt(final_threshold)}",
    ]

    cost = payload.get("cost")
    if cost:
        lines.append(f"- Parameters: {cost.get('parameters')}; MACs/window: {cost.get('macs_per_window')}; "
                     f"per-hop latency: {_fmt(cost.get('hop_latency_ms'))} ms; "
                     f"train throughput: {_fmt(cost.get('train_windows_per_s'))} windows/s")

    if payload["model"] != "baseline":
        lines.append(f"- Augmentation: time stretch {_time_stretch(payload)}; gain sigma / noise {_gain_noise(payload)}")

    distilled = payload.get("distilled")
    if distilled:
        lines.append(f"- Distillation: each fold also trains one student per seed on the mean probability of its "
                     f"{distilled['teachers']} seed models (teacher share {_fmt(distilled['weight'])}); "
                     "the final model is a student")

    if payload["split"] == "self":
        lines.append("- **Sanity run: trained and tested on the same captures; not a generalization result.**")

    return lines


def _report_pooled(pooled: dict, title: str = "Pooled results", intro: str | None = None) -> list[str]:
    # With several seeds every test capture is replayed once per seed: show its real length too.
    hours = f"{_fmt(pooled['state_hours'])} h"
    distinct = pooled.get("state_hours_distinct")
    if distinct is not None and abs(distinct - pooled["state_hours"]) > 1e-9:
        hours = f"{_fmt(distinct)} h ({_fmt(pooled['state_hours'])} h summed over seeds)"

    lines = ["", f"## {title}", ""] + ([intro, ""] if intro else []) + [
        "| Fall recall (events) | False alarms / h | Window AP (fold mean ± std) | Median latency (s) |",
        "|---|---|---|---|",
        f"| {_fmt(pooled['fall_recall'])} ({pooled['fall_detected']}/{pooled['fall_events']}) | "
        f"{_fmt(pooled['false_alarms_per_hour'])} over {hours} | "
        f"{_fmt(pooled['window_ap_fold_mean'])} ± {_fmt(pooled['window_ap_fold_std'])} | "
        f"{_fmt(pooled['latency_median_s'])} |",
    ]

    spread = pooled.get("seed_spread")
    if spread:
        lines += ["", f"Seed spread: models of the same fold differ by {_fmt(spread['fall_recall'])} in fall recall, "
                      f"{_fmt(spread['false_alarms_per_hour'])} false alarms per hour and "
                      f"{_fmt(spread['window_ap'])} in window AP (standard deviation across seeds, mean over "
                      f"{spread['folds']} folds). Smaller is a more repeatable training."]

    return lines


def _operating_table(points: list[dict]) -> list[str]:
    lines = [
        "| Threshold | Fall recall (events) | False alarms / h (states) | False alarms per non-fall event | "
        "Alarms that were falls |",
        "|---|---|---|---|---|",
    ]

    for p in points:
        precision = "n/a"
        if p.get("alarm_precision") is not None:
            precision = f"{_fmt(p['alarm_precision'])} ({p['fall_detected']}/{p['alarms']})"
        lines.append(f"| {_fmt(p['threshold'])} | {_fmt(p['fall_recall'])} ({p['fall_detected']}/{p['fall_events']}) | "
                     f"{_fmt(p['false_alarms_per_hour'])} | {_fmt(p['false_alarms_per_confounder'])} | "
                     f"{precision} |")

    return lines


def _report_operating_points(points: list[dict], refractory_s: float) -> list[str]:
    return [
        "",
        "## Operating points",
        "",
        "Test folds pooled with one fixed threshold everywhere (`train --threshold`, "
        "`export build --threshold`). Choosing a threshold from this table looks at the test folds, "
        f"so treat that point as slightly optimistic. The {_fmt(refractory_s)} s refractory period caps "
        f"false alarms at {_fmt(3600 / refractory_s)} / h.",
        "",
        "*Alarms that were falls* is the share of all alarms on test captures (state, confounder and "
        "fall captures) that matched a fall. It holds only for this dataset's mix: a real home has far "
        "fewer falls per hour of activity, so the share there is lower.",
        "",
    ] + _operating_table(points)


def _report_ensemble(ensemble: dict, single_ap: float | None) -> list[str]:
    seeds = max(f["seeds"] for f in ensemble["folds"])
    aps = [f["window_ap"] for f in ensemble["folds"] if f["window_ap"] is not None]

    return [
        "",
        "## Seed ensemble",
        "",
        f"Each fold's test captures scored with the mean probability of its {seeds} seed models, as a "
        "receiver running all of them would score them. Compare with the operating points above, "
        f"which score one model at a time. Window AP (fold mean): {_fmt(float(np.mean(aps)) if aps else None)} "
        f"(single models: {_fmt(single_ap)}).",
        "",
    ] + _operating_table(ensemble["operating_points"])


def _report_distilled(distilled: dict) -> list[str]:
    weight = float(distilled["weight"])
    intro = (f"One student per seed and fold, trained on the same captures as the seed models. Its target is "
             f"{_fmt(weight)} × the mean probability of the fold's {distilled['teachers']} seed models (computed on "
             f"the same augmented windows) + {_fmt(1 - weight)} × the label. Each student is a single network, as "
             "the receiver runs it: compare it with the seed models' pooled results and operating points above, "
             "and with the seed ensemble it imitates.")

    return (_report_pooled(distilled["pooled"], "Distilled students", intro)
            + ["", "Operating points of the students:", ""] + _operating_table(distilled["operating_points"]))


def _report_by_room(by_room: dict[str, list[dict]], ensemble_by_room: dict[str, list[dict]] | None,
                    distilled_by_room: dict[str, list[dict]] | None = None) -> list[str]:
    lines = [
        "",
        "## Operating points by room",
        "",
        "The pooled tables above, split by the room of each test capture, so that a model trained on several "
        "rooms can be compared with a single-room model on the same room.",
    ]

    for room, points in by_room.items():
        lines += ["", f"### {room}", ""] + _operating_table(points)
        if ensemble_by_room and room in ensemble_by_room:
            lines += ["", "Seed ensemble:", ""] + _operating_table(ensemble_by_room[room])
        if distilled_by_room and room in distilled_by_room:
            lines += ["", "Distilled students:", ""] + _operating_table(distilled_by_room[room])

    return lines


FALSE_ALARM_CAPTURES_SHOWN = 20      # Rows of the report's worst-captures table.
HARD_NEGATIVE_CAPTURES_SHOWN = 20    # Rows of the report's hardest-negatives table.


def _merge_capture_times(entries: list[dict], merge_s: float) -> list[dict]:
    """Merge per-model entries ``{capture, label, room, times_s}`` by capture.

    Times of different models less than ``merge_s`` apart become one moment, which records
    how many times fell there. ``models`` counts the entries merged into each capture.
    """
    merged: dict[str, dict] = {}
    for entry in entries:
        item = merged.setdefault(entry["capture"], {"capture": entry["capture"], "label": entry["label"],
                                                    "room": entry["room"], "times_s": [], "models": 0})
        item["times_s"] += entry["times_s"]
        item["models"] += 1

    for item in merged.values():
        moments: list[list[float]] = []
        for time in sorted(item["times_s"]):
            if moments and time - moments[-1][-1] < merge_s:
                moments[-1].append(time)
            else:
                moments.append([time])
        item["moments"] = [{"time_s": round(float(np.mean(m)), 1), "count": len(m)} for m in moments]

    return sorted(merged.values(), key=lambda item: (-len(item["times_s"]), item["capture"]))


def false_alarm_captures(folds: list[dict], merge_s: float = 1.0) -> list[dict]:
    """Captures with false alarms across folds and seeds, worst first.

    Alarms of different seed models less than ``merge_s`` apart are merged into one moment,
    which records how many alarms fell there.
    """
    tested: Counter[str] = Counter(stem for fold in folds for stem in fold.get("test_captures", []))
    entries = [entry for fold in folds for entry in fold["result"].get("false_alarms_by_capture") or []]

    return [{"capture": item["capture"], "label": item["label"], "room": item["room"],
             "false_alarms": len(item["times_s"]), "models_fired": item["models"],
             "models_tested": tested[item["capture"]],
             "moments": [{"time_s": m["time_s"], "alarms": m["count"]} for m in item["moments"]]}
            for item in _merge_capture_times(entries, merge_s)]


def hard_negative_captures(folds: list[dict], merge_s: float = 1.0) -> list[dict]:
    """Captures holding the negatives boosted by each fold model's last mining pass, most first."""
    entries = [entry for fold in folds for entry in (fold.get("training") or {}).get("hard_negatives") or []]

    return _merge_capture_times(entries, merge_s)


def _report_false_alarm_captures(folds: list[dict], limit: int = FALSE_ALARM_CAPTURES_SHOWN) -> list[str]:
    rows = false_alarm_captures(folds)
    if not rows:
        return []

    lines = [
        "",
        "## Captures with the most false alarms",
        "",
        "Every false alarm of every fold and seed, at each fold's threshold. *When* is the alarm time in seconds "
        "since the capture start, on the time axis of the figures in `docs/generated/figures/` and of "
        "`evaluate replay`. An alarm fires at the end of the window that triggered it, so the movement that caused "
        "it lies about 1–3.5 s earlier. Alarms of different seeds less than 1 s apart are merged; ×N counts them.",
        "",
        "| Capture | Label | Room | False alarms | Models that fired | When (s) |",
        "|---|---|---|---|---|---|",
    ]

    for row in rows[:limit]:
        when = ", ".join(f"{m['time_s']}" + (f" ×{m['alarms']}" if m["alarms"] > 1 else "") for m in row["moments"])
        lines.append(f"| `{row['capture']}` | {row['label']} | {row['room'] or '-'} | {row['false_alarms']} | "
                     f"{row['models_fired']}/{row['models_tested']} | {when} |")

    if len(rows) > limit:
        lines += ["", f"{len(rows) - limit} more captures with false alarms are listed in the JSON report "
                      "(`false_alarms_by_capture` of each fold)."]

    return lines


def _report_hard_negatives(folds: list[dict], train_config: dict | None,
                           limit: int = HARD_NEGATIVE_CAPTURES_SHOWN) -> list[str]:
    rows = hard_negative_captures(folds)
    if not rows:
        return []

    train = train_config or {}
    every, share = train.get("mining_every", "?"), train.get("mining_fraction")
    floor, weight = train.get("mining_min_prob", "?"), train.get("mining_weight", "?")
    share_text = f"{share:.0%}" if isinstance(share, (int, float)) else "?"
    # Runs from before the field existed mined every capture.
    scope = "training captures" if train.get("mining_fall_captures", True) else "training captures without a fall"

    lines = [
        "",
        "## Hardest training negatives",
        "",
        f"Every {every} epochs, each model scored the non-fall windows of its {scope}, and the hardest "
        f"{share_text} (p(fall) at least {floor}) were drawn {weight}× more often until the next pass. This table "
        "lists those of each model's last pass. *When* is the end of the highest-scoring window of each moment, on "
        "the same time axis as the false-alarm table; the movement lies within the 4 s before it. **If one of them "
        "is a fall, its marker is missing or misaligned.** Moments of different models less than 1 s apart are "
        "merged; ×N counts them.",
        "",
        "| Capture | Label | Room | Models that mined it | When (s) |",
        "|---|---|---|---|---|",
    ]

    for row in rows[:limit]:
        when = ", ".join(f"{m['time_s']}" + (f" ×{m['count']}" if m["count"] > 1 else "") for m in row["moments"])
        lines.append(f"| `{row['capture']}` | {row['label']} | {row['room'] or '-'} | {row['models']} | {when} |")

    if len(rows) > limit:
        lines += ["", f"{len(rows) - limit} more captures are listed in the JSON report "
                      "(`training.hard_negatives` of each fold)."]

    return lines


def _report_folds(folds: list[dict]) -> list[str]:
    lines = [
        "",
        "## Folds",
        "",
        "| Fold | Seed | Threshold | Recall | FA/h | FA by label | Window AP | Gate open |",
        "|---|---|---|---|---|---|---|---|",
    ]

    for fold in folds:
        r = fold["result"]
        seed = f"{fold['seed']} (student)" if fold.get("distilled") else fold["seed"]
        lines.append(f"| {fold['fold']} | {seed} | {_fmt(r['threshold'])} | "
                     f"{_fmt(r['fall_recall'])} ({r['fall_detected']}/{r['fall_events']}) | "
                     f"{_fmt(r['false_alarms_per_hour'])} | {r['false_alarms_by_label'] or '-'} | "
                     f"{_fmt(r['window_ap'])} | {_fmt(fold.get('gate_open_fraction'))} |")

    return lines


def write_report(run_id: str, payload: dict, report_dir: Path = REPORT_DIR) -> Path:
    """Write ``<run_id>.json`` (everything) and ``<run_id>.md`` (readable summary)."""
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / f"{run_id}.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    lines = _report_header(run_id, payload)
    lines += _report_pooled(payload["pooled"])
    if payload.get("operating_points"):
        refractory = (payload.get("postprocess") or {}).get("refractory_s", PostprocessConfig.refractory_s)
        lines += _report_operating_points(payload["operating_points"], refractory)
    if payload.get("ensemble"):
        lines += _report_ensemble(payload["ensemble"], payload["pooled"].get("window_ap_fold_mean"))
    distilled = payload.get("distilled")
    if distilled:
        lines += _report_distilled(distilled)
    if payload.get("operating_points_by_room"):
        ensemble_by_room = (payload.get("ensemble") or {}).get("operating_points_by_room")
        lines += _report_by_room(payload["operating_points_by_room"], ensemble_by_room,
                                 (distilled or {}).get("operating_points_by_room"))
    # The capture tables describe the seed models; the folds table lists the students too.
    lines += _report_false_alarm_captures(payload["folds"])
    lines += _report_hard_negatives(payload["folds"], payload.get("train_config"))
    lines += _report_folds(payload["folds"] + ((distilled or {}).get("folds") or []))

    if payload.get("warnings"):
        lines += ["", "## Warnings", ""] + [f"- {warning}" for warning in payload["warnings"]]

    path = report_dir / f"{run_id}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return path


def _time_stretch(payload: dict) -> str:
    """Training time-stretch range of a network run: '-' for the baseline, 'off' without augmentation."""
    if payload["model"] == "baseline":
        return "-"

    train = payload.get("train_config") or {}
    if train.get("augment") is False:
        return "off"

    stretch = (train.get("augment_config") or {}).get("time_stretch")
    return _fmt(float(stretch)) if stretch is not None else "n/a"


def _gain_noise(payload: dict) -> str:
    """Spread of the random window gain and the added noise of a network run, as 'gain / noise'.

    '-' for the baseline, 'off' without augmentation, 'n/a' when the report does not record them.
    """
    if payload["model"] == "baseline":
        return "-"

    train = payload.get("train_config") or {}
    if train.get("augment") is False:
        return "off"

    augment = train.get("augment_config") or {}
    gain, noise = augment.get("global_gain_sigma"), augment.get("noise_fraction")
    if gain is None or noise is None:
        return "n/a"
    return f"{_fmt(float(gain))} / {_fmt(float(noise))}"


def _mining(payload: dict) -> str:
    """Epochs between hard-negative mining passes and which captures they score.

    '-' for the baseline, 'off' when disabled or older. Runs from before ``mining_fall_captures``
    existed mined every capture.
    """
    if payload["model"] == "baseline":
        return "-"

    train = payload.get("train_config") or {}
    every = train.get("mining_every") or 0
    if not every:
        return "off"
    return f"{every} (all)" if train.get("mining_fall_captures", True) else f"{every} (no falls)"


def _ema(payload: dict) -> str:
    """Horizon of the weight moving average in epochs: '-' for the baseline, 'off' when disabled or older."""
    if payload["model"] == "baseline":
        return "-"

    epochs = (payload.get("train_config") or {}).get("ema_epochs") or 0
    return _fmt(float(epochs)) if epochs else "off"


def _seed_spread(pooled: dict, folds: list[dict]) -> str:
    """Standard deviation across seeds of a fold, as 'recall / FA/h'; '-' for single-seed runs.

    Older reports lack ``pooled.seed_spread``; it is then computed from their folds.
    """
    spread = pooled.get("seed_spread") or seed_spread(folds)
    if not spread:
        return "-"
    return f"{_fmt(spread['fall_recall'], 2)} / {_fmt(spread['false_alarms_per_hour'], 2)}"


def _match_before(payload: dict) -> str:
    """How long before a fall's impact peak an alarm still detects it (0.5 s until 2026-11-28)."""
    return _fmt((payload.get("postprocess") or {}).get("match_before_s", 0.5))


def _summary_row(payload: dict, model: str, pooled: dict, folds: list[dict]) -> str:
    """One row of the comparison table: the run's settings with the results of ``pooled``."""
    cost = payload.get("cost") or {}
    final_threshold = (payload.get("final") or {}).get("threshold")

    return (f"| `{payload['run_id']}` | {model} | {payload['split']} | {_selection(payload)} | "
            f"{payload['dataset']['config']['band']} | {payload['window']['window_s']} | "
            f"{_time_stretch(payload)} | {_gain_noise(payload)} | {_mining(payload)} | {_ema(payload)} | "
            f"{_match_before(payload)} | "
            f"{threshold_rule(payload.get('postprocess'))} ({_fmt(final_threshold)}) | "
            f"{_fmt(pooled['fall_recall'])} | {_fmt(pooled['false_alarms_per_hour'])} | "
            f"{_fmt(pooled['window_ap_fold_mean'])} | {_seed_spread(pooled, folds)} | "
            f"{_fmt(pooled['latency_median_s'])} | {cost.get('parameters', '-')} | {cost.get('macs_per_window', '-')} |")


def summarize_reports(report_dir: Path = REPORT_DIR) -> Path:
    """One comparison table over every run report in ``report_dir``."""
    report_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for path in sorted(report_dir.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if "pooled" not in payload:
            continue                    # Not a run report.

        # A distilled run adds a row for its students, which are what its final model is.
        rows.append(_summary_row(payload, payload["model"], payload["pooled"], payload.get("folds") or []))
        distilled = payload.get("distilled")
        if distilled:
            rows.append(_summary_row(payload, f"{payload['model']} (distilled)", distilled["pooled"],
                                     distilled.get("folds") or []))

    header = [
        "# Training run comparison",
        "",
        "Threshold: how each run chose it (target validation recall, or fixed), and the final model's value. "
        "Time stretch: the training augmentation range (±), networks only. Gain / noise: spread (sigma) of the "
        "random log-normal gain applied to each training window, and the Gaussian noise added relative to the "
        "window's RMS; networks only. Mining: epochs between hard-negative "
        "mining passes, and whether they scored every training capture (all) or only those without a fall "
        "(no falls); networks only. EMA: horizon in epochs of the weight moving average that is validated and "
        "kept; networks only. Before (s): how long before a fall's impact peak an alarm still detects it; "
        "runs with 1.5 also ignore the windows that end in that span. Runs with different values are not "
        "comparable. Seed spread: how much models of the same fold disagree (standard deviation across seeds "
        "of fall recall / false alarms per hour, mean over folds). A run trained with `--distill` has a second "
        "row, *(distilled)*, with its students: one network each, trained to imitate the fold's seed models; "
        "its final model is a student.",
        "",
        "| Run | Model | Split | Rooms | Band | Window (s) | Time stretch | Gain / noise | Mining | EMA | Before (s) | "
        "Threshold | Fall recall | FA/h | Window AP | Seed spread | Latency (s) | Params | MACs/window |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]

    target = report_dir / "summary.md"
    target.write_text("\n".join(header + rows) + "\n", encoding="utf-8")

    return target


# --------------------------------------------------------------------------------------
# Replay (one capture through a saved run, with a plot)
# --------------------------------------------------------------------------------------

def _replay_dataset(run, capture_path: Path, run_dir: Path):
    """Process one raw capture exactly as the run's training data was processed."""
    from .dataset import CaptureData as CaptureType
    from .dataset import Dataset as DatasetType
    from .dataset import Event, _process_capture, load_parsed
    from .labels import LabelCatalog, read_label_catalog

    cfg = run.dataset_config

    # A capture in an unknown label folder is treated as an unlabeled state capture.
    catalog = read_label_catalog()
    label = capture_path.parent.name
    if label not in catalog.events and label not in catalog.states:
        catalog = LabelCatalog(catalog.events, catalog.states + (label,))

    # Use the run's subcarrier mask (not a new global mask) so the columns match.
    raw_dir = capture_path.parent.parent
    parsed = load_parsed(capture_path, raw_dir, run_dir / "replay_cache", cfg.max_discarded_fraction)
    subcarriers = np.asarray(run.card["subcarriers"])
    meta, arrays = _process_capture(capture_path, raw_dir, parsed, subcarriers, cfg, catalog)

    capture = CaptureType(
        stem=meta["stem"],
        label=meta["label"],
        kind=meta["kind"],
        path=meta["path"],
        signal=arrays["signal"],
        seg_bounds=arrays["seg_bounds"],
        seg_t0_us=arrays["seg_t0_us"],
        fs=cfg.target_fs,
        events=[Event(**e) for e in meta["events"]],
    )

    return DatasetType(cfg, "replay", subcarriers.tolist(), run.channels, [capture], [], [], run_dir)


def _plot_replay(run, capture: CaptureData, windows: WindowIndex, probs: np.ndarray, threshold: float,
                 alarms: np.ndarray, target: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Same time axis as the figures and the reports: the trimmed filter start-up is added back.
    t0 = float(capture.seg_t0_us[0])
    start_s = run.card.get("dataset_config", {}).get("transient_s", 0.0)

    def seconds(time_us):
        return (time_us - t0) / 1e6 + start_s

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(seconds(windows.end_time_us), probs, lw=1, label="p(fall) at window end")
    ax.axhline(threshold, ls="--", color="gray", label=f"threshold {threshold:.3g}")

    for i, alarm in enumerate(alarms):
        ax.axvline(seconds(alarm), color="tab:red", lw=1.5, label="alarm" if i == 0 else None)

    for i, event in enumerate(capture.events):
        ax.axvline(seconds(event.time_us), color="black", ls=":", label="aligned event" if i == 0 else None)
        ax.axvline(seconds(event.marker_us), color="tab:green", ls=":", alpha=.7, label="marker" if i == 0 else None)

    ax.set_xlabel("Time since capture start (s)")
    ax.set_ylabel("p(fall)")
    ax.set_ylim(-0.02, 1.02)
    ax.set_title(f"{run.card['run_id']} | {capture.label}/{capture.stem}")
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()

    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target, dpi=120)
    plt.close(fig)


def replay(run_dir: Path, capture_path: Path, output: Path | None = None) -> Path:
    """Replay one raw capture through a saved run and plot probability, alarms and events."""
    from .dataset import build_windows
    from .registry import load_run

    run = load_run(run_dir)
    dataset = _replay_dataset(run, capture_path, run_dir)
    capture = dataset.captures[0]

    # Same windows, post-processing, threshold and gate as the saved run.
    windows = build_windows(dataset, run.window_config, run.model_config)
    probs = run.predict(dataset, windows, np.ones(len(windows), dtype=bool))
    post = PostprocessConfig(**run.card["postprocess"])
    threshold = float(run.card["threshold"])

    gate = run.card.get("gate_threshold")
    if gate is not None:
        from .features import window_peak_energy
        peak = window_peak_energy(dataset, windows, post.gate_window_s)
        probs = np.where(peak >= gate, probs, 0.0)

    alarms = capture_alarms(windows, probs, threshold, post).get(0, np.zeros(0))

    target = output or REPORT_DIR / "replays" / run.card["run_id"] / f"{capture.stem}.png"
    _plot_replay(run, capture, windows, probs, threshold, alarms, target)

    if alarms.size:
        t0 = float(capture.seg_t0_us[0])
        print(f"{len(alarms)} alarm(s) at " + ", ".join(f"{(a - t0) / 1e6:.2f} s" for a in alarms))
    else:
        print("No alarms")

    return target


# --------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Replay captures through trained runs or compare run reports.")
    sub = parser.add_subparsers(dest="command", required=True)

    rep = sub.add_parser("replay", help="Plot a saved run's output over one raw capture")
    rep.add_argument("run", help="Run directory, or run id under models/runs or models/registry")
    rep.add_argument("capture", type=Path, help="Raw capture CSV (dataset/raw/<label>/<stem>.csv)")
    rep.add_argument("--output", type=Path)

    sub.add_parser("summary", help="Write docs/generated/training/summary.md comparing all runs")

    args = parser.parse_args(argv)

    if args.command == "summary":
        print(f"Summary written to {summarize_reports()}")
        return 0

    from .registry import resolve_run
    print(f"Replay written to {replay(resolve_run(args.run), args.capture, args.output)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
