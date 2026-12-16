"""Capture metadata as the collector stores it (ml_pipeline/shared/captures.py)."""
import json
from datetime import datetime

from ml_pipeline.shared.captures import capture_metas, channel, mean_rssi, meta_path, read_meta, recorded_at


def test_meta_path_and_unreadable_metadata(tmp_path):
    capture = tmp_path / "walking" / "test3_20261201_101500_123456.csv"
    assert meta_path(capture) == tmp_path / "walking" / "logs" / capture.stem / f"{capture.stem}.meta.json"
    assert read_meta(tmp_path / "missing.meta.json") == {}
    broken = tmp_path / "broken.meta.json"
    for text in ("{not json", "[1, 2]"):
        broken.write_text(text, encoding="utf-8")
        assert read_meta(broken) == {}


def test_capture_metas_lists_every_capture_with_its_label_in_name_order(tmp_path):
    for label, stem, meta in (("walking", "test1_a", {"a": 1}), ("fall_forward", "test2_b", {"b": 2})):
        path = meta_path(tmp_path / label / f"{stem}.csv")
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(meta), encoding="utf-8")
    assert list(capture_metas(tmp_path)) == [("fall_forward", "test2_b", {"b": 2}), ("walking", "test1_a", {"a": 1})]


def test_recorded_at_reads_the_name_first_then_the_start_time():
    assert recorded_at("test12_20261130_183501_000123") == datetime(2026, 11, 30, 18, 35, 1)
    assert recorded_at("test12_20261130_183501", {"start_time": "2026-12-01T00:00:00+00:00"}) == \
        datetime(2026, 11, 30, 18, 35, 1)
    assert recorded_at("capture", {"start_time": "2026-11-30T18:35:01.5+00:00"}) == \
        datetime(2026, 11, 30, 18, 35, 1, 500000)
    assert recorded_at("capture", {}) is None
    assert recorded_at("capture", {"start_time": "yesterday"}) is None


def test_rssi_and_channel_come_from_the_summary_of_the_capture():
    meta = {"channel_rssi_summary": {"start": {"channel": 36}, "end": {"rssi_mean_dbm": -53.4, "last_channel": 40}}}
    assert mean_rssi(meta) == -53.4
    assert channel(meta) == 40
    del meta["channel_rssi_summary"]["end"]["last_channel"]
    assert channel(meta) == 36
    assert mean_rssi({}) is None and channel({}) is None
    assert mean_rssi({"channel_rssi_summary": {"end": {"rssi_mean_dbm": None}}}) is None
