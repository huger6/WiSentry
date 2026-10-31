"""Preprocessing pipeline and command-line entry point for raw CSI captures."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Callable

import numpy as np

from . import filters
from .config import MOVEMENT, PreprocessConfig
from .conversion import iq_to_complex, null_subcarrier_mask
from .sampling import SamplingStats, estimate_sampling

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


def _read_capture(path: Path) -> tuple[list[list[str]], np.ndarray, int]:
    """Read collector rows and decode their interleaved IQ values."""
    metadata: list[list[str]] = []
    iq_rows: list[np.ndarray] = []
    with path.open("r", newline="", encoding="utf-8-sig") as source:
        for line_number, row in enumerate(csv.reader(source), start=1):
            if not row:
                continue
            markers = [index for index, value in enumerate(row) if value.strip() == "CSI"]
            if not markers or markers[0] != 0:
                raise ValueError(f"{path}:{line_number}: expected CSI,timestamp,channel,IQ...")
            inherited_timestamp = row[1] if len(row) > 1 else ""
            for marker_index, marker in enumerate(markers):
                end = markers[marker_index + 1] if marker_index + 1 < len(markers) else len(row)
                segment = row[marker:end]
                # The collector writes one timestamp after the first marker. Some
                # captures can contain another complete CSI record in the same row.
                if marker == 0:
                    if len(segment) < 4:
                        continue
                    timestamp, channel_text, raw_values = segment[1], segment[2], segment[3:]
                else:
                    if len(segment) < 3:
                        continue
                    timestamp, channel_text, raw_values = inherited_timestamp, segment[1], segment[2:]
                try:
                    channel = int(channel_text)
                    values = np.asarray([int(value) for value in raw_values], dtype=np.int16)
                except ValueError:
                    # Ignore incomplete/corrupt packet fragments while keeping valid
                    # CSI records that share the same CSV row.
                    continue
                if values.size == 0 or values.size % 2:
                    continue
                metadata.append(["CSI", timestamp, str(channel)])
                iq_rows.append(values)
    if not iq_rows:
        raise ValueError(f"No CSI samples found in {path}")
    width_counts = Counter(row.size for row in iq_rows)
    if len(width_counts) > 1:
        dominant_width, dominant_count = width_counts.most_common(1)[0]
        if sum(count == dominant_count for count in width_counts.values()) > 1:
            raise ValueError(f"{path}: CSI rows have ambiguous widths; cannot form a signal matrix")
        skipped_widths = sum(
            count for width, count in width_counts.items() if width != dominant_width
        )
        metadata = [
            item
            for item, row in zip(metadata, iq_rows, strict=True)
            if row.size == dominant_width
        ]
        iq_rows = [row for row in iq_rows if row.size == dominant_width]
    else:
        skipped_widths = 0
    # Convert the ESP32's interleaved IQ bytes to magnitude, the real-valued signal
    # expected by the current Hampel and Butterworth filters.
    amplitudes = np.abs(iq_to_complex(np.vstack(iq_rows)))
    active = null_subcarrier_mask(amplitudes)
    if not np.any(active):
        raise ValueError(f"{path}: all subcarriers are zero")
    return metadata, amplitudes[:, active], skipped_widths


def _write_processed(path: Path, metadata: list[list[str]], values: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target)
        writer.writerow(["CSI", "timestamp", "channel", *[f"subcarrier_{i}" for i in range(values.shape[1])]])
        for meta, row in zip(metadata, values, strict=True):
            writer.writerow([*meta, *[f"{value:.8g}" for value in row]])


def _report_text(
    cfg: PreprocessConfig,
    files: list[tuple[Path, Path, int, SamplingStats]],
) -> str:
    steps = [
        f"- Hampel outlier filter: {'enabled' if cfg.hampel_window else 'disabled'}"
        + (f" (window={cfg.hampel_window}, sigmas={cfg.hampel_sigmas}, min_scale={cfg.hampel_min_scale})" if cfg.hampel_window else ""),
        f"- Butterworth band-pass: {cfg.band.low_hz} to {cfg.band.high_hz} Hz, order={cfg.band.order}",
        f"- Filter mode: {'causal' if cfg.causal else 'zero-phase (offline)'}",
        f"- PCA: configured components={cfg.pca_components}, skip={cfg.pca_skip}; not applied by this capture command (requires a training-fitted projector)",
        "- Input conversion: interleaved ESP32 IQ values to amplitude; all-zero subcarriers removed",
        "- Incomplete or corrupt packet fragments are skipped; complete packets in the same CSV row are retained",
    ]
    def display_path(path: Path) -> str:
        try:
            return path.relative_to(PROJECT_DIR).as_posix()
        except ValueError:
            return path.as_posix()

    outputs = "\n".join(
        f"- `{display_path(source)}` -> `{display_path(target)}`"
        + (f" (skipped {skipped} inconsistent-width packet(s))" if skipped else "")
        + (
            f"\n  - Sampling: {stats.frequency_hz:.6g} Hz; "
            f"jitter std {stats.jitter_std_ms:.6g} ms; "
            f"gaps {stats.gaps_pct:.6g}%; "
            f"{stats.timestamp_source}; {stats.interval_count} intervals"
        )
        for source, target, skipped, stats in files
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
) -> Path:
    """Process all CSV captures while preserving label directories and file names."""
    sources = sorted(input_dir.rglob("*.csv"))
    if not sources:
        raise FileNotFoundError(f"No CSV captures found under {input_dir}")
    completed: list[tuple[Path, Path, int, SamplingStats]] = []
    for source in sources:
        metadata, signal_matrix, skipped_widths = _read_capture(source)
        # Use the retained device timestamps to derive the actual rate per capture.
        sampling = estimate_sampling(item[1] for item in metadata)
        capture_cfg = replace(cfg, fs=sampling.frequency_hz)
        capture_pipeline = build_pipeline(capture_cfg)
        processed, _ = capture_pipeline.run(signal_matrix)
        destination = output_dir / source.relative_to(input_dir)
        _write_processed(destination, metadata, processed)
        completed.append((source, destination, skipped_widths, sampling))

    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / f"preprocessing_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.md"
    report_path.write_text(_report_text(cfg, completed), encoding="utf-8")
    return report_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Preprocess CSI CSV captures.")
    parser.add_argument("--input", type=Path, default=RAW_DIR, help="Raw capture directory")
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR, help="Processed output directory")
    parser.add_argument("--report-dir", type=Path, default=REPORT_DIR, help="Generated report directory")
    args = parser.parse_args()
    report = process_captures(args.input, args.output, args.report_dir)
    print(f"Preprocessing complete. Report: {report}")


if __name__ == "__main__":
    main()
