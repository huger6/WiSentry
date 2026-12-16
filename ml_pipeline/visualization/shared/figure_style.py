"""House style of the project's figures: the reference palette of the data-viz method (light mode),
matplotlib presets, and saving.

PAPER suits figures for the paper: 7-8 pt text for a 16 cm text width (PAPER_WIDTH), saved as a 300 dpi PNG
and an SVG. REPORT suits figures read on screen: 10 pt text and a grid, saved as a 200 dpi PNG.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
from matplotlib.colors import LinearSegmentedColormap, to_rgb

# Inks and surfaces.
INK, INK2, GRID, AXIS, SURFACE, WASH = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff", "#efefef"

# Categorical slots, always used from the first and in this order: the order keeps neighbours apart
# for every kind of colour vision. Orange and aqua are below 3:1 against the surface, so a chart that
# uses them names its series in a legend or with labels.
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
CATEGORICAL = (BLUE, ORANGE, AQUA, YELLOW, "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")

# Blue steps 100 to 700 (light to dark): the whole ramp encodes a continuous magnitude, from step 250 on
# it encodes ordered groups that must all stand out from the surface.
BLUE_STEPS = ("#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0",
              "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e")
RAMP = ("#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96", "#0e3d7e")
ORANGE_RAMP = ("#f6a06c", "#f47230", "#c2501a", "#7a2e0e")    # A second magnitude shown next to a blue one.
SEQUENTIAL = LinearSegmentedColormap.from_list("wisentry_blue", BLUE_STEPS)    # Fields: low values fade out.
# Cells that must all stand out from the surface, even the lowest.
SEQUENTIAL_CELLS = LinearSegmentedColormap.from_list("wisentry_blue_cells", RAMP)
SEQUENTIAL_CELLS_2 = LinearSegmentedColormap.from_list("wisentry_orange_cells", ORANGE_RAMP)
DIVERGING = "RdBu_r"                    # Blue <-> red around a neutral light midpoint.

DOT = dict(s=64, linewidths=2, edgecolors=SURFACE, zorder=3)     # 8 px marker with a 2 px surface ring.
PAPER_WIDTH = 6.3                       # Inches: a 16 cm text width.

_BASE = {
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": AXIS, "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": GRID, "axes.axisbelow": True, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
}
PAPER = {
    **_BASE,
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
    "mathtext.fontset": "custom", "mathtext.rm": "Helvetica Neue", "mathtext.it": "Helvetica Neue:italic",
    "mathtext.cal": "Helvetica Neue",
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 2.5, "ytick.major.size": 2.5, "grid.linewidth": 0.6,
    "savefig.dpi": 300, "svg.fonttype": "path",
}
REPORT = {**_BASE, "font.size": 10, "axes.grid": True, "grid.linewidth": 0.8, "savefig.dpi": 200}


def text_on(fill) -> str:
    """Colour of text written on ``fill``: the surface colour on darker fills, the text ink on lighter ones."""
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(fill)]
    luminance = 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    return SURFACE if luminance < 0.25 else INK


def use(preset: dict) -> None:
    """Apply a preset to every figure drawn after this call."""
    matplotlib.rcParams.update(preset)


def fit_height(figure, axes, rounds: int = 3) -> None:
    """Shrink a constrained-layout figure until ``axes``, drawn to scale, fill the height of their slots: removes
    the empty band that maps and plans leave when the width limits them."""
    for _ in range(rounds):                     # Each change moves the labels a little, so repeat until it settles.
        figure.draw_without_rendering()         # Runs the layout, to know the sizes.
        slack = min(ax.get_position(original=True).height - ax.get_position().height for ax in axes)
        if slack * figure.get_figheight() < 0.01:
            return
        figure.set_figheight(figure.get_figheight() * (1 - slack))


def save(figure, folder: Path, name: str, suffixes: tuple[str, ...] = (".png", ".svg")) -> list[Path]:
    """Write ``figure`` as folder/name with each suffix, on the chart surface, then close it. Returns the paths."""
    import matplotlib.pyplot as plt     # Here, so that importing this module leaves the backend alone.

    folder.mkdir(parents=True, exist_ok=True)
    paths = [folder / f"{name}{suffix}" for suffix in suffixes]
    for path in paths:
        figure.savefig(path, facecolor=SURFACE)
    plt.close(figure)
    print(f"wrote {folder / name}{' and '.join(suffixes)}")
    return paths
