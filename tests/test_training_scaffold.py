"""Scaffold de entrenamiento (sin dataset real): layout sintetico + forward."""

import subprocess
import sys
from pathlib import Path

import torch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.training.metrics import frame_metrics
from avalanche_detector.training.model import build_frame_model, count_trainable
from avalanche_detector.training.uibk import UIBKDataset, label_of, load_items


def _make_layout(root: Path) -> None:
    for cls in ("glide", "slab", "none"):
        (root / "images" / cls).mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (32, 32), (255, 255, 255)).save(root / "images/glide/a.jpg")
    Image.new("RGB", (32, 32), (255, 255, 255)).save(root / "images/slab/b.jpg")
    Image.new("RGB", (32, 32), (10, 10, 10)).save(root / "images/none/c.jpg")
    (root / "train.txt").write_text("images/glide/a.jpg\nimages/none/c.jpg\n", encoding="utf-8")


def test_label_mapping():
    assert label_of("glide") == 1 and label_of("slab") == 1 and label_of("none") == 0


def test_load_items_and_dataset(tmp_path):
    _make_layout(tmp_path)
    train = load_items(tmp_path, "train")
    assert len(train) == 2
    assert sorted(y for _, y in train) == [0, 1]
    ds = UIBKDataset(train, image_size=32, train=False)
    x, y = ds[0]
    assert tuple(x.shape) == (3, 32, 32)
    assert y.item() in (0.0, 1.0)


def test_model_forward_frozen_head():
    m = build_frame_model("resnet50", pretrained=False, freeze_backbone=True)
    assert count_trainable(m) < sum(p.numel() for p in m.parameters())
    m.eval()
    with torch.inference_mode():
        out = m(torch.zeros(2, 3, 64, 64))
    assert tuple(out.shape) == (2, 1)


def test_multiclass_head_and_distractor_dataset(tmp_path):
    from avalanche_detector.training.distractors import DistractorDataset, discover

    for cls in ("avalanche", "cloud", "fog"):
        (tmp_path / cls).mkdir()
        Image.new("RGB", (32, 32), (200, 200, 200)).save(tmp_path / cls / "x.jpg")
    items, c2i = discover(tmp_path)
    assert c2i == {"avalanche": 0, "cloud": 1, "fog": 2} and len(items) == 3
    ds = DistractorDataset(items, image_size=32)
    x, y = ds[0]
    assert tuple(x.shape) == (3, 32, 32) and y.dtype == torch.long
    m = build_frame_model("resnet18", pretrained=False, freeze_backbone=False, num_classes=3)
    m.eval()
    with torch.inference_mode():
        out = m(torch.zeros(2, 3, 32, 32))
    assert tuple(out.shape) == (2, 3)


def test_frame_metrics_known():
    m = frame_metrics([1, 1, 0, 0], [0.9, 0.4, 0.6, 0.1])
    assert (m["tp"], m["tn"], m["fp"], m["fn"]) == (1, 1, 1, 1)
    assert m["accuracy"] == 0.5


def test_supervised_scorer_interface(tmp_path):
    from avalanche_detector.models.supervised import SupervisedFrameScorer

    m = build_frame_model("resnet18", pretrained=False, freeze_backbone=False)
    ckpt = tmp_path / "c.pt"
    torch.save({"backbone": "resnet18", "state_dict": m.state_dict(), "image_size": 32}, ckpt)
    sc = SupervisedFrameScorer(ckpt, backbone="resnet18", device="cpu", image_size=32)
    res = sc.score_images([Image.new("RGB", (32, 32)) for _ in range(3)])
    assert len(res) == 3
    for r in res:
        assert set(r) >= {"score", "score_pos", "score_neg"}
        assert 0.0 <= r["score"] <= 1.0


def test_train_script_dry_run(tmp_path):
    _make_layout(tmp_path)
    root = Path(__file__).resolve().parents[1]
    py = root / ".venv" / "Scripts" / "python.exe"
    r = subprocess.run(
        [str(py), "scripts/train_image_classifier.py", "--config", "configs/train.yaml",
         "--data-root", str(tmp_path), "--dry-run"],
        capture_output=True, text=True, cwd=str(root))
    assert r.returncode == 0, r.stderr + r.stdout
    assert "dry-run OK" in r.stdout
