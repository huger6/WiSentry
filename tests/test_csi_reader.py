import pytest

from ml_pipeline.data_collection.csi_reader import read_csi_capture


def csi(timestamp, values):
    return f"CSI,{timestamp},100," + ",".join(str(value) for value in values) + "\n"


def test_skips_logs_and_stat_rows_and_reports_quality(tmp_path):
    path = tmp_path / "capture.csv"
    path.write_text(
        "I (123) wifi: connected\n"
        "STAT,1000000,4,0,1,1,0,0,1,0\n"
        + csi(1_000_000, [1, 2, 3, 4])
        + csi(1_100_000, [2, 3, 4, 5]),
        encoding="utf-8",
    )

    result = read_csi_capture(path)

    assert result.kept_rows == 2
    assert result.discarded_rows == 0
    assert result.discarded_by_reason == {"non_csi_line": 2}
    assert result.quality.duration_s == pytest.approx(0.1)
    assert result.quality.median_interval_ms == pytest.approx(100)
    assert result.quality.mean_interval_ms == pytest.approx(100)
    assert result.quality.gap_percentage == pytest.approx(0)
    assert result.quality.dominant_row_width == 7


def test_keeps_dominant_width_and_counts_wrong_width(tmp_path):
    path = tmp_path / "mixed.csv"
    path.write_text(
        csi(1_000_000, [1, 2, 3, 4])
        + csi(1_100_000, [1, 2, 3, 4])
        + csi(1_200_000, [1, 2, 3, 4, 5, 6]),
        encoding="utf-8",
    )

    result = read_csi_capture(path, max_discarded_fraction=0.4)

    assert result.kept_rows == 2
    assert result.discarded_rows == 1
    assert result.discarded_by_reason["wrong_width"] == 1
    assert result.amplitudes.shape[0] == 2


def test_rejects_when_discarded_fraction_exceeds_limit(tmp_path):
    path = tmp_path / "mostly_bad.csv"
    path.write_text(
        csi(1_000_000, [1, 2, 3, 4])
        + csi(1_100_000, [1, 2, 3, 4])
        + csi(1_200_000, [1, 2, 3, 4, 5, 6]),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="discarded 1/3 CSI rows"):
        read_csi_capture(path, max_discarded_fraction=0.2)
