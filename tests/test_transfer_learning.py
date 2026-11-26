"""Transfer learning: feature extraction vs fine-tuning parcial."""

import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.training.model import (
    build_frame_model,
    count_trainable,
    param_groups,
)


def test_feature_extraction_freezes_backbone():
    m = build_frame_model("resnet18", pretrained=False, freeze_backbone=True)
    total = sum(p.numel() for p in m.parameters())
    trainable = count_trainable(m)
    assert trainable < total * 0.05  # solo la cabeza
    # el backbone no recibe gradiente
    x = torch.zeros(4, 3, 32, 32)
    m(x).sum().backward()
    for name, p in m.named_parameters():
        if p.requires_grad:
            continue
        assert p.grad is None or torch.all(p.grad == 0), name


def test_partial_finetune_unfreezes_only_prefix():
    m = build_frame_model("resnet18", pretrained=False, freeze_backbone="partial",
                          unfreeze_prefixes=["layer4"])
    assert count_trainable(m) > count_trainable(
        build_frame_model("resnet18", pretrained=False, freeze_backbone=True))
    assert count_trainable(m) < sum(p.numel() for p in m.parameters())
    for name, p in m.named_parameters():
        if name.startswith("layer4") or name.startswith("fc"):
            assert p.requires_grad, name
        else:
            assert not p.requires_grad, name


def test_param_groups_have_two_lrs():
    m = build_frame_model("resnet18", pretrained=False, freeze_backbone="partial",
                          unfreeze_prefixes=["layer4"])
    groups = param_groups(m, lr_head=3e-4, lr_backbone=3e-5)
    names = [g["name"] for g in groups]
    assert names == ["head", "backbone"]
    assert groups[0]["lr"] > groups[1]["lr"]
