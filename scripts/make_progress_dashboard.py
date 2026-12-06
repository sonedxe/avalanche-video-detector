"""Panel de progreso: segundos marcados y eventos estrictos por version.
Lee docs/progreso.json y genera docs/figs/progreso/resumen.png
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs/figs/progreso"

BG = "#f8fafc"
INK = "#0f172a"
MUTED = "#475569"
BLUE = "#2563eb"
GREEN = "#16a34a"
RED = "#dc2626"
AMBER = "#d97706"


def main() -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    reg = json.loads((ROOT / "docs/progreso.json").read_text(encoding="utf-8"))
    vs = reg["versions"]
    SHORT = {"v1": "v1\nzero-shot", "v2": "v2\ncongelado", "v3": "v3\nfine-tuning",
             "v4": "v4\nmulti-clase", "v5": "v5\nfusión AP", "v5s": "v5s\nfusión AS"}
    labels = [SHORT.get(v["version"], v["version"]) for v in vs]
    secs = [v.get("predicted_seconds_total") or 0 for v in vs]
    strict = [v.get("events_strict_iou30") or 0 for v in vs]
    fps = [v.get("temporal_fp") or 0 for v in vs]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), facecolor=BG)
    for ax in (ax1, ax2):
        ax.set_facecolor("white")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", color="#e2e8f0", lw=0.8)
        ax.set_axisbelow(True)

    b = ax1.bar(labels, secs, color=[MUTED, RED, AMBER, BLUE][: len(vs)], width=0.6)
    ax1.axhline(660, color=INK, ls=":", lw=1.2)
    ax1.text(-0.45, 640, "duración total de los 6 videos (660 s)", ha="left",
             va="top", fontsize=9, color=MUTED)
    for bar, v in zip(b, secs):
        ax1.annotate(f"{v:.0f} s", (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                     ha="center", va="bottom", fontsize=11, fontweight="bold", color=INK)
    ax1.set_ylim(0, 760)
    ax1.set_ylabel("segundos marcados como avalancha", fontsize=9.5, color=MUTED)
    ax1.set_title("Cuánto metraje declara «avalancha»\n(menos es mejor)", fontsize=13,
                  fontweight="bold", color=INK)
    ax1.tick_params(labelsize=8.5, colors=INK)

    x = list(range(len(vs)))
    xs = [i - 0.16 for i in x]
    xf = [i + 0.20 for i in x]
    ax2.bar(xs, strict, color=GREEN, width=0.32, label="eventos bien delimitados (IoU ≥ 0.3)")
    ax2.bar(xf, fps, color=RED, alpha=0.6, width=0.22, label="falsos positivos temporales")
    ax2.axhline(5, color=INK, ls=":", lw=1.2)
    ax2.text(-0.45, 4.85, "5 eventos anotados", ha="left", va="top",
             fontsize=9, color=MUTED)
    ax2.set_xticks(x, labels, fontsize=8.5)
    ax2.set_ylim(0, 6.2)
    ax2.set_ylabel("eventos", fontsize=9.5, color=MUTED)
    ax2.set_title("Localización real y falsas alarmas\n(arriba es mejor; FP abajo es mejor)",
                  fontsize=13, fontweight="bold", color=INK)
    ax2.legend(frameon=False, fontsize=9, loc="upper left")
    ax2.tick_params(colors=INK)

    fig.suptitle("Progreso medido: de señalar casi todo el video a localizar 3 de 5 eventos",
                 fontsize=15, fontweight="bold", color=INK, y=0.985)
    fig.text(0.5, 0.015,
             "v5 (fusión) marca 33 s en vez de 630 s, no produce falsas alarmas y delimita 3 eventos. "
             "La versión sensible (v5s) llega a 4 pero con 1 falsa alarma.",
             ha="center", fontsize=9.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    out = FIG / "resumen.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"OK {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
