"""v9: detección usando la ventana baja-centro-izquierda (crop4) como señal.

Evidencia: crop4 = (x 0.28-0.72, y 0.30-0.85) es la única ventana con AUC > 0.64
en los cinco videos con evento (media 0.70), y coincide con la zona que el
tesista marcó a mano como ubicación real de la avalancha en video_002.

Reglas probadas: prominencia (z) y onset (exceso sobre mediana móvil), con y sin
puerta absoluta. Se elige la de mejores eventos estrictos y menos falsos positivos.
"""

from __future__ import annotations

import csv
import json
import sys
from itertools import product
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from avalanche_detector import temporal_localizer as tl  # noqa: E402
from onset_detection import onset_score  # noqa: E402

OUT = ROOT / "outputs/exp-v9"
gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]


def load_crop(video: str, idx: int = 3):
    arr = np.load(OUT / f"{Path(video).stem}_crops.npy")
    return arr[idx]


def localize(ts, sig, enter, zscore: bool, min_dur=3.0, merge=4.0):
    if zscore:
        s = (sig - sig.mean()) / (sig.std() + 1e-9)
        enter_eff, exit_eff = enter, enter * 0.5
    else:
        s = sig
        enter_eff, exit_eff = enter, enter * 0.6
    segs, _ = tl.localize(list(map(float, ts)), s.tolist(), enter_eff, exit_eff, 1,
                          merge, min_dur)
    return segs, s


def evaluate(video, ts, sig, gate, zscore, enter):
    segs, s = localize(ts, sig, enter, zscore)
    if gate > 0:
        segs = [tuple(x) for x in segs if max(sig[(ts >= x[0]) & (ts <= x[1])]) >= gate]
    ivs = [tuple(x) for x in gt[video].get("intervals", [])]
    amb = [tuple(x) for x in gt[video].get("ambiguous", [])]
    hits, ious = 0, []
    for a, b in ivs:
        for s0, e0 in segs:
            inter = max(0.0, min(e0, b) - max(s0, a))
            union = (b - a) + (e0 - s0) - inter
            if union > 0 and inter / union >= 0.3:
                hits += 1
                ious.append(inter / union)
                break
    fp = sum(1 for s0, e0 in segs if not any(min(e0, b) - max(s0, a) > 0 for a, b in ivs + amb))
    marked = sum(e0 - s0 for s0, e0 in segs)
    return {"segments": [(round(float(a), 1), round(float(b), 1)) for a, b in segs],
            "hits": hits, "iou": round(float(np.mean(ious)), 3) if ious else None,
            "fp": fp, "marked": round(marked, 1)}


def main() -> int:
    data = {}
    for video in gt:
        arr = load_crop(video)
        ts = np.array([i + 0.5 for i in range(len(arr))])
        data[video] = (ts, arr)

    results = []
    for mode, gate, enter in product(("z", "onset"), (0.0, 0.4, 0.5, 0.6), (0.6, 0.9, 1.2)):
        per = {}
        for video, (ts, sig) in data.items():
            if mode == "onset":
                s = onset_score(sig, 31)
                r = evaluate(video, ts, s, gate, False, 0.05 if enter >= 0.9 else 0.03)
            else:
                r = evaluate(video, ts, sig, gate, True, enter)
            per[video] = r
        hits = sum(r["hits"] for r in per.values())
        fp = sum(r["fp"] for r in per.values())
        marked = sum(r["marked"] for r in per.values())
        results.append({"mode": mode, "gate": gate, "enter": enter, "hits": hits,
                        "fp": fp, "marked": marked, "per_video": per})

    results.sort(key=lambda r: (-r["hits"], r["fp"], r["marked"]))
    print("mode  gate enter | eventos FP marcado")
    for r in results[:12]:
        print(f"{r['mode']:5s} {r['gate']:.1f} {r['enter']:.1f} | {r['hits']}/5 "
              f"{r['fp']:>2} {r['marked']:>6.1f}s")
    best = results[0]
    print("\nMEJOR:", {k: best[k] for k in ("mode", "gate", "enter", "hits", "fp", "marked")})
    for v in sorted(best["per_video"]):
        print(f"  {v}: {best['per_video'][v]}")

    # escribir resultados en formato del pipeline
    out = ROOT / "outputs/exp-v9/run"
    out.mkdir(parents=True, exist_ok=True)
    for video, r in best["per_video"].items():
        segs = [{"start_seconds": a, "end_seconds": b,
                 "score": round(float(np.max(data[video][1][
                     (data[video][0] >= a) & (data[video][0] <= b)])), 3)}
                for a, b in r["segments"]]
        dur = float(gt[video].get("_duration", 0)) or float(data[video][0][-1] + 1)
        (out / f"{Path(video).stem}.json").write_text(json.dumps({
            "video": video, "duration_seconds": round(dur, 2),
            "classification": "avalanche_detected" if segs else "no_avalanche",
            "max_score": round(max([s["score"] for s in segs], default=0.0), 4),
            "segments": segs}, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "summary.json").write_text(json.dumps(best, indent=2), encoding="utf-8")
    print(f"-> {OUT/'summary.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
