"""Dataset de distractores estilo imagefolder para la cabeza multi-clase.

Estructura:
  root/<clase>/*.jpg  (p. ej. avalanche/, cloud/, fog/, blizzard/, clear_mountain/)
Las clases son los nombres de subcarpeta; el indice se fija por orden
alfabetico y se guarda en class_to_idx.json para reproducibilidad en tesis.
Reutiliza el preprocesado ImageNet de training/uibk.py.
"""

from __future__ import annotations

import json
from pathlib import Path

import torch
from PIL import Image

from .uibk import preprocess_image

EXTS = ("*.jpg", "*.jpeg", "*.png", "*.webp")


def discover(root: str | Path) -> tuple[list[tuple[Path, int]], dict[str, int]]:
    r = Path(root)
    classes = sorted(p.name for p in r.iterdir() if p.is_dir())
    if not classes:
        raise ValueError(f"Sin subcarpetas de clase en {r}")
    c2i = {c: i for i, c in enumerate(classes)}
    items: list[tuple[Path, int]] = []
    for cls in classes:
        for ext in EXTS:
            for p in sorted((r / cls).glob(ext)):
                items.append((p, c2i[cls]))
    if not items:
        raise ValueError(f"Sin imagenes en {r}")
    return items, c2i


class DistractorDataset(torch.utils.data.Dataset):
    def __init__(self, items: list[tuple[Path, int]], image_size: int = 224, train: bool = False):
        self.items = list(items)
        self.image_size = image_size
        self.train = train

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, i: int):
        p, y = self.items[i]
        x = preprocess_image(Image.open(p).convert("RGB"), self.image_size, self.train)
        return x, torch.tensor(int(y), dtype=torch.long)
