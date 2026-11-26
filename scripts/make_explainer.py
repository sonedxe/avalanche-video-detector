"""Lamina explicativa simple: que construimos, que aprendio, donde falla.
Salida: docs/figs/fig_explicacion.png
Uso: python scripts/make_explainer.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs/figs"

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

BG = "#f8fafc"
INK = "#0f172a"
MUTED = "#475569"
GREEN = "#16a34a"
BLUE = "#2563eb"
RED = "#dc2626"
AMBER = "#d97706"


def curves(path: Path) -> dict[str, tuple[list[float], list[float]]]:
    out: dict[str, tuple[list[float], list[float]]] = {}
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            ts, ss = out.setdefault(row["video"], ([], []))
            ts.append(float(row["t"]))
            ss.append(float(row["score"]))
    return out


def main() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(15, 8.6), facecolor=BG)

    # --- Tres tarjetas superiores ---
    cards = [
        ("QUÉ CONSTRUIMOS", BLUE,
         "Un programa que mira un video\ny responde dos cosas:\n\n"
         "¿hay avalancha?\n¿en qué segundos?"),
        ("QUÉ APRENDIÓ", GREEN,
         "Le mostramos 4090 fotos que\nexpertos ya habían marcado.\n\n"
         "En fotos nuevas acierta\nunas 8 de cada 10."),
        ("DÓNDE FALLA", RED,
         "En tus 6 videos dice\n«avalancha» en TODOS,\n"
         "incluso donde no hay.\n\nY marca el video entero,\nno el tramo exacto."),
    ]
    for i, (title, color, body) in enumerate(cards):
        ax = fig.add_axes((0.035 + i * 0.325, 0.60, 0.29, 0.30))
        ax.axis("off")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.add_patch(FancyBboxPatch((0.02, 0.03), 0.96, 0.94, boxstyle="round,pad=0.02",
                                    fc="white", ec=color, lw=3))
        ax.text(0.5, 0.84, title, ha="center", va="center", fontsize=15,
                color=color, fontweight="bold")
        ax.text(0.5, 0.44, body, ha="center", va="center", fontsize=12.5, color=INK,
                linespacing=1.7)

    # --- Dos curvas: el caso que funciona y el que no ---
    sup = curves(ROOT / "outputs/exp-supervised/score_curves_supervised.csv")
    panels = [
        ("video_002 · SÍ hay avalancha (2–8 s)", "video_002.mp4", (2.0, 8.0), GREEN,
         (0.0, 38.6)),
        ("video_005 · NO hay avalancha", "video_005.mp4", None, RED, (0.0, 410.6)),
    ]
    for i, (title, video, truth, color, reported) in enumerate(panels):
        ax = fig.add_axes((0.075 + i * 0.47, 0.10, 0.38, 0.34))
        ax.set_facecolor("white")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", color="#e2e8f0", lw=0.7)
        ax.set_axisbelow(True)
        ts, ss = sup[video]
        ax.plot(ts, ss, lw=2.0, color=BLUE)
        ax.axhline(0.6, color=RED, ls="--", lw=1.4)
        ax.text(0.5, 0.585, "umbral 0.6", ha="left", va="top", fontsize=9, color=RED)
        if truth:
            ax.axvspan(truth[0], truth[1], color=GREEN, alpha=0.30, lw=0)
            ax.text(sum(truth) / 2, 0.36, "avalancha real\n2–8 s", ha="center", va="center",
                    fontsize=9, color=GREEN, fontweight="bold",
                    bbox=dict(fc="white", ec="none", alpha=0.75, pad=1.5))
        else:
            ax.text(ts[len(ts) // 2], 0.30, "aquí no hay nada", ha="center", fontsize=10,
                    color=RED, fontweight="bold")
        # Barra de lo que el sistema REPORTA (arriba de la curva)
        ax.add_patch(FancyBboxPatch((reported[0], 0.90), reported[1] - reported[0], 0.055,
                                    boxstyle="square,pad=0", fc=AMBER, ec="none"))
        ax.text((reported[0] + reported[1]) / 2, 0.965,
                "lo que reporta el sistema: TODO el video" if truth else
                "lo que reporta: TODO el video, sin haber nada",
                ha="center", va="bottom", fontsize=9, color=AMBER, fontweight="bold")
        ax.set_ylim(0, 1.12)
        ax.set_title(title, fontsize=12.5, color=color if truth else INK, fontweight="bold")
        ax.set_xlabel("segundos", fontsize=9, color=MUTED)
        ax.tick_params(labelsize=9, colors=MUTED)

    # --- Mensaje central ---
    fig.text(0.5, 0.485, "El problema de fondo: para el modelo, una nube de nieve que cae "
                         "y una nube quieta se ven igual.",
             ha="center", va="center", fontsize=13.5, color=INK, fontweight="bold")
    fig.text(0.5, 0.018, "Por eso grita «avalancha» siempre. Para dejar de gritar necesita "
                         "aprender a distinguir nubosidad y ver el movimiento, no fotos sueltas.",
             ha="center", va="center", fontsize=11, color=MUTED)

    out = FIG / "fig_explicacion.png"
    fig.savefig(out, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"OK {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
