"""Grad-CAM: ¿dónde mira el modelo cuando puntúa "avalancha"?

Sirve para dos cosas:
1. Que el tesista valide sus anotaciones viendo la evidencia que usa el modelo.
2. Detectar si el modelo mira la ladera (correcto) o el cielo/nubes (falso positivo).

Implementación sin dependencias nuevas: hook en `layer4`, gradiente de la clase
`avalanche` (multi-clase), mapa de activación normalizado y superposición.

Uso:
  python scripts/gradcam.py --checkpoint outputs/train/multiclass/best.pt --multiclass
Salida: docs/figs/inspeccion/<video>_cam.png (una tira por video)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from avalanche_detector.training.model import build_frame_model  # noqa: E402
from avalanche_detector.training.uibk import preprocess_image  # noqa: E402
from avalanche_detector.video_io import extract_frames_at_timestamps  # noqa: E402

# Momentos a inspeccionar por video (segundos)
MOMENTS = {
    "video_001.mp4": [5.0, 35.0, 44.0],
    "video_002.mp4": [4.0, 6.0, 25.0, 35.0],
    "video_003.mp4": [6.0, 20.0, 30.0],
    "video_004.mp4": [6.0, 11.0, 14.0],
    "video_005.mp4": [60.0, 150.0, 300.0],
    "video_006.mp4": [16.0, 30.0, 80.0],
}


class GradCAM:
    def __init__(self, model: torch.nn.Module, layer: torch.nn.Module):
        self.model = model
        self.acts: torch.Tensor | None = None
        self.grads: torch.Tensor | None = None
        layer.register_forward_hook(self._fwd)
        layer.register_full_backward_hook(self._bwd)

    def _fwd(self, _m, _i, out):
        self.acts = out

    def _bwd(self, _m, _gi, go):
        self.grads = go[0]

    def __call__(self, x: torch.Tensor, class_idx: int | None) -> np.ndarray:
        self.model.zero_grad(set_to_none=True)
        logits = self.model(x)
        if class_idx is None:
            score = logits.reshape(-1)[0]
            logits = logits.reshape(1, -1)
        else:
            score = logits[0, class_idx]
        score.backward()
        acts, grads = self.acts[0], self.grads[0]
        weights = grads.mean(dim=(1, 2), keepdim=True)
        cam = torch.relu((weights * acts).sum(dim=0))
        cam = cam - cam.min()
        cam = cam / (cam.max() + 1e-8)
        return cam.detach().cpu().numpy()


def overlay(frame: Image.Image, cam: np.ndarray, alpha: float = 0.45) -> Image.Image:
    w, h = frame.size
    cam_img = Image.fromarray((cam * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)
    heat = np.zeros((h, w, 3), dtype=np.uint8)
    v = np.asarray(cam_img, dtype=np.float32) / 255.0
    heat[..., 0] = (255 * np.clip(1.5 * v, 0, 1)).astype(np.uint8)
    heat[..., 1] = (255 * np.clip(1.5 * (1 - abs(v - 0.5) * 2), 0, 1)).astype(np.uint8)
    base = np.asarray(frame.convert("RGB"), dtype=np.float32)
    out = (base * (1 - alpha) + heat.astype(np.float32) * alpha).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default="outputs/train/multiclass/best.pt")
    ap.add_argument("--multiclass", action="store_true")
    ap.add_argument("--out", default="docs/figs/inspeccion")
    args = ap.parse_args()

    ckpt = torch.load(str(ROOT / args.checkpoint), map_location="cpu", weights_only=False)
    classes = ckpt.get("classes", ["avalanche"])
    n_classes = len(classes)
    model = build_frame_model(ckpt.get("backbone", "resnet50"), pretrained=False,
                              freeze_backbone=False, num_classes=n_classes)
    model.load_state_dict(ckpt["state_dict"])
    model.eval()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    clf_idx = classes.index("avalanche") if "avalanche" in classes else None
    cam = GradCAM(model, model.layer4)

    out_dir = ROOT / args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    for video, times in MOMENTS.items():
        path = ROOT / "data/exp1" / video
        frames = extract_frames_at_timestamps(path, times)
        cards = []
        for t, frame in zip(times, frames):
            x = preprocess_image(frame, 224, train=False).unsqueeze(0).to(device)
            cam_map = cam(x, clf_idx)
            if clf_idx is None:
                with torch.inference_mode():
                    p = torch.sigmoid(model(x).reshape(-1))[0].item()
            else:
                with torch.inference_mode():
                    p = torch.softmax(model(x), dim=1)[0, clf_idx].item()
            vis = overlay(frame, cam_map)
            w = 320
            h = int(vis.height * w / vis.width)
            vis = vis.resize((w, h))
            sheet = Image.new("RGB", (w, h + 26), (15, 23, 42))
            sheet.paste(vis, (0, 0))
            d = ImageDraw.Draw(sheet)
            d.text((6, h + 7), f"t={t:5.1f}s   P(avalancha)={p:.2f}", fill=(226, 232, 240))
            cards.append(sheet)
        total_w = sum(c.width for c in cards)
        strip = Image.new("RGB", (total_w, cards[0].height), (15, 23, 42))
        xoff = 0
        for c in cards:
            strip.paste(c, (xoff, 0))
            xoff += c.width
        dest = out_dir / f"{Path(video).stem}_cam.png"
        strip.save(dest)
        print(f"OK {dest}")

    print("Rojo/amarillo = zona que sostiene la decisión del modelo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
