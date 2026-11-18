"""Dataset UIBK para Baseline A (binario: avalanche vs none).

Layout esperado (ver docs/DATASETS.md):
  root/images/{glide,loose,slab,none}/*.jpg
  root/train.txt, root/test.txt (una ruta relativa por linea, opcional)

Mapeo binario: glide/loose/slab -> 1, none -> 0.
Si existen train.txt/test.txt se respetan; si no, se descubre por carpetas.
"""

from __future__ import annotations

from pathlib import Path

import torch
from PIL import Image

POSITIVE = {"glide", "loose", "slab"}
NEGATIVE = "none"
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def label_of(class_name: str) -> int:
    if class_name in POSITIVE:
        return 1
    if class_name == NEGATIVE:
        return 0
    raise ValueError(f"Clase desconocida: {class_name}")


def _resolve(root: Path, line: str) -> Path:
    """train.txt usa rutas tipo '/glide/x.jpg' pero los archivos viven en
    images/glide/x.jpg. Prueba candidatos en orden."""
    stripped = line.lstrip("/\\")
    candidates = [root / stripped, root / "images" / stripped]
    for p in candidates:
        if p.exists():
            return p
    return candidates[1]  # mejor apuesta para mensajes de error


def _read_split_file(root: Path, split_file: Path) -> list[tuple[Path, int]]:
    items: list[tuple[Path, int]] = []
    for line in split_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        p = _resolve(root, line)
        # La clase es la primera carpeta util: glide/loose/slab/none.
        cls = next((c for c in Path(line).parts if c in POSITIVE or c == NEGATIVE), "")
        items.append((p, label_of(cls)))
    return items


def _discover(root: Path) -> list[tuple[Path, int]]:
    items: list[tuple[Path, int]] = []
    for cls in sorted([*POSITIVE, NEGATIVE]):
        d = root / "images" / cls
        if not d.exists():
            continue
        for ext in ("*.jpg", "*.jpeg", "*.png"):
            for p in sorted(d.glob(ext)):
                items.append((p, label_of(cls)))
    return items


def load_items(root: str | Path, split: str | None = None) -> list[tuple[Path, int]]:
    """Carga items para split ('train'/'test') o todo si split es None."""
    r = Path(root)
    if split in ("train", "test"):
        sf = r / f"{split}.txt"
        if sf.exists():
            return _read_split_file(r, sf)
    all_items = _discover(r)
    if split is None:
        return all_items
    # Sin archivo de split: partir no aqui (lo hace el script con seed).
    return all_items


def preprocess_image(img: Image.Image, image_size: int = 224, train: bool = False) -> torch.Tensor:
    """Resize + flip horizontal aleatorio (train) + normalizacion ImageNet. Sin torchvision."""
    import random

    img = img.convert("RGB")
    if train and random.random() < 0.5:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    img = img.resize((image_size, image_size), Image.BILINEAR)
    import numpy as np

    arr = np.asarray(img, dtype="float32") / 255.0  # HWC
    mean = np.array(IMAGENET_MEAN, dtype="float32")
    std = np.array(IMAGENET_STD, dtype="float32")
    arr = (arr - mean) / std
    t = torch.from_numpy(arr).permute(2, 0, 1).contiguous().float()
    return t


class UIBKDataset(torch.utils.data.Dataset):
    def __init__(self, items: list[tuple[Path, int]], image_size: int = 224, train: bool = False):
        self.items = list(items)
        self.image_size = image_size
        self.train = train

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, i: int):
        p, y = self.items[i]
        img = Image.open(p).convert("RGB")
        x = preprocess_image(img, self.image_size, self.train)
        return x, torch.tensor(float(y), dtype=torch.float32)
