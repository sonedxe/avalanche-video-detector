"""Tests del localizador con secuencias sinteticas (sin modelo)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector import temporal_localizer as tl


def test_hysteresis_finds_single_event():
    # Tabla ilustrativa del plan: subida ~00:30, bajada ~00:47.
    times = [28.0, 29.0, 30.0, 31.0, 32.0, 46.0, 47.0, 48.0]
    scores = [0.12, 0.18, 0.68, 0.83, 0.91, 0.77, 0.39, 0.16]
    intervals, _ = tl.localize(times, scores, enter=0.6, exit_=0.4,
                                smooth_window=1, merge_gap=3.0, min_duration=1.0)
    assert len(intervals) == 1
    s, e = intervals[0]
    assert s == 30.0
    assert e == 47.0


def test_merge_short_gaps_and_min_duration():
    intervals = [(10.0, 12.0), (13.5, 15.0), (30.0, 30.5)]
    merged = tl.merge_intervals(intervals, gap_seconds=3.0)
    assert merged == [(10.0, 15.0), (30.0, 30.5)]
    filt = tl.filter_min_duration(merged, min_duration=2.0)
    assert filt == [(10.0, 15.0)]


def test_no_detection_when_all_low():
    times = [float(t) for t in range(10)]
    scores = [0.1] * 10
    intervals, sm = tl.localize(times, scores)
    assert intervals == []
    assert len(sm) == 10


def test_smoothing_reduces_spike_but_keeps_event():
    times = [float(t) for t in range(8)]
    scores = [0.1, 0.1, 0.9, 0.1, 0.8, 0.85, 0.9, 0.1]
    intervals, _ = tl.localize(times, scores, enter=0.6, exit_=0.4,
                                smooth_window=3, merge_gap=3.0, min_duration=1.0)
    assert len(intervals) >= 1
