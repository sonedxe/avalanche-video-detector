# Reporte de avance — Detección de avalanchas en video

**Tesista:** Edson Gutierrez · **Universidad:** UNMSM · **Fecha:** 25 de noviembre de 2026

**Tesis:** *Diseño y desarrollo de un modelo de aprendizaje profundo para la detección de
avalanchas en secuencias de vídeo mediante transfer learning*

**Fuente de los objetivos:** `Formulario_Inscripcion_…pdf` (transcripción literal en
`docs/tesis_objetivos.md`).

---

## 1. Qué se está evaluando (objetivo de la tesis)

El objetivo general del proyecto es:

> Diseñar y desarrollar un modelo de aprendizaje profundo especializado para la detección
> de avalanchas en secuencias de vídeo mediante transfer learning, evaluando su desempeño
> en la identificación de eventos y su capacidad para reducir falsas alarmas.

De ahí se derivan cuatro objetivos específicos, y este informe se ordena según ellos:

| OE | Enunciado resumido | Estado |
|---|---|---|
| **OE1** | Identificar y preparar datos, con criterios de anotación y división sin fuga | **Cumplido en lo disponible**, limitado por la escasez de videos |
| **OE2** | Desarrollar el modelo con transfer learning e incorporar información temporal | **Parcial**: línea base entrenada; parte temporal implementada pero sin entrenar |
| **OE3** | Evaluar con métricas de eventos y falsas alarmas, comparando con referencias | **Parcial**: evaluación implementada y ejecutada; muestra insuficiente |
| **OE4** | Analizar robustez y limitaciones frente a falsas detecciones | **En curso**: ya se identificó y midió un falso positivo concreto |

La tesis no afirma de antemano que el transfer learning vaya a funcionar: el propio
documento indica que la mejora *"deberá ser demostrada mediante los experimentos"*.
Este informe reporta exactamente eso, incluido lo que **no** salió.

---

## 2. OE1 — Datos: qué se consiguió y con qué límites

| Bloque | Cantidad | Procedencia y licencia |
|---|---|---|
| Fotos de avalancha etiquetadas por expertos | 4090 fotos + 7228 regiones | UIBK (Universidad de Innsbruck), Apache 2.0 |
| Videos propios anotados | 6 videos, 5 con evento | INAIGEM, uso académico |
| Videos positivos externos | 3 videos (221 s) | Wikimedia Commons, CC / dominio público |
| Escenas negativas difíciles | 214 fotos (niebla, nubes, ventisca) | Zenodo CC-BY, Wikimedia CC |
| Timelapse negativo | 36 fotogramas de 5 cámaras alpinas | UFS Schneefernerhaus |

![Composición del dataset](docs/figs/fig_dataset.png)

*Figura 1. Composición del conjunto actual, en escala logarítmica.*

**Hallazgo que afecta directamente al OE1:** se revisaron repositorios públicos
(Hugging Face, Zenodo, EnviDat, Kaggle, repositorios universitarios) y **no existe un
dataset público de video con los segundos de inicio y fin de cada avalancha**. Hay fotos
etiquetadas y videos sueltos, pero no la anotación temporal que exige el objetivo. Por eso
se definió un protocolo de anotación propio (`annotations/protocol.md`) con campos de
intervalo y de tramo ambiguo, y los 6 videos se anotaron manualmente.

**Limitación declarada:** 6 videos de una sola cámara y un solo anotador. Es suficiente
para comprobar que el sistema funciona, no para afirmar precisión operativa.

---

## 3. OE2 — Modelo: línea base entrenada y parte temporal preparada

La arquitectura se fijó una sola vez para toda la tesis: **ResNet50 preentrenado en
ImageNet con el cuerpo congelado y una cabeza entrenable**. SigLIP se conserva únicamente
como referencia zero-shot, porque su ajuste es contrastivo imagen-texto y resulta
desproporcionado para 4090 fotos con pocos negativos.

![Pipeline](docs/figs/fig_pipeline.png)

*Figura 2. Flujo implementado: video → muestreo a 1 FPS → puntuación → umbrales con
histéresis → refinamiento a 5 FPS → intervalos.*

Entrenamiento ejecutado (3071 fotos para entrenar, 541 para validar):

![Captura del entrenamiento](docs/figs/evidencia_entrenamiento.png)

*Figura 3. Captura real de la ejecución: 12 épocas en GPU, parada temprana.*

![Curvas de entrenamiento](docs/figs/fig_training.png)

*Figura 4. Las mismas cifras como curva: el F1 de validación pasa de 0.34 a 0.76.*

**Qué significa.** El clasificador aprende: en la primera época detectaba el 21 % de las
avalanchas y en la octava el 69 %, manteniendo precisión de 0.85. Sobre 478 fotos que
nunca vio, el F1 es **0.803**. Ese resultado es válido **para fotos alpinas**.

La incorporación de información temporal (segunda parte del OE2) está implementada como
cabeza recurrente sobre clips de 4 segundos, con exclusión explícita de los tramos
ambiguos y división por video completo. **Aún no está entrenada**, por lo que todavía no
hay evidencia a favor ni en contra de esa parte del objetivo.

---

## 4. OE3 — Evaluación: qué dicen los números

Se compararon los dos modelos con el mismo pipeline y los mismos umbrales, sobre los
6 videos anotados.

![Captura de la inferencia](docs/figs/evidencia_inferencia.png)

*Figura 5. Captura real: los 6 videos procesados y el CSV consolidado.*

![Scores por video](docs/figs/fig_scores.png)

*Figura 6. Puntuación segundo a segundo. Verde = intervalo real, naranja = tramo ambiguo,
gris = SigLIP zero-shot, azul = modelo supervisado, línea roja = umbral 0.6.*

![Líneas de tiempo](docs/figs/fig_timeline.png)

*Figura 7. Arriba el intervalo anotado; abajo el intervalo que predice el modelo.*

### Resultados

| Métrica | SigLIP zero-shot | ResNet50 supervisado | Regla trivial "siempre avalancha" |
|---|---|---|---|
| Recall de video | 0.40 | 1.00 | 1.00 |
| Precisión de video | 1.00 | 0.83 | 0.83 |
| F1 de video | 0.57 | 0.91 | 0.91 |
| Eventos localizados | 1 de 5 | 4 de 5 | 5 de 5 (todo el video) |
| IoU medio | 0.49 | 0.30 | ≈0.3 |
| Error medio en el inicio | 5.9 s | 9.0 s | — |
| Error medio en el final | 5.7 s | 31.0 s | — |

### Qué significa, sin adornos

1. **La comparación con la regla trivial es la clave.** Como 5 de los 6 videos contienen
   avalancha, un sistema que responda siempre "sí" obtiene exactamente F1 0.91. El modelo
   supervisado obtiene **el mismo valor**, así que en esta muestra **no demuestra haber
   aprendido a distinguir**: se volvió permisivo.
2. **La localización empeora.** El error medio en el final pasa de 5.7 s a 31 s porque
   predice segmentos que cubren el video entero. El único caso bien delimitado del
   zero-shot (`video_006`) se pierde.
3. **Hay una mejora real, pero es parcial.** El zero-shot solo encontraba 1 de 5 eventos;
   el supervisado encuentra 4 de 5. Es un avance en sensibilidad, logrado a costa de
   precisión, que es justamente el compromiso que el OE3 pide medir.
4. **El falso positivo está identificado.** `video_005` (410 s de nubosidad sin evento
   visible) se marca completo como avalancha. Ese caso es el objeto directo del OE4.

---

## 5. OE4 — Robustez y falsas alarmas: primera evidencia

![Métricas comparadas](docs/figs/fig_metrics.png)

*Figura 8. Comparación de las métricas principales.*

La evidencia disponible permite afirmar tres cosas concretas sobre robustez:

- **El modelo responde a "masa blanca" más que a "avalancha".** Se ve en la figura 6: la
  curva azul permanece sobre 0.6 incluso en el video sin evento.
- **La causa es doble y verificable.** Primero, cambio de dominio: entrenamiento en fotos
  alpinas diurnas, evaluación en una webcam andina. Segundo, ausencia de contexto: al
  puntuar fotogramas aislados no puede distinguir una nube que crece de una nube estática.
- **Existe una estrategia definida para atacarlo**, ya documentada y parcialmente
  implementada: entrenar con negativos estructurados (nube, niebla, ventisca, montaña
  despejada) y añadir la cabeza temporal.

Lo que **no** puede afirmarse todavía: que el modelo sea robusto. Solo se ha medido un
negativo difícil y con una única cámara.

---

## 6. ¿Qué tan lejos estamos de que funcione?

| Requisito para un detector útil | Estado | Qué falta |
|---|---|---|
| Distinguir avalancha de nubosidad | No logrado | Negativos del mismo dominio y cabeza multi-clase |
| Localizar inicio y fin | Parcial (4/5 eventos, bordes malos) | Modelo temporal entrenado |
| No alarmar en videos sin evento | Falla (video_005) | Calibración de umbrales y más negativos |
| Generalizar a otra cámara o fuente | Sin evaluar | Videos de fuentes distintas |
| Métricas representativas | Insuficiente (n=6) | 20–30 eventos anotados |

**Valoración:** el sistema es un prototipo funcional con resultados medibles y
reproducibles, pero **no es todavía un detector utilizable**. La distancia no es de
arquitectura sino de datos y de calibración: faltan negativos del dominio real, una señal
de movimiento entrenada y umbrales ajustados con esos datos.

---

## 7. Siguiente paso, alineado a los objetivos

1. **OE2/OE4 — Cabeza multi-clase**: reentrenar con clases avalancha / nube / niebla /
   ventisca / montaña. El código está listo; busca que el modelo aprenda a descartar la
   nubosidad en lugar de solo reconocer avalanchas.
2. **OE2 — Entrenar la cabeza temporal** ya implementada, para distinguir el polvo que
   evoluciona de una nube estática.
3. **OE1 — Ampliar a 20–30 eventos** con la INAIGEM; la carta de solicitud está redactada.
4. **OE3 — Calibrar umbrales** con las curvas ya generadas, manteniendo el conjunto de
   prueba separado por video.

---

## 8. Respaldo y reproducibilidad

| Qué | Dónde |
|---|---|
| Métricas completas | `outputs/eval/metrics.json`, `outputs/eval/report.md` |
| Modelo entrenado | `outputs/train/baseline-a/best.pt` |
| Curvas de puntuación | `outputs/exp1/score_curves.csv`, `outputs/exp-supervised/score_curves_supervised.csv` |
| Frames revisados | `outputs/exp1/inspection/` |
| Pruebas automatizadas | 30 pruebas, todas en verde |
| Reproducción | `scripts/train_image_classifier.py`, `scripts/evaluate.py`, `scripts/make_report_figures.py` |

*Todas las cifras provienen de ejecuciones guardadas en el repositorio. No hay resultados
simulados ni estimados. Los objetivos citados se transcribieron literalmente del
formulario de inscripción de la tesis (`docs/tesis_objetivos.md`).*
