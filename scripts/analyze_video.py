"""CLI: analiza un video local y escribe JSON. Entrada solo archivos locales."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avalanche_detector.pipeline import analyze_video


class MockScorer:
    """Scorer determinista para --mock (sin descargar pesos HF)."""

    def score_images(self, images):
        n = len(images)
        out = []
        for i in range(n):
            # Rampa sintetica: pico en el centro.
            import math
            pos = 0.5 + 0.4 * math.sin(2 * math.pi * i / max(n, 1))
            neg = 0.3
            s = pos / (pos + neg + 1e-6)
            out.append({"score": s, "score_pos": pos, "score_neg": neg})
        return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Analizar un video local (SigLIP MVP)")
    ap.add_argument("--input", required=True, help="Archivo de video local")
    ap.add_argument("--output", required=True, help="JSON de salida")
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--mock", action="store_true", help="Usar scorer simulado (sin HF)")
    ap.add_argument("--checkpoint", default=None,
                    help="Checkpoint Baseline A (.pt): usa scorer supervisado en vez de SigLIP")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    if args.mock:
        scorer = MockScorer()
    elif args.checkpoint:
        from avalanche_detector.models.supervised import SupervisedFrameScorer

        scorer = SupervisedFrameScorer(args.checkpoint, device=cfg.get("device", "auto"))
    else:
        scorer = None
    result = analyze_video(args.input, cfg, scorer=scorer)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{result.video}: {result.classification} "
          f"({len(result.segments)} segmentos, max_score={result.max_score:.3f}) -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
