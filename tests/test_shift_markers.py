import pytest

from ml_pipeline.data_collection import shift_markers as sm

EVENTS = (
    "host_time,device_timestamp_us,event,segment\n"
    "2026-11-18T16:48:58.083+00:00,5000000,marker,\n"
    "2026-11-18T16:48:50.000+00:00,1000000,segment_start,a\n"
)


def make(tmp_path, number=2, first=1_000_000, last=9_000_000):
    folder = tmp_path / "fall_forward"
    folder.mkdir(exist_ok=True)
    stem = f"test{number}_20261118_164846_760135"
    (folder / f"{stem}.csv").write_text(f"CSI,{first},36,1,2\nCSI,{last},36,1,2\n")
    events = folder / f"{stem}.events.csv"
    events.write_text(EVENTS)
    return events


def test_shifts_device_and_host_time_only_for_markers(tmp_path):
    events = make(tmp_path)
    sm.shift_file(events, -1)
    lines = events.read_text().splitlines()
    assert lines[1] == "2026-11-18T16:48:57.083+00:00,4000000,marker,"
    assert lines[2] == "2026-11-18T16:48:50.000+00:00,1000000,segment_start,a"


def test_fractional_and_positive(tmp_path):
    events = make(tmp_path)
    sm.shift_file(events, 0.5)
    assert "5500000,marker" in events.read_text()
    assert "16:48:58.583" in events.read_text()


def test_find_does_not_confuse_test2_and_test20(tmp_path):
    make(tmp_path, 20)
    with pytest.raises(FileNotFoundError):
        sm.find_events_file(2, tmp_path)
    assert sm.find_events_file(20, tmp_path).name.startswith("test20_")


def test_refuses_outside_capture(tmp_path):
    events = make(tmp_path)
    with pytest.raises(ValueError):
        sm.shift_file(events, 10)
    assert events.read_text() == EVENTS


def test_accepts_markers_after_a_clock_switch(tmp_path):
    # Old captures start on one clock and jump backwards to another; the marker uses the second.
    events = make(tmp_path)
    events.with_name(events.name.removesuffix(".events.csv") + ".csv").write_text(
        "CSI,90000000,36,1,2\nCSI,90010000,36,1,2\nCSI,1000000,36,1,2\nCSI,9000000,36,1,2\n")
    sm.shift_file(events, 2)
    assert "7000000,marker" in events.read_text()
    with pytest.raises(ValueError):
        sm.shift_file(events, 30)     # Between the two clocks' ranges.


def test_dry_run_writes_nothing(tmp_path):
    events = make(tmp_path)
    sm.shift_file(events, -1, dry_run=True)
    assert events.read_text() == EVENTS
    assert not events.with_name(events.name + ".bak").exists()


def test_backup_keeps_original(tmp_path):
    events = make(tmp_path)
    sm.shift_file(events, -1)
    sm.shift_file(events, -1)
    assert events.with_name(events.name + ".bak").read_text() == EVENTS
    assert "3000000,marker" in events.read_text()
