"""Tests de la matematica de scoring (sin torch ni HF)."""

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.models.siglip import aggregate, relative_score


def test_aggregate_mean_explicit():
    assert aggregate([0.9, 0.7], "mean") == pytest.approx(0.8)
    # Mas prompts en una clase no deben distorsionar: la media normaliza el conteo.
    assert aggregate([0.8] * 5, "mean") == pytest.approx(0.8)


def test_relative_score_coherent_with_thresholds():
    s = relative_score(0.9, 0.1)
    assert s > 0.6  # entraria en histeresis
    s2 = relative_score(0.1, 0.9)
    assert s2 < 0.4  # saldria


def test_relative_score_low_both_classes_still_computes():
    # pos~neg~0: documenta el caso espurio, pero no debe romper.
    s = relative_score(0.01, 0.01)
    assert math.isfinite(s)
    assert 0.0 <= s <= 1.0


def test_relative_score_rejects_invalid():
    with pytest.raises(ValueError):
        relative_score(float("nan"), 0.1)
    with pytest.raises(ValueError):
        relative_score(0.5, float("inf"))
    with pytest.raises(ValueError):
        relative_score(0.5, 0.1, eps=0.0)
    with pytest.raises(ValueError):
        relative_score(-0.1, 0.2)
