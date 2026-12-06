"""Evaluacion exp1/exp-supervised vs verdad de campo + figura para supervisor.

Metricas separadas (protocolo §5):
- Video: TP/FP/FN/TN, precision, recall.
- Evento: recall (solape>0), IoU medio, error inicio/fin (solo TP).
- FP temporales (segmentos fuera de intervals/ambiguous).
Salidas: outputs/eval/metrics.json, report.md, figure.png
Uso: python scripts/evaluate.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/eval"


def load_json_results(dir_path: Path) -> dict[str, dict]:
    out = {}
    for p in sorted(dir_path.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out[d["video"]] = d
    return out


def overlap(a, b) -> float:
    return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))


def iou(a, b) -> float:
    inter = overlap(a, b)
    union = (a[1] - a[0]) + (b[1] - b[0]) - inter
    return inter / union if union > 0 else 0.0


def evaluate(results: dict[str, dict], gt: dict) -> dict:
    rows = []
    tp = fp = fn = tn = 0
    ev_total = ev_hit = ev_strict = 0
    ious, start_err, end_err, temporal_fp = [], [], [], 0
    pred_dur = 0.0
    for video, g in gt.items():
        r = results.get(video)
        if r is None:
            continue
        truth_pos = bool(g.get("label"))
        pred_pos = r.get("classification") == "avalanche_detected"
        if truth_pos and pred_pos:
            tp += 1
        elif truth_pos:
            fn += 1
        elif pred_pos:
            fp += 1
        else:
            tn += 1
        gt_ivs = [tuple(x) for x in g.get("intervals", [])]
        amb = [tuple(x) for x in g.get("ambiguous", [])]
        segs = [(s["start_seconds"], s["end_seconds"]) for s in r.get("segments", [])]
        pred_dur += sum(e - s for s, e in segs)
        hit_here, iou_here, ds, de = False, 0.0, None, None
        for giv in gt_ivs:
            ev_total += 1
            matches = [(s, iou(s, giv)) for s in segs if overlap(s, giv) > 0]
            if matches:
                ev_hit += 1
                hit_here = True
                best = max(matches, key=lambda x: x[1])
                iou_here = max(iou_here, best[1])
                if best[1] >= 0.3:
                    ev_strict += 1
                ious.append(best[1])
                ds = abs(best[0][0] - giv[0])
                de = abs(best[0][1] - giv[1])
                start_err.append(ds)
                end_err.append(de)
        if truth_pos and not hit_here:
            # sin solape: FP temporales si el modelo segmenta fuera de verdad/ambiguo
            for s in segs:
                if not any(overlap(s, iv) > 0 for iv in gt_ivs + amb):
                    temporal_fp += 1
        elif not truth_pos:
            for s in segs:
                if not any(overlap(s, iv) > 0 for iv in amb):
                    temporal_fp += 1
        rows.append({
            "video": video, "truth": "avalancha" if truth_pos else "no",
            "pred": "avalancha" if pred_pos else "no",
            "segments": ";".join(f"{s:.1f}-{e:.1f}" for s, e in segs) or "-",
            "event_hit": hit_here if truth_pos else None,
            "iou": round(iou_here, 3) if hit_here else None,
            "start_err": round(ds, 2) if ds is not None else None,
            "end_err": round(de, 2) if de is not None else None,
            "max_score": r.get("max_score"),
        })
    n = tp + fp + fn + tn
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    summary = {
        "videos": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "video_precision": round(prec, 3), "video_recall": round(rec, 3),
        "video_accuracy": round((tp + tn) / n, 3) if n else 0.0,
        "video_f1": round(2 * prec * rec / (prec + rec), 3) if prec + rec else 0.0,
        "events_total": ev_total, "events_hit": ev_hit,
        "events_strict_iou30": ev_strict,
        "event_recall": round(ev_hit / ev_total, 3) if ev_total else 0.0,
        "event_recall_strict": round(ev_strict / ev_total, 3) if ev_total else 0.0,
        "predicted_seconds_total": round(pred_dur, 1),
        "event_iou_mean": round(sum(ious) / len(ious), 3) if ious else None,
        "start_err_mae_s": round(sum(start_err) / len(start_err), 2) if start_err else None,
        "end_err_mae_s": round(sum(end_err) / len(end_err), 2) if end_err else None,
        "temporal_fp": temporal_fp,
    }
    return {"summary": summary, "rows": rows}


def _load_curves(path: Path) -> dict[str, tuple[list[float], list[float]]]:
    curves: dict[str, tuple[list[float], list[float]]] = {}
    if not path.exists():
        return curves
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            ts, ss = curves.setdefault(row["video"], ([], []))
            ts.append(float(row["t"]))
            ss.append(float(row["score"]))
    return curves


def make_figure(gt: dict, sup: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    zero = _load_curves(ROOT / "outputs/exp1/score_curves.csv")
    supc = _load_curves(ROOT / "outputs/exp-supervised/score_curves_supervised.csv")
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    fig.suptitle("Detección de avalanchas — 6 videos INAIGEM (verdad de campo vs. modelos)",
                 fontsize=13, fontweight="bold")
    for ax, (video, g) in zip(axes.flat, gt.items()):
        for (a, b) in g.get("intervals", []):
            ax.axvspan(a, b, color="#16a34a", alpha=0.22, label="verdad")
        for (a, b) in g.get("ambiguous", []):
            ax.axvspan(a, b, color="#f59e0b", alpha=0.18, label="ambiguo")
        if video in zero:
            ts, ss = zero[video]
            ax.plot(ts, ss, lw=1.1, color="#64748b", label="zero-shot SigLIP")
        if video in supc:
            ts, ss = supc[video]
            ax.plot(ts, ss, lw=1.6, color="#1d4ed8", label="supervisado ResNet50")
        ax.axhline(0.6, color="#dc2626", ls="--", lw=0.8)
        ax.axhline(0.4, color="#f59e0b", ls="--", lw=0.8)
        label = "avalancha" if g.get("label") else "sin avalancha"
        ax.set_title(f"{video}  ({label})", fontsize=9)
        ax.set_ylim(0, 1)
        ax.tick_params(labelsize=7)
        ax.set_xlabel("segundos", fontsize=7)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    seen = dict(zip(labels, handles))
    fig.legend(seen.values(), seen.keys(), loc="lower center", ncol=4, fontsize=9)
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    fig.savefig(OUT / "figure.png", dpi=150)
    print(f"figura -> {OUT / 'figure.png'}")


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Evaluar resultados vs verdad de campo")
    ap.add_argument("--zero-dir", default="outputs/exp1")
    ap.add_argument("--sup-dir", default="outputs/exp-supervised")
    ap.add_argument("--out-dir", default="outputs/eval")
    args = ap.parse_args()

    OUT = (ROOT / args.out_dir)
    OUT.mkdir(parents=True, exist_ok=True)
    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    zero = evaluate(load_json_results(ROOT / args.zero_dir), gt)
    sup = evaluate(load_json_results(ROOT / args.sup_dir), gt)
    (OUT / "metrics.json").write_text(
        json.dumps({"zero_shot": zero, "supervised": sup}, indent=2), encoding="utf-8")

    lines = ["# Evaluación — 6 videos INAIGEM (piloto)", "",
             "Comparación con la misma configuración de pipeline (1 FPS + refine 5 FPS,",
             "enter 0.6 / exit 0.4). Umbrales provisionales; n=6, no validación general.", ""]
    for name, block in (("Zero-shot SigLIP", zero), ("Supervisado ResNet50 (Baseline A)", sup)):
        s = block["summary"]
        lines += [f"## {name}", "",
                  f"- Video: precision {s['video_precision']} · recall {s['video_recall']} "
                  f"· F1 {s['video_f1']} · acc {s['video_accuracy']}  ({s['tp']}TP/{s['fp']}FP/{s['fn']}FN/{s['tn']}TN)",
                  f"- Eventos: recall {s['event_recall']} ({s['events_hit']}/{s['events_total']}) "
                  f"· IoU medio {s['event_iou_mean']} · MAE inicio {s['start_err_mae_s']}s "
                  f"· MAE fin {s['end_err_mae_s']}s",
                  f"- Falsos positivos temporales: {s['temporal_fp']}", "",
                  "| Video | Real | Pred | Segmentos | Evento hallado | IoU | Δinicio | Δfin |",
                  "|---|---|---|---|---|---|---|---|"]
        for r in block["rows"]:
            lines.append(f"| {r['video']} | {r['truth']} | {r['pred']} | {r['segments']} | "
                         f"{'' if r['event_hit'] is None else ('sí' if r['event_hit'] else 'no')} | "
                         f"{'' if r['iou'] is None else r['iou']} | "
                         f"{'' if r['start_err'] is None else r['start_err']} | "
                         f"{'' if r['end_err'] is None else r['end_err']} |")
        lines.append("")
    (OUT / "report.md").write_text("\n".join(lines), encoding="utf-8")

    if (ROOT / "outputs/exp-supervised/score_curves_supervised.csv").exists():
        make_figure(gt, sup)
    else:
        print("faltan curvas supervisadas; corre scripts/dump_supervised_scores.py")

    print(json.dumps({"zero_shot": zero["summary"], "supervised": sup["summary"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
