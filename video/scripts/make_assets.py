"""Genera texturas y mosaicos de evidencia real (datos del repo) para el documental."""
from pathlib import Path
import random
import numpy as np
from PIL import Image, ImageDraw, ImageOps, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
VID = ROOT / "video"
PUB = VID / "public"
OUT = PUB / "evidence"
random.seed(7)
np.random.seed(7)


def tile(path: Path, w: int, h: int) -> Image.Image:
    """Recorte central estilo cover a w x h."""
    try:
        im = Image.open(path).convert("RGB")
    except Exception:
        return Image.new("RGB", (w, h), (30, 40, 55))
    return ImageOps.fit(im, (w, h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))


def make_mosaic(paths, cols, rows, tw, th, out_path, gap=6, bg=(10, 16, 26)):
    W = cols * tw + (cols - 1) * gap
    H = rows * th + (rows - 1) * gap
    canvas = Image.new("RGB", (W, H), bg)
    for i in range(cols * rows):
        p = paths[i % len(paths)]
        im = tile(Path(p), tw, th)
        x = (i % cols) * (tw + gap)
        y = (i // cols) * (th + gap)
        canvas.paste(im, (x, y))
    canvas.save(out_path, quality=90)
    print("mosaic", out_path.name, canvas.size, "from", len(paths), "images")


def main():
    # 1) Mosaico UIBK: fotos reales del dataset de detector (positivas y negativas)
    base = ROOT / "data" / "detector"
    pos = sorted((base / "train" / "pos").glob("*")) if (base / "train" / "pos").exists() else []
    neg = sorted((base / "train" / "neg").glob("*")) if (base / "train" / "neg").exists() else []
    print("uibk pos", len(pos), "neg", len(neg))
    sample = []
    if pos:
        sample += random.sample(pos, min(15, len(pos)))
    if neg:
        sample += random.sample(neg, min(15, len(neg)))
    random.shuffle(sample)
    if sample:
        make_mosaic(sample[:24], 6, 4, 240, 135, OUT / "uibk_mosaic.jpg", gap=6)
        make_mosaic(sample[:10], 5, 2, 260, 146, OUT / "uibk_mosaic_wide.jpg", gap=8)

    # 2) Mosaico de negativos difíciles (niebla, nubes, ventisca)
    dist = ROOT / "data" / "distractors"
    imgs = []
    for sub in ("fog", "clouds", "blizzard"):
        d = dist / sub
        if d.exists():
            fs = [p for p in d.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
            random.shuffle(fs)
            imgs += fs[:4]
    print("distractor imgs", len(imgs))
    if imgs:
        make_mosaic(imgs[:9], 3, 3, 300, 170, OUT / "distractors_mosaic.jpg", gap=6)
        make_mosaic(imgs[:6], 3, 2, 280, 158, OUT / "distractors_mosaic_wide.jpg", gap=6)

    # 3) Grano de película (tile 512, escala de grises con alfa) para overlay sutil
    n = 512
    rng = np.random.default_rng(42)
    g = rng.normal(128, 42, (n, n)).clip(0, 255).astype(np.uint8)
    grain = Image.fromarray(g, mode="L").convert("RGBA")
    alpha = Image.fromarray(np.full((n, n), 255, dtype=np.uint8), mode="L")
    grain.putalpha(alpha)
    grain.save(PUB / "grain.png")
    print("grain png ok")

    # 4) Textura de papel/ruido suave para fondos editoriales (tile 1024)
    m = 1024
    base_arr = rng.normal(18, 5, (m, m, 3)).clip(0, 255).astype(np.uint8)
    Image.fromarray(base_arr).save(PUB / "paper_dark.png")
    print("paper ok")


if __name__ == "__main__":
    main()
