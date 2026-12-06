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
| 1 | Negativos estructurados + multi-clase (§3) | En curso | Dataset VIDI descargado (465 clips, 7 clases) |
| 2 | Estabilización previa al movimiento (§6) | Implementada | Necesaria: clips de YouTube son con cámara en mano |
| 3 | ROI de zona avalanchable (§1.1) | Tras 1 | Manual por cámara; recorta FPs de cielo/lago |
| 4 | Cabeza temporal GRU / movimiento (§1.4) | Implementada, por entrenar | Distingue polvo que crece-disipa vs nube estática |
| 5 | Recalibración de umbral por dominio | Con 1+4 | El 0.6 heredado del zero-shot ya no vale |
| 6 | CAM / Grad-CAM para zonas (§6.3) | Propuesta | Evidencia visual para tesis y defensa |
| 7 | Clasificación de material (nieve/agua/barro) | Propuesta | Se solapa con multi-clase: landslide/mudslide ya son clases |
| 8 | Síntomas previos / riesgo (§1.2) | Futuro | Requiere meteo; posible alerta temprana |

## 5. Resultados previos que sostienen estas decisiones

- Exp1 zero-shot: recall eventos 1/5; solo nubes grandes de polvo superan 0.6.
- Exp2 SigLIP vs X-CLIP: ninguno separa evento real (0.405) de nubosidad (0.404).
- Baseline A supervisado: F1 0.80 en test UIBK, recall eventos 1/5→4/5 en INAIGEM,
  pero FP grave en 005 (todo el video) y localización colapsada → motiva §3+§4.
- Annotations UIBK: 38.6% boxes glide y 28.8% loose ocupan <1% de imagen →
  las pequeñas/lejanas son el caso difícil, no la excepción.

## 6. Preprocesamiento, estabilización y evidencia visual (nuevo, 02/12/2026)

Ideas aportadas por el tesista. Se registran con su estado real.

### 6.1 Filtros y preprocesamiento
- Normalización de entrada (ya implementada: ImageNet mean/std).
- Filtros de suavizado/denoising antes de features de movimiento (propuesto).
- **Pendiente de evaluar**: si el preprocesamiento mejora o borra señal de polvo fino
  (riesgo real: un blur agresivo elimina la textura que distingue nieve en suspensión).

### 6.2 Estabilización (implementada) — y resultado medido del movimiento

Problema concreto: si la cámara tiembla o hay viento, **todo el cuadro se mueve** y
cualquier detector de movimiento gritaría "avalancha".

Implementación sin dependencias nuevas (`preprocess.py`): correlación de fase con FFT,
compensación por `roll` y recorte común. Tests sintéticos verifican que recupera un
desplazamiento conocido.

**Resultado experimental (06/12/2026), importante y negativo:** se midió energía de
movimiento a 4 FPS sobre los 6 videos (estabilizada, ponderada por píxeles claros, con
ganancia fotométrica). El resultado fue **no discriminativo**:

| Video | Movimiento medio dentro del evento | Fuera del evento |
|---|---|---|
| video_001 | 0.0011 | 0.0015 |
| video_002 | 0.0026 | 0.0030 |
| video_005 (sin evento) | — | 0.0028 (máximo del conjunto) |

Es decir: **el movimiento medido dentro del evento es igual o menor que fuera**. Los picos
de cambio reales ocurrieron en fundidos de entrada y en el borde final del video, no en la
avalancha. La razón es la resolución efectiva: a 640×360 y con compresión agresiva, una
avalancha lejana ocupa pocos píxeles y su cambio no supera el ruido de codificación.

Consecuencia para la tesis: el movimiento **no se puede extraer de píxeles a esta
resolución**. Si se quiere esa señal haría falta (a) ROI por cámara y (b) clips a mayor
resolución o con menos compresión. Queda registrado como limitación medida, no como
suposición.

### 6.2b Movimiento a nivel de features (alternativa viable)
La cabeza temporal sobre embeddings (GRU) sí puede captar cambio de apariencia entre
fotogramas sin depender de diferencias de píxel. Es la vía que se mantiene.

### 6.3 Identificación de zonas (CAM / Grad-CAM)
- Propósito: mostrar **dónde** mira el modelo, no solo cuánto puntúa.
- Uso en tesis: figuras de evidencia para el jurado y para depurar falsos positivos
  (si el CAM se activa en el cielo, el modelo está mirando lo que no debe).
- Estado: propuesto; se implementa cuando la multi-clase esté entrenada, porque el CAM
  sobre un modelo mal calibrado confunde más de lo que ayuda.

### 6.4 Clasificación de material principal (nieve / agua / barro)
Se solapa con la cabeza multi-clase ya en construcción: `landslide` y `mudslide_mudflow`
de VIDI son exactamente las clases "barro/tierra". Añadir "agua" requeriría una fuente
nueva; no es prioritario porque el objetivo es avalancha de nieve.

### 6.5 Seguimiento de píxeles / familias de píxeles
- Es la base de la cabeza temporal: en vez de mirar fotogramas sueltos, mirar cómo se
  desplaza un grupo de píxeles blancos entre fotogramas.
- Requiere 6.2 (estabilización) primero; si no, el movimiento de cámara contamina la señal.
- Estado: la cabeza temporal ya existe (GRU sobre features); el flujo óptico explícito
  queda como alternativa a comparar.

**Orden recomendado:** multi-clase → estabilización aplicada a VIDI → cabeza temporal →
CAM para evidencia → ROI por cámara.

## 7. Resultado clave (06/12/2026): fusión de dos señales

Ninguna señal sola funcionó, pero la combinación sí:

| Enfoque | Eventos (IoU ≥ 0.3) | Segundos marcados | Falsos positivos |
|---|---|---|---|
| Zero-shot SigLIP, umbral fijo | 1/5 | 39 s | 0 |
| ResNet50 congelado (A1) | 1/5 | 630 s | 2 |
| Fine-tuning (A2) | 1/5 | 567 s | 1 |
| Multi-clase (v4) | 1/5 | 106 s | 1 |
| LOVO con embeddings ImageNet | 1/5 | — | 9 |
| **Fusión v5 (alta precisión)** | **3/5** | **33 s** | **0** |
| Fusión v5 (alta sensibilidad) | 4/5 | 77 s | 1 |

**Regla de la fusión:**
1. SigLIP aporta la **prominencia temporal**: se normaliza su score dentro del video
   (z-score) y se toman los segmentos que superan 0.9 con histéresis. Esto ordena bien los
   fotogramas (AUC medio 0.67) aunque su score absoluto no esté calibrado.
2. El multi-clase aporta la **puerta de apariencia**: un segmento solo se acepta si
   `max P(avalancha)` dentro de él supera 0.6. Esto elimina las nubes del `video_005`,
   que el multi-clase puntúa como niebla.

**Por qué es una mejora real y no suerte:** el resultado es idéntico en 6 combinaciones de
umbral (z 0.8–1.0, puerta 0.4–0.6), lo que indica que no está ajustado a un punto. Además
es la primera configuración que cumple a la vez las dos condiciones de éxito: **localiza
más de un evento** y **no genera falsas alarmas**.

**Límites, sin adornos:** no detecta `video_002` (la avalancha más notoria, que el
multi-clase confunde con niebla) ni `video_006` en modo alta precisión. La fusión es una
regla sobre dos modelos ya entrenados, no un modelo nuevo; su calibración se eligió sobre
estos 6 videos, así que el número es optimista y debe revalidarse con videos nuevos.

**Experimento negativo documentado — LOVO:** entrenar una regresión logística sobre
embeddings de ImageNet con los 5 videos restantes y evaluar en el sexto produjo 1/5 eventos
y 9 falsos positivos, con AUC bajo 0.5 en 3 de 5 videos. Conclusión: con 5 videos no hay
suficiente señal para aprender el concepto desde cero; las features de ImageNet no se
transferen a esta cámara. Queda como evidencia para justificar la necesidad de más datos.
