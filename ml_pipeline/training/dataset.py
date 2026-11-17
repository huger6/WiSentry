"""Build the training cache from raw captures and index fixed-length windows.

Pipeline for every capture:

    raw CSV
      -> parsed cache (all subcarriers; reused across configurations)
      -> one global subcarrier mask (same columns in every capture)
      -> every timestamp segment (not only the longest)
      -> uniform grid (target_fs)
      -> Hampel + causal band-pass
      -> transient trim
      -> optional causal RMS normalization
      -> processed cache (float16), keyed by the dataset configuration and the mask
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np

from ml_pipeline.preprocessing import filters
from ml_pipeline.preprocessing.sampling import estimate_sampling, gap_threshold_us, timestamp_us
from ml_pipeline.shared.csi_reader import read_csi_capture
from ml_pipeline.shared.signal import trailing_variance

from .config import CACHE_DIR, LABELS_FILE, RAW_DIR, DatasetConfig, ModelConfig, WindowConfig, config_hash
from .labels import LabelCatalog, align_event, label_windows, read_label_catalog, read_markers

# Bump these to invalidate old cache entries after a format or processing change.
PARSED_VERSION = 1
PROCESSED_VERSION = 1

# Collector file names start with "test<generation>_".
GENERATION = re.compile(r"^test(\d+)_")


# --------------------------------------------------------------------------------------
# Data structures
# --------------------------------------------------------------------------------------

@dataclass
class Event:
    """One marked event (fall or confounder) inside a capture."""

    sample: int          # Index into the capture's processed signal.
    time_us: float       # Device time of the aligned event.
    marker_us: int       # Device time of the hotkey press.
    offset_s: float      # Marker press minus aligned event (negative: pressed early).
    label: str
    is_fall: bool


@dataclass
class CaptureData:
    """One processed capture: the signal on the uniform grid plus its metadata."""

    stem: str
    label: str
    kind: str                       # "event" or "state".
    path: str                       # Raw CSV path relative to the raw dataset directory.
    signal: np.ndarray              # (samples, channels) float16 on the uniform grid.
    seg_bounds: np.ndarray          # (segments, 2) [start, end) into ``signal``.
    seg_t0_us: np.ndarray           # (segments,) device time of each segment's first sample.
    fs: float
    events: list[Event] = field(default_factory=list)
    room: str | None = None
    person: str | None = None
    generation: int | None = None
    sha1: str = ""
    measured_fs: float | None = None

    @property
    def duration_s(self) -> float:
        return float(self.signal.shape[0] / self.fs)

    def time_us(self, sample: np.ndarray | int) -> np.ndarray:
        """Device time of signal indices (segment-aware: gaps between segments are kept)."""
        index = np.asarray(sample, dtype=np.int64)

        # Which segment each index belongs to, then its offset from that segment's start.
        segment = np.searchsorted(self.seg_bounds[:, 0], index, side="right") - 1
        offset = index - self.seg_bounds[segment, 0]

        return self.seg_t0_us[segment] + offset * (1e6 / self.fs)


@dataclass
class Dataset:
    """All processed captures sharing one configuration and one subcarrier mask."""

    config: DatasetConfig
    key: str
    subcarriers: list[int]          # Original CSI subcarrier indices kept by the global mask.
    channels: int                   # Model input channels (subcarriers + optional energy channel).
    captures: list[CaptureData]
    excluded: list[dict]
    warnings: list[str]
    cache_dir: Path

    def summary(self) -> dict:
        """Counts, durations and marker statistics printed by ``dataset build``."""
        labels = Counter(capture.label for capture in self.captures)

        durations: Counter[str] = Counter()
        for capture in self.captures:
            durations[capture.label] += capture.duration_s

        events = [event for capture in self.captures for event in capture.events]
        offsets = np.asarray([event.offset_s for event in events])

        marker_offsets = None
        if offsets.size:
            marker_offsets = {
                "median": round(float(np.median(offsets)), 3),
                "p25": round(float(np.percentile(offsets, 25)), 3),
                "p75": round(float(np.percentile(offsets, 75)), 3),
                "min": round(float(offsets.min()), 3),
                "max": round(float(offsets.max()), 3),
            }

        return {
            "key": self.key,
            "captures": len(self.captures),
            "captures_per_label": dict(sorted(labels.items())),
            "minutes_per_label": {k: round(v / 60, 2) for k, v in sorted(durations.items())},
            "events": len(events),
            "fall_events": sum(event.is_fall for event in events),
            "marker_offset_s": marker_offsets,
            "subcarriers": len(self.subcarriers),
            "channels": self.channels,
            "rooms": sorted({c.room for c in self.captures if c.room}),
            "people": sorted({c.person for c in self.captures if c.person}),
            "excluded": self.excluded,
            "warnings": self.warnings,
        }


@dataclass
class ParsedCapture:
    """A raw CSV parsed once: amplitudes for every subcarrier, before any processing."""

    amplitudes: np.ndarray          # (rows, full CSI width) float32.
    timestamps_us: np.ndarray       # (rows,) int64.
    active: np.ndarray              # (full CSI width,) bool: subcarrier is non-null.
    sha1: str


# --------------------------------------------------------------------------------------
# File helpers
# --------------------------------------------------------------------------------------

def discover_captures(raw_dir: Path = RAW_DIR) -> list[Path]:
    """Capture CSVs in ``raw_dir/<label>/``, excluding collector companion files."""
    return sorted(path for path in raw_dir.glob("*/*.csv")
                  if not path.name.endswith((".stats.csv", ".events.csv")))


def _fingerprint(path: Path) -> dict:
    """Cheap change detector (size + modification time) used in cache keys."""
    stat = path.stat()

    return {"size": stat.st_size, "mtime_ns": stat.st_mtime_ns}


def _sha1(path: Path) -> str:
    """Content hash recorded in model cards to identify the exact training files."""
    digest = hashlib.sha1()

    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1 << 20), b""):
            digest.update(chunk)

    return digest.hexdigest()


def _save_npz(target: Path, **arrays) -> None:
    """Write through a temporary file so an interrupted build never leaves a corrupt entry."""
    target.parent.mkdir(parents=True, exist_ok=True)

    temporary = target.with_name(target.stem + ".tmp.npz")
    np.savez(temporary, **arrays)
    temporary.replace(target)


def _session(path: Path) -> dict:
    """Session context (room, person, ...) from the collector's .meta.json, if present."""
    meta = path.parent / "logs" / path.stem / f"{path.stem}.meta.json"

    try:
        session = json.loads(meta.read_text(encoding="utf-8-sig")).get("session") or {}
        return session if isinstance(session, dict) else {}
    except (OSError, ValueError):
        return {}


# --------------------------------------------------------------------------------------
# Parsing (slow; done once per CSV)
# --------------------------------------------------------------------------------------

def load_parsed(path: Path, raw_dir: Path, cache_dir: Path, max_discarded_fraction: float) -> ParsedCapture:
    """Parse a raw CSV once; later calls load the cached arrays while the file is unchanged."""
    target = cache_dir / "parsed" / path.relative_to(raw_dir).with_suffix(".npz")
    key = json.dumps({**_fingerprint(path),
                      "version": PARSED_VERSION,
                      "max_discarded_fraction": max_discarded_fraction}, sort_keys=True)

    # Fast path: a cache entry for this exact file version.
    if target.is_file():
        try:
            with np.load(target, allow_pickle=False) as data:
                if str(data["key"]) == key:
                    return ParsedCapture(data["amplitudes"], data["timestamps_us"],
                                         data["active"], str(data["sha1"]))
        except (OSError, KeyError, ValueError):
            pass  # Unreadable or outdated entry: parse again below.

    # Slow path: parse the CSV, keeping every subcarrier (drop_null=False) so a
    # single mask can be applied to all captures later.
    read = read_csi_capture(path, max_discarded_fraction, drop_null=False)
    parsed = ParsedCapture(
        amplitudes=read.amplitudes.astype(np.float32),
        timestamps_us=np.asarray([timestamp_us(row[1]) for row in read.metadata], dtype=np.int64),
        active=np.asarray(read.active_mask, dtype=bool),
        sha1=_sha1(path),
    )

    _save_npz(target,
              amplitudes=parsed.amplitudes,
              timestamps_us=parsed.timestamps_us,
              active=parsed.active,
              sha1=np.array(parsed.sha1),
              key=np.array(key))

    return parsed


# --------------------------------------------------------------------------------------
# Signal processing
# --------------------------------------------------------------------------------------

def split_segments(timestamps_us: np.ndarray, gap_factor: float) -> list[tuple[int, int]]:
    """Split at forward gaps above ``gap_factor`` x median interval and at clock resets."""
    times = np.asarray(timestamps_us, dtype=np.int64)
    if times.size < 2:
        return []

    steps = np.diff(times)
    positive = steps[steps > 0]
    if positive.size == 0:
        return []

    # A break is a long forward gap or the clock going backwards (device reset).
    threshold = gap_threshold_us(float(np.median(positive)), gap_factor)
    breaks = np.flatnonzero((steps > threshold) | (steps < 0)) + 1

    bounds = np.concatenate([[0], breaks, [times.size]])

    return [(int(a), int(b)) for a, b in zip(bounds[:-1], bounds[1:]) if b - a >= 2]


def resample_uniform(times_us: np.ndarray, values: np.ndarray, fs: float) -> tuple[float, np.ndarray]:
    """Linearly interpolate ``values`` onto a uniform grid starting at the first timestamp.

    Returns ``(t0_us, resampled)``. Small jitter and single missing packets are
    smoothed over; long gaps never reach this function (they split segments first).
    """
    # np.interp needs strictly increasing x values: drop duplicate timestamps.
    keep = np.concatenate([[True], np.diff(times_us) > 0])
    times = times_us[keep].astype(np.float64)
    data = values[keep]

    period = 1e6 / fs
    count = int(np.floor((times[-1] - times[0]) / period)) + 1
    grid = times[0] + np.arange(count) * period

    out = np.empty((count, data.shape[1]), dtype=np.float64)
    for column in range(data.shape[1]):
        out[:, column] = np.interp(grid, times, data[:, column])

    return float(times[0]), out


def trailing_rms_normalize(x: np.ndarray, window: int) -> np.ndarray:
    """Divide by the causal trailing RMS and append log(RMS) as an energy channel.

    Causal (uses only past samples), so it works the same offline and in real time.
    """
    # Mean power across subcarriers per sample, then a trailing mean via cumulative sums.
    power = np.mean(np.asarray(x, dtype=np.float64) ** 2, axis=1)
    cumulative = np.concatenate([[0.0], np.cumsum(power)])

    end = np.arange(1, power.size + 1)
    start = np.maximum(0, end - max(1, window))
    rms = np.sqrt((cumulative[end] - cumulative[start]) / (end - start) + 1e-12)

    return np.concatenate([x / rms[:, None], np.log(rms)[:, None]], axis=1)


def centered_energy(signal: np.ndarray, window: int) -> np.ndarray:
    """Trailing motion energy shifted back by half a window (peak aligned with motion)."""
    trailing = trailing_variance(signal, window)
    index = np.minimum(np.arange(trailing.size) + window // 2, trailing.size - 1)

    return trailing[index]


def _filter_segments(parsed: ParsedCapture, subcarriers: np.ndarray, cfg: DatasetConfig):
    """Resample and filter every usable segment.

    Returns ``(pieces, bounds, t0s, energies)`` where ``pieces`` are the processed
    segments, ``bounds`` their [start, end) in the concatenated signal, ``t0s`` the
    device time of each first sample, and ``energies`` the (pre-normalization) motion
    energy used to align markers.
    """
    fs = cfg.target_fs
    period = 1e6 / fs
    trim = int(round(cfg.transient_s * fs))
    min_samples = int(round(cfg.min_segment_s * fs))
    energy_window = max(1, int(round(cfg.energy_window_s * fs)))
    sos = filters.design_bandpass(cfg.band_config, fs)

    pieces, bounds, t0s, energies = [], [], [], []

    for a, b in split_segments(parsed.timestamps_us, cfg.segment_gap_factor):
        # Uniform grid, keeping only the globally active subcarriers.
        t0, uniform = resample_uniform(parsed.timestamps_us[a:b], parsed.amplitudes[a:b][:, subcarriers], fs)
        if uniform.shape[0] < trim + min_samples:
            continue

        # Same filters as preprocessing; the first `trim` samples hold the filter start-up.
        if cfg.hampel_window:
            uniform = filters.hampel(uniform, cfg.hampel_window, cfg.hampel_sigmas, cfg.hampel_min_scale)
        filtered = filters.apply_sos(sos, uniform, causal=True)[trim:]

        # Energy is computed before normalization, which would flatten it.
        energies.append(centered_energy(filtered, energy_window))

        if cfg.normalization == "trailing_rms":
            filtered = trailing_rms_normalize(filtered, int(round(cfg.rms_window_s * fs)))

        start = sum(piece.shape[0] for piece in pieces)
        pieces.append(filtered)
        bounds.append((start, start + filtered.shape[0]))
        t0s.append(t0 + trim * period)

    return pieces, bounds, t0s, energies


def _align_markers(path: Path, label: str, catalog: LabelCatalog, seg_bounds: np.ndarray,
                   seg_t0: np.ndarray, energies: list[np.ndarray], cfg: DatasetConfig) -> tuple[list[Event], int]:
    """Turn the capture's F9 markers into aligned events. Returns ``(events, dropped)``."""
    fs = cfg.target_fs
    period = 1e6 / fs
    seg_end = seg_t0 + (seg_bounds[:, 1] - seg_bounds[:, 0] - 1) * period

    events, dropped = [], 0

    for marker in read_markers(path.with_name(f"{path.stem}.events.csv")):
        # Find the segment containing the marker (markers in gaps or trimmed starts are dropped).
        hits = np.flatnonzero((marker >= seg_t0) & (marker <= seg_end))
        if not hits.size:
            dropped += 1
            continue

        segment = int(hits[0])
        local_marker = int(round((marker - seg_t0[segment]) / period))
        local = align_event(energies[segment], local_marker, fs, cfg.marker_before_s, cfg.marker_after_s)
        if local is None:
            dropped += 1
            continue

        events.append(Event(
            sample=int(seg_bounds[segment, 0] + local),
            time_us=float(seg_t0[segment] + local * period),
            marker_us=int(marker),
            offset_s=(local_marker - local) / fs,
            label=label,
            is_fall=catalog.is_fall(label),
        ))

    return events, dropped


def _process_capture(path: Path, raw_dir: Path, parsed: ParsedCapture, subcarriers: np.ndarray,
                     cfg: DatasetConfig, catalog: LabelCatalog) -> tuple[dict, dict[str, np.ndarray]]:
    """Return (metadata, arrays) for one capture or raise ValueError with an exclusion reason."""
    label = path.parent.name
    kind = catalog.kind(label)

    # 1. Segments -> uniform grid -> filters.
    pieces, bounds, t0s, energies = _filter_segments(parsed, subcarriers, cfg)
    if not pieces:
        raise ValueError(f"no segment of at least {cfg.min_segment_s + cfg.transient_s:g} s")

    seg_bounds = np.asarray(bounds, dtype=np.int64)
    seg_t0 = np.asarray(t0s, dtype=np.float64)

    # 2. Events: only event captures need (and must have) markers.
    events, dropped = [], 0
    if kind == "event":
        events, dropped = _align_markers(path, label, catalog, seg_bounds, seg_t0, energies, cfg)
        if not events:
            detail = f" ({dropped} outside segments)" if dropped else ""
            raise ValueError("event capture without a usable marker" + detail)

    # 3. Metadata.
    session = _session(path)
    generation = GENERATION.match(path.stem)
    try:
        measured_fs = estimate_sampling(parsed.timestamps_us.tolist()).frequency_hz
    except ValueError:
        measured_fs = None

    meta = {
        "stem": path.stem,
        "label": label,
        "kind": kind,
        "path": path.relative_to(raw_dir).as_posix(),
        "room": session.get("room"),
        "person": session.get("person_id"),
        "generation": int(generation.group(1)) if generation else None,
        "sha1": parsed.sha1,
        "measured_fs": measured_fs,
        "dropped_markers": dropped,
        "events": [asdict(event) for event in events],
    }
    arrays = {
        "signal": np.concatenate(pieces).astype(np.float16),
        "seg_bounds": seg_bounds,
        "seg_t0_us": seg_t0,
    }

    return meta, arrays


# --------------------------------------------------------------------------------------
# Dataset build
# --------------------------------------------------------------------------------------

def _parse_all(raw_dir: Path, cache_dir: Path, catalog: LabelCatalog, cfg: DatasetConfig,
               excluded: list[dict]) -> dict[Path, ParsedCapture]:
    """Parse (or load from cache) every capture whose label is in the catalog."""
    parsed: dict[Path, ParsedCapture] = {}

    for path in discover_captures(raw_dir):
        try:
            catalog.kind(path.parent.name)
        except KeyError:
            excluded.append({"capture": path.name, "reason": f"label {path.parent.name!r} not in labels.md"})
            continue

        try:
            parsed[path] = load_parsed(path, raw_dir, cache_dir, cfg.max_discarded_fraction)
        except ValueError as exc:
            excluded.append({"capture": path.name, "reason": str(exc)})

    return parsed


def _global_mask(parsed: dict[Path, ParsedCapture], excluded: list[dict]) -> np.ndarray:
    """Subcarriers active in every capture of the dominant CSI width (original indices)."""
    widths = Counter(item.active.size for item in parsed.values())
    width = widths.most_common(1)[0][0]

    # Captures with another CSI width (different PHY mode) cannot share columns.
    for path in [p for p, item in parsed.items() if item.active.size != width]:
        other = parsed.pop(path).active.size
        excluded.append({"capture": path.name, "reason": f"CSI width {other} != dominant {width}"})

    active = np.logical_and.reduce([item.active for item in parsed.values()])
    subcarriers = np.flatnonzero(active)
    if not subcarriers.size:
        raise ValueError("the global subcarrier mask is empty")

    return subcarriers


def _source_key(path: Path, parsed: ParsedCapture, catalog: LabelCatalog) -> str:
    """Cache key of one processed capture: the CSV, its companions and labels.md."""
    # Markers and session metadata live in companion files, so they are part of the key.
    companions = [path.with_name(f"{path.stem}.events.csv"),
                  path.parent / "logs" / path.stem / f"{path.stem}.meta.json"]

    return json.dumps({
        **_fingerprint(path),
        "sha1": parsed.sha1,
        "version": PROCESSED_VERSION,
        "labels": config_hash(asdict(catalog)),
        "companions": [_fingerprint(p) if p.is_file() else None for p in companions],
    }, sort_keys=True)


def _load_or_process(path: Path, raw_dir: Path, root: Path, parsed: ParsedCapture, subcarriers: np.ndarray,
                     cfg: DatasetConfig, catalog: LabelCatalog, rebuild: bool):
    """Processed capture from cache, or processed now. Returns ``(meta, arrays, exclusion)``.

    Exactly one of ``(meta, arrays)`` or ``exclusion`` (a reason string) is set.
    Exclusions are cached too, so unchanged excluded captures are not reprocessed.
    """
    target = root / path.parent.name / f"{path.stem}.npz"
    excluded_marker = target.with_name(f"{path.stem}.excluded.json")
    source_key = _source_key(path, parsed, catalog)

    if not rebuild:
        # Cached exclusion for this exact file version.
        if excluded_marker.is_file():
            try:
                cached = json.loads(excluded_marker.read_text(encoding="utf-8"))
                if cached.get("key") == source_key:
                    return None, None, cached["reason"]
            except (OSError, ValueError, KeyError):
                pass

        # Cached processed signal for this exact file version.
        if target.is_file():
            try:
                with np.load(target, allow_pickle=False) as data:
                    if str(data["key"]) == source_key:
                        meta = json.loads(str(data["meta"]))
                        arrays = {name: data[name] for name in ("signal", "seg_bounds", "seg_t0_us")}
                        return meta, arrays, None
            except (OSError, KeyError, ValueError):
                pass

    # Process now and cache the outcome (result or exclusion).
    try:
        meta, arrays = _process_capture(path, raw_dir, parsed, subcarriers, cfg, catalog)
    except ValueError as exc:
        excluded_marker.parent.mkdir(parents=True, exist_ok=True)
        excluded_marker.write_text(json.dumps({"key": source_key, "reason": str(exc)}), encoding="utf-8")
        return None, None, str(exc)

    excluded_marker.unlink(missing_ok=True)
    _save_npz(target, key=np.array(source_key), meta=np.array(json.dumps(meta)), **arrays)

    return meta, arrays, None


def _write_index(root: Path, dataset: Dataset) -> None:
    """Human-readable ``index.json`` next to the cached captures."""
    captures = [{
        "stem": c.stem,
        "label": c.label,
        "kind": c.kind,
        "path": c.path,
        "room": c.room,
        "person": c.person,
        "generation": c.generation,
        "sha1": c.sha1,
        "duration_s": round(c.duration_s, 3),
        "segments": int(c.seg_bounds.shape[0]),
        "events": [asdict(event) for event in c.events],
    } for c in dataset.captures]

    index = {
        "config": asdict(dataset.config),
        "subcarriers": dataset.subcarriers,
        "summary": dataset.summary(),
        "captures": captures,
    }

    root.mkdir(parents=True, exist_ok=True)
    (root / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")


def build_dataset(cfg: DatasetConfig = DatasetConfig(), raw_dir: Path = RAW_DIR, cache_dir: Path = CACHE_DIR,
                  labels_file: Path = LABELS_FILE, rebuild: bool = False,
                  log: Callable[[str], None] = print) -> Dataset:
    """Load every capture through the cache (processing only what changed)."""
    catalog = read_label_catalog(labels_file)
    excluded: list[dict] = []
    warnings: list[str] = []

    # 1. Parse all CSVs (cached) and compute the shared subcarrier mask.
    parsed = _parse_all(raw_dir, cache_dir, catalog, cfg, excluded)
    if not parsed:
        raise FileNotFoundError(f"no usable CSI captures under {raw_dir}")
    subcarriers = _global_mask(parsed, excluded)

    # 2. Cache folder named after the configuration and the mask.
    key = f"{cfg.key()}-{config_hash(subcarriers.tolist(), 6)}"
    root = cache_dir / key

    # 3. Process each capture (or load it from the cache).
    captures: list[CaptureData] = []
    for path, item in parsed.items():
        meta, arrays, exclusion = _load_or_process(path, raw_dir, root, item, subcarriers, cfg, catalog, rebuild)
        if exclusion is not None:
            excluded.append({"capture": path.name, "reason": exclusion})
            continue

        measured = meta["measured_fs"]
        if measured and abs(measured - cfg.target_fs) > cfg.fs_tolerance * cfg.target_fs:
            warnings.append(f"{path.name}: measured {measured:.2f} Hz, resampled to {cfg.target_fs:g} Hz")
        if meta.get("dropped_markers"):
            warnings.append(f"{path.name}: {meta['dropped_markers']} marker(s) outside usable segments")

        captures.append(CaptureData(
            stem=meta["stem"],
            label=meta["label"],
            kind=meta["kind"],
            path=meta["path"],
            signal=arrays["signal"],
            seg_bounds=arrays["seg_bounds"],
            seg_t0_us=arrays["seg_t0_us"],
            fs=cfg.target_fs,
            events=[Event(**event) for event in meta["events"]],
            room=meta["room"],
            person=meta["person"],
            generation=meta["generation"],
            sha1=meta["sha1"],
            measured_fs=measured,
        ))

    # 4. Assemble and describe the dataset.
    channels = int(subcarriers.size + (1 if cfg.normalization == "trailing_rms" else 0))
    dataset = Dataset(cfg, key, subcarriers.tolist(), channels, captures, excluded, warnings, root)
    _write_index(root, dataset)

    log(f"Dataset {key}: {len(captures)} captures, {len(excluded)} excluded, cache {root}")
    return dataset


# --------------------------------------------------------------------------------------
# Windows
# --------------------------------------------------------------------------------------

@dataclass
class WindowIndex:
    """Fixed-length windows as (capture, input start) pairs; no window data is copied."""

    capture: np.ndarray             # int32 capture index.
    segment: np.ndarray             # int32 segment index within the capture.
    start: np.ndarray               # int64 input start (core start minus margin).
    label: np.ndarray               # int8: 1 fall, 0 non-fall, -1 ignored.
    hard: np.ndarray                # bool: negative containing a non-fall event.
    end_time_us: np.ndarray         # float64 device time of the window's last sample.
    margin: int                     # Past samples before the core (receptive-field margin).
    core: int                       # Samples the label refers to (window length).
    hop: int
    stride: int

    @property
    def input_length(self) -> int:
        return self.margin + self.core

    def __len__(self) -> int:
        return int(self.start.size)

    def subset(self, mask: np.ndarray) -> "WindowIndex":
        return WindowIndex(self.capture[mask], self.segment[mask], self.start[mask], self.label[mask],
                           self.hard[mask], self.end_time_us[mask], self.margin, self.core, self.hop, self.stride)


def build_windows(dataset: Dataset, window_cfg: WindowConfig = WindowConfig(),
                  model_cfg: ModelConfig = ModelConfig()) -> WindowIndex:
    """Index every window that fits entirely inside one segment, with its label."""
    fs = dataset.config.target_fs
    stride, margin = model_cfg.total_stride, model_cfg.margin
    core, hop = window_cfg.samples(fs, stride)

    parts: dict[str, list[np.ndarray]] = {
        name: [] for name in ("capture", "segment", "start", "label", "hard", "end")
    }

    for c, capture in enumerate(dataset.captures):
        samples = np.asarray([event.sample for event in capture.events], dtype=np.int64)
        falls = np.asarray([event.is_fall for event in capture.events], dtype=bool)

        for s, (a, b) in enumerate(capture.seg_bounds):
            # Windows start at the segment start and step by `hop` (a multiple of the
            # stride), so they never cross a gap and stay aligned with streaming features.
            starts = np.arange(a, b - margin - core + 1, hop, dtype=np.int64)
            if not starts.size:
                continue

            in_segment = (samples >= a) & (samples < b)
            labels, hard = label_windows(
                starts + margin, core, samples[in_segment], falls[in_segment], fs,
                window_cfg.positive_after_start_s, window_cfg.positive_before_end_s)

            parts["capture"].append(np.full(starts.size, c, dtype=np.int32))
            parts["segment"].append(np.full(starts.size, s, dtype=np.int32))
            parts["start"].append(starts)
            parts["label"].append(labels)
            parts["hard"].append(hard)
            parts["end"].append(capture.time_us(starts + margin + core - 1))

    def joined(name, dtype):
        if not parts[name]:
            return np.zeros(0, dtype=dtype)
        return np.concatenate(parts[name]).astype(dtype)

    return WindowIndex(
        capture=joined("capture", np.int32),
        segment=joined("segment", np.int32),
        start=joined("start", np.int64),
        label=joined("label", np.int8),
        hard=joined("hard", bool),
        end_time_us=joined("end", np.float64),
        margin=margin,
        core=core,
        hop=hop,
        stride=stride,
    )


# --------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the fall-detection training cache.")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="Parse, mask, resample and filter raw captures into the cache")
    build.add_argument("--band", default=DatasetConfig.band, help="Band preset: movement or wideband")
    build.add_argument("--normalization", default=DatasetConfig.normalization, help="none or trailing_rms")
    build.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    build.add_argument("--cache-dir", type=Path, default=CACHE_DIR)
    build.add_argument("--rebuild", action="store_true", help="Reprocess even when cache entries are current")
    args = parser.parse_args(argv)

    cfg = DatasetConfig(band=args.band, normalization=args.normalization)
    dataset = build_dataset(cfg, args.raw_dir, args.cache_dir, rebuild=args.rebuild)
    windows = build_windows(dataset)

    summary = dataset.summary()
    summary["windows"] = {
        "total": len(windows),
        "fall": int(np.sum(windows.label == 1)),
        "non_fall": int(np.sum(windows.label == 0)),
        "ignored": int(np.sum(windows.label == -1)),
        "hard_negative": int(np.sum(windows.hard)),
    }
    print(json.dumps(summary, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
