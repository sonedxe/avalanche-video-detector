"""Preprocesamiento: estabilización global de secuencias (sin OpenCV).

Motivo: si la cámara tiembla o el viento mueve el soporte, TODO el cuadro se
desplaza y un detector de movimiento confundiría eso con una avalancha.
Los clips de YouTube (VIDI) son con cámara en mano; las webcams fijas no.

Método: correlación de fase (FFT) para estimar el desplazamiento global entre
fotogramas consecutivos, compensación por desplazamiento y recorte común.
Documentado como heurística: no corrige rotación ni zoom (para eso haría falta
homografía).
"""

from __future__ import annotations

import numpy as np


def to_gray(arr: np.ndarray) -> np.ndarray:
    """(H,W,3) uint8 -> (H,W) float32 normalizado."""
    a = np.asarray(arr)
    if a.ndim == 3:
        a = a[..., :3].mean(axis=2)
    return (a.astype(np.float32) / 255.0)


def _hann2d(shape: tuple[int, int]) -> np.ndarray:
    h, w = shape
    wy = np.hanning(h)[:, None]
    wx = np.hanning(w)[None, :]
    return (wy * wx).astype(np.float32)


def estimate_shift(ref: np.ndarray, img: np.ndarray, max_shift: int | None = None) -> tuple[int, int]:
    """Desplazamiento (dy, dx) que hay que aplicar a `img` para alinear con `ref`.

    Positivo dy = la imagen se movió hacia abajo; positivo dx = hacia la derecha.
    """
    a = to_gray(ref)
    b = to_gray(img)
    if a.shape != b.shape:
        raise ValueError("ref e img deben tener el mismo tamaño")
    win = _hann2d(a.shape)
    fa = np.fft.fft2(a * win)
    fb = np.fft.fft2(b * win)
    cross = fa * np.conj(fb)
    mag = np.abs(cross)
    mag[mag < 1e-8] = 1e-8
    corr = np.fft.ifft2(cross / mag).real
    dy, dx = np.unravel_index(np.argmax(corr), corr.shape)
    h, w = a.shape
    if dy > h // 2:
        dy -= h
    if dx > w // 2:
        dx -= w
    if max_shift is not None:
        dy = int(np.clip(dy, -max_shift, max_shift))
        dx = int(np.clip(dx, -max_shift, max_shift))
    # Convencion: devolvemos cuanto se ha DESPLAZADO el contenido de `img`
    # respecto a `ref` (positivo = abajo/derecha). La correlacion de fase da
    # el desplazamiento necesario para alinear, que es el opuesto.
    return int(-dy), int(-dx)


def stabilize(frames: list[np.ndarray], max_shift: int | None = 64) -> tuple[list[np.ndarray], int]:
    """Alinea la secuencia al primer fotograma. Devuelve (frames, margen_recortado).

    El recorte común se aplica para que no aparezcan bordes negros.
    """
    if not frames:
        return [], 0
    ref = frames[0]
    h, w = to_gray(ref).shape
    max_shift = int(min(max_shift if max_shift else max(h, w) // 4, min(h, w) // 3))

    aligned: list[np.ndarray] = []
    used = 0
    for f in frames:
        dy, dx = estimate_shift(ref, f, max_shift=max_shift)
        used = max(used, abs(dy), abs(dx))
        aligned.append(np.roll(np.roll(f, -dy, axis=0), -dx, axis=1))

    if used > 0:
        aligned = [a[used : h - used, used : w - used] for a in aligned]
    return aligned, used
