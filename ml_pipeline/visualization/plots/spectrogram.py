"""Mean-across-channel time-frequency power spectrograms."""
import numpy as np
import matplotlib.pyplot as plt
from scipy import signal
from ml_pipeline.preprocessing.config import MOVEMENT
from ml_pipeline.visualization.shared.data import CapturePair
from ml_pipeline.visualization.shared.style import mark_events, title
def plot_spectrogram(pair:CapturePair,window_seconds=2.0,overlap=.75,fmax=20.0)->plt.Figure:
    """Plot spectrograms with segment fs; scipy assumes uniformly sampled data."""
    if not 0<=overlap<1: raise ValueError("overlap must be in [0, 1)")
    caps=[c for c in (pair.raw,pair.processed) if c is not None]; nrows=len(caps)
    specs=[]
    for cap in caps:
        n=max(2,min(len(cap.signal),round(window_seconds*cap.fs))); f,t,p=signal.spectrogram(cap.signal,fs=cap.fs,nperseg=n,noverlap=min(n-1,round(n*overlap)),axis=0,mode="psd")
        specs.append((cap,f,t,10*np.log10(np.maximum(np.mean(p,axis=1),1e-15))))
    lim=np.percentile(np.concatenate([v.ravel() for _,_,_,v in specs]),[5,99.5])
    fig=plt.figure(figsize=(11,4*nrows+.5),layout="constrained")
    grid=fig.add_gridspec(nrows,2,width_ratios=[1,.045])
    axes=np.asarray([[fig.add_subplot(grid[r,0])] for r in range(nrows)])
    cax=fig.add_subplot(grid[:,1])
    for ax,(cap,f,t,v) in zip(axes[:,0],specs):
        sel=f<=min(fmax,cap.fs/2); mesh=ax.pcolormesh(t,f[sel],v[sel],shading="auto",vmin=lim[0],vmax=lim[1]); ax.set_ylabel("Frequency (Hz)"); ax.set_title("Processed" if cap is pair.processed else "Raw")
        ax.axhline(MOVEMENT.band.low_hz,color="white",ls="--"); ax.axhline(MOVEMENT.band.high_hz,color="white",ls="--")
    axes[-1,0].set_xlabel("Time (s)"); mark_events(axes[:, 0], pair); fig.colorbar(mesh,cax=cax,label="Power (dB)"); fig.suptitle(title(pair)); return fig
