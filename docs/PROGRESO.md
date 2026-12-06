# Progreso del detector — historial de versiones

Cada versión conserva su figura y sus métricas. El criterio de éxito es
**una curva baja en todo el video y un pico solo donde hay evento**, incluido
silencio total en `video_005` (sin avalancha).

Dos métricas evitan autoengaño: **segundos marcados** (cuánto footage declara
avalancha; menos es mejor) y **eventos estrictos** (IoU ≥ 0.3, localización real, 
no solo solape).

| Versión | Fecha | Qué cambió | F1 video | Eventos (estricto) | Segundos marcados | FP temporales | Figura |
|---|---|---|---|---|---|---|---|
| **v1** | 2026-12-06 | SigLIP zero-shot (referencia) | 0.571 | 1/5 | 38.6 s | 0 | [ver](figs/progreso/v1.png) |
| **v2** | 2026-12-06 | A1 ResNet50 congelado | 0.909 | 1/5 | 629.6 s | 2 | [ver](figs/progreso/v2.png) |
| **v3** | 2026-12-06 | A2 fine-tuning de layer4 | 0.667 | 1/5 | 567.0 s | 1 | [ver](figs/progreso/v3.png) |
| **v4** | 2026-12-06 | Multi-clase 5 clases | 0.889 | 1/5 | 105.6 s | 1 | [ver](figs/progreso/v4.png) |
| **v5** | 2026-12-06 | Fusion SigLIP + multi-clase (alta precision) | 0.75 | 3/5 | 33.0 s | 0 | [ver](figs/progreso/v5.png) |
| **v5s** | 2026-12-06 | Fusion (alta sensibilidad) | 0.8 | 4/5 | 77.0 s | 1 | [ver](figs/progreso/v5s.png) |

## Notas por versión

### v1 — SigLIP zero-shot (referencia)

- Sin entrenamiento. Marca poco (95 s) pero solo acierta 1 evento de 5.

![v1](figs/progreso/v1.png)

### v2 — A1 ResNet50 congelado

- Marca 630 de 660 s: practicamente todo el footage. Su F1 0.909 es el de la regla 'siempre avalancha'.

![v2](figs/progreso/v2.png)

### v3 — A2 fine-tuning de layer4

- Marca 567 s: sigue gritando, pero omitiendo video_001 y video_003.

![v3](figs/progreso/v3.png)

### v4 — Multi-clase 5 clases

- Primera mejora real de especificidad: marca 105 s en vez de 630, y calla en video_005. Coste: omite video_002.

![v4](figs/progreso/v4.png)

### v5 — Fusion SigLIP + multi-clase (alta precision)

- PRIMERA mejora real: 3/5 eventos con IoU>=0.3, 0 falsos positivos, 33 s marcados (antes 630 s). Sigue sin detectar video_002 ni video_006; la fusion no es un modelo entrenado, es una regla sobre dos senales.

![v5](figs/progreso/v5.png)

### v5s — Fusion (alta sensibilidad)

- Mismo sistema con puerta mas laxa: 4/5 eventos, pero 1 falso positivo (video_005, 142-165 s). El compromiso precision/recall es explicito y medido.

![v5s](figs/progreso/v5s.png)
