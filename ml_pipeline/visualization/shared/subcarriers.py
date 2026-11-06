"""Subcarrier selection and column mapping shared by visualizations."""
from __future__ import annotations

import numpy as np


def select_subcarriers(
    sc_ids: np.ndarray,
    signal: np.ndarray,
    spec: str = "auto",
    count: int = 5,
) -> np.ndarray:
    """Return signal-column positions selected by spread, variance, or SC ID.

    ``auto`` spreads selections across columns with nonzero variance.
    ``variance`` returns the highest-variance columns in ascending column order.
    Any other spec is parsed as a comma-separated list of SC IDs.
    """
    ids = np.asarray(sc_ids)
    values = np.asarray(signal)
    if values.ndim != 2:
        raise ValueError("signal must be a 2D (samples, subcarriers) matrix")
    if ids.ndim != 1 or ids.size != values.shape[1]:
        raise ValueError("sc_ids must contain one ID per signal column")
    if count < 1:
        raise ValueError("count must be at least 1")

    if spec == "auto":
        valid = np.flatnonzero(np.std(values, axis=0) > 0)
        if valid.size == 0:
            raise ValueError("No valid subcarriers with nonzero variance")
        chosen = np.linspace(0, valid.size - 1, min(count, valid.size)).astype(int)
        return valid[chosen]

    if spec == "variance":
        n = min(count, values.shape[1])
        if n == 0:
            raise ValueError("No subcarriers available")
        return np.sort(np.argsort(np.var(values, axis=0))[-n:])

    try:
        wanted = [int(value.strip()) for value in spec.split(",") if value.strip()]
    except ValueError as exc:
        raise ValueError(
            "subcarriers must be 'auto', 'variance', or a comma-separated list of SC IDs"
        ) from exc
    if not wanted:
        raise ValueError(
            "subcarriers must be 'auto', 'variance', or a comma-separated list of SC IDs"
        )
    missing = sorted(set(wanted) - set(ids.tolist()))
    if missing:
        raise ValueError(f"Subcarriers not in capture: {missing}")
    return np.asarray([int(np.flatnonzero(ids == value)[0]) for value in wanted])


def columns_for(
    sc_ids_from: np.ndarray,
    sc_ids_to: np.ndarray,
    columns: np.ndarray,
) -> np.ndarray:
    """Map column positions to another capture by matching SC IDs."""
    source_ids = np.asarray(sc_ids_from)
    target_ids = np.asarray(sc_ids_to)
    source_columns = np.asarray(columns, dtype=int)
    if source_ids.ndim != 1 or target_ids.ndim != 1:
        raise ValueError("subcarrier IDs must be one-dimensional")
    if np.any(source_columns < 0) or np.any(source_columns >= source_ids.size):
        raise ValueError("column position is outside the source capture")
    lookup = {int(sc_id): index for index, sc_id in enumerate(target_ids)}
    wanted = [int(source_ids[column]) for column in source_columns]
    missing = sorted(set(wanted) - lookup.keys())
    if missing:
        raise ValueError(f"Raw capture is missing selected subcarriers: {missing}")
    return np.asarray([lookup[sc_id] for sc_id in wanted], dtype=int)
