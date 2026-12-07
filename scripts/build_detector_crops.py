"""Construye recortes para entrenar un DETECTOR local de avalancha (UIBK boxes).

Positivos: recorte alrededor de cada caja dibujada por expertos (con jitter).
Negativos: recortes aleatorios de imágenes `none` y de zonas sin caja.

División por IMAGEN de origen (nunca por recorte) usando train.txt/test.txt.

Salida: data/detector/{train,val,test}/{pos,neg}/*.jpg + stats.json
Uso: python scripts/build_detector_crops.py --size 160
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from avalanche_detector.training.boxes import iter_annotations  # noqa: E402
from avalanche_detector.training.uibk import load_items  # noqa: E402

UIBK = ROOT / "data/external/uibk_avalanches"
OUT = ROOT / "data/detector"


def crop_with_jitter(img: Image.Image, box, rng: random.Random, jitter: float = 0.25):
    w, h = img.size
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    pad = 0.15
    x0 -= bw * pad
    y0 -= bh * pad
    x1 += bw * pad
    y1 += bh * pad
    j = jitter * min(bw, bh)
    x0 += rng.uniform(-j, j)
    x1 += rng.uniform(-j, j)
    y0 += rng.uniform(-j, j)
    y1 += rng.uniform(-j, j)
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(w, int(x1)), min(h, int(y1))
    if x1 - x0 < 16 or y1 - y0 < 16:
        return None
    return img.crop((x0, y0, x1, y1))


def random_crop(img: Image.Image, rng: random.Random, side_frac=(0.15, 0.45), avoid=()):
    w, h = img.size
    for _ in range(20):
        s = rng.uniform(*side_frac)
        cw, ch = int(w * s), int(h * s)
        if cw < 16 or ch < 16:
            continue
        x0 = rng.randint(0, max(0, w - cw))
        y0 = rng.randint(0, max(0, h - ch))
        cand = (x0, y0, x0 + cw, y0 + ch)
        if any(not (cand[2] <= a or cand[0] >= c or cand[3] <= b or cand[1] >= d)
               for a, b, c, d in avoid):
            continue
        return img.crop(cand)
    return None


def save(img: Image.Image, dest: Path, size: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").resize((size, size), Image.BILINEAR).save(dest, quality=90)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=160)
    ap.add_argument("--neg-per-pos", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    rng = random.Random(args.seed)

    splits = {"train": load_items(UIBK, "train"), "test": load_items(UIBK, "test")}
    # validación: 15% del train, separado por imagen
    tr = list(splits["train"])
    rng.shuffle(tr)
    cut = int(len(tr) * 0.15)
    splits = {"train": tr[cut:], "val": tr[:cut], "test": splits["test"]}

    # mapa imagen -> cajas (por nombre de archivo)
    boxes: dict[str, list] = {}
    for _cls, ann in iter_annotations(UIBK / "annotations"):
        boxes[ann["image"]] = [r["bbox_xyxy"] for r in ann["regions"]]

    stats = {"pos": 0, "neg": 0, "per_split": {}}
    for split, items in splits.items():
        npos = nneg = 0
        for path, label in items:
            if not path.exists():
                continue
            name = path.stem
            try:
                img = Image.open(path).convert("RGB")
            except Exception:  # noqa: BLE001
                continue
            regions = boxes.get(name, [])
            for k, box in enumerate(regions):
                c = crop_with_jitter(img, box, rng)
                if c is None:
                    continue
                dest = OUT / split / "pos" / f"{name}_{k}.jpg"
                if not dest.exists():
                    save(c, dest, args.size)
                npos += 1
            want_neg = max(1, int(len(regions) * args.neg_per_pos)) if regions else 2
            for k in range(want_neg):
                c = random_crop(img, rng, avoid=regions)
                if c is None:
                    continue
                dest = OUT / split / "neg" / f"{name}_{k}.jpg"
                if not dest.exists():
                    save(c, dest, args.size)
                nneg += 1
        stats["per_split"][split] = {"pos": npos, "neg": nneg}
        print(f"{split}: pos={npos} neg={nneg}")
        stats["pos"] += npos
        stats["neg"] += nneg

    (OUT / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
