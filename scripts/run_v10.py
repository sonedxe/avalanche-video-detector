"""v10: unión de dos detectores complementarios, con filtro de apariencia.

- v5 detecta 001, 003 y 004 (prominencia SigLIP + puerta multi-clase).
- v9 (crop4) detecta 002, 004 y 006 (ventana baja-centro-izquierda).
Unión: se aceptan los segmentos de v9 solo si la imagen completa los respalda
(max P(avalancha) del multi-clase >= gate), lo que descarta el ruido de video_005.

Salida: outputs/exp-v10/run + summary.json + figura de línea de tiempo.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

V5 = ROOT / "outputs/exp-v5"
V9 = ROOT / "outputs/exp-v9"
OUT = ROOT / "outputs/exp-v10"


def load_curve(path: Path) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    d: dict[str, list[tuple[float, float]]] = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        d.setdefault(r["video"], []).append((float(r["t"]), float(r["score"])))
    return {k: (np.array([t for t, _ in v]), np.array([s for _, s in v])) for k, v in d.items()}


def seg_max(ts, ss, a, b) -> float:
    m = (ts >= a) & (ts <= b)
    return float(ss[m].max()) if m.any() else 0.0


def main() -> int:
    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    v4full = load_curve(ROOT / "outputs/exp-multiclass/score_curves.csv")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "run").mkdir(exist_ok=True)

    rows = []
    total_hits = 0
    total_fp = 0
    for video in sorted(gt):
        segs = []
        v5p = V5 / f"{Path(video).stem}.json"
        if v5p.exists():
            for s in json.loads(v5p.read_text(encoding="utf-8"))["segments"]:
                segs.append((s["start_seconds"], s["end_seconds"], "v5"))
        v9p = V9 / "run" / f"{Path(video).stem}.json"
        ts, ss = v4full.get(video, (np.array([]), np.array([])))
        added = 0
        if v9p.exists():
            for s in json.loads(v9p.read_text(encoding="utf-8"))["segments"]:
                a, b = s["start_seconds"], s["end_seconds"]
                if seg_max(ts, ss, a, b) >= 0.6:
                    if not any(min(b, y) - max(a, x) > 1.0 for x, y, _ in segs):
                        segs.append((a, b, "v9+gated"))
                        added += 1
        segs.sort()
        ivs = [tuple(x) for x in gt[video].get("intervals", [])]
        amb = [tuple(x) for x in gt[video].get("ambiguous", [])]
        hits, ious = 0, []
        for ta, tb in ivs:
            for a, b, _src in segs:
                inter = max(0.0, min(b, tb) - max(a, ta))
                union = (tb - ta) + (b - a) - inter
                if union > 0 and inter / union >= 0.3:
                    hits += 1
                    ious.append(inter / union)
                    break
        fp = sum(1 for a, b, _ in segs if not any(min(b, y) - max(a, x) > 0 for x, y in ivs + amb))
        total_hits += hits
        total_fp += fp
        dur = float(gt[video].get("_duration", 0)) or 1.0
        payload = {
            "video": video, "duration_seconds": round(dur, 2),
            "classification": "avalanche_detected" if segs else "no_avalanche",
            "max_score": round(max([seg_max(ts, ss, a, b) for a, b, _ in segs], default=0.0), 4),
            "segments": [{"start_seconds": round(a, 2), "end_seconds": round(b, 2),
                          "score": round(seg_max(ts, ss, a, b), 4), "source": src}
                         for a, b, src in segs],
        }
        (OUT / "run" / f"{Path(video).stem}.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        rows.append({"video": video, "hits": hits, "iou": ious, "fp": fp,
                     "segments": [(round(a, 1), round(b, 1), s) for a, b, s in segs]})
        print(f"{video}: eventos {hits}/{len(ivs)} FP {fp} | "
              f"{[(round(a,1), round(b,1), s) for a, b, s in segs]}")

    print(f"\nTOTAL: {total_hits}/5 eventos, {total_fp} falsos positivos")
    (OUT / "summary.json").write_text(json.dumps(
        {"hits": total_hits, "fp": total_fp, "per_video": rows}, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
