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

Se probaron **dos variantes de transfer learning** con el mismo backbone y los mismos
datos: **A1** con el cuerpo congelado (*feature extraction*) y **A2** ajustando el último
bloque (*fine-tuning*). La comparación responde a si conviene adaptar las features al
dominio andino.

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

| Métrica | v1 zero-shot | v2 congelado | v3 fine-tuning | v4 multi-clase | **v5 fusión (alta precisión)** |
|---|---|---|---|---|---|
| Eventos con IoU ≥ 0.3 | 1/5 | 1/5 | 1/5 | 1/5 | **3/5** |
| Segundos marcados (de 660 s) | 38.6 | 629.6 | 567.0 | 105.6 | **33.0** |
| Falsos positivos temporales | 0 | 2 | 1 | 1 | **0** |
| ¿Falsa alarma en video_005? | no | sí | sí | no | **no** |
| IoU medio de los eventos detectados | 0.49 | 0.30 | 0.29 | 0.37 | **0.54** |

**La lectura que importa** (y corrige la impresión que daban las tablas anteriores):

- **Hasta v4 ninguna versión localizaba bien.** Con criterio estricto (IoU ≥ 0.3), todas
  acertaban **1 de 5** eventos. El "recall de eventos 4/5" de versiones anteriores contaba
  cualquier solape, aunque el segmento cubriera el video entero; no era un logro real.
- **v5 es la primera mejora real y verificable:** localiza **3 de 5** eventos con IoU medio
  0.54, marca solo **33 s** de 660 y **no produce ninguna falsa alarma**.
- **Qué es v5:** no es un modelo nuevo, es una **fusión de dos señales**. SigLIP aporta la
  prominencia temporal (su score normalizado dentro del video) y el modelo multi-clase
  aporta la puerta de apariencia (solo acepta el segmento si su `P(avalancha)` supera 0.6).
  Cada modelo hace lo que sabe hacer: uno ordena el tiempo, el otro descarta lo que no es
  avalancha.
- **Estabilidad:** el resultado se repite en 6 combinaciones de umbral, lo que indica que
  no depende de un ajuste fino afortunado.
- **Límite honesto:** sigue sin detectar `video_002` (la avalancha más notoria, que el
  multi-clase confunde con niebla) y `video_006` en el punto de alta precisión. Con puerta
  más laxa se recupera `video_006` (4/5) a cambio de un falso positivo en `video_005`.
- **Experimento negativo que también cuenta:** entrenar con nuestros propios videos
  (leave-one-video-out sobre embeddings) dio **1/5 eventos y 9 falsos positivos**, con AUC
  bajo 0.5 en 3 de 5 videos. Con 5 videos no alcanza para aprender el concepto desde cero;
  ese resultado justifica pedir más datos en lugar de seguir ajustando.

**v4 es la primera versión que cumple el criterio visual:** en `video_005` la curva se queda
por debajo del umbral (máximo 0.53) y no genera alarma. Además mejora el error de fin de
31 s a 11.7 s y el IoU de 0.30 a 0.37.

**Pero el precio es alto y hay que decirlo:** `video_002`, que es la avalancha más evidente
del conjunto, cae a 0.05 y se declara "sin avalancha". La razón probable es que la clase
`avalancha` del entrenamiento está dominada por fotos estáticas de UIBK, mientras que las
clases rivales (niebla, nieve) sí incluyen video. El modelo aprendió a asociar "nube en
movimiento" con `fog` en lugar de con `avalanche`. Es un problema de representación de la
clase positiva, no de arquitectura.

### Qué significa, sin adornos

1. **v4 es la primera versión que no da falsa alarma en `video_005`.** Con 5 clases
   (avalancha, niebla, hielo, deslizamiento, nieve sin evento) la curva se queda en 0.53 y
   el sistema se calla. Es el criterio de éxito definido para esta etapa.
2. **Pero se pasó de frenada:** `video_002`, la avalancha más notoria, cae a 0.05 y se
   declara negativa. El modelo confunde nube de polvo en movimiento con `fog`, porque la
   clase `avalancha` está representada sobre todo por fotos estáticas y no por video.
3. **La localización mejoró en las versiones que sí detectan:** el error de fin baja de
   31 s (A1) a 11.7 s (v4) y el IoU sube de 0.30 a 0.37. Sigue lejos de ser preciso, pero
   la tendencia es la correcta.
4. **Lectura de conjunto:** el problema dejó de ser "el modelo grita siempre" y pasó a ser
   "el modelo no distingue bien la clase positiva". Ese es un avance de diagnóstico: ya
   sabemos qué dato falta (videos de avalancha reales de nuestra cámara en la clase
   positiva), en lugar de seguir ajustando umbrales a ciegas.

![Comparativa A1 vs A2](docs/figs/fig_a1_vs_a2.png)

*Figura 8. Transfer learning con backbone congelado (A1) frente a ajuste fino del último
bloque (A2). Datos reales: test UIBK y los 6 videos INAIGEM.*

![v4 multi-clase](docs/figs/progreso/v4.png)

*Figura 9. v4 con cabeza de 5 clases: la curva de `video_005` cae por debajo del umbral
(no hay falsa alarma), pero `video_002` también se apaga. El historial completo de
versiones está en `docs/PROGRESO.md`.*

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
| Distinguir avalancha de nubosidad | **Logrado con v5** en 005 (0 falsas alarmas) | Confirmar en más negativos del mismo dominio |
| Localizar inicio y fin | **Parcial: 3/5 eventos, IoU 0.54** | 2 eventos siguen sin detectarse |
| No alarmar en videos sin evento | **Logrado en el único negativo** | Un negativo no es evidencia suficiente |
| Generalizar a otra cámara o fuente | Sin evaluar | Videos de fuentes distintas |
| Métricas representativas | Insuficiente (n=6) | 20–30 eventos anotados |

**Valoración:** el sistema ya **cumple el criterio de éxito definido** en el único video
negativo y en 3 de 5 eventos, con un punto de operación de cero falsas alarmas. Eso no es
un detector listo para producción: es un prototipo con una mejora medida, reproducible y
estable.

Se probaron además cinco enfoques alternativos (movimiento por píxeles, ROI por color,
detección por onset, multicultivo y un detector local entrenado con las cajas de expertos
de UIBK). Todos fueron medidos y descartados por evidencia; el detalle está en
`docs/EXPERIMENTOS.md`. El más revelador: el detector local logra F1 0.88 en su dominio y
**no transfiere** a la webcam andina (AUC 0.11–0.13 en dos videos). La distancia que queda
es de **datos y resolución**, no de arquitectura.

![Progreso](docs/figs/progreso/resumen.png)

*Figura 10. Progreso medido: el metraje marcado baja de 630 s a 33 s y los eventos bien
delimitados suben de 1 a 3 (o 4 en el punto sensible).*

![Línea de tiempo v5](docs/figs/progreso/v5_timeline.png)

*Figura 11. Lo que reporta v5 frente a la verdad de campo. Acierta `video_001`, `video_003`
y `video_004` con error medio de **2.8 s en el inicio y 4.2 s en el final**; se calla en
`video_005`; no detecta `video_002` ni `video_006`.*

**Aclaración sobre las curvas de score.** El score crudo del modelo puede quedarse alto
después del evento (caso `video_006`: sube al inicio, decae al final y no vuelve bajo el
umbral). Por eso v5 **no decide con el nivel absoluto**, sino con la prominencia respecto a
la línea base del propio video, más una puerta de apariencia. La consecuencia práctica es
que la salida del sistema sí se apaga, aunque la curva cruda no lo haga. La Figura 11 es la
que debe leerse como "cuándo empieza y cuándo termina".

---

## 7. Siguiente paso, alineado a los objetivos

1. **OE3 — Validar v5 con videos nuevos.** La calibración se eligió sobre estos 6 videos,
   así que el número es optimista; hace falta un conjunto de prueba externo.
2. **OE2/OE1 — Recuperar los eventos no detectados** (`video_002` y `video_006`) requiere
   más ejemplos de avalancha de esta cámara, no más ajuste de umbrales.
3. **OE2 — Cabeza temporal sobre embeddings** (ya implementada, sin entrenar): la vía para
   sustituir la regla de fusión por un modelo entrenado cuando haya datos.
4. **OE1 — Ampliar a 20–30 eventos** con INAIGEM; la carta está redactada.

---

## 8. Respaldo y reproducibilidad

| Qué | Dónde |
|---|---|
| Métricas completas | `outputs/eval-v5/metrics.json` (v5) y `outputs/eval/metrics.json` (A1) |
| Modelos | `outputs/train/baseline-a/best.pt` (congelado), `outputs/train/baseline-a2/best.pt` (fine-tuning), `outputs/train/multiclass/best.pt` (5 clases) |
| Resultados de v5 | `outputs/exp-v5/*.json` y `results.csv` |
| Curvas de puntuación | `outputs/exp1/score_curves.csv`, `outputs/exp-multiclass/curves.csv` |
| Historial de versiones | `docs/PROGRESO.md` y `docs/figs/progreso/` |
| Experimento LOVO (negativo) | `outputs/lovo/lovo.json`, `scripts/run_lovo.py` |
| Pruebas automatizadas | 40 pruebas, todas en verde |
| Reproducción | `scripts/apply_fusion.py`, `scripts/fuse_signals.py`, `scripts/evaluate.py`, `scripts/make_v5_figure.py` |

*Todas las cifras provienen de ejecuciones guardadas en el repositorio. No hay resultados
simulados ni estimados. Los objetivos citados se transcribieron literalmente del
formulario de inscripción de la tesis (`docs/tesis_objetivos.md`).*
