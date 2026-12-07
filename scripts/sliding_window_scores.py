"""Inferencia con ventana deslizante del detector local sobre nuestros videos.

Para cada fotograma (1 FPS) se evalúan ventanas de 160 px con paso 80 sobre la
mitad inferior del cuadro (evita cielo), y se toma la probabilidad máxima.
El resultado es una curva por video que dice "en qué fotograma hay una
avalancha en algún lugar de la ladera".

Salida: outputs/exp-detector/curves.csv + AUC por video
Uso: python scripts/sliding_window_scores.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import torch
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from avalanche_detector import sampling  # noqa: E402
from avalanche_detector.training.model import build_frame_model  # noqa: E402
from avalanche_detector.training.uibk import preprocess_image  # noqa: E402
from avalanche_detector.video_io import extract_frames_at_timestamps, get_metadata  # noqa: E402

WIN = 160
STRIDE = 80
Y_TOP = 0.20  # evita cielo


def auc(y, s):
    y = np.asarray(y)
    if y.sum() == 0 or (1 - y).sum() == 0:
        return None
    order = np.argsort(s)
    ranks = np.empty(len(s), dtype=float)
    ranks[order] = np.arange(1, len(s) + 1)
    n1, n0 = y.sum(), len(y) - y.sum()
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def main() -> int:
    ckpt = torch.load(str(ROOT / "outputs/train/detector/best.pt"),
                      map_location="cpu", weights_only=False)
    model = build_frame_model(ckpt.get("backbone", "resnet18"), pretrained=False,
                              freeze_backbone=False, num_classes=1)
    model.load_state_dict(ckpt["state_dict"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device).eval()
    size = int(ckpt.get("image_size", WIN))

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    out = ROOT / "outputs/exp-detector"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for video in sorted(gt):
        path = ROOT / "data/exp1" / video
        dur = get_metadata(path).duration_seconds
        ts = sampling.uniform_timestamps(dur, 1.0)
        frames = extract_frames_at_timestamps(path, ts)
        scores = []
        for img in frames:
            w, h = img.size
            y0 = int(h * Y_TOP)
            patches = []
            for y in range(y0, max(y0 + 1, h - size // 2), STRIDE):
                for x in range(0, max(1, w - size // 2), STRIDE):
                    box = (x, y, min(w, x + size), min(h, y + size))
                    if box[2] - box[0] < 40 or box[3] - box[1] < 40:
                        continue
                    patches.append(preprocess_image(img.crop(box), size, False))
            if not patches:
                scores.append(0.0)
                continue
            best = 0.0
            with torch.inference_mode():
                for i in range(0, len(patches), 128):
                    x = torch.stack(patches[i : i + 128]).to(device)
                    best = max(best, float(torch.sigmoid(model(x).reshape(-1)).max()))
            scores.append(best)
        ivs = [tuple(x) for x in gt[video].get("intervals", [])]
        amb = [tuple(x) for x in gt[video].get("ambiguous", [])]
        y, s = [], []
        for t, sc in zip(ts, scores):
            if any(a <= t <= b for a, b in amb):
                continue
            y.append(1 if any(a <= t <= b for a, b in ivs) else 0)
            s.append(sc)
        a = auc(y, s)
        print(f"{video}: AUC={'n/a' if a is None else f'{a:.3f}'} max={max(scores):.3f}", flush=True)
        for t, sc in zip(ts, scores):
            rows.append([video, f"{t:.2f}", f"{sc:.4f}"])
    with open(out / "curves.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "t", "score"])
        w.writerows(rows)
    print(f"-> {out/'curves.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
