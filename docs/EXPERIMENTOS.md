# Registro completo de experimentos (06/12/2026)

Todo lo probado, con su número. Se conserva para que la tesis documente tanto lo que
funcionó como lo que no. Protocolo común: 6 videos INAIGEM, 5 eventos anotados, 1 negativo
(`video_005`), métricas a nivel video y evento.

## Cuadro general

| # | Enfoque | Eventos IoU≥0.3 | Segundos marcados | Falsos positivos | AUC media |
|---|---|---|---|---|---|
| v1 | SigLIP zero-shot, umbral fijo | 1/5 | 39 s | 0 | 0.67 |
| v2 | ResNet50 congelado (UIBK) | 1/5 | 630 s | 2 | 0.53 |
| v3 | ResNet50 fine-tuning layer4 | 1/5 | 567 s | 1 | 0.61 |
| v4 | Multi-clase 5 clases (UIBK+VIDI) | 1/5 | 106 s | 1 | 0.57 |
| **v5** | **Fusión SigLIP + multi-clase** | **3/5** | **33 s** | **0** | — |
| v5s | Fusión, puerta laxa | 4/5 | 77 s | 1 | — |

Detalle de v5: error medio 2.8 s al inicio y 4.2 s al final en los eventos acertados.

## Enfoques explorados y descartados

| Enfoque | Qué se midió | Resultado | Motivo del descarte |
|---|---|---|---|
| Aprendizaje con nuestros videos (LOVO) | Regresión logística sobre embeddings, 6 folds | 1/5 eventos, 9 FP, AUC < 0.5 en 3/5 | 5 videos no bastan para aprender el concepto |
| Movimiento por píxeles | Energía de cambio estabilizada | Dentro del evento 0.0026 vs fuera 0.0030 | Sin señal a 640×360 con compresión |
| Detección por onset | Exceso sobre mediana móvil (61 s) | 3/5 eventos, 4 FP | Genera falsos en escenas ruidosas |
| ROI por color (excluye cielo/lago) | Cambio dentro de la máscara | 1/5 eventos | El cambio real está por debajo del ruido |
| Multicultivo (5 ventanas, máximo) | AUC por video | Media 0.55 | El máximo deja entrar falsos positivos |
| Ventana baja-centro-izquierda | AUC por video | **Media 0.70** (0.64–0.82) | Mejor ranking, pero 9 FP al localizar en 005 |
| Detector local entrenado con cajas UIBK | Recortes 160 px, ResNet18, test F1 0.88 | AUC 0.74 en 001 y 0.68 en 004; 0.11 en 002, 0.13 en 003; 0.97 en el lago de 005 | No transfiere: cambia el dominio (Alpes → Andes) y la escala |

## Hallazgos que explican los fallos

1. **El modelo mira la evidencia equivocada.** Grad-CAM en `video_002`: la atención cae en
   la banda de nieve alta y en el lago, no en la quebrada oscura donde el tesista marcó la
   avalancha. En `video_005` (negativo) la atención se concentra en el lago.
2. **La avalancha no aparece siempre en la misma zona.** Un ROI fijo central sirve para
   002/003; uno derecho para 004/006. Por eso las reglas espaciales simples fallan.
3. **Escala y resolución.** Las avalanchas lejanas ocupan pocos píxeles; a 640×360 con
   compresión agresiva, el cambio de píxeles no supera el ruido de codificación.
4. **Cambio de dominio severo.** Un detector entrenado con recortes alpinos de alta
   resolución logra F1 0.88 en su dominio y falla al aplicarlo a la webcam andina.

## Conclusión

Lo único que mejora de forma estable y con cero falsas alarmas es la **fusión de dos
señales débiles pero complementarias**: SigLIP aporta la prominencia temporal y el modelo
multi-clase aporta la puerta de apariencia. No es un detector entrenado; es una regla
calibrada sobre 6 videos, por lo que su número es optimista y debe revalidarse.

Lo que falta para superar el 3/5 no es otro umbral: son **más eventos de esta cámara**
(idealmente 20–30 con sus tiempos) y, si se puede, **mayor resolución**. Con el material
actual, los cinco enfoques de señal (movimiento, ROI, onset, multicultivo, detector local)
ya fueron probados y medidos.
