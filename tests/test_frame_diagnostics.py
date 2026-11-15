import numpy as np

from ml_pipeline.data_collection.diagnostic_log import (
    parse_csi_diag_lines,
    summarize_csi_diag,
)
from ml_pipeline.data_collection.analyze_frames import _show_log_summary
from ml_pipeline.data_collection.frame_analysis import analyze_rx_ping_stats
from ml_pipeline.visualization.shared.analysis import detect_outlier_packets, interval_stats


def test_detects_profiled_packets_every_113_samples():
    rng = np.random.default_rng(22)
    amp = rng.normal(0, 0.05, size=(1500, 16))
    expected = np.arange(100, 1400, 113)
    profile = np.linspace(6, 18, amp.shape[1])
    amp[expected] += profile

    assert np.array_equal(detect_outlier_packets(amp), expected)


def test_noise_without_outlier_packets():
    rng = np.random.default_rng(41)
    amp = rng.normal(0, 0.1, size=(5000, 20))

    assert detect_outlier_packets(amp).size == 0


def test_interval_stats_samples_microseconds_and_double_median_count():
    timestamps_us = np.arange(1000, dtype=np.int64) * 1000
    peaks = np.array([0, 100, 300, 501, 901])

    result = interval_stats(peaks, timestamps_us)

    assert result["samples"]["median"] == 200.5
    assert result["samples"]["mad"] == 50.5
    assert result["samples"]["near_2x_median"] == 1
    assert result["microseconds"]["median"] == 200_500
    assert result["microseconds"]["near_2x_median"] == 1


def test_interval_stats_without_repeated_peaks():
    result = interval_stats(np.array([2]), np.arange(10, dtype=np.int64))

    assert result["samples"]["n_intervals"] == 0
    assert result["samples"]["median"] is None
    assert result["microseconds"]["median"] is None


def test_csi_diag_parser_skips_blank_and_truncated_lines():
    lines = [
        "\n",
        "W (1000) csi_diag: csi_diag A t0s8=2 hdr_null=0 retry=1\n",
        "W (2000) csi_diag: csi_diag A t0s8=3 hdr_null=0 retry=1\n",
        "W (2000) csi_diag: csi_diag B r1b4=2\n",
        "W (2000) csi_diag: csi_diag C l32=2 payload_null=0\n",
        "W (3000) csi_diag: csi_diag C l32=\n",
    ]

    records = parse_csi_diag_lines(lines)

    assert len(records) == 4
    assert records[0].uptime_ms == 1000
    assert records[0].histogram == "A"
    assert records[0].counts["t0s8"] == 2
    summary = summarize_csi_diag(records)
    assert summary["A"]["t0s8"]["total"] == 3
    assert summary["A"]["t0s8"]["mean_per_s"] == 1
    assert summary["A"]["t0s8"]["deltas_per_s"] == [1]


def test_csi_diag_parser_accepts_new_and_legacy_rejection_fields():
    lines = [
        "\n",
        "W (1000) csi_diag: csi_diag A t2s8=100 hdr_null=0 retry=0 type_rejected=8\n",
        "W (2000) csi_diag: csi_diag A t2s8=200 hdr_null=0 retry=0\n",
        "W (3000) csi_diag: csi_diag A t2s8=300 hdr_null=0 retry=0 type_rejected=\n",
        "W (3000) csi_diag: csi_diag B r11b2=200\n",
    ]

    records = parse_csi_diag_lines(lines)

    assert len(records) == 3
    assert records[0].counts["type_rejected"] == 8
    assert "type_rejected" not in records[1].counts
    assert records[2].histogram == "B"
    summary = summarize_csi_diag(records)
    assert summary["A"]["type_rejected"]["total"] == 8


def test_analyzer_reports_reject_count_and_legacy_absence(tmp_path, capsys):
    new_log = tmp_path / "new.log"
    new_log.write_text(
        "W (1000) csi_diag: csi_diag A t2s8=100 type_rejected=8\n",
        encoding="utf-8",
    )
    old_log = tmp_path / "old.log"
    old_log.write_text(
        "W (1000) csi_diag: csi_diag A t2s8=100\n",
        encoding="utf-8",
    )

    _show_log_summary(new_log)
    assert "type_rejected: total=8" in capsys.readouterr().out

    _show_log_summary(old_log)
    assert "type_rejected: n/a (field absent from this legacy log)" in capsys.readouterr().out

    empty_log = tmp_path / "empty.log"
    empty_log.write_text("\nW (2000) csi_diag A t2s8=\n", encoding="utf-8")
    _show_log_summary(empty_log)
    assert "no complete csi_diag records" in capsys.readouterr().out


def test_analyze_rx_ping_reports_both_pre_and_post_filter_excess(tmp_path):
    stats_path = tmp_path / "capture.stats.csv"
    stats_path.write_text(
        "uptime_us,rx,queued,ping_ok\n"
        "1000000,100,100,100\n"
        "11000000,1110,1100,1100\n",
        encoding="utf-8",
    )

    result = analyze_rx_ping_stats(stats_path)

    assert result.rx_delta == 1010
    assert result.queued_delta == 1000
    assert result.ping_ok_delta == 1000
    assert result.excess_rate_per_s == 1
    assert result.queued_excess_rate_per_s == 0
