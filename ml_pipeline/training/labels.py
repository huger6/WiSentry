"""Label catalog, marker alignment and window labeling for fall detection."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .config import LABELS_FILE

# Window label values.
POSITIVE = 1     # The window shows a fall.
NEGATIVE = 0     # The window shows no fall.
IGNORE = -1      # Partial or early view of a fall: excluded from training and metrics.


# --------------------------------------------------------------------------------------
# Label catalog (dataset/labels.md)
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class LabelCatalog:
    """Labels from ``dataset/labels.md``: events need markers, states label whole captures."""

    events: tuple[str, ...]
    states: tuple[str, ...]

    def kind(self, label: str) -> str:
        if label in self.events:
            return "event"
        if label in self.states:
            return "state"

        raise KeyError(f"label {label!r} is not listed in dataset/labels.md")

    def is_fall(self, label: str) -> bool:
        # Every fall event is positive, including fall_recovered: stillness after
        # a fall only raises alert severity and never suppresses an alarm.
        return label in self.events and label.startswith("fall_")

    @property
    def fall_labels(self) -> tuple[str, ...]:
        return tuple(label for label in self.events if self.is_fall(label))


def read_label_catalog(path: Path = LABELS_FILE) -> LabelCatalog:
    """Parse the '# Events' and '# Continuous states' sections of labels.md."""
    sections: dict[str, list[str]] = {}
    current = None

    # Every '# Heading' starts a section; non-empty lines below it are label names.
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if line.startswith("#"):
            current = line.lstrip("#").strip().lower()
            sections.setdefault(current, [])
        elif line and current is not None:
            sections[current].append(line)

    events = tuple(sections.get("events", []))
    states = tuple(sections.get("continuous states", []))

    if not events or not states:
        raise ValueError(f"{path} must contain '# Events' and '# Continuous states' sections")

    overlap = set(events) & set(states)
    if overlap:
        raise ValueError(f"labels listed as both event and state: {sorted(overlap)}")

    return LabelCatalog(events, states)


# --------------------------------------------------------------------------------------
# Markers
# --------------------------------------------------------------------------------------

def read_markers(events_path: Path) -> list[int]:
    """Device timestamps (microseconds) of hotkey markers in a collector events file."""
    if not events_path.is_file():
        return []

    markers = []
    with events_path.open("r", newline="", encoding="utf-8-sig") as source:
        for row in csv.DictReader(source):
            stamp = (row.get("device_timestamp_us") or "").strip()
            is_marker = (row.get("event") or "").strip() == "marker"

            # Segment rows (segment_start, ...) also live in this file; keep only markers.
            if not is_marker or not stamp:
                continue

            try:
                markers.append(int(float(stamp)))
            except ValueError:
                continue

    return sorted(markers)


def align_event(energy: np.ndarray, marker_index: int, fs: float,
                before_s: float, after_s: float) -> int | None:
    """Index of the motion-energy peak in [marker - before_s, marker + after_s].

    Markers are usually pressed during or shortly after the movement, but human timing
    varies both ways, so the range covers before and after the press (defaults 2 s / 3 s).
    ``energy`` must be centered (not trailing) so the peak is not delayed.
    """
    lo = max(0, marker_index - int(round(before_s * fs)))
    hi = min(len(energy), marker_index + int(round(after_s * fs)) + 1)

    # The marker lies outside the available signal.
    if hi <= lo:
        return None

    return lo + int(np.argmax(energy[lo:hi]))


# --------------------------------------------------------------------------------------
# Window labels
# --------------------------------------------------------------------------------------

def label_windows(core_starts: np.ndarray, core_length: int, event_samples: np.ndarray,
                  event_is_fall: np.ndarray, fs: float, positive_after_start_s: float,
                  positive_before_end_s: float, ignore_before_fall_s: float,
                  ignore_after_fall_s: float) -> tuple[np.ndarray, np.ndarray]:
    """Label windows ``[start, start + core_length)`` against events in the same segment.

    Returns ``(labels, hard)``:
      - a fall in the window's central zone      -> POSITIVE
      - a fall elsewhere inside the window       -> IGNORE (partial view)
      - a fall less than ``ignore_before_fall_s``
        after the window's end                   -> IGNORE (the descent precedes the impact peak)
      - a fall less than ``ignore_after_fall_s``
        before the window's start                -> IGNORE (the end of the fall follows the peak)
      - everything else                          -> NEGATIVE
    ``hard`` marks negatives that contain a non-fall event (confounders such as
    sit_abrupt), which training samples more often.
    """
    starts = np.asarray(core_starts, dtype=np.int64)
    labels = np.full(starts.shape, NEGATIVE, dtype=np.int8)
    hard = np.zeros(starts.shape, dtype=bool)

    # Central zone: the event must be at least `lead` samples after the window start
    # and at least `tail` samples before its end.
    lead = int(round(positive_after_start_s * fs))
    tail = int(round(positive_before_end_s * fs))
    before = int(round(ignore_before_fall_s * fs))
    after = int(round(ignore_after_fall_s * fs))

    samples = np.asarray(event_samples, dtype=np.int64)
    falls = np.asarray(event_is_fall, dtype=bool)

    # Vectorized over windows; the loop only runs over the (few) events.
    for sample, is_fall in zip(samples, falls):
        inside = (sample >= starts) & (sample < starts + core_length)
        central = (sample >= starts + lead) & (sample <= starts + core_length - tail)

        if is_fall:
            labels[central] = POSITIVE
            # Partial views, and windows ending just before or starting just after the impact
            # peak, are ignored. Never downgrade a window already made positive by another fall.
            ends_before = (sample >= starts + core_length) & (sample < starts + core_length + before)
            starts_after = (sample < starts) & (sample > starts - after)
            labels[(inside | ends_before | starts_after) & ~central & (labels != POSITIVE)] = IGNORE
        else:
            hard |= inside

    # Only negatives can be hard negatives.
    hard &= labels == NEGATIVE

    return labels, hard
