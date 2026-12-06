"""Experimento LOVO (leave-one-video-out) con features ResNet50 congeladas.

Entrena una regresion logistica por fold (5 videos) y evalua en el video
restante. El umbral de localizacion se elige SOLO con los 5 videos de
entrenamiento, maximizando recall de eventos; nunca con el video de test.

Uso:
  .\\.venv\\Scripts\\python.exe scripts\\run_lovo.py
  .\\.venv\\Scripts\\python.exe scripts\\run_lovo.py --force-features
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import av
import numpy as np
import torch
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from avalanche_detector import sampling  # noqa: E402
from avalanche_detector.temporal_localizer import localize  # noqa: E402
from avalanche_detector.training.uibk import preprocess_image  # noqa: E402
from avalanche_detector.video_io import get_metadata  # noqa: E402

FPS = 2.0
IMAGE_SIZE = 224
BACKBONE = "resnet50.a1_in1k"
OUT_DIR = ROOT / "outputs" / "lovo"
FEAT_DIR = OUT_DIR / "features"
FIG_PATH = ROOT / "docs" / "figs" / "progreso" / "v5_lovo.png"


def log(msg: str) -> None:
    print(msg, flush=True)


def _extract_frames_streaming(video_path: Path, timestamps: list[float]):
    """Equivalente a video_io.extract_frames_at_timestamps pero en streaming.

    La funcion del repo materializa TODOS los frames decodificados en memoria
    (~8.5 GB para video_005); aqui se guardan solo dos frames candidatos.
    La semantica es la misma: frame mas cercano a cada timestamp.
    """
    targets = list(timestamps)
    out: list = [None] * len(targets)
    idx = 0
    prev_t: float | None = None
    prev_frame = None
    last_frame = None
    with av.open(str(video_path)) as container:
        stream = container.streams.video[0]
        for frame in container.decode(stream):
            if frame.time is None:
                continue
            t = float(frame.time)
            last_frame = frame
            while idx < len(targets) and targets[idx] <= t:
                target = targets[idx]
                if prev_frame is None:
                    chosen = frame
                elif abs(prev_t - target) <= abs(t - target):
                    chosen = prev_frame
                else:
                    chosen = frame
                out[idx] = chosen.to_image()
                idx += 1
            prev_t, prev_frame = t, frame
    while idx < len(targets):
        if last_frame is None:
            raise RuntimeError(f"No se pudo decodificar {video_path}")
        out[idx] = last_frame.to_image()
        idx += 1
    if any(img is None for img in out):
        raise RuntimeError(f"Extraccion incompleta en {video_path}")
    return out


def _build_backbone(device: str):
    import timm

    model = timm.create_model(BACKBONE, pretrained=True, num_classes=0)
    model.to(device)
    model.eval()
    return model


def _compute_features(video_path: Path, cache_path: Path, device: str, model, force: bool):
    if cache_path.exists() and not force:
        data = np.load(cache_path)
        times = data["times"]
        feats = data["features"]
        log(f"  cache OK {cache_path.name}: {feats.shape}")
        return times, feats

    meta = get_metadata(video_path)
    times = sampling.uniform_timestamps(meta.duration_seconds, FPS)
    log(f"  decodificando {video_path.name} ({meta.duration_seconds:.1f}s, {len(times)} muestras @ {FPS} FPS)...")
    t0 = time.time()
    frames = _extract_frames_streaming(video_path, times)
    log(f"  frames extraidos en {time.time() - t0:.1f}s; calculando embeddings...")

    feats: list[np.ndarray] = []
    batch_size = 32
    with torch.inference_mode():
        for i in range(0, len(frames), batch_size):
            batch = torch.stack(
                [preprocess_image(img, IMAGE_SIZE) for img in frames[i : i + batch_size]]
            ).to(device)
            f = model(batch)
            feats.append(f.float().cpu().numpy())
            if (i // batch_size) % 10 == 0:
                log(f"    {min(i + batch_size, len(frames))}/{len(frames)}")
    del frames
    features = np.concatenate(feats, axis=0).astype(np.float32)
    np.savez_compressed(cache_path, times=np.asarray(times, dtype=np.float64), features=features)
    log(f"  guardado {cache_path.name}: {features.shape} en {time.time() - t0:.1f}s")
    return np.asarray(times, dtype=np.float64), features


def _labels_for(times: np.ndarray, intervals, ambiguous) -> np.ndarray:
    """1 positivo, 0 negativo evaluable, -1 ambiguo (excluido)."""
    y = np.zeros(len(times), dtype=np.int8)
    for i, t in enumerate(times):
        if any(float(s) <= t <= float(e) for s, e in intervals):
            y[i] = 1
        elif any(float(s) <= t <= float(e) for s, e in ambiguous):
            y[i] = -1
        else:
            y[i] = 0
    return y


def _overlap(a, b) -> float:
    return min(a[1], b[1]) - max(a[0], b[0])


def _iou(a, b) -> float:
    inter = _overlap(a, b)
    if inter <= 0:
        return 0.0
    union = max(a[1], b[1]) - min(a[0], b[0])
    return max(0.0, inter / union) if union > 0 else 0.0


def _event_stats(gt_intervals, pred_intervals):
    gt_intervals = [tuple(map(float, x)) for x in gt_intervals]
    pred_intervals = [tuple(map(float, x)) for x in pred_intervals]
    detected = sum(
        1 for g in gt_intervals if any(_overlap(g, p) > 1e-9 for p in pred_intervals)
    )
    tp_segments = sum(
        1 for p in pred_intervals if any(_overlap(g, p) > 1e-9 for g in gt_intervals)
    )
    fp_segments = len(pred_intervals) - tp_segments
    best_ious = [
        max((_iou(g, p) for p in pred_intervals), default=0.0) for g in gt_intervals
    ]
    return {
        "events_detected": int(detected),
        "events_total": int(len(gt_intervals)),
        "segments": len(pred_intervals),
        "tp_segments": int(tp_segments),
        "fp_segments": int(fp_segments),
        "best_iou": float(max(best_ious, default=0.0)),
        "ious_per_event": [float(x) for x in best_ious],
    }


def _frame_prediction(times: np.ndarray, pred_intervals) -> np.ndarray:
    pred = np.zeros(len(times), dtype=bool)
    for i, t in enumerate(times):
        pred[i] = any(float(s) <= t <= float(e) for s, e in pred_intervals)
    return pred


def _frame_metrics(y: np.ndarray, pred: np.ndarray) -> dict:
    mask = y >= 0
    yy = y[mask].astype(bool)
    pp = pred[mask]
    tp = int(np.sum(yy & pp))
    fp = int(np.sum(~yy & pp))
    fn = int(np.sum(yy & ~pp))
    tn = int(np.sum(~yy & ~pp))
    n = tp + fp + fn + tn
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    accuracy = (tp + tn) / n if n else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    trivial = max(tp + fn, tn + fp) / n if n else 0.0
    return {
        "n_eval": int(n),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": float(precision),
        "recall": float(recall),
        "accuracy": float(accuracy),
        "f1": float(f1),
        "trivial_majority_accuracy": float(trivial),
    }


def _auc(y: np.ndarray, scores: np.ndarray) -> float | None:
    from sklearn.metrics import roc_auc_score

    mask = y >= 0
    yy = y[mask]
    if len(np.unique(yy)) < 2:
        return None
    return float(roc_auc_score(yy, scores[mask]))


def _select_threshold(train_data: dict, grid: np.ndarray):
    """Elige thr maximizando recall de eventos en train (nunca en test).

    Desempate: precision de eventos, F1 de frames (solo frames evaluables),
    y finalmente el thr mas alto (mas conservador).
    """
    best = None
    for thr in grid:
        thr = float(thr)
        n_gt = detected = n_seg = tp_seg = 0
        tp = fp = fn = 0
        for item in train_data.values():
            preds, _ = localize(
                item["times"].tolist(),
                item["scores"].tolist(),
                enter=thr,
                exit_=thr * 0.6,
                smooth_window=1,
                merge_gap=3.0,
                min_duration=2.0,
            )
            ev = _event_stats(item["intervals"], preds)
            n_gt += ev["events_total"]
            detected += ev["events_detected"]
            n_seg += ev["segments"]
            tp_seg += ev["tp_segments"]
            pred_frames = _frame_prediction(item["times"], preds)
            fm = _frame_metrics(item["y"], pred_frames)
            tp += fm["tp"]
            fp += fm["fp"]
            fn += fm["fn"]
        event_recall = detected / n_gt if n_gt else 0.0
        event_precision = tp_seg / n_seg if n_seg else 0.0
        f_prec = tp / (tp + fp) if (tp + fp) else 0.0
        f_rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * f_prec * f_rec / (f_prec + f_rec) if (f_prec + f_rec) else 0.0
        key = (event_recall, event_precision, f1, thr)
        row = {
            "threshold": thr,
            "train_event_recall": float(event_recall),
            "train_event_precision": float(event_precision),
            "train_frame_f1": float(f1),
            "train_segments": int(n_seg),
        }
        if best is None or key > best[0]:
            best = (key, row)
    assert best is not None
    return best[1]


def _write_figure(all_data: dict, folds: dict, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    fig, axes = plt.subplots(3, 2, figsize=(16, 10))
    axes = axes.ravel()
    for ax, (video, item) in zip(axes, all_data.items()):
        meta = item["meta"]
        ev = item["events"]
        ax.plot(item["times"], item["scores"], color="#1f77b4", lw=1.0, label="score")
        for s, e in meta["ambiguous"]:
            ax.axvspan(s, e, color="#7f7f7f", alpha=0.15, lw=0)
        for s, e in meta["intervals"]:
            ax.axvspan(s, e, color="#2ca02c", alpha=0.20, lw=0)
        for s, e in item["pred_intervals"]:
            ax.axvspan(s, e, color="#d62728", alpha=0.22, lw=0)
        thr = folds[video]["threshold"]
        ax.axhline(thr, color="black", ls="--", lw=0.9)
        label = "avalancha" if meta["label"] else "negativo"
        det = (
            f"{ev['events_detected']}/{ev['events_total']}"
            if ev["events_total"]
            else "sin GT"
        )
        ax.set_title(
            f"{video} ({label}) | thr={thr:.2f} | eventos={det} | "
            f"IoU={ev['best_iou']:.2f} | segs={ev['segments']} (FP={ev['fp_segments']})",
            fontsize=9,
        )
        ax.set_xlim(0, item["duration"])
        ax.set_ylim(0, 1.0)
        ax.set_xlabel("tiempo (s)", fontsize=8)
        ax.set_ylabel("score", fontsize=8)
        ax.tick_params(labelsize=7)
        ax.grid(alpha=0.2)
    handles = [
        Patch(color="#1f77b4", label="score"),
        Patch(color="#2ca02c", alpha=0.3, label="verdad"),
        Patch(color="#7f7f7f", alpha=0.3, label="ambiguo (excluido)"),
        Patch(color="#d62728", alpha=0.35, label="prediccion"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.suptitle(
        "LOVO: regresion logistica sobre ResNet50 congelado (umbral elegido en train por fold)",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.97))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    log(f"Figura guardada: {path}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Experimento LOVO con features congeladas")
    ap.add_argument("--force-features", action="store_true", help="recalcular embeddings")
    ap.add_argument("--video-dir", default="data/exp1")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FEAT_DIR.mkdir(parents=True, exist_ok=True)

    manifest = yaml.safe_load(
        (ROOT / "annotations" / "manifest.yaml").read_text(encoding="utf-8")
    )["videos"]
    videos = sorted(manifest)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    log(f"LOVO | {len(videos)} videos | backbone={BACKBONE} | device={device}")

    model = _build_backbone(device)
    data = {}
    for video in videos:
        path = ROOT / args.video_dir / video
        if not path.exists():
            raise FileNotFoundError(f"Video no encontrado: {path}")
        meta = manifest[video]
        log(f"[features] {video}")
        times, features = _compute_features(
            path, FEAT_DIR / f"{Path(video).stem}.npz", device, model, args.force_features
        )
        y = _labels_for(times, meta.get("intervals", []), meta.get("ambiguous", []))
        data[video] = {
            "times": times,
            "features": features,
            "y": y,
            "intervals": meta.get("intervals", []),
            "ambiguous": meta.get("ambiguous", []),
            "label": bool(meta.get("label", False)),
            "duration": float(get_metadata(path).duration_seconds),
        }
        log(
            f"  frames={len(times)} positivos={int((y == 1).sum())} "
            f"negativos={int((y == 0).sum())} ambiguos={int((y == -1).sum())}"
        )

    del model
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    grid = np.round(np.arange(0.01, 1.0, 0.01), 4)
    folds = {}
    all_data = {}
    curves_rows = []

    for test_video in videos:
        log(f"\n=== Fold test={test_video} ===")
        train_videos = [v for v in videos if v != test_video]
        X_train = np.concatenate(
            [data[v]["features"][data[v]["y"] >= 0] for v in train_videos], axis=0
        )
        y_train = np.concatenate([data[v]["y"][data[v]["y"] >= 0] for v in train_videos])
        scaler = StandardScaler().fit(X_train)
        clf = LogisticRegression(
            class_weight="balanced", max_iter=2000, random_state=0
        )
        clf.fit(scaler.transform(X_train), y_train)
        log(
            f"  train={len(train_videos)} videos, {len(y_train)} frames "
            f"(pos={int((y_train == 1).sum())}, neg={int((y_train == 0).sum())})"
        )

        train_scores = {}
        for v in train_videos:
            s = clf.predict_proba(scaler.transform(data[v]["features"]))[:, 1]
            train_scores[v] = {
                "times": data[v]["times"],
                "scores": s.astype(np.float64),
                "y": data[v]["y"],
                "intervals": data[v]["intervals"],
            }
        selection = _select_threshold(train_scores, grid)
        thr = selection["threshold"]
        log(
            f"  thr elegido en train={thr:.2f} | recall eventos train="
            f"{selection['train_event_recall']:.3f} | precision eventos="
            f"{selection['train_event_precision']:.3f} | segs train={selection['train_segments']}"
        )
        folds[test_video] = {
            "train_videos": train_videos,
            "threshold": thr,
            **selection,
            "selection_uses_test": False,
        }

        scores = clf.predict_proba(scaler.transform(data[test_video]["features"]))[:, 1]
        scores = scores.astype(np.float64)
        pred_intervals, _ = localize(
            data[test_video]["times"].tolist(),
            scores.tolist(),
            enter=thr,
            exit_=thr * 0.6,
            smooth_window=1,
            merge_gap=3.0,
            min_duration=2.0,
        )
        pred_frames = _frame_prediction(data[test_video]["times"], pred_intervals)
        fm = _frame_metrics(data[test_video]["y"], pred_frames)
        ev = _event_stats(data[test_video]["intervals"], pred_intervals)
        auc = _auc(data[test_video]["y"], scores)

        segments = []
        for s, e in pred_intervals:
            inside = (data[test_video]["times"] >= s) & (data[test_video]["times"] <= e)
            segments.append(
                {
                    "start": float(s),
                    "end": float(e),
                    "duration": float(e - s),
                    "max_score": float(scores[inside].max()) if inside.any() else 0.0,
                }
            )

        all_data[test_video] = {
            "times": data[test_video]["times"],
            "scores": scores,
            "pred_intervals": pred_intervals,
            "duration": data[test_video]["duration"],
            "meta": {
                "label": data[test_video]["label"],
                "intervals": data[test_video]["intervals"],
                "ambiguous": data[test_video]["ambiguous"],
            },
            "events": ev,
        }
        for t, s in zip(data[test_video]["times"], scores):
            curves_rows.append((test_video, float(t), float(s)))

        data[test_video]["pred_intervals"] = pred_intervals
        data[test_video]["scores"] = scores
        data[test_video]["frame_metrics"] = fm
        data[test_video]["event_stats"] = ev
        data[test_video]["auc"] = auc
        data[test_video]["segments"] = segments

        det_txt = (
            f"{ev['events_detected']}/{ev['events_total']}"
            if ev["events_total"]
            else "sin GT"
        )
        log(
            f"  TEST: eventos={det_txt} IoU={ev['best_iou']:.2f} "
            f"segs={ev['segments']} FP={ev['fp_segments']} | "
            f"frame P={fm['precision']:.2f} R={fm['recall']:.2f} "
            f"Acc={fm['accuracy']:.2f} (trivial={fm['trivial_majority_accuracy']:.2f})"
        )

    # Global (micro) frame metrics.
    y_all = np.concatenate([data[v]["y"] for v in videos])
    pred_all = np.concatenate(
        [_frame_prediction(data[v]["times"], data[v]["pred_intervals"]) for v in videos]
    )
    global_fm = _frame_metrics(y_all, pred_all)
    global_events_detected = sum(data[v]["event_stats"]["events_detected"] for v in videos)
    global_events_total = sum(data[v]["event_stats"]["events_total"] for v in videos)
    global_segments = sum(data[v]["event_stats"]["segments"] for v in videos)
    global_tp_segments = sum(data[v]["event_stats"]["tp_segments"] for v in videos)
    global_fp_segments = sum(data[v]["event_stats"]["fp_segments"] for v in videos)
    ious = [x for v in videos for x in data[v]["event_stats"]["ious_per_event"]]
    global_metrics = {
        **global_fm,
        "event_recall": global_events_detected / global_events_total
        if global_events_total
        else 0.0,
        "events_detected": int(global_events_detected),
        "events_total": int(global_events_total),
        "predicted_segments": int(global_segments),
        "tp_segments": int(global_tp_segments),
        "fp_segments": int(global_fp_segments),
        "segment_precision": global_tp_segments / global_segments if global_segments else 0.0,
        "mean_best_iou": float(np.mean(ious)) if ious else 0.0,
        "min_best_iou": float(np.min(ious)) if ious else 0.0,
        "max_best_iou": float(np.max(ious)) if ious else 0.0,
        "trivial_majority_accuracy": global_fm["trivial_majority_accuracy"],
    }

    # Referencia secundaria: umbral fijo 0.5, sin ajuste por fold.
    # No sustituye al resultado principal; sirve para ver si el fallo depende
    # solo del umbral elegido in-sample.
    ref_videos = {}
    ref_pred_frames = []
    for v in videos:
        preds_ref, _ = localize(
            data[v]["times"].tolist(),
            data[v]["scores"].tolist(),
            enter=0.5,
            exit_=0.3,
            smooth_window=1,
            merge_gap=3.0,
            min_duration=2.0,
        )
        fm_ref = _frame_metrics(data[v]["y"], _frame_prediction(data[v]["times"], preds_ref))
        ev_ref = _event_stats(data[v]["intervals"], preds_ref)
        ref_videos[v] = {"frame_metrics": fm_ref, "event_metrics": ev_ref}
        ref_pred_frames.append(_frame_prediction(data[v]["times"], preds_ref))
    ref_y = np.concatenate([data[v]["y"] for v in videos])
    ref_fm_global = _frame_metrics(ref_y, np.concatenate(ref_pred_frames))
    ref_events_detected = sum(ref_videos[v]["event_metrics"]["events_detected"] for v in videos)
    ref_events_total = sum(ref_videos[v]["event_metrics"]["events_total"] for v in videos)
    ref_segments = sum(ref_videos[v]["event_metrics"]["segments"] for v in videos)
    ref_tp_segments = sum(ref_videos[v]["event_metrics"]["tp_segments"] for v in videos)
    reference = {
        "threshold": 0.5,
        "exit": 0.3,
        "note": "Referencia sin ajuste por fold; no es el resultado principal.",
        "videos": ref_videos,
        "global": {
            **ref_fm_global,
            "events_detected": int(ref_events_detected),
            "events_total": int(ref_events_total),
            "predicted_segments": int(ref_segments),
            "fp_segments": int(ref_segments - ref_tp_segments),
            "event_recall": ref_events_detected / ref_events_total
            if ref_events_total
            else 0.0,
        },
    }

    videos_json = {}
    for v in videos:
        videos_json[v] = {
            "label": data[v]["label"],
            "duration_seconds": data[v]["duration"],
            "threshold": folds[v]["threshold"],
            "n_frames": int(len(data[v]["times"])),
            "n_positive": int((data[v]["y"] == 1).sum()),
            "n_negative": int((data[v]["y"] == 0).sum()),
            "n_ambiguous": int((data[v]["y"] == -1).sum()),
            "gt_intervals": data[v]["intervals"],
            "ambiguous": data[v]["ambiguous"],
            "predicted_segments": data[v]["segments"],
            "frame_metrics": data[v]["frame_metrics"],
            "event_metrics": data[v]["event_stats"],
            "frame_auc": data[v]["auc"],
            "any_event_detected": bool(data[v]["event_stats"]["events_detected"] > 0),
            "max_score": float(np.max(data[v]["scores"])),
            "mean_score": float(np.mean(data[v]["scores"])),
        }

    payload = {
        "experiment": "LOVO 6 videos, features ResNet50 ImageNet congelado + LogisticRegression",
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "features": {
            "backbone": BACKBONE,
            "image_size": IMAGE_SIZE,
            "fps": FPS,
            "frozen": True,
            "cache_dir": str(FEAT_DIR.relative_to(ROOT)),
        },
        "model": {
            "type": "LogisticRegression",
            "class_weight": "balanced",
            "max_iter": 2000,
            "scaler": "StandardScaler",
            "random_state": 0,
        },
        "localizer": {
            "enter": "threshold del fold",
            "exit_": "threshold * 0.6",
            "smooth_window": 1,
            "merge_gap": 3.0,
            "min_duration": 2.0,
        },
        "threshold_policy": (
            "Por fold, elegido SOLO con los 5 videos de entrenamiento maximizando "
            "recall de eventos; desempate por precision de eventos, F1 de frames y "
            "thr mas alto. No usa el video de test."
        ),
        "threshold_grid": {"min": float(grid.min()), "max": float(grid.max()), "step": 0.01},
        "folds": folds,
        "videos": videos_json,
        "global": global_metrics,
        "reference_fixed_threshold_0.5": reference,
        "notes": [
            "Solo 6 videos y un unico negativo: las metricas tienen alta varianza.",
            "El umbral se elige con scores in-sample de los videos de train; puede ser optimista.",
            "Los frames ambiguos se excluyen de entrenamiento y de metricas frame-level.",
            "video_005 (negativo) pesa muchas muestras; class_weight='balanced' mitiga el desbalance.",
            "Features extraidas en streaming para evitar materializar todos los frames en RAM.",
        ],
    }
    (OUT_DIR / "lovo.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    import csv

    with (OUT_DIR / "curves.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["video", "t", "score"])
        writer.writerows(curves_rows)

    _write_figure(all_data, folds, FIG_PATH)

    log("\n===== RESUMEN GLOBAL =====")
    log(
        f"Eventos detectados: {global_metrics['events_detected']}/"
        f"{global_metrics['events_total']} (recall eventos={global_metrics['event_recall']:.3f})"
    )
    log(
        f"Segmentos predichos: {global_metrics['predicted_segments']} | "
        f"TP={global_metrics['tp_segments']} FP={global_metrics['fp_segments']} | "
        f"precision segmentos={global_metrics['segment_precision']:.3f}"
    )
    log(
        f"Frame-level: P={global_metrics['precision']:.3f} R={global_metrics['recall']:.3f} "
        f"F1={global_metrics['f1']:.3f} Acc={global_metrics['accuracy']:.3f} "
        f"(trivial={global_metrics['trivial_majority_accuracy']:.3f})"
    )
    log(
        f"IoU mejor solape por evento: mean={global_metrics['mean_best_iou']:.3f} "
        f"min={global_metrics['min_best_iou']:.3f} max={global_metrics['max_best_iou']:.3f}"
    )
    log("\nPor video:")
    for v in videos:
        ev = data[v]["event_stats"]
        fm = data[v]["frame_metrics"]
        det = f"{ev['events_detected']}/{ev['events_total']}" if ev["events_total"] else "sin GT"
        auc_value = data[v]["auc"]
        auc_text = "n/a" if auc_value is None else f"{auc_value:.2f}"
        log(
            f"  {v}: label={'+' if data[v]['label'] else '-'} thr={folds[v]['threshold']:.2f} "
            f"eventos={det} IoU={ev['best_iou']:.2f} segs={ev['segments']} "
            f"FP={ev['fp_segments']} | frame P={fm['precision']:.2f} "
            f"R={fm['recall']:.2f} Acc={fm['accuracy']:.2f} AUC={auc_text}"
        )
    rg = reference["global"]
    log(
        f"\nReferencia secundaria thr fijo 0.50: eventos={rg['events_detected']}/"
        f"{rg['events_total']}, FP segs={rg['fp_segments']}, "
        f"frame Acc={rg['accuracy']:.3f} (trivial={rg['trivial_majority_accuracy']:.3f})"
    )
    log(f"\nSalidas: {OUT_DIR / 'lovo.json'}, {OUT_DIR / 'curves.csv'}, {FIG_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
