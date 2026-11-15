"""Side-by-side robustly scaled CSI heatmaps."""
import numpy as np
import matplotlib.pyplot as plt
from ml_pipeline.visualization.shared.data import CapturePair
from ml_pipeline.visualization.shared.style import mark_events, title
from ml_pipeline.visualization.shared.time_axis import time_extent_s
def plot_heatmap(pair: CapturePair, processed_percentiles: bool = False) -> plt.Figure:
    mats=[pair.processed.signal]; names=["Processed"]
    if pair.raw is not None: mats.insert(0,pair.raw.signal); names.insert(0,"Raw")
    centered=[m-m.mean(axis=0,keepdims=True) for m in mats]
    shared_lim=float(np.percentile(np.abs(np.concatenate([m.ravel() for m in centered])),99)) or 1
    processed_lim=float(np.percentile(np.abs(centered[-1]),99)) or 1
    lims=[processed_lim if processed_percentiles and name=="Processed" else shared_lim for name in names]
    fig=plt.figure(figsize=(7*len(mats)+.5,5),layout="constrained")
    grid=fig.add_gridspec(1,len(mats)+1,width_ratios=[1]*len(mats)+[.045])
    axes=[fig.add_subplot(grid[0,i]) for i in range(len(mats))]
    cax=fig.add_subplot(grid[0,-1])
    for ax,m,name,lim in zip(axes,centered,names,lims):
        timestamps = pair.processed.timestamps if name == "Processed" or pair.raw is None else pair.raw.timestamps
        im=ax.imshow(m.T,aspect="auto",origin="lower",cmap="RdBu_r",vmin=-lim,vmax=lim,extent=(*time_extent_s(timestamps),-.5,m.shape[1]-.5))
        ax.set_title(name); ax.set_xlabel("Time (s)"); ax.set_ylabel("Subcarrier index")
    mark_events(axes, pair)
    fig.colorbar(im,cax=cax,label="Mean-removed amplitude"); fig.suptitle(title(pair)); return fig
