"""Boxes y poligonos de expertos UIBK (annotations/{glide,loose,slab}/*.json).

Formato por JSON: {asset: {name, path, size: {width, height}},
regions: [{type: POLYGON, tags: [clase], boundingBox: {left, top, width, height},
points: [{x, y}...]}]} en pixeles.

Usos en la tesis (Baseline A es solo clasificacion; esto lo amplía sin
cambiar el modelo):
1. Estadistica de tamaños -> explica por que las avalanchas pequeñas/lejanas
   (Exp1: video_001/003) puntuan bajo: cuantas son diminutas en el dataset.
2. Generacion de anotaciones YOLO (como Fox) para un futuro baseline de
   deteccion espacial.
3. Mineria de dificiles: priorizar imagenes con boxes pequeños en val.
"""

from __future__ import annotations

import json
from pathlib import Path


def load_annotation(json_path: str | Path) -> dict:
    """Devuelve {image, width, height, regions: [{tags, bbox_xyxy, polygon_xy, area}]}."""
    d = json.loads(Path(json_path).read_text(encoding="utf-8"))
    asset = d.get("asset", {})
    w, h = int(asset["size"]["width"]), int(asset["size"]["height"])
    regions = []
    for r in d.get("regions", []):
        bb = r.get("boundingBox", {})
        x0, y0 = float(bb.get("left", 0.0)), float(bb.get("top", 0.0))
        x1, y1 = x0 + float(bb.get("width", 0.0)), y0 + float(bb.get("height", 0.0))
        pts = [(float(p["x"]), float(p["y"])) for p in r.get("points", [])]
        regions.append({
            "tags": list(r.get("tags", [])),
            "bbox_xyxy": (x0, y0, x1, y1),
            "bbox_rel": (x0 / w, y0 / h, x1 / w, y1 / h),
            "area_rel": max(0.0, (x1 - x0) * (y1 - y0) / (w * h)),
            "polygon_xy": pts,
        })
    return {"image": asset.get("name", Path(json_path).stem),
            "width": w, "height": h, "regions": regions}


def iter_annotations(annotations_root: str | Path):
    """Genera (clase_carpeta, dict_anotacion) para cada JSON."""
    root = Path(annotations_root)
    for cls_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        for jf in sorted(cls_dir.glob("*.json")):
            yield cls_dir.name, load_annotation(jf)


def dataset_box_stats(annotations_root: str | Path) -> dict:
    """Agregado por clase: n_imagenes, n_boxes, area_rel mediana/media, fraccion diminuta (<1%)."""
    import statistics

    per_class: dict[str, list[float]] = {}
    n_images: dict[str, int] = {}
    for cls, ann in iter_annotations(annotations_root):
        n_images[cls] = n_images.get(cls, 0) + 1
        per_class.setdefault(cls, []).extend(r["area_rel"] for r in ann["regions"])
    out = {}
    for cls, areas in sorted(per_class.items()):
        tiny = sum(1 for a in areas if a < 0.01) / len(areas) if areas else 0.0
        out[cls] = {"n_images": n_images[cls], "n_boxes": len(areas),
                     "area_rel_median": round(statistics.median(areas), 4) if areas else 0.0,
                     "area_rel_mean": round(statistics.mean(areas), 4) if areas else 0.0,
                     "frac_tiny_lt1pct": round(tiny, 3)}
    return out


def to_yolo_lines(ann: dict, class_ids: dict[str, int]) -> list[str]:
    """Una linea por region: <cls> <xc> <yc> <w> <h> normalizado (formato Ultralytics)."""
    lines = []
    for r in ann["regions"]:
        tag = r["tags"][0] if r["tags"] else ""
        if tag not in class_ids:
            continue
        x0, y0, x1, y1 = r["bbox_rel"]
        xc, yc, w, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
        lines.append(f"{class_ids[tag]} {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}")
    return lines
