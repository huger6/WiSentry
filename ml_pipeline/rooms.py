"""Check and draw the room descriptions of dataset/rooms.json (docs/rooms.md)."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from ml_pipeline.shared.rooms import (ROOMS_FILE, Room, RoomError, Setup, blocking_furniture, crossing, find_setup,
                                      load_rooms, missing_measurements, setup_profile)

PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / "dataset" / "raw"
FIGURE_DIR = PROJECT_DIR / "docs" / "generated" / "figures" / "rooms"

# Receiver, emitter and fall area: told apart with any color vision, and by shape.
RECEIVER_COLOR, EMITTER_COLOR, FALL_COLOR = "#1f5fbf", "#c2571a", "#00997a"
FURNITURE_COLOR, BLOCKING_COLOR, FURNITURE_EDGE = "#e4e0d8", "#d9a38a", "#8a8375"
OPENING_COLORS = {"door": "#6b4a2b", "window": "#5aa5c8"}
LINE_COLOR, WALL_COLOR, TEXT_COLOR = "#888888", "#333333", "#191919"

SIDE_MARGIN = 0.3        # White space left and right of a picture, in inches.
CHAR_WIDTH = 0.011       # Width of a label character in the side view, as a share of the link's length.
MAX_PLAN_SHARE = 0.65    # Largest share of the width for the plan, so that a long room leaves space for the side view.


def capture_setups(rooms: dict[str, Room], raw_dir: Path = RAW_DIR) -> tuple[Counter, Counter]:
    """Captures per (room, setup), and per reason when no setup is found."""
    found, problems = Counter(), Counter()
    for path in sorted(raw_dir.glob("*/logs/*/*.meta.json")):
        try:
            session = json.loads(path.read_text(encoding="utf-8-sig")).get("session") or {}
            room, setup = find_setup(rooms, session)
            found[room.name, setup.name] += 1
        except LookupError as error:
            problems[str(error)] += 1
        except ValueError:
            problems["unreadable metadata"] += 1
    return found, problems


def _value(value) -> str:
    if value is None:
        return "not measured"
    if isinstance(value, bool):
        return "yes" if value else "no"
    return f"{value:.2f}"


def check(rooms: dict[str, Room], selected: dict[str, Room], raw_dir: Path = RAW_DIR) -> None:
    """Print the selected rooms, what is missing in them, and the captures without a setup."""
    found, problems = capture_setups(rooms, raw_dir)
    for room in selected.values():
        print(f"\n{room.name} ({room.size[0]:g} x {room.size[1]:g} m)")
        for setup in room.setups.values():
            print(f"  setup {setup.name}: {found[room.name, setup.name]} captures")
            profile = setup_profile(room, setup)
            for name, value in (profile or {}).items():
                print(f"    {name}: {_value(value)}")
        missing = missing_measurements(room)
        print(f"  still to measure: {', '.join(missing) if missing else 'nothing'}")
    if problems:
        print("\nCaptures without a setup:")
        for reason, count in problems.most_common():
            print(f"  {count}: {reason}")


def draw_plan(axis, room: Room, setup: Setup, text_size: float = 9, over_map: bool = False,
              labels: bool = True) -> None:
    """The room from above, with the boards' labels at ``text_size`` points and the rest a point or two smaller.

    ``over_map`` draws it on top of a map of the floor: the area of the falls as an outline only, so that it
    does not tint the map, the boards ringed in white and labelled with their height only (a legend names
    them), always inside the plan, as the map's scale leaves no room for them outside. Without ``labels`` the
    furniture, the openings and the area of the falls go unnamed.
    """
    from matplotlib.patches import Polygon

    small = text_size - 1
    ring = {"markeredgecolor": "white", "markeredgewidth": 1.5} if over_map else {}

    axis.add_patch(Polygon(room.outline, closed=True, fill=False, linewidth=2, edgecolor=WALL_COLOR))
    for item in room.furniture or ():
        axis.add_patch(Polygon(item.area.outline, closed=True, edgecolor=FURNITURE_EDGE,
                               facecolor="none" if item.hangs else FURNITURE_COLOR,
                               linestyle="--" if item.hangs else "-", hatch="//" if item.material == "metal" else None))
        if not labels:
            continue
        width, depth = (side[1] - side[0] for side in (item.area.x, item.area.y))
        kind = item.kind.replace(" ", "\n") if width < 0.6 else item.kind
        if item.height is None:
            heights = ""
        elif item.hangs and item.bottom is not None:
            heights = f"\n{item.bottom:g}-{item.height:g} m"     # From its lowest part to its top.
        else:
            heights = f"\n{item.height:g} m"
        axis.text(*item.area.center, kind + heights,
                  ha="center", va="center", rotation=90 if depth > 1.5 * width else 0,
                  fontsize=small if max(width, depth) > 0.8 else small - 1)
    if room.fall_area is not None:
        if over_map:
            axis.add_patch(Polygon(room.fall_area.outline, closed=True, facecolor="none", edgecolor=FALL_COLOR,
                                   linestyle="--", linewidth=1.2, zorder=2.5))
        else:
            axis.add_patch(Polygon(room.fall_area.outline, closed=True, facecolor=FALL_COLOR, alpha=0.12,
                                   edgecolor=FALL_COLOR, linestyle="--", zorder=0.5))
        if labels:
            axis.text(*room.fall_area.center, "falls", color=TEXT_COLOR, ha="center", va="center", fontsize=small,
                      zorder=2.5)
    for opening in room.openings or ():
        axis.plot(*zip(opening.start, opening.end), color=OPENING_COLORS[opening.kind], linewidth=6,
                  solid_capstyle="butt")
        if not labels:
            continue
        # The name goes outside the wall, next to the middle of the opening.
        middle = [(a + b) / 2 for a, b in zip(opening.start, opening.end)]
        along_x = abs(opening.end[0] - opening.start[0]) >= abs(opening.end[1] - opening.start[1])
        wall = 1 if along_x else 0              # The coordinate that says which wall it is.
        out = 11 if middle[wall] > room.size[wall] / 2 else -11
        axis.annotate(opening.kind, middle, textcoords="offset points", xytext=(0, out) if along_x else (out, 0),
                      rotation=0 if along_x else 90, ha="center", va="center", fontsize=small, color=TEXT_COLOR)
    receiver, emitter = setup.receiver, setup.emitter
    if receiver.measured and emitter.measured:
        axis.plot([receiver.x, emitter.x], [receiver.y, emitter.y], color=LINE_COLOR, linestyle=":")
    for board, name, color, marker in ((receiver, "receiver", RECEIVER_COLOR, "o"),
                                       (emitter, "emitter", EMITTER_COLOR, "^")):
        if board.x is None or board.y is None:
            continue
        axis.plot(board.x, board.y, marker=marker, markersize=text_size + 1, color=color, linestyle="none",
                  zorder=3, **ring)
        height = "? m" if board.height is None else f"{board.height:g} m"
        right, top = board.x > room.size[0] / 2, board.y > room.size[1] / 2
        if not over_map and min(board.y, room.size[1] - board.y) < 0.35:
            # Next to the door's wall or the far wall: the label goes outside, where it covers nothing.
            axis.annotate(f"{name} {height}", (board.x, room.size[1] if top else 0),
                          textcoords="offset points",
                          color=TEXT_COLOR, fontsize=text_size, xytext=(8 if right else -8, 12 if top else -12),
                          ha="right" if right else "left", va="center")
            continue
        # Keep the label inside the plan.
        axis.annotate(height if over_map else f"{name}\n{height}", (board.x, board.y), textcoords="offset points",
                      color=TEXT_COLOR,
                      fontsize=text_size, zorder=3,
                      xytext=(-10 if right else 10, -10 if top else 10), ha="right" if right else "left",
                      va="top" if top else "bottom",
                      bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8, "pad": 1})
    axis.set_xlim(-0.4, room.size[0] + 0.4)
    axis.set_ylim(-0.5, room.size[1] + 0.4)
    axis.set_aspect("equal")
    axis.set_xlabel("x: along the wall of the main door (m)")
    axis.set_ylabel("y: away from that wall (m)")
    axis.set_title("From above")


def _draw_side(axis, room: Room, setup: Setup) -> None:
    """The height of the direct line between the boards, and what it passes over."""
    profile = setup_profile(room, setup)
    axis.set_title("Along the line between the boards")
    if profile is None:
        axis.text(0.5, 0.5, "The boards are not measured yet", ha="center", va="center", transform=axis.transAxes)
        axis.set_axis_off()
        return
    receiver, emitter = setup.receiver, setup.emitter
    start, end = (receiver.x, receiver.y), (emitter.x, emitter.y)
    length = ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5
    blocking = blocking_furniture(room, setup)
    for item in room.furniture or ():
        part = crossing(item.area, start, end)
        if part is not None:
            middle, width = (part[0] + part[1]) / 2 * length, (part[1] - part[0]) * length
            if None in (item.height, item.bottom):
                # The whole height, with a dotted edge: where it ends is not known.
                axis.axvspan(part[0] * length, part[1] * length, facecolor=FURNITURE_COLOR, alpha=0.4,
                             edgecolor=FURNITURE_EDGE, linestyle=":", zorder=0.4)
                axis.text(middle, 0.9 if item.hangs else 0.05, item.kind, ha="center", fontsize=8, rotation=90,
                          va="top" if item.hangs else "bottom", transform=axis.get_xaxis_transform())
                continue
            axis.bar(middle, item.height - item.bottom, bottom=item.bottom, width=width, edgecolor=FURNITURE_EDGE,
                     color=BLOCKING_COLOR if item in blocking else FURNITURE_COLOR)
            axis.text(middle, (item.bottom + item.height) / 2, item.kind, ha="center", va="center", fontsize=8,
                      rotation=90 if len(item.kind) * CHAR_WIDTH * length > width else 0)   # Upright if it would not fit.
    if room.fall_area is not None:
        part = crossing(room.fall_area, start, end)
        if part is not None:
            axis.axvspan(part[0] * length, part[1] * length, color=FALL_COLOR, alpha=0.12, zorder=0.5)
            axis.text((part[0] + part[1]) / 2 * length, 0.98, "falls", color=TEXT_COLOR, ha="center", va="top",
                      fontsize=8, transform=axis.get_xaxis_transform())
    axis.plot([0, length], [receiver.height, emitter.height], color=LINE_COLOR, linestyle=":")
    axis.plot(0, receiver.height, "o", markersize=10, color=RECEIVER_COLOR)
    axis.plot(length, emitter.height, "^", markersize=10, color=EMITTER_COLOR)
    top = room.ceiling or max(2.5, receiver.height, emitter.height)
    axis.set_ylim(0, top)
    axis.set_xlim(-0.2, length + 0.2)
    axis.set_xlabel("distance from the receiver (m)")
    axis.set_ylabel("height (m)")


def legend_entries(room: Room, setup: Setup) -> list[tuple[str, object]]:
    """Name and sample of everything that appears in a setup's picture."""
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    def marker(shape: str, color: str) -> Line2D:
        return Line2D([], [], marker=shape, color=color, markersize=9, linestyle="none")

    receiver, emitter = setup.receiver, setup.emitter
    furniture = room.furniture or ()
    entries = [("Wall", Line2D([], [], color=WALL_COLOR, linewidth=2))]
    if None not in (receiver.x, receiver.y):
        entries.append(("Receiver (ESP32), with its height", marker("o", RECEIVER_COLOR)))
    if None not in (emitter.x, emitter.y):
        entries.append(("Emitter (router), with its height", marker("^", EMITTER_COLOR)))
    if receiver.measured and emitter.measured:
        entries.append(("Direct line between the boards", Line2D([], [], color=LINE_COLOR, linestyle=":")))
    if room.fall_area is not None:
        entries.append(("Area of the falls", Patch(facecolor=FALL_COLOR, alpha=0.25, edgecolor=FALL_COLOR)))
    if any(item.hangs for item in furniture):
        entries.append(("Hangs from the ceiling", Patch(facecolor="none", edgecolor=FURNITURE_EDGE, linestyle="--")))
    if any(item.material != "metal" and item.height is not None and not item.hangs for item in furniture):
        entries.append(("Furniture, with its height", Patch(facecolor=FURNITURE_COLOR, edgecolor=FURNITURE_EDGE)))
    if any(None in (item.height, item.bottom) for item in furniture):
        entries.append(("Furniture, height not measured", Patch(facecolor=FURNITURE_COLOR, edgecolor=FURNITURE_EDGE,
                                                                linestyle=":")))
    if any(item.material == "metal" for item in furniture):
        entries.append(("Metal furniture (from above)", Patch(facecolor=FURNITURE_COLOR, edgecolor=FURNITURE_EDGE,
                                                              hatch="//")))
    if receiver.measured and emitter.measured and blocking_furniture(room, setup):
        entries.append(("Furniture that blocks the line (side view)",
                        Patch(facecolor=BLOCKING_COLOR, edgecolor=FURNITURE_EDGE)))
    kinds = {opening.kind for opening in room.openings or ()}
    entries += [(kind.capitalize(), Line2D([], [], color=color, linewidth=6))
                for kind, color in OPENING_COLORS.items() if kind in kinds]
    return entries


def _fit_plan(figure, plan, side) -> None:
    """Share the width so that the plan, which keeps the room's proportions, fills its part of the figure."""
    for _ in range(3):                          # Each change moves the labels a little, so repeat until it settles.
        figure.draw_without_rendering()         # Runs the layout, to know the sizes.
        height = side.get_position(original=True).height * figure.get_figheight()
        total = sum(axis.get_position(original=True).width for axis in (plan, side)) * figure.get_figwidth()
        width = min(height / plan.get_data_ratio(), MAX_PLAN_SHARE * total)
        plan.get_gridspec().set_width_ratios((width, total - width))


def draw(rooms: dict[str, Room], folder: Path = FIGURE_DIR) -> list[Path]:
    """One picture per setup, to check the measurements by eye."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for room in rooms.values():
        for setup in room.setups.values():
            figure = Figure(figsize=(11, 5.8), layout="constrained")
            FigureCanvasAgg(figure)
            plan, side = figure.subplots(1, 2, width_ratios=(3, 2))
            draw_plan(plan, room, setup)
            _draw_side(side, room, setup)
            figure.suptitle(f"{room.name} / {setup.name}")
            names, samples = zip(*legend_entries(room, setup))
            figure.legend(samples, names, loc="outside lower center", ncols=min(4, len(names)), fontsize=9,
                          frameon=False, labelcolor=TEXT_COLOR)
            # The same margin on both sides.
            margin = SIDE_MARGIN / figure.get_figwidth()
            figure.get_layout_engine().set(rect=(margin, 0, 1 - 2 * margin, 1), wspace=0.06)
            _fit_plan(figure, plan, side)
            path = folder / f"{room.name}__{setup.name}.png"
            figure.savefig(path, dpi=110)
            paths.append(path)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "draw"))
    parser.add_argument("--room", action="append", help="Only this room (can be repeated).")
    parser.add_argument("--file", type=Path, default=ROOMS_FILE)
    args = parser.parse_args()
    try:
        rooms = load_rooms(args.file)
    except RoomError as error:
        raise SystemExit(f"{args.file} has mistakes:\n{error}")
    unknown = set(args.room or ()) - set(rooms)
    if unknown:
        parser.error(f"not in {args.file.name}: {', '.join(sorted(unknown))}")
    selected = {name: room for name, room in rooms.items() if not args.room or name in args.room}
    if args.command == "draw":
        for path in draw(selected):
            print(path)
    else:
        check(rooms, selected)


if __name__ == "__main__":
    main()
