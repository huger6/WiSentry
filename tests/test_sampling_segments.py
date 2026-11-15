from datetime import datetime, timedelta, timezone

import pytest

from ml_pipeline.preprocessing.sampling import (
    capture_segments,
    gap_threshold_us,
    segment_by_gaps,
    select_segment,
)


def packet_times(before_rows: int, after_rows: int, gap_us: int, interval_us: int = 10_000):
    before = [i * interval_us for i in range(before_rows)]
    after_start = before[-1] + gap_us
    after = [after_start + i * interval_us for i in range(after_rows)]
    return before + after


@pytest.mark.parametrize("prefix,gap,count", [(10, 47_140_000, 994), (8, 84_410_000, 991)])
def test_confirmed_capture_shapes(prefix, gap, count):
    times = packet_times(prefix, count, gap)
    segments, jumps = segment_by_gaps(times, gap_threshold_us(10_000, 5))
    selected = select_segment(segments)
    assert len(segments) == 2
    assert [(s.start, s.end, s.rows) for s in segments] == [(0, prefix, prefix), (prefix, prefix + count, count)]
    assert selected == segments[1]
    assert jumps[0].index == prefix
    assert jumps[0].duration_s == pytest.approx(gap / 1_000_000)
    assert selected.duration_s == pytest.approx((count - 1) / 100)


def test_iso_timestamps_are_segmented_with_same_converter():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    values = [start + timedelta(milliseconds=i * 10) for i in range(5)]
    values += [start + timedelta(seconds=60, milliseconds=i * 10) for i in range(8)]
    strings = [value.isoformat() for value in values]
    segments, jumps, selected = capture_segments(strings)
    assert [segment.rows for segment in segments] == [5, 8]
    assert selected == segments[-1]
    assert jumps[0].duration_s == pytest.approx(59.96)


def test_no_gaps_and_multiple_gaps_select_longest_last_tie():
    no_gap, no_jumps = segment_by_gaps(range(0, 100_000, 10_000), 50_000)
    assert len(no_gap) == 1 and no_jumps == []
    segments, jumps = segment_by_gaps([0, 10_000, 10_000_000, 10_010_000, 20_000_000, 20_010_000], 50_000)
    assert len(jumps) == 2
    assert select_segment(segments) == segments[-1]
