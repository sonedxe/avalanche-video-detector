"""Scorer X-CLIP zero-shot por clips (secuencias de frames).

Comparte el espiritu heuristico con SigLIP pero NO la misma funcion:
X-CLIP es contrastivo tipo CLIP y sus logits saturan sigmoid a 1.0 en
todas las etiquetas, asi que se usa softmax sobre el conjunto de etiquetas
y ``s = masa de probabilidad en etiquetas positivas`` (~[0,1], baseline
uniforme = n_pos/n_total). HEURISTICA NO CALIBRADA.

Los prompts de X-CLIP son etiquetas cortas de accion (su preentreno es
Kinetics-like), no las frases de SigLIP; la diferencia queda documentada en
configs/xclip_labels.yaml y NO hace la comparacion ciega: lo que se compara
es la separacion (evento real vs. nubosidad) dentro de cada modelo.
"""

from __future__ import annotations

import torch
from PIL import Image

from .siglip import aggregate, relative_score, resolve_device


class XclipScorer:
    def __init__(
        self,
        model_id: str = "microsoft/xclip-base-patch16-zero-shot",
        device: str = "auto",
        positive_labels: list[str] | None = None,
        negative_labels: list[str] | None = None,
        aggregate_method: str = "mean",
        eps: float = 1e-6,
        num_frames: int = 32,  # debe coincidir con vision_config.num_frames
    ) -> None:
        if not positive_labels or not negative_labels:
            raise ValueError("Se requieren etiquetas positivas y negativas")
        self.model_id = model_id
        self.device = resolve_device(device)
        self.positive_labels = list(positive_labels)
        self.negative_labels = list(negative_labels)
        self.all_labels = self.positive_labels + self.negative_labels
        self.n_pos = len(self.positive_labels)
        self.aggregate_method = aggregate_method
        self.eps = float(eps)
        self.num_frames = int(num_frames)
        self._processor = None
        self._model = None
        self._text_cache: dict | None = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        from transformers import XCLIPModel, XCLIPProcessor

        self._processor = XCLIPProcessor.from_pretrained(self.model_id)
        self._model = XCLIPModel.from_pretrained(self.model_id)
        self._model.to(self.device)
        self._model.eval()

    def _tokenize_texts(self) -> dict:
        assert self._processor is not None
        inputs = self._processor(
            text=self.all_labels, padding="max_length", return_tensors="pt"
        )
        out = {}
        for k, v in inputs.items():
            try:
                out[k] = v.to(self.device)
            except AttributeError:
                out[k] = v
        return out

    def _encode_clip(self, frames: list[Image.Image]) -> torch.Tensor:
        """Muestrea num_frames uniformes y devuelve pixel_values en device."""
        assert self._processor is not None
        n = len(frames)
        if n == 0:
            raise ValueError("Clip vacio")
        idx = [round(i * (n - 1) / (self.num_frames - 1)) for i in range(self.num_frames)]
        sel = [frames[j] for j in idx]
        inputs = self._processor(videos=[sel], return_tensors="pt")
        return inputs["pixel_values"].to(self.device)

    def score_clips(self, clips: list[list[Image.Image]]) -> list[dict]:
        """Un score por clip: {score, score_pos, score_neg}."""
        if not clips:
            return []
        self._ensure_loaded()
        assert self._model is not None
        if self._text_cache is None:
            self._text_cache = self._tokenize_texts()
        results: list[dict] = []
        with torch.inference_mode():
            for frames in clips:
                pixel_values = self._encode_clip(frames)
                outputs = self._model(
                    input_ids=self._text_cache["input_ids"],
                    attention_mask=self._text_cache.get("attention_mask", None),
                    pixel_values=pixel_values,
                )
                logits = outputs.logits_per_video
                # X-CLIP es contrastivo tipo CLIP: softmax sobre etiquetas
                # (sigmoid satura a 1.0 en este checkpoint y no discrimina).
                # score = masa de probabilidad en etiquetas positivas.
                # HEURISTICA NO CALIBRADA; baseline uniforme = n_pos/n_total.
                probs = torch.softmax(logits, dim=-1).float().cpu().tolist()[0]
                pos = aggregate(probs[: self.n_pos], self.aggregate_method)
                neg = aggregate(probs[self.n_pos :], self.aggregate_method)
                results.append({
                    "score": float(sum(probs[: self.n_pos])),
                    "score_pos": pos, "score_neg": neg,
                })
        return results
