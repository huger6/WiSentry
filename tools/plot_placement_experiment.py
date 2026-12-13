"""Figures of the placement experiment (dataset/experiments/README.md), drawn from its results.csv.

    python tools/plot_placement_experiment.py [--name room_hugo_placement] [--skip-dataset]

Writes five PNGs to dataset/experiments/<name>/figures/:

1_height.png    fall strength and RSSI by emitter height
2_signal.png    strength of the height-phase falls against RSSI and channel selectivity
3_dataset.png   strength against RSSI for every fall in dataset/raw, one panel per room (slow: reads them all)
4_rotation.png  strength and RSSI by emitter rotation
5_day.png       every fall of the experiment: strength, and fall over the largest other movement, against RSSI

Strength is check_recording's fall strength (motion-energy peak / capture median). RSSI is the mean
over the fall capture. Selectivity is the still channel's std / mean across subcarriers, before the fall.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from ml_pipeline.preprocessing.sampling import timestamp_us  # noqa: E402
from ml_pipeline.shared.csi_reader import read_csi_capture  # noqa: E402
from ml_pipeline.training.check_recording import check_capture  # noqa: E402
from ml_pipeline.training.config import RAW_DIR  # noqa: E402

EXPERIMENTS_DIR = PROJECT_DIR / "dataset" / "experiments"

# Reference palette of the data-viz method, light mode: categorical slots 1-2 and an ordinal blue ramp.
INK, INK2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
BLUE, ORANGE = "#257de0", "#f47230"
RAMP = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96", "#0e3d7e"]
DOT = dict(s=64, linewidths=2, edgecolors=SURFACE, zorder=3)     # 8 px marker with a 2 px surface ring
plt.rcParams.update({
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 10,
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": AXIS, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.dpi": 200,
})


def log_strength_axis(ax, ticks=(2, 3, 5, 10, 20, 30, 50, 100, 200, 500)) -> None:
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(FixedLocator(list(ticks)))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))


def selectivity(path: Path, until_s: float | None = None) -> float:
    """Std / mean of the still channel's mean amplitude across subcarriers (from 1 s to until_s)."""
    read = read_csi_capture(path, 0.5, drop_null=False)
    stamps = np.asarray([timestamp_us(row[1]) for row in read.metadata], dtype=np.int64)
    t = (stamps - stamps[0]) / 1e6
    amplitude = read.amplitudes[:, np.asarray(read.active_mask, bool)].astype(float)
    profile = amplitude[(t > 1) & (t < (until_s if until_s else t[-1]))].mean(0)
    return float(profile.std() / profile.mean())


def load(name: str) -> list[dict]:
    """Every kept fall of the experiment, with the measures the figures need."""
    rows = [row for row in csv.DictReader((EXPERIMENTS_DIR / name / "results.csv").open(encoding="utf-8"))
            if row["kept"] == "1"]
    sweep: dict[str, list[float]] = {}
    for row in rows:
        if row["phase"] == "rotation-link" and row["rssi_dbm"]:
            sweep.setdefault((row["height_m"], row["angle"]), []).append(float(row["rssi_dbm"]))
    falls = []
    for row in rows:
        if row["phase"] not in ("height", "rotation-falls") or not row["strength"]:
            continue
        path = PROJECT_DIR / row["path"]
        at = check_capture(path)["events"][0]["at_s"]
        falls.append(dict(
            phase=row["phase"], height=float(row["height_m"]), angle=row["angle"], strength=float(row["strength"]),
            other=float(row["other"]), rssi=float(row["rssi_dbm"]), selectivity=selectivity(path, at - 2),
            sweep_rssi=float(np.mean(sweep[(row["height_m"], row["angle"])])) if (row["height_m"], row["angle"]) in sweep else None))
    return falls


def figure_height(falls: list[dict], out: Path) -> None:
    up = [f for f in falls if f["phase"] == "height" and f["angle"] == "0"]
    down = [f for f in falls if f["phase"] == "height" and f["angle"] == "down"]
    if not up:
        return
    heights = sorted({f["height"] for f in up})
    fig, (a, b) = plt.subplots(2, 1, figsize=(7.2, 6.4), sharex=True, gridspec_kw=dict(hspace=0.12))
    for ax, key in ((a, "strength"), (b, "rssi")):
        ax.plot(heights, [np.median([f[key] for f in up if f["height"] == h]) for h in heights], color=BLUE, lw=2, zorder=2)
        ax.scatter([f["height"] for f in up], [f[key] for f in up], color=BLUE, label="Antenna up", **DOT)
        if down:
            ax.scatter([f["height"] for f in down], [f[key] for f in down], color=ORANGE, marker="D", label="Antenna down", **DOT)
    log_strength_axis(a)
    a.set_ylim(2.5, 45)
    a.axhline(10, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
    a.text(heights[0] + 0.07, 9.5, "strong fall (10×)", color=INK2, fontsize=9, ha="left", va="top")
    a.set_ylabel("Fall strength (peak ÷ still level)")
    a.legend(frameon=False, loc="upper left", labelcolor=INK2)
    b.set_ylabel("RSSI (dBm)")
    b.set_xlabel("Emitter antenna height (m)")
    b.set_xticks(heights)
    b.invert_yaxis()
    b.text(0.99, 0.97, "axis flipped: weaker signal ↑", transform=b.transAxes, color=INK2, fontsize=9, ha="right", va="top")
    fig.suptitle("Fall strength rises as the still-room signal weakens", x=0.07, ha="left", fontsize=13, weight="bold")
    per_height = max(sum(f["height"] == h for f in up) for h in heights)
    fig.text(0.07, 0.925, f"Height phase · receiver at 1.80 m, 4.5 m away · up to {per_height} falls per height · line = median",
             color=INK2, fontsize=9)
    fig.subplots_adjust(top=0.89, left=0.12, right=0.97, bottom=0.09)
    fig.savefig(out / "1_height.png")
    plt.close(fig)


def figure_signal(falls: list[dict], out: Path) -> None:
    height_falls = [f for f in falls if f["phase"] == "height"]
    up = [f for f in height_falls if f["angle"] == "0"]
    down = [f for f in height_falls if f["angle"] == "down"]
    if len(height_falls) < 3:
        return
    heights = sorted({f["height"] for f in up})
    colours = dict(zip(heights, RAMP[-len(heights):] if len(heights) <= len(RAMP) else [BLUE] * len(heights)))
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 4.6), sharey=True, gridspec_kw=dict(wspace=0.08))
    for ax, key in ((a, "rssi"), (b, "selectivity")):
        for h in heights:
            g = [f for f in up if f["height"] == h]
            ax.scatter([f[key] for f in g], [f["strength"] for f in g], color=colours[h], label=f"{h:.2f} m", **DOT)
        if down:
            ax.scatter([f[key] for f in down], [f["strength"] for f in down], color=ORANGE, marker="D",
                       label=f"{down[0]['height']:.2f} m, antenna down", **DOT)
        x = np.array([f[key] for f in height_falls])
        y = np.log10([f["strength"] for f in height_falls])
        slope, intercept = np.polyfit(x, y, 1)
        xs = np.linspace(x.min(), x.max(), 50)
        ax.plot(xs, 10 ** (slope * xs + intercept), color=INK2, lw=1.5, ls=(0, (4, 3)), zorder=1)
        rho, p = spearmanr(x, y)
        for h in heights[-2:]:                         # The two darkest steps: name them on the chart.
            g = [f for f in up if f["height"] == h]
            above = max(f["strength"] for f in g) >= np.median([f["strength"] for f in up])
            ys = [f["strength"] for f in g]
            ax.text(np.mean([f[key] for f in g]), max(ys) * 1.12 if above else min(ys) * 0.86, f"{h:.2f} m",
                    color=INK2, fontsize=8.5, ha="center", va="bottom" if above else "top")
        top = ax is b                                  # Left panel: the empty corner is bottom-left.
        ptext = "p < 0.001" if p < 0.001 else f"p = {p:.3f}"
        ax.text(0.03, 0.95 if top else 0.04, f"Spearman ρ = {rho:+.2f}  ({ptext}, n = {len(x)})", transform=ax.transAxes,
                color=INK, fontsize=9, va="top" if top else "bottom")
    log_strength_axis(a)
    a.set_ylim(2.5, 45)
    a.set_ylabel("Fall strength (peak ÷ still level)")
    a.set_xlabel("RSSI (dBm)  ← weaker   stronger →")
    b.set_xlabel("Still-channel selectivity (std ÷ mean across subcarriers)")
    b.legend(frameon=False, loc="lower right", labelcolor=INK2, fontsize=8.5, title="Emitter height", title_fontsize=8.5)
    fig.suptitle("Height phase: a weaker, more uneven still signal gives stronger falls", x=0.06, ha="left", fontsize=13, weight="bold")
    fig.text(0.06, 0.905, "Each dot is one fall. Dashed: least-squares fit on log strength.", color=INK2, fontsize=9)
    fig.subplots_adjust(top=0.84, left=0.08, right=0.98, bottom=0.13)
    fig.savefig(out / "2_signal.png")
    plt.close(fig)


def figure_dataset(out: Path) -> None:
    data = []
    for path in sorted(RAW_DIR.glob("fall_*/test*.csv")):
        if path.name.endswith(".events.csv"):
            continue
        report = check_capture(path)
        if report["events"] and report["rssi_dbm"] is not None:
            data.append(((report["session"] or {}).get("room") or "?", report["rssi_dbm"], report["events"][0]["strength"]))
    rooms = sorted({d[0] for d in data})
    if not rooms:
        return
    fig, axes = plt.subplots(1, len(rooms), figsize=(11, 3.8), sharey=True, sharex=True, gridspec_kw=dict(wspace=0.08))
    axes = np.atleast_1d(axes)
    for ax, room in zip(axes, rooms):
        g = [d for d in data if d[0] == room]
        ax.scatter([d[1] for d in g], [d[2] for d in g], color=BLUE, s=64, linewidths=1.5, edgecolors=SURFACE, alpha=0.85)
        rho = spearmanr([d[1] for d in g], [d[2] for d in g])[0]
        ax.set_title(f"{room}\nρ = {rho:+.2f}  (n = {len(g)})", fontsize=9.5, color=INK, loc="left")
        ax.set_xlabel("RSSI (dBm)")
    log_strength_axis(axes[0])
    axes[0].set_ylabel("Fall strength")
    rho = spearmanr([d[1] for d in data], [d[2] for d in data])[0]
    fig.suptitle(f"Dataset falls: weaker signal, stronger falls in every room (all {len(data)}: ρ = {rho:+.2f})",
                 x=0.06, y=0.97, ha="left", fontsize=13, weight="bold")
    fig.text(0.06, 0.865, "One dot per fall in dataset/raw. RSSI is each capture's mean, with the person in the room.",
             color=INK2, fontsize=9)
    fig.subplots_adjust(top=0.72, left=0.07, right=0.99, bottom=0.15)
    fig.savefig(out / "3_dataset.png")
    plt.close(fig)


def figure_rotation(falls: list[dict], out: Path) -> None:
    rotation = sorted([f for f in falls if f["phase"] == "rotation-falls"], key=lambda f: int(f["angle"]))
    if len(rotation) < 3:
        return
    angles = [int(f["angle"]) for f in rotation]
    fig, (a, b) = plt.subplots(2, 1, figsize=(8.4, 6.4), sharex=True, gridspec_kw=dict(hspace=0.12))
    a.plot(angles, [f["strength"] for f in rotation], color=BLUE, lw=2, zorder=2)
    a.scatter(angles, [f["strength"] for f in rotation], color=BLUE, **DOT)
    log_strength_axis(a, (3, 5, 10, 20, 50, 100, 200, 500))
    a.set_ylim(3, 700)
    a.axhline(10, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
    a.text(18, 10.6, "strong fall (10×)", color=INK2, fontsize=9, va="bottom")
    for f in rotation:
        if f["strength"] > 100:
            a.text(int(f["angle"]) + 6, f["strength"], f"{f['angle']}°: {f['strength']:.0f}×", color=INK2, fontsize=8.5, va="center")
    a.set_ylabel("Fall strength (peak ÷ still level)")
    b.plot(angles, [f["rssi"] for f in rotation], color=BLUE, lw=2, zorder=2, label="During the fall capture")
    b.scatter(angles, [f["rssi"] for f in rotation], color=BLUE, **DOT)
    swept = [f for f in rotation if f["sweep_rssi"] is not None]
    if swept:
        b.plot([int(f["angle"]) for f in swept], [f["sweep_rssi"] for f in swept], color=ORANGE, lw=2, ls=(0, (4, 3)),
               zorder=2, label="Sweep, person off the line")
        b.scatter([int(f["angle"]) for f in swept], [f["sweep_rssi"] for f in swept], color=ORANGE, marker="D", **DOT)
    b.invert_yaxis()
    b.set_ylabel("RSSI (dBm)")
    b.set_xlabel("Emitter rotation (°): + counter-clockwise, − clockwise, seen from above")
    b.set_xticks(range(-165, 181, 30))
    b.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.52, 0.9), labelcolor=INK2, fontsize=9)
    b.text(0.99, 0.97, "axis flipped: weaker signal ↑", transform=b.transAxes, color=INK2, fontsize=9, ha="right", va="top")
    rho = spearmanr([f["rssi"] for f in rotation], np.log10([f["strength"] for f in rotation]))[0]
    ratio = max(f["strength"] for f in rotation) / min(f["strength"] for f in rotation)
    fig.suptitle(f"Turning the emitter changes fall strength {ratio:.0f}-fold", x=0.07, ha="left", fontsize=13, weight="bold")
    fig.text(0.07, 0.925, f"Rotation phase, emitter at {rotation[0]['height']:.2f} m, antenna up · "
             f"strength vs RSSI during the fall: Spearman ρ = {rho:+.2f}", color=INK2, fontsize=9)
    fig.subplots_adjust(top=0.89, left=0.11, right=0.97, bottom=0.09)
    fig.savefig(out / "4_rotation.png")
    plt.close(fig)


BANDS = ((-63, -56), (-56, -52), (-52, -48), (-48, -40))        # RSSI bands for the median lines (dBm)


def figure_day(falls: list[dict], out: Path) -> None:
    if len(falls) < 3:
        return
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4.6), sharex=True, gridspec_kw=dict(wspace=0.22))
    for phase, colour, marker, name in (("height", BLUE, "o", "Height phase"), ("rotation-falls", ORANGE, "D", "Rotation phase")):
        g = [f for f in falls if f["phase"] == phase]
        a.scatter([f["rssi"] for f in g], [f["strength"] for f in g], color=colour, marker=marker, label=name, **DOT)
        b.scatter([f["rssi"] for f in g], [f["strength"] / f["other"] for f in g], color=colour, marker=marker, **DOT)
    log_strength_axis(a, (3, 5, 10, 20, 50, 100, 200, 500))
    a.set_ylim(3, 700)
    a.axhline(10, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
    a.set_ylabel("Fall strength (peak ÷ still level)")
    a.set_xlabel("RSSI during the fall capture (dBm)")
    a.legend(frameon=False, loc="upper right", labelcolor=INK2, fontsize=9)
    rho = spearmanr([f["rssi"] for f in falls], np.log10([f["strength"] for f in falls]))[0]
    a.set_title(f"Stronger falls where the signal is weaker (ρ = {rho:+.2f}, n = {len(falls)})", loc="left", fontsize=10, color=INK)
    b.set_ylabel("Fall ÷ largest other movement")
    b.set_xlabel("RSSI during the fall capture (dBm)")
    b.set_title("How far the fall stands out from other movement", loc="left", fontsize=10, color=INK)
    for low, high in BANDS:
        g = [f["strength"] / f["other"] for f in falls if low < f["rssi"] <= high]
        if g:
            b.plot([low + 0.3, high - 0.3], [np.median(g)] * 2, color=INK2, lw=2, zorder=2)
    b.text(0.98, 0.72, "line = median per band", transform=b.transAxes, color=INK2, fontsize=8.5, ha="right")
    for ax in (a, b):
        ax.invert_xaxis()
    fig.suptitle(f"All {len(falls)} falls: weaker still signal, more sensitive to everything", x=0.06, ha="left",
                 fontsize=13, weight="bold")
    fig.text(0.06, 0.895, "x axis flipped: weaker signal to the right. In a deep fade small movements grow almost as much as the fall.",
             color=INK2, fontsize=9)
    fig.subplots_adjust(top=0.8, left=0.07, right=0.98, bottom=0.12)
    fig.savefig(out / "5_day.png")
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draw the placement experiment's figures.")
    parser.add_argument("--name", default="room_hugo_placement", help="Experiment folder under dataset/experiments")
    parser.add_argument("--skip-dataset", action="store_true", help="Skip 3_dataset.png, which reads every dataset fall")
    args = parser.parse_args(argv)
    out = EXPERIMENTS_DIR / args.name / "figures"
    out.mkdir(parents=True, exist_ok=True)
    falls = load(args.name)
    figure_height(falls, out)
    figure_signal(falls, out)
    if not args.skip_dataset:
        figure_dataset(out)
    figure_rotation(falls, out)
    figure_day(falls, out)
    print(f"{len(falls)} falls; figures in {out.relative_to(PROJECT_DIR).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
