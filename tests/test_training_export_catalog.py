"""The catalog block of a model package: where the model was trained and how it did in each room."""
import json
from types import SimpleNamespace

import pytest

from ml_pipeline.shared.rooms import parse_rooms
from ml_pipeline.training import export


def _room(width, depth, setups):
    board = {"x": 0.1, "y": 0.1, "height": 1.0, "on": "table"}
    return {"kind": "living_room", "size": [width, depth], "ceiling": None, "walls": None, "openings": None,
            "furniture": None, "fall_area": None,
            "setups": {name: {"receiver": board, "emitter": {**board, "x": width - 0.1}} for name in setups}}


ROOMS = parse_rooms({"schema": 2, "rooms": {"room_hugo": _room(5, 4.5, ["low", "high"]),
                                            "academy_3": _room(4.6, 7.5, ["main"])}})


def _points(recall_at_08, alarms_at_08):
    return [{"threshold": 0.7, "fall_events": 10, "fall_detected": 9, "fall_recall": 0.9, "state_hours": 2.0,
             "false_alarms_per_hour": 9.0},
            {"threshold": 0.8, "fall_events": 10, "fall_detected": round(10 * recall_at_08),
             "fall_recall": recall_at_08, "state_hours": 2.0, "false_alarms_per_hour": alarms_at_08}]


def _run(captures, distill=False, split="capture"):
    return SimpleNamespace(card={"run_id": "r1", "created": "2026-12-12T02:05:41", "split": split,
                                 "git": {"commit": "5e95c57abc", "dirty": True},
                                 "train_config": {"distill": distill, "seeds": [0, 1, 2]},
                                 "training_captures": captures})


def _capture(stem, room, label="walking", sha1="x"):
    return {"stem": stem, "room": room, "label": label, "sha1": sha1}


@pytest.fixture
def raw(tmp_path, monkeypatch):
    """Capture metadata: two room_hugo captures in its two setups, one archived after the run."""
    monkeypatch.setattr(export, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(export, "ARCHIVE_DIR", tmp_path / "archive")

    def write(root, label, stem, session):
        path = root / label / "logs" / stem / f"{stem}.meta.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"session": session}), encoding="utf-8")

    write(tmp_path / "raw", "fall_forward", "test1", {"room": "room_hugo", "setup": "low"})
    write(tmp_path / "archive" / "old_batch", "walking", "test2", {"room": "sala_hugo", "setup": "high"})
    write(tmp_path / "raw", "walking", "test3", {"room": "academy_3", "setup": "main"})
    return tmp_path


def test_each_room_has_its_captures_setups_fingerprint_and_results(raw):
    captures = [_capture("test1", "room_hugo", "fall_forward", "a"), _capture("test2", "room_hugo", sha1="b"),
                _capture("test3", "academy_3", sha1="c"), _capture("test4", "academy_3", sha1="d")]
    report = {"operating_points": _points(0.7, 5.0),
              "operating_points_by_room": {"room_hugo": _points(0.8, 4.0), "academy_3": _points(0.6, 6.0)}}
    details = export.catalog_details(_run(captures), 0.8, report, ROOMS)

    assert {key: details[key] for key in ("version", "trained", "split", "distilled", "seeds", "threshold",
                                          "captures", "fall_captures")} == {
        "version": 1, "trained": "2026-12-12T02:05:41", "split": "capture", "distilled": False, "seeds": 3,
        "threshold": 0.8, "captures": 4, "fall_captures": 1}
    assert details["code"] == "5e95c57abc"  # The training round.
    assert details["cv"]["fall_recall"] == 0.7 and details["cv"]["false_alarms_per_hour"] == 5.0
    hugo, academy = details["rooms"]["room_hugo"], details["rooms"]["academy_3"]
    # The archived capture is found, and its old room name is read as today's.
    assert (hugo["captures"], hugo["fall_captures"], hugo["setups"]) == (2, 1, {"low": 1, "high": 1})
    assert academy["setups"] == {"main": 1, "unknown": 1}  # test4 has no metadata any more.
    assert hugo["cv"] == {"fall_events": 10, "fall_detected": 8, "fall_recall": 0.8, "state_hours": 2.0,
                          "false_alarms_per_hour": 4.0}
    assert academy["cv"]["fall_recall"] == 0.6

    # The fingerprint depends on the captures of the room only, not on their order.
    again = export.catalog_details(_run(captures[::-1] + [_capture("test9", "kitchen")]), 0.8, report, ROOMS)
    assert again["rooms"]["room_hugo"]["data"] == hugo["data"] != academy["data"]
    changed = export.catalog_details(_run([_capture("test1", "room_hugo", sha1="z"), captures[1]]), 0.8, report, ROOMS)
    assert changed["rooms"]["room_hugo"]["data"] != hugo["data"]


def test_a_distilled_run_reports_the_students_results(raw):
    report = {"operating_points": _points(0.9, 9.0), "operating_points_by_room": {"room_hugo": _points(0.9, 9.0)},
              "distilled": {"operating_points": _points(0.5, 1.0),
                            "operating_points_by_room": {"room_hugo": _points(0.4, 2.0)}}}
    details = export.catalog_details(_run([_capture("test1", "room_hugo")], distill=True), 0.8, report, ROOMS)
    assert details["distilled"] and details["cv"]["fall_recall"] == 0.5
    assert details["rooms"]["room_hugo"]["cv"]["fall_recall"] == 0.4


def test_a_single_room_run_uses_the_pooled_results_for_its_room(raw):
    report = {"operating_points": _points(0.75, 3.0)}  # Reports split by room only with several rooms.
    details = export.catalog_details(_run([_capture("test1", "room_hugo")]), 0.8, report, ROOMS)
    assert details["rooms"]["room_hugo"]["cv"]["fall_recall"] == 0.75


def test_a_threshold_without_results_leaves_them_unknown(raw):
    report = {"operating_points": _points(0.75, 3.0)}
    details = export.catalog_details(_run([_capture("test1", "room_hugo")]), 0.65, report, ROOMS)
    assert details["cv"] is None and details["rooms"]["room_hugo"]["cv"] is None
    assert export.catalog_details(_run([]), 0.8, {}, ROOMS)["rooms"] == {}
