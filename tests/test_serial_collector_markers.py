"""Event markers of serial_collector.py: the global function key on Windows, Enter elsewhere."""
import io

from ml_pipeline.data_collection import serial_collector
from ml_pipeline.data_collection.serial_collector import (GlobalHotkey, TerminalMarker, event_markers,
                                                          marker_hint)


def test_each_line_typed_in_the_terminal_is_one_marker():
    marker = TerminalMarker(io.StringIO('\n\n\n')).start()
    marker._thread.join(timeout=1)
    presses = marker.drain()
    assert len(presses) == 3
    assert presses == sorted(presses) and all(press.tzinfo is not None for press in presses)
    assert marker.drain() == []


def test_the_platform_picks_the_marker_source(monkeypatch):
    # GlobalHotkey uses the Windows API: on macOS it hung the collector after the countdown.
    monkeypatch.setattr(serial_collector.sys, 'platform', 'darwin')
    assert isinstance(event_markers('F9'), TerminalMarker)
    assert marker_hint('F9') == 'Press Enter in this terminal'
    monkeypatch.setattr(serial_collector.sys, 'platform', 'win32')
    assert isinstance(event_markers('F9'), GlobalHotkey)
    assert marker_hint('F9') == 'Press global F9'
