import numpy as np
import pytest

from ml_pipeline.training.splits import make_folds, validation_split


def test_capture_folds_partition_captures_and_spread_falls(small_dataset):
    folds = make_folds(small_dataset, "capture", folds=3, seed=0)
    tested = np.concatenate([fold.test for fold in folds])
    assert sorted(tested.tolist()) == list(range(len(small_dataset.captures)))
    for fold in folds:
        assert not set(fold.train) & set(fold.test)
        falls = sum(e.is_fall for c in fold.test for e in small_dataset.captures[c].events)
        assert falls == 2   # 6 falls over 3 folds.


def test_captures_without_falls_are_spread_when_falls_do_not_divide_evenly(make_dataset):
    # 11 falls over 5 folds leave one fold with the fewest falls; the states must not
    # all land there, or the other folds have no false-alarm data.
    specs = [{"label": "fall_forward", "kind": "event", "seconds": 20,
              "events": [(10.0, "fall_forward", True)]} for _ in range(11)]
    specs += [{"label": "walking", "kind": "state", "seconds": 60} for _ in range(10)]
    ds = make_dataset(specs)
    for fold in make_folds(ds, "capture", folds=5, seed=0):
        states = [c for c in fold.test if ds.captures[c].kind == "state"]
        assert len(states) == 2


def test_leave_one_room_out(small_dataset):
    rooms = make_folds(small_dataset, "room")
    assert sorted(fold.name for fold in rooms) == ["room = bedroom", "room = kitchen"]
    for fold in rooms:
        test_rooms = {small_dataset.captures[c].room for c in fold.test}
        train_rooms = {small_dataset.captures[c].room for c in fold.train}
        assert len(test_rooms) == 1 and not test_rooms & train_rooms


def test_there_is_no_person_split(small_dataset):
    # Who took part is only written in the capture notes, for statistics.
    with pytest.raises(ValueError):
        make_folds(small_dataset, "person")


def test_room_split_needs_two_rooms(make_dataset):
    ds = make_dataset([{"label": "empty_room", "kind": "state", "seconds": 10, "room": "a"},
                       {"label": "walking", "kind": "state", "seconds": 10, "room": "a"}])
    with pytest.raises(ValueError):
        make_folds(ds, "room")


def test_self_split_is_flagged_and_validation_split_is_disjoint(small_dataset):
    (fold,) = make_folds(small_dataset, "self")
    assert "sanity" in fold.name and np.array_equal(fold.train, fold.test)
    train, val = validation_split(small_dataset, np.arange(len(small_dataset.captures)), 0.2, seed=0)
    assert val.size and not set(train) & set(val)
    assert any(e.is_fall for c in val for e in small_dataset.captures[c].events)
