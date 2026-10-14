"""Regresion: batches parciales (N frames no multiplo de batch_size)."""

import sys
import types
from pathlib import Path

import torch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.models.siglip import SiglipScorer


def _make_scorer(batch_size=8):
    sc = SiglipScorer(
        model_id="mock",
        device="cpu",
        batch_size=batch_size,
        positive_prompts=["avalanche"] * 3,
        negative_prompts=["mountain"] * 5,
    )
    sc._processor = lambda images=None, **kw: {
        "pixel_values": torch.zeros(len(images), 3, 32, 32)
    }
    sc._text_cache = {
        "input_ids": torch.zeros(8, 16, dtype=torch.long),
        "attention_mask": torch.ones(8, 16, dtype=torch.long),
    }

    def fake_model(input_ids, attention_mask, pixel_values):
        b = pixel_values.shape[0]
        return types.SimpleNamespace(logits_per_image=torch.zeros(b, 8))

    sc._model = fake_model
    return sc


def test_partial_batches_do_not_crash():
    sc = _make_scorer(batch_size=8)
    # 10 imagenes -> batches de 8 + 2 (antes rompia el expand en el parcial).
    images = [Image.new("RGB", (32, 32), (i, i, i)) for i in range(10)]
    res = sc.score_images(images)
    assert len(res) == 10
    for r in res:
        assert 0.0 <= r["score"] <= 1.0
        assert set(r) >= {"score", "score_pos", "score_neg"}


def test_single_image_batch():
    sc = _make_scorer(batch_size=8)
    res = sc.score_images([Image.new("RGB", (32, 32))])
    assert len(res) == 1
