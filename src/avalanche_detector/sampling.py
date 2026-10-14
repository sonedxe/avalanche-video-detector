"""Utilidades de muestreo temporal (timestamps uniformes)."""

from __future__ import annotations


def uniform_timestamps(duration_seconds: float, fps: float) -> list[float]:
    """Timestamps centrados en cada celda: (i + 0.5) / fps, recortados a la duracion."""
    if duration_seconds <= 0 or fps <= 0:
        return []
    step = 1.0 / fps
    out: list[float] = []
    t = step / 2.0
    while t < duration_seconds:
        out.append(round(t, 3))
        t += step
    return out


def expanded_window(start: float, end: float, expand: float, duration: float) -> tuple[float, float]:
    return max(0.0, start - expand), min(duration, end + expand)


def window_timestamps(start: float, end: float, fps: float) -> list[float]:
    if end <= start or fps <= 0:
        return []
    step = 1.0 / fps
    out: list[float] = []
    t = start
    while t <= end + 1e-9:
        out.append(round(t, 3))
        t += step
    return out
