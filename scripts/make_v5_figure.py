"""Figura de v5: fusion SigLIP (prominencia) + multi-clase (puerta de apariencia)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
BG = "#f8fafc"
INK = "#0f172a"
MUTED = "#475569"
GREEN = "#16a34a"
AMBER = "#d97706"
RED = "#dc2626"
PURPLE = "#7c3aed"
BLUE = "#2563eb"


def main() -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    curves: dict[str, list[tuple[float, float, float]]] = {}
    with open(ROOT / "outputs/exp-v5/curves.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            curves.setdefault(r["video"], []).append(
                (float(r["t"]), float(r["z"]), float(r["v4"])))

    fig, axes = plt.subplots(2, 3, figsize=(15, 7.8), facecolor=BG)
    fig.suptitle("v5 · Fusión: prominencia de SigLIP + puerta de apariencia (multi-clase)",
                 fontsize=14.5, fontweight="bold", color=INK, y=0.985)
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
        pts = curves.get(video, [])
        if pts:
            ts = [p[0] for p in pts]
            z = [p[1] for p in pts]
            ax.plot(ts, z, lw=1.3, color=PURPLE, label="prominencia SigLIP (z)")
            ax.axhline(0.9, color=PURPLE, ls="--", lw=0.8, alpha=0.6)
            ax.set_ylim(0, max(4.0, max(z) * 1.1))
            ax2 = ax.twinx()
            ax2.plot([p[0] for p in pts], [p[2] for p in pts], lw=1.1, color=BLUE, alpha=0.75)
            ax2.axhline(0.6, color=BLUE, ls=":", lw=0.8, alpha=0.7)
            ax2.set_ylim(0, 1.05)
            ax2.tick_params(labelsize=7, colors=BLUE)
            if video == "video_001.mp4":
                ax2.set_ylabel("v4 P(avalancha)", fontsize=7.5, color=BLUE)
        res_path = ROOT / "outputs/exp-v5" / f"{Path(video).stem}.json"
        if res_path.exists():
            res = json.loads(res_path.read_text(encoding="utf-8"))
            for seg in res.get("segments", []):
                ax.axvspan(seg["start_seconds"], seg["end_seconds"], color=RED, alpha=0.16, lw=0)
        etiqueta = "avalancha" if g.get("label") else "sin avalancha"
        ax.set_title(f"{video.replace('.mp4', '')} · {etiqueta}", fontsize=9.5, color=INK)
        ax.set_xlabel("segundos", fontsize=8, color=MUTED)
        ax.tick_params(labelsize=8, colors=MUTED)

    fig.text(0.5, 0.938,
             "Morado: prominencia SigLIP · azul: P(avalancha) del multi-clase · verde: verdad · "
             "rojo: segmento final", ha="center", fontsize=9.5, color=MUTED)
    fig.text(0.5, 0.012,
             "Punto de alta precisión: 3/5 eventos con IoU ≥ 0.3, 33 s marcados, 0 falsos positivos.",
             ha="center", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0.03, 1, 0.92))
    out = ROOT / "docs/figs/progreso/v5.png"
    fig.savefig(out, dpi=145, facecolor=BG)
    plt.close(fig)
    print(f"OK {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
