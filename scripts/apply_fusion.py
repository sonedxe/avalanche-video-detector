"""Aplica la fusion SigLIP + v4 y escribe resultados en formato del pipeline.

Regla (documentada en docs/ESTRATEGIAS.md §7):
1. Candidatos: z-score del score SigLIP dentro del video (prominencia relativa),
   histeresis enter=0.9 / exit=0.45, merge 5 s, duracion minima 4 s.
2. Puerta de apariencia: el candidato se conserva solo si el score del modelo
   multi-clase v4 dentro del segmento alcanza `gate` (max).
   - gate=0.6 -> punto de operacion ALTA PRECISION (0 falsos positivos medidos).
   - gate=0.5 -> ALTA SENSIBILIDAD (recupera un evento mas, con 1 falso positivo).

Salida: outputs/exp-v5/{video}.json + results.csv + curves.csv
Uso: python scripts/apply_fusion.py [--gate 0.6] [--out outputs/exp-v5]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from avalanche_detector import temporal_localizer as tl  # noqa: E402


def load(path: Path) -> dict[str, list[tuple[float, float]]]:
    d: dict[str, list[tuple[float, float]]] = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        d.setdefault(r["video"], []).append((float(r["t"]), float(r["score"])))
    return d


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", type=float, default=0.6)
    ap.add_argument("--enter", type=float, default=0.9)
    ap.add_argument("--out", default="outputs/exp-v5")
    args = ap.parse_args()

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    sig = load(ROOT / "outputs/exp1/score_curves.csv")
    v4 = load(ROOT / "outputs/exp-multiclass/score_curves.csv")
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    curve_rows = []

    for video in sorted(sig):
        ts = np.array([t for t, _ in sig[video]])
        ss = np.array([s for _, s in sig[video]])
        z = (ss - ss.mean()) / (ss.std() + 1e-9)
        segs, _ = tl.localize(ts.tolist(), z.tolist(), args.enter, args.enter * 0.5,
                              1, 5.0, 4.0)
        v4map = dict(v4.get(video, []))
        kept = []
        for s, e in segs:
            vals = [v4map[t] for t in ts if s <= t <= e and t in v4map]
            gate_val = max(vals) if vals else 0.0
            if gate_val >= args.gate:
                kept.append({"start_seconds": round(float(s), 2),
                             "end_seconds": round(float(e), 2),
                             "score": round(float(gate_val), 4),
                             "z_peak": round(float(z[(ts >= s) & (ts <= e)].max()), 3)})
        for t, zz, vv in zip(ts, z, [v4map.get(t, 0.0) for t in ts]):
            curve_rows.append([video, f"{t:.2f}", f"{zz:.3f}", f"{vv:.4f}"])
        duration = float(gt[video].get("_duration", 0)) or float(ts[-1] + 1.0)
        result = {
            "video": video,
            "duration_seconds": round(duration, 2),
            "classification": "avalanche_detected" if kept else "no_avalanche",
            "max_score": round(max([k["score"] for k in kept], default=0.0), 4),
            "segments": kept,
        }
        (out / f"{Path(video).stem}.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        rows.append({
            "video": video, "duration_seconds": round(duration, 2),
            "classification": result["classification"], "n_segments": len(kept),
            "max_score": result["max_score"],
            "segments": ";".join(f"{k['start_seconds']:.2f}-{k['end_seconds']:.2f}:{k['score']:.3f}"
                                 for k in kept),
        })

    with open(out / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(out / "curves.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "t", "z", "v4"])
        w.writerows(curve_rows)
    print(f"gate={args.gate} -> {out}")
    for r in rows:
        print(f"  {r['video']}: {r['classification']} ({r['n_segments']} seg) {r['segments']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
