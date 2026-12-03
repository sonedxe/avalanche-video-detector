"""Scorer multi-clase: softmax y P(avalancha) por indice de clase."""

import sys
from pathlib import Path

import torch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.models.multiclass import MultiClassFrameScorer
from avalanche_detector.training.model import build_frame_model


def _ckpt(tmp_path: Path, classes=("fog", "avalanche", "ice")) -> Path:
    m = build_frame_model("resnet18", pretrained=False, freeze_backbone=False,
                          num_classes=len(classes))
    p = tmp_path / "mc.pt"
    torch.save({"backbone": "resnet18", "state_dict": m.state_dict(),
                "classes": list(classes), "image_size": 32}, p)
    return p


def test_multiclass_scorer_uses_avalanche_index(tmp_path):
    sc = MultiClassFrameScorer(_ckpt(tmp_path), device="cpu", image_size=32)
    assert sc.avalanche_idx == 1
    res = sc.score_images([Image.new("RGB", (32, 32)) for _ in range(3)])
    assert len(res) == 3
    for r in res:
        assert 0.0 <= r["score"] <= 1.0
        assert abs(r["score"] + r["score_neg"] - 1.0) < 1e-6


def test_multiclass_scorer_requires_avalanche_class(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        MultiClassFrameScorer(_ckpt(tmp_path, classes=("fog", "ice")), device="cpu")
