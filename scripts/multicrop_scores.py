"""Score por MULTIRRECORTE: ventana deslizante sobre la ladera, máximo por fotograma.

Hallazgo previo: la avalancha aparece en zonas distintas según el video, así que
un ROI fijo no sirve. Se evalúan varios recortes solapados y se toma el máximo
P(avalancha). Esto actúa como un detector de ventana deslizante sin entrenar.

Salida: outputs/exp-v9/curves.csv (video,t,score_full,score_max,score_z)
Uso: python scripts/multicrop_scores.py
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

# (x0, y0, x1, y1) en fracciones del cuadro. Cubren la banda de ladera.
CROPS = [
    (0.20, 0.15, 0.65, 0.70),
    (0.35, 0.15, 0.80, 0.70),
    (0.50, 0.15, 0.95, 0.70),
    (0.28, 0.30, 0.72, 0.85),
    (0.45, 0.30, 0.90, 0.85),
]


def main() -> int:
    ckpt = torch.load(str(ROOT / "outputs/train/multiclass/best.pt"),
                      map_location="cpu", weights_only=False)
    classes = ckpt["classes"]
    model = build_frame_model(ckpt.get("backbone", "resnet50"), pretrained=False,
                              freeze_backbone=False, num_classes=len(classes))
    model.load_state_dict(ckpt["state_dict"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device).eval()
    idx = classes.index("avalanche")

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    out_dir = ROOT / "outputs/exp-v9"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []

    for video in sorted(gt):
        path = ROOT / "data/exp1" / video
        dur = get_metadata(path).duration_seconds
        ts = sampling.uniform_timestamps(dur, 1.0)          # 1 FPS
        full = extract_frames_at_timestamps(path, ts)
        # recortes
        crops: list[list] = [[] for _ in CROPS]
        for img in full:
            w, h = img.size
            for j, (x0, y0, x1, y1) in enumerate(CROPS):
                crops[j].append(img.crop((int(w * x0), int(h * y0),
                                          int(w * x1), int(h * y1))))
        scores_full, scores_max = [], []
        with torch.inference_mode():
            # imagen completa
            for i in range(0, len(full), 24):
                x = torch.stack([preprocess_image(im, 224, train=False)
                                 for im in full[i : i + 24]]).to(device)
                scores_full.extend(torch.softmax(model(x), dim=1)[:, idx].cpu().tolist())
            # recortes -> matriz (n_crops, n_frames)
            arr = np.zeros((len(CROPS), len(full)), dtype=np.float32)
            for j in range(len(CROPS)):
                for i in range(0, len(full), 24):
                    x = torch.stack([preprocess_image(im, 224, train=False)
                                     for im in crops[j][i : i + 24]]).to(device)
                    arr[j, i : i + 24] = torch.softmax(model(x), dim=1)[:, idx].cpu().numpy()
        scores_max = arr.max(axis=0).tolist()
        np.save(out_dir / f"{Path(video).stem}_crops.npy", arr)

        # AUC dentro/fuera
        ivs = [tuple(x) for x in gt[video].get("intervals", [])]
        amb = [tuple(x) for x in gt[video].get("ambiguous", [])]
        y, sf, sm = [], [], []
        for t, a, b in zip(ts, scores_full, scores_max):
            if any(x <= t <= z for x, z in amb):
                continue
            sf.append(a)
            sm.append(b)
            y.append(1 if any(x <= t <= z for x, z in ivs) else 0)

        def auc(yy, ss):
            yy = np.asarray(yy)
            if yy.sum() == 0 or (1 - yy).sum() == 0:
                return None
            order = np.argsort(ss)
            ranks = np.empty(len(ss), dtype=float)
            ranks[order] = np.arange(1, len(ss) + 1)
            n1, n0 = yy.sum(), len(yy) - yy.sum()
            return float((ranks[yy == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))

        a_full, a_max = auc(y, sf), auc(y, sm)
        fmt = lambda v: "n/a" if v is None else f"{v:.3f}"  # noqa: E731
        print(f"{video}: AUC full={fmt(a_full)} max-crop={fmt(a_max)} | "
              f"max score {max(sm):.3f} en t={ts[int(np.argmax(sm))]:.0f}s", flush=True)
        for t, a, b in zip(ts, scores_full, scores_max):
            rows.append([video, f"{t:.2f}", f"{a:.4f}", f"{b:.4f}"])

    with open(out_dir / "curves.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "t", "score_full", "score_max"])
        w.writerows(rows)
    print(f"-> {out_dir/'curves.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
