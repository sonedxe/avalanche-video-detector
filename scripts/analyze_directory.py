"""CLI: procesa un directorio de videos locales -> JSON por video + results.csv."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from avalanche_detector.pipeline import analyze_video
from analyze_video import MockScorer

VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


def main() -> int:
    ap = argparse.ArgumentParser(description="Procesamiento masivo local (SigLIP MVP)")
    ap.add_argument("--input-dir", required=True)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--recursive", action="store_true")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--checkpoint", default=None,
                    help="Checkpoint Baseline A (.pt): scorer supervisado en vez de SigLIP")
    ap.add_argument("--multiclass", action="store_true",
                    help="El checkpoint es multi-clase (P(avalancha) por softmax)")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    if args.checkpoint and args.multiclass:
        from avalanche_detector.models.multiclass import MultiClassFrameScorer

        shared_scorer = MultiClassFrameScorer(args.checkpoint, device=cfg.get("device", "auto"))
    elif args.checkpoint:
        from avalanche_detector.models.supervised import SupervisedFrameScorer

        shared_scorer = SupervisedFrameScorer(args.checkpoint, device=cfg.get("device", "auto"))
    else:
        shared_scorer = None
    in_dir = Path(args.input_dir)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    pattern = "**/*" if args.recursive else "*"
    videos = sorted(p for p in in_dir.glob(pattern)
                    if p.is_file() and p.suffix.lower() in VIDEO_EXTS)
    if not videos:
        print(f"Sin videos en {in_dir}")
        return 0

    rows = []
    for v in videos:
        scorer = MockScorer() if args.mock else shared_scorer
        try:
            res = analyze_video(v, cfg, scorer=scorer)
            (out_dir / f"{v.stem}.json").write_text(
                json.dumps(res.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
            rows.append({
                "video": res.video,
                "duration_seconds": res.duration_seconds,
                "classification": res.classification,
                "n_segments": len(res.segments),
                "max_score": round(res.max_score, 4),
                "segments": ";".join(f"{s.start_seconds:.2f}-{s.end_seconds:.2f}:{s.score:.3f}"
                                      for s in res.segments),
            })
            print(f"OK {res.video}: {res.classification} ({len(res.segments)} seg)")
        except Exception as e:  # no detener el lote por un archivo
            print(f"ERROR {v.name}: {e}")
            rows.append({"video": v.name, "duration_seconds": "", "classification": "error",
                         "n_segments": "", "max_score": "", "segments": str(e)})

    with open(out_dir / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["video", "duration_seconds", "classification",
                                          "n_segments", "max_score", "segments"])
        w.writeheader()
        w.writerows(rows)
    print(f"CSV consolidado -> {out_dir / 'results.csv'} ({len(rows)} videos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
