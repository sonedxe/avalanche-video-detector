"""ROI por color: excluir cielo y lago, analizar solo la ladera (enfoque humano).

Motivación (apuntes del tesista): un vigilante humano primero descarta lo que no
puede ser avalancha (cielo, lago, primer plano) y solo después busca movimiento
en la ladera. El Grad-CAM mostró que el modelo mira el lago y las crestas, así
que aquí se le impone la restricción espacial.

Método sin dependencias nuevas:
1. Fotograma mediano de la secuencia.
2. Cielo: banda superior (configurable).
3. Lago: píxeles azul-dominantes (B > R y B > G) en el mediano.
4. Primer plano: banda inferior.
5. Señal = conteo de píxeles cambiados DENTRO de la máscara, normalizado por su área.

Uso: python scripts/roi_change.py --fps 4 --thr 0.08
Salida: outputs/roi_change/{signal.csv,summary.json}, docs/figs/progreso/v8_roi.png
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
sys.path.insert(0, str(ROOT / "scripts"))

from avalanche_detector import temporal_localizer as tl  # noqa: E402
from change_detection import median_smooth, sample_gray  # noqa: E402

OUT = ROOT / "outputs/roi_change"
BG = "#f8fafc"
INK = "#0f172a"
MUTED = "#475569"
GREEN = "#16a34a"
AMBER = "#d97706"
RED = "#dc2626"
TEAL = "#0d9488"


def sample_rgb(path: Path, fps: float, width: int = 480):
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
            small = img.resize((width, max(1, int(h * width / w))))
            frames.append(np.asarray(small, dtype=np.float32) / 255.0)
            times.append(round(t, 3))
            next_t += step
    return times, frames


def build_mask(frames: list[np.ndarray], sky_frac: float = 0.28,
               fg_frac: float = 0.08) -> np.ndarray:
    med = np.median(np.stack(frames[:: max(1, len(frames) // 40)]), axis=0)
    h, w, _ = med.shape
    r, g, b = med[..., 0], med[..., 1], med[..., 2]
    lake = (b > r * 1.10) & (b > g * 1.02)
    mask = np.ones((h, w), dtype=bool)
    mask[: int(h * sky_frac)] = False
    mask[int(h * (1 - fg_frac)):] = False
    # dilatar el lago para cubrir su orilla
    lake_d = lake.copy()
    for _ in range(3):
        lake_d = lake_d | np.roll(lake_d, 1, 0) | np.roll(lake_d, -1, 0) \
            | np.roll(lake_d, 1, 1) | np.roll(lake_d, -1, 1)
    mask &= ~lake_d
    return mask


def change_in_mask(frames: list[np.ndarray], mask: np.ndarray, thr: float) -> np.ndarray:
    n = len(frames)
    out = np.zeros(n, dtype=np.float32)
    area = max(int(mask.sum()), 1)
    prev = frames[0]
    for i in range(1, n):
        diff = np.abs(frames[i] - prev).max(axis=2)
        out[i] = float(((diff > thr) & mask).sum()) / area
        prev = frames[i]
    return out


def evaluate(times, sig, gt, enter, min_dur=3.0, merge=4.0):
    segs, _ = tl.localize(list(map(float, times)), sig.tolist(), enter, enter * 0.5, 1,
                          merge, min_dur)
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
    return {"segments": [(round(float(s), 1), round(float(e), 1)) for s, e in segs],
            "hits": hits, "iou": round(float(np.mean(ious)), 3) if ious else None, "fp": fp}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=float, default=4.0)
    ap.add_argument("--thr", type=float, default=0.10)
    ap.add_argument("--enter", type=float, default=0.0, help="0 = automatico por z")
    args = ap.parse_args()

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    OUT.mkdir(parents=True, exist_ok=True)
    signals = {}
    rows = []
    for video in sorted(gt):
        times, frames = sample_rgb(ROOT / "data/exp1" / video, args.fps)
        mask = build_mask(frames)
        sig = median_smooth(change_in_mask(frames, mask, args.thr), 3) * 100.0
        signals[video] = (times, sig, mask)
        for t, s in zip(times, sig):
            rows.append([video, f"{t:.2f}", f"{s:.3f}"])
        print(f"OK {video}: n={len(times)} roi={mask.mean()*100:.0f}% max={sig.max():.2f}%")
    with open(OUT / "signal.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "t", "changed_pct"])
        w.writerows(rows)

    print("\n-- separacion dentro/fuera del evento --")
    for video, (times, sig, _m) in signals.items():
        ivs = [tuple(x) for x in gt[video].get("intervals", [])]
        amb = [tuple(x) for x in gt[video].get("ambiguous", [])]
        ins = [s for t, s in zip(times, sig) if any(a <= t <= b for a, b in ivs)]
        outs = [s for t, s in zip(times, sig)
                if not any(a <= t <= b for a, b in ivs + amb)]
        if ins:
            print(f"  {video}: dentro media {np.mean(ins):.2f}% max {np.max(ins):.2f}% | "
                  f"fuera media {np.mean(outs):.2f}% p99 {np.percentile(outs,99):.2f}% "
                  f"max {np.max(outs):.2f}%")

    sweep = {}
    for enter in (1.0, 2.0, 3.0, 5.0, 8.0):
        res = {v: evaluate(signals[v][0], signals[v][1], gt[v], enter) for v in signals}
        sweep[enter] = {"hits": sum(r["hits"] for r in res.values()),
                        "fp": sum(r["fp"] for r in res.values())}
        print(f"enter={enter}%: eventos {sweep[enter]['hits']}/5 FP {sweep[enter]['fp']}")

    best = max(sweep, key=lambda k: (sweep[k]["hits"], -sweep[k]["fp"]))
    res = {v: evaluate(signals[v][0], signals[v][1], gt[v], best) for v in signals}
    (OUT / "summary.json").write_text(json.dumps(
        {"enter": best, "sweep": sweep, "per_video": res}, indent=2), encoding="utf-8")
    for v in sorted(res):
        print(f"  {v}: {res[v]}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 3, figsize=(15, 7.6), facecolor=BG)
    fig.suptitle("v8 · Cambio en la ladera con ROI por color (excluye cielo y lago)",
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
        times, sig, _m = signals[video]
        ax.plot(times, sig, lw=1.2, color=TEAL)
        ax.set_ylim(0, max(3.0, float(np.max(sig)) * 1.2))
        ax.set_title(video.replace(".mp4", ""), fontsize=9.5, color=INK)
        ax.set_xlabel("segundos", fontsize=8, color=MUTED)
        ax.tick_params(labelsize=8, colors=MUTED)
    fig.text(0.5, 0.938, "Teal: % de píxeles que cambian dentro de la ladera · verde: verdad",
             ha="center", fontsize=9.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.02, 1, 0.92))
    fig.savefig(ROOT / "docs/figs/progreso/v8_roi.png", dpi=145, facecolor=BG)
    plt.close(fig)
    print("-> docs/figs/progreso/v8_roi.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
