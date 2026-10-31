"""Trailing rolling variance as a candidate motion-energy feature."""
import numpy as np
import matplotlib.pyplot as plt
from ml_pipeline.visualization.shared.analysis import rolling_variance
from ml_pipeline.visualization.shared.data import CapturePair
from ml_pipeline.visualization.shared.style import title
def plot_motion_energy(pair:CapturePair,window_seconds=1.0,k=5.0,mark=None)->plt.Figure:
    fig,ax=plt.subplots(figsize=(11,5)); series=[]
    for cap,name in ((pair.raw,"Raw reference"),(pair.processed,"Processed")):
        if cap is None: continue
        v=rolling_variance(cap.signal,max(1,round(window_seconds*cap.fs))); t=np.arange(len(v))/cap.fs
        ax.plot(t,np.maximum(v,1e-12),label=name,alpha=.75); series.append((cap,v,t,name))
    cap,v,t,_=next(s for s in series if s[0] is pair.processed)
    med=float(np.median(v)); mad=float(np.median(np.abs(v-med))); threshold=med+k*1.4826*mad
    ax.axhline(max(med,1e-12),ls="--",label="Processed median baseline"); ax.axhline(max(threshold,1e-12),ls=":",label=f"Exploratory median + {k:g}×MAD")
    for mark_s in mark or []: ax.axvline(mark_s,color="black",ls="--",alpha=.6)
    ax.set_yscale("log"); ax.set_xlabel("Time (s)"); ax.set_ylabel("Trailing variance (log scale)"); ax.set_title(title(pair)+" | candidate wake-on-motion feature"); ax.legend(); fig.tight_layout(); return fig
