"""Análisis de MOVIMIENTO: la señal que distingue una avalancha de una nube estática.

Motivación (tesis): un clasificador de fotogramas sueltos no puede saber si la
nieve está cayendo o lleva una hora quieta. Esta señal mide, por fotograma,
cuánto cambia la escena tras estabilizar la cámara: una avalancha produce un
pico de movimiento; una nube quieta, no.

Método (sin dependencias nuevas):
1. Muestreo a N FPS y reescalado a gris.
2. Estabilización global por correlación de fase (preprocess.estimate_shift).
3. Normalización fotométrica por fotograma (robusta a cambios de luz).
4. Diferencia absoluta respecto al fotograma anterior, ponderada por píxeles
   claros (nieve/hielo) para no reaccionar a sombras o al lago.
5. Señal suavizada + detección por umbral robusto (mediana + k·MAD) con
   histéresis y duración mínima.

Uso:
  python scripts/motion_analysis.py --fps 4 --k 6
Salida: outputs/motion/motion.csv, outputs/motion/summary.json,
        docs/figs/progreso/v5_motion.png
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

import av  # noqa: E402

from avalanche_detector import temporal_localizer as tl  # noqa: E402
from avalanche_detector.preprocess import estimate_shift  # noqa: E402

OUT = ROOT / "outputs/motion"
BG = "#f8fafc"
INK = "#0f172a"
MUTED = "#475569"
BLUE = "#2563eb"
GREEN = "#16a34a"
AMBER = "#d97706"
RED = "#dc2626"
PURPLE = "#7c3aed"


def sample_gray(path: Path, fps: float, width: int = 320) -> tuple[list[float], list[np.ndarray]]:
    """Muestrea a `fps` y devuelve (tiempos, frames gris float32 en [0,1]).

    NO se normaliza por fotograma: eso borraría el aumento de brillo que produce
    la nieve en suspensión, que es justamente la señal que buscamos.
    """
    times: list[float] = []
    frames: list[np.ndarray] = []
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
            new_h = max(1, int(h * width / w))
            small = img.convert("L").resize((width, new_h))
            frames.append(np.asarray(small, dtype=np.float32) / 255.0)
            times.append(round(t, 3))
            next_t += step
    return times, frames


def motion_signal(frames: list[np.ndarray], bright_thr: float = 0.55,
                  max_shift: int = 10) -> np.ndarray:
    """Energía de movimiento por fotograma (0 en el primero).

    Compensa deriva de exposición con un factor de ganancia global (mediana) y
    mide el cambio medio SOLO en píxeles claros (nieve/hielo), para no reaccionar
    a sombras, agua del lago ni cambios de iluminación.
    """
    n = len(frames)
    out = np.zeros(n, dtype=np.float32)
    if n < 2:
        return out
    prev = frames[0]
    for i in range(1, n):
        cur = frames[i]
        mp, mc = float(np.median(prev)), float(np.median(cur))
        gain = float(np.clip(mp / mc if mc > 1e-6 else 1.0, 0.8, 1.25))
        cur = np.clip(cur * gain, 0.0, 1.0)
        dy, dx = estimate_shift(prev, cur, max_shift=max_shift)
        aligned = np.roll(np.roll(cur, -dy, axis=0), -dx, axis=1)
        mask = (prev >= bright_thr) & (aligned >= bright_thr)
        if mask.sum() < 50:
            mask = np.ones((prev.shape[0], prev.shape[1]), dtype=bool)
        out[i] = float(np.abs(aligned - prev)[mask].mean())
        prev = aligned
    return out


def smooth_median(x: np.ndarray, w: int = 3) -> np.ndarray:
    if w <= 1 or len(x) < w:
        return x
    pad = w // 2
    xp = np.pad(x, pad, mode="edge")
    return np.array([np.median(xp[i : i + w]) for i in range(len(x))], dtype=np.float32)


def robust_threshold(x: np.ndarray, k: float) -> float:
    med = float(np.median(x))
    mad = float(np.median(np.abs(x - med))) * 1.4826
    return med + k * max(mad, 1e-5)


def iou(a: tuple[float, float], b: tuple[float, float]) -> float:
    inter = max(0.0, min(a[1], b[1]) - max(a[0], b[0]))
    union = (a[1] - a[0]) + (b[1] - b[0]) - inter
    return inter / union if union > 0 else 0.0


def overlap(a, b) -> float:
    return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))


def evaluate_video(times, sig, gt, k, min_dur=2.0, merge_gap=3.0):
    thr = robust_threshold(sig, k)
    norm = (sig - np.median(sig)) / (np.median(np.abs(sig - np.median(sig))) * 1.4826 + 1e-6)
    cands = tl.find_candidate_intervals(times, norm.tolist(), enter=k * 0.7, exit_=k * 0.4)
    cands = tl.merge_intervals(cands, merge_gap)
    cands = tl.filter_min_duration(cands, min_dur)
    truth = [tuple(x) for x in gt.get("intervals", [])]
    amb = [tuple(x) for x in gt.get("ambiguous", [])]
    hits, ious, fp = 0, [], 0
    for tiv in truth:
        best = max([iou(c, tiv) for c in cands if overlap(c, tiv) > 0], default=0.0)
        if any(overlap(c, tiv) > 0 for c in cands):
            hits += 1
            ious.append(best)
    for c in cands:
        if not any(overlap(c, iv) > 0 for iv in truth + amb):
            fp += 1
    peak = float(np.max(norm)) if len(norm) else 0.0
    return {
        "segments": cands, "threshold_norm": round(float(k), 2),
        "raw_threshold": round(thr, 5), "peak_z": round(peak, 2),
        "events_hit": hits, "events_total": len(truth),
        "iou_mean": round(float(np.mean(ious)), 3) if ious else None,
        "temporal_fp": fp,
    }


def make_figure(gt, signals, results, out_path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 3, figsize=(15, 7.8), facecolor=BG)
    fig.suptitle("v5 · Señal de movimiento (estabilizada, ponderada por nieve)",
                 fontsize=15, fontweight="bold", color=INK, y=0.985)
    for ax, (video, g) in zip(axes.flat, gt.items()):
        ax.set_facecolor("white")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", color="#e2e8f0", lw=0.7)
        ax.set_axisbelow(True)
        for (a, b) in g.get("intervals", []):
            ax.axvspan(a, b, color=GREEN, alpha=0.20, lw=0)
        for (a, b) in g.get("ambiguous", []):
            ax.axvspan(a, b, color=AMBER, alpha=0.14, lw=0)
        if video in signals:
            ts, z = signals[video]
            ax.plot(ts, z, lw=1.2, color=PURPLE)
        for (a, b) in results.get(video, {}).get("segments", []):
            ax.axvspan(a, b, color=RED, alpha=0.13, lw=0)
        r = results.get(video, {})
        ax.set_title(f"{video.replace('.mp4','')} · pico z={r.get('peak_z','-')} · "
                     f"eventos {r.get('events_hit','-')}/{r.get('events_total','-')}",
                     fontsize=9.5, color=INK)
        ax.set_ylim(0, max(4.0, float(np.max(z)) * 1.15 if video in signals else 4))
        ax.set_xlabel("segundos", fontsize=8, color=MUTED)
        ax.tick_params(labelsize=8, colors=MUTED)
    fig.text(0.5, 0.938, "Morado: energía de movimiento normalizada · verde: verdad · "
                         "rojo: segmento detectado", ha="center", fontsize=10, color=MUTED)
    fig.tight_layout(rect=(0, 0.02, 1, 0.92))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=145, facecolor=BG)
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=float, default=4.0)
    ap.add_argument("--k", type=float, default=6.0, help="umbral robusto (MAD)")
    ap.add_argument("--sweep", default="4,6,8,10,12", help="valores de k a probar")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]

    signals: dict[str, tuple[list[float], list[float]]] = {}
    raw: dict[str, np.ndarray] = {}
    rows = []
    for video in sorted(gt):
        path = ROOT / "data/exp1" / video
        if not path.exists():
            print(f"skip {video}")
            continue
        times, frames = sample_gray(path, args.fps)
        sig = smooth_median(motion_signal(frames), 3)
        med = float(np.median(sig))
        mad = float(np.median(np.abs(sig - med))) * 1.4826
        z = (sig - med) / max(mad, 1e-5)
        signals[video] = (times, z.tolist())
        raw[video] = sig
        for t, s, zz in zip(times, sig, z):
            rows.append([video, f"{t:.2f}", f"{s:.5f}", f"{zz:.3f}"])
        print(f"OK {video}: n={len(times)} pico_z={z.max():.1f} mediana_z={np.median(z):.2f}",
              flush=True)

    with open(OUT / "motion.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "t", "motion", "z"])
        w.writerows(rows)

    sweep = [float(x) for x in args.sweep.split(",")]
    sweep_results = {}
    for kval in sweep:
        res = {v: evaluate_video(signals[v][0], raw[v], gt[v], kval) for v in signals}
        hits = sum(r["events_hit"] for r in res.values())
        total = sum(r["events_total"] for r in res.values())
        fps = sum(r["temporal_fp"] for r in res.values())
        sweep_results[kval] = {"hits": hits, "total": total, "fp": fps}
        print(f"k={kval}: eventos {hits}/{total}, FP temporales {fps}")

    results = {v: evaluate_video(signals[v][0], raw[v], gt[v], args.k) for v in signals}
    summary = {"k": args.k, "sweep": sweep_results, "per_video": results}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    make_figure(gt, signals, results, ROOT / "docs/figs/progreso/v5_motion.png")
    print(f"-> {OUT/'summary.json'} y docs/figs/progreso/v5_motion.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
