"""Descarga VIDI (Video Dataset of Incidents) filtrado a clases de tesis.
Clases: snowslide_avalanche (positivo) + landslide, rockslide_rockfall,
mudslide_mudflow, ice_storm, snow_covered, fog (confundibles/distractores).
Formato CSV: label,youtube_id,time_start,time_end,lang.
Descarga solo la seccion anotada a 360p (ahorra GBs). Link-rot esperado:
se registra en failures.csv. Uso investigacion (videos: licencia YouTube
original; citas: Sesver et al. IVMSP 2022 + Incidents MIT).
Uso: python scripts/fetch_vidi.py [--classes a,b] [--max N]
Requiere: pip install yt-dlp ; repo clonado en data/external/vidi_repo
"""

from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from pathlib import Path

CLASSES = ["snowslide_avalanche", "landslide", "rockslide_rockfall",
           "mudslide_mudflow", "ice_storm", "snow_covered", "fog"]


def _ffmpeg_dir() -> str:
    """Directorio del ffmpeg incluido por imageio-ffmpeg (evita instalarlo aparte)."""
    from pathlib import Path as _P

    try:
        import imageio_ffmpeg

        exe = _P(imageio_ffmpeg.get_ffmpeg_exe())
        link = exe.parent / "ffmpeg.exe"
        if not link.exists():
            import shutil as _sh

            _sh.copy2(exe, link)
        return str(exe.parent)
    except Exception:  # noqa: BLE001
        return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--classes", default=",".join(CLASSES))
    ap.add_argument("--max", type=int, default=0)
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    repo = root / "data/external/vidi_repo/data"
    out_root = root / "data/external/vidi"
    avail_path = out_root / "availability.csv"
    public: set[tuple[str, str]] = set()
    if avail_path.exists():
        for r in csv.DictReader(avail_path.read_text(encoding="utf-8").splitlines()):
            if r["public"] == "1":
                public.add((r["class"], r["youtube_id"]))
        print(f"availability: {len(public)} videos publicos", flush=True)
    wanted = args.classes.split(",")
    failures: list[dict] = []
    done = 0
    for cls in wanted:
        csv_path = repo / f"{cls}.csv"
        if not csv_path.exists():
            print(f"SKIP {cls} (sin CSV)")
            continue
        out_dir = out_root / cls
        out_dir.mkdir(parents=True, exist_ok=True)
        rows = list(csv.DictReader(csv_path.read_text(encoding="utf-8").splitlines()))
        print(f"== {cls}: {len(rows)} clips", flush=True)
        for i, r in enumerate(rows):
            yid = r["youtube_id"].strip()
            if public and (cls, yid) not in public:
                continue
            if args.max and done + len(failures) >= args.max * len(wanted):
                break
            t0, t1 = r["time_start"].strip(), r["time_end"].strip()
            dest = out_dir / f"{yid}_{t0}-{t1}.mp4"
            if dest.exists() and dest.stat().st_size > 0:
                done += 1
                continue
            cmd = [sys.executable, "-m", "yt_dlp", "--no-warnings", "--no-progress",
                   "--js-runtimes", "node",
                   "--ffmpeg-location", _ffmpeg_dir(),
                   "--merge-output-format", "mp4",
                   "--retries", "3", "--fragment-retries", "3",
                   "-f", "bv*[height<=1080]+ba/bv*[height<=1080]+ba/b",
                   "--download-sections", f"*{t0}-{t1}", "--force-keyframes-at-cuts",
                   "-o", str(dest), f"https://www.youtube.com/watch?v={yid}"]
            p = subprocess.run(cmd, capture_output=True, text=True)
            if dest.exists() and dest.stat().st_size > 0:
                done += 1
                print(f"  OK {dest.name}", flush=True)
            else:
                failures.append({"class": cls, "youtube_id": yid,
                                 "err": (p.stderr or "")[-200:]})
                print(f"  FAIL {yid} (link-rot?)", flush=True)
    with open(out_root / "failures.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["class", "youtube_id", "err"])
        w.writeheader()
        w.writerows(failures)
    (out_root / "SOURCES.md").write_text(
        "# VIDI subset (tesis avalanchas)\n\n- Repo: https://github.com/vididataset/VIDI "
        "(Sesver et al. IVMSP 2022; taxonomia Incidents MIT).\n"
        "- Clases: snowslide_avalanche + confundibles (landslide, rockfall, mudslide, "
        "ice_storm, snow_covered, fog). Solo secciones anotadas, 360p.\n"
        "- Licencia codigo/dataset CC BY-NC-ND 4.0 (paper); videos: licencia YouTube "
        "original, uso investigacion. Fallos en failures.csv (link-rot).\n", encoding="utf-8")
    print(f"VIDI listo: {done} clips, {len(failures)} fallos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
