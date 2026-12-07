"""Compara agregaciones de las 5 ventanas (máx, media, top-2, consenso)."""

import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/exp-v9"
gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]


def auc(y, s):
    y = np.asarray(y)
    if y.sum() == 0 or (1 - y).sum() == 0:
        return None
    order = np.argsort(s)
    ranks = np.empty(len(s), dtype=float)
    ranks[order] = np.arange(1, len(s) + 1)
    n1, n0 = y.sum(), len(y) - y.sum()
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def timelines(video: str):
    arr = np.load(OUT / f"{Path(video).stem}_crops.npy")  # (5, n)
    n = arr.shape[1]
    ts = np.array([i + 0.5 for i in range(n)])
    return ts, arr


AGGS = {
    "full": lambda a: a[0],  # placeholder, se reemplaza
    "crop1(izq)": lambda a: a[0],
    "crop2(centro-izq)": lambda a: a[1],
    "crop3(centro-der)": lambda a: a[2],
    "crop4(bajo-izq)": lambda a: a[3],
    "crop5(bajo-der)": lambda a: a[4],
    "max5": lambda a: a.max(axis=0),
    "media5": lambda a: a.mean(axis=0),
    "top2": lambda a: np.sort(a, axis=0)[-2:].mean(axis=0),
    "top3": lambda a: np.sort(a, axis=0)[-3:].mean(axis=0),
}

rows = {}
for name, fn in AGGS.items():
    per = {}
    for video, g in gt.items():
        ts, arr = timelines(video)
        s = fn(arr)
        ivs = [tuple(x) for x in g.get("intervals", [])]
        amb = [tuple(x) for x in g.get("ambiguous", [])]
        y, ss = [], []
        for t, v in zip(ts, s):
            if any(a <= t <= b for a, b in amb):
                continue
            ss.append(float(v))
            y.append(1 if any(a <= t <= b for a, b in ivs) else 0)
        per[video] = auc(y, ss)
    vals = [v for v in per.values() if v is not None]
    rows[name] = (float(np.mean(vals)), per)

for name, (mean_auc, per) in sorted(rows.items(), key=lambda x: -x[1][0]):
    detail = " ".join(f"{k.replace('video_','v').replace('.mp4','')}:"
                      f"{'n/a' if v is None else f'{v:.2f}'}" for k, v in per.items())
    print(f"{name:20s} AUC media {mean_auc:.3f} | {detail}")
