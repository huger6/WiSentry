"""Room descriptions: the format, the setup of a capture and the link geometry (docs/rooms.md)."""
import copy
import json
import math
from pathlib import Path
import re

import pytest

from ml_pipeline import rooms as rooms_command
from ml_pipeline.data_collection.serial_collector import SESSION_FIELDS, room_warning
from ml_pipeline.shared import rooms as room_format
from ml_pipeline.shared.rooms import (ROOMS_FILE, RoomError, blocking_furniture, find_setup, load_rooms,
                                      missing_measurements, parse_description, parse_rooms, setup_profile)

ROOT = Path(__file__).resolve().parents[1]

FILE = {"schema": 2, "rooms": {"lab": {
    "kind": "living_room", "size": [5, 4], "ceiling": 2.6, "walls": "brick",
    "openings": [{"kind": "door", "from": [0.5, 0], "to": [1.3, 0]}],
    "furniture": [{"kind": "table", "x": [2, 3], "y": [1.5, 2.5], "height": 0.75, "material": "wood"}],
    "fall_area": {"x": [1, 4], "y": [3, 4]},
    "setups": {
        "high": {"receiver": {"x": 0, "y": 2, "height": 1.0, "on": "shelf"},
                 "emitter": {"x": 4, "y": 2, "height": 1.0, "on": "shelf"},
                 "recorded_as": [{"esp32_position": "estante", "router_position": "janela"}]},
        "low": {"receiver": {"x": 0, "y": 2, "height": 0.4, "on": "chair"},
                "emitter": {"x": 4, "y": 2, "height": 1.0, "on": "shelf"}},
    }}}}


def changed(*path, value):
    """The example file with one value replaced (a path inside the room)."""
    data = copy.deepcopy(FILE)
    target = data["rooms"]["lab"]
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return data


def lab(data=FILE):
    return parse_rooms(data)["lab"]


# ------------------------------------------------------------------------------------------
# Format
# ------------------------------------------------------------------------------------------

def test_the_repository_file_is_valid():
    rooms = load_rooms()
    assert {"room_hugo", "academy_3", "kitchen_mateus", "room_rodrigo"} <= set(rooms)


def test_null_means_not_measured():
    data = changed("setups", "low", "emitter", value={"x": None, "y": 2, "height": None, "on": None})
    data["rooms"]["lab"]["ceiling"] = data["rooms"]["lab"]["furniture"] = None
    room = lab(data)
    assert missing_measurements(room) == ["ceiling", "furniture", "low.emitter.x", "low.emitter.height", "low.emitter.on"]
    assert setup_profile(room, room.setups["low"]) is None
    assert missing_measurements(lab()) == []
    assert missing_measurements(lab(changed("furniture", value=[]))) == []  # Described: there is none.


@pytest.mark.parametrize("path, value, message", [
    (("size",), None, "lab.size"),
    (("size",), [5], "two numbers"),
    (("kind",), "sala", "lab.kind"),
    (("ceilling",), 2.5, "unknown field 'ceilling'"),
    (("ceiling",), True, "lab.ceiling"),
    (("ceiling",), 25, "lab.ceiling"),
    (("setups",), {}, "at least one setup"),
    (("setups", "low", "receiver", "x"), 6, "setups.low.receiver.x"),
    (("setups", "low", "receiver", "height"), 3, "between 0 and 2.6"),
    (("setups", "low", "receiver", "on"), "bed", "setups.low.receiver.on"),
    (("setups", "low", "receiver"), {"x": 1, "y": 1, "height": 1}, "missing field 'on'"),
    (("setups", "low", "recorded_as"), [{"esp32_position": "estante", "router_position": "janela"}], "two setups"),
    (("furniture", 0, "x"), [3, 2], "smaller value"),
    (("furniture", 0, "material"), "gold", "furniture[0].material"),
    (("furniture", 0, "x"), None, "furniture[0].x"),
    (("furniture", 0, "bottom"), 0.75, "below its height"),
    (("furniture", 0, "round"), "yes", "true or false"),
    (("fall_area",), {"corners": [[1, 1], [2, 1], [2, 2]], "round": True}, "not both"),
    (("furniture", 0, "corners"), [[1, 1], [2, 1], [2, 2]], "not both"),
    (("fall_area",), {"x": [1, 4], "y": None}, "lab.fall_area.y"),
    (("fall_area",), {"corners": [[1, 1], [2, 2]]}, "three corners"),
    (("fall_area",), {"corners": [[1, 1], [2, 2], [3, 3]]}, "around an area"),
    (("fall_area",), {"corners": [[1, 1], [2, 1], [2, 9]]}, "fall_area.corners[2]"),
    (("openings", 0, "kind"), "gate", "openings[0].kind"),
    (("outline",), [[0, 0], [5, 0]], "three corners"),
    (("outline",), [[0, 0], [4, 0], [4, 4], [0, 4]], "from 0 to 5 in x"),
])
def test_mistakes_are_reported(path, value, message):
    with pytest.raises(RoomError) as error:
        parse_rooms(changed(*path, value=value))
    assert message in str(error.value)


def test_all_mistakes_are_reported_together():
    data = changed("kind", value="sala")
    data["rooms"]["lab"]["walls"] = "paper"
    with pytest.raises(RoomError) as error:
        parse_rooms(data)
    assert len(str(error.value).splitlines()) == 2


@pytest.mark.parametrize("data", [None, [], {}, {"schema": 1, "rooms": {}}, {"schema": 2, "rooms": []},
                                  {"schema": 2, "rooms": {"lab": None}}])
def test_files_with_another_shape_are_refused(data):
    with pytest.raises(RoomError):
        parse_rooms(data)


def test_boards_must_be_inside_an_outline_that_is_not_a_rectangle():
    corners = [[0, 0], [5, 0], [5, 2], [3, 2], [3, 4], [0, 4]]
    assert setup_profile(*_room_and_setup(changed("outline", value=corners)))["room_area_m2"] == pytest.approx(16)
    data = changed("outline", value=corners)
    data["rooms"]["lab"]["setups"]["low"]["emitter"] |= {"x": 4, "y": 3}
    with pytest.raises(RoomError, match="outside the room"):
        parse_rooms(data)


def _room_and_setup(data=FILE, name="high"):
    room = lab(data)
    return room, room.setups[name]


# ------------------------------------------------------------------------------------------
# The setup of a capture
# ------------------------------------------------------------------------------------------

def test_setup_of_a_capture():
    rooms = parse_rooms(FILE)
    texts = {"room": "lab", "esp32_position": " estante ", "router_position": "janela"}
    assert find_setup(rooms, texts)[1].name == "high"
    assert find_setup(rooms, texts | {"setup": "low"})[1].name == "low"
    for session, message in (({}, "not described"), ({"room": "attic"}, "'attic' is not described"),
                             ({"room": "lab", "setup": "new"}, "no setup 'new'"),
                             ({"room": "lab"}, "no setup of room 'lab'"),
                             ({"room": "lab", "esp32_position": None, "router_position": "x"}, "no setup")):
        with pytest.raises(LookupError, match=message):
            find_setup(rooms, session)


def test_collector_records_the_setup_and_warns_without_stopping(tmp_path):
    assert "setup" in SESSION_FIELDS
    path = tmp_path / "rooms.json"
    assert "cannot be read" in room_warning({"room": "lab"}, path)
    path.write_text("{", encoding="utf-8")
    assert "cannot be read" in room_warning({"room": "lab"}, path)
    path.write_text(json.dumps(FILE), encoding="utf-8")
    assert room_warning({"room": "lab", "setup": "low"}, path) is None
    assert "no setup 'new'" in room_warning({"room": "lab", "setup": "new"}, path)


# ------------------------------------------------------------------------------------------
# Geometry
# ------------------------------------------------------------------------------------------

def test_profile_values():
    profile = setup_profile(*_room_and_setup(name="low"))
    assert profile["room_area_m2"] == pytest.approx(20)
    assert profile["room_shape"] == pytest.approx(0.8)
    assert profile["link_m"] == pytest.approx(math.hypot(4, 0.6))
    assert profile["link_fraction"] == pytest.approx(4 / math.hypot(5, 4))
    assert (profile["low_height_m"], profile["high_height_m"]) == (0.4, 1.0)
    # The fall area is centered on (2.5, 3.5), 1.5 m beside the line, at 5/8 of the way.
    assert profile["fall_line_distance_m"] == pytest.approx(1.5)
    assert profile["fall_line_height_m"] == pytest.approx(0.4 + 0.6 * 2.5 / 4)


def test_profile_is_the_same_when_the_boards_are_swapped():
    data = copy.deepcopy(FILE)
    setup = data["rooms"]["lab"]["setups"]["low"]
    setup["receiver"], setup["emitter"] = setup["emitter"], setup["receiver"]
    swapped, original = (setup_profile(*_room_and_setup(item, "low")) for item in (data, FILE))
    assert swapped == pytest.approx(original)


def test_falls_on_the_line():
    profile = setup_profile(*_room_and_setup(changed("fall_area", value={"x": [1, 4], "y": [1.8, 4]})))
    assert profile["fall_line_distance_m"] == 0


def test_furniture_blocks_the_line_only_when_it_is_taller():
    room = lab()
    assert blocking_furniture(room, room.setups["high"]) == []          # Line at 1.0 m, table at 0.75 m.
    assert [item.kind for item in blocking_furniture(room, room.setups["low"])] == ["table"]
    assert setup_profile(room, room.setups["low"])["line_blocked"] is True
    assert setup_profile(room, room.setups["low"])["metal_on_line"] is False
    metal = lab(changed("furniture", 0, "material", value="metal"))
    assert setup_profile(metal, metal.setups["low"])["metal_on_line"] is True
    beside = lab(changed("furniture", 0, "y", value=[2.5, 3.5]))
    assert blocking_furniture(beside, beside.setups["low"]) == []
    unknown = lab(changed("furniture", value=None))
    assert setup_profile(unknown, unknown.setups["low"])["line_blocked"] is None


def test_furniture_without_height_leaves_the_line_unknown():
    room = lab(changed("furniture", 0, "height", value=None))
    assert missing_measurements(room) == ["furniture.height (1 of 1)"]
    profile = setup_profile(room, room.setups["low"])
    assert profile["line_blocked"] is None and profile["metal_on_line"] is False       # Wood, whatever its height.
    data = changed("furniture", 0, "height", value=None)
    data["rooms"]["lab"]["furniture"][0]["material"] = None
    assert setup_profile(*_room_and_setup(data, "low"))["metal_on_line"] is None
    # A piece that is known to block decides, and a piece beside the line does not matter.
    data["rooms"]["lab"]["furniture"].append({"kind": "safe", "x": [3, 3.5], "y": [1.5, 2.5], "height": 2, "material": "metal"})
    profile = setup_profile(*_room_and_setup(data, "low"))
    assert profile["line_blocked"] is True and profile["metal_on_line"] is True
    beside = changed("furniture", 0, value={"kind": "table", "x": [2, 3], "y": [2.5, 3.5], "height": None, "material": None})
    assert setup_profile(*_room_and_setup(beside, "low"))["line_blocked"] is False


def test_hanging_furniture_blocks_only_when_the_line_goes_through_it():
    def lamp(bottom, height=2.6):
        data = changed("furniture", 0, value={"kind": "lamp", "x": [2, 3], "y": [1.5, 2.5], "height": height,
                                              "bottom": bottom, "material": "metal"})
        room = lab(data)
        profile = setup_profile(room, room.setups["high"])          # The line is 1.0 m high everywhere.
        return profile["line_blocked"], profile["metal_on_line"], room.furniture[0].hangs

    assert lamp(1.5) == (False, False, True)                        # Above the line.
    assert lamp(0.8) == (True, True, True)
    assert lamp(None) == (None, None, True)                         # It could reach down to the line.
    assert lamp(1.5, height=None) == (False, False, True)           # Above the line, wherever it ends.
    assert lamp(0) == (True, True, False)                           # Stands on the floor.
    room = lab(changed("furniture", 0, "bottom", value=None))
    assert missing_measurements(room) == ["furniture.bottom (1 of 1)"]
    assert "Hangs from the ceiling" in [name for name, _ in rooms_command.legend_entries(room, room.setups["high"])]


def test_a_round_table_is_a_circle():
    room = lab(changed("furniture", 0, "round", value=True))       # x 2-3, y 1.5-2.5: centered on (2.5, 2).
    area = room.furniture[0].area
    assert area.contains((2.5, 2)) and area.contains((2.95, 2)) and not area.contains((2.95, 2.45))
    assert len(area.outline) == room_format.ROUND_SIDES and area.center == (2.5, 2)
    low, high = room_format.crossing(area, (0, 2), (5, 2))          # Through the middle: the whole diameter.
    assert (low * 5, high * 5) == pytest.approx((2, 3))
    low, high = room_format.crossing(area, (0, 2.4), (5, 2.4))      # Near the edge: much less than the square.
    assert 0.5 < (high - low) * 5 < 0.65
    assert room_format.crossing(area, (2.05, 1.5), (2.05, 1.6)) is None   # In a corner of the square, not of the circle.


def test_turned_furniture_blocks_only_where_it_really_is():
    # A thin diagonal piece: its rectangle covers the line at y = 2 from x = 1 to 3, the piece only near x = 2.
    corners = [[1, 1], [1.2, 1], [3, 3], [2.8, 3]]
    room = lab(changed("furniture", 0, value={"kind": "screen", "corners": corners, "height": 1.8, "material": "wood"}))
    area = room.furniture[0].area
    assert (area.x, area.y) == ((1, 3), (1, 3)) and area.center == pytest.approx((2, 2))
    low, high = room_format.crossing(area, (0, 2), (4, 2))
    assert (low * 4, high * 4) == pytest.approx((1.9, 2.1))
    assert area.contains((2, 2)) and not area.contains((1.2, 2.8))
    assert [item.kind for item in blocking_furniture(room, room.setups["low"])] == ["screen"]
    assert room_format.crossing(area, (0, 0.5), (4, 0.5)) is None
    assert room_format.crossing(area, (2, 2), (4, 2)) == pytest.approx((0, 0.05))      # Starts inside it.


def test_the_furniture_a_board_stands_on_does_not_block():
    room = lab(changed("furniture", 0, "x", value=[0, 1]))
    assert blocking_furniture(room, room.setups["low"]) == []


# ------------------------------------------------------------------------------------------
# Command
# ------------------------------------------------------------------------------------------

def test_check_lists_captures_and_what_is_missing(tmp_path, capsys):
    for index, session in enumerate(({"room": "lab", "setup": "low"}, {"room": "attic"}, None)):
        folder = tmp_path / "walking" / "logs" / f"test{index}"
        folder.mkdir(parents=True)
        (folder / f"test{index}.meta.json").write_text(json.dumps({"session": session}), encoding="utf-8")
    rooms = parse_rooms(changed("ceiling", value=None))
    rooms_command.check(rooms, rooms, tmp_path)
    output = capsys.readouterr().out
    assert "setup low: 1 captures" in output and "setup high: 0 captures" in output
    assert "still to measure: ceiling" in output
    assert "1: room 'attic' is not described" in output and "1: room 'None' is not described" in output


def test_the_legend_names_only_what_is_drawn():
    pytest.importorskip("matplotlib")

    def names(data, setup):
        room = lab(data)
        return [name for name, _ in rooms_command.legend_entries(room, room.setups[setup])]

    assert names(FILE, "low") == ["Wall", "Receiver (ESP32), with its height", "Emitter (router), with its height",
                                  "Direct line between the boards", "Area of the falls", "Furniture, with its height",
                                  "Furniture that blocks the line (side view)", "Door"]
    assert "Furniture that blocks the line (side view)" not in names(FILE, "high")
    assert "Metal furniture (from above)" in names(changed("furniture", 0, "material", value="metal"), "high")
    nothing = changed("setups", "low", "emitter", value={"x": None, "y": None, "height": None, "on": None})
    for field in ("openings", "furniture", "fall_area"):
        nothing["rooms"]["lab"][field] = None
    assert names(nothing, "low") == ["Wall", "Receiver (ESP32), with its height"]


def test_every_setup_can_be_drawn_even_without_measurements(tmp_path):
    pytest.importorskip("matplotlib")
    described = rooms_command.draw(parse_rooms(FILE), tmp_path)
    empty = rooms_command.draw(load_rooms(ROOMS_FILE), tmp_path)
    assert len(described) == 2 and len(empty) == sum(len(room.setups) for room in load_rooms().values())
    assert all(path.stat().st_size > 1000 for path in described + empty)


@pytest.mark.parametrize("size", ([5, 4], [4, 9], [12, 4]))
def test_pictures_have_the_same_white_space_on_both_sides(tmp_path, size):
    pytest.importorskip("matplotlib")
    from matplotlib.image import imread

    for path in rooms_command.draw(parse_rooms(changed("size", value=size)), tmp_path):
        columns = (imread(path)[..., :3] < 0.98).any(axis=(0, 2)).nonzero()[0]      # Columns with something drawn.
        left, right = columns[0], imread(path).shape[1] - 1 - columns[-1]
        assert left > 20 and abs(left - right) <= 12


# ------------------------------------------------------------------------------------------
# The app
# ------------------------------------------------------------------------------------------

def test_the_description_made_in_the_app_has_the_same_numbers_as_a_recording_room():
    # mobile/test/room_description_test.dart writes exactly this file.
    data = json.loads((ROOT / "docs/room_description_example.json").read_text("utf-8"))
    boards = {role: data[role] for role in ("receiver", "emitter")}
    fields = {key: value for key, value in data.items() if key not in (*boards, "schema")}
    recorded = parse_rooms({"schema": 2, "rooms": {"example": {**fields, "setups": {"main": boards}}}})["example"]
    described = parse_description(data)
    assert setup_profile(*described) == setup_profile(recorded, recorded.setups["main"])
    assert setup_profile(*described)["line_blocked"] is False


@pytest.mark.parametrize("change", ({"height": None}, {"material": None}, {"corners": [[1, 1], [2, 1], [2, 2]]},
                                    {"bottom": 1.5}, {"round": True}))
def test_the_app_must_still_send_complete_rectangles_on_the_floor(change):
    data = json.loads((ROOT / "docs/room_description_example.json").read_text("utf-8"))
    parse_description(data)
    item = data["furniture"][0] | change
    if "corners" in change:
        del item["x"], item["y"]
    with pytest.raises(RoomError, match="furniture"):
        parse_description(data | {"furniture": [item]})


@pytest.mark.parametrize("enum, values", [("RoomKind", room_format.ROOM_KINDS), ("BoardSurface", room_format.SURFACES),
                                          ("FurnitureMaterial", room_format.MATERIALS),
                                          ("WallMaterial", room_format.WALLS)])
def test_the_app_knows_the_same_options(enum, values):
    source = (ROOT / "mobile/lib/models/room_description.dart").read_text(encoding="utf-8")
    body = re.search(rf"enum {enum} .*?\{{(.*?);", source, re.S).group(1)
    assert tuple(re.findall(r"\('([a-z_]+)',", body)) == values
