"""Localizacion temporal con histeresis (funciones puras, sin modelo).

Pipeline: suavizado (media movil) -> histeresis entrada/salida ->
union de gaps cortos -> filtro de duracion minima.
"""

from __future__ import annotations


def smooth_scores(scores: list[float], window: int = 5) -> list[float]:
    if not scores:
        return []
    w = max(1, int(window))
    half = w // 2
    out: list[float] = []
    for i in range(len(scores)):
        lo = max(0, i - half)
        hi = min(len(scores), i + half + 1)
        chunk = scores[lo:hi]
        out.append(sum(chunk) / len(chunk))
    return out


def find_candidate_intervals(
    times: list[float],
    scores: list[float],
    enter: float = 0.6,
    exit_: float = 0.4,
) -> list[tuple[float, float]]:
    """Histeresis: se entra al superar `enter` y se sale al bajar de `exit`.

    NOTA: umbrales provisionales, no calibrados para avalanchas.
    """
    assert len(times) == len(scores), "times y scores deben tener igual longitud"
    intervals: list[tuple[float, float]] = []
    active = False
    start = 0.0
    for t, s in zip(times, scores):
        if not active and s >= enter:
            active = True
            start = t
        elif active and s < exit_:
            active = False
            intervals.append((start, t))
    if active and times:
        intervals.append((start, times[-1]))
    return intervals


def merge_intervals(
    intervals: list[tuple[float, float]], gap_seconds: float = 3.0
) -> list[tuple[float, float]]:
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged = [ordered[0]]
    for s, e in ordered[1:]:
        ps, pe = merged[-1]
        if s - pe <= gap_seconds:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def filter_min_duration(
    intervals: list[tuple[float, float]], min_duration: float = 2.0
) -> list[tuple[float, float]]:
    return [(s, e) for s, e in intervals if (e - s) >= min_duration]


def localize(
    times: list[float],
    scores: list[float],
    enter: float = 0.6,
    exit_: float = 0.4,
    smooth_window: int = 5,
    merge_gap: float = 3.0,
    min_duration: float = 2.0,
) -> tuple[list[tuple[float, float]], list[float]]:
    """Devuelve (intervalos, scores_suavizados)."""
    sm = smooth_scores(scores, smooth_window)
    cands = find_candidate_intervals(times, sm, enter, exit_)
    cands = merge_intervals(cands, merge_gap)
    cands = filter_min_duration(cands, min_duration)
    return cands, sm
