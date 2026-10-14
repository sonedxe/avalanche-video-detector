"""Valida annotations/manifest.yaml contra el protocolo (sin necesitar los videos)."""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {"label", "intervals", "ambiguous", "truncated", "source",
            "split", "annotator", "date", "notes"}
SPLITS = {"pilot", "train", "val", "test"}


def main() -> int:
    m = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))
    errors: list[str] = []
    videos = m.get("videos", {})
    if not videos:
        errors.append("manifiesto sin videos")
    for name, v in videos.items():
        missing = REQUIRED - set(v)
        if missing:
            errors.append(f"{name}: faltan campos {sorted(missing)}")
            continue
        if not isinstance(v["label"], bool):
            errors.append(f"{name}: label debe ser bool")
        for tag in ("intervals", "ambiguous"):
            for iv in v[tag]:
                if len(iv) != 2 or not (iv[0] >= 0 and iv[1] > iv[0]):
                    errors.append(f"{name}: {tag} invalido {iv}")
        if v["label"] is False and v["intervals"]:
            errors.append(f"{name}: negativo con intervalos no vacios")
        if v["split"] not in SPLITS:
            errors.append(f"{name}: split invalido {v['split']}")
    n_pos = sum(1 for v in videos.values() if v.get("label") is True)
    n_neg = sum(1 for v in videos.values() if v.get("label") is False)
    print(f"videos={len(videos)} positivos={n_pos} negativos={n_neg} "
          f"objetivo={m.get('target', {}).get('positives')}")
    if errors:
        print("ERRORES:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("manifiesto OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
