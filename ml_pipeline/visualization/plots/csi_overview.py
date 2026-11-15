"""Overview of robust CSI variation across time and subcarriers."""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from ml_pipeline.visualization.shared.analysis import robust_zscore
from ml_pipeline.visualization.shared.data import CapturePair
from ml_pipeline.visualization.shared.style import mark_events, title
from ml_pipeline.visualization.shared.subcarriers import select_subcarriers
from ml_pipeline.visualization.shared.time_axis import time_axis_s, time_extent_s


def plot_csi_overview(
    pair: CapturePair,
    subcarriers: str = "auto",
    count: int = 5,
    k: float = 8.0,
) -> plt.Figure:
    """Show a robust heatmap, selected traces, and cross-SC aggregate range."""
    capture = pair.processed
    x = capture.signal
    sc_ids = capture.subcarrier_indices
    valid_columns = select_subcarriers(sc_ids, x, "auto", count=x.shape[1])
    valid_signal = x[:, valid_columns]
    valid_ids = sc_ids[valid_columns]
    selected = select_subcarriers(sc_ids, x, subcarriers, count)
    t = time_axis_s(capture.timestamps)

    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(12, 10))
    heatmap = robust_zscore(valid_signal, axis=0)
    image = axes[0].imshow(
        heatmap.T,
        origin="lower",
        aspect="auto",
        interpolation="nearest",
        extent=(*time_extent_s(capture.timestamps),
                -0.5, valid_signal.shape[1] - 0.5),
        vmin=-k,
        vmax=k,
        cmap="coolwarm",
    )
    tick_step = max(1, int(np.ceil(valid_ids.size / 12)))
    heatmap_ticks = np.arange(0, valid_ids.size, tick_step)
    axes[0].set_yticks(heatmap_ticks, labels=valid_ids[heatmap_ticks])
    axes[0].set_ylabel("Subcarrier")
    axes[0].set_title("Robust z-score")
    fig.colorbar(image, ax=axes[0], label="Robust z-score")

    for column in selected:
        axes[1].plot(t, x[:, column], lw=0.8, label=f"SC {sc_ids[column]}")
    axes[1].set_ylabel("Amplitude")
    axes[1].set_title(f"Selected subcarriers ({len(selected)})")
    axes[1].legend(loc="upper right", ncol=min(5, len(selected)))

    median = np.median(valid_signal, axis=1)
    lower, upper = np.percentile(valid_signal, (10, 90), axis=1)
    axes[2].plot(t, median, color="black", lw=0.9, label="Median")
    axes[2].fill_between(t, lower, upper, alpha=0.25, label="10–90%")
    axes[2].set_ylabel("Amplitude")
    axes[2].set_xlabel("Time (s)")
    axes[2].set_title("Aggregate across valid subcarriers")
    axes[2].legend(loc="upper right")
    mark_events(axes, pair)

    fig.suptitle(title(pair))
    fig.tight_layout()
    return fig
