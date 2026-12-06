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
