"""Diagnostico exp1: vuelca scores gruesos (1 FPS) por video y estadisticas
dentro/fuera de la ventana real. No modifica configuracion del detector."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector import sampling
from avalanche_detector.pipeline import build_scorer_from_config
from avalanche_detector.video_io import extract_frames_at_timestamps, get_metadata


def in_truth(t: float, intervals: list) -> bool:
    return any(s - 1e-9 <= t <= e + 1e-9 for s, e in intervals)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    cfg = yaml.safe_load((root / "configs/default.yaml").read_text(encoding="utf-8"))
    gt = yaml.safe_load((root / "annotations/exp1.yaml").read_text(encoding="utf-8"))["videos"]
    scorer = build_scorer_from_config(cfg)
    out_dir = root / "outputs/exp1"
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = []
    with open(out_dir / "score_curves.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "t", "score", "score_pos", "score_neg", "in_truth"])
        for name in sorted(gt):
            vpath = root / "data/exp1" / name
            meta = get_metadata(vpath)
            ts = sampling.uniform_timestamps(meta.duration_seconds, float(cfg["coarse_fps"]))
            frames = extract_frames_at_timestamps(vpath, ts)
            res = scorer.score_images(frames)
            intervals = gt[name].get("intervals", [])
            in_s = [r["score"] for t, r in zip(ts, res) if in_truth(t, intervals)]
            out_s = [r["score"] for t, r in zip(ts, res) if not in_truth(t, intervals)]
            for t, r in zip(ts, res):
                w.writerow([name, f"{t:.2f}", f"{r['score']:.4f}",
                            f"{r['score_pos']:.4f}", f"{r['score_neg']:.4f}",
                            int(in_truth(t, intervals))])
            summary.append({
                "video": name,
                "n": len(ts),
                "max_in": round(max(in_s, default=0.0), 3),
                "mean_in": round(sum(in_s) / len(in_s), 3) if in_s else None,
                "max_out": round(max(out_s, default=0.0), 3),
                "mean_out": round(sum(out_s) / len(out_s), 3) if out_s else None,
            })
    for s in summary:
        print(s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
