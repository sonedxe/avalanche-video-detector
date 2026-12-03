"""Construye el dataset multi-clase imagefolder para la cabeza de distractores.

Clases: avalanche / snow_none / fog / ice / landslide_like
Fuentes:
- avalanche:    UIBK glide+loose+slab (muestra) + frames de VIDI snowslide_avalanche
- snow_none:    UIBK none + frames de VIDI snow_covered
- fog:          data/distractors/fog (Zenodo) + frames VIDI fog
- ice:          frames VIDI ice_storm
- landslide_like: frames VIDI landslide + rockslide_rockfall + mudslide_mudflow

Salida: data/multiclass/<clase>/*.jpg  (512 px lado mayor) + classes.json
Uso: python scripts/build_multiclass_dataset.py [--per-class 800]
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.video_io import extract_frames_at_timestamps, get_metadata

ROOT = Path(__file__).resolve().parents[1]
UIBK = ROOT / "data/external/uibk_avalanches/images"
VIDI = ROOT / "data/external/vidi"
OUT = ROOT / "data/multiclass"
CLASSES = ["avalanche", "snow_none", "fog", "ice", "landslide_like"]
MAX_SIDE = 512


def save_img(img: Image.Image, dest: Path) -> None:
    img = img.convert("RGB")
    w, h = img.size
    scale = MAX_SIDE / max(w, h)
    if scale < 1:
        img = img.resize((int(w * scale), int(h * scale)), Image.BILINEAR)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, quality=88)


def copy_from_uibk(classes: list[str], quota: int, prefix: str, rng: random.Random) -> int:
    files = []
    for c in classes:
        files.extend(sorted((UIBK / c).glob("*.jpg")))
    rng.shuffle(files)
    n = 0
    for f in files[:quota]:
        dest = OUT / prefix / f"{prefix}_{n:05d}.jpg"
        if not dest.exists():
            try:
                save_img(Image.open(f), dest)
            except Exception:  # noqa: BLE001
                continue
        n += 1
    return n


def copy_from_dir(src: Path, prefix: str, cls_out: str, quota: int, rng: random.Random) -> int:
    files = [p for p in sorted(src.glob("*.jpg"))]
    rng.shuffle(files)
    n = 0
    for f in files[:quota]:
        dest = OUT / cls_out / f"{prefix}_{n:05d}.jpg"
        if not dest.exists():
            save_img(Image.open(f), dest)
        n += 1
    return n


def frames_from_videos(video_dirs: list[Path], cls_out: str, quota: int,
                       fps: float, rng: random.Random) -> int:
    clips = [p for d in video_dirs for p in sorted(d.glob("*.mp4"))]
    rng.shuffle(clips)
    n = 0
    for clip in clips:
        if n >= quota:
            break
        try:
            dur = get_metadata(clip).duration_seconds
        except Exception:  # noqa: BLE001
            continue
        ts = [i / fps for i in range(max(1, int(dur * fps)))]
        try:
            frames = extract_frames_at_timestamps(clip, ts)
        except Exception:  # noqa: BLE001
            continue
        for fr in frames:
            if n >= quota:
                break
            dest = OUT / cls_out / f"{cls_out}_{n:05d}.jpg"
            if not dest.exists():
                save_img(fr, dest)
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-class", type=int, default=800)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    q = args.per_class

    counts: dict[str, int] = {}
    counts["avalanche"] = copy_from_uibk(["glide", "loose", "slab"], int(q * 0.75),
                                         "avalanche", rng)
    counts["avalanche"] += frames_from_videos([VIDI / "snowslide_avalanche"],
                                              "avalanche", q - counts["avalanche"], 2.0, rng)
    counts["snow_none"] = copy_from_uibk(["none"], int(q * 0.75), "snow_none", rng)
    counts["snow_none"] += frames_from_videos([VIDI / "snow_covered"], "snow_none",
                                              q - counts["snow_none"], 2.0, rng)
    counts["fog"] = copy_from_dir(ROOT / "data/distractors/fog", "zenodo", "fog",
                                  int(q * 0.3), rng)
    counts["fog"] += frames_from_videos([VIDI / "fog"], "fog", q - counts["fog"], 2.0, rng)
    counts["ice"] = frames_from_videos([VIDI / "ice_storm"], "ice", q, 2.0, rng)
    counts["landslide_like"] = frames_from_videos(
        [VIDI / "landslide", VIDI / "rockslide_rockfall", VIDI / "mudslide_mudflow"],
        "landslide_like", q, 2.0, rng)

    (OUT / "classes.json").write_text(json.dumps({"classes": CLASSES, "counts": counts},
                                                 indent=2), encoding="utf-8")
    print(json.dumps(counts, indent=2))
    print(f"total={sum(counts.values())} -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
