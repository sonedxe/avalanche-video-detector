"""Indice de clips para Baseline B desde manifest.yaml.

Reglas duras (tesis):
- Ventanas positivas: dentro de `intervals`, con solape minimo configurable.
- `ambiguous` NUNCA genera clips ni se usa como negativo: se excluye.
- Negativos: videos label=false (N ventanas uniformes) + zonas de positivos
  fuera de intervals/ambiguous con margen de seguridad.
- Sin fuga: el split es por video (columna `split`/`source` del manifest);
  aqui solo se etiqueta cada clip con su video+split, el particionado se hace
  por video aguas abajo.
"""

from __future__ import annotations


def windows_from_interval(start: float, end: float, clip_len: float, stride: float) -> list[tuple[float, float]]:
    if end <= start or clip_len <= 0 or stride <= 0:
        return []
    out: list[tuple[float, float]] = []
    t = start
    while t + clip_len <= end + 1e-9:
        out.append((round(t, 2), round(t + clip_len, 2)))
        t += stride
    return out


def overlaps(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def build_clip_index(
    manifest: dict,
    durations: dict[str, float],
    clip_len: float = 4.0,
    stride: float = 2.0,
    neg_windows_per_video: int = 4,
    neg_margin: float = 2.0,
) -> list[dict]:
    """manifest: dict video -> {label, intervals, ambiguous, source, split}.
    durations: video -> duracion en segundos."""
    clips: list[dict] = []
    for video, v in manifest.items():
        dur = float(durations.get(video, 0.0))
        if dur <= 0:
            continue
        pos_ivs = [tuple(iv) for iv in v.get("intervals", [])]
        amb_ivs = [tuple(iv) for iv in v.get("ambiguous", [])]
        forbidden = pos_ivs + amb_ivs
        if v.get("label") is True:
            for s, e in pos_ivs:
                for ws, we in windows_from_interval(s, e, clip_len, stride):
                    clips.append({"video": video, "t0": ws, "t1": we, "label": 1,
                                  "source": v.get("source", ""), "split": v.get("split", "pilot")})
            # Negativos del mismo video: fuera de intervals+ambiguous con margen.
            neg_found = 0
            t = 0.0
            while t + clip_len <= dur and neg_found < neg_windows_per_video:
                w = (t, t + clip_len)
                grown = (w[0] - neg_margin, w[1] + neg_margin)
                if not any(overlaps(grown, f) for f in forbidden):
                    clips.append({"video": video, "t0": round(w[0], 2), "t1": round(w[1], 2),
                                  "label": 0, "source": v.get("source", ""),
                                  "split": v.get("split", "pilot")})
                    neg_found += 1
                t += stride
        else:
            # Video negativo: ventanas uniformes (ambiguous igual se respeta).
            t, added = 0.0, 0
            while t + clip_len <= dur and added < neg_windows_per_video:
                w = (round(t, 2), round(t + clip_len, 2))
                if not any(overlaps(w, a) for a in amb_ivs):
                    clips.append({"video": video, "t0": w[0], "t1": w[1], "label": 0,
                                  "source": v.get("source", ""), "split": v.get("split", "pilot")})
                    added += 1
                t += stride
    return clips


def check_no_leakage(clips: list[dict], train_videos: set[str], eval_videos: set[str]) -> bool:
    """True si ningun video aparece en ambos conjuntos."""
    return not (set(train_videos) & set(eval_videos))
