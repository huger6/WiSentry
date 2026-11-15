"""Analyze timestamp-segmented CSI packets and optional STAT/LOG companions."""
from __future__ import annotations

import argparse
from pathlib import Path

from ml_pipeline.data_collection.diagnostic_log import read_csi_diag_log, summarize_csi_diag
from ml_pipeline.data_collection.frame_analysis import analyze_raw_capture, analyze_rx_ping_stats


def _show_interval_stats(unit: str, values: dict[str, float | int | None]) -> None:
    fields = ("median", "mad", "p5", "p25", "p75", "p95")
    rendered = " ".join(
        f"{name}={values[name]:.3f}" if values[name] is not None else f"{name}=n/a"
        for name in fields
    )
    print(
        f"  {unit}: n={values['n_intervals']} {rendered} "
        f"near_2x_median={values['near_2x_median']}"
    )


def _show_log_summary(path: Path) -> None:
    records = read_csi_diag_log(path)
    if not records:
        print(f"LOG: no complete csi_diag records in {path}")
        return
    summaries = summarize_csi_diag(records)
    print(f"LOG: {len(records)} complete csi_diag records in {path}")
    for histogram, keys in summaries.items():
        print(f"  Histogram {histogram}:")
        for key, summary in keys.items():
            if histogram == "A" and key == "type_rejected":
                continue
            mean = summary["mean_per_s"]
            mean_text = f"{mean:.3f}" if mean is not None else "n/a"
            deltas = ",".join(f"{value:.3f}" for value in summary["deltas_per_s"])
            print(
                f"    {key}: total={summary['total']} mean_per_s={mean_text} "
                f"deltas_per_s=[{deltas}]"
            )
    rejected = summaries.get("A", {}).get("type_rejected")
    if rejected is None:
        print("  type_rejected: n/a (field absent from this legacy log)")
    else:
        mean = rejected["mean_per_s"]
        mean_text = f"{mean:.3f}" if mean is not None else "n/a"
        print(f"  type_rejected: total={rejected['total']} mean_per_s={mean_text}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only packet-outlier and CSI frame-diagnostic analysis."
    )
    parser.add_argument("raw_csv", type=Path, help="Raw CSI CSV capture")
    parser.add_argument("--stats", type=Path, help="Optional companion .stats.csv file")
    parser.add_argument("--log", type=Path, help="Optional companion device .log file")
    parser.add_argument("--z-thresh", type=float, default=5.0)
    parser.add_argument("--min-frac", type=float, default=0.1)
    args = parser.parse_args(argv)

    try:
        result = analyze_raw_capture(args.raw_csv, args.z_thresh, args.min_frac)
        print(f"Capture: {args.raw_csv}")
        print(
            f"Selected timestamp segment: {result.segment_index + 1}/{result.segment_count} "
            f"rows={result.sample_count} duration_s={result.duration_s:.6f}"
        )
        print(
            f"Outlier packets: {result.peak_indices.size} "
            f"(z_thresh={args.z_thresh:g}, min_frac={args.min_frac:g})"
        )
        print("Intervals:")
        _show_interval_stats("samples", result.intervals["samples"])
        _show_interval_stats("microseconds", result.intervals["microseconds"])

        if args.stats:
            stats = analyze_rx_ping_stats(args.stats)
            print(
                f"rx - ping_ok: {stats.excess_rate_per_s:.6f} frames/s "
                f"(rx_delta={stats.rx_delta}, ping_ok_delta={stats.ping_ok_delta}, "
                f"duration_s={stats.duration_s:.3f}, "
                f"stats_segment={stats.segment_index + 1}/{stats.segment_count})"
            )
            print(
                f"queued - ping_ok: {stats.queued_excess_rate_per_s:.6f} frames/s "
                f"(queued_delta={stats.queued_delta}, ping_ok_delta={stats.ping_ok_delta}, "
                f"duration_s={stats.duration_s:.3f}, "
                f"stats_segment={stats.segment_index + 1}/{stats.segment_count})"
            )
        if args.log:
            _show_log_summary(args.log)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
