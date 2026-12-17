"""Empaqueta y verifica el render final: copia a outputs/documental, miniatura,
hoja de contacto y reporte de QA (duración, resolución, loudness)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
OUT = REPO / "outputs" / "documental"
OUT.mkdir(parents=True, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SRC = ROOT / "out" / "documental_avalanchas.mp4"
DST = OUT / "documental_avalanchas_1080p.mp4"


def run(args):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="ignore")


def main():
    if not SRC.exists():
        raise SystemExit(f"No existe {SRC}")
    # Normaliza a H.264 yuv420p (rango TV, bt709) + faststart para máxima compatibilidad
    print("transcodificando a yuv420p estándar + faststart ...")
    tr = run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(SRC),
        "-vf", "scale=in_range=full:out_range=limited:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high", "-level", "4.1",
        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart", "-c:a", "copy", str(DST),
    ])
    if tr.returncode != 0:
        print(tr.stderr)
        raise SystemExit("falló la transcodificación")
    print("listo:", DST, f"({DST.stat().st_size/1e6:.1f} MB)")

    # Metadatos
    info = run([FFMPEG, "-hide_banner", "-i", str(DST)])
    duration = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info.stderr)
    dur_s = int(duration.group(1)) * 3600 + int(duration.group(2)) * 60 + float(duration.group(3))
    streams = [l.strip() for l in info.stderr.splitlines() if "Stream #" in l]
    print("duración:", dur_s, "s")
    for s in streams:
        print(" ", s)

    # Loudness
    ln = run([FFMPEG, "-hide_banner", "-i", str(DST), "-af", "loudnorm=I=-15:TP=-1.3:LRA=9:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", ln.stderr, re.S)
    lj = json.loads(m.group(0)) if m else {}
    print("loudness:", {k: lj.get(k) for k in ("input_i", "input_tp", "input_lra")})

    # Miniatura (fotograma del título sin subtítulo, t=17.2s)
    thumb = OUT / "miniatura.jpg"
    run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", "17.2", "-i", str(DST), "-frames:v", "1", "-q:v", "2", str(thumb)])

    # Hoja de contacto: 12 fotogramas a lo largo del video (3x4)
    times = [4, 14.5, 25, 32, 43, 55, 70, 84, 100, 116, 130, 147, 156, 165, 175]
    frames = []
    tmpdir = ROOT / "scratch" / "qa"
    tmpdir.mkdir(parents=True, exist_ok=True)
    for i, t in enumerate(times):
        fp = tmpdir / f"f{i:02d}.jpg"
        run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", str(t), "-i", str(DST), "-frames:v", "1", "-vf", "scale=640:-1", "-q:v", "3", str(fp)])
        if fp.exists():
            frames.append((t, Image.open(fp).convert("RGB")))
    if frames:
        cols = 3
        rows = (len(frames) + cols - 1) // cols
        w, h = frames[0][1].size
        sheet = Image.new("RGB", (cols * w, rows * h), (5, 10, 18))
        for i, (t, im) in enumerate(frames):
            im = im.resize((w, h))
            sheet.paste(im, ((i % cols) * w, (i // cols) * h))
        sheet_path = OUT / "contacto.jpg"
        sheet.save(sheet_path, quality=88)
        print("hoja de contacto:", sheet_path, sheet.size)

    report = {
        "duracion_s": dur_s,
        "streams": streams,
        "loudness": {k: lj.get(k) for k in ("input_i", "input_tp", "input_lra")},
        "archivo": str(DST),
        "tamano_mb": round(DST.stat().st_size / 1e6, 2),
    }
    (OUT / "qa_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("QA ok")


if __name__ == "__main__":
    main()
