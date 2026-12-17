# Dataset derivado — Detección de avalanchas en video (v1.0)

**Proyecto:** *Diseño y desarrollo de un modelo de aprendizaje profundo para la detección de
avalanchas en secuencias de vídeo mediante transfer learning* — Edson Gutierrez, Universidad
Nacional Mayor de San Marcos (UNMSM), 2026.

**Versión:** 1.0 · **Fecha:** 16/12/2026 · **Release:**
<https://github.com/sonedxe/avalanche-video-detector/releases/tag/dataset-v1.0>

Este paquete reúne los conjuntos derivados y metadatos usados por el prototipo del
repositorio, con trazabilidad de fuentes y licencias. **No incluye** los videos originales de
la webcam INAIGEM, los videos crudos de terceros ni los archivos fuente completos de los
datasets externos.

---

## 1. Contenido

| Ruta | Contenido | Archivos | Tamaño aprox. |
|---|---|---:|---:|
| `detector/{train,val,test}/{pos,neg}/` | Recortes 160×160 para el detector local (cajas de expertos UIBK + recortes negativos) | 15 647 JPG | 95 MB |
| `multiclass/{avalanche,snow_none,fog,ice,landslide_like}/` | Pool imagefolder de 5 clases para la cabeza de distractores | 3 538 JPG | 98 MB |
| `distractors/{clouds,fog,blizzard}/` | Negativos difíciles (nubes, niebla, ventisca) + `SOURCES.md` | 214 JPG/MD | 54 MB |
| `annotations/` | `manifest.yaml`, `exp1.yaml`, `protocol.md` (solo metadatos, sin videos) | 3 | <1 MB |
| `MANIFEST.csv` | Ruta, bytes y SHA-256 de cada archivo del paquete | — | ~2 MB |
| `DATASET_CARD.md` | Este documento | — | — |

### 1.1 `detector/` — recortes para detección local (derivado de UIBK)

- **Origen:** *UIBK Avalanche Dataset* (Universidad de Innsbruck; 4 090 fotos con anotaciones
  polígonales de expertos). Registro: <https://researchdata.uibk.ac.at/records/h07f4-qzd17>
  · Licencia **Apache 2.0**.
- **Construcción:** `scripts/build_detector_crops.py` (`--size 160 --neg-per-pos 1.0 --seed 42`).
  Positivos = recorte con jitter alrededor de cada caja de experto. Negativos = recortes
  aleatorios de la misma imagen evitando cajas. División **por imagen de origen** (nunca por
  recorte), respetando `train.txt`/`test.txt` de UIBK; `val` es 15 % de `train`.
- **Conteos verificados en disco:**

| Split | Positivos | Negativos | Total |
|---|---:|---:|---:|
| train | 5 374 | 6 322 | 11 696 |
| val | 979 | 1 107 | 2 086 |
| test | 872 | 993 | 1 865 |
| **Total** | **7 225** | **8 422** | **15 647** |

- `detector/stats.json` conserva el resumen original.

### 1.2 `multiclass/` — pool de 5 clases (mixto)

- **Construcción:** `scripts/build_multiclass_dataset.py` (`--per-class 800 --seed 42`), salida
  JPEG de lado mayor ≤512 px. **Los archivos no tienen split train/val/test**: es un pool de
  entrenamiento; para evaluar hay que crear particiones propias agrupadas por fuente/video.
- **Composición real verificada por archivo (no la del `classes.json` original, que quedó
  desactualizado):**

| Clase | Archivos | Origen |
|---|---:|---|
| `avalanche` | 600 | Fotos UIBK (glide/loose/slab) |
| `snow_none` | 600 | Fotos UIBK (none) |
| `fog` | 800 | 205 fotos Zenodo (prefijo `zenodo_`) + 595 fotogramas derivados de VIDI (`fog`) |
| `ice` | 738 | Fotogramas derivados de VIDI (`ice_storm`) |
| `landslide_like` | 800 | Fotogramas derivados de VIDI (`landslide`, `rockslide_rockfall`, `mudslide_mudflow`) |
| **Total** | **3 538** | 1 200 UIBK + 205 Zenodo + **2 133 derivados de VIDI** |

- El `classes.json` incluido en el paquete se regeneró con los conteos reales.

### 1.3 `distractors/` — negativos difíciles

| Carpeta | Imágenes | Fuente y licencia (ver `SOURCES.md` dentro de cada carpeta) |
|---|---:|---|
| `clouds/` | 7 | Wikimedia Commons, Mt Shasta: CC0 / CC BY-SA 2.0, 2.5 y 3.0 (autoría por archivo en `SOURCES.md`) |
| `fog/` | 205 | Zenodo record 15494899 (visibilidad atmosférica, Pardubice), **CC BY 4.0**, filtrado `vis < 1000 m`; dominio urbano |
| `blizzard/` | 2 | Zenodo record 15494899, **CC BY 4.0**, filtro Dic–Mar, T ≤ 1 °C, vis < 3000 m y viento/precipitación; dominio urbano |

### 1.4 `annotations/`

- `manifest.yaml` — verdad de campo de 6 videos de la webcam INAIGEM (`video_001`…`video_006`):
  intervalos `[inicio, fin]`, tramos ambiguos, fuente y notas. **Los videos NO se incluyen.**
- `exp1.yaml` — verdad de campo usada por el Experimento 1.
- `protocol.md` — protocolo de anotación y política de splits por video completo.

---

## 2. Licencias y atribución (importante)

| Bloque | Licencia / condiciones | Atribución obligatoria |
|---|---|---|
| `detector/` | Derivado de UIBK, **Apache 2.0** | Universidad de Innsbruck, *UIBK Avalanche Dataset*, registro `h07f4-qzd17` |
| `multiclass/` UIBK (1 200) | **Apache 2.0** | Universidad de Innsbruck, `h07f4-qzd17` |
| `multiclass/` Zenodo (`zenodo_*`, 205) | **CC BY 4.0** | Zenodo record 15494899 (visibilidad atmosférica, Pardubice) |
| `multiclass/` VIDI (2 133) | **Uso académico, no comercial.** Anotaciones/estructura VIDI: **CC BY-NC-ND 4.0** (Sesver et al., IVMSP 2022; <https://github.com/vididataset/VIDI>); los videos originales conservan su licencia de YouTube. Los fotogramas aquí incluidos son derivados (extracción ~2 FPS y reescalado) únicamente para investigación académica no comercial. | Citar VIDI (Sesver et al., 2022) y respetar la licencia de cada video original |
| `distractors/` | **CC BY 4.0** (Zenodo) y **CC0 / CC BY-SA** (nubes, ver `SOURCES.md`) | Zenodo record 15494899 y autores listados en `SOURCES.md` |
| `annotations/` | Metadatos originales del proyecto; los datos de anotación de videos INAIGEM se comparten únicamente con fines académicos | INAIGEM (fuente de los videos) y Edson Gutierrez |

> **Advertencia:** si necesitas un subconjunto estrictamente permisivo para uso comercial o
> redistribución abierta, usa `detector/` y `distractors/` (y las fotos UIBK de `multiclass/`),
> y **excluye** los fotogramas derivados de VIDI. Consulta las licencias originales antes de
> cualquier publicación derivada.

---

## 3. Qué NO contiene este paquete (y dónde obtenerlo)

- **Videos de la webcam andina INAIGEM (`video_001`–`video_006`)**: no se publican por su
  condición de uso académico; solicitar autorización al INAIGEM. Sus anotaciones sí están en
  `annotations/`.
- **UIBK original** (4 090 fotos + anotaciones, ~3.3 GB): descargar del registro
  <https://researchdata.uibk.ac.at/records/h07f4-qzd17>.
- **VIDI** (465 clips, ~1.5 GB): <https://github.com/vididataset/VIDI>; los clips pertenecen a
  YouTube y tienen licencias propias.
- **Zenodo 15494899** (archivo imágenes de visibilidad, ~180 MB): descargar del registro.
- **Positivos externos** (Rainier, Everest, Col des Droites), timelapse UFS y demás descargas:
  ver `docs/DATASET_INVENTORY.md` y `docs/DATASET_SOURCING.md` del repositorio.

---

## 4. Limitaciones y notas de uso

- **Cambio de dominio:** UIBK corresponde a los Alpes (día, cielo despejado); el objetivo de la
  tesis es una webcam andina con nubes y otra iluminación. Los resultados del informe se miden
  sobre los 6 videos INAIGEM (no incluidos), no sobre este paquete.
- **Distractores:** las imágenes de niebla/ventisca de Zenodo son de dominio urbano (Pardubice);
  sirven para robustez a velo blanco, no para calibrar dominio alpino/andino.
- **Splits:** `detector/` tiene divisiones por imagen; `multiclass/` y `distractors/` no tienen
  split oficial. Para evitar fuga, divide por fuente/video antes de entrenar/evaluar.
- **VIDI sin trazabilidad por clip:** los fotogramas de `multiclass/` no conservan el clip de
  origen; esto limita la agrupación por video para evitar fuga.
- **Etiquetas heredadas:** no se re-auditaron manualmente las etiquetas de UIBK/Zenodo/VIDI.
- **Tamaño pequeño:** los experimentos del piloto (6 videos, 1 cámara) son de prueba de
  concepto; no representan un benchmark operativo.

---

## 5. Integridad y reproducción

- `MANIFEST.csv`: `path,bytes,sha256` de todos los archivos del paquete.
- `SHA256SUMS.txt` (descarga separada del release): SHA-256 del ZIP.
- Verificación en PowerShell:
  ```powershell
  Get-FileHash .\avalancha_dataset_v1.0.zip -Algorithm SHA256
  Expand-Archive .\avalancha_dataset_v1.0.zip .\avalancha_dataset
  ```
- Generación del paquete desde el repo (requiere `data/` local):
  ```powershell
  .\.venv\Scripts\python.exe scripts\package_dataset.py
  ```
- Scripts de origen: `scripts/build_detector_crops.py`,
  `scripts/build_multiclass_dataset.py`, `scripts/package_dataset.py`.

## 6. Cómo citar

- Tesis: Edson Gutierrez. *Diseño y desarrollo de un modelo de aprendizaje profundo para la
  detección de avalanchas en secuencias de vídeo mediante transfer learning*. UNMSM, 2026.
- Este paquete: *Dataset derivado — Detección de avalanchas en video (v1.0)*,
  <https://github.com/sonedxe/avalanche-video-detector/releases/tag/dataset-v1.0>.
- Fuentes originales: UIBK Avalanche Dataset (`h07f4-qzd17`, Apache 2.0); VIDI
  (Sesver et al., IVMSP 2022, CC BY-NC-ND 4.0); Zenodo record 15494899 (CC BY 4.0);
  Wikimedia Commons (CC0 / CC BY-SA, ver `SOURCES.md`).
