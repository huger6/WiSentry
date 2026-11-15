"""Trailing rolling variance as a candidate motion-energy feature."""
import numpy as np
import matplotlib.pyplot as plt
from ml_pipeline.visualization.shared.analysis import rolling_variance
from ml_pipeline.visualization.shared.data import CapturePair
from ml_pipeline.visualization.shared.style import mark_events, title
from ml_pipeline.visualization.shared.time_axis import marker_time_s, time_axis_s
def plot_motion_energy(pair:CapturePair,window_seconds=1.0,k=5.0,mark=None)->plt.Figure:
    fig,ax=plt.subplots(figsize=(11,5)); series=[]
    for cap,name in ((pair.raw,"Raw reference"),(pair.processed,"Processed")):
        if cap is None: continue
        window=max(1,round(window_seconds*cap.fs))
        v=rolling_variance(cap.signal,window); t=time_axis_s(cap.timestamps)
        valid=np.arange(len(v))>=window-1
        ax.plot(t[valid],np.maximum(v[valid],1e-12),label=name,alpha=.75); series.append((cap,v,t,name,valid))
    cap,v,t,_,valid=next(s for s in series if s[0] is pair.processed)
    values=v[valid]
    med=float(np.median(values)); mad=float(np.median(np.abs(values-med))); threshold=med+k*1.4826*mad
    ax.axhline(max(med,1e-12),ls="--",label="Processed median baseline"); ax.axhline(max(threshold,1e-12),ls=":",label=f"Exploratory median + {k:g}×MAD")
    for mark_s in mark or []: ax.axvline(mark_s,color="black",ls="--",alpha=.6)
    mark_events([ax], pair)
    positive=values[np.isfinite(values)&(values>0)]
    if positive.size:
        low,high=np.percentile(positive,[5,99.5])
        low=max(float(low),float(np.min(positive)))
        high=max(float(high),low*10)
        ax.set_ylim(low/1.5,high*1.5)
    ax.set_yscale("log"); ax.set_xlabel("Time (s)"); ax.set_ylabel("Trailing variance (log scale)"); ax.set_title(title(pair)+" | candidate wake-on-motion feature")
    if pair.raw is not None and pair.raw.ping_timeout_times is not None:
        for event in pair.raw.ping_timeout_times:
            ax.axvline(marker_time_s(event * 1_000_000, pair.raw.timestamps[0]),color="tab:red",lw=.7,alpha=.7)
    ax.legend(); fig.tight_layout(); return fig
