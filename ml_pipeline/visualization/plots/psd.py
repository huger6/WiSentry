"""Median Welch PSD; Welch uses segment fs and assumes uniform sample spacing."""
import numpy as np
import matplotlib.pyplot as plt
from ml_pipeline.preprocessing.config import MOVEMENT
from ml_pipeline.visualization.shared.analysis import median_psd
from ml_pipeline.visualization.shared.data import CapturePair
from ml_pipeline.visualization.shared.style import title
def plot_psd(pair: CapturePair,fmin=0.0,fmax=50.0,nperseg_seconds=10.0)->plt.Figure:
    fig,ax=plt.subplots(figsize=(10,5));
    for cap,name in ((pair.raw,"Raw"),(pair.processed,"Processed")):
        if cap is None: continue
        f,med,q1,q3=median_psd(cap.signal,cap.fs,max(2,round(nperseg_seconds*cap.fs)))
        sel=(f>=fmin)&(f<=min(fmax,cap.fs/2)); ax.plot(f[sel],med[sel],label=name); ax.fill_between(f[sel],q1[sel],q3[sel],alpha=.2)
    ax.set_yscale("log"); ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("Power spectral density"); ax.set_xlim(fmin,min(fmax,pair.processed.fs/2))
    ax.axvspan(MOVEMENT.band.low_hz,MOVEMENT.band.high_hz,color="gray",alpha=.15,label="Configured filter band")
    ax.axvline(MOVEMENT.band.low_hz,color="gray",ls="--"); ax.axvline(MOVEMENT.band.high_hz,color="gray",ls="--")
    ax.set_title(title(pair)); ax.legend(); fig.tight_layout(); return fig
