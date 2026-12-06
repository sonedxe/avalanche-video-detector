"""Fusion SigLIP (localizacion por prominencia) + v4 (veredicto de apariencia).

Idea: cada modelo aporta lo que sabe hacer.
- SigLIP zero-shot ordena bien los fotogramas dentro de un video (AUC 0.67 medio),
  pero su score absoluto no esta calibrado.
- El multi-clase v4 es especifico (marca poco metraje) pero localiza mal.

Regla: candidatos por z-score de SigLIP dentro del video; se conserva el candidato
solo si el score medio de v4 dentro del segmento supera T.
Uso: python scripts/fuse_signals.py
"""

from __future__ import annotations

import csv
import sys
from itertools import product
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from avalanche_detector import temporal_localizer as tl  # noqa: E402


def load(p: Path) -> dict[str, list[tuple[float, float]]]:
    d: dict[str, list[tuple[float, float]]] = {}
    for r in csv.DictReader(open(p, encoding="utf-8")):
        d.setdefault(r["video"], []).append((float(r["t"]), float(r["score"])))
    return d


def fused(sig, v4, gt, enter, T, min_dur=4.0, merge=5.0):
    rows = {}
    for v in sig:
        ts = np.array([t for t, _ in sig[v]])
        ss = np.array([s for _, s in sig[v]])
        z = (ss - ss.mean()) / (ss.std() + 1e-9)
        segs, _ = tl.localize(ts.tolist(), z.tolist(), enter, enter * 0.5, 1, merge, min_dur)
        v4map = dict(v4.get(v, []))
        kept = []
        for s, e in segs:
            vals = [v4map[t] for t in ts if s <= t <= e and t in v4map]
            if vals and float(np.mean(vals)) >= T:
                kept.append((s, e))
        ivs = [tuple(x) for x in gt[v].get("intervals", [])]
        amb = [tuple(x) for x in gt[v].get("ambiguous", [])]
        hits, ious = 0, []
        for a, b in ivs:
            for s, e in kept:
                inter = max(0.0, min(e, b) - max(s, a))
                union = (b - a) + (e - s) - inter
                if union > 0 and inter / union >= 0.3:
                    hits += 1
                    ious.append(inter / union)
                    break
        fp = sum(1 for s, e in kept if not any(min(e, b) - max(s, a) > 0 for a, b in ivs + amb))
        rows[v] = {"hits": hits, "fp": fp, "segments": kept,
                   "iou": round(float(np.mean(ious)), 3) if ious else None}
    return rows


def main() -> int:
    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    sig = load(ROOT / "outputs/exp1/score_curves.csv")
    v4 = load(ROOT / "outputs/exp-multiclass/score_curves.csv")

    results = []
    for enter, T in product((0.8, 1.0, 1.2), (0.4, 0.5, 0.6, 0.7)):
        rows = fused(sig, v4, gt, enter, T)
        hits = sum(r["hits"] for r in rows.values())
        fp = sum(r["fp"] for r in rows.values())
        results.append({"enter": enter, "T": T, "hits": hits, "fp": fp,
                        "per_video": {k: {"hits": v["hits"], "fp": v["fp"]}
                                      for k, v in rows.items()}})
        print(f"z>={enter} v4>={T}: estrictos {hits}/5 · FP {fp}")

    best = max(results, key=lambda r: (r["hits"], -r["fp"]))
    print("\nMEJOR:", best["enter"], best["T"], best["hits"], best["fp"])
    best_rows = fused(sig, v4, gt, best["enter"], best["T"])
    for v in sorted(best_rows):
        r = best_rows[v]
        print(f"  {v}: eventos {r['hits']}/{len(gt[v].get('intervals', []))} "
              f"FP {r['fp']} IoU {r['iou']} segmentos {[(round(a,1), round(b,1)) for a, b in r['segments']]}")

    import json

    (ROOT / "outputs/fusion").mkdir(exist_ok=True)
    (ROOT / "outputs/fusion/sweep.json").write_text(
        json.dumps({"best": best, "all": results}, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
