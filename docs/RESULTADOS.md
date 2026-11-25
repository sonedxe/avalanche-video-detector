# Avance de tesis — estado al 25/11/2026

Documento para supervisor. Todo lo reportado está respaldado por scripts y
artefactos en el repositorio; nada es estimado. **El informe con las figuras es
`docs/INFORME.md`.**

## 1. Qué se construyó (software)

| Componente | Estado |
|---|---|
| Pipeline de detección (video → intervalos) | Funcional: muestreo 1 FPS, histéresis, refinamiento 5 FPS |
| Backbone de tesis fijado | ResNet50 (timm) + cabeza; multi-clase ya soportada |
| Entrenamiento reproducible | `scripts/train_image_classifier.py` (AMP, early stopping, split por video) |
| Cabeza temporal (Baseline B) | Implementada (GRU) + índice de clips sin fuga; falta entrenar |
| Evaluación formal | `scripts/evaluate.py`: métricas video + evento + IoU + MAE |
| Tests | 30 pruebas automatizadas en verde |

## 2. Dataset (en bloque, trazable)

| Bloque | Volumen | Licencia |
|---|---|---|
| UIBK fotos + boxes expertos | 4090 fotos, 7228 regiones | Apache 2.0 |
| Videos propios INAIGEM | 6 videos, 5 eventos anotados | uso académico |
| Videos positivos externos | 3 avalanchas (221 s) | CC / dominio público |
| Distractores blancos | 205 niebla + 7 nubes + 2 ventisca | CC-BY-4.0 / CC |
| Timelapse negativo | 36 stills (5 cámaras alpinas) | uso científico |

Hueco confirmado y documentado: **no existe dataset público de video con
intervalos de avalancha**. Nuestro conjunto anotado es el aporte.

## 3. Resultados experimentales

### 3.1 Clasificador de frames (UIBK)
- Entrenado solo cabeza (2049 parámetros, 15 épocas, early stopping).
- Validación: F1 **0.7624** (época 8). Test held-out: F1 **0.8034**, recall 0.784.

### 3.2 Detección de eventos en videos INAIGEM (misma configuración)

| Métrica | Zero-shot SigLIP | Supervisado ResNet50 |
|---|---|---|
| Precisión (video) | 1.000 | 0.833 |
| Recall (video) | 0.400 | **1.000** |
| F1 (video) | 0.571 | **0.909** |
| Recall de eventos | 0.200 (1/5) | **0.800 (4/5)** |
| IoU medio del evento | 0.487 | 0.296 |
| MAE inicio / fin | 5.9 s / 5.7 s | 9.03 s / 30.98 s |
| Falsos positivos temporales | 0 | 2 |

Lectura: el transfer learning **resuelve la clasificación** (encuentra los 5
videos con avalancha) pero **la localización empeora** (segmenta de más,
incluido el video 005 sin evento). Es el hallazgo que justifica la fase temporal.

## 4. Figuras y artefactos

- `docs/figs/` — figuras del informe (versionadas).
- `outputs/eval/figure.png` — curvas de score de ambos modelos con verdad de campo.
- `outputs/eval/report.md` y `metrics.json` — tablas completas.
- `outputs/exp1/inspection/` — hojas de contacto con timestamps y scores.
- `outputs/train/baseline-a/` — checkpoint, config, log por época.

## 5. Conclusión del avance

El sistema **funciona de extremo a extremo** y ya produce evidencia
cuantitativa: detección a nivel video con F1 0.909 frente a 0.571 del zero-shot,
a costa de intervalos imprecisos. La siguiente iteración (cabeza temporal +
negativos estructurados) ataca exactamente ese punto.

## 6. Trabajo pendiente

1. Entrenar Baseline B (GRU) y comparar localización contra Baseline A.
2. Reentrenar con cabeza multi-clase (avalancha/nube/niebla/ventisca/montaña).
3. Ampliar videos propios a 20–30 eventos (solicitud a INAIGEM en curso).
4. Calibrar umbrales por dominio con las curvas ya generadas.
