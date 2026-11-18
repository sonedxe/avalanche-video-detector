"""Scorer supervisado compatible con pipeline.analyze_video.

Misma interfaz que SiglipScorer.score_images: por imagen devuelve
{score, score_pos, score_neg} con score = P(avalancha). Asi el pipeline
coarse-to-fine y temporal_localizer NO cambian cuando pasemos de zero-shot
a supervisado: solo cambia el scorer. La arquitectura queda fija.
"""

from __future__ import annotations

from pathlib import Path

import torch
from PIL import Image

from ..models.siglip import resolve_device
from ..training.model import build_frame_model
from ..training.uibk import preprocess_image


class SupervisedFrameScorer:
    def __init__(
        self,
        checkpoint: str | Path,
        backbone: str = "resnet50",
        device: str = "auto",
        batch_size: int = 16,
        image_size: int = 224,
    ) -> None:
        self.device = resolve_device(device)
        self.batch_size = max(1, int(batch_size))
        self.image_size = int(image_size)
        ckpt = torch.load(str(checkpoint), map_location="cpu", weights_only=True)
        self.backbone = ckpt.get("backbone", backbone)
        self.model = build_frame_model(self.backbone, pretrained=False, freeze_backbone=False)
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
                probs = torch.sigmoid(self.model(batch).reshape(-1)).float().cpu().tolist()
                for p in probs:
                    out.append({"score": float(p), "score_pos": float(p), "score_neg": float(1.0 - p)})
        return out
