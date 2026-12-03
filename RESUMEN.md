# Resumen en lenguaje simple

**Para qué sirve este archivo:** entender en 3 minutos qué hicimos, qué salió bien y qué
no, sin términos técnicos. El informe formal está en `REPORTE.md`.

---

## La idea, en una frase

Construimos un programa que **mira un video de una cámara de montaña y avisa si hay una
avalancha y en qué segundos ocurre**. Como un vigilante automático que nunca parpadea.

![Explicación visual](docs/figs/fig_explicacion.png)

*Figura 1. Arriba: qué construimos, qué aprendió y dónde falla. Abajo: el mismo modelo
frente a un video con avalancha y frente a uno sin avalancha. En ambos se queda por encima
del umbral: por eso se equivoca.*

---

## Cómo le enseñamos

Le mostramos **4090 fotos que expertos ya habían marcado** diciendo "aquí hay avalancha" o
"aquí no hay nada". De tanto verlas, el programa aprende qué aspecto tiene una avalancha.
Eso es lo que tu tesis llama *transfer learning*: no enseña desde cero, sino que parte de
un modelo que ya sabe ver imágenes y lo especializa en este problema.

**Resultado de ese aprendizaje:** en fotos nuevas que nunca vio, acierta alrededor de
**8 de cada 10**. Eso es real y es defendible.

---

## Cómo decide cuándo empieza y cuándo termina

El sistema usa **dos umbrales**, no uno:

- **Empieza** cuando la línea sube de **0.6**.
- **Termina** cuando la línea baja de **0.4**.

Se usan dos valores distintos para que un parpadeo de un segundo no abra y cierre
eventos a cada rato.

![Cómo se forma el intervalo](docs/figs/fig_como_se_forma_intervalo.png)

*Figura 2. Arriba, cómo debería comportarse la señal: sube solo durante el evento y baja
después. Abajo, lo que hace hoy con `video_002`: la línea nunca baja de 0.4, así que el
evento no se cierra nunca y se reporta hasta el final del video. El panel de arriba es
esquemático; el de abajo son datos reales.*

**Por qué pasa esto:** el modelo mira fotos sueltas. Para él, una nube de nieve quieta se
parece tanto a una avalancha como una nube en movimiento; de hecho, en `video_005` (sin
evento) puntúa **más alto** (0.62–0.70) que en `video_001`, donde sí hay una avalancha
pequeña (0.60–0.65). No está midiendo movimiento: está midiendo "cantidad de masa blanca".

---

## Qué pasó con tus 6 videos

| Lo que queremos | Antes (zero-shot) | v2 congelado | v3 fine-tuning | v4 multi-clase |
|---|---|---|---|---|
| Encontrar videos con avalancha | 2 de 5 | 5 de 5 | 3 de 5 | 4 de 5 |
| Callarse en el video sin avalancha | sí | **no** | **no** | **sí** |
| Marcar el tramo exacto | impreciso | peor | peor | algo mejor |

**La versión 4 es la primera que cumple tu criterio:** en `video_005` (nubosidad sin
evento) la línea se queda por debajo del umbral y no suena la alarma. Además el error al
marcar el final bajó de 31 s a 11.7 s.

**El costo:** `video_002`, la avalancha más evidente, ahora se declara "sin avalancha"
(0.05). El modelo confunde la nube de polvo en movimiento con niebla, porque la clase
"avalancha" está representada sobre todo por fotos quietas y no por video.

Ese es el estado real: ya no grita siempre, pero todavía no distingue bien la clase que
importa. Y ya sabemos exactamente qué dato falta para arreglarlo.

---

## Por qué se equivoca (dos razones concretas)

1. **Aprendió en otro lugar.** Las 4090 fotos son de montañas de Austria, de día y con
   cielo despejado. Tus videos son de una webcam andina, con nubes y otra luz. Es como
   aprender a manejar en una ciudad y luego hacerlo en una trocha.
2. **Mira fotos sueltas, no movimiento.** Para el programa, una nube de nieve cayendo y una
   nube quieta se ven **igual**. Sin ver la secuencia no puede saber si algo se mueve, y
   una avalancha es precisamente movimiento.

---

## Qué falta para que funcione

| Falta | Por qué | Estado |
|---|---|---|
| Más videos negativos de tu cámara | para que aprenda que la nubosidad andina no es avalancha | necesito videos tuyos |
| Enseñarle a distinguir nubosidad | que aprenda "nube", "niebla", "ventisca" como categorías aparte | código listo, falta entrenar |
| Que mire movimiento, no fotos | para separar polvo que cae de nube quieta | código listo, falta entrenar |
| Ajustar el umbral de aviso | hoy está en un valor heredado, sin calibrar | se hace con los datos anteriores |

**Traducción honesta:** el sistema ya funciona de principio a fin y aprende, pero
**todavía no sirve para vigilar una montaña de verdad**. No es un problema de ideas ni de
programación: es falta de ejemplos del lugar correcto.

---

## Qué necesito de ti (cosas cortas)

1. **Anotar 3 videos** nuevos que descargamos: solo decir en qué segundo empieza y termina
   la avalancha (unos 10 minutos).
2. **Enviar 3 correos** que ya están escritos: a INAIGEM, a los autores de DRAD y a la
   universidad de York. Son para conseguir más videos.
3. **Conseguir 10–20 videos más** de tu colega o de INAIGEM, con sus tiempos anotados.

Con eso el siguiente experimento sí puede demostrar una mejora de verdad.

---

## Glosario mínimo

| Término | Qué significa en simple |
|---|---|
| **Transfer learning** | Aprovechar un modelo que ya sabe ver imágenes y especializarlo en avalanchas, en vez de empezar de cero. |
| **Zero-shot** | El modelo no estudió avalanchas; solo compara la imagen con una frase de texto. Es el "antes". |
| **Recall (exhaustividad)** | De todas las avalanchas que existen, cuántas encontró. |
| **Precisión** | De todas las veces que dijo "avalancha", cuántas eran verdad. |
| **F1** | El equilibrio entre las dos anteriores, en un solo número. |
| **IoU** | Qué tanto se parece el tramo que marcó al tramo real. 1 = perfecto, 0 = nada. |
| **Umbral** | La nota mínima para decidir "esto es avalancha". Si se baja, avisa más pero se equivoca más. |

---

## Dónde está todo

| Qué | Dónde |
|---|---|
| Informe formal, ordenado por objetivos de la tesis | `REPORTE.md` |
| Objetivos citados textualmente | `docs/tesis_objetivos.md` |
| Figuras | `docs/figs/` |
| Números completos | `outputs/eval/metrics.json` |
| Estrategia y siguientes pasos | `docs/ESTRATEGIAS.md` |

*Todos los números de este resumen salen de ejecuciones reales guardadas en el
repositorio. Ninguno es estimado ni inventado.*
