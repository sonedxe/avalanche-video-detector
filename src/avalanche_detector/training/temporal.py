"""Cabeza temporal Baseline B: GRU diminuta sobre features de frames.

Entrada: (B, T, D) features del backbone congelado (ResNet50 u otro).
Salida: logits por timestep (B, T) -> la misma curva de scores que hoy
produce el scorer por frames, pero con contexto de movimiento. Aguas abajo
se reutiliza temporal_localizer.py sin cambios para inicio/fin.

Por que GRU y no Transformer: 2 capas pequenas entrenan en CPU/minutos con
6 videos piloto, sin atencion costosa; cuando haya 20-30 eventos se puede
crecer a Transformer sin cambiar la interfaz (logits por timestep).
"""

from __future__ import annotations

import torch
import torch.nn as nn


class TemporalHead(nn.Module):
    def __init__(self, feat_dim: int = 2048, hidden: int = 64, layers: int = 1, dropout: float = 0.1):
        super().__init__()
        self.feat_dim = int(feat_dim)
        self.proj = nn.Linear(self.feat_dim, hidden)
        self.gru = nn.GRU(hidden, hidden, num_layers=layers, batch_first=True, dropout=0.0 if layers == 1 else dropout)
        self.drop = nn.Dropout(dropout)
        self.out = nn.Linear(hidden, 1)

    def forward(self, feats: torch.Tensor) -> torch.Tensor:
        """feats (B,T,D) -> logits (B,T)."""
        h = torch.relu(self.proj(feats))
        h, _ = self.gru(h)
        return self.out(self.drop(h)).squeeze(-1)
