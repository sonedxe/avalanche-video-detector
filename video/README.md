# Videodocumental — «Cuando la montaña se mueve»

Documental breve (2:59, 1920×1080, 30 fps, español) sobre la tesis
*Diseño y desarrollo de un modelo de aprendizaje profundo para la detección de
avalanchas en secuencias de vídeo mediante transfer learning* (Edson Gutierrez · UNMSM).

**Hecho con IA sin APIs pagadas de video/imagen:** el guion, la animación (Remotion +
React + SVG), la música y los efectos (NumPy/SciPy) fueron escritos como código por
DeepSeek. La única pieza externa es la voz sintetizada gratuita de `edge-tts`
(es-PE-AlexNeural).

## Ver el resultado

- `outputs/documental/documental_avalanchas_1080p.mp4` — video final con audio y subtítulos incrustados.
- `outputs/documental/documental_avalanchas.srt` — subtítulos sincronizados por palabra.
- `outputs/documental/guion.md` — guion y tiempos por escena.

## Estructura

| Ruta | Qué contiene |
|---|---|
| `data/script.json` | Guion narrado, voz y parámetros de duración |
| `data/timeline.json` | Línea de tiempo por palabra, escenas y subtítulos (generada) |
| `src/scenes/` | Una escena por componente React/SVG (7 escenas + créditos) |
| `src/components/` | Chrome (marca, subtítulos, grano), fondos procedurales, UI |
| `public/evidence/` | Evidencia real: frames/clips de la webcam INAIGEM, muestras UIBK, negativos |
| `public/audio/` | Voz por escena y mezcla final masterizada (`final_audio.wav`) |
| `scripts/make_vo.py` | Genera la voz con `edge-tts` y reconstruye la línea de tiempo |
| `scripts/make_audio.py` | Sintetiza música/sfx, mezcla con ducking y masteriza (~−15 LUFS) |
| `scripts/make_assets.py` | Mosaicos de evidencia real y texturas (grano, papel) |
| `scripts/make_srt.py` | Exporta `.srt` y `guion.md` |

## Cómo reconstruirlo

Requisitos: Node 18+, Python 3.12 con `edge-tts`, `imageio-ffmpeg`, `numpy`, `scipy`, `pillow`,
y acceso a `data/exp1/` y `data/detector/` del repositorio (para extraer la evidencia real).

```powershell
# 1) Evidencia real: mosaicos/texturas + clips y frames de la webcam + muestras UIBK
..\.venv\Scripts\python.exe scripts\make_assets.py
..\.venv\Scripts\python.exe scripts\make_clips.py
# 2) Voz y línea de tiempo
..\.venv\Scripts\python.exe scripts\make_vo.py
# 3) Audio final (voz + música + sfx + master)
..\.venv\Scripts\python.exe scripts\make_audio.py
# 4) Video (Remotion descarga su Chrome headless la primera vez)
npm install
npm run render
# 5) Subtítulos, guion y empaquetado/QA (copia a outputs/documental + miniatura + contacto)
..\.venv\Scripts\python.exe scripts\make_srt.py
..\.venv\Scripts\python.exe scripts\finish.py
```

Los audios sintetizados (`public/audio/`), el render (`out/`) y `node_modules/` están
ignorados por Git; los clips `*.mp4` de evidencia también (política de la raíz). Todo se
regenera con los scripts anteriores a partir de `data/exp1/` y `data/detector/`.

El render tarda unos minutos y escribe `out/documental_avalanchas.mp4`.

## Rigor y transparencia

- Todas las cifras del video provienen de `REPORTE.md`, `RESUMEN.md`,
  `outputs/eval-v5/metrics.json`, `outputs/train/baseline-a/log.csv` y
  `docs/figs/inspeccion/`; no hay resultados inventados.
- Los clips de la webcam (`video_004` como acierto, `video_002` y `video_006` como fallos)
  son metraje real de INAIGEM y van rotulados como tales.
- Las escenas de montaña son ilustraciones animadas por código (no se presentan como
  metraje real) y llevan el rótulo «Ilustración animada · generada con IA».
- Los créditos declaran el uso de IA en guion/animación/música y de TTS en la voz.

## Música

Cue ambiental original en Re menor/Re mayor (72 BPM) sintetizado con osciladores y ruido
filtrado: pads con trémolo, sub, motivo de piano con reverb por convolución, pulso cardíaco
y whooshes/impactos en las transiciones. Sin samples ni librerías de terceros.
