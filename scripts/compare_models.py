"""Experimento 2: SigLIP (frames) vs X-CLIP (clips) en 4 casos.
No modifica el detector; solo diagnostico comparativo."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector import sampling
from avalanche_detector.models.siglip import SiglipScorer
from avalanche_detector.models.xclip import XclipScorer
from avalanche_detector.pipeline import build_scorer_from_config
from avalanche_detector.video_io import extract_frames_at_timestamps

ROOT = Path(__file__).resolve().parents[1]

CASES = [
    # (caso, video, ventanas de 4 s)
    ("A_002_truth", "video_002.mp4", [(1.5, 5.5), (2.5, 6.5), (4.0, 8.0)]),
    ("B_002_late_amb", "video_002.mp4", [(20.0, 24.0), (27.0, 31.0), (33.0, 37.0)]),
    ("C_006_cloud", "video_006.mp4", [(6.0, 10.0), (12.0, 16.0), (19.0, 23.0)]),
    ("D_005_clouds", "video_005.mp4", [(296.0, 300.0), (304.0, 308.0), (312.0, 316.0)]),
]

CLIP_FPS = 8.0


def main() -> int:
    out_dir = ROOT / "outputs/exp2"
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load((ROOT / "configs/default.yaml").read_text(encoding="utf-8"))
    xcfg = yaml.safe_load((ROOT / "configs/xclip_labels.yaml").read_text(encoding="utf-8"))
    siglip = build_scorer_from_config(cfg)
    xclip = XclipScorer(
        device=cfg.get("device", "auto"),
        positive_labels=xcfg["positive_labels"],
        negative_labels=xcfg["negative_labels"],
    )

    rows = []
    for case, video, windows in CASES:
        vpath = ROOT / "data/exp1" / video
        for ws, we in windows:
            ts = sampling.window_timestamps(ws, we, CLIP_FPS)
            frames = extract_frames_at_timestamps(vpath, ts)
            s_frames = siglip.score_images(frames)
            s_mean = sum(r["score"] for r in s_frames) / len(s_frames)
            (x_res,) = xclip.score_clips([frames])
            rows.append({
                "case": case, "window": f"{ws:.1f}-{we:.1f}",
                "siglip_mean": round(s_mean, 4),
                "xclip": round(x_res["score"], 4),
                "xclip_pos": round(x_res["score_pos"], 4),
                "xclip_neg": round(x_res["score_neg"], 4),
            })
            print(rows[-1], flush=True)

    with open(out_dir / "comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print("\n--- medias por caso ---")
    for case in sorted({r["case"] for r in rows}):
        sub = [r for r in rows if r["case"] == case]
        ms = sum(r["siglip_mean"] for r in sub) / len(sub)
        mx = sum(r["xclip"] for r in sub) / len(sub)
        print(f"{case}: siglip={ms:.3f} xclip={mx:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
