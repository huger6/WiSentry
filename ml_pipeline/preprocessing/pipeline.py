"""Preprocessing pipeline and command-line entry point for raw CSI captures."""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Callable
import csv

import numpy as np

from . import filters
from .config import MOVEMENT, PreprocessConfig
from ml_pipeline.data_collection.csi_reader import (
    DEFAULT_MAX_DISCARDED_FRACTION,
    CaptureReadResult,
    read_csi_capture,
)
from .sampling import SamplingStats, Segment, TimestampJump, capture_segments, estimate_sampling
from ml_pipeline.dataset_status import update_dataset_status

PROJECT_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_DIR / "dataset" / "raw"
PROCESSED_DIR = PROJECT_DIR / "dataset" / "processed"
REPORT_DIR = PROJECT_DIR / "docs" / "generated" / "processed"

Step = Callable[[np.ndarray], np.ndarray]


@dataclass
class Pipeline:
    """Apply named transformations to a (samples, subcarriers) signal."""

    steps: list[tuple[str, Step]]

    def run(self, x: np.ndarray) -> tuple[np.ndarray, dict[str, np.ndarray]]:
        stages = {"raw": x}
        for name, step in self.steps:
            x = step(x)
            stages[name] = x
        return x, stages


def build_pipeline(
    cfg: PreprocessConfig, projector: filters.PCAProjector | None = None
) -> Pipeline:
    steps: list[tuple[str, Step]] = []
    if cfg.hampel_window:
        steps.append(("hampel", partial(
            filters.hampel,
            window=cfg.hampel_window,
            n_sigmas=cfg.hampel_sigmas,
            min_scale=cfg.hampel_min_scale,
        )))
    sos = filters.design_bandpass(cfg.band, cfg.fs)
    steps.append(("bandpass", partial(filters.apply_sos, sos, causal=cfg.causal)))
    if projector is not None:
        steps.append(("pca", projector.transform))
    return Pipeline(steps)


def fit_projector(cfg: PreprocessConfig, train_x: np.ndarray) -> filters.PCAProjector | None:
    """Fit PCA only on training data after applying the non-PCA filters."""
    if cfg.pca_components == 0:
        return None
    filtered, _ = build_pipeline(cfg).run(train_x)
    return filters.PCAProjector(cfg.pca_components, cfg.pca_skip).fit(filtered)


def _read_capture(
    path: Path,
    max_discarded_fraction: float = DEFAULT_MAX_DISCARDED_FRACTION,
) -> tuple[list[list[str]], np.ndarray, int]:
    """Compatibility wrapper around the shared raw CSI reader."""
    result = read_csi_capture(path, max_discarded_fraction)
    return result.metadata, result.amplitudes, result.discarded_rows


def _write_processed(path: Path, metadata: list[list[str]], values: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target)
        writer.writerow(["CSI", "timestamp", "channel", *[f"subcarrier_{i}" for i in range(values.shape[1])]])
        for meta, row in zip(metadata, values, strict=True):
            writer.writerow([*meta, *[f"{value:.8g}" for value in row]])


def _report_text(
    cfg: PreprocessConfig,
    files: list[tuple[Path, Path, CaptureReadResult, SamplingStats, Segment, list[TimestampJump]]],
) -> str:
    steps = [
        f"- Hampel outlier filter: {'enabled' if cfg.hampel_window else 'disabled'}"
        + (f" (window={cfg.hampel_window}, sigmas={cfg.hampel_sigmas}, min_scale={cfg.hampel_min_scale})" if cfg.hampel_window else ""),
        f"- Butterworth band-pass: {cfg.band.low_hz} to {cfg.band.high_hz} Hz, order={cfg.band.order}",
        f"- Filter mode: {'causal' if cfg.causal else 'zero-phase (offline)'}",
        f"- PCA: configured components={cfg.pca_components}, skip={cfg.pca_skip}; not applied by this capture command (requires a training-fitted projector)",
        "- Input conversion: interleaved ESP32 IQ values to amplitude; all-zero subcarriers removed",
        f"- Raw row discard limit: {cfg.max_discarded_fraction:.1%}",
    ]
    def display_path(path: Path) -> str:
        try:
            return path.relative_to(PROJECT_DIR).as_posix()
        except ValueError:
            return path.as_posix()

    outputs = "\n".join(
        f"- `{display_path(source)}` -> `{display_path(target)}`"
        + f" (kept {read.kept_rows} CSI rows; discarded {read.discarded_rows} CSI rows; "
        + f"ignored non-CSI lines {read.discarded_by_reason.get('non_csi_line', 0)}; "
        + f"discard reasons: { {key: count for key, count in read.discarded_by_reason.items() if key != 'non_csi_line'} or 'none' })"
        + (
            f"\n  - Sampling: {stats.frequency_hz:.6g} Hz; "
            f"jitter std {stats.jitter_std_ms:.6g} ms; "
            f"gaps {stats.gaps_pct:.6g}%; "
            f"{stats.timestamp_source}; {stats.interval_count} intervals"
        )
        + f"\n  - Capture quality: duration {read.quality.duration_s if read.quality.duration_s is not None else 'n/a'} s; "
        + f"median/mean interval {read.quality.median_interval_ms if read.quality.median_interval_ms is not None else 'n/a'}/"
        + f"{read.quality.mean_interval_ms if read.quality.mean_interval_ms is not None else 'n/a'} ms; "
        + f"gaps {read.quality.gap_percentage if read.quality.gap_percentage is not None else 'n/a'}%; "
        + f"rows {read.quality.row_count}; dominant CSV width {read.quality.dominant_row_width} columns"
        + f"; selected segment rows {segment.rows} ({segment.duration_s:.6g} s, CSV rows {segment.start + 1}–{segment.end}); "
        + f"discarded outside selected segment {read.kept_rows - segment.rows}; timestamp jumps {len(jumps)}"
        + (f"\n  - Jumps: {[(jump.index, jump.before_us, jump.after_us, jump.duration_s) for jump in jumps]}" if jumps else "\n  - Jumps: none")
        for source, target, read, stats, segment, jumps in files
    )
    return (
        "# Processed CSI report\n\n"
        f"- Generated: {datetime.now().astimezone().isoformat(timespec='seconds')}\n"
        "- Sampling frequency is estimated independently for each capture and passed to the band-pass filter.\n\n"
        "## Processing steps\n\n" + "\n".join(steps) +
        "\n\n## Files\n\n" + outputs + "\n"
    )


def process_captures(
    input_dir: Path = RAW_DIR,
    output_dir: Path = PROCESSED_DIR,
    report_dir: Path = REPORT_DIR,
    cfg: PreprocessConfig = MOVEMENT,
    regenerate: bool = False,
) -> Path:
    """Process all CSV captures while preserving label directories and file names."""
    sources = sorted(
        path for path in input_dir.rglob("*.csv")
        if not path.name.endswith((".stats.csv", ".events.csv"))
    )
    if not sources:
        raise FileNotFoundError(f"No CSV captures found under {input_dir}")
    completed: list[tuple[Path, Path, CaptureReadResult, SamplingStats, Segment, list[TimestampJump]]] = []
    processed_count = 0
    skipped_count = 0
    try:
        for source in sources:
            destination = output_dir / source.relative_to(input_dir)
            if destination.is_file() and not regenerate:
                skipped_count += 1
                print(f"Skipping existing processed capture: {destination}")
                continue
            read = read_csi_capture(source, cfg.max_discarded_fraction)
            all_metadata = read.metadata
            try:
                segments, jumps, segment = capture_segments((item[1] for item in all_metadata), cfg.segment_gap_factor)
            except ValueError as exc:
                raise ValueError(f"Invalid capture timestamps in {source}: {exc}") from exc
            metadata = all_metadata[segment.start:segment.end]
            signal_matrix = read.amplitudes[segment.start:segment.end]
            sampling = estimate_sampling(item[1] for item in metadata)
            capture_cfg = replace(cfg, fs=sampling.frequency_hz)
            capture_pipeline = build_pipeline(capture_cfg)
            processed, _ = capture_pipeline.run(signal_matrix)
            _write_processed(destination, metadata, processed)
            completed.append((source, destination, read, sampling, segment, jumps))
            processed_count += 1

        report_dir.mkdir(parents=True, exist_ok=True)
        report_path = report_dir / f"preprocessing_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.md"
        report_path.write_text(_report_text(cfg, completed), encoding="utf-8")
    finally:
        # Refresh even if a later capture fails after earlier outputs were written.
        if input_dir.resolve() == RAW_DIR.resolve():
            update_dataset_status(processed_root=output_dir)
    print(f"Preprocessing captures: processed={processed_count}, skipped={skipped_count}")
    return report_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Preprocess CSI CSV captures.")
    parser.add_argument("--input", type=Path, default=RAW_DIR, help="Raw capture directory")
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR, help="Processed output directory")
    parser.add_argument("--report-dir", type=Path, default=REPORT_DIR, help="Generated report directory")
    parser.add_argument(
        "--max-discarded-fraction", type=float,
        default=MOVEMENT.max_discarded_fraction,
        help="Reject a capture when more than this fraction of CSI rows must be discarded",
    )
    parser.add_argument(
        "--regenerate", choices=("y", "n"), default="n",
        help="Regenerate processed CSVs even when they already exist (default: n)",
    )
    args = parser.parse_args()
    cfg = replace(MOVEMENT, max_discarded_fraction=args.max_discarded_fraction)
    report = process_captures(args.input, args.output, args.report_dir, cfg, args.regenerate == "y")
    print(f"Preprocessing complete. Report: {report}")


if __name__ == "__main__":
    main()
