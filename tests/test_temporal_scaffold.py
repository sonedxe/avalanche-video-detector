"""Baseline B: indice de clips sin fuga + cabeza temporal."""

import subprocess
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.training.clips import (
    build_clip_index,
    check_no_leakage,
    windows_from_interval,
)
from avalanche_detector.training.temporal import TemporalHead


def _manifest():
    return {
        "a.mp4": {"label": True, "intervals": [[2.0, 10.0]], "ambiguous": [[20.0, 24.0]],
                  "source": "S1", "split": "pilot"},
        "b.mp4": {"label": False, "intervals": [], "ambiguous": [],
                  "source": "S1", "split": "pilot"},
    }


def test_windows_and_ambiguous_excluded():
    assert windows_from_interval(2.0, 10.0, 4.0, 2.0) == [(2.0, 6.0), (4.0, 8.0), (6.0, 10.0)]
    clips = build_clip_index(_manifest(), {"a.mp4": 30.0, "b.mp4": 12.0},
                             clip_len=4.0, stride=2.0, neg_windows_per_video=2)
    pos = [c for c in clips if c["label"] == 1]
    assert len(pos) == 3 and all(c["video"] == "a.mp4" for c in pos)
    # Ningun negativo de a.mp4 solapa intervals ni ambiguous (con margen).
    for c in clips:
        if c["video"] == "a.mp4" and c["label"] == 0:
            assert c["t1"] <= 18.0 or c["t0"] >= 26.0, c


def test_no_leakage_by_video():
    clips = build_clip_index(_manifest(), {"a.mp4": 30.0, "b.mp4": 12.0})
    train = {c["video"] for c in clips if c["video"] == "a.mp4"}
    ev = {"b.mp4"}
    assert check_no_leakage(clips, train, ev)
    assert not check_no_leakage(clips, {"a.mp4"}, {"a.mp4"})


def test_temporal_head_shapes():
    h = TemporalHead(feat_dim=16, hidden=8)
    out = h(torch.randn(3, 8, 16))
    assert tuple(out.shape) == (3, 8)


def test_temporal_dry_run():
    root = Path(__file__).resolve().parents[1]
    py = root / ".venv" / "Scripts" / "python.exe"
    for script in ("scripts/cache_frame_features.py", "scripts/train_temporal_head.py"):
        r = subprocess.run([str(py), script, "--dry-run"], capture_output=True,
                           text=True, cwd=str(root))
        assert r.returncode == 0, script + r.stderr + r.stdout
