# Progreso del detector — historial de versiones

Cada versión conserva su figura y sus métricas. El criterio de éxito es
**una curva baja en todo el video y un pico solo donde hay evento**, incluido
silencio total en `video_005` (sin avalancha).

| Versión | Fecha | Qué cambió | F1 video | Recall eventos | IoU | FP temporales | Figura |
|---|---|---|---|---|---|---|---|
| **v1** | 2026-12-02 | SigLIP zero-shot (referencia) | 0.571 | 0.2 | 0.487 | 0 | [ver](figs/progreso/v1.png) |
| **v2** | 2026-12-02 | A1 ResNet50 congelado | 0.909 | 0.8 | 0.296 | 2 | [ver](figs/progreso/v2.png) |
| **v3** | 2026-12-02 | A2 fine-tuning de layer4 | 0.667 | 0.6 | 0.287 | 1 | [ver](figs/progreso/v3.png) |
| **v4** | 2026-12-02 | Multi-clase 5 clases (avalancha/niebla/hielo/deslizamiento/nieve) | 0.889 | 0.6 | 0.374 | 1 | [ver](figs/progreso/v4.png) |

## Notas por versión

### v1 — SigLIP zero-shot (referencia)

- Sin entrenamiento. Casi nunca supera 0.6: encuentra 1 de 5 eventos. Punto de partida, no detector.

![v1](figs/progreso/v1.png)

### v2 — A1 ResNet50 congelado

- Feature extraction. Se queda sobre 0.6 en todo el video, incluido video_005 (sin evento): F1 0.909 igual al de decir siempre si.

![v2](figs/progreso/v2.png)

### v3 — A2 fine-tuning de layer4

- Empieza a decir 'no' (baja FPs de 2 a 1) pero omite video_001 y video_003. Sigue marcando video_005. Mejor en fotos (0.837) que en webcam.

![v3](figs/progreso/v3.png)

### v4 — Multi-clase 5 clases (avalancha/niebla/hielo/deslizamiento/nieve)

- PRIMERA version que calla en video_005 (sin falsa alarma) y precision de video 1.00. Coste: omite video_002 (avalancha evidente) y descoloca video_006. Gana especificidad, pierde sensibilidad.

![v4](figs/progreso/v4.png)
