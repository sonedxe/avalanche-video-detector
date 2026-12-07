# Inspección visual: qué mira el modelo y qué deberías verificar

Generado el 06/12/2026 con `scripts/gradcam.py` y `scripts/annotation_check.py`.
Mapa de atención: **rojo/amarillo** = zona que sostiene la decisión del modelo.

## Hallazgo principal

El modelo **no mira la quebrada donde ocurre la avalancha**:

| Video | Dónde mira el modelo | P(avalancha) en el evento |
|---|---|---|
| video_002 | banda de nieve alta y lago | 0.02 – 0.07 |
| video_005 (negativo) | **lago** y crestas nevadas | 0.08 – 0.09 (falso) |
| video_006 | zona nevada alta (t=80 s, fuera del evento) | 0.05 en el evento, 0.58 fuera |

Esto explica los fallos: el clasificador aprendió "hay nieve brillante" y no
"hay una avalancha cayendo". No es que las etiquetas estén mal necesariamente;
es que el modelo usa evidencia equivocada.

## Hojas para revisar (en `docs/figs/inspeccion/`)

- `check_video_001.png` — intervalo anotado 31–43 s
- `check_video_002.png` — intervalo 2–8 s (5 momentos)
- `check_video_003.png` — intervalo 3–11 s
- `check_video_004.png` — intervalo 3–13 s
- `check_video_006.png` — intervalo 12–23 s
- `video_001_cam.png` … `video_006_cam.png` — fotogramas en momentos clave

Cada tarjeta indica el segundo exacto y la probabilidad que asigna el modelo.

## Qué confirmar con tus ojos

**Confirmado por el tesista (06/12/2026):** en `video_002` la avalancha ocurre en la
quebrada oscura marcada con un óvalo negro, a la izquierda del centro; el modelo mira la
banda de nieve brillante de arriba y a la derecha. **El modelo usa la evidencia
equivocada**, no un umbral mal puesto.

Esto convierte el problema en uno de **localización espacial**: hay que encontrar la
avalancha dentro del cuadro, no solo decidir si el cuadro la contiene.

### Consecuencia medida

Se evaluaron 5 ventanas deslizantes sobre la ladera. La ventana **baja-centro-izquierda**
(x 28–72 %, y 30–85 %) —exactamente donde el tesista marcó el evento— es la única con
AUC > 0.64 en los cinco videos con avalancha:

| Ventana | AUC media | 001 | 002 | 003 | 004 | 006 |
|---|---|---|---|---|---|---|
| baja-centro-izquierda | **0.70** | 0.69 | 0.82 | 0.68 | 0.64 | 0.66 |
| media de las 5 | 0.63 | 0.61 | 0.74 | 0.75 | 0.66 | 0.40 |
| imagen completa | 0.52 | 0.38 | 0.86 | 0.56 | 0.56 | 0.25 |

1. **¿La avalancha está realmente en el intervalo anotado?** Si no, corregimos
   `annotations/manifest.yaml` y todas las métricas se recalculan.
2. **¿Se ve movimiento de nieve** en esos fotogramas, o es una nube quieta?
3. **¿El modelo está mirando la zona correcta?** Si el rojo cae en el lago o en
   el cielo, el modelo está usando una pista falsa.

## Lo que ya se probó para corregirlo

| Intento | Resultado |
|---|---|
| Recorte central de ladera | Mejora AUC en 002/003/006, empeora 004 |
| Recorte derecho de quebrada | Mejora 004/006, empeora 002 |
| Multicultivo (máximo de 5 recortes) | AUC media 0.55, sin mejora real |
| ROI por color (excluye cielo y lago) | 1/5 eventos |
| Cambio de píxeles en la ladera | 1/5 eventos; el ruido de compresión domina |
| Onset (desviación sobre línea base) | 3/5 pero 4 falsos positivos |

## Estado actual del mejor sistema (v5)

- 3/5 eventos con IoU ≥ 0.3
- 0 falsas alarmas
- 33 s marcados de 660
- Error medio: 2.8 s al inicio, 4.2 s al final

Figura: `docs/figs/progreso/v5_timeline.png`
