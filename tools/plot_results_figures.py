"""Figures for the paper's results section (V), drawn from the run reports in docs/generated/training.

    python tools/plot_results_figures.py [--threshold 0.7] [--out DIR]

The runs and the threshold come from tools/paper_config.py: after training new runs on new captures, name them
there and draw the figures again. Writes each figure as PNG (300 dpi) and SVG to docs/paper/figures/results/:

operating_points.*        recall against false alarms (FA) per hour and per non-fall event, at every threshold
operating_points_rooms.*  recall against FA per hour in each room
thresholds.*              recall, FA per hour and FA per non-fall event against the alarm threshold
recall_types_rooms.*      recall by fall type and by room
false_alarms.*            FA per hour of each state, and FA per event of each non-fall event
generalization.*          recall and FA per hour by room, for single networks trained on that room only, on all
                          four rooms, and on the other three (the room left out)
severity.*                what the severity test reported after the detected falls

Models: the feature baseline and, from the final run, single networks (the teachers), the ensemble of their seeds
and the distilled students. A run's results pool its test runs (folds x seeds). The curves start at the threshold
0.05: below it the alarm hardly stops, and its refractory period hides the falls. The results by fall type,
false-alarm source and severity exist only at the threshold the run used.
Sized for a 16 cm text width (6.3 in), 7-8 pt text.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from operator import itemgetter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from ml_pipeline.shared.rooms import current_room_name  # noqa: E402
from ml_pipeline.training.config import LABELS_FILE, REPORT_DIR  # noqa: E402
from ml_pipeline.training.labels import read_label_catalog  # noqa: E402
from ml_pipeline.visualization.shared.figure_style import (AQUA, AXIS, BLUE, GRID, INK, INK2, ORANGE,  # noqa: E402
                                                           PAPER, PAPER_WIDTH, RAMP, SURFACE, save, text_on, use)
import paper_config as paper  # noqa: E402

use(PAPER)


# --------------------------------------------------------------------------------------
# Run reports
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Model:
    key: str
    name: str
    color: str
    run: str                # "final" or "baseline": which report holds its results
    part: str | None        # where in that report: None for the top level, else "ensemble" or "distilled"
    dashed: bool = False


# Fixed order for every legend; each model keeps its colour in every figure.
MODELS = (
    Model("baseline", "Feature baseline", INK2, "baseline", None, dashed=True),
    Model("single", "Single CNN-GRU", ORANGE, "final", None),
    Model("ensemble", "Ensemble of 5 seeds", AQUA, "final", "ensemble"),
    Model("student", "Distilled student", BLUE, "final", "distilled"),
)
BY_KEY = {model.key: model for model in MODELS}


def load_report(run_id: str, report_dir: Path = REPORT_DIR) -> dict:
    path = report_dir / f"{run_id}.json"
    if not path.is_file():
        raise SystemExit(f"no report {path}: name an existing run in tools/paper_config.py")
    return json.loads(path.read_text(encoding="utf-8"))


def results(report: dict, part: str | None = None) -> dict:
    """The block of a run report that holds one model's results."""
    block = report if part is None else report.get(part)
    if not block:
        raise SystemExit(f"run {report.get('run_id')} has no {part} results")
    return block


# Lowest threshold drawn. Below it almost every window passes, so the alarms follow the refractory cycle and miss
# the falls' matching windows: an effect of the post-processing, not of the model.
MIN_THRESHOLD = 0.05


def curve(block: dict) -> list[dict]:
    """Operating points, by threshold."""
    return sorted(block["operating_points"], key=lambda point: point["threshold"])


def drawn(points: list[dict]) -> list[dict]:
    """The operating points that the figures draw: from MIN_THRESHOLD up."""
    return [point for point in points if point["threshold"] >= MIN_THRESHOLD - 1e-9]


def room_curves(report: dict, block: dict) -> dict[str, list[dict]]:
    """Operating points of each room, by today's room name. A run on one room has its pooled table only."""
    by_room = block.get("operating_points_by_room")
    if by_room:
        return {current_room_name(room): sorted(points, key=lambda point: point["threshold"])
                for room, points in by_room.items()}
    rooms = report.get("rooms") or []
    return {current_room_name(rooms[0]): curve(block)} if len(rooms) == 1 else {}


def at(points: list[dict], threshold: float) -> dict:
    """The operating point at ``threshold``, one of the thresholds every report tabulates."""
    for point in points:
        if abs(point["threshold"] - threshold) < 1e-9:
            return point
    tabulated = ", ".join(f"{point['threshold']:g}" for point in points)
    raise SystemExit(f"no operating point at threshold {threshold:g} (there are {tabulated})")


def fold_results(block: dict) -> list[dict]:
    """Results of every test run (fold x seed), at the threshold the run used."""
    return [fold["result"] for fold in block.get("folds") or () if fold.get("result")]


def recall(point: dict) -> float:
    return 100 * point["fall_detected"] / point["fall_events"] if point["fall_events"] else float("nan")


def runs_per_capture(block: dict) -> float:
    """How many test runs test each capture: the seeds of a fold."""
    folds = block.get("folds") or ()
    return len(folds) / max(1, len({fold["fold"] for fold in folds}))


def fall_type_recall(block: dict) -> dict[str, tuple[int, int]]:
    """(detected, total) of each fall label over all test runs."""
    totals: dict[str, list[int]] = {}
    for result in fold_results(block):
        for label, counts in result["recall_per_label"].items():
            entry = totals.setdefault(label, [0, 0])
            entry[0] += counts["detected"]
            entry[1] += counts["total"]
    return {label: (detected, total) for label, (detected, total) in totals.items()}


def state_rates(report: dict, block: dict, states: tuple[str, ...]) -> dict[str, float]:
    """False alarms per hour of each state label: its false alarms over all test runs, over its hours tested."""
    minutes = report["dataset"]["summary"]["minutes_per_label"]
    alarms = {label: 0 for label in states if minutes.get(label)}
    for result in fold_results(block):
        for label in alarms:
            alarms[label] += result["false_alarms_by_label"].get(label, 0)
    hours = {label: minutes[label] / 60 * runs_per_capture(block) for label in alarms}
    return {label: alarms[label] / hours[label] for label in alarms}


def fold_events(report: dict) -> dict[str, dict[str, float]]:
    """Non-fall events of each label in the test captures of each fold: {fold: {label: events}}.

    Test runs store the counts since 2026-12-15. For older runs they come back as false alarms / rate from any
    test run of the report that raised a false alarm on the label (all its models share the folds); a fold where
    none did gets the label's mean over the other folds, which only matters for labels with almost no alarms.
    """
    counts: dict[str, dict[str, float | None]] = {}
    for block in (report, report.get("distilled")):
        for fold in (block or {}).get("folds") or ():
            result = fold.get("result") or {}
            stored = result.get("events_by_label") or {}
            entry = counts.setdefault(fold["fold"], {})
            for label, rate in (result.get("false_alarms_per_event") or {}).items():
                if label in stored:
                    entry[label] = stored[label]
                elif rate > 0:
                    entry[label] = round(result["false_alarms_by_label"].get(label, 0) / rate)
                else:
                    entry.setdefault(label, None)
    known: dict[str, list[float]] = {}
    for entry in counts.values():
        for label, n in entry.items():
            if n is not None:
                known.setdefault(label, []).append(n)
    return {fold: {label: n if n is not None else float(np.mean(known.get(label) or [0])) for label, n in entry.items()}
            for fold, entry in counts.items()}


def event_rates(report: dict, block: dict) -> dict[str, float]:
    """False alarms per event of each non-fall event label: its false alarms over its events, all test runs."""
    events = fold_events(report)
    alarms: dict[str, float] = {}
    tested: dict[str, float] = {}
    for fold in block.get("folds") or ():
        result = fold.get("result") or {}
        for label in result.get("false_alarms_per_event") or {}:
            alarms[label] = alarms.get(label, 0) + result["false_alarms_by_label"].get(label, 0)
            tested[label] = tested.get(label, 0) + events[fold["fold"]][label]
    return {label: alarms[label] / tested[label] for label in alarms if tested[label]}


def severity_counts(block: dict) -> dict[str, dict[str, int]]:
    """Severity reported after the detected falls, recovered falls apart from the others."""
    counts = {"recovered": {}, "other": {}}
    for result in fold_results(block):
        for label, outcomes in result["severity"].items():
            group = counts["recovered" if label == "fall_recovered" else "other"]
            for outcome, n in outcomes.items():
                group[outcome] = group.get(outcome, 0) + n
    return counts


@dataclass
class Runs:
    final: dict
    baseline: dict
    all_rooms: dict
    room_left_out: dict
    one_room: dict[str, dict]

    def block(self, model: Model) -> dict:
        return results(getattr(self, model.run), model.part)

    def report(self, model: Model) -> dict:
        return getattr(self, model.run)


def load_runs(report_dir: Path = REPORT_DIR) -> Runs:
    return Runs(final=load_report(paper.FINAL_RUN, report_dir), baseline=load_report(paper.BASELINE_RUN, report_dir),
                all_rooms=load_report(paper.ALL_ROOMS_RUN, report_dir),
                room_left_out=load_report(paper.ROOM_LEFT_OUT_RUN, report_dir),
                one_room={room: load_report(run, report_dir) for room, run in paper.ONE_ROOM_RUNS.items()})


# --------------------------------------------------------------------------------------
# Drawing helpers
# --------------------------------------------------------------------------------------

def rate_scale(ax, axis: str, floor: float, top: float) -> None:
    """A logarithmic rate axis that still shows zero: linear below ``floor``, ticks at 1-3-10 steps."""
    ticks = [0.0] + [m * 10.0 ** e for e in range(-3, 4) for m in (1, 3) if floor <= m * 10.0 ** e <= top]
    getattr(ax, f"set_{axis}scale")("symlog", linthresh=floor, linscale=0.4)
    target = ax.xaxis if axis == "x" else ax.yaxis
    target.set_major_locator(FixedLocator(ticks))
    target.set_minor_locator(NullLocator())
    target.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))


def percent_axis(ax, axis: str = "y", low: float = 0) -> None:
    getattr(ax, f"set_{axis}lim")(low, 100)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}%"))


def draw_curve(ax, model: Model, points: list[dict], x_key: str, threshold: float) -> None:
    """A model's operating points, joined in threshold order, with the point at ``threshold`` enlarged."""
    points = drawn(points)
    x = [point[x_key] for point in points]
    y = [recall(point) for point in points]
    ax.plot(x, y, color=model.color, lw=1.1, ls=(0, (3, 2)) if model.dashed else "-", marker="o", ms=2.6,
            zorder=2, solid_capstyle="round")
    chosen = at(points, threshold)
    ax.plot(chosen[x_key], recall(chosen), "o", ms=6.5, color=model.color, mec=SURFACE, mew=1.3, zorder=3)


def model_legend(fig, models, threshold: float | None = None) -> None:
    handles = [Line2D([], [], color=m.color, lw=1.1, ls=(0, (3, 2)) if m.dashed else "-", marker="o", ms=2.6)
               for m in models]
    names = [m.name for m in models]
    if threshold is not None:
        handles.append(Line2D([], [], color=INK2, ls="none", marker="o", ms=6.5, mec=SURFACE, mew=1.3))
        names.append(f"threshold {threshold:g}")
    fig.legend(handles, names, loc="outside upper center", ncols=len(names) if len(names) <= 4 else 3,
               frameon=False, labelcolor=INK, handlelength=2.2, columnspacing=1.4)


def panel_title(ax, text: str) -> None:
    ax.set_title(text, loc="left", color=INK, pad=4)


def hbars(ax, rows: list[str], series: list[tuple[str, str, list[float]]], label: str | None = None,
          fmt=lambda v: f"{v:.0f}") -> None:
    """Horizontal bars, one group per row (top to bottom), one bar per series. Values of the series named
    ``label`` are written at the bar ends."""
    height = 0.8 / len(series)
    y = np.arange(len(rows))[::-1]
    for i, (name, color, values) in enumerate(series):
        offset = (len(series) - 1) / 2 - i
        ax.barh(y + offset * height, values, height=height, color=color, edgecolor=SURFACE, linewidth=0.8,
                label=name, zorder=2)
        if name == label:
            for yy, value in zip(y + offset * height, values):
                ax.text(value, yy, f" {fmt(value)}", va="center", ha="left", fontsize=6.8, color=INK2)
    ax.set_yticks(y, rows)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", zorder=0)
    ax.spines["left"].set_visible(False)


# --------------------------------------------------------------------------------------
# Figures
# --------------------------------------------------------------------------------------

def plot_operating_points(runs: Runs, threshold: float, out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(PAPER_WIDTH, 2.7), sharey=True, layout="constrained")
    for ax, (key, title, floor, top) in zip(axes, (
            ("false_alarms_per_hour", "(a) False alarms per hour of state captures", 0.1, 300),
            ("false_alarms_per_confounder", "(b) False alarms per non-fall event", 0.01, 3))):
        for model in MODELS:
            draw_curve(ax, model, curve(runs.block(model)), key, threshold)
        rate_scale(ax, "x", floor, top)
        ax.grid(True, zorder=0)
        panel_title(ax, title)
    percent_axis(axes[0], "y", 0)
    axes[0].set_ylabel("Falls detected")
    model_legend(fig, MODELS, threshold)
    save(fig, out, "operating_points")


def plot_operating_points_rooms(runs: Runs, threshold: float, out: Path) -> None:
    curves = {model.key: room_curves(runs.report(model), runs.block(model)) for model in MODELS}
    rooms = paper.room_order(curves["student"])
    fig, axes = plt.subplots(1, len(rooms), figsize=(PAPER_WIDTH, 2.2), sharey=True, sharex=True,
                             layout="constrained")
    for ax, room in zip(np.atleast_1d(axes), rooms):
        for model in MODELS:
            if room in curves[model.key]:
                draw_curve(ax, model, curves[model.key][room], "false_alarms_per_hour", threshold)
        rate_scale(ax, "x", 0.1, 300)
        ax.xaxis.set_major_locator(FixedLocator([0, 1, 10, 100]))
        ax.grid(True, zorder=0)
        panel_title(ax, paper.room_name(room))
        ax.set_xlabel("FA per hour")
    percent_axis(np.atleast_1d(axes)[0], "y", 0)
    np.atleast_1d(axes)[0].set_ylabel("Falls detected")
    model_legend(fig, MODELS, threshold)
    save(fig, out, "operating_points_rooms")


def plot_thresholds(runs: Runs, threshold: float, out: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(PAPER_WIDTH, 2.3), sharex=True, layout="constrained")
    panels = ((recall, "(a) Falls detected"), (itemgetter("false_alarms_per_hour"), "(b) FA per hour"),
              (itemgetter("false_alarms_per_confounder"), "(c) FA per non-fall event"))
    for ax, (value, title) in zip(axes, panels):
        for model in MODELS:
            points = drawn(curve(runs.block(model)))
            ax.plot([p["threshold"] for p in points], [value(p) for p in points], color=model.color, lw=1.1,
                    ls=(0, (3, 2)) if model.dashed else "-", marker="o", ms=2.6, zorder=2)
        ax.axvline(threshold, color=AXIS, lw=0.8, ls=(0, (2, 2)), zorder=1)
        ax.grid(True, zorder=0)
        ax.set_xlabel("Alarm threshold")
        panel_title(ax, title)
    percent_axis(axes[0], "y", 0)
    rate_scale(axes[1], "y", 0.1, 300)
    rate_scale(axes[2], "y", 0.01, 3)
    for ax in axes[1:]:
        ax.set_ylim(bottom=0)
    axes[0].set_xlim(0, 1)
    model_legend(fig, MODELS)
    save(fig, out, "thresholds")


def _run_threshold(block: dict) -> float:
    thresholds = {round(result["threshold"], 6) for result in fold_results(block)}
    if len(thresholds) != 1:
        raise SystemExit(f"the test runs used several thresholds: {sorted(thresholds)}")
    return thresholds.pop()


def plot_recall_types_rooms(runs: Runs, out: Path) -> float:
    models = (BY_KEY["single"], BY_KEY["student"])
    threshold = _run_threshold(runs.block(BY_KEY["student"]))
    fig, (a, b) = plt.subplots(1, 2, figsize=(PAPER_WIDTH, 2.2), sharex=True, layout="constrained",
                               gridspec_kw=dict(width_ratios=(1, 1)))
    by_type = {m.key: fall_type_recall(runs.block(m)) for m in models}
    student = by_type["student"]
    labels = sorted(student, key=lambda label: -student[label][0] / student[label][1])
    hbars(a, [f"{paper.label_name(label)} ({student[label][1]})" for label in labels],
          [(m.name, m.color, [100 * by_type[m.key][label][0] / by_type[m.key][label][1] for label in labels])
           for m in models], label=BY_KEY["student"].name)
    panel_title(a, "(a) By fall type (fall tests)")
    curves = {m.key: room_curves(runs.report(m), runs.block(m)) for m in models}
    rooms = paper.room_order(curves["student"])
    hbars(b, [f"{paper.room_name(room)} ({at(curves['student'][room], threshold)['fall_events']})" for room in rooms],
          [(m.name, m.color, [recall(at(curves[m.key][room], threshold)) for room in rooms]) for m in models],
          label=BY_KEY["student"].name)
    panel_title(b, "(b) By room (fall tests)")
    for ax in (a, b):
        percent_axis(ax, "x", 0)
        ax.set_xlabel("Falls detected")
    handles, names = a.get_legend_handles_labels()
    fig.legend(handles, names, loc="outside upper center", ncols=len(names), frameon=False, labelcolor=INK)
    save(fig, out, "recall_types_rooms")
    return threshold


def plot_false_alarms(runs: Runs, out: Path, labels_file: Path = LABELS_FILE) -> None:
    models = (BY_KEY["single"], BY_KEY["student"])
    catalog = read_label_catalog(labels_file)
    states = {m.key: state_rates(runs.report(m), runs.block(m), catalog.states) for m in models}
    events = {m.key: event_rates(runs.report(m), runs.block(m)) for m in models}

    def order(rates: dict[str, dict[str, float]]) -> list[str]:
        """Labels by the student's rate, then the single network's, highest first."""
        def key(label: str) -> tuple:
            return -rates["student"][label], -rates["single"].get(label, 0), paper.label_name(label)
        return sorted(rates["student"], key=key)

    state_rows, event_rows = order(states), order(events)
    rows = max(len(state_rows), len(event_rows))
    fig, (a, b) = plt.subplots(1, 2, figsize=(PAPER_WIDTH, 0.9 + 0.17 * rows), layout="constrained")
    hbars(a, [paper.label_name(label) for label in state_rows],
          [(m.name, m.color, [states[m.key][label] for label in state_rows]) for m in models],
          label=BY_KEY["student"].name, fmt=lambda v: f"{v:.1f}" if v else "0")
    panel_title(a, "(a) State captures")
    a.set_xlabel("False alarms per hour")
    hbars(b, [paper.label_name(label) for label in event_rows],
          [(m.name, m.color, [events[m.key][label] for label in event_rows]) for m in models],
          label=BY_KEY["student"].name, fmt=lambda v: f"{v:.2f}" if v else "0")
    panel_title(b, "(b) Non-fall events")
    b.set_xlabel("False alarms per event")
    for ax, rows_ in ((a, state_rows), (b, event_rows)):
        ax.set_ylim(-0.6, rows - 0.4 - (rows - len(rows_)))     # Same bar size in both panels.
        ax.margins(x=0.12)
    handles, names = a.get_legend_handles_labels()
    fig.legend(handles, names, loc="outside upper center", ncols=len(names), frameon=False, labelcolor=INK)
    save(fig, out, "false_alarms")


# Light to dark: none of the room's captures in training, only the room's, the room's and the other three's.
GENERALIZATION = (("room_left_out", "Room left out", RAMP[0]), ("one_room", "This room only", RAMP[2]),
                  ("all_rooms", "All four rooms", RAMP[5]))


def two_lines(name: str) -> str:
    """A long name over two lines, for a crowded axis."""
    return name.replace(" ", "\n", 1) if len(name) > 9 else name


def generalization_points(runs: Runs, threshold: float) -> dict[str, dict[str, dict]]:
    """Single networks' operating point at ``threshold`` in each room, for each training condition."""
    points = {"one_room": {}, "all_rooms": {}, "room_left_out": {}}
    for room, report in runs.one_room.items():
        for name, curve_ in room_curves(report, results(report)).items():
            points["one_room"][name] = at(curve_, threshold)
    for key in ("all_rooms", "room_left_out"):
        report = getattr(runs, key)
        for room, curve_ in room_curves(report, results(report)).items():
            points[key][room] = at(curve_, threshold)
    return points


def plot_generalization(runs: Runs, threshold: float, out: Path) -> None:
    points = generalization_points(runs, threshold)
    rooms = paper.room_order(set(points["all_rooms"]) | set(points["one_room"]) | set(points["room_left_out"]))
    fig, (a, b) = plt.subplots(1, 2, figsize=(PAPER_WIDTH, 2.3), layout="constrained")
    width = 0.8 / len(GENERALIZATION)
    x = np.arange(len(rooms))
    for i, (key, name, color) in enumerate(GENERALIZATION):
        shift = (i - (len(GENERALIZATION) - 1) / 2) * width
        for ax, value in ((a, recall), (b, itemgetter("false_alarms_per_hour"))):
            values = [value(points[key][room]) if room in points[key] else np.nan for room in rooms]
            ax.bar(x + shift, values, width=width, color=color, edgecolor=SURFACE, linewidth=0.8, label=name,
                   zorder=2)
            if ax is a:
                for xx, v in zip(x + shift, values):
                    if np.isfinite(v):
                        ax.text(xx, v + 1.5, f"{v:.0f}", ha="center", va="bottom", fontsize=6.3, color=INK2)
    for ax, title in ((a, "(a) Falls detected"), (b, "(b) False alarms per hour of state captures")):
        ax.set_xticks(x, [two_lines(paper.room_name(room)) for room in rooms])
        ax.tick_params(axis="x", length=0)
        ax.grid(axis="y", zorder=0)
        panel_title(ax, title)
    percent_axis(a, "y", 0)
    handles, names = a.get_legend_handles_labels()
    fig.legend(handles, names, loc="outside upper center", ncols=len(names), frameon=False, labelcolor=INK)
    save(fig, out, "generalization")


SEVERITY = (("no_recovery", "No recovery", BLUE), ("recovered", "Recovered", ORANGE),
            ("unknown", "Unknown (signal too short)", GRID))


def plot_severity(runs: Runs, out: Path) -> None:
    counts = severity_counts(runs.block(BY_KEY["student"]))
    rows = (("recovered", "Recovered falls"), ("other", "Other falls"))
    fig, ax = plt.subplots(figsize=(PAPER_WIDTH, 1.25), layout="constrained")
    for y, (group, name) in zip((1, 0), rows):
        total = sum(counts[group].values())
        left = 0.0
        for key, _, color in SEVERITY:
            share = 100 * counts[group].get(key, 0) / total if total else 0
            ax.barh(y, share, left=left, height=0.62, color=color, edgecolor=SURFACE, linewidth=1.2, zorder=2)
            if share >= 6:
                ax.text(left + share / 2, y, f"{share:.0f}%", ha="center", va="center", fontsize=7,
                        color=text_on(color))
            left += share
        ax.text(-1.5, y, f"{name} ({total})", ha="right", va="center", fontsize=7.5, color=INK)
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.5, 1.5)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}%"))
    ax.set_xlabel("Detected falls")
    handles = [plt.Rectangle((0, 0), 1, 1, color=color) for _, _, color in SEVERITY]
    fig.legend(handles, [name for _, name, _ in SEVERITY], loc="outside upper center", ncols=len(SEVERITY),
               frameon=False, labelcolor=INK)
    fig.get_layout_engine().set(rect=(0.17, 0, 0.83, 1))
    save(fig, out, "severity")


# --------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------

FIGURES = ("operating_points", "operating_points_rooms", "thresholds", "recall_types_rooms", "false_alarms",
           "generalization", "severity")


def draw(runs: Runs, threshold: float, out: Path, only: tuple[str, ...] = FIGURES) -> None:
    if "operating_points" in only:
        plot_operating_points(runs, threshold, out)
    if "operating_points_rooms" in only:
        plot_operating_points_rooms(runs, threshold, out)
    if "thresholds" in only:
        plot_thresholds(runs, threshold, out)
    if "recall_types_rooms" in only:
        used = plot_recall_types_rooms(runs, out)
        if abs(used - threshold) > 1e-9:
            print(f"note: results by fall type, false-alarm source and severity are at the run's threshold {used:g}")
    if "false_alarms" in only:
        plot_false_alarms(runs, out)
    if "generalization" in only:
        plot_generalization(runs, threshold, out)
    if "severity" in only:
        plot_severity(runs, out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--threshold", type=float, default=paper.THRESHOLD,
                        help="Threshold marked on the curves and used by room (default: the deployed model's)")
    parser.add_argument("--out", type=Path, default=paper.FIGURE_DIR / "results", help="Output folder")
    parser.add_argument("--only", nargs="+", choices=FIGURES, default=FIGURES, help="Draw only these figures")
    args = parser.parse_args(argv)
    draw(load_runs(), args.threshold, args.out, tuple(args.only))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
