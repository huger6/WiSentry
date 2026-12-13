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
ROUND_SIDES = 32       # Sides of the polygon that stands for a round area.

ROOM_FIELDS = ("kind", "size", "ceiling", "walls", "openings", "furniture", "fall_area")
OPTIONAL_ROOM_FIELDS = ("outline", "note")

# Rooms got English names on 2026-12-12. Model packages exported before keep the old names in
# their metadata, because a package cannot be edited (SHA-256 trailer).
RENAMED_ROOMS = {
    "sala_hugo": "room_hugo",
    "sala_rodrigo": "room_rodrigo",
    "cozinha_mateus": "kitchen_mateus",
    "sala_grande_multiusos": "room_grande_multiusos",
}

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
    """A part of the floor plan: a rectangle, the circle or ellipse inside it, or the shape with the given corners.

    With ``corners``, ``x`` and ``y`` are the smallest rectangle around the shape.
    """

    x: tuple[float, float]
    y: tuple[float, float]
    corners: tuple[Point, ...] = ()
    round: bool = False

    @property
    def outline(self) -> tuple[Point, ...]:
        """The corners of the area; a round one is drawn and measured as a polygon of ROUND_SIDES sides."""
        (left, right), (near, far) = self.x, self.y
        if self.round:
            (cx, cy), rx, ry = self.center, (right - left) / 2, (far - near) / 2
            return tuple((cx + rx * math.cos(2 * math.pi * k / ROUND_SIDES), cy + ry * math.sin(2 * math.pi * k / ROUND_SIDES))
                         for k in range(ROUND_SIDES))
        return self.corners or ((left, near), (right, near), (right, far), (left, far))

    def contains(self, point: Point) -> bool:
        return (self.x[0] - MARGIN <= point[0] <= self.x[1] + MARGIN
                and self.y[0] - MARGIN <= point[1] <= self.y[1] + MARGIN
                and (not (self.corners or self.round) or _inside(point, self.outline)))

    @property
    def center(self) -> Point:
        return _polygon_center(self.corners) if self.corners else (sum(self.x) / 2, sum(self.y) / 2)


@dataclass(frozen=True)
class Furniture:
    kind: str
    area: Area
    height: float | None            # Its top. None: not measured yet (recording rooms only).
    material: str | None
    bottom: float | None = 0.0      # Above 0, or None when not measured yet, it hangs (recording rooms only).

    @property
    def hangs(self) -> bool:
        return self.bottom != 0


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
    round_ = data.get("round", False)
    if not isinstance(round_, bool):
        reader.fail(f"{where}.round", "must be true or false")
        return None
    if "corners" in data:
        if round_:
            reader.fail(where, "is either round or has corners, not both")
            return None
        if "x" in data or "y" in data:
            reader.fail(where, "needs either x and y, or corners, not both")
            return None
        corners = [reader.numbers(item, f"{where}.corners[{index}]", size)
                   for index, item in enumerate(reader.items(data["corners"], f"{where}.corners") or ())]
        if len(corners) < 3 or None in corners or _polygon_area(tuple(corners)) <= 0:
            reader.fail(f"{where}.corners", "needs at least three corners [x, y] around an area")
            return None
        xs, ys = zip(*corners)
        return Area((min(xs), max(xs)), (min(ys), max(ys)), tuple(corners))
    x = reader.span(data.get("x"), f"{where}.x", size[0])
    y = reader.span(data.get("y"), f"{where}.y", size[1])
    if x is None or y is None:
        for axis in ("x", "y"):
            if axis in data and data[axis] is None:
                reader.fail(f"{where}.{axis}", "must not be null")
        return None
    return Area(x, y, round=round_)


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


def _read_room(reader: _Reader, name: str, data, recording: bool = True) -> Room | None:
    """A room. Only a recording room may have round or turned areas, and hanging or unmeasured furniture."""
    where = name
    area_fields = ((), ("x", "y", "corners", "round")) if recording else (("x", "y"), ())  # Required, optional.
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
            item = reader.object(item, place, ("kind", *area_fields[0], "height", "material"),
                                 (*area_fields[1], "bottom") if recording else ())
            area = _read_area(reader, item, place, size)
            kind = reader.text(item.get("kind"), f"{place}.kind")
            height = reader.number(item.get("height"), f"{place}.height", 0, ceiling or MAX_HEIGHT)
            material = reader.choice(item.get("material"), f"{place}.material", MATERIALS)
            bottom = reader.number(item.get("bottom", 0), f"{place}.bottom", 0, ceiling or MAX_HEIGHT)
            if None not in (bottom, height) and bottom > 0 and bottom >= height:
                reader.fail(f"{place}.bottom", "must be below its height")
            if not recording and None in (height, material):
                reader.fail(place, "needs height and material")
            elif area is not None:
                found.append(Furniture(kind, area, height, material, bottom))
        furniture = tuple(found)

    fall_area = None
    if data.get("fall_area") is not None:
        place = f"{where}.fall_area"
        fall_area = _read_area(reader, reader.object(data["fall_area"], place, *area_fields), place, size)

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
    Unlike a recording room, its boards and furniture must be complete, and its areas are rectangles.
    Raises RoomError.
    """
    reader = _Reader()
    data = reader.object(data, "room", ("schema", "receiver", "emitter", *ROOM_FIELDS), OPTIONAL_ROOM_FIELDS)
    if data.get("schema") != SCHEMA:
        reader.fail("room", f"schema must be {SCHEMA}")
    boards = {role: data.get(role) for role in ("receiver", "emitter")}
    fields = {key: data.get(key) for key in (*ROOM_FIELDS, *OPTIONAL_ROOM_FIELDS) if key in data}
    for key in ROOM_FIELDS:
        fields.setdefault(key)  # Already reported as missing.
    room = _read_room(reader, "room", {**fields, "setups": {"main": boards}}, recording=False)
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


def current_room_name(name: str) -> str:
    """The name a room has today, also for a name from before 2026-12-12."""
    return RENAMED_ROOMS.get(name, name)


def room_area(room: Room) -> float:
    """Floor area in square metres, also when the room is not a rectangle."""
    return _polygon_area(room.outline)


def missing_measurements(room: Room) -> list[str]:
    """What is still null in a room, as field names."""
    missing = [name for name in ("kind", "ceiling", "walls", "openings", "furniture", "fall_area")
               if getattr(room, name) is None]
    for name in ("height", "bottom", "material"):
        count = sum(getattr(item, name) is None for item in room.furniture or ())
        if count:
            missing.append(f"furniture.{name} ({count} of {len(room.furniture)})")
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
    """The part (0 to 1) of a segment that lies over an area, or None.

    For a shape that is not convex, it goes from where the segment enters it to where it last leaves it.
    """
    if area.corners or area.round:
        outline = area.outline
        inside = [t for t, point in ((0.0, start), (1.0, end)) if _inside(point, outline)]
        inside += [t for first, second in zip(outline, outline[1:] + outline[:1])
                   if (t := _meeting(start, end, first, second)) is not None]
        return (min(inside), max(inside)) if inside and max(inside) - min(inside) > 1e-9 else None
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


def _meeting(start: Point, end: Point, first: Point, second: Point) -> float | None:
    """Where (0 to 1) the segment from start to end meets the segment from first to second, or None."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    ex, ey = second[0] - first[0], second[1] - first[1]
    cross = dx * ey - dy * ex
    if abs(cross) < 1e-12:          # Parallel.
        return None
    t = ((first[0] - start[0]) * ey - (first[1] - start[1]) * ex) / cross
    u = ((first[0] - start[0]) * dy - (first[1] - start[1]) * dx) / cross
    return t if 0 <= t <= 1 and 0 <= u <= 1 else None


def _polygon_area(outline: tuple[Point, ...]) -> float:
    pairs = zip(outline, outline[1:] + outline[:1])
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs)) / 2


def _polygon_center(outline: tuple[Point, ...]) -> Point:
    """The center of mass of a polygon."""
    total = x = y = 0.0
    for a, b in zip(outline, outline[1:] + outline[:1]):
        cross = a[0] * b[1] - b[0] * a[1]
        total += cross
        x += (a[0] + b[0]) * cross
        y += (a[1] + b[1]) * cross
    return x / (3 * total), y / (3 * total)


def furniture_on_line(room: Room, setup: Setup) -> list[tuple[Furniture, float, float]]:
    """Furniture on the direct line between the boards, seen from above, and the line's lowest and highest point there.

    The furniture a board stands on is skipped: its antenna is at the top of it, or above.
    """
    receiver, emitter = setup.receiver, setup.emitter
    start, end = (receiver.x, receiver.y), (emitter.x, emitter.y)
    found = []
    for item in room.furniture or ():
        if item.area.contains(start) or item.area.contains(end):
            continue
        part = crossing(item.area, start, end)
        if part is not None:
            heights = [receiver.height + t * (emitter.height - receiver.height) for t in part]
            found.append((item, min(heights), max(heights)))
    return found


def blocking_furniture(room: Room, setup: Setup) -> list[Furniture]:
    """Furniture known to be in the way of the direct line between the boards."""
    return [item for item, low, high in furniture_on_line(room, setup)
            if None not in (item.height, item.bottom) and item.height > low and item.bottom < high]


def _blocked(room: Room, setup: Setup) -> tuple[bool | None, bool | None]:
    """Whether furniture, and metal furniture, stands in the direct line. None when it cannot be known yet."""
    if room.furniture is None:
        return None, None
    blocking = blocking_furniture(room, setup)
    # Pieces on the line that are not measured yet could be in the way.
    unknown = [item for item, low, high in furniture_on_line(room, setup)
               if None in (item.height, item.bottom) and (item.height is None or item.height > low)
               and (item.bottom is None or item.bottom < high)]
    line = True if blocking else None if unknown else False
    if any(item.material == "metal" for item in blocking):
        return line, True
    maybe_metal = any(item.material is None for item in blocking) or any(
        item.material in (None, "metal") for item in unknown)
    return line, None if maybe_metal else False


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
    line_blocked, metal_on_line = _blocked(room, setup)
    profile = {
        "room_area_m2": area,
        "room_shape": min(room.size) / max(room.size),              # 1 is a square.
        "ceiling_m": room.ceiling,
        "link_m": math.hypot(flat, emitter.height - receiver.height),
        "link_fraction": flat / math.hypot(*room.size),             # 1 is corner to corner.
        "low_height_m": min(receiver.height, emitter.height),
        "high_height_m": max(receiver.height, emitter.height),
        "line_blocked": line_blocked,
        "metal_on_line": metal_on_line,
        "fall_line_distance_m": None,
        "fall_line_height_m": None,
    }
    if room.fall_area is not None:
        # How far the fall area is from the direct line, and how high the line is there.
        distance, t = _distance_to_segment(room.fall_area.center, start, end)
        profile["fall_line_distance_m"] = 0.0 if crossing(room.fall_area, start, end) else distance
        profile["fall_line_height_m"] = receiver.height + t * (emitter.height - receiver.height)
    return profile
