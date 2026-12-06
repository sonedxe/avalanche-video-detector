"""Linea de tiempo v5: verdad vs intervalos que reporta el sistema.

Es la vista que responde a "cuando empieza y cuando acaba": barras, no scores.
Salida: docs/figs/progreso/v5_timeline.png
"""

from __future__ import annotations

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
BLUE = "#2563eb"


def main() -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    durations = {}
    for v in gt:
        res = ROOT / "outputs/exp-v5" / f"{Path(v).stem}.json"
        if res.exists():
            durations[v] = json.loads(res.read_text(encoding="utf-8"))["duration_seconds"]

    n = len(gt)
    fig, axes = plt.subplots(n, 1, figsize=(14, 1.25 * n + 1.4), facecolor=BG)
    fig.suptitle("v5 · Intervalos reportados frente a la verdad de campo",
                 fontsize=15, fontweight="bold", color=INK, y=0.995)
    for i, (ax, (video, g)) in enumerate(zip(axes, gt.items())):
        dur = durations.get(video) or max([b for _, b in g.get("intervals", [])] + [1.0])
        ax.set_xlim(0, dur)
        ax.set_ylim(-0.6, 1.0)
        ax.axis("off")
        ax.text(-0.008, 0.55, video.replace(".mp4", ""), ha="right", va="center",
                fontsize=9, color=INK, transform=ax.transAxes)
        ax.add_patch(FancyBboxPatch((0, 0.32), dur, 0.26, boxstyle="round,pad=0.01",
                                    fc="#e2e8f0", ec="none"))
        ax.add_patch(FancyBboxPatch((0, 0.02), dur, 0.26, boxstyle="round,pad=0.01",
                                    fc="#f1f5f9", ec="none"))
        for (a, b) in g.get("intervals", []):
            ax.add_patch(FancyBboxPatch((a, 0.32), b - a, 0.26, boxstyle="round,pad=0.005",
                                        fc=GREEN, ec="none", alpha=0.9))
            ax.text((a + b) / 2, 0.45, f"{a:.0f}–{b:.0f}s", ha="center", va="center",
                    fontsize=8, color="white", fontweight="bold")
        for (a, b) in g.get("ambiguous", []):
            ax.add_patch(FancyBboxPatch((a, 0.32), b - a, 0.26, boxstyle="round,pad=0.005",
                                        fc=AMBER, ec="none", alpha=0.45))
        res = ROOT / "outputs/exp-v5" / f"{Path(video).stem}.json"
        segs = []
        if res.exists():
            segs = json.loads(res.read_text(encoding="utf-8"))["segments"]
        if not segs:
            ax.text(dur / 2, 0.15, "sin alarma", ha="center", va="center",
                    fontsize=9, color=MUTED, style="italic")
        for seg in segs:
            a, b = seg["start_seconds"], seg["end_seconds"]
            ax.add_patch(FancyBboxPatch((a, 0.02), b - a, 0.26, boxstyle="round,pad=0.005",
                                        fc=RED, ec="none", alpha=0.85))
            ax.text((a + b) / 2, 0.15, f"{a:.1f}–{b:.1f}s", ha="center", va="center",
                    fontsize=8, color="white", fontweight="bold")
        if i == 0:
            ax.text(1.005, 0.45, "verdad", fontsize=8, color=MUTED, va="center",
                    transform=ax.transAxes)
            ax.text(1.005, 0.15, "v5", fontsize=8, color=MUTED, va="center",
                    transform=ax.transAxes)

    fig.text(0.5, 0.945,
             "Verde: intervalo anotado · naranja: tramo ambiguo · rojo: lo que reporta el sistema",
             ha="center", fontsize=10, color=MUTED)
    fig.text(0.5, 0.012,
             "3 de 5 eventos detectados · inicio ±2.8 s y fin ±4.2 s (media de los aciertos) · "
             "0 falsas alarmas · video_005 en silencio",
             ha="center", fontsize=10, color=INK)
    fig.tight_layout(rect=(0.02, 0.04, 0.96, 0.925))
    out = ROOT / "docs/figs/progreso/v5_timeline.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"OK {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
