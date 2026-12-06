"""Hoja de verificación de anotaciones: frames del intervalo anotado + CAM.

Para cada evento anotado se muestran 5 momentos (inicio, 25%, 50%, 75%, fin) con
el mapa de atención del modelo y su P(avalancha). Sirve para que el tesista
confirme si la avalancha está donde anotó, y para ver si el modelo mira esa zona.

Uso: python scripts/annotation_check.py
Salida: docs/figs/inspeccion/check_<video>.png
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch
import yaml
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from avalanche_detector.training.model import build_frame_model  # noqa: E402
from avalanche_detector.training.uibk import preprocess_image  # noqa: E402
from avalanche_detector.video_io import extract_frames_at_timestamps  # noqa: E402
from gradcam import GradCAM, overlay  # noqa: E402


def main() -> int:
    ckpt = torch.load(str(ROOT / "outputs/train/multiclass/best.pt"),
                      map_location="cpu", weights_only=False)
    classes = ckpt["classes"]
    model = build_frame_model(ckpt.get("backbone", "resnet50"), pretrained=False,
                              freeze_backbone=False, num_classes=len(classes))
    model.load_state_dict(ckpt["state_dict"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device).eval()
    idx = classes.index("avalanche")
    cam = GradCAM(model, model.layer4)

    gt = yaml.safe_load((ROOT / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    out_dir = ROOT / "docs/figs/inspeccion"
    out_dir.mkdir(parents=True, exist_ok=True)

    for video, g in gt.items():
        ivs = g.get("intervals", [])
        if not ivs:
            continue
        times = []
        for a, b in ivs:
            span = b - a
            times += [a, a + span * 0.25, a + span * 0.5, a + span * 0.75, b]
        frames = extract_frames_at_timestamps(ROOT / "data/exp1" / video, times)
        cards = []
        for t, frame in zip(times, frames):
            x = preprocess_image(frame, 224, train=False).unsqueeze(0).to(device)
            cam_map = cam(x, idx)
            with torch.inference_mode():
                p = torch.softmax(model(x), dim=1)[0, idx].item()
            vis = overlay(frame, cam_map)
            w = 300
            h = int(vis.height * w / vis.width)
            vis = vis.resize((w, h))
            sheet = Image.new("RGB", (w, h + 26), (15, 23, 42))
            sheet.paste(vis, (0, 0))
            d = ImageDraw.Draw(sheet)
            d.text((6, h + 7), f"t={t:6.1f}s   P(avalancha)={p:.2f}", fill=(226, 232, 240))
            cards.append(sheet)
        strip = Image.new("RGB", (sum(c.width for c in cards), cards[0].height), (15, 23, 42))
        xoff = 0
        for c in cards:
            strip.paste(c, (xoff, 0))
            xoff += c.width
        dest = out_dir / f"check_{Path(video).stem}.png"
        strip.save(dest)
        print(f"OK {dest}  (intervalos: {ivs})")
    print("\nRojo/amarillo = zona que sostiene la decisión. Compara con tu anotación.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
