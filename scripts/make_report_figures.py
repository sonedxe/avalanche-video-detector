"""Genera el paquete visual del avance (para informe/supervisor).
Salidas en outputs/eval/figs/:
  fig_scores.png      curvas por video (zero-shot vs supervisado)
  fig_timeline.png    lineas de tiempo verdad vs predicho (tipo UI)
  fig_metrics.png     barras comparativas
  fig_training.png    curvas de entrenamiento Baseline A
  fig_dataset.png     composicion del dataset
  fig_terminal.png    captura estilo terminal (train + eval)
  fig_pipeline.png    diagrama del pipeline
Uso: python scripts/make_report_figures.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
FIG = ROOT / "outputs/eval/figs"

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

INK = "#0f172a"
MUTED = "#64748b"
GREEN = "#16a34a"
RED = "#dc2626"
AMBER = "#d97706"
BLUE = "#1d4ed8"
BG = "#f8fafc"


def load_curves(path: Path) -> dict[str, tuple[list[float], list[float]]]:
    out: dict[str, tuple[list[float], list[float]]] = {}
    if not path.exists():
        return out
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            ts, ss = out.setdefault(row["video"], ([], []))
            ts.append(float(row["t"]))
            ss.append(float(row["score"]))
    return out


def load_gt() -> dict:
    return yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]


def load_metrics() -> dict:
    return json.loads((ROOT / "outputs/eval/metrics.json").read_text(encoding="utf-8"))


def _style(ax) -> None:
    ax.set_facecolor("white")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#e2e8f0", lw=0.6)
    ax.set_axisbelow(True)


def fig_scores(gt: dict) -> Path:
    zero = load_curves(ROOT / "outputs/exp1/score_curves.csv")
    sup = load_curves(ROOT / "outputs/exp-supervised/score_curves_supervised.csv")
    fig, axes = plt.subplots(2, 3, figsize=(15, 8), facecolor=BG)
    fig.suptitle("Score temporal por video — zero-shot SigLIP vs. supervisado ResNet50",
                 fontsize=15, fontweight="bold", color=INK)
    for ax, (video, g) in zip(axes.flat, gt.items()):
        _style(ax)
        for (a, b) in g.get("intervals", []):
            ax.axvspan(a, b, color=GREEN, alpha=0.20, lw=0)
        for (a, b) in g.get("ambiguous", []):
            ax.axvspan(a, b, color=AMBER, alpha=0.16, lw=0)
        if video in zero:
            ts, ss = zero[video]
            ax.plot(ts, ss, lw=1.1, color=MUTED, label="zero-shot SigLIP")
        if video in sup:
            ts, ss = sup[video]
            ax.plot(ts, ss, lw=1.7, color=BLUE, label="supervisado ResNet50")
        ax.axhline(0.6, color=RED, ls="--", lw=0.9, alpha=0.8)
        ax.axhline(0.4, color=AMBER, ls="--", lw=0.9, alpha=0.8)
        etiqueta = "avalancha" if g.get("label") else "sin avalancha"
        ax.set_title(f"{video.replace('.mp4','')}  ·  {etiqueta}", fontsize=10, color=INK)
        ax.set_ylim(0, 1)
        ax.set_xlabel("segundos", fontsize=8, color=MUTED)
        ax.tick_params(labelsize=8, colors=MUTED)
    handles = [
        plt.Line2D([], [], color=GREEN, lw=8, alpha=0.35, label="verdad de campo"),
        plt.Line2D([], [], color=AMBER, lw=8, alpha=0.3, label="tramo ambiguo"),
        plt.Line2D([], [], color=MUTED, lw=1.4, label="zero-shot SigLIP"),
        plt.Line2D([], [], color=BLUE, lw=2, label="supervisado ResNet50"),
        plt.Line2D([], [], color=RED, ls="--", lw=1, label="umbral 0.6 / 0.4"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    out = FIG / "fig_scores.png"
    fig.savefig(out, dpi=160, facecolor=BG)
    plt.close(fig)
    return out


def fig_timeline(gt: dict, metrics: dict) -> Path:
    """Lineas de tiempo: verdad (verde) vs predicho (rojo) por video."""
    pred = {}
    for r in metrics["supervised"]["rows"]:
        segs = []
        if r["segments"] != "-":
            for part in r["segments"].split(";"):
                a, b = part.split("-")
                segs.append((float(a), float(b)))
        pred[r["video"]] = segs
    n = len(gt)
    fig, axes = plt.subplots(n, 1, figsize=(14, 1.15 * n + 1.2), facecolor=BG)
    fig.suptitle("Localización temporal — verdad de campo vs. intervalo predicho",
                 fontsize=15, fontweight="bold", color=INK)
    for ax, (video, g) in zip(axes, gt.items()):
        dur = max([*[b for _, b in g.get("intervals", [])], 1.0])
        ax.set_xlim(0, 1)
        ax.set_ylim(-0.55, 0.95)
        ax.axis("off")
        ax.text(-0.012, 0.55, video.replace(".mp4", ""), ha="right", va="center",
                fontsize=9, color=INK, transform=ax.transAxes)
        # barra verdad
        ax.add_patch(FancyBboxPatch((0.0, 0.30), 1.0, 0.22, boxstyle="round,pad=0.002",
                                    fc="#e2e8f0", ec="none"))
        ax.add_patch(FancyBboxPatch((0.0, 0.05), 1.0, 0.22, boxstyle="round,pad=0.002",
                                    fc="#f1f5f9", ec="none"))
        for (a, b) in g.get("intervals", []):
            ax.add_patch(FancyBboxPatch((a / dur, 0.30), (b - a) / dur, 0.22,
                                        boxstyle="round,pad=0.002", fc=GREEN, ec="none", alpha=0.85))
            ax.text((a + b) / 2 / dur, 0.41, f"{a:.0f}–{b:.0f}s", ha="center", va="center",
                    fontsize=8, color="white", fontweight="bold")
        for (a, b) in g.get("ambiguous", []):
            ax.add_patch(FancyBboxPatch((a / dur, 0.30), (b - a) / dur, 0.22,
                                        boxstyle="round,pad=0.002", fc=AMBER, ec="none", alpha=0.45))
        for (a, b) in pred.get(video, []):
            ax.add_patch(FancyBboxPatch((max(0, a) / dur, 0.05), min(1, (b - a) / dur), 0.22,
                                        boxstyle="round,pad=0.002", fc=RED, ec="none", alpha=0.75))
        ax.text(1.012, 0.41, "verdad", fontsize=8, color=MUTED, va="center", transform=ax.transAxes)
        ax.text(1.012, 0.16, "predicho", fontsize=8, color=MUTED, va="center", transform=ax.transAxes)
    fig.tight_layout(rect=(0.06, 0.02, 0.95, 0.93))
    out = FIG / "fig_timeline.png"
    fig.savefig(out, dpi=160, facecolor=BG)
    plt.close(fig)
    return out


def fig_metrics(metrics: dict) -> Path:
    z = metrics["zero_shot"]["summary"]
    s = metrics["supervised"]["summary"]
    labels = ["Recall video", "Precisión video", "F1 video", "Recall eventos", "IoU medio"]
    zv = [z["video_recall"], z["video_precision"], z["video_f1"],
          z["event_recall"], z["event_iou_mean"] or 0]
    sv = [s["video_recall"], s["video_precision"], s["video_f1"],
          s["event_recall"], s["event_iou_mean"] or 0]
    import numpy as np

    x = np.arange(len(labels))
    w = 0.36
    fig, ax = plt.subplots(figsize=(11, 5), facecolor=BG)
    _style(ax)
    b1 = ax.bar(x - w / 2, zv, w, label="zero-shot SigLIP", color=MUTED)
    b2 = ax.bar(x + w / 2, sv, w, label="supervisado ResNet50", color=BLUE)
    for bars in (b1, b2):
        for b in bars:
            ax.annotate(f"{b.get_height():.2f}", (b.get_x() + b.get_width() / 2, b.get_height()),
                        ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_xticks(x, labels, fontsize=10, color=INK)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("valor", fontsize=9, color=MUTED)
    ax.set_title("Métricas en los 6 videos INAIGEM (n=6, umbrales provisionales)",
                 fontsize=14, fontweight="bold", color=INK)
    ax.legend(frameon=False, fontsize=10)
    fig.tight_layout()
    out = FIG / "fig_metrics.png"
    fig.savefig(out, dpi=160, facecolor=BG)
    plt.close(fig)
    return out


def fig_training() -> Path:
    rows = list(csv.DictReader(open(ROOT / "outputs/train/baseline-a/log.csv", encoding="utf-8")))
    ep = [int(r["epoch"]) for r in rows]
    loss = [float(r["train_loss"]) for r in rows]
    f1 = [float(r["val_f1"]) for r in rows]
    prec = [float(r["val_precision"]) for r in rows]
    rec = [float(r["val_recall"]) for r in rows]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.6), facecolor=BG)
    for ax in (ax1, ax2):
        _style(ax)
    ax1.plot(ep, loss, marker="o", color=BLUE, lw=2)
    ax1.set_title("Pérdida de entrenamiento", fontsize=12, color=INK)
    ax1.set_xlabel("época", fontsize=9, color=MUTED)
    ax1.set_ylabel("BCE", fontsize=9, color=MUTED)
    ax1.set_ylim(0, max(loss) * 1.25)
    ax2.plot(ep, f1, marker="o", color=GREEN, lw=2, label="F1")
    ax2.plot(ep, prec, marker="s", color=MUTED, lw=1.2, label="precisión")
    ax2.plot(ep, rec, marker="^", color=AMBER, lw=1.2, label="recall")
    best = max(range(len(f1)), key=lambda i: f1[i])
    ax2.scatter([ep[best]], [f1[best]], s=140, facecolor="none", edgecolor=RED, lw=2, zorder=5)
    ax2.annotate(f"mejor F1 {f1[best]:.3f} (ep {ep[best]})", (ep[best], f1[best]),
                 textcoords="offset points", xytext=(8, -18), fontsize=9, color=RED)
    ax2.set_title("Validación por época", fontsize=12, color=INK)
    ax2.set_xlabel("época", fontsize=9, color=MUTED)
    ax2.set_ylim(0, 1.02)
    ax2.legend(frameon=False, fontsize=9)
    fig.suptitle("Baseline A — ResNet50 (cabeza, backbone congelado) sobre UIBK",
                 fontsize=14, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out = FIG / "fig_training.png"
    fig.savefig(out, dpi=160, facecolor=BG)
    plt.close(fig)
    return out


def fig_dataset() -> Path:
    bloques = [
        ("UIBK fotos\n(glide/loose/slab/none)", 4090),
        ("Fotos distractores\n(niebla/nubes/ventisca)", 214),
        ("Timelapse UFS\n(stills)", 36),
        ("Videos propios\nINAIGEM", 6),
        ("Videos positivos\nexternos", 3),
    ]
    fig, ax = plt.subplots(figsize=(10, 4.6), facecolor=BG)
    _style(ax)
    names = [b[0] for b in bloques]
    vals = [b[1] for b in bloques]
    colors = [GREEN, MUTED, "#0ea5e9", BLUE, AMBER]
    bars = ax.barh(names, vals, color=colors, height=0.62)
    ax.set_xscale("log")
    ax.set_xlim(1, 10000)
    for b, v in zip(bars, vals):
        ax.annotate(f"{v}", (v, b.get_y() + b.get_height() / 2), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=10,
                    color=INK, fontweight="bold")
    ax.set_title("Composición del dataset en bloque (escala logarítmica)",
                 fontsize=14, fontweight="bold", color=INK)
    ax.set_xlabel("nº de elementos", fontsize=9, color=MUTED)
    ax.tick_params(labelsize=9, colors=INK)
    fig.tight_layout()
    out = FIG / "fig_dataset.png"
    fig.savefig(out, dpi=160, facecolor=BG)
    plt.close(fig)
    return out


def fig_terminal(metrics: dict) -> Path:
    log = (ROOT / "outputs/train/baseline-a/console.log").read_text(encoding="utf-8").splitlines()
    train_lines = [ln for ln in log if ln.startswith(("device=", "train_items", "parametros",
                                                      "split:", "epoch", "early", "OK ->"))]
    text1 = "$ python scripts/train_image_classifier.py --config configs/train.yaml\n" + \
            "\n".join(train_lines[:18])
    z = metrics["zero_shot"]["summary"]
    s = metrics["supervised"]["summary"]
    text2 = ("$ python scripts/evaluate.py\n"
             f"ZERO-SHOT   precision {z['video_precision']:.3f}  recall {z['video_recall']:.3f}  "
             f"F1 {z['video_f1']:.3f}  eventos {z['events_hit']}/{z['events_total']}\n"
             f"SUPERVISADO precision {s['video_precision']:.3f}  recall {s['video_recall']:.3f}  "
             f"F1 {s['video_f1']:.3f}  eventos {s['events_hit']}/{s['events_total']}\n"
             f"localizacion IoU {s['event_iou_mean']}  MAE inicio {s['start_err_mae_s']}s  "
             f"MAE fin {s['end_err_mae_s']}s  FP temporales {s['temporal_fp']}")
    fig = plt.figure(figsize=(13.5, 8.2), facecolor="#0b1220")
    ax1 = fig.add_axes((0.04, 0.50, 0.93, 0.42))
    ax2 = fig.add_axes((0.04, 0.06, 0.93, 0.30))
    for ax, blk in ((ax1, text1), (ax2, text2)):
        ax.set_facecolor("#0b1220")
        ax.axis("off")
        ax.text(0, 1, blk, fontsize=9.2, color="#22c55e", family="monospace",
                va="top", linespacing=1.6, transform=ax.transAxes)
    fig.text(0.04, 0.965, "Windows PowerShell — salida real de la ejecución (renderizada)",
             fontsize=11, color="#94a3b8", family="monospace", weight="bold")
    fig.text(0.04, 0.02, "Log original: outputs/train/baseline-a/console.log · "
                         "métricas: outputs/eval/metrics.json",
             fontsize=8.5, color="#64748b", family="monospace")
    out = FIG / "fig_terminal.png"
    fig.savefig(out, dpi=160, facecolor="#0b1220")
    plt.close(fig)
    return out


def fig_pipeline() -> Path:
    steps = [
        ("Video local", "mp4 / webm"),
        ("Muestreo 1 FPS", "frames + timestamps"),
        ("Backbone ResNet50", "score por frame"),
        ("Histéresis", "enter 0.6 / exit 0.4"),
        ("Refinado 5 FPS", "±3 s del candidato"),
        ("JSON + CSV", "intervalos y clases"),
    ]
    fig, ax = plt.subplots(figsize=(14, 3.2), facecolor=BG)
    ax.axis("off")
    ax.set_xlim(-0.1, len(steps) * 2.3 + 0.1)
    ax.set_ylim(0, 2)
    for i, (title, sub) in enumerate(steps):
        x = i * 2.3 + 0.15
        ax.add_patch(FancyBboxPatch((x, 0.55), 1.95, 0.9, boxstyle="round,pad=0.06",
                                    fc="white", ec=BLUE if i % 2 == 0 else GREEN, lw=1.6))
        ax.text(x + 0.97, 1.13, title, ha="center", va="center", fontsize=10,
                color=INK, fontweight="bold")
        ax.text(x + 0.97, 0.80, sub, ha="center", va="center", fontsize=8, color=MUTED)
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + 2.28, 1.0), xytext=(x + 2.05, 1.0),
                        arrowprops=dict(arrowstyle="->", color=MUTED, lw=1.5))
    ax.set_title("Pipeline de detección (MVP implementado y ejecutado)",
                 fontsize=14, fontweight="bold", color=INK)
    out = FIG / "fig_pipeline.png"
    fig.savefig(out, dpi=160, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return out


def main() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    gt = load_gt()
    metrics = load_metrics()
    outs = [
        fig_scores(gt),
        fig_timeline(gt, metrics),
        fig_metrics(metrics),
        fig_training(),
        fig_dataset(),
        fig_terminal(metrics),
        fig_pipeline(),
    ]
    for o in outs:
        print(f"OK {o.name} ({o.stat().st_size / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
