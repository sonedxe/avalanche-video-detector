"""X-CLIP: softmax sobre etiquetas (no sigmoid) y muestreo a 32 frames."""

import sys
from pathlib import Path

import pytest
import torch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.models.xclip import XclipScorer


def _make_scorer():
    sc = XclipScorer(
        model_id="mock", device="cpu",
        positive_labels=["avalanche"] * 3,
        negative_labels=["mountain"] * 5,
    )
    seen = {}

    def fake_processor(videos=None, **kw):
        seen["n"] = len(videos[0])
        b = len(videos)
        return {"pixel_values": torch.zeros(b, 32, 3, 16, 16)}

    sc._processor = fake_processor
    sc._text_cache = {
        "input_ids": torch.zeros(8, 8, dtype=torch.long),
        "attention_mask": torch.ones(8, 8, dtype=torch.long),
    }

    import types
    logits = torch.tensor([[2.0, 1.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0]])
    sc._model = lambda input_ids, attention_mask, pixel_values: types.SimpleNamespace(
        logits_per_video=logits.expand(pixel_values.shape[0], -1))
    sc._seen = seen
    return sc


def test_softmax_mass_not_sigmoid():
    sc = _make_scorer()
    frames = [Image.new("RGB", (16, 16)) for _ in range(40)]
    (res,) = sc.score_clips([frames])
    expected = torch.softmax(torch.tensor([2.0, 1.0, 0.5, 0, 0, 0, 0, 0]), dim=-1)[:3].sum().item()
    assert res["score"] == pytest.approx(expected)
    assert res["score"] > 0.375  # sobre el baseline uniforme 3/8
    assert sc._seen["n"] == 32  # muestreo uniforme a num_frames del modelo
