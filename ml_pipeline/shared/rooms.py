"""Room descriptions: size, furniture and board placement (format in docs/rooms.md).

``dataset/rooms.json`` describes the recording rooms. A room has one or more setups; a setup is
one placement of the two boards. All values are in metres and ``null`` means "not measured yet".

``setup_profile`` turns a description into the numbers that describe the radio link, so that two
rooms can be compared whoever described them (this file, or a caregiver in the app).
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import math
from pathlib import Path

SCHEMA = 2
ROOMS_FILE = Path(__file__).resolve().parents[2] / "dataset" / "rooms.json"

ROOM_KINDS = ("living_room", "bedroom", "kitchen", "bathroom", "hallway", "office", "classroom", "other")
SURFACES = ("floor", "chair", "table", "shelf", "cabinet", "tv_stand", "fridge", "appliance", "window_sill", "wall",
            "ceiling", "other")
MATERIALS = ("wood", "metal", "glass", "fabric", "stone", "plastic", "other")
WALLS = ("brick", "concrete", "plasterboard", "wood", "other")

MAX_SIZE = 50.0
MAX_HEIGHT = 10.0
MARGIN = 0.01  # Rounding tolerance of hand measurements.
MAX_ITEMS = 40         # Openings, furniture or corners of one room.
MAX_TEXT = 200

ROOM_FIELDS = ("kind", "size", "ceiling", "walls", "openings", "furniture", "fall_area")
OPTIONAL_ROOM_FIELDS = ("outline", "note")

Point = tuple[float, float]


@dataclass(frozen=True)
class Board:
    """Where one board is: x and y on the floor plan, and the height of its antenna."""

    x: float | None = None
    y: float | None = None
    height: float | None = None
    on: str | None = None           # What it rests on (SURFACES).
    note: str = ""

    @property
    def measured(self) -> bool:
        return None not in (self.x, self.y, self.height)


@dataclass(frozen=True)
class Area:
    """A rectangle of the floor plan."""

    x: tuple[float, float]
    y: tuple[float, float]

    def contains(self, point: Point) -> bool:
        return (self.x[0] - MARGIN <= point[0] <= self.x[1] + MARGIN
                and self.y[0] - MARGIN <= point[1] <= self.y[1] + MARGIN)

    @property
    def center(self) -> Point:
        return sum(self.x) / 2, sum(self.y) / 2


@dataclass(frozen=True)
class Furniture:
    kind: str
    area: Area
    height: float
    material: str


@dataclass(frozen=True)
class Opening:
    kind: str                       # "door" or "window".
    start: Point
    end: Point


@dataclass(frozen=True)
class Setup:
    """One placement of the two boards."""

    name: str
    receiver: Board
    emitter: Board
    note: str = ""
    # (esp32_position, router_position) texts of the captures recorded before the ``setup`` field.
    texts: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Room:
    name: str
    kind: str | None
    size: tuple[float, float]       # (along the wall of the main door, away from that wall).
    ceiling: float | None
    walls: str | None
    outline: tuple[Point, ...]
    openings: tuple[Opening, ...] | None
    furniture: tuple[Furniture, ...] | None
    fall_area: Area | None
    setups: dict[str, Setup] = field(default_factory=dict)
    note: str = ""


class RoomError(ValueError):
    """The room file has mistakes; the message lists all of them."""


# --------------------------------------------------------------------------------------
# Reading and checking
# --------------------------------------------------------------------------------------

class _Reader:
    """Reads JSON values and collects every mistake instead of stopping at the first."""

    def __init__(self) -> None:
        self.errors: list[str] = []

    def fail(self, where: str, text: str) -> None:
        self.errors.append(f"{where}: {text}")

    def object(self, data, where: str, required: tuple[str, ...], optional: tuple[str, ...] = ()) -> dict:
        if not isinstance(data, dict):
            self.fail(where, "must be an object")
            return {}
        for key in data:
            if key not in required + optional:
                self.fail(where, f"unknown field '{key}'")
        for key in required:
            if key not in data:
                self.fail(where, f"missing field '{key}' (use null when it is not measured yet)")
        return data

    def items(self, data, where: str) -> list | None:
        if data is None:
            return None
        if not isinstance(data, list):
            self.fail(where, "must be a list")
            return None
        if len(data) > MAX_ITEMS:
            self.fail(where, f"must have at most {MAX_ITEMS} items")
            return None
        return data

    def number(self, value, where: str, low: float, high: float) -> float | None:
        if value is None:
            return None
        # NaN and infinity fail the comparison too.
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not low - MARGIN <= value <= high + MARGIN):
            self.fail(where, f"must be a number between {low:g} and {high:g}, got {value!r}")
            return None
        return float(value)

    def numbers(self, value, where: str, limits: tuple[float, float]) -> Point | None:
        """A pair of numbers, the first up to limits[0] and the second up to limits[1]."""
        if value is None:
            return None
        if not isinstance(value, list) or len(value) != 2:
            self.fail(where, "must be a list of two numbers")
            return None
        first, second = (self.number(item, where, 0, limit) for item, limit in zip(value, limits))
        if None in (first, second):
            if None in value:
                self.fail(where, "must not contain null")
            return None
        return first, second

    def span(self, value, where: str, limit: float) -> Point | None:
        pair = self.numbers(value, where, (limit, limit))
        if pair is not None and pair[0] >= pair[1]:
            self.fail(where, "must go from the smaller value to the larger one")
            return None
        return pair

    def choice(self, value, where: str, options: tuple[str, ...]) -> str | None:
        if value is None or value in options:
            return value
        self.fail(where, f"must be one of {', '.join(options)}, got {value!r}")
        return None

    def text(self, value, where: str) -> str:
        if not isinstance(value, str) or len(value) > MAX_TEXT or not value.replace(" ", "").isprintable():
            self.fail(where, f"must be a text of at most {MAX_TEXT} characters, in one line")
            return ""
        return value.strip()


def _read_area(reader: _Reader, data: dict, where: str, size: Point) -> Area | None:
    x = reader.span(data.get("x"), f"{where}.x", size[0])
    y = reader.span(data.get("y"), f"{where}.y", size[1])
    if x is None or y is None:
        for axis in ("x", "y"):
            if axis in data and data[axis] is None:
                reader.fail(f"{where}.{axis}", "must not be null")
        return None
    return Area(x, y)


def _read_board(reader: _Reader, data, where: str, size: Point, outline: tuple[Point, ...],
                ceiling: float | None) -> Board:
    data = reader.object(data, where, ("x", "y", "height", "on"), ("note",))
    board = Board(
        x=reader.number(data.get("x"), f"{where}.x", 0, size[0]),
        y=reader.number(data.get("y"), f"{where}.y", 0, size[1]),
        height=reader.number(data.get("height"), f"{where}.height", 0, ceiling or MAX_HEIGHT),
        on=reader.choice(data.get("on"), f"{where}.on", SURFACES),
        note=reader.text(data.get("note", ""), f"{where}.note"),
    )
    if board.x is not None and board.y is not None and not _inside((board.x, board.y), outline):
        reader.fail(where, "is outside the room outline")
    return board


def _read_setup(reader: _Reader, name: str, data, where: str, size: Point, outline: tuple[Point, ...],
                ceiling: float | None) -> Setup:
    data = reader.object(data, where, ("receiver", "emitter"), ("note", "recorded_as"))
    texts = []
    for index, item in enumerate(reader.items(data.get("recorded_as", []), f"{where}.recorded_as") or []):
        place = f"{where}.recorded_as[{index}]"
        item = reader.object(item, place, ("esp32_position", "router_position"))
        texts.append((reader.text(item.get("esp32_position"), place), reader.text(item.get("router_position"), place)))
    return Setup(
        name=name,
        receiver=_read_board(reader, data.get("receiver"), f"{where}.receiver", size, outline, ceiling),
        emitter=_read_board(reader, data.get("emitter"), f"{where}.emitter", size, outline, ceiling),
        note=reader.text(data.get("note", ""), f"{where}.note"),
        texts=tuple(texts),
    )


def _read_room(reader: _Reader, name: str, data) -> Room | None:
    where = name
    data = reader.object(data, where, (*ROOM_FIELDS, "setups"), OPTIONAL_ROOM_FIELDS)
    size = reader.numbers(data.get("size"), f"{where}.size", (MAX_SIZE, MAX_SIZE))
    if size is None or min(size) <= 0:
        reader.fail(f"{where}.size", "is required: [along the wall of the main door, away from that wall]")
        return None
    ceiling = reader.number(data.get("ceiling"), f"{where}.ceiling", 1.5, MAX_HEIGHT)

    # Outline: a rectangle unless the corners are given.
    outline: tuple[Point, ...] = ((0.0, 0.0), (size[0], 0.0), size, (0.0, size[1]))
    corners = reader.items(data.get("outline"), f"{where}.outline")
    if corners is not None:
        points = [reader.numbers(item, f"{where}.outline[{index}]", size) for index, item in enumerate(corners)]
        if len(points) < 3 or None in points:
            reader.fail(f"{where}.outline", "needs at least three corners [x, y]")
        else:
            outline = tuple(points)
            for axis, label in enumerate("xy"):
                values = [point[axis] for point in outline]
                if min(values) > MARGIN or abs(max(values) - size[axis]) > MARGIN:
                    reader.fail(f"{where}.outline", f"must go from 0 to {size[axis]:g} in {label}, as in 'size'")

    openings = reader.items(data.get("openings"), f"{where}.openings")
    if openings is not None:
        found = []
        for index, item in enumerate(openings):
            place = f"{where}.openings[{index}]"
            item = reader.object(item, place, ("kind", "from", "to"))
            kind = reader.choice(item.get("kind"), f"{place}.kind", ("door", "window"))
            start = reader.numbers(item.get("from"), f"{place}.from", size)
            end = reader.numbers(item.get("to"), f"{place}.to", size)
            if None in (kind, start, end):
                reader.fail(place, "needs kind, from [x, y] and to [x, y]")
            else:
                found.append(Opening(kind, start, end))
        openings = tuple(found)

    furniture = reader.items(data.get("furniture"), f"{where}.furniture")
    if furniture is not None:
        found = []
        for index, item in enumerate(furniture):
            place = f"{where}.furniture[{index}]"
            item = reader.object(item, place, ("kind", "x", "y", "height", "material"))
            area = _read_area(reader, item, place, size)
            kind = reader.text(item.get("kind"), f"{place}.kind")
            height = reader.number(item.get("height"), f"{place}.height", 0, ceiling or MAX_HEIGHT)
            material = reader.choice(item.get("material"), f"{place}.material", MATERIALS)
            if None in (height, material):
                reader.fail(place, "needs height and material")
            elif area is not None:
                found.append(Furniture(kind, area, height, material))
        furniture = tuple(found)

    fall_area = None
    if data.get("fall_area") is not None:
        place = f"{where}.fall_area"
        fall_area = _read_area(reader, reader.object(data["fall_area"], place, ("x", "y")), place, size)

    setups = {}
    described = data.get("setups")
    if not isinstance(described, dict) or not described:
        reader.fail(f"{where}.setups", "needs at least one setup")
    else:
        setups = {key: _read_setup(reader, key, value, f"{where}.setups.{key}", size, outline, ceiling)
                  for key, value in described.items()}
        texts = [text for setup in setups.values() for text in setup.texts]
        for text in sorted({text for text in texts if texts.count(text) > 1}):
            reader.fail(f"{where}.setups", f"two setups are recorded as {text}")

    return Room(
        name=name,
        kind=reader.choice(data.get("kind"), f"{where}.kind", ROOM_KINDS),
        size=size,
        ceiling=ceiling,
        walls=reader.choice(data.get("walls"), f"{where}.walls", WALLS),
        outline=outline,
        openings=openings,
        furniture=furniture,
        fall_area=fall_area,
        setups=setups,
        note=reader.text(data.get("note", ""), f"{where}.note"),
    )


def parse_rooms(data) -> dict[str, Room]:
    """Check a room file's content. Raises RoomError with every mistake found."""
    reader = _Reader()
    data = reader.object(data, "file", ("schema", "rooms"))
    if data.get("schema") != SCHEMA:
        reader.fail("file", f"schema must be {SCHEMA}")
    described = reader.object(data.get("rooms"), "rooms", (), tuple(data.get("rooms") or ()))
    rooms = {name: _read_room(reader, name, item) for name, item in described.items()}
    if reader.errors:
        raise RoomError("\n".join(reader.errors))
    return rooms


def parse_description(data) -> tuple[Room, Setup]:
    """Check the room that a caregiver describes in the app: a room with a single setup.

    It has the fields of a room, with ``receiver`` and ``emitter`` in the place of ``setups``.
    Unlike a recording room, its boards must be complete. Raises RoomError.
    """
    reader = _Reader()
    data = reader.object(data, "room", ("schema", "receiver", "emitter", *ROOM_FIELDS), OPTIONAL_ROOM_FIELDS)
    if data.get("schema") != SCHEMA:
        reader.fail("room", f"schema must be {SCHEMA}")
    boards = {role: data.get(role) for role in ("receiver", "emitter")}
    fields = {key: data.get(key) for key in (*ROOM_FIELDS, *OPTIONAL_ROOM_FIELDS) if key in data}
    for key in ROOM_FIELDS:
        fields.setdefault(key)  # Already reported as missing.
    room = _read_room(reader, "room", {**fields, "setups": {"main": boards}})
    if room is not None:
        missing = [name for name in missing_measurements(room) if name.startswith("main.")]
        if missing and not reader.errors:
            reader.fail("room", f"not measured: {', '.join(name.removeprefix('main.') for name in missing)}")
    if reader.errors:
        raise RoomError("\n".join(reader.errors))
    return room, room.setups["main"]


def load_rooms(path: Path = ROOMS_FILE) -> dict[str, Room]:
    """Read and check ``dataset/rooms.json``."""
    return parse_rooms(json.loads(path.read_text(encoding="utf-8-sig")))


def missing_measurements(room: Room) -> list[str]:
    """What is still null in a room, as field names."""
    missing = [name for name in ("kind", "ceiling", "walls", "openings", "furniture", "fall_area")
               if getattr(room, name) is None]
    for setup in room.setups.values():
        for role in ("receiver", "emitter"):
            board = getattr(setup, role)
            missing += [f"{setup.name}.{role}.{name}" for name in ("x", "y", "height", "on")
                        if getattr(board, name) is None]
    return missing


# --------------------------------------------------------------------------------------
# Which setup a capture was recorded in
# --------------------------------------------------------------------------------------

def find_setup(rooms: dict[str, Room], session: dict) -> tuple[Room, Setup]:
    """The room and setup of a capture's session. Raises LookupError saying what is wrong.

    The ``setup`` field decides. Captures from before it existed are found by the texts of
    ``esp32_position`` and ``router_position``.
    """
    name = session.get("room")
    room = rooms.get(name)
    if room is None:
        raise LookupError(f"room '{name}' is not described")
    key = session.get("setup")
    if key:
        if key not in room.setups:
            raise LookupError(f"room '{name}' has no setup '{key}' (it has: {', '.join(room.setups)})")
        return room, room.setups[key]
    text = tuple((session.get(item) or "").strip() for item in ("esp32_position", "router_position"))
    for setup in room.setups.values():
        if text in setup.texts:
            return room, setup
    raise LookupError(f"no setup of room '{name}' is recorded as esp32_position '{text[0]}', "
                      f"router_position '{text[1]}'")


# --------------------------------------------------------------------------------------
# Geometry
# --------------------------------------------------------------------------------------

def _inside(point: Point, outline: tuple[Point, ...]) -> bool:
    """Whether a point is inside a polygon or on its edge."""
    inside = False
    for start, end in zip(outline, outline[1:] + outline[:1]):
        if _distance_to_segment(point, start, end)[0] <= MARGIN:
            return True
        if (start[1] > point[1]) != (end[1] > point[1]):
            crossing = start[0] + (point[1] - start[1]) / (end[1] - start[1]) * (end[0] - start[0])
            inside ^= point[0] < crossing
    return inside


def _distance_to_segment(point: Point, start: Point, end: Point) -> tuple[float, float]:
    """Distance from a point to a segment, and the position (0 to 1) of the closest point on it."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = dx * dx + dy * dy
    t = 0.0 if length == 0 else ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / length
    t = min(1.0, max(0.0, t))
    return math.hypot(point[0] - start[0] - t * dx, point[1] - start[1] - t * dy), t


def crossing(area: Area, start: Point, end: Point) -> tuple[float, float] | None:
    """The part (0 to 1) of a segment that lies over an area, or None."""
    low, high = 0.0, 1.0
    for axis, (minimum, maximum) in enumerate((area.x, area.y)):
        delta = end[axis] - start[axis]
        if abs(delta) < 1e-9:
            if not minimum <= start[axis] <= maximum:
                return None
            continue
        first, second = sorted(((minimum - start[axis]) / delta, (maximum - start[axis]) / delta))
        low, high = max(low, first), min(high, second)
    return (low, high) if low < high else None


def _polygon_area(outline: tuple[Point, ...]) -> float:
    pairs = zip(outline, outline[1:] + outline[:1])
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs)) / 2


def blocking_furniture(room: Room, setup: Setup) -> list[Furniture]:
    """Furniture taller than the direct line between the boards where the line passes over it.

    The furniture a board stands on is skipped: its antenna is at the top of it, or above.
    """
    receiver, emitter = setup.receiver, setup.emitter
    start, end = (receiver.x, receiver.y), (emitter.x, emitter.y)
    blocking = []
    for item in room.furniture or ():
        if item.area.contains(start) or item.area.contains(end):
            continue
        part = crossing(item.area, start, end)
        if part is None:
            continue
        line = min(receiver.height + t * (emitter.height - receiver.height) for t in part)
        if item.height > line:
            blocking.append(item)
    return blocking


def setup_profile(room: Room, setup: Setup) -> dict | None:
    """The numbers that describe a setup, or None while the boards are not measured.

    Emitter and receiver are interchangeable in the radio link, so the heights are given as the
    lower and the higher one, not as receiver and emitter.
    """
    receiver, emitter = setup.receiver, setup.emitter
    if not (receiver.measured and emitter.measured):
        return None
    start, end = (receiver.x, receiver.y), (emitter.x, emitter.y)
    flat = math.dist(start, end)
    area = _polygon_area(room.outline)
    blocking = blocking_furniture(room, setup) if room.furniture is not None else None
    profile = {
        "room_area_m2": area,
        "room_shape": min(room.size) / max(room.size),              # 1 is a square.
        "ceiling_m": room.ceiling,
        "link_m": math.hypot(flat, emitter.height - receiver.height),
        "link_fraction": flat / math.hypot(*room.size),             # 1 is corner to corner.
        "low_height_m": min(receiver.height, emitter.height),
        "high_height_m": max(receiver.height, emitter.height),
        "line_blocked": None if blocking is None else bool(blocking),
        "metal_on_line": None if blocking is None else any(item.material == "metal" for item in blocking),
        "fall_line_distance_m": None,
        "fall_line_height_m": None,
    }
    if room.fall_area is not None:
        # How far the fall area is from the direct line, and how high the line is there.
        distance, t = _distance_to_segment(room.fall_area.center, start, end)
        profile["fall_line_distance_m"] = 0.0 if crossing(room.fall_area, start, end) else distance
        profile["fall_line_height_m"] = receiver.height + t * (emitter.height - receiver.height)
    return profile
