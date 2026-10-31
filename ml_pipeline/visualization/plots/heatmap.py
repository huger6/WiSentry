"""Side-by-side robustly scaled CSI heatmaps."""
import numpy as np
import matplotlib.pyplot as plt
from ml_pipeline.visualization.shared.data import CapturePair
from ml_pipeline.visualization.shared.style import title
def plot_heatmap(pair: CapturePair) -> plt.Figure:
    mats=[pair.processed.signal]; names=["Processed"]
    if pair.raw is not None: mats.insert(0,pair.raw.signal); names.insert(0,"Raw")
    centered=[m-m.mean(axis=0,keepdims=True) for m in mats]
    lim=float(np.percentile(np.abs(np.concatenate([m.ravel() for m in centered])),99)) or 1
    fig,axes=plt.subplots(1,len(mats),figsize=(7*len(mats),5),squeeze=False)
    for ax,m,name in zip(axes[0],centered,names):
        im=ax.imshow(m.T,aspect="auto",origin="lower",cmap="RdBu_r",vmin=-lim,vmax=lim,extent=(0,(m.shape[0]-1)/pair.processed.fs,-.5,m.shape[1]-.5))
        ax.set_title(name); ax.set_xlabel("Time (s)"); ax.set_ylabel("Subcarrier index")
    fig.colorbar(im,ax=list(axes[0]),label="Mean-removed amplitude",shrink=.9); fig.suptitle(title(pair)); fig.subplots_adjust(top=.86); return fig
