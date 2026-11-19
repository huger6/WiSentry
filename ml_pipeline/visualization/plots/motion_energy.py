"""Trailing rolling variance as a candidate motion-energy feature."""
import warnings

import numpy as np
import matplotlib.pyplot as plt
from ml_pipeline.visualization.shared.analysis import rolling_variance
from ml_pipeline.visualization.shared.data import CapturePair
from ml_pipeline.visualization.shared.style import mark_events, title
from ml_pipeline.visualization.shared.time_axis import marker_time_s, time_axis_s

FLOOR = 1e-12        # Smallest value drawn on the log axis.
LOG_PADDING = 1.25   # Multiplicative margin above the highest and below the lowest drawn value.


def plot_motion_energy(pair:CapturePair,window_seconds=1.0,k=5.0,mark=None)->plt.Figure:
    fig,ax=plt.subplots(figsize=(11,5)); series=[]
    for cap,name in ((pair.raw,"Raw reference"),(pair.processed,"Processed")):
        if cap is None: continue
        window=max(1,round(window_seconds*cap.fs))
        v=rolling_variance(cap.signal,window); t=time_axis_s(cap.timestamps)
        valid=np.arange(len(v))>=window-1
        ax.plot(t[valid],np.maximum(v[valid],FLOOR),label=name,alpha=.75); series.append((cap,v,t,name,valid))
    cap,v,t,_,valid=next(s for s in series if s[0] is pair.processed)
    values=v[valid]
    med=float(np.median(values)); mad=float(np.median(np.abs(values-med))); threshold=med+k*1.4826*mad
    ax.axhline(max(med,FLOOR),ls="--",label="Processed median baseline"); ax.axhline(max(threshold,FLOOR),ls=":",label=f"Exploratory median + {k:g}×MAD")
    for mark_s in mark or []: ax.axvline(mark_s,color="black",ls="--",alpha=.6)
    mark_events([ax], pair)

    # The y range covers everything drawn (both curves and both reference lines), so
    # no curve or line is ever cut off at the top or bottom of the plot.
    drawn=np.concatenate([np.maximum(s[1][s[4]],FLOOR) for s in series]+[np.maximum([med,threshold],FLOOR)])
    drawn=drawn[np.isfinite(drawn)]
    if drawn.size:
        ax.set_ylim(float(drawn.min())/LOG_PADDING,float(drawn.max())*LOG_PADDING)
    ax.set_yscale("log"); ax.set_xlabel("Time (s)"); ax.set_ylabel("Trailing variance (log scale)"); ax.set_title(title(pair)+" | candidate wake-on-motion feature")

    # Fix the x range to the plotted data, so vertical lines outside it cannot stretch the axis.
    times=np.concatenate([s[2][s[4]] for s in series])
    if times.size:
        ax.set_xlim(float(times.min()),float(times.max()))
    if pair.raw is not None and pair.raw.ping_timeout_times is not None:
        skipped=0
        for event in pair.raw.ping_timeout_times:
            seconds=marker_time_s(event * 1_000_000, pair.raw.timestamps[0])
            if times.size and not times.min()<=seconds<=times.max():
                skipped+=1; continue
            ax.axvline(seconds,color="tab:red",lw=.7,alpha=.7)
        if skipped:
            warnings.warn(f"{pair.processed.path.name}: {skipped} ping timeout(s) fall outside the plotted segment and are not drawn.", RuntimeWarning)
    ax.legend(); fig.tight_layout(); return fig
