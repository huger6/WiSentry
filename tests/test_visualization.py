from pathlib import Path
import numpy as np
import pytest
from ml_pipeline.visualization.shared.analysis import median_psd, rolling_variance
from ml_pipeline.visualization.shared.data import Capture, CapturePair
from ml_pipeline.visualization.generate import PLOTS, _processed_paths

def pair(tmp_path):
    fs=100.; t=np.arange(500)/fs; x=np.column_stack([np.sin(2*np.pi*2*t),np.sin(2*np.pi*4*t)])
    p=tmp_path/"sample.csv"; cap=Capture(p,"fall",[str(v) for v in t],x,np.arange(2),fs)
    raw=Capture(p,"fall",cap.timestamps,x.copy(),np.arange(2),fs)
    return CapturePair(cap,raw)

def test_each_plot_returns_figure(tmp_path):
    import matplotlib.pyplot as plt
    p=pair(tmp_path)
    for _name, build_fn in PLOTS:
        options={"subcarriers":"0,1"} if build_fn.__name__=="plot_time_series" else {}
        fig=build_fn(p,**options)
        assert isinstance(fig,plt.Figure)
        plt.close(fig)

def test_rolling_variance_constant():
    assert np.allclose(rolling_variance(np.ones((10,3)),4),0)

def test_median_psd_peak():
    fs=100.; t=np.arange(1000)/fs; x=np.column_stack([np.sin(2*np.pi*5*t)]*3)
    f,p,_,_=median_psd(x,fs,500)
    assert f[np.argmax(p)]==pytest.approx(5,abs=.2)

def test_discovery(tmp_path):
    processed=tmp_path/"processed"/"fall"; processed.mkdir(parents=True)
    capture=processed/"a.csv"; capture.touch()
    assert _processed_paths(processed)==[capture]
