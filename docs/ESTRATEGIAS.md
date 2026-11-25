# Estrategias de detección y entrenamiento — documento vivo de tesis

> Recopila apuntes propios (18/11/2026), consejo de armar la base de datos en bloque
> y lo acordado en sesión (negativos estructurados). No es código: es la memoria
> de decisiones. Actualizar cuando una estrategia se pruebe (mover a Resultados).

## 1. Ideas propias (apuntes originales, sin editar el sentido)

### 1.1. Avalanchabilidad primero (zonas antes que eventos)
Detectar primero **si lo que vemos es avalanchable**: si hay posibilidad de que
pasen (de un desierto no saldrá). Luego detectar las **zonas de posible aparición**
y centrarse en ellas: el modelo ya no analiza ni se desconcentra con todo el video.
- Implicación técnica: máscara/ROI de ladera avalanchable por cámara (manual o
  aprendida) → el detector solo puntúa dentro. Reduce FPs de cielo, lago, primer
  plano y abarata cómputo (menos píxeles por frame).
- Cada cámara fija (INAIGEM) puede tener su ROI calibrado una vez.

### 1.2. Síntomas previos (inferencia de condiciones habilitantes)
Detectores de **síntomas previos que puedan habilitar una avalancha**
(acumulación, viento, temperatura, nieve reciente). No detectan el evento sino
el *riesgo*: sirven como contexto/priori (p. ej. subir sensibilidad cuando hay
síntomas, bajarla cuando no) y como futura línea de alerta temprana.
- Requiere datos meteo por timestamp; hoy fuera de alcance, queda como trabajo futuro.

### 1.3. Aprender otros cuerpos blancos (discernimiento, no solo pericia)
Entrenar también con nubes, niebla, ventisca: el modelo aprende a **identificar
al impostor y descartarlo** en vez de solo reconocer avalanchas. El criterio
entre parecidos es la clave de robustez. → Desarrollado en §3.

### 1.4. Movimiento por píxeles asociados (detección mecánica, no solo visual)
Un video de X segundos son ~1000 imágenes válidas: no basta ver *un frame*,
hay que ver **píxeles asociados entre frames** (familias de píxeles blancos que
salen volando de una zona avalanchable = indicio mecánico de movimiento de nieve).
- Implicación técnica: flujo óptico / diferencia temporal / features de cambio
  como señal complementaria al clasificador de apariencia. Conecta con Baseline B
  (cabeza temporal) y con CAAD-Net (fusión espacial-temporal por cambios).

## 2. Base de datos en bloque (consejo recibido, adoptado)

Armar la base de datos —propia o mezcla— **en bloque, en carpetas fijas**,
antes de seguir iterando modelo. Estructura acordada (todo gitignored):

```
data/
├── external/uibk_avalanches/   # UIBK 3.4 GB: images/{glide,loose,slab,none}/ + annotations/*.json + train/test.txt ✅
├── exp1/                        # 6 videos INAIGEM piloto + manifest.yaml ✅
├── distractors/                 # PENDIENTE: cuerpos blancos (nubes, niebla, ventisca, montaña despejada)
│   ├── clouds/  fog/  blizzard/  clear_mountain/
│   └── SOURCES.md               # de dónde salió cada lote + licencia
└── inaigem_extended/            # PENDIENTE: ampliación a 20–30 eventos (protocolo annotations/protocol.md)
```

Reglas: nada de pesos/videos a Git; cada lote con origen y licencia; splits
siempre por video completo, nunca por frames.

## 3. Estrategia acordada: negativos estructurados (enfoque principal)

**Tesis del enfoque**: no hacer al modelo solo experto en avalanchas, sino en la
*frontera* avalancha-vs-impostores blancos.

1. **Taxonomía de distractores**: `nube`, `niebla`, `ventisca`, `montaña despejada`.
   Fuentes: auditoría de `none/` UIBK + frames de `video_005` (negativo de dominio,
   gratis) + lotes nuevos en `data/distractors/`.
2. **Cabeza multi-clase** (mismo ResNet50 fijo): `P(avalancha|nube|niebla|ventisca|montaña)`
   con softmax; el pipeline sigue recibiendo un solo `score = P(avalancha)`.
   Es la versión supervisada y calibrada de los prompts SigLIP pos-vs-neg.
3. **Minería de difíciles en bucle**: correr `best.pt` sobre negativos, tomar los
   FP de mayor score, reinyectarlos con más peso. 2 rondas antes de crecer datos.
4. **Métrica que lo valida**: precisión de video + FP temporales (protocolo §5);
   el éxito es *bajar FPs manteniendo recall*, no solo subir F1 en fotos.

## 4. Estrategias complementarias (ordenadas por costo/beneficio)

| # | Estrategia | Estado | Nota |
|---|-----------|--------|------|
| 1 | Negativos estructurados + multi-clase (§3) | Siguiente | Barato, ataca el FP de 410 s en 005 |
| 2 | ROI de zona avalanchable (§1.1) | Tras 1 | Manual por cámara; recorta FPs de cielo/lago |
| 3 | Cabeza temporal GRU / movimiento (§1.4) | Implementada, por entrenar | Distingue polvo que crece-disipa vs nube estática |
| 4 | Recalibración de umbral por dominio | Con 1+3 | El 0.6 heredado del zero-shot ya no vale |
| 5 | Síntomas previos / riesgo (§1.2) | Futuro | Requiere meteo; posible alerta temprana |

## 5. Resultados que ya sostienen estas decisiones (no repetir experimentos)

- Exp1 zero-shot: recall eventos 1/5; solo nubes grandes de polvo superan 0.6.
- Exp2 SigLIP vs X-CLIP: ninguno separa evento real (0.405) de nubosidad (0.404).
- Baseline A supervisado: F1 0.80 en test UIBK, recall eventos 1/5→4/5 en INAIGEM,
  pero FP grave en 005 (todo el video) y localización colapsada → motiva §3+§4.
- Annotations UIBK: 38.6% boxes glide y 28.8% loose ocupan <1% de imagen →
  las pequeñas/lejanas son el caso difícil, no la excepción.
