"""Descarga Tier 0 verificado (URLs directas, licencias libres).
- positives_video: 3 avalanchas reales (Commons; se excluyen: burbujas de
  laboratorio mal-categorizadas, explicativo Tagesschau, restos 352x288).
- distractors/clouds: 7x Mt Shasta con nieve+nubes (se excluyen las 20 de Laos:
  tropicales sin nieve, rasgos equivocados para el dominio andino).
- visibility Zenodo 15494899 (CC-BY-4.0, 178 MB): niebla/nieve camara fija.
Uso: python scripts/fetch_tier0.py [--skip-zenodo]
"""

from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

UA = {"User-Agent": "avalanche-thesis/1.0 (UNMSM research; contact advisor)"}

VIDEOS = [
    ("Avalanche_on_Mount_Rainier.webm",
     "https://upload.wikimedia.org/wikipedia/commons/e/e0/Avalanche_on_Mount_Rainier.webm",
     "Public domain (PD US NPS 1973)"),
    ("AvalancheColDesDroites.ogv",
     "https://upload.wikimedia.org/wikipedia/commons/3/32/AvalancheColDesDroites.ogv",
     "CC BY-SA 4.0 (O.Taris)"),
    ("Everest_April_18th_2014_Massive_Avalanche_Sweeps.webm",
     "https://upload.wikimedia.org/wikipedia/commons/c/c0/Everest_April_18th_2014_Massive_Avalanche_Sweeps.webm",
     "CC BY 3.0 (Shoka95)"),
]

CLOUDS = [
    ("USA_Mt_Shasta_pano_CA.jpg",
     "https://upload.wikimedia.org/wikipedia/commons/2/2b/USA_Mt_Shasta_pano_CA.jpg", "CC BY-SA 2.5"),
    ("USA_Mt_Shasta_pano_CA_alt.jpg",
     "https://upload.wikimedia.org/wikipedia/commons/8/81/USA_Mt_Shasta_pano_CA_alt.jpg", "CC BY-SA 2.5"),
    ("Cloud_over_Mount_Shasta_3_DSC02894.JPG",
     "https://upload.wikimedia.org/wikipedia/commons/f/f2/Cloud_over_Mount_Shasta_-_3_in_series_-_DSC02894.JPG", "CC0"),
    ("Cloud_over_Mount_Shasta_5_DSC02899.JPG",
     "https://upload.wikimedia.org/wikipedia/commons/b/b5/Cloud_over_Mount_Shasta_-_5_in_series_-_DSC02899.JPG", "CC0"),
    ("Cloud_over_Mount_Shasta_6_DSC02901.JPG",
     "https://upload.wikimedia.org/wikipedia/commons/9/9a/Cloud_over_Mount_Shasta_-_6_in_series_-_DSC02901.JPG", "CC0"),
    ("Shasta_panoramio.jpg",
     "https://upload.wikimedia.org/wikipedia/commons/3/36/Shasta_-_panoramio.jpg", "CC BY-SA 3.0"),
    ("lenticular_cloud_over_Mt_Shasta.jpg",
     "https://upload.wikimedia.org/wikipedia/commons/6/63/From_the_air_-_Miami_-_Chicago_-_San_Francisco_-_Vancouver_-_fiery_lenticular_cloud_over_Mt_Shasta%2C_California_%2812260384856%29.jpg",
     "CC BY-SA 2.0"),
]

ZENODO_ZIP = ("https://zenodo.org/api/records/15494899/files/"
              "2025-05-23_CIDET_VO3_Visibility_Dataset_images.zip/content")


def get(url: str, dest: Path, retries: int = 4) -> bool:
    import time

    if dest.exists() and dest.stat().st_size > 0:
        print(f"EXISTE {dest.name}", flush=True)
        return True
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            print(f"OK {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
            time.sleep(5)  # cortesia anti-429 con Wikimedia
            return True
        except Exception as e:  # noqa: BLE001
            print(f"INTENTO {attempt}/{retries} {dest.name}: {e}", flush=True)
            dest.unlink(missing_ok=True)
            time.sleep(10 * attempt)
    return False


def write_sources(d: Path, title: str, rows: list[tuple[str, str]]) -> None:
    lines = [f"# {title}\n"]
    for name, lic in rows:
        lines.append(f"- `{name}` — {lic}")
    (d / "SOURCES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-zenodo", action="store_true")
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[1]
    vd = root / "data/external/positives_video"
    cd = root / "data/distractors/clouds"
    zd = root / "data/external/visibility_zenodo"
    for d in (vd, cd, zd):
        d.mkdir(parents=True, exist_ok=True)

    ok = sum(get(u, vd / n) for n, u, _ in VIDEOS)
    write_sources(vd, "Videos positivos (Wikimedia Commons, verificado 25/11/2026)",
                  [(n, lic) for n, _, lic in VIDEOS])
    ok += sum(get(u, cd / n) for n, u, _ in CLOUDS)
    write_sources(cd, "Nubes sobre montaña nevada (Mt Shasta, verificado 25/11/2026)",
                  [(n, lic) for n, _, lic in CLOUDS])
    if not args.skip_zenodo:
        if get(ZENODO_ZIP, zd / "images.zip"):
            ok += 1
        (zd / "SOURCES.md").write_text(
            "# Zenodo 15494899 visibilidad (CC-BY-4.0)\n\nCamara fija 1 ano + meteo: "
            "haze/fog/rain/snow. Filtrar por csv/metadata (pendiente).\n", encoding="utf-8")
    print(f"TIER0 listo: {ok} archivos + SOURCES.md por carpeta")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
