"""Shared plot labels, styling, and file output."""
from __future__ import annotations

import warnings

def mark_events(axes, pair):
    """Mark logged event times on one or more time-domain axes."""
    events = pair.events or []
    # The loader already drops markers outside the selected segment; a negative time
    # here means the time axis itself is wrong, so say so instead of hiding the marker.
    for seconds, name in events:
        if seconds < 0:
            warnings.warn(f"{pair.processed.path.name}: event {name!r} at {seconds:.3f} s is before the "
                          "capture start and is not drawn.", RuntimeWarning)
    for ax in axes:
        for index, (seconds, name) in enumerate(events):
            if seconds < 0:
                continue
            ax.axvline(seconds, color="tab:red", ls="--", lw=1.2, alpha=0.85)
            if ax is axes[0]:
                ax.text(seconds, 0.99 - 0.07 * (index % 4), name,
                        transform=ax.get_xaxis_transform(), rotation=90,
                        va="top", ha="right", color="darkred", fontsize=8)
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

