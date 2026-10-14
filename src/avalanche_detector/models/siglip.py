"""Scorer SigLIP zero-shot agrupado por clases.

Matematica fijada en plan:
  sigmoid por cada par imagen-texto (doc HF) + ``padding="max_length"``,
  ``score_pos = mean(sigmoid(pos))``, ``score_neg = mean(sigmoid(neg))``,
  ``s = score_pos / (score_pos + score_neg + eps)`` en ~[0,1].

``s`` es una HEURISTICA RELATIVA NO CALIBRADA, no una probabilidad.
Se conservan score_pos/score_neg porque pos~neg~0 tambien puede dar s alto.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import torch
from PIL import Image


def aggregate(values: Sequence[float], method: str = "mean") -> float:
    vals = [float(v) for v in values]
    if not vals:
        return 0.0
    if method != "mean":
        raise ValueError(f"Agregacion no soportada: {method}")
    return sum(vals) / len(vals)


def relative_score(score_pos: float, score_neg: float, eps: float = 1e-6) -> float:
    """s = pos / (pos + neg + eps). Lanza si entradas no finitas o eps invalido."""
    if not math.isfinite(score_pos) or not math.isfinite(score_neg):
        raise ValueError("score_pos/score_neg deben ser finitos")
    if not math.isfinite(eps) or eps <= 0:
        raise ValueError("eps debe ser positivo y finito")
    if score_pos < 0 or score_neg < 0:
        raise ValueError("scores sigmoid deben ser >= 0")
    denom = score_pos + score_neg + eps
    s = score_pos / denom
    if not math.isfinite(s):
        raise ValueError("score relativo no finito")
    return max(0.0, min(1.0, s))


def resolve_device(requested: str = "auto") -> str:
    r = (requested or "auto").lower()
    if r == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if r == "cuda":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return "cpu"


class SiglipScorer:
    def __init__(
        self,
        model_id: str = "google/siglip-base-patch16-224",
        device: str = "auto",
        batch_size: int = 8,
        positive_prompts: list[str] | None = None,
        negative_prompts: list[str] | None = None,
        aggregate_method: str = "mean",
        eps: float = 1e-6,
    ) -> None:
        if not positive_prompts or not negative_prompts:
            raise ValueError("Se requieren prompts positivos y negativos")
        self.model_id = model_id
        self.device = resolve_device(device)
        self.batch_size = max(1, int(batch_size))
        self.positive_prompts = list(positive_prompts)
        self.negative_prompts = list(negative_prompts)
        self.all_prompts = self.positive_prompts + self.negative_prompts
        self.n_pos = len(self.positive_prompts)
        self.aggregate_method = aggregate_method
        self.eps = float(eps)
        self._processor = None
        self._model = None
        self._text_cache: dict | None = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        from transformers import AutoModel, AutoProcessor

        self._processor = AutoProcessor.from_pretrained(self.model_id)
        self._model = AutoModel.from_pretrained(self.model_id)
        # Traslado explicito al dispositivo (sin device_map="auto" en MVP).
        self._model.to(self.device)
        self._model.eval()

    def _tokenize_texts(self) -> dict:
        assert self._processor is not None
        # Requisito SigLIP: padding="max_length" en textos.
        inputs = self._processor(
            text=self.all_prompts, padding="max_length", return_tensors="pt"
        )
        return {k: v.to(self.device) for k, v in inputs.items()}

    def score_images(self, images: list[Image.Image]) -> list[dict]:
        """Devuelve por imagen {score, score_pos, score_neg}."""
        if not images:
            return []
        self._ensure_loaded()
        assert self._processor is not None and self._model is not None
        if self._text_cache is None:
            self._text_cache = self._tokenize_texts()
        results: list[dict] = []
        with torch.inference_mode():
            for i in range(0, len(images), self.batch_size):
                batch = images[i : i + self.batch_size]
                img_inputs = self._processor(images=batch, return_tensors="pt")
                pixel_values = img_inputs["pixel_values"].to(self.device)
                # input_ids: (N_prompts, L); el forward difunde a (B, N).
                # No expandir: el batch de imagenes B varia (ultimo parcial).
                outputs = self._model(
                    input_ids=self._text_cache["input_ids"],
                    attention_mask=self._text_cache.get("attention_mask", None),
                    pixel_values=pixel_values,
                )
                # logits_per_image: (B, N_prompts), ya con logit_scale/bias.
                logits = outputs.logits_per_image
                probs = torch.sigmoid(logits).float().cpu().tolist()
                for row in probs:
                    pos = aggregate(row[: self.n_pos], self.aggregate_method)
                    neg = aggregate(row[self.n_pos :], self.aggregate_method)
                    s = relative_score(pos, neg, self.eps)
                    results.append({"score": s, "score_pos": pos, "score_neg": neg})
        return results
