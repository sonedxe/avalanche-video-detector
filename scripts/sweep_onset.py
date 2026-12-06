"""Barrido de onset + puerta absoluta, en un solo paso."""

import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from onset_detection import evaluate, load, onset_score

gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
c = load(ROOT / "outputs/exp-multiclass/score_curves.csv")

rows = []
for window in (21, 31, 41, 61):
    for enter in (0.03, 0.05, 0.07, 0.09):
        for floor in (0.0, 0.5, 0.6, 0.7):
            res = {}
            for v in c:
                ts = np.array([t for t, _ in c[v]])
                ss = np.array([s for _, s in c[v]])
                res[v] = evaluate(ts, onset_score(ss, window), gt[v], enter,
                                  raw=ss, floor=floor)
            hits = sum(r["hits"] for r in res.values())
            fp = sum(r["fp"] for r in res.values())
            rows.append((hits, fp, window, enter, floor,
                         " ".join(f"{v.replace('video_','v').replace('.mp4','')}:{res[v]['hits']}"
                                  for v in sorted(res))))
rows.sort(key=lambda r: (-r[0], r[1]))
for r in rows[:18]:
    print(f"eventos {r[0]}/5  FP {r[1]:>2}  window={r[2]} enter={r[3]} floor={r[4]} | {r[5]}")
