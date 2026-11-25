# Informe de avance â€” detecciÃ³n de avalanchas en video

**Fecha:** 25/11/2026 Â· **Autor:** Edson Gutierrez (UNMSM)
**Tesis:** *DiseÃ±o y desarrollo de un modelo de aprendizaje profundo para la detecciÃ³n de avalanchas en secuencias de vÃ­deo mediante transfer learning*

> **Nota de honestidad metodolÃ³gica.** Todo lo cuantificado aquÃ­ proviene de
> ejecuciones reales registradas en `outputs/` (JSON, CSV, logs). No hay
> resultados simulados ni cifras estimadas. La muestra es de **6 videos de una
> sola cÃ¡mara y 1 negativo**, por lo que los nÃºmeros son **preliminares y no
> generalizables**; se reportan como evidencia de funcionamiento, no como
> validaciÃ³n del detector.

---

## 1. Resumen ejecutivo

| Pregunta | Respuesta con evidencia |
|---|---|
| Â¿El sistema funciona de extremo a extremo? | **SÃ­**: video â†’ intervalos â†’ JSON + CSV, ejecutado sobre 6 videos. |
| Â¿El transfer learning mejora al zero-shot? | **SÃ­ en clasificaciÃ³n**: recall de video 0.40 â†’ 1.00; F1 video 0.57 â†’ 0.91. |
| Â¿Mejora la localizaciÃ³n temporal? | **No**: IoU 0.49 â†’ 0.30 y MAE de fin 5.7 s â†’ 31.0 s. Segmenta de mÃ¡s. |
| Â¿EstÃ¡ validado el detector? | **No.** n=6, una cÃ¡mara, umbrales provisionales. |

![Pipeline](docs/figs/fig_pipeline.png)

*Figura 1. Pipeline implementado y ejecutado.*

---

## 2. MetodologÃ­a aplicada

1. **Backbone fijado**: ResNet50 (timm, preentreno ImageNet) + cabeza. DecisiÃ³n
   tomada para toda la tesis; SigLIP queda como referencia zero-shot congelada.
2. **Entrenamiento**: solo cabeza (2049 parÃ¡metros entrenables), 15 Ã©pocas mÃ¡x.,
   early stopping por F1, `pos_weight` por desbalance, AMP en GPU.
3. **Datos**: UIBK (4090 fotos etiquetadas por expertos, Apache 2.0) con su
   split oficial train/test.
4. **EvaluaciÃ³n**: separada en dos niveles â€”video y eventoâ€” mÃ¡s IoU temporal y
   MAE de bordes, siguiendo el protocolo de la tesis.

---

## 3. Datos disponibles

![Dataset](docs/figs/fig_dataset.png)

*Figura 2. ComposiciÃ³n del dataset en bloque (escala logarÃ­tmica).*

| Bloque | Volumen | Licencia | Uso |
|---|---|---|---|
| UIBK fotos + boxes expertos | 4090 fotos / 7228 regiones | Apache 2.0 | Entrenamiento del backbone |
| Videos propios INAIGEM | 6 videos, 5 eventos anotados | AcadÃ©mico | EvaluaciÃ³n real |
| Videos positivos externos | 3 (221 s) | CC / dominio pÃºblico | Positivos complementarios |
| Distractores blancos | 214 fotos (niebla/nubes/ventisca) | CC-BY-4.0 / CC0 | Negativos estructurados |
| Timelapse negativo | 36 stills (5 cÃ¡maras) | Uso cientÃ­fico | Negativos de dominio alpino |

**Hallazgo bibliogrÃ¡fico verificado:** no existe dataset pÃºblico de *video* con
intervalos de avalancha anotados. Los conjuntos con clase `avalanche` son de
fotos (UIBK, Incidents) o de video con enlaces caÃ­dos (VIDI, Maryland).
Esto convierte nuestro conjunto anotado en aporte original.

---

## 4. Entrenamiento del clasificador de frames

![Entrenamiento](docs/figs/fig_training.png)

*Figura 3. Curvas reales de entrenamiento (12 Ã©pocas ejecutadas).*

- Mejor validaciÃ³n: **F1 = 0.762** (Ã©poca 8), precisiÃ³n 0.849, recall 0.692.
- Test oficial UIBK (held-out, no usado en entrenamiento): **F1 = 0.803**,
  precisiÃ³n 0.824, recall 0.784, exactitud 0.713 sobre 478 fotos.

El *recall* sube de 0.21 (Ã©poca 1) a 0.69 (Ã©poca 8): el modelo deja de ser
conservador. La brecha validaciÃ³nâ†’test es pequeÃ±a, seÃ±al de que el split es sano.

---

## 5. DetecciÃ³n sobre videos propios (INAIGEM)

![Scores](docs/figs/fig_scores.png)

*Figura 4. Score por segundo de ambos modelos. Verde = verdad de campo,
naranja = tramo ambiguo, lÃ­neas punteadas = umbrales 0.6 / 0.4.*

La figura muestra el problema central sin adornos: el modelo supervisado
mantiene su score **por encima de 0.6 durante casi todo el metraje**, incluso en
`video_005`, que no contiene avalancha visible. Con la histÃ©resis actual eso se
traduce en un Ãºnico segmento que cubre el video completo.

![Timeline](docs/figs/fig_timeline.png)

*Figura 5. Intervalos predichos frente a intervalos anotados.*

![MÃ©tricas](docs/figs/fig_metrics.png)

*Figura 6. ComparaciÃ³n de mÃ©tricas (misma configuraciÃ³n de pipeline).*

### Tabla detallada

| Video | Real | Predicho | Intervalo predicho | Evento hallado | IoU |
|---|---|---|---|---|---|
| video_001 | 31â€“43 s | avalancha | 0.00â€“48.00 | sÃ­ | 0.25 |
| video_002 | 2â€“8 s (20â€“38.5 ambiguo) | avalancha | 0.00â€“38.60 | sÃ­ | 0.16 |
| video_003 | 3â€“11 s | avalancha | 19.10â€“39.10 | **no** | â€” |
| video_004 | 3â€“13 s | avalancha | 0.00â€“15.00 | sÃ­ | 0.67 |
| video_005 | sin evento | avalancha | 0.00â€“410.60 | â€” | â€” |
| video_006 | 12â€“23 s | avalancha | 11.90â€“109.30 | sÃ­ | 0.11 |

### Lectura

- **ClasificaciÃ³n resuelta**: se detectan los 5 videos con avalancha (recall 1.00)
  frente a 2/5 del zero-shot. El coste es 1 falso positivo a nivel video (`video_005`).
- **LocalizaciÃ³n no resuelta**: 4/5 eventos solapados, pero con intervalos
  sobredimensionados; el MAE de fin (31 s) lo refleja. `video_003` (avalancha
  apenas visible) no se localiza.
- **Causa probable**: el clasificador fue entrenado con fotos alpinas diurnas y
  no ha visto nubosidad andina; responde a "presencia de masa blanca" sin
  contexto temporal. Es exactamente el fallo que la fase temporal debe corregir.

---

## 6. Artefactos reproducibles

![Terminal](docs/figs/fig_terminal.png)

*Figura 7. Salida real de consola, renderizada (log en
`outputs/train/baseline-a/console.log`; mÃ©tricas en `outputs/eval/metrics.json`).*

| Artefacto | Ruta |
|---|---|
| MÃ©tricas completas | `outputs/eval/metrics.json`, `outputs/eval/report.md` |
| Checkpoint y configuraciÃ³n | `outputs/train/baseline-a/best.pt`, `config.yaml` |
| Curvas de score | `outputs/exp1/score_curves.csv`, `outputs/exp-supervised/score_curves_supervised.csv` |
| Hojas de contacto | `outputs/exp1/inspection/*.png` |
| Pruebas automatizadas | 30 tests (`pytest`) |

---

## 7. Limitaciones declaradas

1. **n = 6 videos de una sola cÃ¡mara**; un Ãºnico negativo. No hay base para
   afirmar precisiÃ³n en producciÃ³n.
2. **Umbrales provisionales** (0.6/0.4) heredados del zero-shot, no calibrados
   en este dominio.
3. **Dominio distinto**: entrenamiento en fotos alpinas austrÃ­acas; evaluaciÃ³n
   en webcam andina. El *domain shift* es parte del objeto de estudio.
4. **Distractores parcialmente urbanos**: 205 imÃ¡genes de niebla provienen de
   una cÃ¡mara urbana (Pardubice); sirven para aprender "velo blanco", no para
   calibrar escenas de montaÃ±a.
5. **AnotaciÃ³n de un Ãºnico anotador** (el tesista), sin doble revisiÃ³n todavÃ­a.

---

## 8. Siguiente paso propuesto

1. **Cabeza temporal (Baseline B)**: ya implementada (GRU sobre features
   congelados, clips de 4 s, `ambiguous` excluido). Objetivo: distinguir el polvo
   que crece y se disipa de una nube estÃ¡tica.
2. **Cabeza multi-clase**: cÃ³digo listo; requiere reentrenar con
   avalancha/nube/niebla/ventisca/montaÃ±a para atacar el falso positivo del
   `video_005`.
3. **Ampliar videos propios** a 20â€“30 eventos (solicitud a INAIGEM redactada).
4. **CalibraciÃ³n de umbrales** con las curvas ya generadas, manteniendo el
   conjunto de prueba separado por video.

