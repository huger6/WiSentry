"""Grouped, leakage-free splits: a capture never contributes to both train and test.

Windows from one capture overlap heavily, so splitting by window would leak almost
identical data into the test set and give over-optimistic results.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .dataset import Dataset

SPLITS = ("capture", "room", "self")


@dataclass(frozen=True)
class Fold:
    name: str
    train: np.ndarray       # Capture indices.
    test: np.ndarray        # Capture indices.


# --------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------

def capture_groups(dataset: Dataset, split: str) -> np.ndarray:
    """Group id of every capture: its own stem, or its room."""
    if split in ("capture", "self"):
        return np.asarray([capture.stem for capture in dataset.captures])

    if split != "room":
        raise ValueError(f"unknown split {split!r}; choose from {SPLITS}")

    # Captures without session metadata are grouped together as "unknown".
    return np.asarray([capture.room or "unknown" for capture in dataset.captures])


def _fall_counts(dataset: Dataset, captures: np.ndarray) -> np.ndarray:
    return np.asarray([sum(event.is_fall for event in dataset.captures[c].events) for c in captures])


def _assign(groups: np.ndarray, falls: np.ndarray, sizes: np.ndarray, buckets: int, seed: int) -> dict[str, int]:
    """Greedy stratified assignment of groups to buckets, balancing falls, then duration.

    Groups with the most falls are placed first, each into the bucket that currently
    has the fewest falls (ties: least total duration). With few falls this keeps
    every fold testable.

    Groups without falls (states, confounder events) then go, longest first, into the
    bucket with the least total duration. Ranking them by falls as well would send all
    of them to the single bucket with the fewest falls whenever the falls do not divide
    evenly, leaving the other folds without false-alarm data.
    """
    names = np.unique(groups)
    group_falls = {name: int(falls[groups == name].sum()) for name in names}
    group_size = {name: float(sizes[groups == name].sum()) for name in names}

    # Shuffle first (seeded) so ties are broken differently for different seeds.
    order = list(np.random.default_rng(seed).permutation(names))
    order.sort(key=lambda name: (-group_falls[name], -group_size[name]))

    load_falls = np.zeros(buckets)
    load_size = np.zeros(buckets)
    assignment = {}

    for name in order:
        if group_falls[name]:
            # lexsort sorts by the last key first: fewest falls, then smallest duration.
            target = int(np.lexsort((load_size, load_falls))[0])
        else:
            target = int(np.argmin(load_size))
        assignment[name] = target
        load_falls[target] += group_falls[name]
        load_size[target] += group_size[name]

    return assignment


# --------------------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------------------

def make_folds(dataset: Dataset, split: str, folds: int = 5, seed: int = 0,
               captures: np.ndarray | None = None) -> list[Fold]:
    """Folds over ``captures`` (default all).

    - ``capture``: stratified k-fold over captures.
    - ``room``: leave one room out (one fold per room).
    - ``self``: train = test; a sanity check only, never a generalization result.
    """
    pool = np.arange(len(dataset.captures)) if captures is None else np.asarray(captures)

    if split == "self":
        return [Fold("self (train = test, sanity check only)", pool, pool)]

    groups = capture_groups(dataset, split)[pool]
    names = np.unique(groups)

    if split == "capture":
        if names.size < 2:
            raise ValueError("at least two captures are needed for a capture split")

        buckets = max(2, min(folds, names.size))
        sizes = np.asarray([dataset.captures[c].duration_s for c in pool])
        assignment = _assign(groups, _fall_counts(dataset, pool), sizes, buckets, seed)

        result = []
        for k in range(buckets):
            in_test = np.asarray([assignment[g] == k for g in groups])
            result.append(Fold(f"fold {k + 1}/{buckets}", pool[~in_test], pool[in_test]))
        return result

    # Leave one room out.
    if names.size < 2:
        raise ValueError(f"leave-one-{split}-out needs at least two {split}s; found {names.tolist()}")

    return [Fold(f"{split} = {name}", pool[groups != name], pool[groups == name]) for name in names]


def validation_split(dataset: Dataset, captures: np.ndarray, fraction: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Hold out roughly ``fraction`` of the training captures (falls stratified) for validation.

    The validation captures drive early stopping and the alarm threshold, never the
    reported test metrics.
    """
    captures = np.asarray(captures)
    if captures.size < 2:
        return captures, captures[:0]

    # e.g. fraction 0.2 -> 5 buckets; bucket 0 becomes the validation set.
    buckets = max(2, int(round(1.0 / max(fraction, 1e-6))))
    groups = np.asarray([dataset.captures[c].stem for c in captures])
    sizes = np.asarray([dataset.captures[c].duration_s for c in captures])
    assignment = _assign(groups, _fall_counts(dataset, captures), sizes, min(buckets, captures.size), seed)

    held = np.asarray([assignment[g] == 0 for g in groups])

    return captures[~held], captures[held]
