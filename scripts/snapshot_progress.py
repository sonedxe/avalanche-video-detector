"""Registro de versiones del detector: figura + fila en docs/PROGRESO.md.

Cada version guarda su curva de score y sus metricas, para comparar progreso
sin borrar iteraciones anteriores.

Uso:
  python scripts/snapshot_progress.py --version v2 --label "A1 congelado" \
      --curves outputs/exp-supervised/score_curves_supervised.csv \
      --metrics outputs/eval/metrics.json
Genera: docs/figs/progreso/<version>.png y actualiza docs/PROGRESO.md
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PROG = ROOT / "docs/figs/progreso"
REG = ROOT / "docs/progreso.json"

BG = "#f8fafc"
INK = "#0f172a"
MUTED = "#475569"
BLUE = "#2563eb"
GREEN = "#16a34a"
AMBER = "#d97706"
RED = "#dc2626"


def load_curves(path: Path) -> dict[str, tuple[list[float], list[float]]]:
    out: dict[str, tuple[list[float], list[float]]] = {}
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            ts, ss = out.setdefault(row["video"], ([], []))
            ts.append(float(row["t"]))
            ss.append(float(row["score"]))
    return out


def make_figure(version: str, label: str, curves: dict, summary: dict, note: str) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    fig, axes = plt.subplots(2, 3, figsize=(15, 7.6), facecolor=BG)
    fig.suptitle(f"{version} · {label}", fontsize=15, fontweight="bold", color=INK, y=0.985)
    for ax, (video, g) in zip(axes.flat, gt.items()):
        ax.set_facecolor("white")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", color="#e2e8f0", lw=0.7)
        ax.set_axisbelow(True)
        for (a, b) in g.get("intervals", []):
            ax.axvspan(a, b, color=GREEN, alpha=0.22, lw=0)
        for (a, b) in g.get("ambiguous", []):
            ax.axvspan(a, b, color=AMBER, alpha=0.16, lw=0)
        if video in curves:
            ts, ss = curves[video]
            ax.plot(ts, ss, lw=1.7, color=BLUE)
        ax.axhline(0.6, color=RED, ls="--", lw=1.0)
        ax.axhline(0.4, color=AMBER, ls="--", lw=1.0)
        estado = "avalancha" if g.get("label") else "sin avalancha"
        ax.set_title(f"{video.replace('.mp4', '')} · {estado}", fontsize=9.5, color=INK)
        ax.set_ylim(0, 1)
        ax.set_xlabel("segundos", fontsize=8, color=MUTED)
        ax.tick_params(labelsize=8, colors=MUTED)
    txt = (f"F1 video {summary.get('video_f1', 0):.3f}  ·  recall eventos "
           f"{summary.get('event_recall', 0):.2f}  ·  IoU {summary.get('event_iou_mean')}  ·  "
           f"FP temporales {summary.get('temporal_fp')}")
    fig.text(0.5, 0.938, txt, ha="center", fontsize=10.5, color=MUTED)
    fig.text(0.5, 0.012, note, ha="center", fontsize=9.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 0.92))
    PROG.mkdir(parents=True, exist_ok=True)
    out = PROG / f"{version}.png"
    fig.savefig(out, dpi=145, facecolor=BG)
    plt.close(fig)
    return out


def update_registry(version: str, label: str, summary: dict, note: str) -> None:
    reg = json.loads(REG.read_text(encoding="utf-8")) if REG.exists() else {"versions": []}
    reg["versions"] = [v for v in reg["versions"] if v["version"] != version]
    reg["versions"].append({
        "version": version, "label": label, "date": str(date.today()),
        "video_f1": summary.get("video_f1"), "video_recall": summary.get("video_recall"),
        "video_precision": summary.get("video_precision"),
        "event_recall": summary.get("event_recall"),
        "events_strict_iou30": summary.get("events_strict_iou30"),
        "predicted_seconds_total": summary.get("predicted_seconds_total"),
        "event_iou_mean": summary.get("event_iou_mean"),
        "start_err_mae_s": summary.get("start_err_mae_s"),
        "end_err_mae_s": summary.get("end_err_mae_s"),
        "temporal_fp": summary.get("temporal_fp"),
        "note": note, "figure": f"docs/figs/progreso/{version}.png",
    })
    reg["versions"].sort(key=lambda v: v["version"])
    REG.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = ["# Progreso del detector — historial de versiones", "",
             "Cada versión conserva su figura y sus métricas. El criterio de éxito es",
             "**una curva baja en todo el video y un pico solo donde hay evento**, incluido",
             "silencio total en `video_005` (sin avalancha).", "",
             "Dos métricas evitan autoengaño: **segundos marcados** (cuánto footage declara",
             "avalancha; menos es mejor) y **eventos estrictos** (IoU ≥ 0.3, localización real, ",
             "no solo solape).", "",
             "| Versión | Fecha | Qué cambió | F1 video | Eventos (estricto) | Segundos marcados | FP temporales | Figura |",
             "|---|---|---|---|---|---|---|---|"]
    for v in reg["versions"]:
        lines.append(
            f"| **{v['version']}** | {v['date']} | {v['label']} | {v['video_f1']} | "
            f"{v.get('events_strict_iou30')}/5 | {v.get('predicted_seconds_total')} s | "
            f"{v['temporal_fp']} | [ver]({v['figure'].replace('docs/', '')}) |")
    lines += ["", "## Notas por versión", ""]
    for v in reg["versions"]:
        lines += [f"### {v['version']} — {v['label']}", "", f"- {v['note']}", "",
                  f"![{v['version']}]({v['figure'].replace('docs/', '')})", ""]
    (ROOT / "docs/PROGRESO.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--curves", required=True)
    ap.add_argument("--metrics", default="", help="JSON de evaluate.py (opcional si usas --summary-json)")
    ap.add_argument("--note", default="")
    ap.add_argument("--summary-json", default=None,
                    help="JSON plano con las métricas (si no viene de evaluate.py)")
    ap.add_argument("--figure", default=None,
                    help="Usar esta figura ya generada en vez de crearla")
    ap.add_argument("--no-figure", action="store_true")
    args = ap.parse_args()

    curves = load_curves(ROOT / args.curves) if args.curves else {}
    if args.summary_json:
        summary = json.loads((ROOT / args.summary_json).read_text(encoding="utf-8"))
    else:
        data = json.loads((ROOT / args.metrics).read_text(encoding="utf-8"))
        summary = data.get("supervised", data).get("summary", data)
    if args.figure:
        out = ROOT / args.figure
        PROG.mkdir(parents=True, exist_ok=True)
        dest = PROG / f"{args.version}.png"
        if out.resolve() != dest.resolve():
            dest.write_bytes(out.read_bytes())
    elif args.no_figure:
        out = PROG / f"{args.version}.png"
    else:
        out = make_figure(args.version, args.label, curves, summary, args.note)
    update_registry(args.version, args.label, summary, args.note)
    print(f"OK {out} y docs/PROGRESO.md actualizado")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
