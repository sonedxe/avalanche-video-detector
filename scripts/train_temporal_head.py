"""Entrena Baseline B (GRU sobre features cacheados). Uso:
  python scripts/train_temporal_head.py --config configs/train_temporal.yaml [--dry-run]
Entrena con clips del manifest (splits por video). Guarda best.pt + metrics.json.
--dry-run: features sinteticos, 2 epocas en CPU (para CI/tesis).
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
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.training.clips import build_clip_index, check_no_leakage
from avalanche_detector.training.metrics import frame_metrics
from avalanche_detector.training.temporal import TemporalHead
from avalanche_detector.video_io import get_metadata


def set_seed(s: int) -> None:
    random.seed(s)
    torch.manual_seed(s)


def clips_to_tensors(clips, feat_cache, clip_fps: float):
    """Recorta features por timestamps -> (T, D) por clip + etiqueta por clip."""
    import math

    X, y = [], []
    for c in clips:
        entry = feat_cache[c["video"]]
        times, feats = entry["times"], entry["features"]
        # indices cuyo timestamp cae en [t0, t1]
        idx = [i for i, t in enumerate(times) if c["t0"] - 1e-9 <= t <= c["t1"] + 1e-9]
        if not idx:
            continue
        X.append(feats[idx])
        T = len(idx)
        y.append(torch.full((T,), float(c["label"])))
    if not X:
        return torch.zeros(0), torch.zeros(0)
    # Pad a T maximo del lote (el GRU acepta variable con padding + mascara simple:
    # aqui recortamos al minimo para el MVP).
    Tmin = min(t.shape[0] for t in X)
    X = torch.stack([t[:Tmin] for t in X])
    y = torch.stack([t[:Tmin] for t in y])
    return X, y


def main() -> int:
    ap = argparse.ArgumentParser(description="Entrenar cabeza temporal (Baseline B)")
    ap.add_argument("--config", default="configs/train_temporal.yaml")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[1]
    cfg = yaml.safe_load((root / args.config).read_text(encoding="utf-8"))
    set_seed(int(cfg.get("seed", 42)))
    device = "cuda" if (cfg.get("device", "auto") == "auto" and torch.cuda.is_available()) else "cpu"

    if args.dry_run:
        head = TemporalHead(feat_dim=32, hidden=16)
        opt = torch.optim.AdamW(head.parameters(), lr=1e-3)
        crit = nn.BCEWithLogitsLoss()
        for _ in range(2):
            xb = torch.randn(4, 8, 32)
            yb = torch.randint(0, 2, (4, 8)).float()
            opt.zero_grad()
            loss = crit(head(xb), yb)
            loss.backward()
            opt.step()
        assert head(torch.randn(2, 8, 32)).shape == (2, 8)
        print("dry-run OK (GRU forward + 2 pasos)")
        return 0

    manifest = yaml.safe_load((root / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    durations = {}
    for video in manifest:
        vpath = root / "data/exp1" / video
        if vpath.exists():
            durations[video] = get_metadata(vpath).duration_seconds
    clips = build_clip_index(manifest, durations, float(cfg.get("clip_len", 4.0)),
                             float(cfg.get("stride", 2.0)),
                             int(cfg.get("neg_windows_per_video", 4)),
                             float(cfg.get("neg_margin", 2.0)))
    print(f"clips={len(clips)} pos={sum(c['label'] for c in clips)}")
    assert check_no_leakage(clips, set(), set())

    feat_dir = root / cfg.get("features_dir", "outputs/train/features")
    cache = {}
    for video in {c["video"] for c in clips}:
        p = feat_dir / f"{Path(video).stem}.pt"
        if not p.exists():
            print(f"ERROR: falta {p}. Ejecuta scripts/cache_frame_features.py primero.")
            return 2
        cache[video] = torch.load(str(p), map_location="cpu")

    # Split por video: con 1 sola fuente piloto, entrena en todos menos video_006
    # (reserva como eval honesto a nivel video). Temporal hasta ampliar dataset.
    eval_videos = {"video_006.mp4"}
    train_clips = [c for c in clips if c["video"] not in eval_videos]
    eval_clips = [c for c in clips if c["video"] in eval_videos]
    assert check_no_leakage(train_clips, {c["video"] for c in train_clips}, eval_videos)
    Xtr, ytr = clips_to_tensors(train_clips, cache, float(cfg.get("clip_fps", 2.0)))
    Xev, yev = clips_to_tensors(eval_clips, cache, float(cfg.get("clip_fps", 2.0)))
    print(f"train {tuple(Xtr.shape)} eval {tuple(Xev.shape)}")
    if Xtr.numel() == 0 or Xev.numel() == 0:
        print("ERROR: clips vacios (revisa features o manifest).")
        return 2

    head = TemporalHead(feat_dim=Xtr.shape[2], hidden=int(cfg.get("hidden", 64)),
                        layers=int(cfg.get("layers", 1))).to(device)
    opt = torch.optim.AdamW(head.parameters(), lr=float(cfg.get("lr", 1e-3)))
    crit = nn.BCEWithLogitsLoss()
    Xtr, ytr, Xev, yev = Xtr.to(device), ytr.to(device), Xev.to(device), yev.to(device)

    out_dir = root / cfg.get("output_dir", "outputs/train/baseline-b")
    out_dir.mkdir(parents=True, exist_ok=True)
    best_f1, best_state = -1.0, None
    bs = int(cfg.get("batch_size", 8))
    for epoch in range(1, int(cfg.get("epochs", 20)) + 1):
        head.train()
        perm = torch.randperm(len(Xtr))
        total = 0.0
        for i in range(0, len(Xtr), bs):
            xb, yb = Xtr[perm[i : i + bs]], ytr[perm[i : i + bs]]
            opt.zero_grad()
            loss = crit(head(xb), yb)
            loss.backward()
            opt.step()
            total += loss.item() * len(xb)
        head.eval()
        with torch.inference_mode():
            pv = torch.sigmoid(head(Xev)).reshape(-1).tolist()
            tv = yev.reshape(-1).int().tolist()
        m = frame_metrics(tv, pv)
        print(f"epoch {epoch}: loss={total/len(Xtr):.4f} eval_f1={m['f1']} acc={m['accuracy']}")
        if m["f1"] > best_f1:
            best_f1, best_state = m["f1"], {k: v.cpu() for k, v in head.state_dict().items()}

    torch.save({"state_dict": best_state, "feat_dim": Xtr.shape[2],
                "hidden": int(cfg.get("hidden", 64)), "clip_fps": float(cfg.get("clip_fps", 2.0))},
               out_dir / "best.pt")
    (out_dir / "metrics.json").write_text(json.dumps({"best_eval_f1": best_f1,
        "eval_videos": sorted(eval_videos)}, indent=2), encoding="utf-8")
    print(f"OK -> {out_dir}/best.pt (best_eval_f1={best_f1:.4f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
