"""Lectura de video aislada en este modulo. Backend principal: PyAV.

PyAV incluye FFmpeg en sus wheels de Windows, no requiere instalacion aparte.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import av
from PIL import Image


@dataclass
class VideoMetadata:
    duration_seconds: float
    fps: float
    width: int
    height: int


def get_metadata(video_path: str | Path) -> VideoMetadata:
    path = Path(video_path)
    if not path.exists():
        raise FileNotFoundError(f"Video no encontrado: {path}")
    with av.open(str(path)) as container:
        stream = container.streams.video[0]
        duration = None
        if container.duration is not None:
            duration = float(container.duration) / 1_000_000.0
        elif stream.duration is not None and stream.time_base is not None:
            duration = float(stream.duration * stream.time_base)
        fps = float(stream.average_rate) if stream.average_rate else 0.0
        width, height = int(stream.width), int(stream.height)
    if duration is None or duration <= 0:
        # Fallback: estimar por conteo de frames (lento pero robusto).
        duration = estimate_duration_by_decode(path)
    return VideoMetadata(
        duration_seconds=float(duration), fps=float(fps),
        width=width, height=height,
    )


def estimate_duration_by_decode(video_path: str | Path) -> float:
    last = 0.0
    with av.open(str(video_path)) as container:
        stream = container.streams.video[0]
        for frame in container.decode(stream):
            if frame.time is not None:
                last = float(frame.time)
    # Anade la duracion de un frame como aproximacion del final.
    with av.open(str(video_path)) as container:
        stream = container.streams.video[0]
        fps = float(stream.average_rate) if stream.average_rate else 25.0
        last += 1.0 / max(fps, 1e-6)
    return last


def _decode_all_frames(video_path: str | Path) -> list[tuple[float, Image.Image]]:
    """Decodifica todos los frames con su timestamp. Simple y robusto para MVP."""
    out: list[tuple[float, Image.Image]] = []
    with av.open(str(video_path)) as container:
        stream = container.streams.video[0]
        for frame in container.decode(stream):
            t = float(frame.time) if frame.time is not None else 0.0
            out.append((t, frame.to_image()))
    return out


def extract_frames_at_timestamps(
    video_path: str | Path, timestamps: list[float]
) -> list[Image.Image]:
    """Extrae el frame mas cercano a cada timestamp (sin modificar el archivo)."""
    if not timestamps:
        return []
    decoded = _decode_all_frames(video_path)
    if not decoded:
        raise RuntimeError(f"No se pudieron decodificar frames de {video_path}")
    frames: list[Image.Image] = []
    for ts in timestamps:
        best = min(decoded, key=lambda ft: abs(ft[0] - ts))
        frames.append(best[1])
    return frames
