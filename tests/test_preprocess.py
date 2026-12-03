"""Tests de estabilización (correlación de fase)."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.preprocess import estimate_shift, stabilize, to_gray


def _texture(h: int = 96, w: int = 128, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    img = rng.integers(0, 255, size=(h, w, 3), dtype=np.uint8)
    # suavizado simple para que la correlación tenga un pico claro
    for _ in range(3):
        img = (img.astype(np.int16) + np.roll(img, 1, axis=0) + np.roll(img, 1, axis=1)) // 3
    return img.astype(np.uint8)


def test_estimate_shift_recovers_known_translation():
    ref = _texture()
    dy, dx = 7, -5
    moved = np.roll(np.roll(ref, dy, axis=0), dx, axis=1)
    est_dy, est_dx = estimate_shift(ref, moved)
    assert (est_dy, est_dx) == (dy, dx)


def test_estimate_shift_zero_for_same_image():
    ref = _texture()
    assert estimate_shift(ref, ref) == (0, 0)


def test_stabilize_returns_smaller_frames_and_aligned_pair():
    ref = _texture()
    moved = np.roll(ref, 6, axis=0)
    out, margin = stabilize([ref, moved])
    assert margin >= 6
    assert out[0].shape[0] < ref.shape[0]
    assert out[0].shape == out[1].shape
    # tras estabilizar, el desplazamiento residual debe ser ~0
    dy, dx = estimate_shift(out[0], out[1])
    assert abs(dy) <= 1 and abs(dx) <= 1


def test_stabilize_empty():
    assert stabilize([]) == ([], 0)


def test_to_gray_shape():
    assert to_gray(_texture(10, 20)).shape == (10, 20)
