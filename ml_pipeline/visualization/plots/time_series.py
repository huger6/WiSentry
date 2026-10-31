"""Compare selected channel traces in raw and processed captures."""
import numpy as np
import matplotlib.pyplot as plt
from ml_pipeline.visualization.shared.data import CapturePair
from ml_pipeline.visualization.shared.style import title

def plot_time_series(pair: CapturePair, subcarriers: str="auto") -> plt.Figure:
    x=pair.processed.signal; n=x.shape[1]
    if subcarriers=="auto":
        ids=np.argsort(np.var(x,axis=0))[-min(4,n):]; ids=np.sort(ids)
    else:
        ids=np.asarray([int(v.strip()) for v in subcarriers.split(",")],dtype=int)
        if np.any(ids<0) or np.any(ids>=n): raise ValueError(f"Subcarrier indices must be in 0..{n-1}")
    fig,axes=plt.subplots(len(ids),1,sharex=True,figsize=(11,max(3,2.2*len(ids))),squeeze=False)
    t=np.arange(len(x))/pair.processed.fs
    for ax,idx in zip(axes[:,0],ids):
        if pair.raw is not None: ax.plot(t,pair.raw.signal[:,idx]-np.mean(pair.raw.signal[:,idx]),label="Raw",alpha=.7,lw=.8)
        ax.plot(t,x[:,idx],label="Processed",lw=.9)
        ax.set_ylabel(f"SC {pair.processed.subcarrier_indices[idx]}\nAmplitude")
        ax.legend(loc="upper right")
    axes[-1,0].set_xlabel("Time (s)"); fig.suptitle(title(pair)); fig.tight_layout(); return fig

