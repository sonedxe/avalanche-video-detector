"""Filtra Zenodo visibilidad -> distractors/fog y distractors/blizzard.
Reglas documentadas (heuristica de seleccion, no etiquetas del dataset):
- fog: visibilidad media < 1000 m (niebla densa; <3000 m niebla ligera -> fog).
- blizzard/snow: meses Dic-Mar + Temp<=1C + (visibilidad<3000 m o viento>20 km/h).
Genera SOURCES.md con conteos y regla usada.
Uso: python scripts/filter_visibility.py [--limit N]
"""

from __future__ import annotations

import argparse
import csv
import sys
import zipfile
from pathlib import Path

FOG_THR = 1000.0
HAZE_THR = 3000.0


def load_rows(csv_zip: Path) -> list[dict]:
    z = zipfile.ZipFile(csv_zip)
    txt = z.open("csv/tabular_data_and_visibility_annotation.csv").read().decode("utf-8-sig")
    return list(csv.DictReader(txt.splitlines()))


def _col(rows: list[dict], *hints: str) -> str:
    keys = list(rows[0].keys())
    for h in hints:
        for k in keys:
            if h.lower() in k.lower():
                return k
    raise KeyError(hints)


def classify(r: dict, c_temp: str, c_wind: str, c_vis: str, c_time: str,
             c_rain: str) -> str | None:
    try:
        vis = float(r[c_vis])
        temp = float(r[c_temp])
        wind = float(r[c_wind])
        rain = float(r[c_rain])
        month = int(r[c_time].split("-")[1])
    except (ValueError, KeyError):
        return None
    if vis < FOG_THR:
        return "fog"
    # Ventisca: invierno + frio + VISIBILIDAD REDUCIDA obligatoria + viento o precip.
    # (Sin el requisito de vis, se cuelan tejados nevados a cielo despejado.)
    if (month in (12, 1, 2, 3) and temp <= 1.0 and vis < HAZE_THR
            and (wind > 20.0 or rain > 0.0)):
        return "blizzard"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    zdir = root / "data/external/visibility_zenodo"
    rows = load_rows(zdir / "csv.zip")
    c_temp = _col(rows, "Temp -")
    c_wind = _col(rows, "Avg Wind")
    c_vis = _col(rows, "average")
    c_time = _col(rows, "meteo_time")
    c_rain = _col(rows, "Rain -")
    zimg = zipfile.ZipFile(zdir / "images.zip")
    avail = set(zimg.namelist())
    counts = {"fog": 0, "blizzard": 0}
    for r in rows:
        cls = classify(r, c_temp, c_wind, c_vis, c_time, c_rain)
        if cls is None:
            continue
        name = "images/" + r["image_name"]
        if name not in avail:
            continue
        dest = root / "data/distractors" / cls / ("zenodo_" + r["image_name"])
        if not dest.exists():
            dest.write_bytes(zimg.open(name).read())
        counts[cls] += 1
        if args.limit and sum(counts.values()) >= args.limit:
            break
    for cls in counts:
        d = root / "data/distractors" / cls
        (d / "SOURCES.md").write_text(
            f"# {cls} (Zenodo 15494899, CC-BY-4.0, filtrado 25/11/2026)\n\n"
            f"- Regla: {'vis<1000m' if cls == 'fog' else 'Dic-Mar, T<=1C, vis<3000m Y (viento>20km/h o precip>0)'}.\n"
            f"- Dominio URBANO (Pardubice), no montana: sirve para robustez a velo blanco, no para calibracion.\n",
            encoding="utf-8")
    print(f"fog={counts['fog']} blizzard={counts['blizzard']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
