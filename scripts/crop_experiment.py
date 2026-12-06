"""Experimento: ¿mejora el modelo si se recorta la zona de ladera (zoom)?

El Grad-CAM mostró que el modelo usa el lago y las crestas. Al recortar la
ladera, se eliminan esas pistas y la avalancha ocupa más píxeles.

Se compara el AUC por video (frame dentro vs fuera del evento) con:
- imagen completa
- recorte central de ladera (x 30-80%, y 20-75%)
- recorte de la quebrada derecha (x 45-90%, y 15-70%)

Uso: python scripts/crop_experiment.py --model multiclass
Salida: outputs/crops/experiment.json
"""

from __future__ import annotations

import argparse
import json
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
from avalanche_detector.video_io import extract_frames_at_timestamps  # noqa: E402

CROPS = {
    "full": None,
    "ladera_central": (0.30, 0.20, 0.80, 0.75),
    "quebrada_derecha": (0.45, 0.15, 0.92, 0.70),
}


def auc(y, s) -> float | None:
    y = np.asarray(y)
    s = np.asarray(s)
    if y.sum() == 0 or (1 - y).sum() == 0:
        return None
    order = np.argsort(s)
    ranks = np.empty(len(s), dtype=float)
    ranks[order] = np.arange(1, len(s) + 1)
    n1 = y.sum()
    n0 = len(y) - n1
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default="outputs/train/multiclass/best.pt")
    args = ap.parse_args()

    ckpt = torch.load(str(ROOT / args.checkpoint), map_location="cpu", weights_only=False)
    classes = ckpt["classes"]
    model = build_frame_model(ckpt.get("backbone", "resnet50"), pretrained=False,
                              freeze_backbone=False, num_classes=len(classes))
    model.load_state_dict(ckpt["state_dict"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device).eval()
    idx = classes.index("avalanche")

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    results: dict[str, dict] = {k: {} for k in CROPS}
    for video, g in gt.items():
        path = ROOT / "data/exp1" / video
        dur = max([b for _, b in g.get("intervals", [])] + [1.0])
        from avalanche_detector.video_io import get_metadata

        dur = get_metadata(path).duration_seconds
        ts = sampling.uniform_timestamps(dur, 1.0)
        frames = extract_frames_at_timestamps(path, ts)
        ivs = [tuple(x) for x in g.get("intervals", [])]
        amb = [tuple(x) for x in g.get("ambiguous", [])]
        mask = [t for t in ts if not any(a <= t <= b for a, b in amb)]
        for name, box in CROPS.items():
            scores = []
            batch = []
            for t in mask:
                i = ts.index(t)
                img = frames[i]
                if box:
                    w, h = img.size
                    img = img.crop((int(w * box[0]), int(h * box[1]),
                                    int(w * box[2]), int(h * box[3])))
                batch.append(preprocess_image(img, 224, train=False))
            with torch.inference_mode():
                for i in range(0, len(batch), 32):
                    x = torch.stack(batch[i : i + 32]).to(device)
                    p = torch.softmax(model(x), dim=1)[:, idx].float().cpu().tolist()
                    scores.extend(p)
            y = [1 if any(a <= t <= b for a, b in ivs) else 0 for t in mask]
            a = auc(y, scores)
            results[name][video] = {"auc": round(a, 3) if a is not None else None,
                                    "max": round(float(max(scores)), 3)}
    for name in CROPS:
        vals = [v["auc"] for v in results[name].values() if v["auc"] is not None]
        print(f"{name}: AUC medio {np.mean(vals):.3f} | " +
              " ".join(f"{k.replace('video_','v').replace('.mp4','')}:{v['auc']}"
                       for k, v in results[name].items() if v["auc"] is not None))
    (ROOT / "outputs/crops").mkdir(exist_ok=True)
    (ROOT / "outputs/crops/experiment.json").write_text(json.dumps(results, indent=2),
                                                        encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
