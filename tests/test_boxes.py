"""Annotations UIBK (boxes/poligonos) + mapeo de train.txt estilo '/glide/x.jpg'."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.training.boxes import (
    dataset_box_stats,
    load_annotation,
    to_yolo_lines,
)
from avalanche_detector.training.uibk import load_items


def _make_ann_json(path: Path, w: int = 100, h: int = 80) -> None:
    d = {"asset": {"name": path.stem, "path": "/glide/x.jpg",
                   "size": {"width": w, "height": h}},
         "regions": [
             {"id": "a", "type": "POLYGON", "tags": ["glide"],
              "boundingBox": {"left": 10.0, "top": 8.0, "width": 20.0, "height": 16.0},
              "points": [{"x": 10.0, "y": 8.0}, {"x": 30.0, "y": 8.0}, {"x": 30.0, "y": 24.0}]},
             {"id": "b", "type": "POLYGON", "tags": ["glide"],
              "boundingBox": {"left": 0.0, "top": 0.0, "width": 1.0, "height": 1.0},
              "points": [{"x": 0.0, "y": 0.0}]}]}
    path.write_text(json.dumps(d), encoding="utf-8")


def test_load_annotation_pixels_and_rel():
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        jf = Path(td) / "x.json"
        _make_ann_json(jf)
        ann = load_annotation(jf)
        assert (ann["width"], ann["height"]) == (100, 80)
        r0 = ann["regions"][0]
        assert r0["bbox_xyxy"] == (10.0, 8.0, 30.0, 24.0)
        assert r0["bbox_rel"] == (0.1, 0.1, 0.3, 0.3)
        assert r0["area_rel"] == (20.0 * 16.0) / (100 * 80)
        yl = to_yolo_lines(ann, {"glide": 0})
        assert len(yl) == 2 and yl[0].startswith("0 ")
        assert to_yolo_lines(ann, {"slab": 1}) == []  # tag no mapeado se omite


def test_box_stats_counts(tmp_path):
    (tmp_path / "glide").mkdir()
    _make_ann_json(tmp_path / "glide" / "x.json")
    stats = dataset_box_stats(tmp_path)
    assert stats["glide"]["n_images"] == 1
    assert stats["glide"]["n_boxes"] == 2


def test_split_file_leading_slash_maps_to_images(tmp_path):
    # Formato real: train.txt con '/glide/x.jpg', archivos en images/glide/.
    (tmp_path / "images" / "glide").mkdir(parents=True)
    (tmp_path / "images" / "none").mkdir(parents=True)
    from PIL import Image

    Image.new("RGB", (8, 8)).save(tmp_path / "images" / "glide" / "a.jpg")
    Image.new("RGB", (8, 8)).save(tmp_path / "images" / "none" / "b.jpg")
    (tmp_path / "train.txt").write_text("/glide/a.jpg\n/none/b.jpg\n", encoding="utf-8")
    items = load_items(tmp_path, "train")
    assert len(items) == 2
    assert all(p.exists() for p, _ in items)
    assert sorted(y for _, y in items) == [0, 1]
