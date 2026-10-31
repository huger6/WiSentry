"""Shared plot labels, styling, and file output."""
from __future__ import annotations
from pathlib import Path
import matplotlib.pyplot as plt
from ml_pipeline.preprocessing.config import MOVEMENT
from ml_pipeline.visualization.shared.data import CapturePair

def title(pair: CapturePair, fs: float | None = None) -> str:
    cap=pair.processed
    return f"{cap.label} | {cap.path.name} | fs={fs or cap.fs:.3g} Hz | band={MOVEMENT.band.low_hz:g}–{MOVEMENT.band.high_hz:g} Hz"

def save_figure(figure: plt.Figure, plot_name: str, pair: CapturePair, output_root: Path | None = None) -> Path:
    root=output_root or Path(__file__).resolve().parents[3] / "docs" / "generated" / "figures"
    target=root / plot_name / pair.processed.label / f"{pair.processed.path.stem}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target, dpi=130, bbox_inches="tight")
    return target

