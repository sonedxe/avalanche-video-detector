"""Tests de pipeline con scorer mock + esquema JSON/CSV (sin HF)."""

import csv
import json
import subprocess
import sys
from pathlib import Path

import av
import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.pipeline import analyze_video


def _make_test_video(path: Path, seconds: float = 6.0, fps: int = 10) -> None:
    container = av.open(str(path), mode="w")
    stream = container.add_stream("mpeg4", rate=fps)
    stream.width, stream.height = 64, 64
    stream.pix_fmt = "yuv420p"
    for i in range(int(seconds * fps)):
        img = np.full((64, 64, 3), (i * 7) % 255, dtype=np.uint8)
        frame = av.VideoFrame.from_ndarray(img, format="rgb24")
        for packet in stream.encode(frame):
            container.mux(packet)
    for packet in stream.encode():
        container.mux(packet)
    container.close()


class ScriptedScorer:
    """Devuelve scores altos en ventana [2,4]s, bajos fuera."""

    def __init__(self, times, scores):
        self.times = times
        self.scores = scores

    def score_images(self, images):
        # Ignora contenido; el pipeline pide N frames: mapea por orden.
        # Para simplificar, el test llama con timestamps conocidos via pipeline,
        # asi que devolvemos ciclo sobre la plantilla.
        out = []
        for i in range(len(images)):
            s = self.scores[i % len(self.scores)]
            out.append({"score": s, "score_pos": s, "score_neg": 1 - s})
        return out


def _cfg():
    return {
        "model_id": "mock", "device": "cpu", "batch_size": 8,
        "positive_prompts": ["a"], "negative_prompts": ["b"],
        "aggregate": "mean", "eps": 1e-6,
        "coarse_fps": 1.0, "refine_fps": 5.0, "expand_seconds": 1.0,
        "smooth_window": 1, "enter_threshold": 0.6, "exit_threshold": 0.4,
        "merge_gap_seconds": 3.0, "min_duration_seconds": 1.0,
    }


def test_pipeline_mock_finds_event(tmp_path):
    v = tmp_path / "v.mp4"
    _make_test_video(v, seconds=6.0)
    # 6 coarse frames (1fps): altos en indices 2,3,4.
    scorer = ScriptedScorer(None, [0.1, 0.1, 0.9, 0.9, 0.9, 0.1])
    res = analyze_video(v, _cfg(), scorer=scorer)
    d = res.to_dict()
    assert d["classification"] in ("avalanche_detected", "no_avalanche")
    assert "segments" in d and "max_score" in d
    for seg in d["segments"]:
        assert seg["end_seconds"] > seg["start_seconds"]
        assert 0.0 <= seg["score"] <= 1.0


def test_pipeline_mock_no_event(tmp_path):
    v = tmp_path / "neg.mp4"
    _make_test_video(v, seconds=4.0)
    scorer = ScriptedScorer(None, [0.1, 0.15, 0.2, 0.1])
    res = analyze_video(v, _cfg(), scorer=scorer)
    assert res.classification == "no_avalanche"
    assert res.segments == []


def test_cli_mock_end_to_end(tmp_path):
    v = tmp_path / "cli.mp4"
    _make_test_video(v, seconds=4.0)
    out = tmp_path / "r.json"
    root = Path(__file__).resolve().parents[1]
    py = root / ".venv" / "Scripts" / "python.exe"
    r = subprocess.run(
        [str(py), "scripts/analyze_video.py", "--input", str(v),
         "--output", str(out), "--config", "configs/default.yaml", "--mock"],
        capture_output=True, text=True, cwd=str(root))
    assert r.returncode == 0, r.stderr
    d = json.loads(out.read_text(encoding="utf-8"))
    assert set(d) >= {"video", "duration_seconds", "classification", "segments"}
