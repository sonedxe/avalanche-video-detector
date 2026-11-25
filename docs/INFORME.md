# Informe de avance — detección de avalanchas en video

**Fecha:** 25/11/2026 · **Autor:** Edson Gutierrez (UNMSM)
**Tesis:** *Diseño y desarrollo de un modelo de aprendizaje profundo para la detección de avalanchas en secuencias de vídeo mediante transfer learning*

> **Nota de honestidad metodológica.** Todo lo cuantificado aquí proviene de
> ejecuciones reales registradas en `outputs/` (JSON, CSV, logs). No hay
> resultados simulados ni cifras estimadas. La muestra es de **6 videos de una
> sola cámara y 1 negativo**, por lo que los números son **preliminares y no
> generalizables**; se reportan como evidencia de funcionamiento, no como
> validación del detector.

---

## 1. Resumen ejecutivo

| Pregunta | Respuesta con evidencia |
|---|---|
| ¿El sistema funciona de extremo a extremo? | **Sí**: video → intervalos → JSON + CSV, ejecutado sobre 6 videos. |
| ¿El transfer learning mejora al zero-shot? | **Sí en clasificación**: recall de video 0.40 → 1.00; F1 video 0.57 → 0.91. |
| ¿Mejora la localización temporal? | **No**: IoU 0.49 → 0.30 y MAE de fin 5.7 s → 31.0 s. Segmenta de más. |
| ¿Está validado el detector? | **No.** n=6, una cámara, umbrales provisionales. |

![Pipeline](outputs/eval/figs/fig_pipeline.png)

*Figura 1. Pipeline implementado y ejecutado.*

---

## 2. Metodología aplicada

1. **Backbone fijado**: ResNet50 (timm, preentreno ImageNet) + cabeza. Decisión
   tomada para toda la tesis; SigLIP queda como referencia zero-shot congelada.
2. **Entrenamiento**: solo cabeza (2049 parámetros entrenables), 15 épocas máx.,
   early stopping por F1, `pos_weight` por desbalance, AMP en GPU.
3. **Datos**: UIBK (4090 fotos etiquetadas por expertos, Apache 2.0) con su
   split oficial train/test.
4. **Evaluación**: separada en dos niveles —video y evento— más IoU temporal y
   MAE de bordes, siguiendo el protocolo de la tesis.

---

## 3. Datos disponibles

![Dataset](outputs/eval/figs/fig_dataset.png)

*Figura 2. Composición del dataset en bloque (escala logarítmica).*

| Bloque | Volumen | Licencia | Uso |
|---|---|---|---|
| UIBK fotos + boxes expertos | 4090 fotos / 7228 regiones | Apache 2.0 | Entrenamiento del backbone |
| Videos propios INAIGEM | 6 videos, 5 eventos anotados | Académico | Evaluación real |
| Videos positivos externos | 3 (221 s) | CC / dominio público | Positivos complementarios |
| Distractores blancos | 214 fotos (niebla/nubes/ventisca) | CC-BY-4.0 / CC0 | Negativos estructurados |
| Timelapse negativo | 36 stills (5 cámaras) | Uso científico | Negativos de dominio alpino |

**Hallazgo bibliográfico verificado:** no existe dataset público de *video* con
intervalos de avalancha anotados. Los conjuntos con clase `avalanche` son de
fotos (UIBK, Incidents) o de video con enlaces caídos (VIDI, Maryland).
Esto convierte nuestro conjunto anotado en aporte original.

---

## 4. Entrenamiento del clasificador de frames

![Entrenamiento](outputs/eval/figs/fig_training.png)

*Figura 3. Curvas reales de entrenamiento (12 épocas ejecutadas).*

- Mejor validación: **F1 = 0.762** (época 8), precisión 0.849, recall 0.692.
- Test oficial UIBK (held-out, no usado en entrenamiento): **F1 = 0.803**,
  precisión 0.824, recall 0.784, exactitud 0.713 sobre 478 fotos.

El *recall* sube de 0.21 (época 1) a 0.69 (época 8): el modelo deja de ser
conservador. La brecha validación→test es pequeña, señal de que el split es sano.

---

## 5. Detección sobre videos propios (INAIGEM)

![Scores](outputs/eval/figs/fig_scores.png)

*Figura 4. Score por segundo de ambos modelos. Verde = verdad de campo,
naranja = tramo ambiguo, líneas punteadas = umbrales 0.6 / 0.4.*

La figura muestra el problema central sin adornos: el modelo supervisado
mantiene su score **por encima de 0.6 durante casi todo el metraje**, incluso en
`video_005`, que no contiene avalancha visible. Con la histéresis actual eso se
traduce en un único segmento que cubre el video completo.

![Timeline](outputs/eval/figs/fig_timeline.png)

*Figura 5. Intervalos predichos frente a intervalos anotados.*

![Métricas](outputs/eval/figs/fig_metrics.png)

*Figura 6. Comparación de métricas (misma configuración de pipeline).*

### Tabla detallada

| Video | Real | Predicho | Intervalo predicho | Evento hallado | IoU |
|---|---|---|---|---|---|
| video_001 | 31–43 s | avalancha | 0.00–48.00 | sí | 0.25 |
| video_002 | 2–8 s (20–38.5 ambiguo) | avalancha | 0.00–38.60 | sí | 0.16 |
| video_003 | 3–11 s | avalancha | 19.10–39.10 | **no** | — |
| video_004 | 3–13 s | avalancha | 0.00–15.00 | sí | 0.67 |
| video_005 | sin evento | avalancha | 0.00–410.60 | — | — |
| video_006 | 12–23 s | avalancha | 11.90–109.30 | sí | 0.11 |

### Lectura

- **Clasificación resuelta**: se detectan los 5 videos con avalancha (recall 1.00)
  frente a 2/5 del zero-shot. El coste es 1 falso positivo a nivel video (`video_005`).
- **Localización no resuelta**: 4/5 eventos solapados, pero con intervalos
  sobredimensionados; el MAE de fin (31 s) lo refleja. `video_003` (avalancha
  apenas visible) no se localiza.
- **Causa probable**: el clasificador fue entrenado con fotos alpinas diurnas y
  no ha visto nubosidad andina; responde a "presencia de masa blanca" sin
  contexto temporal. Es exactamente el fallo que la fase temporal debe corregir.

---

## 6. Artefactos reproducibles

![Terminal](outputs/eval/figs/fig_terminal.png)

*Figura 7. Salida real de consola, renderizada (log en
`outputs/train/baseline-a/console.log`; métricas en `outputs/eval/metrics.json`).*

| Artefacto | Ruta |
|---|---|
| Métricas completas | `outputs/eval/metrics.json`, `outputs/eval/report.md` |
| Checkpoint y configuración | `outputs/train/baseline-a/best.pt`, `config.yaml` |
| Curvas de score | `outputs/exp1/score_curves.csv`, `outputs/exp-supervised/score_curves_supervised.csv` |
| Hojas de contacto | `outputs/exp1/inspection/*.png` |
| Pruebas automatizadas | 30 tests (`pytest`) |

---

## 7. Limitaciones declaradas

1. **n = 6 videos de una sola cámara**; un único negativo. No hay base para
   afirmar precisión en producción.
2. **Umbrales provisionales** (0.6/0.4) heredados del zero-shot, no calibrados
   en este dominio.
3. **Dominio distinto**: entrenamiento en fotos alpinas austríacas; evaluación
   en webcam andina. El *domain shift* es parte del objeto de estudio.
4. **Distractores parcialmente urbanos**: 205 imágenes de niebla provienen de
   una cámara urbana (Pardubice); sirven para aprender "velo blanco", no para
   calibrar escenas de montaña.
5. **Anotación de un único anotador** (el tesista), sin doble revisión todavía.

---

## 8. Siguiente paso propuesto

1. **Cabeza temporal (Baseline B)**: ya implementada (GRU sobre features
   congelados, clips de 4 s, `ambiguous` excluido). Objetivo: distinguir el polvo
   que crece y se disipa de una nube estática.
2. **Cabeza multi-clase**: código listo; requiere reentrenar con
   avalancha/nube/niebla/ventisca/montaña para atacar el falso positivo del
   `video_005`.
3. **Ampliar videos propios** a 20–30 eventos (solicitud a INAIGEM redactada).
4. **Calibración de umbrales** con las curvas ya generadas, manteniendo el
   conjunto de prueba separado por video.
