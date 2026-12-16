"""Free-space geometry of the Wi-Fi link between the emitter and the receiver: its wavelength, its Fresnel
zones, and how strongly a person at a point of the room reflects into it.

Points are (x, y, z) in metres, in the coordinates of dataset/rooms.json, with z the height above the floor.
"""
from __future__ import annotations

import numpy as np

LIGHT_SPEED = 299_792_458.0                 # m/s
BODY_HEIGHTS = np.arange(0.1, 1.75, 0.1)    # Heights (m) of a standing person's body, from the ankles to the head.


def frequency(channel: int) -> float:
    """Centre frequency (Hz) of a 2.4 GHz (1-14) or 5 GHz (32-177) Wi-Fi channel."""
    if 1 <= channel <= 13:
        return 2407e6 + 5e6 * channel
    if channel == 14:
        return 2484e6
    if 32 <= channel <= 177:
        return 5000e6 + 5e6 * channel
    raise ValueError(f"not a 2.4 or 5 GHz Wi-Fi channel: {channel}")


def wavelength(channel: int) -> float:
    """Wavelength (m) of a Wi-Fi channel: 5.79 cm on channel 36."""
    return LIGHT_SPEED / frequency(channel)


def _distances(emitter, receiver, points) -> tuple[np.ndarray, np.ndarray, float]:
    points = np.asarray(points, dtype=float)
    emitter, receiver = np.asarray(emitter, dtype=float), np.asarray(receiver, dtype=float)
    return (np.linalg.norm(points - emitter, axis=-1), np.linalg.norm(points - receiver, axis=-1),
            float(np.linalg.norm(receiver - emitter)))


def excess_path(emitter, receiver, points) -> np.ndarray:
    """How much longer (m) the path emitter -> point -> receiver is than the direct one."""
    to_point, from_point, direct = _distances(emitter, receiver, points)
    return to_point + from_point - direct


def fresnel_zone(emitter, receiver, points, length: float) -> np.ndarray:
    """Fresnel zone of each point for a wavelength ``length``: 1 within half a wavelength of excess path, 2 within
    one wavelength, and so on. A body in the first zone blocks part of the direct path."""
    return np.floor(excess_path(emitter, receiver, points) / (length / 2)).astype(int) + 1


def reflection_db(emitter, receiver, points) -> np.ndarray:
    """Strength of the path reflected by a small body at each point, against the direct path, in dB relative to
    the same body halfway along the link.

    In free space the reflected amplitude falls as 1 / (d1 d2) and the direct one as 1 / d, so the ratio is
    d / (d1 d2): 4 / d halfway, larger near either board, smaller away from the link. This leaves out walls,
    furniture, antenna patterns and the body's own shape.
    """
    to_point, from_point, direct = _distances(emitter, receiver, points)
    ratio = direct ** 2 / (4 * np.maximum(to_point, 0.05) * np.maximum(from_point, 0.05))
    return 20 * np.log10(ratio)


def _standing(floor_points, heights) -> np.ndarray:
    """(..., heights, 3): a standing person at each (x, y) floor point, as a column of points."""
    floor_points = np.asarray(floor_points, dtype=float)
    heights = np.asarray(heights, dtype=float)
    columns = np.broadcast_to(floor_points[..., None, :], (*floor_points.shape[:-1], heights.size, 2))
    return np.concatenate([columns, np.broadcast_to(heights[:, None], columns.shape[:-1] + (1,))], axis=-1)


def person_reflection_db(emitter, receiver, floor_points, heights=BODY_HEIGHTS) -> np.ndarray:
    """reflection_db of a standing person at each (x, y) floor point: the power mean over the body's heights."""
    gains = reflection_db(emitter, receiver, _standing(floor_points, heights))
    return 10 * np.log10(np.mean(10 ** (gains / 10), axis=-1))


def person_in_first_zone(emitter, receiver, floor_points, length: float, heights=BODY_HEIGHTS) -> np.ndarray:
    """Whether a standing person at each (x, y) floor point reaches into the first Fresnel zone."""
    zones = fresnel_zone(emitter, receiver, _standing(floor_points, heights), length)
    return np.any(zones == 1, axis=-1)
