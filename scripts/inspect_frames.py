"""Inspeccion visual exp1 (solo diagnostico): hojas de contacto con timestamp
+ score y clips de las regiones relevantes. Reutiliza outputs/exp1/score_curves.csv."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import av
from PIL import Image, ImageDraw

from avalanche_detector.video_io import extract_frames_at_timestamps

ROOT = Path(__file__).resolve().parents[1]
INSP = ROOT / "outputs/exp1/inspection"
THUMB_W = 320


def load_curves() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    with open(ROOT / "outputs/exp1/score_curves.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out.setdefault(row["video"], []).append({
                "t": float(row["t"]), "score": float(row["score"]),
                "pos": float(row["score_pos"]), "neg": float(row["score_neg"]),
            })
    return out


def annotate(frame: Image.Image, label: str, border: str | None = None) -> Image.Image:
    w = THUMB_W
    h = int(frame.height * w / frame.width)
    img = frame.resize((w, h)).convert("RGB")
    bar = Image.new("RGB", (w, 24), (0, 0, 0))
    d = ImageDraw.Draw(bar)
    d.text((6, 5), label, fill=(255, 255, 0))
    sheet = Image.new("RGB", (w, h + 24))
    sheet.paste(img, (0, 0))
    sheet.paste(bar, (0, h))
    if border:
        d2 = ImageDraw.Draw(sheet)
        d2.rectangle([0, 0, w - 1, h + 23], outline=border, width=4)
    return sheet


def contact_sheet(cards: list[Image.Image], cols: int, path: Path) -> None:
    cw, ch = cards[0].size
    rows = (len(cards) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cw, rows * ch), (30, 30, 30))
    for i, c in enumerate(cards):
        sheet.paste(c, ((i % cols) * cw, (i // cols) * ch))
    sheet.save(path)
    print(f"sheet -> {path} ({len(cards)} frames)")


def build_sheet(video: str, rows: list[dict], path: Path, cols: int) -> None:
    vpath = ROOT / "data/exp1" / video
    ts = [r["t"] for r in rows]
    frames = extract_frames_at_timestamps(vpath, ts)
    smax = max(rows, key=lambda r: r["score"])
    smin = min(rows, key=lambda r: r["score"])
    cards = []
    for r, fr in zip(rows, frames):
        border = None
        extra = ""
        if r is smax:
            border, extra = "red", " MAX"
        elif r is smin:
            border, extra = "cyan", " MIN"
        cards.append(annotate(fr, f"t={r['t']:.1f}s s={r['score']:.3f}{extra}", border))
    contact_sheet(cards, cols, path)


def cut_clip(video: str, t0: float, t1: float, path: Path) -> None:
    """Corte con recodificacion mpeg4 conservando time_base/rate originales."""
    src = ROOT / "data/exp1" / video
    path.parent.mkdir(parents=True, exist_ok=True)
    with av.open(str(src)) as inp:
        istream = inp.streams.video[0]
        with av.open(str(path), mode="w") as out:
            enc = out.add_stream("mpeg4", rate=istream.average_rate)
            enc.width, enc.height = istream.width, istream.height
            enc.pix_fmt = "yuv420p"
            enc.time_base = istream.time_base
            for frame in inp.decode(istream):
                t = float(frame.time) if frame.time is not None else 0.0
                if t0 - 0.2 <= t <= t1 + 0.2:
                    for packet in enc.encode(frame):
                        out.mux(packet)
            for packet in enc.encode():
                out.mux(packet)
    print(f"clip -> {path} [{t0:.0f}-{t1:.0f}s]")


def main() -> int:
    INSP.mkdir(parents=True, exist_ok=True)
    curves = load_curves()

    # 1. video_002: evento real 2-8 s (consecutivos a 1 FPS).
    r002 = curves["video_002.mp4"]
    truth = [r for r in r002 if 1.0 <= r["t"] <= 9.0]
    build_sheet("video_002.mp4", truth, INSP / "video_002_truth_2-8.png", cols=4)

    # 2. video_002: tramo tardio 20-38.5 s (consecutivos a 1 FPS).
    late = [r for r in r002 if 20.0 <= r["t"] <= 39.0]
    build_sheet("video_002.mp4", late, INSP / "video_002_late_20-38.png", cols=6)

    # 3. video_005: top-5 scores + 3 bajos (ordenados por tiempo).
    r005 = sorted(curves["video_005.mp4"], key=lambda r: -r["score"])
    top5, low3 = r005[:5], sorted(r005[-3:], key=lambda r: r["t"])
    sel = sorted(top5 + low3, key=lambda r: r["t"])
    build_sheet("video_005.mp4", sel, INSP / "video_005_top_vs_low.png", cols=4)

    # Clips con contexto temporal.
    cut_clip("video_002.mp4", 0.0, 10.0, INSP / "clips/video_002_truth_0-10.mp4")
    cut_clip("video_002.mp4", 19.0, 39.0, INSP / "clips/video_002_late_19-39.mp4")
    tmax = max(curves["video_005.mp4"], key=lambda r: r["score"])["t"]
    cut_clip("video_005.mp4", max(0.0, tmax - 10), tmax + 10,
             INSP / "clips/video_005_around_max.mp4")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
