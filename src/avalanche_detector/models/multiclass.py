"""Scorer multi-clase: P(avalancha) = softmax(...)[clase 'avalanche'].

Diferencias con los scorers anteriores:
- No es heurística pos/neg: es una probabilidad de 5 clases, calibrable.
- El pipeline sigue recibiendo {score, score_pos, score_neg} para no cambiar
  nada aguas abajo; score_pos = P(avalancha), score_neg = 1 - score_pos.
"""

from __future__ import annotations

from pathlib import Path

import torch
from PIL import Image

from ..models.siglip import resolve_device
from ..training.model import build_frame_model
from ..training.uibk import preprocess_image

AVALANCHE_CLASS = "avalanche"


class MultiClassFrameScorer:
    def __init__(
        self,
        checkpoint: str | Path,
        device: str = "auto",
        batch_size: int = 16,
        image_size: int | None = None,
    ) -> None:
        self.device = resolve_device(device)
        self.batch_size = max(1, int(batch_size))
        ckpt = torch.load(str(checkpoint), map_location="cpu", weights_only=False)
        self.classes: list[str] = list(ckpt["classes"])
        if AVALANCHE_CLASS not in self.classes:
            raise ValueError(f"El checkpoint no tiene clase '{AVALANCHE_CLASS}': {self.classes}")
        self.avalanche_idx = self.classes.index(AVALANCHE_CLASS)
        self.image_size = int(image_size or ckpt.get("image_size", 224))
        self.backbone = ckpt.get("backbone", "resnet50")
        self.model = build_frame_model(self.backbone, pretrained=False,
                                       freeze_backbone=False,
                                       num_classes=len(self.classes))
        self.model.load_state_dict(ckpt["state_dict"])
        self.model.to(self.device)
        self.model.eval()

    def score_images(self, images: list[Image.Image]) -> list[dict]:
        if not images:
            return []
        out: list[dict] = []
        with torch.inference_mode():
            for i in range(0, len(images), self.batch_size):
                batch = torch.stack([
                    preprocess_image(im, self.image_size, train=False)
                    for im in images[i : i + self.batch_size]
                ]).to(self.device)
                probs = torch.softmax(self.model(batch), dim=1).float().cpu()
                for row in probs:
                    p = float(row[self.avalanche_idx])
                    out.append({"score": p, "score_pos": p, "score_neg": 1.0 - p})
        return out
