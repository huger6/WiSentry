from pathlib import Path
import numpy as np
import pytest
from ml_pipeline.visualization.shared.analysis import (
    median_psd,
    robust_zscore,
    rolling_variance,
    spike_coverage,
    spike_times,
)
from ml_pipeline.visualization.shared.data import Capture, CapturePair, load_pair
from ml_pipeline.visualization.shared.subcarriers import columns_for, select_subcarriers
from ml_pipeline.visualization.shared.time_axis import marker_time_s, time_axis_s
from ml_pipeline.visualization.generate import PLOTS, _processed_paths

def pair(tmp_path):
    fs=100.; t=np.arange(500)/fs; x=np.column_stack([np.sin(2*np.pi*2*t),np.sin(2*np.pi*4*t)])
    p=tmp_path/"sample.csv"; cap=Capture(p,"fall",[str(round(v*1_000_000)) for v in t],x,np.arange(2),fs)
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

def test_subcarrier_selection_and_mapping():
    ids=np.array([3, 10, 20, 40, 51])
    x=np.column_stack([np.arange(10)*scale for scale in (1, 0, 2, 3, 4)])
    assert select_subcarriers(ids, x, "auto", count=3).tolist()==[0, 2, 4]
    assert select_subcarriers(ids, x, "variance", count=2).tolist()==[3, 4]
    assert select_subcarriers(ids, x, "3,40,51").tolist()==[0, 3, 4]
    with pytest.raises(ValueError, match=r"\[90\]"):
        select_subcarriers(ids, x, "3,90")
    assert columns_for(np.array([3, 40, 51]), np.array([51, 3, 40]), np.array([0, 1, 2])).tolist()==[1, 2, 0]

def test_robust_diagnostics():
    x=np.column_stack([np.arange(101, dtype=float), np.arange(101)*0.5, np.zeros(101)])
    x[50, 0]=-1000
    z=robust_zscore(x)
    assert np.all(z[:, 2] == 0)
    assert spike_coverage(x, k=8)[50] == pytest.approx(0.5)

    t=np.arange(101, dtype=float)/10
    trace=np.sin(t/2)
    trace[[20, 80]]=-20
    found, intervals=spike_times(t, trace, k=8, min_gap_s=0.3)
    assert found.tolist()==pytest.approx([2.0, 8.0])
    assert intervals.tolist()==pytest.approx([6.0])

def test_discovery(tmp_path):
    processed=tmp_path/"processed"/"fall"; processed.mkdir(parents=True)
    capture=processed/"a.csv"; capture.touch()
    assert _processed_paths(processed)==[capture]


def test_device_time_axis_and_marker_inside_or_outside_segment():
    timestamps = [1_000_000, 1_010_000, 1_030_000]
    assert time_axis_s(timestamps).tolist() == pytest.approx([0, .01, .03])
    assert marker_time_s(1_020_000, timestamps[0]) == pytest.approx(.02)
    assert marker_time_s(1_100_000, timestamps[0]) == pytest.approx(.1)


def test_out_of_segment_marker_warns_and_is_not_loaded(tmp_path):
    raw = tmp_path / "capture.csv"
    processed = tmp_path / "processed.csv"
    raw.write_text(
        "CSI,100000,1,2,0\nCSI,110000,1,2,0\nCSI,120000,1,2,0\n"
        "CSI,220000,1,2,0\nCSI,230000,1,2,0\nCSI,240000,1,2,0\nCSI,250000,1,2,0\n",
        encoding="utf-8",
    )
    processed.write_text(
        "CSI,timestamp,channel,subcarrier_0\n"
        "CSI,100000,1,1\nCSI,110000,1,1\nCSI,120000,1,1\n"
        "CSI,220000,1,1\nCSI,230000,1,1\nCSI,240000,1,1\nCSI,250000,1,1\n",
        encoding="utf-8",
    )
    events = tmp_path / "capture.events.csv"
    events.write_text("host_time,device_timestamp_us,event,segment\n2026-01-01T00:00:00,120000,marker,\n", encoding="utf-8")
    with pytest.warns(RuntimeWarning, match="outside the selected capture segment"):
        pair = load_pair(processed, raw)
    assert pair.events == []
