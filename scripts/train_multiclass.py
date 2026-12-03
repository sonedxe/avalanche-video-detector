"""Entrena la cabeza multi-clase de distractores (avalancha vs fenomenos parecidos).

Clases (data/multiclass): avalanche, snow_none, fog, ice, landslide_like.
Objetivo: que el modelo aprenda a DESCARTAR nubosidad/hielo/deslizamiento en vez
de solo reconocer avalanchas. El pipeline usa P(avalancha) del softmax.

Uso:
  python scripts/train_multiclass.py --config configs/train_multiclass.yaml
  python scripts/train_multiclass.py --dry-run
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import random
import sys
from pathlib import Path

import torch
import torch.nn as nn
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.training.distractors import DistractorDataset, discover
from avalanche_detector.training.model import build_frame_model, count_trainable, param_groups

ROOT = Path(__file__).resolve().parents[1]


def set_seed(s: int) -> None:
    random.seed(s)
    torch.manual_seed(s)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(s)


def split_items(items, val_fraction: float, seed: int):
    by_cls: dict[int, list] = {}
    for p, y in items:
        by_cls.setdefault(y, []).append((p, y))
    rng = random.Random(seed)
    train, val = [], []
    for y, lst in by_cls.items():
        rng.shuffle(lst)
        k = max(1, int(len(lst) * val_fraction))
        val += lst[:k]
        train += lst[k:]
    rng.shuffle(train)
    rng.shuffle(val)
    return train, val


def macro_f1(y_true: list[int], y_pred: list[int], n_classes: int) -> tuple[float, dict]:
    per = {}
    f1s = []
    for c in range(n_classes):
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == c and p == c)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != c and p == c)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == c and p != c)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        per[c] = {"precision": round(prec, 3), "recall": round(rec, 3), "f1": round(f1, 3)}
        f1s.append(f1)
    return sum(f1s) / len(f1s), per


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/train_multiclass.yaml")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = yaml.safe_load((ROOT / args.config).read_text(encoding="utf-8"))
    set_seed(int(cfg.get("seed", 42)))
    device = "cuda" if (cfg.get("device", "auto") == "auto" and torch.cuda.is_available()) else "cpu"

    if args.dry_run:
        m = build_frame_model("resnet18", pretrained=False, freeze_backbone=True, num_classes=5)
        m.eval()
        with torch.inference_mode():
            out = m(torch.zeros(2, 3, 64, 64))
        assert tuple(out.shape) == (2, 5)
        f1, per = macro_f1([0, 1, 2], [0, 2, 2], 3)
        assert 0.0 <= f1 <= 1.0 and len(per) == 3
        print("dry-run OK")
        return 0

    items, c2i = discover(ROOT / cfg.get("data_root", "data/multiclass"))
    classes = [c for c, _ in sorted(c2i.items(), key=lambda kv: kv[1])]
    print(f"clases={classes} total={len(items)}")
    train_items, val_items = split_items(items, float(cfg.get("val_fraction", 0.15)),
                                        int(cfg.get("seed", 42)))
    print(f"split: train={len(train_items)} val={len(val_items)}")

    img_size = int(cfg.get("image_size", 224))
    bs = int(cfg.get("batch_size", 24))
    nw = int(cfg.get("num_workers", 4))
    train_loader = torch.utils.data.DataLoader(
        DistractorDataset(train_items, img_size, train=True), batch_size=bs, shuffle=True,
        num_workers=nw, pin_memory=(device == "cuda"))
    val_loader = torch.utils.data.DataLoader(
        DistractorDataset(val_items, img_size, train=False), batch_size=bs,
        num_workers=nw, pin_memory=(device == "cuda"))

    freeze = cfg.get("freeze_backbone", "partial")
    model = build_frame_model(cfg.get("backbone", "resnet50"),
                              bool(cfg.get("pretrained", True)),
                              freeze if freeze == "partial" else bool(freeze),
                              num_classes=len(classes),
                              unfreeze_prefixes=cfg.get("unfreeze_prefixes"))
    print(f"parametros_entrenables={count_trainable(model)}")
    model.to(device)

    groups = param_groups(model, float(cfg.get("lr", 3e-4)),
                          float(cfg.get("lr_backbone", 3e-5)))
    opt = torch.optim.AdamW(groups, weight_decay=float(cfg.get("weight_decay", 1e-4)))
    criterion = nn.CrossEntropyLoss()
    use_amp = bool(cfg.get("amp", True)) and device == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    out_dir = ROOT / cfg.get("output_dir", "outputs/train/multiclass")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "classes.json").write_text(json.dumps(classes), encoding="utf-8")

    try:
        from tqdm import tqdm
    except ImportError:
        tqdm = None

    best_f1, best_state, patience, log = -1.0, None, 0, []
    for epoch in range(1, int(cfg.get("epochs", 10)) + 1):
        model.train()
        total, seen = 0.0, 0
        it = tqdm(train_loader, desc=f"[ep{epoch}|{device}]", unit="batch", leave=True) \
            if tqdm else train_loader
        for x, y in it:
            x, y = x.to(device), y.to(device)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=use_amp):
                loss = criterion(model(x), y)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            total += loss.item() * len(x)
            seen += len(x)
            if tqdm:
                it.set_postfix(loss=f"{loss.item():.3f}")

        model.eval()
        yt, yp = [], []
        with torch.inference_mode():
            for x, y in val_loader:
                pred = model(x.to(device)).argmax(1).cpu().tolist()
                yp.extend(pred)
                yt.extend(y.tolist())
        f1, per = macro_f1(yt, yp, len(classes))
        acc = sum(1 for t, p in zip(yt, yp) if t == p) / len(yt)
        log.append({"epoch": epoch, "loss": round(total / max(seen, 1), 4),
                    "val_acc": round(acc, 4), "val_macro_f1": round(f1, 4)})
        print(f"epoch {epoch}: loss={total/max(seen,1):.4f} acc={acc:.4f} macroF1={f1:.4f}",
              flush=True)
        print(f"  por clase: {per}", flush=True)
        if f1 > best_f1:
            best_f1, patience = f1, 0
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            patience += 1
            if patience >= int(cfg.get("early_stopping_patience", 3)):
                print(f"early stopping (best macroF1={best_f1:.4f})")
                break

    assert best_state is not None
    torch.save({"backbone": cfg.get("backbone", "resnet50"), "state_dict": best_state,
                "classes": classes, "image_size": img_size}, out_dir / "best.pt")
    with open(out_dir / "log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0]))
        w.writeheader()
        w.writerows(log)
    (out_dir / "metrics.json").write_text(json.dumps(
        {"best_val_macro_f1": best_f1, "classes": classes}, indent=2), encoding="utf-8")
    print(f"OK -> {out_dir}/best.pt (macroF1={best_f1:.4f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
