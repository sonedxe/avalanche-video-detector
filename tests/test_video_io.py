"""Tests de video_io: metadatos y frames por separado (video sintetico via PyAV)."""

import sys
from pathlib import Path

import av
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.video_io import extract_frames_at_timestamps, get_metadata


def _make_test_video(path: Path, seconds: float = 2.0, fps: int = 10,
                     w: int = 64, h: int = 64) -> None:
    container = av.open(str(path), mode="w")
    stream = container.add_stream("mpeg4", rate=fps)
    stream.width, stream.height = w, h
    stream.pix_fmt = "yuv420p"
    n = int(seconds * fps)
    for i in range(n):
        img = np.full((h, w, 3), (i * 12) % 255, dtype=np.uint8)
        frame = av.VideoFrame.from_ndarray(img, format="rgb24")
        for packet in stream.encode(frame):
            container.mux(packet)
    for packet in stream.encode():
        container.mux(packet)
    container.close()


def test_get_metadata(tmp_path):
    p = tmp_path / "meta.mp4"
    _make_test_video(p, seconds=2.0, fps=10)
    meta = get_metadata(p)
    assert abs(meta.duration_seconds - 2.0) < 0.5
    assert meta.width == 64 and meta.height == 64


def test_extract_frames_nearest(tmp_path):
    p = tmp_path / "frames.mp4"
    _make_test_video(p, seconds=2.0, fps=10)
    frames = extract_frames_at_timestamps(p, [0.1, 1.0, 1.9])
    assert len(frames) == 3
    assert frames[0].size[0] == 64
    assert extract_frames_at_timestamps(p, []) == []
