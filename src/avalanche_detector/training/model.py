"""Backbone vision-only FIJO para la tesis + cabeza lineal binaria.

Por defecto: resnet50 preentrenado en ImageNet (fiel a Fox et al., barato en
6 GB VRAM). Alternativa: efficientnet_b0. SigLIP queda como referencia
zero-shot congelada, NO como modelo principal: el texto no aporta señal
supervisada extra y su fine-tuning contrastivo es mas caro y dificil de
defender con 4090 fotos desbalanceadas.
"""

from __future__ import annotations

import torch
import torch.nn as nn


def build_frame_model(
    backbone: str = "resnet50", pretrained: bool = True, freeze_backbone: bool = True,
    num_classes: int = 1,
) -> nn.Module:
    """num_classes=1 -> logit binario (Baseline A). >1 -> cabeza multi-clase
    para distractores (avalancha/nube/niebla/...); el pipeline usa P(avalancha)."""
    import timm

    model = timm.create_model(backbone, pretrained=pretrained, num_classes=num_classes)
    if freeze_backbone:
        for name, p in model.named_parameters():
            # La cabeza final de timm suele llamarse fc / classifier / head.
            if not any(k in name for k in ("fc.", "classifier.", "head.")):
                p.requires_grad = False
    return model


def count_trainable(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def predict_proba(model: nn.Module, batch: torch.Tensor) -> torch.Tensor:
    model.eval()
    with torch.inference_mode():
        logits = model(batch).reshape(-1)
        return torch.sigmoid(logits)
