"""Figures for the paper's implementation section (subsections B, C and D), drawn from the data and a run.

    python tools/plot_paper_figures.py [--run RUN_ID] [--capture LABEL/FILE.csv] [--out DIR]

Writes each figure as PNG (300 dpi) and SVG to docs/paper/figures/:

labelling.*          B. the F9 marker moved to the motion-energy peak, and the label of every 4 s window near the fall
signal_processing.*  C. raw amplitude against the network input (uniform 100 Hz grid, Hampel filter, band-pass,
                        first second dropped, standardized with the run's training statistics)
model.*              D. the network: layers, output shapes and parameter counts

Signals follow the training path (ml_pipeline/training/dataset.py and labels.py) with the dataset, window and
model configuration stored in the run's model card; shapes and parameter counts come from the run's model.
Sized for a 16 cm text width (6.3 in), 7-8 pt text.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402
from matplotlib.transforms import blended_transform_factory  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from ml_pipeline.training.config import (CACHE_DIR, RAW_DIR, DatasetConfig, ModelConfig,  # noqa: E402
                                         WindowConfig)
# The two private helpers are the exact per-capture steps of `dataset build`: segments, uniform grid,
# Hampel, causal band-pass, trimmed start, motion energy and marker alignment.
from ml_pipeline.training.dataset import _align_markers, _filter_segments, load_parsed  # noqa: E402
from ml_pipeline.training.labels import IGNORE, NEGATIVE, POSITIVE, label_windows, read_label_catalog  # noqa: E402
from ml_pipeline.training.registry import from_dict, load_run  # noqa: E402

DEFAULT_RUN = "20261212_182902_cnn_gru_capture_f0ad3c"           # Final distilled student (best run).
DEFAULT_CAPTURE = "fall_forward/test800_20261205_134118_936184.csv"  # Cleanest fall (report example 01).
DEFAULT_OUT = PROJECT_DIR / "docs" / "paper" / "figures"

# Reference palette of the data-viz method, light mode (same as tools/plot_placement_experiment.py).
INK, INK2, GRID, AXIS, SURFACE, WASH = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff", "#efefef"
BLUE, ORANGE = "#257de0", "#f47230"
DIVERGING = "RdBu_r"                    # Blue <-> red around a neutral light midpoint.
WIDTH = 6.3                             # Inches: a 16 cm text width.
plt.rcParams.update({
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 8,
    "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
    "mathtext.fontset": "custom", "mathtext.rm": "Helvetica Neue", "mathtext.it": "Helvetica Neue:italic",
    "mathtext.cal": "Helvetica Neue",
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "savefig.dpi": 300, "svg.fonttype": "path",
})


# --------------------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------------------

@dataclass
class Segment:
    t: np.ndarray           # (n,) seconds since the capture's first frame
    signal: np.ndarray      # (n, subcarriers) after the band-pass, before standardization
    energy: np.ndarray      # (n,) centered motion energy, as used to align markers
    first: int              # index of the first sample in the capture's concatenated signal


@dataclass
class Capture:
    stem: str
    start_us: float         # device time of the first frame
    raw_t: np.ndarray       # (rows,) seconds since the first frame
    raw: np.ndarray         # (rows, subcarriers) raw amplitude of the kept subcarriers
    segments: list[Segment]
    events: list            # training Event objects (aligned sample, marker press)

    def seconds(self, time_us: float) -> float:
        return (time_us - self.start_us) / 1e6


def load_capture(card: dict, path: Path) -> Capture:
    cfg = from_dict(DatasetConfig, card["dataset_config"])
    parsed = load_parsed(path, RAW_DIR, CACHE_DIR, cfg.max_discarded_fraction)
    subcarriers = np.asarray(card["subcarriers"], dtype=np.int64)     # the run's global mask

    pieces, bounds, t0s, energies = _filter_segments(parsed, subcarriers, cfg)
    seg_bounds = np.asarray(bounds, dtype=np.int64)
    seg_t0 = np.asarray(t0s, dtype=np.float64)
    events, _ = _align_markers(path, path.parent.name, read_label_catalog(), seg_bounds, seg_t0, energies, cfg)

    start_us = float(parsed.timestamps_us[0])
    period = 1e6 / cfg.target_fs
    segments = [Segment((t0 + np.arange(len(piece)) * period - start_us) / 1e6, piece, energy, int(a))
                for piece, (a, _), t0, energy in zip(pieces, bounds, t0s, energies)]

    return Capture(path.stem, start_us, (parsed.timestamps_us - start_us) / 1e6,
                   parsed.amplitudes[:, subcarriers].astype(np.float64), segments, events)


def windows(card: dict, capture: Capture) -> tuple[list[tuple[float, float, int]], float, float]:
    """Every window of the capture as (core start s, core end s, label), exactly as build_windows labels them."""
    fs = float(card["dataset_config"]["target_fs"])
    model_cfg = from_dict(ModelConfig, card["model_config"])
    win = from_dict(WindowConfig, card["window_config"])
    core, hop = win.samples(fs, model_cfg.total_stride)
    margin = model_cfg.margin

    samples = np.asarray([event.sample for event in capture.events], dtype=np.int64)
    falls = np.asarray([event.is_fall for event in capture.events], dtype=bool)

    rows = []
    for seg in capture.segments:
        a, b = seg.first, seg.first + seg.t.size
        starts = np.arange(a, b - margin - core + 1, hop, dtype=np.int64) + margin    # core starts
        inside = (samples >= a) & (samples < b)
        labels, _ = label_windows(starts, core, samples[inside], falls[inside], fs,
                                  win.positive_after_start_s, win.positive_before_end_s,
                                  win.ignore_before_fall_s, win.ignore_after_fall_s)
        rows += [(float(seg.t[s - a]), float(seg.t[s - a]) + core / fs, int(label))
                 for s, label in zip(starts, labels)]

    return rows, core / fs, hop / fs


def robust_limit(values: np.ndarray, percentile: float = 99.5) -> float:
    return float(np.percentile(np.abs(values), percentile))


def save(fig, out: Path, name: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for suffix in (".png", ".svg"):
        fig.savefig(out / f"{name}{suffix}", facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {out / name}.png and .svg")


# --------------------------------------------------------------------------------------
# B. Labelling
# --------------------------------------------------------------------------------------

def plot_labelling(card: dict, capture: Capture, out: Path) -> None:
    fall = next(event for event in capture.events if event.is_fall)
    t0, press = capture.seconds(fall.time_us), capture.seconds(fall.marker_us)
    before, after = card["dataset_config"]["marker_before_s"], card["dataset_config"]["marker_after_s"]
    win = card["window_config"]

    rows, window_s, hop_s = windows(card, capture)
    shown = [row for row in rows if t0 - 7.0 <= row[0] <= t0 + 2.6]
    x_max = max(end for _, end, _ in shown) + 0.3

    fig = plt.figure(figsize=(WIDTH, 4.5))
    grid = fig.add_gridspec(2, 1, height_ratios=[1.0, 2.1], hspace=0.14,
                            left=0.075, right=0.735, top=0.92, bottom=0.1)
    ax_e = fig.add_subplot(grid[0])
    ax_w = fig.add_subplot(grid[1], sharex=ax_e)

    # Motion energy, the search interval around the press, the press and the chosen peak.
    ax_e.axvspan(press - before, press + after, color=WASH, lw=0, zorder=0)
    for seg in capture.segments:
        keep = seg.t <= x_max
        ax_e.plot(seg.t[keep], seg.energy[keep], color=INK, lw=1.1, solid_capstyle="round", zorder=2)
    peak = max(float(np.max(seg.energy[seg.t <= x_max])) for seg in capture.segments)
    ax_e.axvline(press, color=INK2, lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax_e.axvline(t0, color=INK, lw=0.8, zorder=1)
    t0_energy = next(float(np.interp(t0, seg.t, seg.energy)) for seg in capture.segments
                     if seg.t[0] <= t0 <= seg.t[-1])
    ax_e.plot([t0], [t0_energy], "o", ms=5.5, mfc=INK, mec=SURFACE, mew=1.5, zorder=3)

    top = peak * 1.32
    ax_e.set_ylim(0, top)
    ax_e.text(press + after + 0.12, top * 0.97, f"search interval:\npress − {before:g} s to press + {after:g} s",
              color=INK2, fontsize=7, va="top", linespacing=1.2)
    ax_e.text(press + 0.15, top * 0.62, "F9 press", color=INK2, fontsize=7.5, va="center")
    ax_e.text(t0 - 0.6, t0_energy, "aligned fall $t_0$\n(energy peak)", color=INK, fontsize=7.5,
              ha="right", va="top", linespacing=1.2)
    ax_e.set_ylabel("Motion energy\n(a.u.)")
    ax_e.tick_params(labelbottom=False)
    ax_e.set_yticks([])
    ax_e.spines["left"].set_visible(False)

    # One bar per window, earliest at the top.
    colors = {POSITIVE: BLUE, IGNORE: ORANGE, NEGATIVE: AXIS}
    for i, (start, end, label) in enumerate(shown):
        ax_w.add_patch(Rectangle((start, -i - 0.34), end - start, 0.68, color=colors[label], lw=0))
    ax_w.axvline(t0, color=INK, lw=0.8, zorder=3)
    ax_w.set_ylim(-len(shown) + 0.3, 0.7)
    ax_w.set_yticks([])
    ax_w.spines["left"].set_visible(False)
    ax_w.set_ylabel(f"{window_s:g} s windows, one every {hop_s:.2f} s")
    ax_w.set_xlabel("Time since capture start (s)")
    ax_w.set_xlim(0, x_max)

    # Brackets naming each run of equal labels; the rule for each run beside it.
    rules = {
        POSITIVE: ("positive", f"$t_0$ between {win['positive_after_start_s']:g} s after the start\n"
                               f"and {win['positive_before_end_s']:g} s before the end"),
        NEGATIVE: ("negative", None),
    }
    ignore_rules = [f"$t_0$ less than {win['ignore_before_fall_s']:g} s after the end,\n"
                    f"or in the last {win['positive_before_end_s']:g} s",
                    f"$t_0$ in the first {win['positive_after_start_s']:g} s,\n"
                    f"or less than {win['ignore_after_fall_s']:g} s before the start"]
    trans = blended_transform_factory(ax_w.transAxes, ax_w.transData)
    runs, first = [], 0
    for i in range(1, len(shown) + 1):
        if i == len(shown) or shown[i][2] != shown[first][2]:
            runs.append((first, i - 1, shown[first][2]))
            first = i
    ignored_seen = 0
    for a, b, label in runs:
        y_top, y_bottom = -a + 0.34, -b - 0.34
        ax_w.plot([1.012, 1.022, 1.022, 1.012], [y_top, y_top, y_bottom, y_bottom], transform=trans,
                  clip_on=False, color=INK2, lw=0.6)
        if label == IGNORE:
            name, rule = "ignored", ignore_rules[min(ignored_seen, 1)]
            ignored_seen += 1
        else:
            name, rule = rules[label]
        # Name and rule as one block centred on the bracket (heights in points).
        y_mid = (y_top + y_bottom) / 2
        name_h = 7.5 * 1.25
        rule_h = 6.8 * 1.2 * (rule.count("\n") + 1) if rule else 0.0
        offset = (name_h + rule_h) / 2
        text = dict(xy=(1.035, y_mid), xycoords=trans, textcoords="offset points", va="top", annotation_clip=False)
        ax_w.annotate(name, xytext=(0, offset), fontsize=7.5, color=INK, fontweight="bold", **text)
        if rule:
            ax_w.annotate(rule, xytext=(0, offset - name_h), fontsize=6.8, color=INK2, linespacing=1.2, **text)

    save(fig, out, "labelling")


# --------------------------------------------------------------------------------------
# C. Signal processing
# --------------------------------------------------------------------------------------

def plot_processing(capture: Capture, mean: np.ndarray, std: np.ndarray, out: Path) -> None:
    rows = np.arange(capture.raw.shape[1])

    fig = plt.figure(figsize=(WIDTH, 3.7))
    grid = fig.add_gridspec(2, 2, width_ratios=[1, 0.016], wspace=0.02, hspace=0.32,
                            left=0.075, right=0.935, top=0.92, bottom=0.11)
    ax_r = fig.add_subplot(grid[0, 0])
    ax_p = fig.add_subplot(grid[1, 0], sharex=ax_r)
    bars = (fig.add_subplot(grid[0, 1]), fig.add_subplot(grid[1, 1]))

    raw = capture.raw - capture.raw.mean(axis=0)
    limit = robust_limit(raw)
    mesh_r = ax_r.pcolormesh(capture.raw_t, rows, raw.T, cmap=DIVERGING, vmin=-limit, vmax=limit,
                             shading="nearest", rasterized=True)

    standardized = [(seg.t, (seg.signal - mean) / std) for seg in capture.segments]
    limit = robust_limit(np.concatenate([z for _, z in standardized]))
    for t, z in standardized:
        mesh_p = ax_p.pcolormesh(t, rows, z.T, cmap=DIVERGING, vmin=-limit, vmax=limit,
                                 shading="nearest", rasterized=True)

    # The trimmed filter start-up of each segment.
    trimmed = capture.segments[0].t[0]
    ax_p.axvspan(0, trimmed, color=WASH, lw=0)
    ax_p.text(trimmed / 2, rows[-1] / 2, "dropped", rotation=90, ha="center", va="center", color=INK2, fontsize=7)

    ax_r.set_title("(a) Raw amplitude $|H_k(t)|$, mean removed per subcarrier", loc="left", color=INK, pad=4)
    ax_p.set_title("(b) Network input: 100 Hz grid, Hampel, band-pass 0.5–20 Hz, standardized",
                   loc="left", color=INK, pad=4)
    for ax, cax, mesh, unit in ((ax_r, bars[0], mesh_r, "a.u."), (ax_p, bars[1], mesh_p, "σ")):
        ax.set_ylabel("Subcarrier")
        ax.set_yticks([0, 25, rows[-1]])
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        bar = fig.colorbar(mesh, cax=cax)
        bar.outline.set_visible(False)
        bar.ax.tick_params(labelsize=7, width=0.6, length=2, color=INK2)
        bar.set_label(unit, color=INK2, labelpad=2)
    ax_r.tick_params(labelbottom=False)
    ax_p.set_xlabel("Time since capture start (s)")
    ax_p.set_xlim(0, capture.raw_t[-1])
    ax_p.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(2))

    save(fig, out, "signal_processing")


# --------------------------------------------------------------------------------------
# D. Model
# --------------------------------------------------------------------------------------

def model_shapes(model, channels: int, length: int) -> dict[str, tuple[int, ...]]:
    """Output shape of each stage for one input window (batch dimension dropped)."""
    import torch

    shapes: dict[str, tuple[int, ...]] = {}

    def keep(name):
        def hook(_module, _inputs, output):
            value = output[0] if isinstance(output, tuple) else output
            shapes[name] = tuple(value.shape[1:])
        return hook

    front, head = model.front, model.head
    relus = [m for m in front.convs if isinstance(m, torch.nn.ReLU)]
    handles = [front.mix.register_forward_hook(keep("mix"))]
    handles += [relu.register_forward_hook(keep(f"conv{i}")) for i, relu in enumerate(relus)]
    handles += [head.gru.register_forward_hook(keep("gru")), head.out.register_forward_hook(keep("out"))]
    with torch.no_grad():
        model(torch.zeros(1, channels, length))
    for handle in handles:
        handle.remove()

    return shapes


def plot_model(card: dict, model, capture: Capture, mean: np.ndarray, std: np.ndarray, out: Path) -> None:
    cfg = from_dict(ModelConfig, card["model_config"])
    fs = float(card["dataset_config"]["target_fs"])
    core, hop = from_dict(WindowConfig, card["window_config"]).samples(fs, cfg.total_stride)
    channels, length = int(card["channels"]), cfg.margin + core
    shapes = model_shapes(model, channels, length)

    def count(*modules) -> int:
        return sum(p.numel() for module in modules for p in module.parameters())

    convs = [m for m in model.front.convs]
    conv_layers = [convs[i:i + 3] for i in range(0, len(convs), 3)]            # Conv1d, BatchNorm1d, ReLU
    total = count(model)

    # The input glyph is a real window of the capture, standardized, with the fall near its middle.
    fall = next(event for event in capture.events if event.is_fall)
    seg = next(s for s in capture.segments if s.first <= fall.sample < s.first + s.t.size)
    centre = fall.sample - seg.first
    start = max(0, min(seg.t.size - length, centre - length // 2))
    window = (seg.signal[start:start + length] - mean) / std

    height = 1.95
    fig = plt.figure(figsize=(WIDTH, height))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, WIDTH)
    ax.set_ylim(0, height)
    ax.axis("off")

    y, h = 0.42, 0.78                     # block bottom and height (inches)
    w, gap = 0.84, 0.14                   # block width, arrow length
    fill = matplotlib.colors.to_rgba(BLUE, 0.13)

    def arrow(x0, x1):
        ax.annotate("", xy=(x1, y + h / 2), xytext=(x0, y + h / 2),
                    arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.8, mutation_scale=7, shrinkA=0, shrinkB=0))

    def below(x, text):
        ax.text(x, y - 0.06, text, ha="center", va="top", fontsize=6.5, color=INK2)

    def block(x, title, lines, shape, params):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.05", fc=fill, ec="none"))
        ax.text(x + w / 2, y + h - 0.09, title, ha="center", va="top", fontsize=7.5, fontweight="bold")
        ax.text(x + w / 2, y + h - 0.25, "\n".join(lines), ha="center", va="top", fontsize=6.8, linespacing=1.2)
        ax.text(x + w / 2, y + 0.07, shape, ha="center", va="bottom", fontsize=6.8, color=INK2)
        below(x + w / 2, f"{params:,} param.")
        return x + w

    def dims(shape: tuple[int, ...]) -> str:
        return " × ".join(str(v) for v in shape)

    # Input window.
    x, w_in = 0.1, 0.6
    limit = robust_limit(window)
    ax.imshow(window.T, extent=(x, x + w_in, y + 0.21, y + h), origin="lower", aspect="auto",
              cmap=DIVERGING, vmin=-limit, vmax=limit, interpolation="nearest")
    ax.text(x + w_in / 2, y + h + 0.05, "Input", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax.text(x + w_in / 2, y + 0.07, f"{channels} × {length}", ha="center", va="bottom", fontsize=6.8, color=INK2)
    below(x + w_in / 2, f"{core / fs:g} s + {cfg.margin} samples")
    x += w_in

    # Front end.
    arrow(x, x + gap)
    front_start = x + gap
    x = block(x + gap, "1×1 conv", [f"{channels} → {cfg.mix_channels} ch.", "at each instant"],
              dims(shapes["mix"]), count(model.front.mix))
    for i, (layers, kernel, stride, channels_out) in enumerate(zip(conv_layers, cfg.kernels, cfg.strides,
                                                                    cfg.conv_channels)):
        arrow(x, x + gap)
        x = block(x + gap, "Causal conv", [f"k = {kernel}, stride {stride}", f"{channels_out} ch., BN, ReLU"],
                  dims(shapes[f"conv{i}"]), count(*layers))
    front_end = x

    # Temporal head and output.
    arrow(x, x + gap)
    head_start = x + gap
    x = block(x + gap, "GRU", [f"{cfg.gru_hidden} units", f"{shapes['gru'][0]} steps"],
              f"last state: {shapes['gru'][1]}", count(model.head.gru))
    arrow(x, x + gap)
    x = block(x + gap, "Linear", [f"dropout {cfg.dropout:g}", f"{cfg.gru_hidden} → 1, sigmoid"],
              dims(shapes["out"]), count(model.head.out))
    head_end = x
    arrow(x, x + gap)
    ax.text(x + gap + 0.05, y + h / 2, "p(fall)", ha="left", va="center", fontsize=8, fontweight="bold")
    below(x + gap + 0.24, f"total {total:,}")

    # Groups, and how streaming inference runs each of them (training's stream_logits and the receiver's
    # fall_model.c alike): each front-end output is computed once, and the GRU re-runs over the last steps.
    def bracket(x0, x1, title, note):
        yb = y + h + 0.11
        ax.plot([x0, x0, x1, x1], [yb - 0.04, yb, yb, yb - 0.04], color=INK2, lw=0.6)
        ax.text((x0 + x1) / 2, yb + 0.05, title, ha="center", va="bottom", fontsize=7.5, fontweight="bold")
        ax.text((x0 + x1) / 2, yb + 0.2, note, ha="center", va="bottom", fontsize=6.8, color=INK2, linespacing=1.2)

    bracket(front_start, front_end, "Front end",
            f"total stride {cfg.total_stride}, receptive field {cfg.receptive_field} samples\n"
            "streaming: each step computed once, as samples arrive")
    bracket(head_start, head_end, "Temporal head",
            f"streaming: re-run every {hop / fs:.2f} s\nover the last {shapes['gru'][0]} steps")

    save(fig, out, "model")


# --------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", default=DEFAULT_RUN, help="Run id under models/runs (default: the final model)")
    parser.add_argument("--capture", default=DEFAULT_CAPTURE, help="Fall capture, relative to dataset/raw")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output folder")
    args = parser.parse_args(argv)

    run = load_run(args.run)
    capture = load_capture(run.card, RAW_DIR / args.capture)
    mean = run.model.front.mean.numpy().astype(np.float64)
    std = run.model.front.std.numpy().astype(np.float64)

    plot_labelling(run.card, capture, args.out)
    plot_processing(capture, mean, std, args.out)
    plot_model(run.card, run.model, capture, mean, std, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
