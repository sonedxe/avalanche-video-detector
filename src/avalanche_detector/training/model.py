"""Backbone vision-only FIJO para la tesis + cabeza lineal.

Transfer learning en dos variantes (ambas son transfer learning):
- ``freeze_backbone=True``  -> *feature extraction*: backbone congelado, solo
  se entrena la cabeza. Barato y resistente al sobreajuste con pocos datos.
- ``freeze_backbone="partial"`` -> *fine-tuning*: se descongelan los bloques
  indicados (p. ej. ``layer4``) con learning rate bajo, adaptando las
  features al dominio de la webcam andina.

Modelo base: ResNet50 preentrenado en ImageNet (fiel a Fox et al. 2024).
SigLIP queda como referencia zero-shot congelada, no como modelo principal.
"""

from __future__ import annotations

import torch
import torch.nn as nn

HEAD_KEYS = ("fc.", "classifier.", "head.")


def _is_head(name: str) -> bool:
    return any(k in name for k in HEAD_KEYS)


def build_frame_model(
    backbone: str = "resnet50", pretrained: bool = True,
    freeze_backbone: bool | str = True,
    num_classes: int = 1,
    unfreeze_prefixes: list[str] | None = None,
) -> nn.Module:
    """freeze_backbone:
    True -> solo cabeza entrenable (feature extraction).
    False -> todo entrenable (fine-tuning completo).
    "partial" -> cabeza + las capas cuyo nombre empiece por `unfreeze_prefixes`.
    """
    import timm

    model = timm.create_model(backbone, pretrained=pretrained, num_classes=num_classes)

    if freeze_backbone is True:
        for name, p in model.named_parameters():
            if not _is_head(name):
                p.requires_grad = False
    elif freeze_backbone == "partial":
        prefixes = tuple(unfreeze_prefixes or ["layer4"])
        for name, p in model.named_parameters():
            p.requires_grad = _is_head(name) or name.startswith(prefixes)
    # freeze_backbone False -> todo entrenable
    return model


def param_groups(model: nn.Module, lr_head: float, lr_backbone: float) -> list[dict]:
    """Grupos de parámetros con learning rate diferenciado (cabeza > backbone)."""
    head, backbone = [], []
    for name, p in model.named_parameters():
        if not p.requires_grad:
            continue
        (head if _is_head(name) else backbone).append(p)
    groups = [{"params": head, "lr": lr_head, "name": "head"}]
    if backbone:
        groups.append({"params": backbone, "lr": lr_backbone, "name": "backbone"})
    return groups


def count_trainable(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def predict_proba(model: nn.Module, batch: torch.Tensor) -> torch.Tensor:
    model.eval()
    with torch.inference_mode():
        logits = model(batch).reshape(-1)
        return torch.sigmoid(logits)
