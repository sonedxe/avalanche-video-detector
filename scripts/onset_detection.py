"""Detección por ONSET: desviación respecto a la línea base local.

Problema observado por el tesista: en video_006 el score sube al inicio del evento
y decae al final, pero NO vuelve por debajo del umbral global; se queda en una
meseta alta. Por eso un umbral absoluto falla.

Solución: restar una línea base móvil (mediana de ~30-40 s) y detectar solo el
exceso. Un cambio sostenido se convierte en la nueva línea base y deja de marcar;
un inicio de evento produce un exceso claro durante su duración.

Uso:
  python scripts/onset_detection.py --curves outputs/exp-multiclass/score_curves.csv \
      --window 31 --enter 0.06 --out outputs/exp-v7
Salida: resultados por video + figura + summary.json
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

BG = "#f8fafc"
INK = "#0f172a"
MUTED = "#475569"
GREEN = "#16a34a"
AMBER = "#d97706"
RED = "#dc2626"
BLUE = "#2563eb"


def load(path: Path) -> dict[str, list[tuple[float, float]]]:
    d: dict[str, list[tuple[float, float]]] = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        d.setdefault(r["video"], []).append((float(r["t"]), float(r["score"])))
    return d


def rolling_median(x: np.ndarray, window: int) -> np.ndarray:
    if window <= 1:
        return x.copy()
    half = window // 2
    out = np.empty_like(x)
    for i in range(len(x)):
        lo, hi = max(0, i - half), min(len(x), i + half + 1)
        out[i] = np.median(x[lo:hi])
    return out


def onset_score(x: np.ndarray, window: int) -> np.ndarray:
    """Exceso positivo sobre la mediana móvil."""
    base = rolling_median(x, window)
    return np.clip(x - base, 0.0, None)


def evaluate(times, score, gt, enter, min_dur=3.0, merge=4.0, raw=None, floor=0.0):
    ts = list(np.asarray(times, dtype=float))
    segs, _ = tl.localize(ts, score.tolist(), enter, enter * 0.5, 1, merge, min_dur)
    if raw is not None and floor > 0:
        keep = []
        for s, e in segs:
            vals = [r for t, r in zip(ts, raw) if s <= t <= e]
            if vals and max(vals) >= floor:
                keep.append((s, e))
        segs = keep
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
            "iou": round(float(np.mean(ious)), 3) if ious else None,
            "iou_list": [round(x, 3) for x in ious], "fp": fp}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--curves", default="outputs/exp-multiclass/score_curves.csv")
    ap.add_argument("--window", type=int, default=31)
    ap.add_argument("--enter", type=float, default=0.06)
    ap.add_argument("--out", default="outputs/exp-v7")
    ap.add_argument("--sweep", action="store_true")
    args = ap.parse_args()

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    curves = load(ROOT / args.curves)

    if args.sweep:
        print("window enter | eventos/5 FP | por video")
        best = None
        for window in (21, 31, 41, 61):
            for enter in (0.03, 0.05, 0.07, 0.09):
                res = {}
                for v in curves:
                    ts = np.array([t for t, _ in curves[v]])
                    ss = np.array([s for _, s in curves[v]])
                    res[v] = evaluate(ts, onset_score(ss, window), gt[v], enter)
                hits = sum(r["hits"] for r in res.values())
                fp = sum(r["fp"] for r in res.values())
                detail = " ".join(f"{v.replace('video_','v').replace('.mp4','')}:{res[v]['hits']}"
                                  for v in sorted(res))
                print(f"{window:>6} {enter:>5} | {hits}/5 {fp:>3} | {detail}")
                if best is None or (hits, -fp) > (best[0], -best[1]):
                    best = (hits, fp, window, enter)
        print(f"\nMEJOR: ventana={best[2]} enter={best[3]} eventos={best[0]}/5 FP={best[1]}")

    window = args.window
    enter = args.enter
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    rows = []
    signals = {}
    for v in sorted(curves):
        ts = np.array([t for t, _ in curves[v]])
        ss = np.array([s for _, s in curves[v]])
        onset = onset_score(ss, window)
        signals[v] = (ts, ss, onset)
        results[v] = evaluate(ts, onset, gt[v], enter)
        for t, s, o in zip(ts, ss, onset):
            rows.append([v, f"{t:.2f}", f"{s:.4f}", f"{o:.4f}"])
        duration = float(gt[v].get("_duration", 0)) or float(ts[-1] + 1.0)
        segs = [{"start_seconds": s, "end_seconds": e,
                 "score": round(float(onset[(ts >= s) & (ts <= e)].max()), 4)}
                for s, e in results[v]["segments"]]
        (out / f"{Path(v).stem}.json").write_text(json.dumps({
            "video": v, "duration_seconds": round(duration, 2),
            "classification": "avalanche_detected" if segs else "no_avalanche",
            "max_score": round(max([k["score"] for k in segs], default=0.0), 4),
            "segments": segs}, indent=2, ensure_ascii=False), encoding="utf-8")

    with open(out / "curves.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "t", "score", "onset"])
        w.writerows(rows)

    hits = sum(r["hits"] for r in results.values())
    fp = sum(r["fp"] for r in results.values())
    total_marked = 0.0
    for v, r in results.items():
        total_marked += sum(e - s for s, e in r["segments"])
    summary = {"window": window, "enter": enter, "events_hit": hits,
               "events_total": sum(len(gt[v].get("intervals", [])) for v in curves),
               "temporal_fp": fp, "predicted_seconds_total": round(total_marked, 1),
               "per_video": results}
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "per_video"}, indent=2))
    for v in sorted(results):
        print(f"  {v}: {results[v]}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 3, figsize=(15, 8), facecolor=BG)
    fig.suptitle(f"v7 · Detección por inicio de evento (ventana {window} s, umbral {enter})",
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
        if video in signals:
            ts, ss, onset = signals[video]
            ax.plot(ts, ss, lw=1.0, color="#94a3b8", label="score del modelo")
            ax.plot(ts, onset, lw=1.8, color=BLUE, label="exceso sobre línea base")
            ax.axhline(enter, color=RED, ls="--", lw=1.0)
            ax.set_ylim(0, max(0.5, float(onset.max()) * 1.15))
            for (s, e) in results[video]["segments"]:
                ax.axvspan(s, e, color=RED, alpha=0.15, lw=0)
        etiqueta = "avalancha" if g.get("label") else "sin avalancha"
        ax.set_title(f"{video.replace('.mp4', '')} · {etiqueta}", fontsize=9.5, color=INK)
        ax.set_xlabel("segundos", fontsize=8, color=MUTED)
        ax.tick_params(labelsize=8, colors=MUTED)
    handles = [plt.Line2D([], [], color="#94a3b8", lw=1.2, label="score del modelo"),
               plt.Line2D([], [], color=BLUE, lw=2, label="exceso sobre línea base"),
               plt.Line2D([], [], color=RED, lw=1, ls="--", label="umbral"),
               plt.Line2D([], [], color=GREEN, lw=8, alpha=0.3, label="verdad")]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.05, 1, 0.92))
    fig.savefig(ROOT / "docs/figs/progreso/v7_onset.png", dpi=145, facecolor=BG)
    plt.close(fig)
    print("-> docs/figs/progreso/v7_onset.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
