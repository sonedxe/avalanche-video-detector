"""Curvas de score del Baseline A supervisado a 1 FPS (para figura comparativa).
Salida: outputs/exp-supervised/score_curves_supervised.csv
Uso: python scripts/dump_supervised_scores.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector import sampling
from avalanche_detector.models.supervised import SupervisedFrameScorer
from avalanche_detector.video_io import extract_frames_at_timestamps, get_metadata

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default="outputs/train/baseline-a/best.pt")
    ap.add_argument("--out", default="outputs/exp-supervised/score_curves_supervised.csv")
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--multiclass", action="store_true")
    args = ap.parse_args()

    cfg = yaml.safe_load((ROOT / args.config).read_text(encoding="utf-8"))
    if args.multiclass:
        from avalanche_detector.models.multiclass import MultiClassFrameScorer

        scorer = MultiClassFrameScorer(ROOT / args.checkpoint,
                                       device=cfg.get("device", "auto"))
    else:
        scorer = SupervisedFrameScorer(ROOT / args.checkpoint,
                                       device=cfg.get("device", "auto"))
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "t", "score"])
        for video in sorted(p.name for p in (ROOT / "data/exp1").glob("*.mp4")):
            meta = get_metadata(ROOT / "data/exp1" / video)
            ts = sampling.uniform_timestamps(meta.duration_seconds, float(cfg["coarse_fps"]))
            frames = extract_frames_at_timestamps(ROOT / "data/exp1" / video, ts)
            res = scorer.score_images(frames)
            for t, r in zip(ts, res):
                w.writerow([video, f"{t:.2f}", f"{r['score']:.4f}"])
            print(f"OK {video}: {len(res)} puntos, max={max(r['score'] for r in res):.3f}")
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
