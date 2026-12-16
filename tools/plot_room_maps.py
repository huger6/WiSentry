"""Maps of the recording rooms: where a person disturbs the Wi-Fi link most, with the RSSI and the strength of the
falls recorded on each day.

    python tools/plot_room_maps.py [--room NAME ...] [--no-strength] [--out DIR]

The colour of a map is a model, not a measurement: the free-space strength of the path that a standing person
reflects into the link, against the direct path, from the positions of the boards in dataset/rooms.json
(ml_pipeline/shared/radio.py). 0 dB is a person halfway along the link; the dashed line closes the floor where the
person reaches into the first Fresnel zone and blocks part of the direct path. What was measured, and is shown for
the fall captures only, so that both values come from the same captures: the receiver's RSSI, once per capture (its
mean), and the strength of the fall (check_recording: motion-energy peak over the capture's median). Days and setups
without falls are left out. Run again after new captures: every day with falls appears by itself, and the figures
by day of a room are drawn anew. Writes to docs/paper/figures/rooms/:

overview.png/.svg         every room on the same scale, with the setup of most of its falls
rssi_by_day.png/.svg      median RSSI and strength of the falls of each room on each day
<room>.png/.svg           a room: the map of each setup with falls, and the RSSI and strength of the falls by day
days/<room>__<day>.png    a room on one day: that day's setup, and its falls among the others
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LogNorm, Normalize  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.path import Path as Outline  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from ml_pipeline.rooms import (EMITTER_COLOR, FALL_COLOR, FURNITURE_COLOR, FURNITURE_EDGE, OPENING_COLORS,  # noqa: E402
                               RECEIVER_COLOR, draw_plan)
from ml_pipeline.shared import radio  # noqa: E402
from ml_pipeline.shared.captures import capture_metas, channel, mean_rssi, recorded_at  # noqa: E402
from ml_pipeline.shared.rooms import ROOMS_FILE, Room, Setup, current_room_name, find_setup, load_rooms  # noqa: E402
from ml_pipeline.training.check_recording import check_falls  # noqa: E402
from ml_pipeline.training.config import LABELS_FILE, RAW_DIR  # noqa: E402
from ml_pipeline.training.labels import read_label_catalog  # noqa: E402
from ml_pipeline.visualization.shared.figure_style import (AXIS, BLUE, INK, INK2, PAPER, PAPER_WIDTH,  # noqa: E402
                                                           SEQUENTIAL, SEQUENTIAL_CELLS, SEQUENTIAL_CELLS_2,
                                                           SURFACE, fit_height, save, text_on, use)
import paper_config as paper  # noqa: E402

use(PAPER)

GRID_STEP = 0.05                    # Metres between the points of a map.
GAIN_RANGE = (-15.0, 10.0)          # dB shown by the colour scale; stronger near the boards, weaker far from both.
DEFAULT_CHANNEL = 36
GAIN_LABEL = ("Modelled reflection of", "a standing person (dB)")     # Lines of a vertical colour bar's label


# --------------------------------------------------------------------------------------
# Captures
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Capture:
    stem: str
    label: str
    fall: bool                  # A fall label of dataset/labels.md
    room: str
    setup: str | None           # None when the session matches no setup of the room
    started: datetime | None
    rssi: float | None          # Mean over the capture (dBm)
    channel: int | None
    strength: float | None = None   # Falls only: motion-energy peak over the capture's median

    @property
    def day(self) -> date | None:
        return self.started.date() if self.started else None


def load_captures(rooms: dict[str, Room], raw_dir: Path = RAW_DIR, strengths: dict[str, float] | None = None,
                  labels_file: Path = LABELS_FILE) -> list[Capture]:
    """Every capture of a described room, from its metadata, with the fall strengths given by capture name."""
    catalog = read_label_catalog(labels_file)
    captures = []
    for label, stem, meta in capture_metas(raw_dir):
        session = dict(meta.get("session") or {})
        session["room"] = current_room_name(str(session.get("room") or ""))
        if session["room"] not in rooms:
            continue
        try:
            setup = find_setup(rooms, session)[1].name
        except LookupError:
            setup = None
        captures.append(Capture(stem, label, catalog.is_fall(label), session["room"], setup, recorded_at(stem, meta),
                                mean_rssi(meta), channel(meta), (strengths or {}).get(stem)))
    return captures


def fall_strengths(raw_dir: Path = RAW_DIR) -> dict[str, float]:
    """Strength of the fall of every fall capture with a usable marker, by capture name."""
    return {report["capture"]: report["events"][0]["strength"] for report in check_falls(raw_dir) if report["events"]}


def setups_in_use(room: Room, captures: list[Capture]) -> list[Setup]:
    """The room's setups that have captures, in the order they were first used."""
    first: dict[str, datetime] = {}
    for capture in captures:
        if capture.setup and capture.started and (capture.setup not in first or capture.started < first[capture.setup]):
            first[capture.setup] = capture.started
    return [room.setups[name] for name in sorted(first, key=first.get)]


def fall_setup(room: Room, falls: list[Capture]) -> Setup | None:
    """The setup of most of the room's ``falls``."""
    counts = Counter(c.setup for c in falls if c.setup)
    return room.setups[counts.most_common(1)[0][0]] if counts else None


def link_channel(captures: list[Capture]) -> int:
    channels = Counter(c.channel for c in captures if c.channel)
    return channels.most_common(1)[0][0] if channels else DEFAULT_CHANNEL


def median(values) -> float | None:
    values = [v for v in values if v is not None]
    return float(np.median(values)) if values else None


# --------------------------------------------------------------------------------------
# Link maps
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class LinkMap:
    extent: tuple[float, float, float, float]
    gain: np.ma.MaskedArray         # (rows, columns) dB; masked outside the room
    first_zone: np.ndarray          # (rows, columns) bool
    x: np.ndarray
    y: np.ndarray


def board_point(board) -> tuple[float, float, float]:
    return board.x, board.y, board.height


def link_map(room: Room, setup: Setup, channel_: int = DEFAULT_CHANNEL) -> LinkMap | None:
    """The modelled reflection of a standing person over the room's floor. None without both boards measured."""
    if not (setup.receiver.measured and setup.emitter.measured):
        return None
    x = np.arange(GRID_STEP / 2, room.size[0], GRID_STEP)
    y = np.arange(GRID_STEP / 2, room.size[1], GRID_STEP)
    floor = np.stack(np.meshgrid(x, y), axis=-1)
    outside = ~Outline(room.outline).contains_points(floor.reshape(-1, 2)).reshape(floor.shape[:2])
    emitter, receiver = board_point(setup.emitter), board_point(setup.receiver)
    gain = radio.person_reflection_db(emitter, receiver, floor)
    zone = radio.person_in_first_zone(emitter, receiver, floor, radio.wavelength(channel_)) & ~outside
    return LinkMap((0, x[-1] + GRID_STEP / 2, 0, y[-1] + GRID_STEP / 2), np.ma.masked_array(gain, outside), zone, x, y)


def fall_area_gain(room: Room, link: LinkMap) -> float | None:
    """Power mean of the map over the area of the falls (dB)."""
    if room.fall_area is None:
        return None
    floor = np.stack(np.meshgrid(link.x, link.y), axis=-1).reshape(-1, 2)
    inside = Outline(room.fall_area.outline).contains_points(floor).reshape(link.gain.shape) & ~link.gain.mask
    return float(10 * np.log10(np.mean(10 ** (link.gain.data[inside] / 10)))) if inside.any() else None


def draw_map(ax, room: Room, setup: Setup, link: LinkMap | None, text_size: float = 6.5):
    """The room from above over its link map, its furniture unnamed. Returns the image, for a colour bar."""
    image = None
    if link is not None:
        image = ax.imshow(np.clip(link.gain, *GAIN_RANGE), origin="lower", extent=link.extent, cmap=SEQUENTIAL,
                          norm=Normalize(*GAIN_RANGE), interpolation="nearest", zorder=0)
        if link.first_zone.any():
            ax.contour(link.x, link.y, link.first_zone.astype(float), levels=[0.5], colors=INK, linewidths=0.8,
                       linestyles=[(0, (3, 2))], zorder=2)
    draw_plan(ax, room, setup, text_size=text_size, over_map=True, labels=False)
    ax.set_title("")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    return image


def map_legend(fig, rooms: list[Room], where: str = "upper") -> None:
    """What the marks of the maps stand for, above or below (``where``: "upper" or "lower") the figure."""
    kinds = {opening.kind for room in rooms for opening in room.openings or ()}
    entries = [("Receiver", Line2D([], [], ls="none", marker="o", ms=6, color=RECEIVER_COLOR, mec="white")),
               ("Emitter", Line2D([], [], ls="none", marker="^", ms=6, color=EMITTER_COLOR, mec="white")),
               ("Area of the falls", Line2D([], [], color=FALL_COLOR, ls=(0, (3, 2)), lw=1.2)),
               ("First Fresnel zone", Line2D([], [], color=INK, ls=(0, (3, 2)), lw=0.8)),
               ("Furniture", Patch(facecolor=FURNITURE_COLOR, edgecolor=FURNITURE_EDGE))]
    entries += [(kind.capitalize(), Line2D([], [], color=color, lw=4)) for kind, color in OPENING_COLORS.items()
                if kind in kinds]
    names, handles = zip(*entries)
    fig.legend(handles, names, loc=f"outside {where} center", ncols=len(names), frameon=False, labelcolor=INK,
               fontsize=7, handlelength=1.8, columnspacing=1.2)


def gain_colorbar(fig, image, axes, orientation: str = "vertical") -> None:
    if image is None:
        return
    bar = fig.colorbar(image, ax=axes, orientation=orientation, shrink=0.85, aspect=30, pad=0.02)
    bar.set_label(("\n" if orientation == "vertical" else " ").join(GAIN_LABEL), color=INK2)
    bar.outline.set_visible(False)
    bar.ax.tick_params(width=0.6, length=2, color=INK2)


# --------------------------------------------------------------------------------------
# Measurements by day
# --------------------------------------------------------------------------------------

def days_of(captures: list[Capture]) -> list[date]:
    return sorted({c.day for c in captures if c.day})


def day_label(day: date) -> str:
    return f"{day.day} {day:%b}"


def strength_axis(ax) -> None:
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(FixedLocator([2, 5, 10, 20, 50, 100, 200, 500]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))


def draw_days(ax_rssi, ax_strength, falls: list[Capture], setup_numbers: dict[str, int],
              highlight: date | None = None) -> None:
    """The RSSI and the strength of every fall, one column per day, with medians."""
    days = days_of(falls)
    rng = np.random.default_rng(0)
    for ax, value in ((ax_rssi, lambda c: c.rssi), (ax_strength, lambda c: c.strength)):
        labels = []
        for i, day in enumerate(days):
            values = [value(c) for c in falls if c.day == day and value(c) is not None]
            color = BLUE if highlight in (None, day) else AXIS
            if values:
                ax.scatter(i + rng.uniform(-0.22, 0.22, len(values)), values, s=7, color=color, alpha=0.75,
                           linewidths=0, zorder=2)
                ax.plot([i - 0.32, i + 0.32], [np.median(values)] * 2, color=INK, lw=1.3, zorder=3,
                        solid_capstyle="round")
            setups = sorted({setup_numbers[c.setup] for c in falls if c.day == day and c.setup in setup_numbers})
            setup_text = f"\nsetup {', '.join(map(str, setups))}" if len(setup_numbers) > 1 and setups else ""
            labels.append(f"{day_label(day)}\nn = {len(values)}{setup_text}")
        ax.set_xticks(range(len(days)), labels, fontsize=6.3)
        ax.tick_params(axis="x", length=0)
        ax.set_xlim(-0.6, len(days) - 0.4)
        ax.grid(axis="y", zorder=0)
    ax_rssi.set_ylabel("Receiver RSSI (dBm)")
    ax_strength.set_ylabel("Fall strength")
    ax_rssi.set_title("RSSI of the falls", loc="left", color=INK, pad=4, fontsize=7.5)
    ax_strength.set_title("Strength of the falls", loc="left", color=INK, pad=4, fontsize=7.5)
    strength_axis(ax_strength)


# --------------------------------------------------------------------------------------
# Figures
# --------------------------------------------------------------------------------------

def map_size(room: Room, width: float) -> float:
    """Height (inches) of a map of ``width`` inches that keeps the room's proportions."""
    return width * (room.size[1] + 0.9) / (room.size[0] + 0.8)


def _room_layout(room: Room, maps: int):
    """A figure with ``maps`` maps of the room and the two panels of measurements by day. A single map goes on
    the left with the panels stacked beside it; several go side by side above the panels."""
    if maps == 1:
        width = 2.9
        height = max(3.6, min(4.6, map_size(room, width)))
        fig = plt.figure(figsize=(PAPER_WIDTH, height), layout="constrained")
        left, right = fig.subfigures(1, 2, width_ratios=(width + 0.6, PAPER_WIDTH - width - 0.6))
        return fig, left, np.atleast_1d(left.subplots(1, 1)), right.subplots(2, 1)
    width = (PAPER_WIDTH - 0.9) / maps
    height = min(3.6, map_size(room, width))
    fig = plt.figure(figsize=(PAPER_WIDTH, height + 2.3), layout="constrained")
    top, bottom = fig.subfigures(2, 1, height_ratios=(height + 0.2, 2.1))
    return fig, top, np.atleast_1d(top.subplots(1, maps)), bottom.subplots(1, 2)


def plot_room(room: Room, falls: list[Capture], out: Path, day: date | None = None) -> None:
    """A room's maps and the RSSI and strength of its falls by day; with ``day``, that day's setup and falls
    highlighted."""
    in_use = setups_in_use(room, falls)
    numbers = {setup.name: i + 1 for i, setup in enumerate(in_use)}
    shown = in_use
    if day is not None:
        names = {c.setup for c in falls if c.day == day and c.setup}
        shown = [setup for setup in in_use if setup.name in names]
    if not shown:
        return
    fig, map_figure, maps, (ax_rssi, ax_strength) = _room_layout(room, len(shown))
    image = None
    for ax, setup in zip(maps, shown):
        link = link_map(room, setup, link_channel([c for c in falls if c.setup == setup.name]))
        image = draw_map(ax, room, setup, link) or image
        used = days_of([c for c in falls if c.setup == setup.name])
        when = f"{day_label(used[0])}" + (f" to {day_label(used[-1])}" if len(used) > 1 else "")
        title = f"Setup {numbers[setup.name]}, falls {when}" if len(in_use) > 1 else f"Falls {when}"
        area = fall_area_gain(room, link) if link else None
        if area is not None:
            title += f"\nfall area {area:+.1f} dB"
        ax.set_title(title, loc="left", color=INK, pad=4, fontsize=7.5)
    gain_colorbar(map_figure, image, maps)
    map_legend(fig, [room], "lower")
    draw_days(ax_rssi, ax_strength, falls, numbers, highlight=day)
    if day is None:
        save(fig, out, paper.file_name(room.name))
        return
    today = [c for c in falls if c.day == day]
    rssi, strength = median(c.rssi for c in today), median(c.strength for c in today)
    summary = (f"{paper.room_name(room.name)}, {day.day} {day:%B %Y}: {len(today)} falls"
               + (f", RSSI median {rssi:.1f} dBm" if rssi is not None else "")
               + (f", strength median {strength:.0f}×" if strength is not None else ""))
    fig.suptitle(summary, x=0.01, ha="left", fontsize=8, color=INK)
    save(fig, out / "days", f"{paper.file_name(room.name)}__{day:%Y-%m-%d}", (".png",))


def plot_overview(rooms: list[Room], falls: list[Capture], out: Path) -> None:
    """Every room on the same scale, each with the setup of most of its falls and their median RSSI and strength."""
    shown = [(room, fall_setup(room, [c for c in falls if c.room == room.name])) for room in rooms]
    shown = [(room, setup) for room, setup in shown if setup is not None]
    if not shown:
        return
    depth = max(room.size[1] for room, _ in shown)
    widths = [room.size[0] + 0.8 for room, _ in shown]     # The x range of each map: one scale for all
    fig, axes = plt.subplots(1, len(shown), figsize=(PAPER_WIDTH, 4.5), layout="constrained", sharey=True,
                             gridspec_kw=dict(width_ratios=widths), squeeze=False)
    axes = axes[0]
    image = None
    for ax, (room, setup) in zip(axes, shown):
        mine = [c for c in falls if c.room == room.name and c.setup == setup.name]
        image = draw_map(ax, room, setup, link_map(room, setup, link_channel(mine)), text_size=5.5) or image
        rssi, strength = median(c.rssi for c in mine), median(c.strength for c in mine)
        lines = [paper.room_name(room.name),
                 f"{len(mine)} falls" + (f", RSSI {rssi:.1f} dBm" if rssi is not None else "")]
        if strength is not None:
            lines.append(f"strength {strength:.0f}×")
        ax.set_title("\n".join(lines), loc="left", color=INK, pad=4, fontsize=7)
        ax.set_ylabel("")
    axes[0].set_ylim(-0.5, depth + 0.4)                  # Shared: the deepest room sets it for all
    axes[0].set_ylabel("y (m)")
    gain_colorbar(fig, image, list(axes), orientation="horizontal")
    map_legend(fig, [room for room, _ in shown])
    fit_height(fig, axes)
    save(fig, out, "overview")


def plot_rssi_by_day(rooms: list[Room], falls: list[Capture], out: Path) -> None:
    """Median RSSI and strength of the falls of each room on each day, as two tables of coloured cells."""
    days = days_of(falls)
    names = [room.name for room in rooms]
    if not days or not names:
        return
    panels = (("(a) Median RSSI of the falls at the receiver (dBm), and falls", lambda c: c.rssi, SEQUENTIAL_CELLS,
               None),
              ("(b) Median strength of the falls, and falls", lambda c: c.strength, SEQUENTIAL_CELLS_2, "log"))
    fig, axes = plt.subplots(2, 1, figsize=(PAPER_WIDTH, 0.9 + 0.4 * len(names) * 2), layout="constrained")
    for ax, (title, value, cmap, scale) in zip(axes, panels):
        table = np.full((len(names), len(days)), np.nan)
        counts = np.zeros(table.shape, dtype=int)
        for r, name in enumerate(names):
            for d, day in enumerate(days):
                values = [value(c) for c in falls if c.room == name and c.day == day and value(c) is not None]
                if values:
                    table[r, d], counts[r, d] = np.median(values), len(values)
        finite = table[np.isfinite(table)]
        if finite.size == 0:
            ax.set_axis_off()
            continue
        norm = LogNorm(finite.min(), finite.max()) if scale == "log" else Normalize(finite.min(), finite.max())
        ax.pcolormesh(np.ma.masked_invalid(table), cmap=cmap, norm=norm, edgecolors=SURFACE, linewidth=2)
        for r in range(len(names)):
            for d in range(len(days)):
                if np.isfinite(table[r, d]):
                    text = f"{table[r, d]:.1f}" if scale is None else f"{table[r, d]:.0f}×"
                    ax.text(d + 0.5, r + 0.5, f"{text}\n{counts[r, d]}", ha="center", va="center", fontsize=6.3,
                            color=text_on(cmap(norm(table[r, d]))), linespacing=1.15)
        ax.set_xticks(np.arange(len(days)) + 0.5, [day_label(day) for day in days], fontsize=6.5)
        ax.set_yticks(np.arange(len(names)) + 0.5, [paper.room_name(name) for name in names])
        ax.tick_params(length=0)
        ax.invert_yaxis()
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title(title, loc="left", color=INK, pad=4)
    save(fig, out, "rssi_by_day")


# --------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------

def clear_days(room: Room, out: Path) -> None:
    """Remove the room's figures by day, so that a day that has no falls any more leaves none behind."""
    for path in (out / "days").glob(f"{paper.file_name(room.name)}__*.png"):
        path.unlink()


def draw(rooms: dict[str, Room], captures: list[Capture], out: Path) -> None:
    """Every figure of ``rooms``, from their fall captures only: the RSSI and the strength of the same captures."""
    falls = [c for c in captures if c.fall and c.room in rooms]
    ordered = [rooms[name] for name in paper.room_order({c.room for c in falls})]
    plot_overview(ordered, falls, out)
    plot_rssi_by_day(ordered, falls, out)
    for room in rooms.values():
        clear_days(room, out)
    for room in ordered:
        mine = [c for c in falls if c.room == room.name]
        plot_room(room, mine, out)
        for day in days_of(mine):
            plot_room(room, mine, out, day)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--room", action="append", help="Only this room (can be repeated)")
    parser.add_argument("--no-strength", action="store_true",
                        help="Skip the fall strengths, which read every fall capture (slow)")
    parser.add_argument("--raw", type=Path, default=RAW_DIR, help="Dataset folder (default: dataset/raw)")
    parser.add_argument("--rooms-file", type=Path, default=ROOMS_FILE, help="Room descriptions")
    parser.add_argument("--out", type=Path, default=paper.FIGURE_DIR / "rooms", help="Output folder")
    args = parser.parse_args(argv)

    rooms = load_rooms(args.rooms_file)
    unknown = set(args.room or ()) - set(rooms)
    if unknown:
        parser.error(f"not in {args.rooms_file.name}: {', '.join(sorted(unknown))}")
    strengths = None if args.no_strength else fall_strengths(args.raw)
    draw({name: rooms[name] for name in args.room or rooms}, load_captures(rooms, args.raw, strengths), args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
