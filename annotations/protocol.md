# Protocolo de anotación — dataset de avalanchas en video (piloto supervisado)

Objetivo del piloto: 20–30 eventos positivos anotados + colección comparable de
negativos difíciles. Es material para un piloto de aprendizaje supervisado,
**no** un dataset suficiente para declarar un detector fiable.

## 1. Campos obligatorios por video (ver `manifest.yaml`)

| Campo | Ejemplo | Reglas |
|---|---|---|
| `file` | `positivo_01.mp4` | Nombre exacto del archivo en `data/`. |
| `label` | `true` / `false` | ¿Contiene al menos una avalancha? |
| `intervals` | `[[12.4, 28.7]]` | Inicio/fin reales en segundos, viendo el video. Vacío si `label: false`. |
| `ambiguous` | `[[20.0, 38.5]]` | Tramos dudosos (nube residual vs. niebla, evento al borde del encuadre…). **Nunca forzar etiqueta**: lo ambiguo se marca y se excluye de train/eval hasta resolverse. |
| `truncated` | `false` | `true` si el evento queda cortado por inicio/fin del archivo. |
| `source` | `INAIGEM-cam-1` | Cámara o fuente de grabación. Sirve para agrupar splits. |
| `annotator` / `date` | `edson` / `2026-10-14` | Trazabilidad. |
| `notes` | `pequeña y lejana` | Variedad: pequeña, lejana, rápida, grande, nube de polvo, ventisca, niebla… |

## 2. Variedad requerida

- Positivos: avalanchas pequeñas, lejanas, rápidas y grandes; nubes de polvo de avalancha.
- Negativos: nubes meteorológicas, niebla, nevadas, ventiscas y videos completos
  sin avalancha, **incluidos tramos visualmente parecidos a positivos**.
- Negativos al estilo `video_005` (nubosidad que puntúa 0,47 en zero-shot) valen oro.

## 3. Cómo anotar

1. Ver el video completo una vez sin pausar (contexto).
2. Segunda pasada anotando inicio/fin del evento visible (el polvo en movimiento,
   no solo la zona de salida).
3. Si un tramo no se puede decidir en ~2 minutos, va a `ambiguous`, no a etiqueta.
4. Ayuda: los clips de `outputs/exp1/inspection/clips/` sirven para revisar regiones.

## 4. Splits (regla dura)

- **Por videos completos, nunca por fotogramas**: ningún video puede aportar
  frames a train y a eval a la vez.
- Cuando haya varias cámaras/fuentes, agrupar por `source`: la evaluación debe
  incluir una fuente no vista en entrenamiento si es posible.
- El piloto actual (6 videos, 1 fuente) queda como `split: pilot` sin asignar
  a train/val/test: es insuficiente para partir.

## 5. Métricas (a nivel video Y evento)

- Video: exactitud, precisión, exhaustividad (recall), FP/FN.
- Evento: recall de eventos (solape > 0), IoU medio, error MAE en inicio y fin,
  FP temporales. `video_002` cuenta como acierto de video + FP temporal: van separados.
- Reportar siempre con la configuración y el split usados; umbrales provisionales
  aparte de métricas.

## 6. Baselines previstos (cuando haya datos suficientes)

- **A — features + clasificador pequeño**: embeddings de modelo preentrenado
  congelado + cabeza supervisada. Comprueba si hay señal aprendible sin full fine-tune.
- **B — secuencias temporales**: clips consecutivos + cabeza de clasificación,
  para distinguir evento de nube estática.
- Ambos deben emitir **scores a lo largo del tiempo** reutilizando
  `temporal_localizer.py` para inicio/fin. La elección será por validación,
  no por sofisticación.

## 7. Fuentes externas (en investigación, no disponibles aún)

- DRAD (2026, 92,1 % exactitud reportada, con escenas difíciles): contactar a los
  autores para pedir dataset/pesos; sin enlace público verificado.
- Dataset Innsbruck (~4.090 fotos etiquetadas por expertos): útil para
  preentreno/clasificador de imagen, **no** da intervalos temporales de video.
- Prioridad: videos del colega con este protocolo.
