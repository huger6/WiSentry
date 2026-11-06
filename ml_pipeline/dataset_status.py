"""Maintain a Markdown inventory of collected CSI captures and pipeline state."""
from __future__ import annotations

from pathlib import Path

from ml_pipeline.visualization.shared.discovery import (
    PROCESSED_DIR,
    RAW_DIR,
)

PROJECT_DIR = Path(__file__).resolve().parents[1]
STATUS_FILE = PROJECT_DIR / "dataset" / "status.md"
FIGURE_DIR = PROJECT_DIR / "docs" / "generated" / "figures"
PLOT_NAMES = ("time_series", "csi_overview", "heatmap", "psd", "spectrogram", "motion_energy")


def update_dataset_status(
    raw_root: Path = RAW_DIR,
    processed_root: Path = PROCESSED_DIR,
    figure_root: Path = FIGURE_DIR,
    status_file: Path = STATUS_FILE,
) -> Path:
    """Rewrite the inventory from captures and their current output files."""
    raw_root = raw_root.resolve()
    processed_root = processed_root.resolve()
    figure_root = figure_root.resolve()
    captures = sorted(
        path for path in raw_root.rglob("*.csv")
        if not path.name.endswith((".stats.csv", ".events.csv"))
    ) if raw_root.exists() else []

    rows = []
    for raw in captures:
        relative = raw.relative_to(raw_root)
        processed = processed_root / relative
        figures = [
            figure_root / plot / relative.parent.name / f"{raw.stem}.png"
            for plot in PLOT_NAMES
        ]
        visualized = all(path.is_file() for path in figures)
        rows.append(
            f"| `{relative.as_posix()}` | Yes | {'Yes' if processed.is_file() else 'No'} | "
            f"{'Yes' if visualized else 'No'} |"
        )

    table = "\n".join(rows) if rows else "| _No CSV captures found yet._ | No | No | No |"
    status_file.parent.mkdir(parents=True, exist_ok=True)
    status_file.write_text(
        "# Dataset Status\n\n"
        "Inventory of captures found in `dataset/raw/` and the status of their "
        "corresponding files in later pipeline stages.\n\n"
        "| Collected dataset | Collected | Preprocessing | Visualization |\n"
        "|---|---|---|---|\n"
        f"{table}\n",
        encoding="utf-8",
    )
    return status_file
