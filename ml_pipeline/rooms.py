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

RECEIVER_COLOR, EMITTER_COLOR, FALL_COLOR = "#1f5fbf", "#c2571a", "#b03a5b"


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


def _draw_plan(axis, room: Room, setup: Setup) -> None:
    """The room from above."""
    from matplotlib.patches import Polygon, Rectangle

    axis.add_patch(Polygon(room.outline, closed=True, fill=False, linewidth=2, edgecolor="#333333"))
    for item in room.furniture or ():
        x, y = item.area.x, item.area.y
        axis.add_patch(Rectangle((x[0], y[0]), x[1] - x[0], y[1] - y[0], facecolor="#e4e0d8", edgecolor="#8a8375",
                                 hatch="//" if item.material == "metal" else None))
        axis.text(*item.area.center, f"{item.kind}\n{item.height:g} m", ha="center", va="center", fontsize=8)
    if room.fall_area is not None:
        x, y = room.fall_area.x, room.fall_area.y
        axis.add_patch(Rectangle((x[0], y[0]), x[1] - x[0], y[1] - y[0], facecolor=FALL_COLOR, alpha=0.12,
                                 edgecolor=FALL_COLOR, linestyle="--"))
        axis.text(x[0] + 0.05, y[1] - 0.05, "falls", color=FALL_COLOR, va="top", fontsize=8)
    for opening in room.openings or ():
        color = "#6b4a2b" if opening.kind == "door" else "#5aa5c8"
        axis.plot(*zip(opening.start, opening.end), color=color, linewidth=6, solid_capstyle="butt")
        axis.annotate(opening.kind, opening.start, textcoords="offset points", xytext=(0, -14), fontsize=8, color=color)
    receiver, emitter = setup.receiver, setup.emitter
    if receiver.measured and emitter.measured:
        axis.plot([receiver.x, emitter.x], [receiver.y, emitter.y], color="#888888", linestyle=":")
    for board, name, color, marker in ((receiver, "receiver", RECEIVER_COLOR, "o"),
                                       (emitter, "emitter", EMITTER_COLOR, "^")):
        if board.x is None or board.y is None:
            continue
        axis.plot(board.x, board.y, marker=marker, markersize=10, color=color, linestyle="none")
        height = "? m" if board.height is None else f"{board.height:g} m"
        # Keep the label inside the plan.
        right, top = board.x > room.size[0] / 2, board.y > room.size[1] / 2
        axis.annotate(f"{name}\n{height}", (board.x, board.y), textcoords="offset points", color=color, fontsize=9,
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
            axis.bar((part[0] + part[1]) / 2 * length, item.height, width=(part[1] - part[0]) * length,
                     color="#d9a38a" if item in blocking else "#e4e0d8", edgecolor="#8a8375")
            axis.text((part[0] + part[1]) / 2 * length, item.height / 2, item.kind, ha="center", va="center", fontsize=8)
    if room.fall_area is not None:
        part = crossing(room.fall_area, start, end)
        if part is not None:
            axis.axvspan(part[0] * length, part[1] * length, color=FALL_COLOR, alpha=0.12)
            axis.text((part[0] + part[1]) / 2 * length, 0.03, "falls", color=FALL_COLOR, ha="center", fontsize=8)
    axis.plot([0, length], [receiver.height, emitter.height], color="#888888", linestyle=":")
    axis.plot(0, receiver.height, "o", markersize=10, color=RECEIVER_COLOR)
    axis.plot(length, emitter.height, "^", markersize=10, color=EMITTER_COLOR)
    top = room.ceiling or max(2.5, receiver.height, emitter.height)
    axis.set_ylim(0, top)
    axis.set_xlim(-0.2, length + 0.2)
    axis.set_xlabel("distance from the receiver (m)")
    axis.set_ylabel("height (m)")


def draw(rooms: dict[str, Room], folder: Path = FIGURE_DIR) -> list[Path]:
    """One picture per setup, to check the measurements by eye."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for room in rooms.values():
        for setup in room.setups.values():
            figure = Figure(figsize=(11, 5), layout="constrained")
            FigureCanvasAgg(figure)
            plan, side = figure.subplots(1, 2, width_ratios=(3, 2))
            _draw_plan(plan, room, setup)
            _draw_side(side, room, setup)
            figure.suptitle(f"{room.name} / {setup.name}")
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
