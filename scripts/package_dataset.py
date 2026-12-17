"""Empaqueta el dataset derivado v1.0 para publicarlo como release de GitHub.

Incluye SOLO material derivado propio + fuentes redistribuibles con atribución:
  detector/ (recortes UIBK), multiclass/ (pool 5 clases), distractors/ (nubes/niebla/ventisca),
  annotations/ (metadatos) + DATASET_CARD.md + MANIFEST.csv.
NO incluye videos INAIGEM, videos VIDI, UIBK crudo ni descargas externas.

Uso: .venv\\Scripts\\python.exe scripts\\package_dataset.py
Salida: outputs/dataset_release/{name}/ + {name}.zip + SHA256SUMS.txt
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ANNOT = ROOT / "annotations"
DEFAULT_OUT = ROOT / "outputs" / "dataset_release"
NAME = "avalancha_dataset_v1.0"

MC_CLASSES = ["avalanche", "snow_none", "fog", "ice", "landslide_like"]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_tree(src: Path, dst: Path, exts: tuple[str, ...] | None = None) -> int:
    n = 0
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        if exts is not None and p.suffix.lower() not in exts:
            continue
        rel = p.relative_to(src)
        out = dst / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, out)
        n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--name", default=NAME)
    ap.add_argument("--skip-zip", action="store_true")
    args = ap.parse_args()

    stage = args.out / args.name
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)

    # 1) detector: splits train/val/test pos/neg + stats.json
    n_det = copy_tree(DATA / "detector", stage / "detector")

    # 2) multiclass: solo clases, sin clases.json original (se regenera con conteos reales)
    counts_mc = {}
    for cls in MC_CLASSES:
        src = DATA / "multiclass" / cls
        n = copy_tree(src, stage / "multiclass" / cls, exts=(".jpg", ".jpeg", ".png"))
        counts_mc[cls] = n
    (stage / "multiclass" / "classes.json").write_text(
        json.dumps({"classes": MC_CLASSES, "counts_verified": counts_mc}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 3) distractors: imágenes + SOURCES.md
    n_dis = copy_tree(DATA / "distractors", stage / "distractors")

    # 4) annotations (metadatos, sin videos)
    (stage / "annotations").mkdir(exist_ok=True)
    for name in ("manifest.yaml", "exp1.yaml", "protocol.md"):
        src = ANNOT / name
        if src.exists():
            shutil.copy2(src, stage / "annotations" / name)

    # 5) datasheet
    card = ROOT / "docs" / "DATASET_CARD.md"
    shutil.copy2(card, stage / "DATASET_CARD.md")

    # 6) MANIFEST.csv con hashes
    files = sorted(p for p in stage.rglob("*") if p.is_file() and p.name != "MANIFEST.csv")
    print(f"[manifest] {len(files)} archivos ...")
    manifest = stage / "MANIFEST.csv"
    total_bytes = 0
    with open(manifest, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "bytes", "sha256"])
        for i, p in enumerate(files, 1):
            b = p.stat().st_size
            total_bytes += b
            w.writerow([p.relative_to(stage).as_posix(), b, sha256_file(p)])
            if i % 5000 == 0:
                print(f"  {i}/{len(files)}")

    # 7) ZIP (todo el contenido del stage, incluido MANIFEST.csv)
    zip_path = args.out / f"{args.name}.zip"
    if not args.skip_zip:
        if zip_path.exists():
            zip_path.unlink()
        t0 = time.time()
        print("[zip] comprimiendo ...")
        all_files = sorted(p for p in stage.rglob("*") if p.is_file())
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as zf:
            for i, p in enumerate(all_files, 1):
                zf.write(p, f"{args.name}/{p.relative_to(stage).as_posix()}")
                if i % 5000 == 0:
                    print(f"  zip {i}/{len(all_files)}")
        zh = sha256_file(zip_path)
        (args.out / "SHA256SUMS.txt").write_text(f"{zh}  {zip_path.name}\n", encoding="utf-8")
        print(f"[zip] {zip_path} · {zip_path.stat().st_size / 1e6:.1f} MB · {time.time() - t0:.1f}s")
        print(f"[sha256] {zh}")

    print(f"[ok] stage: {stage} · archivos={len(files) + 1} · {total_bytes / 1e6:.1f} MB")
    print(f"     detector={n_det} multiclass={counts_mc} distractors={n_dis}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
