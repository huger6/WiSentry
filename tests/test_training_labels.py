import numpy as np
import pytest

from ml_pipeline.training.labels import (IGNORE, NEGATIVE, POSITIVE, align_event, label_windows,
                                         read_label_catalog, read_markers)


def test_repository_catalog_treats_every_fall_event_as_positive():
    catalog = read_label_catalog()
    assert catalog.kind("fall_forward") == "event"
    assert catalog.kind("empty_room") == "state"
    assert catalog.is_fall("fall_recovered")  # Decided: recovered falls are still falls.
    assert not catalog.is_fall("stumble_recovered")
    assert not catalog.is_fall("sit_abrupt")
    assert not catalog.is_fall("lying")
    assert "fall_from_chair" in catalog.fall_labels
    with pytest.raises(KeyError):
        catalog.kind("not_a_label")


def test_catalog_requires_both_sections(tmp_path):
    path = tmp_path / "labels.md"
    path.write_text("# Events\n\nfall_forward\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_label_catalog(path)


def test_align_event_searches_before_the_marker_only_within_range():
    energy = np.zeros(1000)
    energy[400] = 5.0   # Movement 1.5 s before the press: inside [marker - 3 s, marker + 0.5 s].
    energy[700] = 9.0   # Larger but 1.5 s after the press: outside the range.
    assert align_event(energy, 550, 100.0, 3.0, 0.5) == 400
    # Default range (3 s before, 2 s after): a peak 1.5 s after an early press is found.
    assert align_event(energy, 550, 100.0, 3.0, 2.0) == 700
    assert align_event(energy, 5000, 100.0, 3.0, 0.5) is None


def test_label_windows_central_positive_partial_ignored():
    starts = np.arange(0, 1300, 25)
    labels, hard = label_windows(starts, 400, np.asarray([1000]), np.asarray([True]), 100.0, 0.5, 1.0, 1.5, 1.0)
    by_start = dict(zip(starts.tolist(), labels.tolist()))
    assert by_start[700] == POSITIVE and by_start[950] == POSITIVE    # Event 3.0 s / 0.5 s into window.
    assert by_start[650] == IGNORE and by_start[975] == IGNORE        # Impact too late / too early.
    assert by_start[475] == IGNORE and by_start[600] == IGNORE        # Ends 1.25 s / 0 s before the impact.
    assert by_start[1000] == IGNORE and by_start[1075] == IGNORE      # Starts 0 s / 0.75 s after it.
    assert by_start[450] == NEGATIVE and by_start[1100] == NEGATIVE   # Ends 1.5 s before / starts 1 s after.
    assert not hard.any()

    # Without the margins, windows that end before or start after the impact are plain negatives.
    bare, _ = label_windows(starts, 400, np.asarray([1000]), np.asarray([True]), 100.0, 0.5, 1.0, 0.0, 0.0)
    by_start = dict(zip(starts.tolist(), bare.tolist()))
    assert by_start[475] == NEGATIVE and by_start[1025] == NEGATIVE
    assert by_start[1000] == IGNORE                                   # Still a partial view: starts at the impact.


def test_label_windows_marks_confounders_as_hard_negatives():
    starts = np.arange(0, 1200, 25)
    labels, hard = label_windows(starts, 400, np.asarray([1000]), np.asarray([False]), 100.0, 0.5, 1.0, 1.5, 1.0)
    assert (labels == NEGATIVE).all()
    assert hard[(starts <= 1000) & (starts + 400 > 1000)].all()
    assert not hard[starts + 400 <= 1000].any()


def test_read_markers_ignores_segment_rows(tmp_path):
    path = tmp_path / "x.events.csv"
    path.write_text("host_time,device_timestamp_us,event,segment\n"
                    "t,100,segment_start,standing\n"
                    "t,250,marker,standing\n"
                    "t,,marker,\n", encoding="utf-8")
    assert read_markers(path) == [250]
    assert read_markers(tmp_path / "missing.csv") == []
