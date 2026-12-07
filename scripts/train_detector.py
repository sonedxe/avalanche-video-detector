"""Entrena el DETECTOR local de avalancha sobre recortes de UIBK.

Entrada: data/detector/{train,val,test}/{pos,neg} (160 px)
Modelo: ResNet18 preentrenado (rápido, cabe en 6 GB) con cabeza binaria.
Salida: outputs/train/detector/best.pt + metrics.json
Uso: python scripts/train_detector.py [--epochs 6]
"""

from __future__ import annotations

import argparse
import copy
import json
import random
import sys
from pathlib import Path

import torch
import torch.nn as nn
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from avalanche_detector.training.model import build_frame_model, count_trainable  # noqa: E402
from avalanche_detector.training.uibk import preprocess_image  # noqa: E402

DATA = ROOT / "data/detector"
OUT = ROOT / "outputs/train/detector"


class CropDataset(torch.utils.data.Dataset):
    def __init__(self, split: str, size: int = 160, train: bool = False):
        self.items = [(p, 1) for p in sorted((DATA / split / "pos").glob("*.jpg"))]
        self.items += [(p, 0) for p in sorted((DATA / split / "neg").glob("*.jpg"))]
        self.size = size
        self.train = train

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        p, y = self.items[i]
        x = preprocess_image(Image.open(p), self.size, self.train)
        return x, torch.tensor(float(y))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--size", type=int, default=160)
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--lr", type=float, default=3e-4)
    args = ap.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    random.seed(42)
    torch.manual_seed(42)
    tr = torch.utils.data.DataLoader(CropDataset("train", args.size, True),
                                     batch_size=args.bs, shuffle=True, num_workers=4,
                                     pin_memory=True)
    va = torch.utils.data.DataLoader(CropDataset("val", args.size),
                                     batch_size=args.bs, num_workers=4, pin_memory=True)
    te = torch.utils.data.DataLoader(CropDataset("test", args.size),
                                     batch_size=args.bs, num_workers=4, pin_memory=True)

    model = build_frame_model("resnet18", pretrained=True, freeze_backbone=False,
                              num_classes=1).to(device)
    print(f"parametros={count_trainable(model)}")
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    crit = nn.BCEWithLogitsLoss()
    scaler = torch.amp.GradScaler("cuda", enabled=(device == "cuda"))

    OUT.mkdir(parents=True, exist_ok=True)
    best = (-1.0, None)
    for epoch in range(1, args.epochs + 1):
        model.train()
        tot, seen = 0.0, 0
        for x, y in tr:
            x, y = x.to(device), y.to(device)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device == "cuda")):
                loss = crit(model(x).reshape(-1), y)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            tot += loss.item() * len(x)
            seen += len(x)
        model.eval()
        tp = fp = fn = tn = 0
        with torch.inference_mode():
            for x, y in va:
                p = torch.sigmoid(model(x.to(device)).reshape(-1)).cpu()
                for pi, yi in zip(p.tolist(), y.tolist()):
                    pred = pi >= 0.5
                    if pred and yi == 1:
                        tp += 1
                    elif pred and yi == 0:
                        fp += 1
                    elif not pred and yi == 1:
                        fn += 1
                    else:
                        tn += 1
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        print(f"epoch {epoch}: loss={tot/seen:.4f} val_prec={prec:.3f} rec={rec:.3f} f1={f1:.3f}")
        if f1 > best[0]:
            best = (f1, copy.deepcopy(model.state_dict()))

    model.load_state_dict(best[1])
    model.eval()
    tp = fp = fn = tn = 0
    with torch.inference_mode():
        for x, y in te:
            p = torch.sigmoid(model(x.to(device)).reshape(-1)).cpu()
            for pi, yi in zip(p.tolist(), y.tolist()):
                pred = pi >= 0.5
                tp += int(pred and yi == 1)
                fp += int(pred and yi == 0)
                fn += int(not pred and yi == 1)
                tn += int(not pred and yi == 0)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    print(f"TEST: prec={prec:.3f} rec={rec:.3f} f1={f1:.3f} (n={tp+fp+fn+tn})")
    torch.save({"backbone": "resnet18", "state_dict": best[1], "image_size": args.size},
               OUT / "best.pt")
    (OUT / "metrics.json").write_text(json.dumps(
        {"val_f1": best[0], "test": {"precision": round(prec, 3), "recall": round(rec, 3),
                                     "f1": round(f1, 3)}}, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
