"""Sonda disponibilidad de IDs VIDI via oEmbed (200=publico, otro=no).
Genera data/external/vidi/availability.csv. Cortés: 0.3 s entre requests.
Uso: python scripts/probe_vidi.py
"""

from __future__ import annotations

import csv
import sys
import time
import urllib.request
from pathlib import Path

CLASSES = ["snowslide_avalanche", "landslide", "rockslide_rockfall",
           "mudslide_mudflow", "ice_storm", "snow_covered", "fog"]


def probe(yid: str) -> bool:
    url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={yid}&format=json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "avalanche-thesis/1.0"})
        with urllib.request.urlopen(req, timeout=20):
            return True
    except Exception:  # noqa: BLE001
        return False


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    repo = root / "data/external/vidi_repo/data"
    out = root / "data/external/vidi/availability.csv"
    rows = []
    for cls in CLASSES:
        p = repo / f"{cls}.csv"
        if not p.exists():
            continue
        ids = sorted({r["youtube_id"].strip() for r in
                      csv.DictReader(p.read_text(encoding="utf-8").splitlines())})
        ok = 0
        for yid in ids:
            good = probe(yid)
            ok += good
            rows.append({"class": cls, "youtube_id": yid, "public": int(good)})
            time.sleep(0.3)
        print(f"{cls}: {ok}/{len(ids)} publicos", flush=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["class", "youtube_id", "public"])
        w.writeheader()
        w.writerows(rows)
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
