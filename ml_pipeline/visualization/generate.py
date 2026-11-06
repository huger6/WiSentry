"""Generate CSI plots for one capture or all processed captures."""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ml_pipeline.visualization.plots.csi_overview import plot_csi_overview
from ml_pipeline.visualization.plots.heatmap import plot_heatmap
from ml_pipeline.visualization.plots.motion_energy import plot_motion_energy
from ml_pipeline.visualization.plots.psd import plot_psd
from ml_pipeline.visualization.plots.spectrogram import plot_spectrogram
from ml_pipeline.visualization.plots.time_series import plot_time_series
from ml_pipeline.visualization.shared.data import load_pair
from ml_pipeline.visualization.shared.discovery import PROCESSED_DIR, RAW_DIR, pair_path
from ml_pipeline.visualization.shared.style import save_figure
from ml_pipeline.dataset_status import FIGURE_DIR, update_dataset_status

PLOTS = (
    ("time_series", plot_time_series),
    ("csi_overview", plot_csi_overview),
    ("heatmap", plot_heatmap),
    ("psd", plot_psd),
    ("spectrogram", plot_spectrogram),
    ("motion_energy", plot_motion_energy),
)


def _processed_paths(input_path: Path | None) -> list[Path]:
    """Resolve an optional raw/processed file or directory to processed CSVs."""
    if input_path is None:
        return sorted(PROCESSED_DIR.rglob("*.csv"))
    path = input_path.resolve()
    raw_root = RAW_DIR.resolve()
    if path.is_dir():
        if path == raw_root or raw_root in path.parents:
            processed_dir = PROCESSED_DIR / path.relative_to(raw_root)
            return sorted(processed_dir.rglob("*.csv")) if processed_dir.exists() else []
        return sorted(path.rglob("*.csv"))
    if not path.is_file():
        raise FileNotFoundError(f"Input path does not exist: {path}")
    try:
        relative = path.relative_to(raw_root)
    except ValueError:
        return [path]
    processed = PROCESSED_DIR / relative
    if not processed.is_file():
        raise FileNotFoundError(f"No processed counterpart found for raw capture: {processed}")
    return [processed]


def generate_for_file(
    processed_path: Path,
    output_root: Path | None = None,
    regenerate: bool = False,
    subcarriers: str = "auto",
    count: int = 5,
) -> list[Path]:
    """Generate missing figures, or replace all when regenerate is true."""
    pair = load_pair(processed_path, pair_path(processed_path))
    if pair.warning:
        print(f"Warning: {pair.warning}")
    outputs = []
    for name, build_fn in PLOTS:
        expected = (output_root or FIGURE_DIR) / name / pair.processed.label / f"{processed_path.stem}.png"
        if expected.is_file() and not regenerate:
            print(f"Skipping existing figure: {expected}")
            continue
        if build_fn in (plot_time_series, plot_csi_overview):
            figure = build_fn(pair, subcarriers=subcarriers, count=count)
        else:
            figure = build_fn(pair)
        outputs.append(save_figure(figure, name, pair, output_root))
        plt.close(figure)
    return outputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate all six CSI visualizations for one capture, or all processed captures."
    )
    parser.add_argument(
        "input", nargs="?", type=Path,
        help="Raw/processed CSV or directory; omitted means all files under dataset/processed",
    )
    parser.add_argument("--output-dir", type=Path, help="Figure root (default: docs/generated/figures)")
    parser.add_argument(
        "--regenerate", choices=("y", "n"), default="n",
        help="Regenerate figures even when they already exist (default: n)",
    )
    parser.add_argument(
        "--subcarriers", default="auto",
        help="For time_series and csi_overview: 'auto' spreads across valid SCs, "
        "'variance' selects the most variable, or provide capture SC IDs such as 3,40,51",
    )
    parser.add_argument(
        "--count", type=int, default=5,
        help="Number of SCs selected by auto/variance (default: 5)",
    )
    args = parser.parse_args(argv)
    try:
        paths = _processed_paths(args.input)
    except (FileNotFoundError, ValueError) as exc:
        parser.error(str(exc))
    if not paths:
        parser.error("No processed CSV captures found for the requested input")
    failed = 0
    for path in paths:
        try:
            outputs = generate_for_file(
                path,
                args.output_dir,
                args.regenerate == "y",
                args.subcarriers,
                args.count,
            )
            print(f"Generated {len(outputs)} figures for {path}")
            for output in outputs:
                print(f"  {output}")
        except Exception as exc:
            failed += 1
            print(f"Could not process {path}: {exc}")
    update_dataset_status(figure_root=args.output_dir or FIGURE_DIR)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
