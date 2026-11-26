"""Comparativa A1 (congelado) vs A2 (fine-tuning parcial). Datos reales.
Salida: docs/figs/fig_a1_vs_a2.png
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs/figs"

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

BG = "#f8fafc"
INK = "#0f172a"
MUTED = "#475569"
BLUE = "#2563eb"
AMBER = "#d97706"
GREEN = "#16a34a"
RED = "#dc2626"

# Valores medidos (ver outputs/eval y outputs/eval-a2, test UIBK calculado aparte)
A1 = {"uibk_f1": 0.803, "uibk_recall": 0.784, "ina_f1": 0.909, "ina_ev": 0.800, "ina_fp": 2}
A2 = {"uibk_f1": 0.837, "uibk_recall": 0.863, "ina_f1": 0.667, "ina_ev": 0.600, "ina_fp": 1}


def main() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    labels = ["F1\nfotos UIBK\n(test)", "Recall\nfotos UIBK\n(test)",
              "F1\nvideos\nINAIGEM", "Recall\neventos\nINAIGEM"]
    a1 = [A1["uibk_f1"], A1["uibk_recall"], A1["ina_f1"], A1["ina_ev"]]
    a2 = [A2["uibk_f1"], A2["uibk_recall"], A2["ina_f1"], A2["ina_ev"]]
    x = np.arange(len(labels))
    w = 0.36
    fig, ax = plt.subplots(figsize=(12, 6), facecolor=BG)
    ax.set_facecolor("white")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#e2e8f0", lw=0.8)
    ax.set_axisbelow(True)
    b1 = ax.bar(x - w / 2, a1, w, label="A1 · backbone congelado (feature extraction)",
                color=MUTED)
    b2 = ax.bar(x + w / 2, a2, w, label="A2 · fine-tuning de layer4", color=BLUE)
    for bars in (b1, b2):
        for b in bars:
            ax.annotate(f"{b.get_height():.3f}",
                        (b.get_x() + b.get_width() / 2, b.get_height()),
                        ha="center", va="bottom", fontsize=10, color=INK,
                        fontweight="bold")
    ax.set_xticks(x, labels, fontsize=10.5, color=INK)
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("valor (más alto = mejor)", fontsize=9, color=MUTED)
    ax.legend(frameon=False, fontsize=10, loc="upper left")
    ax.set_title("Transfer learning: congelar vs ajustar el último bloque",
                 fontsize=15, fontweight="bold", color=INK)
    ax.text(0.5, -0.22,
            "A2 mejora en fotos (su dominio de entrenamiento) y deja de responder «siempre sí»:\n"
            "baja los falsos positivos de 2 a 1, pero omite 2 eventos (video_001 y video_003, los más pequeños).\n"
            "Ojo: el F1 0.909 de A1 equivale a decir «siempre avalancha», porque 5 de 6 videos tienen evento.",
            transform=ax.transAxes, ha="center", va="top", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    out = FIG / "fig_a1_vs_a2.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"OK {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
