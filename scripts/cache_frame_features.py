"""Cachea features por frame (backbone ImageNet congelado) para Baseline B.
Uso:
  python scripts/cache_frame_features.py --config configs/train_temporal.yaml
Salida: outputs/train/features/<video>.pt con {times, features, dim, backbone}.
Sin Baseline A entrenado todavia: usa el backbone preentrenado como ojos
genericos; cuando exista best.pt de Baseline A, la cabeza temporal se
reentrena sin cambiar codigo (solo cambian los features).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import torch
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector import sampling
from avalanche_detector.training.uibk import preprocess_image
from avalanche_detector.video_io import extract_frames_at_timestamps, get_metadata


def build_backbone(name: str, device: str):
    import timm

    m = timm.create_model(name, pretrained=True, num_classes=0)
    m.to(device)
    m.eval()
    return m


def main() -> int:
    ap = argparse.ArgumentParser(description="Cachear features por frame")
    ap.add_argument("--config", default="configs/train_temporal.yaml")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[1]
    cfg = yaml.safe_load((root / args.config).read_text(encoding="utf-8"))
    device = "cuda" if (cfg.get("device", "auto") == "auto" and torch.cuda.is_available()) else "cpu"
    backbone_name = cfg.get("backbone", "resnet50")
    fps = float(cfg.get("clip_fps", 2.0))
    img_size = int(cfg.get("image_size", 224))

    manifest = yaml.safe_load((root / "annotations/manifest.yaml").read_text(encoding="utf-8"))["videos"]
    out_dir = root / cfg.get("features_dir", "outputs/train/features")
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        print(f"dry-run OK (backbone={backbone_name} fps={fps} videos={len(manifest)})")
        return 0

    model = build_backbone(backbone_name, device)
    with torch.inference_mode():
        for video in sorted(manifest):
            vpath = root / "data/exp1" / video
            if not vpath.exists():
                print(f"skip {video} (no existe)")
                continue
            meta = get_metadata(vpath)
            ts = sampling.uniform_timestamps(meta.duration_seconds, fps)
            feats = []
            for i in range(0, len(ts), 8):
                frames = extract_frames_at_timestamps(vpath, ts[i : i + 8])
                batch = torch.stack([preprocess_image(f, img_size) for f in frames]).to(device)
                f = model(batch)
                if f.dim() > 2:
                    f = f.reshape(f.shape[0], -1)
                feats.append(f.float().cpu())
            feats_t = torch.cat(feats).contiguous()
            torch.save({"times": ts, "features": feats_t, "dim": feats_t.shape[1], "backbone": backbone_name},
                       out_dir / f"{Path(video).stem}.pt")
            print(f"OK {video}: {feats_t.shape}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
