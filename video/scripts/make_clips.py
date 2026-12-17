"""Extrae la evidencia real del documental a partir de los datos locales del repo.

- Clips y fotogramas de la webcam INAIGEM (data/exp1/*.mp4)
- Dos muestras de fotos UIBK (data/detector/train/{pos,neg})
Los vídeos originales y el dataset están fuera de Git (ver .gitignore de la raíz).
"""
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
PUB = ROOT / "public" / "evidence"
PUB.mkdir(parents=True, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# (nombre, inicio_s, duración_s) — mismos cortes usados por las escenas
CLIPS = [
    ("video_004", 2.5, 12),
    ("video_002", 1.0, 9),
    ("video_005", 95, 9),
    ("video_001", 29.5, 15),
]
# (nombre, segundo, archivo de salida)
FRAMES = [
    ("video_001", 37, "frame_v001_t37.jpg"),
    ("video_002", 5, "frame_v002_t5.jpg"),
    ("video_003", 6, "frame_v003_t6.jpg"),
    ("video_004", 8, "frame_v004_t8.jpg"),
    ("video_005", 100, "frame_v005_t100.jpg"),
    ("video_006", 16, "frame_v006_t16.jpg"),
]


def run(args):
    return subprocess.run(args, capture_output=True, text=True, errors="ignore")


def main():
    exp = REPO / "data" / "exp1"
    for name, ss, dur in CLIPS:
        src = exp / f"{name}.mp4"
        if not src.exists():
            print("falta", src)
            continue
        out = PUB / f"clip_{name}.mp4"
        r = run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", str(ss), "-t", str(dur),
                 "-i", str(src), "-an", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                 "-pix_fmt", "yuv420p", str(out)])
        print("clip", out.name, "ok" if r.returncode == 0 else r.stderr[-300:])

    for name, t, fname in FRAMES:
        src = exp / f"{name}.mp4"
        if not src.exists():
            print("falta", src)
            continue
        out = PUB / fname
        r = run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", str(t), "-i", str(src),
                 "-frames:v", "1", "-q:v", "2", str(out)])
        print("frame", out.name, "ok" if r.returncode == 0 else r.stderr[-300:])

    # Muestras UIBK para el diagrama de transfer learning
    base = REPO / "data" / "detector" / "train"
    for cls, fname in (("pos", "uibk_sample_pos.jpg"), ("neg", "uibk_sample_neg.jpg")):
        folder = base / cls
        if not folder.exists():
            continue
        imgs = sorted(p for p in folder.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
        if not imgs:
            continue
        im = Image.open(imgs[0]).convert("RGB")
        im = ImageOps.fit(im, (640, 360), method=Image.Resampling.LANCZOS)
        im.save(PUB / fname, quality=90)
        print("sample", fname, "ok")


if __name__ == "__main__":
    main()
