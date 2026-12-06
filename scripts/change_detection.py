"""Detección por CAMBIO DE PÍXELES en la ladera (sin entrenamiento).

Motivación: una avalancha introduce masa blanca en movimiento; una nube quieta no.
La métrica anterior (media del diff) diluía el evento en el promedio del cuadro.
Aquí se cuenta **cuántos píxeles cambian** dentro de una banda de ladera, lo que
preserva el pico localizado.

Pipeline:
1. Muestreo a N FPS, gris, ancho 480.
2. ROI: bandas horizontales 15%-80% (excluye cielo y primer plano).
3. Estabilización global (correlación de fase) antes de diferenciar.
4. Conteo de píxeles con |Δ| > thr por fotograma.
5. Suavizado mediano + normalización robusta (z) + histéresis.

Uso: python scripts/change_detection.py --fps 4 --thr 0.08
Salida: outputs/change/{signal.csv,summary.json}, docs/figs/progreso/v6_change.png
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
from avalanche_detector.preprocess import estimate_shift  # noqa: E402

OUT = ROOT / "outputs/change"
BG = "#f8fafc"
INK = "#0f172a"
MUTED = "#475569"
GREEN = "#16a34a"
AMBER = "#d97706"
RED = "#dc2626"
TEAL = "#0d9488"


def sample_gray(path: Path, fps: float, width: int = 480):
    import av

    times, frames = [], []
    step = 1.0 / fps
    next_t = 0.0
    with av.open(str(path)) as container:
        stream = container.streams.video[0]
        for frame in container.decode(stream):
            t = float(frame.time) if frame.time is not None else 0.0
            if t + 1e-6 < next_t:
                continue
            img = frame.to_image()
            w, h = img.size
            small = img.convert("L").resize((width, max(1, int(h * width / w))))
            frames.append(np.asarray(small, dtype=np.float32) / 255.0)
            times.append(round(t, 3))
            next_t += step
    return times, frames


def change_count(times, frames, thr: float, roi=(0.15, 0.80)) -> np.ndarray:
    n = len(frames)
    out = np.zeros(n, dtype=np.float32)
    if n < 2:
        return out
    h = frames[0].shape[0]
    r0, r1 = int(h * roi[0]), int(h * roi[1])
    prev = frames[0][r0:r1]
    for i in range(1, n):
        cur = frames[i][r0:r1]
        dy, dx = estimate_shift(prev, cur, max_shift=8)
        aligned = np.roll(np.roll(cur, -dy, axis=0), -dx, axis=1) if (dy or dx) else cur
        out[i] = float((np.abs(aligned - prev) > thr).sum())
        prev = cur
    return out


def median_smooth(x: np.ndarray, w: int = 3) -> np.ndarray:
    if w <= 1 or len(x) < w:
        return x
    p = w // 2
    xp = np.pad(x, p, mode="edge")
    return np.array([np.median(xp[i : i + w]) for i in range(len(x))], dtype=np.float32)


def robust_z(x: np.ndarray) -> np.ndarray:
    med = float(np.median(x))
    mad = float(np.median(np.abs(x - med))) * 1.4826
    return (x - med) / max(mad, 1e-3)


def evaluate(times, z, gt, enter, min_dur=3.0, merge=4.0):
    segs, _ = tl.localize(times, z.tolist(), enter, enter * 0.5, 1, merge, min_dur)
    ivs = [tuple(x) for x in gt.get("intervals", [])]
    amb = [tuple(x) for x in gt.get("ambiguous", [])]
    hits, ious = 0, []
    for a, b in ivs:
        for s, e in segs:
            inter = max(0.0, min(e, b) - max(s, a))
            union = (b - a) + (e - s) - inter
            if union > 0 and inter / union >= 0.3:
                hits += 1
                ious.append(inter / union)
                break
    fp = sum(1 for s, e in segs if not any(min(e, b) - max(s, a) > 0 for a, b in ivs + amb))
    return {"segments": [(round(s, 1), round(e, 1)) for s, e in segs], "hits": hits,
            "iou": round(float(np.mean(ious)), 3) if ious else None, "fp": fp}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=float, default=4.0)
    ap.add_argument("--thr", type=float, default=0.08)
    ap.add_argument("--enter", type=float, default=4.0)
    args = ap.parse_args()

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    OUT.mkdir(parents=True, exist_ok=True)
    signals = {}
    rows = []
    for video in sorted(gt):
        path = ROOT / "data/exp1" / video
        times, frames = sample_gray(path, args.fps)
        counts = median_smooth(change_count(times, frames, args.thr), 3)
        z = robust_z(counts)
        signals[video] = (times, z, counts)
        for t, zz, c in zip(times, z, counts):
            rows.append([video, f"{t:.2f}", f"{c:.0f}", f"{zz:.2f}"])
        print(f"OK {video}: n={len(times)} max_count={counts.max():.0f} max_z={z.max():.1f}")
    with open(OUT / "signal.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "t", "changed_px", "z"])
        w.writerows(rows)

    sweep = {}
    for enter in (3.0, 4.0, 5.0, 6.0):
        res = {v: evaluate(signals[v][0], signals[v][1], gt[v], enter) for v in signals}
        hits = sum(r["hits"] for r in res.values())
        fp = sum(r["fp"] for r in res.values())
        sweep[enter] = {"hits": hits, "fp": fp}
        print(f"enter z>={enter}: eventos {hits}/5 · FP {fp}")

    chosen = max(sweep, key=lambda k: (sweep[k]["hits"], -sweep[k]["fp"]))
    res = {v: evaluate(signals[v][0], signals[v][1], gt[v], chosen) for v in signals}
    (OUT / "summary.json").write_text(json.dumps(
        {"enter": chosen, "sweep": sweep, "per_video": res}, indent=2), encoding="utf-8")
    for v in sorted(res):
        print(f"  {v}: {res[v]}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 3, figsize=(15, 7.6), facecolor=BG)
    fig.suptitle("v6 · Cambio de píxeles en la ladera (conteo, señal física)",
                 fontsize=14.5, fontweight="bold", color=INK, y=0.985)
    for ax, (video, g) in zip(axes.flat, gt.items()):
        ax.set_facecolor("white")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", color="#e2e8f0", lw=0.7)
        ax.set_axisbelow(True)
        for (a, b) in g.get("intervals", []):
            ax.axvspan(a, b, color=GREEN, alpha=0.22, lw=0)
        for (a, b) in g.get("ambiguous", []):
            ax.axvspan(a, b, color=AMBER, alpha=0.14, lw=0)
        times, z, counts = signals[video]
        ax.plot(times, counts, lw=1.1, color=TEAL)
        ax.set_ylim(0, max(50.0, counts.max() * 1.15))
        ax.set_title(video.replace(".mp4", ""), fontsize=9.5, color=INK)
        ax.set_xlabel("segundos", fontsize=8, color=MUTED)
        ax.tick_params(labelsize=8, colors=MUTED)
    fig.text(0.5, 0.938, "Teal: píxeles cambiados por fotograma en la banda de ladera · "
                         "verde: verdad", ha="center", fontsize=9.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.02, 1, 0.92))
    (ROOT / "docs/figs/progreso").mkdir(parents=True, exist_ok=True)
    fig.savefig(ROOT / "docs/figs/progreso/v6_change.png", dpi=145, facecolor=BG)
    plt.close(fig)
    print("-> docs/figs/progreso/v6_change.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
