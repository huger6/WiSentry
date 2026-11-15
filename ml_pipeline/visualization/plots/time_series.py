"""Compare selected channel traces in raw and processed captures."""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from ml_pipeline.visualization.shared.data import CapturePair
from ml_pipeline.visualization.shared.style import mark_events, title
from ml_pipeline.visualization.shared.subcarriers import columns_for, select_subcarriers
from ml_pipeline.visualization.shared.time_axis import time_axis_s


def plot_time_series(
    pair: CapturePair,
    subcarriers: str = "auto",
    count: int = 5,
) -> plt.Figure:
    """Plot selected processed SCs and their ID-matched raw traces, if present."""
    processed = pair.processed
    x = processed.signal
    selected = select_subcarriers(processed.subcarrier_indices, x, subcarriers, count)
    raw_columns = None
    if pair.raw is not None:
        raw_columns = columns_for(
            processed.subcarrier_indices,
            pair.raw.subcarrier_indices,
            selected,
        )

    fig, axes = plt.subplots(
        len(selected), 1,
        sharex=True,
        figsize=(11, max(3, 2.2 * len(selected))),
        squeeze=False,
    )
    t = time_axis_s(processed.timestamps)
    for i, (ax, column) in enumerate(zip(axes[:, 0], selected, strict=True)):
        if pair.raw is not None and raw_columns is not None:
            raw_column = raw_columns[i]
            raw_values = pair.raw.signal[:, raw_column]
            ax.plot(t, raw_values - np.mean(raw_values), label="Raw", alpha=0.7, lw=0.8)
        ax.plot(t, x[:, column], label="Processed", lw=0.9)
        ax.set_ylabel(f"SC {processed.subcarrier_indices[column]}\nAmplitude")
        ax.legend(loc="upper right")

    axes[-1, 0].set_xlabel("Time (s)")
    mark_events(axes[:, 0], pair)
    fig.suptitle(title(pair))
    fig.tight_layout()
    return fig
