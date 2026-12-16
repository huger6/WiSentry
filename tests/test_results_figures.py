"""Figures of the paper's results (tools/plot_results_figures.py), from small run reports made up here."""
import importlib
import sys
from pathlib import Path

import matplotlib
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

ROOMS = ("room_hugo", "kitchen_mateus")
THRESHOLDS = (0.02, 0.05, 0.1, 0.3, 0.5, 0.7, 0.9)


@pytest.fixture(scope="module")
def figures():
    """The script, imported here so that its matplotlib style ends with this module's tests."""
    with matplotlib.rc_context():
        yield importlib.import_module("plot_results_figures")


def _points(missed: int = 0) -> list[dict]:
    """A table of operating points with fewer falls and false alarms at higher thresholds."""
    return [{"threshold": t, "fall_events": 20, "fall_detected": round(19 - 10 * t * t) - missed,
             "false_alarms_per_hour": 40 * (1 - t) ** 3, "false_alarms_per_confounder": 0.8 * (1 - t) ** 2}
            for t in reversed(THRESHOLDS)]


def _result(fold: int) -> dict:
    """A test run at the threshold 0.7. Fold 0 stores its event counts, fold 1 only their rates: 1 false alarm on
    door_slam in fold 0, on sit_abrupt in fold 1."""
    result = {"threshold": 0.7,
              "recall_per_label": {"fall_forward": {"detected": 8, "total": 10},
                                   "fall_recovered": {"detected": 5, "total": 10}},
              "false_alarms_by_label": {"walking": 1, "chores": 2, "door_slam": 1 - fold, "sit_abrupt": fold},
              "false_alarms_per_event": {"door_slam": 0.25 * (1 - fold), "sit_abrupt": 0.5 * fold},
              "severity": {"fall_forward": {"no_recovery": 7, "unknown": 1}, "fall_recovered": {"recovered": 5}}}
    if fold == 0:
        result["events_by_label"] = {"door_slam": 4, "sit_abrupt": 3}
    return result


def _block(rooms=ROOMS) -> dict:
    """One model's results: 2 folds x 2 seeds; a run on one room has no table by room."""
    by_room = {room: _points(i) for i, room in enumerate(rooms)} if len(rooms) > 1 else None
    return {"operating_points": _points(), "operating_points_by_room": by_room,
            "folds": [{"fold": fold, "seed": seed, "result": _result(fold)} for fold in (0, 1) for seed in (0, 1)]}


def _report(run_id: str, rooms=ROOMS, models: bool = False) -> dict:
    report = {"run_id": run_id, "rooms": list(rooms), **_block(rooms),
              "dataset": {"summary": {"minutes_per_label": {"walking": 30, "chores": 60, "sitting": 0}}}}
    if models:
        report["ensemble"] = {"operating_points": _points(), "operating_points_by_room": {r: _points() for r in rooms}}
        report["distilled"] = _block(rooms)
    return report


@pytest.fixture
def runs(figures):
    return figures.Runs(final=_report("final", models=True), baseline=_report("baseline"),
                        all_rooms=_report("all_rooms"), room_left_out=_report("room_left_out"),
                        one_room={room: _report(room, (room,)) for room in ROOMS})


def test_event_counts_are_stored_or_come_back_from_the_rates(figures, runs):
    # Fold 1 raised no false alarm on door_slam, so it gets the mean of the other folds.
    assert figures.fold_events(runs.final) == {0: {"door_slam": 4, "sit_abrupt": 3},
                                               1: {"door_slam": 4.0, "sit_abrupt": 2}}
    rates = figures.event_rates(runs.final, runs.final)
    assert rates["door_slam"] == pytest.approx(2 / 16)          # 2 false alarms in 4 runs on 4 events each
    assert rates["sit_abrupt"] == pytest.approx(2 / 10)         # 2 false alarms in 2 runs on 3 and 2 on 2


def test_state_rates_count_the_hours_each_capture_was_tested(figures, runs):
    # Each capture is tested by the 2 seeds of its fold: walking 0.5 h x 2, chores 1 h x 2; sitting was not recorded.
    assert figures.state_rates(runs.final, runs.final, ("walking", "chores", "sitting")) == \
        {"walking": pytest.approx(4 / 1.0), "chores": pytest.approx(8 / 2.0)}


def test_room_curves_of_a_run_on_one_room_are_its_pooled_table(figures, runs):
    curves = figures.room_curves(runs.one_room["kitchen_mateus"], runs.one_room["kitchen_mateus"])
    assert list(curves) == ["kitchen_mateus"]
    assert [p["threshold"] for p in curves["kitchen_mateus"]] == list(THRESHOLDS)
    assert set(figures.room_curves(runs.final, runs.final)) == set(ROOMS)
    assert [p["threshold"] for p in figures.drawn(figures.curve(runs.final))] == list(THRESHOLDS[1:])


def test_a_threshold_without_an_operating_point_and_a_missing_report_stop_the_script(figures, runs, tmp_path):
    with pytest.raises(SystemExit, match="no operating point at threshold 0.42"):
        figures.at(figures.curve(runs.final), 0.42)
    with pytest.raises(SystemExit, match="tools/paper_config.py"):
        figures.load_report("20990101_000000_cnn_gru_capture_000000", tmp_path)


def test_severity_keeps_the_recovered_falls_apart(figures, runs):
    assert figures.severity_counts(runs.final["distilled"]) == {
        "recovered": {"recovered": 20}, "other": {"no_recovery": 28, "unknown": 4}}


def test_every_figure_is_drawn(figures, runs, tmp_path):
    figures.draw(runs, 0.7, tmp_path)
    for name in figures.FIGURES:
        assert (tmp_path / f"{name}.png").stat().st_size > 0
        assert (tmp_path / f"{name}.svg").stat().st_size > 0
