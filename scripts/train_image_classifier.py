"""Entrena Baseline A (UIBK binario). Uso:
  python scripts/train_image_classifier.py --config configs/train.yaml [--dry-run]
--dry-run: verifica datos + 1 forward sin entrenar (para CI / tesis).
Guarda outputs/train/baseline-a/{best.pt, metrics.json, config.yaml}.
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

from avalanche_detector.training import metrics as M
from avalanche_detector.training.model import build_frame_model, count_trainable
from avalanche_detector.training.uibk import UIBKDataset, load_items


def set_seed(s: int) -> None:
    random.seed(s)
    torch.manual_seed(s)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(s)


try:
    from tqdm import tqdm as _tqdm
except ImportError:  # pragma: no cover
    _tqdm = None


def stratified_split(items, val_fraction: float, seed: int):
    pos = [it for it in items if it[1] == 1]
    neg = [it for it in items if it[1] == 0]
    rng = random.Random(seed)
    rng.shuffle(pos)
    rng.shuffle(neg)
    vp, vn = int(len(pos) * val_fraction), int(len(neg) * val_fraction)
    val = pos[:vp] + neg[:vn]
    train = pos[vp:] + neg[vn:]
    rng.shuffle(train)
    rng.shuffle(val)
    return train, val


@torch.no_grad()
def evaluate(model, loader, device) -> tuple[dict, list[int], list[float]]:
    model.eval()
    yt, ys = [], []
    for x, y in loader:
        x = x.to(device)
        p = torch.sigmoid(model(x).reshape(-1)).float().cpu().tolist()
        ys.extend(p)
        yt.extend([int(v) for v in y.tolist()])
    return M.frame_metrics(yt, ys), yt, ys


def main() -> int:
    ap = argparse.ArgumentParser(description="Entrenar Baseline A (UIBK binario)")
    ap.add_argument("--config", default="configs/train.yaml")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--data-root", default=None)
    ap.add_argument("--epochs", type=int, default=None)
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[1]
    cfg = yaml.safe_load((root / args.config).read_text(encoding="utf-8"))
    if args.data_root:
        cfg["data_root"] = args.data_root
    if args.epochs is not None:
        cfg["epochs"] = args.epochs
    set_seed(int(cfg.get("seed", 42)))

    device = cfg.get("device", "auto")
    device = "cuda" if (device == "auto" and torch.cuda.is_available()) else ("cpu" if device == "auto" else device)
    print(f"device={device} backbone={cfg['backbone']} freeze={cfg['freeze_backbone']}")

    data_root = Path(cfg["data_root"])
    if not (data_root / "images").exists():
        print(f"ERROR: no existe {data_root}/images. Ver docs/DATASETS.md (descarga manual del zip UIBK).")
        return 2
    train_items = load_items(data_root, "train") or load_items(data_root, None)
    test_items = load_items(data_root, "test")
    if not train_items:
        print("ERROR: sin imagenes de entrenamiento.")
        return 2
    print(f"train_items={len(train_items)} test_items={len(test_items)}")

    freeze = cfg.get("freeze_backbone", True)
    if freeze == "partial":
        freeze = "partial"
    else:
        freeze = bool(freeze)
    model = build_frame_model(cfg.get("backbone", "resnet50"),
                              bool(cfg.get("pretrained", True)),
                              freeze,
                              num_classes=int(cfg.get("num_classes", 1)),
                              unfreeze_prefixes=cfg.get("unfreeze_prefixes"))
    print(f"parametros_entrenables={count_trainable(model)} (freeze={freeze})")

    if args.dry_run:
        model.eval()
        import tempfile
        from PIL import Image as PILImage

        with tempfile.TemporaryDirectory() as td:
            for cls in ("glide", "none"):
                (Path(td) / "images" / cls).mkdir(parents=True, exist_ok=True)
            for i, cls in enumerate(["glide", "none"]):
                PILImage.new("RGB", (64, 64), (200, 200, 200)).save(
                    Path(td) / "images" / cls / f"x{i}.jpg")
            items = load_items(td, None)
            assert len(items) == 2, items
            ds = UIBKDataset(items, image_size=64, train=False)
            x, y = ds[0]
            assert tuple(x.shape) == (3, 64, 64), x.shape
            with torch.inference_mode():
                out = model(x.unsqueeze(0))
            assert tuple(out.shape) == (1, 1), out.shape
        print("dry-run OK (datos + forward)")
        return 0

    train_items, val_items = stratified_split(train_items, float(cfg.get("val_fraction", 0.15)), int(cfg.get("seed", 42)))
    print(f"split: train={len(train_items)} val={len(val_items)}")
    img_size = int(cfg.get("image_size", 224))
    bs = int(cfg.get("batch_size", 32))
    train_loader = torch.utils.data.DataLoader(
        UIBKDataset(train_items, img_size, train=True), batch_size=bs, shuffle=True,
        num_workers=int(cfg.get("num_workers", 4)),
        pin_memory=(device == "cuda"))
    val_loader = torch.utils.data.DataLoader(
        UIBKDataset(val_items, img_size, train=False), batch_size=bs,
        num_workers=int(cfg.get("num_workers", 4)),
        pin_memory=(device == "cuda"))

    n_pos = sum(y for _, y in train_items)
    pos_weight = torch.tensor([(len(train_items) - n_pos) / max(n_pos, 1)], device=device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    # Learning rate diferenciado: cabeza mas alto que backbone descongelado.
    from avalanche_detector.training.model import param_groups

    groups = param_groups(model, lr_head=float(cfg.get("lr", 3e-4)),
                          lr_backbone=float(cfg.get("lr_backbone", 3e-5)))
    opt = torch.optim.AdamW(groups, weight_decay=float(cfg.get("weight_decay", 1e-4)))
    use_amp = bool(cfg.get("amp", True)) and device == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)
    model.to(device)

    out_dir = root / cfg.get("output_dir", "outputs/train/baseline-a")
    out_dir.mkdir(parents=True, exist_ok=True)
    run_log = open(out_dir / "console.log", "w", encoding="utf-8")  # la consola va SIN pipe; tqdm necesita TTY

    def emit(msg: str) -> None:
        print(msg, flush=True)
        run_log.write(msg + "\n")
        run_log.flush()

    best_f1, best_state, patience, log = -1.0, None, 0, []
    for epoch in range(1, int(cfg.get("epochs", 15)) + 1):
        model.train()
        total, n = 0.0, 0
        nb = len(train_loader)
        if _tqdm is not None:
            pbar = _tqdm(train_loader, desc=f"[ep{epoch}/{cfg.get('epochs', 15)}|{device}]",
                         unit="batch", leave=True)
        else:  # pragma: no cover - fallback sin tqdm
            pbar = None
        for bi, (x, y) in enumerate(train_loader if pbar is None else pbar, 1):
            x, y = x.to(device), y.to(device).reshape(-1, 1)
            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=use_amp):
                logits = model(x).reshape(-1, 1)
                loss = criterion(logits, y)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            total += loss.item() * len(x)
            n += len(x)
            if pbar is not None:
                pbar.set_postfix(loss=f"{loss.item():.4f}")
            elif bi % 10 == 0 or bi == nb:
                print(f"\r  [ep{epoch}] batch {bi}/{nb} loss={loss.item():.4f}",
                      end="", flush=True)
        if pbar is not None:
            pbar.close()
        else:  # pragma: no cover
            print()
        vm, _, _ = evaluate(model, val_loader, device)
        log.append({"epoch": epoch, "train_loss": round(total / max(n, 1), 4), **{f"val_{k}": v for k, v in vm.items() if k in ("accuracy", "precision", "recall", "f1")}})
        emit(f"epoch {epoch}: loss={total/max(n,1):.4f} val={vm['accuracy']}/{vm['precision']}/{vm['recall']}/{vm['f1']}")
        if vm["f1"] > best_f1:
            best_f1, best_state, patience = vm["f1"], copy.deepcopy(model.state_dict()), 0
        else:
            patience += 1
            if patience >= int(cfg.get("early_stopping_patience", 4)):
                print(f"early stopping (best f1={best_f1:.4f})")
                break

    assert best_state is not None
    torch.save({"backbone": cfg.get("backbone", "resnet50"), "state_dict": best_state,
                "image_size": img_size}, out_dir / "best.pt")
    (out_dir / "config.yaml").write_text(Path(root / args.config).read_text(encoding="utf-8"), encoding="utf-8")
    with open(out_dir / "log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0]))
        w.writeheader()
        w.writerows(log)
    final_vm, _, _ = evaluate(model, val_loader, device)
    (out_dir / "metrics.json").write_text(json.dumps({"best_val_f1": best_f1, "final_val": final_vm}, indent=2), encoding="utf-8")
    emit(f"OK -> {out_dir}/best.pt (best_val_f1={best_f1:.4f})")
    run_log.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
