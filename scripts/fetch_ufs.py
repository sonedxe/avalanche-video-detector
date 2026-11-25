"""Descarga stills horarios UFS Schneefernerhaus (Zugspitze) para timelapse negativo.
Patron verificado: https://schneefernerhaus.de/fileadmin/data-delivery/YYYY_MM_DD_HH_MM_cameraN.jpg
Uso cientifico (© UFS GmbH); pedir permiso para ML (ver docs/DATASET_SOURCING.md).
Uso:
  python scripts/fetch_ufs.py --date 2026-11-25 --cameras 1,2,3,4,5 --hours 6-14
"""

from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

BASE = "https://schneefernerhaus.de/fileadmin/data-delivery"


def parse_hours(spec: str) -> list[int]:
    if "-" in spec:
        a, b = spec.split("-", 1)
        return list(range(int(a), int(b) + 1))
    return [int(h) for h in spec.split(",")]


def main() -> int:
    ap = argparse.ArgumentParser(description="Descargar stills UFS (timelapse negativo)")
    ap.add_argument("--date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--cameras", default="1,2,3,4,5")
    ap.add_argument("--hours", default="6-14")
    ap.add_argument("--out", default="data/external/timelapse_neg")
    args = ap.parse_args()

    y, m, d = args.date.split("-")
    cams = [int(c) for c in args.cameras.split(",")]
    hours = parse_hours(args.hours)
    out_dir = Path(args.out) / f"ufs_{args.date}"
    out_dir.mkdir(parents=True, exist_ok=True)

    ok, fail = 0, 0
    for cam in cams:
        for h in hours:
            name = f"{y}_{m}_{d}_{h:02d}_00_camera{cam}.jpg"
            url = f"{BASE}/{name}"
            dest = out_dir / f"cam{cam}_{h:02d}.jpg"
            if dest.exists():
                ok += 1
                continue
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "avalanche-thesis/1.0"})
                with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
                    f.write(r.read())
                ok += 1
                print(f"OK {name}", flush=True)
            except Exception as e:  # noqa: BLE001 - seguimos con el siguiente still
                fail += 1
                print(f"SKIP {name}: {e}", flush=True)
    print(f"listo: {ok} ok, {fail} fallidos -> {out_dir}")
    (out_dir / "SOURCES.md").write_text(
        f"# UFS Schneefernerhaus {args.date}\n\n- Origen: https://schneefernerhaus.de/daten/live-webcams/\n"
        f"- © UFS GmbH / DWD / UBA. Uso cientifico; pedir permiso para ML.\n"
        f"- Stills horarios 1280x960, camaras {cams}, horas {hours}.\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
