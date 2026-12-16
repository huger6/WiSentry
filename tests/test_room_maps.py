"""Maps of the recording rooms (tools/plot_room_maps.py), from a room and captures made up here."""
import importlib
import json
import sys
from datetime import date
from pathlib import Path

import matplotlib
import numpy as np
import pytest

from ml_pipeline.shared.captures import meta_path
from ml_pipeline.shared.rooms import load_rooms

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

# An L-shaped room: the corner above y = 3 left of x = 2 is not part of it.
FILE = {"schema": 2, "rooms": {"lab": {
    "kind": "living_room", "size": [5, 4], "ceiling": 2.6, "walls": "brick",
    "outline": [[0, 0], [5, 0], [5, 4], [2, 4], [2, 3], [0, 3]],
    "openings": [{"kind": "door", "from": [0.5, 0], "to": [1.3, 0]}],
    "furniture": [{"kind": "table", "x": [2, 3], "y": [0.2, 1.0], "height": 0.75, "material": "wood"}],
    "fall_area": {"x": [2.5, 4.5], "y": [3, 4]},
    "setups": {
        "high": {"receiver": {"x": 0, "y": 2, "height": 1.0, "on": "shelf"},
                 "emitter": {"x": 4, "y": 2, "height": 1.0, "on": "shelf"}},
        "low": {"receiver": {"x": 0, "y": 2, "height": 0.4, "on": "chair"},
                "emitter": {"x": 4, "y": 2, "height": 1.0, "on": "shelf"}},
        "unmeasured": {"receiver": {"x": None, "y": 2, "height": 1.0, "on": "shelf"},
                       "emitter": {"x": 4, "y": 2, "height": 1.0, "on": "shelf"}},
    }}}}

# (label, stem, room, setup, RSSI): two days with falls, the second also with a setup the room does not have and a
# room not described, and a third day without falls.
CAPTURES = (
    ("walking", "test1_20261130_101500_000001", "lab", "high", -48.0),
    ("fall_forward", "test2_20261130_102000_000002", "lab", "high", -50.0),
    ("fall_forward", "test3_20261202_090000_000003", "lab", "low", -55.0),
    ("fall_side_left", "test4_20261202_091000_000004", "lab", "low", -56.0),
    ("walking", "test5_20261202_092000_000005", "lab", "nowhere", -60.0),
    ("walking", "test6_20261202_093000_000006", "attic", "high", -40.0),
    ("walking", "test7_20261203_100000_000007", "lab", "high", -45.0),
)
STRENGTHS = {"test2_20261130_102000_000002": 30.0, "test3_20261202_090000_000003": 8.0,
             "test4_20261202_091000_000004": 12.0}


@pytest.fixture(scope="module")
def maps():
    """The script, imported here so that its matplotlib style ends with this module's tests."""
    with matplotlib.rc_context():
        yield importlib.import_module("plot_room_maps")


@pytest.fixture
def rooms_file(tmp_path):
    path = tmp_path / "rooms.json"
    path.write_text(json.dumps(FILE), encoding="utf-8")
    return path


@pytest.fixture
def rooms(rooms_file):
    return load_rooms(rooms_file)


@pytest.fixture
def labels(tmp_path):
    path = tmp_path / "labels.md"
    path.write_text("# Events\n\nfall_forward\nfall_side_left\n\n# Continuous states\n\nwalking\n", encoding="utf-8")
    return path


@pytest.fixture
def raw(tmp_path):
    for label, stem, room, setup, rssi in CAPTURES:
        path = meta_path(tmp_path / "raw" / label / f"{stem}.csv")
        path.parent.mkdir(parents=True)
        meta = {"session": {"room": room, "setup": setup},
                "channel_rssi_summary": {"end": {"rssi_mean_dbm": rssi, "last_channel": 36}}}
        path.write_text(json.dumps(meta), encoding="utf-8")
    return tmp_path / "raw"


def test_the_map_is_strongest_on_the_link_closes_its_first_zone_and_leaves_out_what_is_not_the_room(maps, rooms):
    room = rooms["lab"]
    link = maps.link_map(room, room.setups["high"])
    assert link.extent == pytest.approx((0, 5, 0, 4))
    assert link.gain.shape == link.first_zone.shape == (len(link.y), len(link.x))

    def at(x, y):
        return int(np.argmin(abs(link.y - y))), int(np.argmin(abs(link.x - x)))

    assert link.first_zone[at(2, 2)] and not link.first_zone[at(2, 3.5)]
    assert link.gain[at(2, 2)] > link.gain[at(3, 3.5)]
    assert link.gain.mask[at(1, 3.5)] and not link.gain.mask[at(3, 3.5)] and not link.first_zone[at(1, 3.5)]
    assert maps.GAIN_RANGE[0] < maps.fall_area_gain(room, link) < link.gain[at(2, 2)]
    assert maps.link_map(room, room.setups["unmeasured"]) is None


def test_captures_find_their_setup_day_and_kind_and_rooms_not_described_are_left_out(maps, rooms, raw, labels):
    captures = maps.load_captures(rooms, raw, STRENGTHS, labels)
    by_stem = {capture.stem: capture for capture in captures}
    assert sorted(by_stem) == [stem for _, stem, room, _, _ in CAPTURES if room == "lab"]
    first = by_stem["test1_20261130_101500_000001"]
    assert (first.room, first.setup, first.day, first.rssi, first.channel, first.strength, first.fall) == \
        ("lab", "high", date(2026, 11, 30), -48.0, 36, None, False)
    fall = by_stem["test2_20261130_102000_000002"]
    assert fall.fall and fall.strength == 30.0
    assert by_stem["test5_20261202_092000_000005"].setup is None
    falls = [capture for capture in captures if capture.fall]
    assert [setup.name for setup in maps.setups_in_use(rooms["lab"], falls)] == ["high", "low"]
    assert maps.fall_setup(rooms["lab"], falls).name == "low"          # 2 falls against 1
    assert maps.days_of(falls) == [date(2026, 11, 30), date(2026, 12, 2)]
    assert maps.link_channel(captures) == 36 and maps.link_channel([]) == maps.DEFAULT_CHANNEL


def test_every_map_is_drawn_with_and_without_the_fall_strengths_and_only_days_with_falls_have_one(
        maps, rooms, rooms_file, raw, labels, tmp_path):
    expected = {"overview.png", "overview.svg", "rssi_by_day.png", "rssi_by_day.svg", "lab.png", "lab.svg",
                "days/lab__2026-11-30.png", "days/lab__2026-12-02.png"}
    with_strengths = tmp_path / "with"
    stale = with_strengths / "days" / "lab__2026-11-01.png"     # A day that no longer has falls
    stale.parent.mkdir(parents=True)
    stale.write_bytes(b"")
    maps.draw(rooms, maps.load_captures(rooms, raw, STRENGTHS, labels), with_strengths)
    without = tmp_path / "without"
    assert maps.main(["--raw", str(raw), "--rooms-file", str(rooms_file), "--out", str(without),
                      "--no-strength"]) == 0
    for out in (with_strengths, without):
        assert {path.relative_to(out).as_posix() for path in out.rglob("*") if path.is_file()} == expected


def test_a_room_not_described_is_refused(maps, rooms_file, raw, tmp_path):
    with pytest.raises(SystemExit):
        maps.main(["--raw", str(raw), "--rooms-file", str(rooms_file), "--out", str(tmp_path), "--room", "attic"])
