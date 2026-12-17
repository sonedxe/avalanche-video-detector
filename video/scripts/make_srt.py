"""Exporta los subtítulos sincronizados a SRT y un resumen legible del guion."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TL = json.loads((ROOT / "data" / "timeline.json").read_text(encoding="utf-8"))


def ts(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    out_srt = ROOT.parent / "outputs" / "documental" / "documental_avalanchas.srt"
    out_srt.parent.mkdir(parents=True, exist_ok=True)
    blocks = []
    for i, c in enumerate(TL["captions"], start=1):
        blocks.append(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n{c['text']}\n")
    out_srt.write_text("\n".join(blocks), encoding="utf-8")
    print("SRT:", out_srt, "líneas:", len(blocks))

    # Guion legible por escenas
    lines = ["# Guion del videodocumental «Cuando la montaña se mueve»", "",
             f"Duración total: {TL['totalSec']:.1f} s ({TL['totalFrames']} frames a {TL['fps']} fps)", "",
             "| # | Escena | Inicio | Duración | Texto narrado |", "|---|---|---|---|---|"]
    for i, s in enumerate(TL["scenes"], start=1):
        text = s["text"].replace("|", "\\|") if s["text"] else "(sin narración · música y créditos)"
        lines.append(f"| {i} | {s['title']} | {int(s['startSec']//60)}:{s['startSec']%60:04.1f} | {s['durationSec']:.1f} s | {text} |")
    lines.append("")
    (ROOT.parent / "outputs" / "documental" / "guion.md").write_text("\n".join(lines), encoding="utf-8")
    print("Guion MD ok")


if __name__ == "__main__":
    main()
