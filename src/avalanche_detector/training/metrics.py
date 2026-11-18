"""Metricas a nivel frame para Baseline A (puras, sin sklearn)."""

from __future__ import annotations


def frame_metrics(y_true: list[int], y_score: list[float], threshold: float = 0.5) -> dict:
    assert len(y_true) == len(y_score)
    tp = sum(1 for t, s in zip(y_true, y_score) if t == 1 and s >= threshold)
    tn = sum(1 for t, s in zip(y_true, y_score) if t == 0 and s < threshold)
    fp = sum(1 for t, s in zip(y_true, y_score) if t == 0 and s >= threshold)
    fn = sum(1 for t, s in zip(y_true, y_score) if t == 1 and s < threshold)
    n = len(y_true)
    acc = (tp + tn) / n if n else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {
        "n": n, "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "accuracy": round(acc, 4), "precision": round(prec, 4),
        "recall": round(rec, 4), "f1": round(f1, 4), "threshold": threshold,
    }
