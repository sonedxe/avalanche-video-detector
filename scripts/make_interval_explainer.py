"""Esquema de como se forma el intervalo (ilustrativo, NO datos reales).
Salida: docs/figs/fig_como_se_forma_intervalo.png
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs/figs"

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BG = "#f8fafc"
INK = "#0f172a"
MUTED = "#475569"
GREEN = "#16a34a"
RED = "#dc2626"
AMBER = "#d97706"
BLUE = "#2563eb"


def main() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 1, figsize=(12, 7.4), facecolor=BG)

    # --- Caso A: lo que deberia pasar ---
    t = [i / 10 for i in range(0, 401)]
    ideal = []
    for x in t:
        if 12 <= x <= 28:
            ideal.append(0.9)
        elif 10 <= x < 12 or 28 < x <= 30:
            ideal.append(0.5)
        else:
            ideal.append(0.12)
    ax = axes[0]
    ax.set_facecolor("white")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#e2e8f0", lw=0.7)
    ax.set_axisbelow(True)
    ax.plot(t, ideal, color=GREEN, lw=2.2)
    ax.axhline(0.6, color=RED, ls="--", lw=1.3)
    ax.axhline(0.4, color=AMBER, ls="--", lw=1.3)
    ax.text(32, 0.62, "0.6 → aquí EMPIEZA", color=RED, fontsize=10, va="bottom")
    ax.text(32, 0.34, "0.4 → aquí TERMINA", color=AMBER, fontsize=10, va="top")
    ax.axvspan(12, 28, color=GREEN, alpha=0.18, lw=0)
    ax.annotate("", xy=(12, 0.72), xytext=(28, 0.72),
                arrowprops=dict(arrowstyle="<->", color=GREEN, lw=2))
    ax.text(20, 0.76, "intervalo reportado: 12–28 s", ha="center",
            color=GREEN, fontsize=11, fontweight="bold")
    ax.set_ylim(0, 1.05)
    ax.set_xlim(0, 40)
    ax.set_ylabel("score", fontsize=9, color=MUTED)
    ax.set_xlabel("segundos", fontsize=9, color=MUTED)
    ax.tick_params(labelsize=9, colors=MUTED)
    ax.set_title("A) CÓMO DEBERÍA COMPORTARSE  ·  sube solo en el evento y baja después",
                 fontsize=12.5, color=GREEN, fontweight="bold", loc="left")

    # --- Caso B: lo que hace hoy ---
    import csv

    sup = {}
    with open(ROOT / "outputs/exp-supervised/score_curves_supervised.csv", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["video"] == "video_002.mp4":
                sup.setdefault("t", []).append(float(row["t"]))
                sup.setdefault("s", []).append(float(row["score"]))
    ax2 = axes[1]
    ax2.set_facecolor("white")
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    ax2.grid(axis="y", color="#e2e8f0", lw=0.7)
    ax2.set_axisbelow(True)
    ax2.plot(sup["t"], sup["s"], color=BLUE, lw=2.2)
    ax2.axhline(0.6, color=RED, ls="--", lw=1.3)
    ax2.axhline(0.4, color=AMBER, ls="--", lw=1.3)
    ax2.axvspan(0, max(sup["t"]), color=BLUE, alpha=0.10, lw=0)
    ax2.annotate("", xy=(0, 0.82), xytext=(max(sup["t"]), 0.82),
                 arrowprops=dict(arrowstyle="<->", color=BLUE, lw=2))
    ax2.text(max(sup["t"]) / 2, 0.86, "reportado: 0 s – fin del video",
             ha="center", color=BLUE, fontsize=11, fontweight="bold")
    ax2.text(max(sup["t"]) / 2, 0.20,
             "la línea nunca baja de 0.4 → el evento nunca se cierra",
             ha="center", color=RED, fontsize=10.5, fontweight="bold")
    ax2.axvspan(2, 8, color=GREEN, alpha=0.28, lw=0)
    ax2.text(5, 0.05, "real", ha="center", color=GREEN, fontsize=9, fontweight="bold")
    ax2.set_ylim(0, 1.05)
    ax2.set_xlim(0, max(sup["t"]))
    ax2.set_ylabel("score", fontsize=9, color=MUTED)
    ax2.set_xlabel("segundos", fontsize=9, color=MUTED)
    ax2.tick_params(labelsize=9, colors=MUTED)
    ax2.set_title("B) LO QUE HACE HOY (video_002, datos reales)  ·  se queda arriba todo el video",
                  fontsize=12.5, color=RED, fontweight="bold", loc="left")

    fig.suptitle("Cómo se decide el inicio y el fin: dos cruces del umbral",
                 fontsize=15, fontweight="bold", color=INK)
    fig.text(0.5, 0.012,
             "A) es un ejemplo esquemático para explicar la regla;  B) son datos reales del modelo.",
             ha="center", fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    out = FIG / "fig_como_se_forma_intervalo.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"OK {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
