# Avalanche Video Detector (MVP)

Detector de avalanchas en videos: **SigLIP frame-level + localización temporal coarse-to-fine**.
Prototipo de inferencia, sin entrenamiento. La salida es un JSON por video + CSV consolidado.

> El `score` es una **heurística relativa no calibrada**, no una probabilidad.
> Los umbrales `enter=0.6 / exit=0.4` son **provisionales**, no calibrados para avalanchas.
> Que SigLIP puntúe bien fotogramas individuales **no demuestra** que detecte eventos completos:
> esa es la hipótesis a comprobar con videos reales etiquetados.

## Matemática del score (fijada en plan)

Por cada frame, SigLIP (`sigmoid` por par imagen-texto, textos con `padding="max_length"`):

- `score_pos = mean(sigmoid(logits de prompts positivos))`
- `score_neg = mean(sigmoid(logits de prompts negativos))`
- `s = score_pos / (score_pos + score_neg + eps)` → ~[0,1], coherente con umbrales 0.6/0.4.

Se conservan `score_pos`/`score_neg` originales porque `pos≈neg≈0` también puede dar `s` alto
(caso espurio documentado, cubierto con tests de finitud y `eps > 0`).

## Instalación (Windows, Python 3.12 + CUDA)

```powershell
py -V:3.12 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu121
.\.venv\Scripts\python -m pip install "transformers>=4.40,<5" av pyyaml numpy pillow sentencepiece protobuf pytest huggingface_hub
```

Verificado con: Python 3.12.10, torch 2.5.1+cu121 (cuda=True), transformers 4.48.3, PyAV 19 (FFmpeg incluido, sin instalación aparte).

> No usar `transformers>=5` con este entorno: la serie 5.x requiere `torch.accelerator`
> (torch ≥ 2.6), cuyas DLLs recientes bloquea App Control en este equipo.
> El pin `transformers<5` + torch 2.5.1+cu121 es la combinación verificada.

## Ejecución

Individual (un JSON):

```powershell
.\.venv\Scripts\python scripts/analyze_video.py --input data/mi_video.mp4 --output outputs/mi_video.json
```

Directorio (JSON por video + `results.csv`):

```powershell
.\.venv\Scripts\python scripts/analyze_directory.py --input-dir data --output-dir outputs --recursive
```

Modo `--mock` (sin descargar pesos, para CI/tests):

```powershell
.\.venv\Scripts\python scripts/analyze_video.py --input data/mi_video.mp4 --output outputs/mock.json --mock
```

Formato JSON:

```json
{
  "video": "mi_video.mp4",
  "duration_seconds": 120.0,
  "classification": "avalanche_detected",
  "max_score": 0.88,
  "segments": [{"start_seconds": 30.4, "end_seconds": 47.8, "score": 0.88,
                "score_pos": 0.7, "score_neg": 0.09}]
}
```

## Pipeline coarse-to-fine

1. Muestreo grueso a 1 FPS → scores SigLIP por frame.
2. Suavizado (media móvil) + histéresis entrada/salida + unión de gaps + duración mínima → candidatos.
3. Cada candidato se expande ±`expand_seconds` (3 s) y se reevalúa a 5 FPS para refinar límites.
4. Tiempos resultantes son **estimaciones**; el método puede omitir eventos breves.

## Tests

```powershell
.\.venv\Scripts\python -m pytest tests/ -q
```

13 tests: localizador con secuencias sintéticas, matemática del score (finitud, `eps`, umbrales),
`video_io` con video sintético PyAV (metadatos y frames por separado), pipeline con scorer mock
y CLI end-to-end con `--mock` (sin red/HF).

## Limitaciones

- Sin validación con videos reales etiquetados: **detector no validado**.
- Solo archivos locales; sin URLs, sin GUI, sin X-CLIP/VideoMAE, sin fine-tuning (fases futuras).
- CPU fallback automático si no hay CUDA, pero lento con SigLIP.
- Videos, `outputs/` y cachés de modelos fuera de Git.
