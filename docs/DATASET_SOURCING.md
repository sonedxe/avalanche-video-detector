# Adquisición de dataset — informe de rastreo (25/11/2026)

Rastreo en 4 frentes con URLs verificadas por fetch. Regla: lo NO VERIFICADO
no se usa sin comprobar ficha y licencia.

## Conclusión principal (va a la tesis)

**No existe dataset público verificado de videos reales de avalanchas con
intervalos temporales [inicio-fin].** DRAD afirma tenerlo sin enlace público.
Todo lo descargable son fotos, SAR, sísmica o simulaciones. → El dataset propio
INAIGEM + anotaciones con `annotations/protocol.md` es **aporte original**,
no trámite.

## Tier 0 — descargar ya (verificado, licencia libre)

| Fuente | Contenido | Licencia | Uso en tesis |
|---|---|---|---|
| Wikimedia Commons `Category:Videos_of_avalanches` | 6 videos avalancha real (.webm/.ogv, hasta 1080p) | CC BY / BY-SA / C0 | Positivos genéricos (pre-entreno temporal, no Andes) |
| Pexels / Pixabay (mountain snow, avalanche) | Clips HD/4K 0:06–1:20 | Licencia Pexels/Pixabay (libre, sin atribución) | Fondos montaña / negativos fáciles |
| USGS Library Photo Collection | ~38k fotos montaña/nieve EE.UU. | Dominio público (confirmar foto a foto) | `clear_mountain` |
| Zenodo 15494899 visibilidad atmosférica | Cámara fija 1 año + meteo: fog/rain/snow | CC-BY-4.0 | `niebla` / `ventisca` |
| SWIMCAT | 784 fotos cielo, 5 clases nubosidad | Académico (confirmar web) | `nube` (cielo, no montaña) |
| UFS Schneefernerhaus (stills horarias, 5 cámaras) | JPG horario scrapeable → timelapse | Científico (pedir permiso p/ML) | Negativo difícil (ventisca/ladera cargada) |

## Tier 1 — pedir permiso / convenio (alto valor, no libre)

| Fuente | Contenido | Acción |
|---|---|---|
| INAIGEM (repositorio + INAIGEM TV + visor glaciares) | Monitoreo fotográfico punto fijo Raymondi 3; video Cordillera Blanca | Convenio o solicitud transparencia; timelapse propio desde fotos secuenciales |
| SLF YouTube (Vallée de la Sionne) | Avalanchas reales provocadas 1080p | Permiso escrito WSL/SLF para entrenamiento |
| Sonnblick / Avalanche Canada webcams | Timelapse montaña, foto cada 10–60 min | Registro + permiso; negativos de dominio alpino |

## Tier 2 — contactar autores (incierto)

- **DRAD 2026** (doi 10.1016/j.coldregions.2026.104876): pedir dataset de videos + escenas difíciles. Sin respuesta → no bloquearse.
- **AvalMapper Lim et al. 2026** (dron/post-evento): secundario, no es video de evento.

## Búsqueda oblicua (25/11/2026): avalancha como UNA clase entre fenómenos

Estrategia: no buscar "avalancha" sino taxonomías paraguas (desastres,
escenas dinámicas, nieve-montaña, SAR) donde rescatarla como clase.

### Verificación HF (25/11/2026, API + Files; nada inventado)
| Dataset | Modalidad real | Licencia | Veredicto |
|---|---|---|---|
| **ZenithsArch/Avalanche_balanced_dataset** | Fotos RGB terrestres (UIBK + `aug_*`), 7548 train, SOLO 2 filas val | NO declarada (README vacío) | Único útil directo; 9 GB descarga. Exige split propio + verificar licencia y fuga por aumento |
| sasudo2/landslides | Satélite Planet (237k imgs, 177 GB, sin clases mapeables) | NO declarada | Descartado (dominio + volumen) |
| syeddhasnainn/landslide-uav-all | Segmentación aérea (13.4k pares, 8.8 GB) | NO declarada | Descartado (no es clasificación terrestre) |

### Confirmados con clase avalancha explícita
| Fuente | Contenido | Licencia | Estado |
|---|---|---|---|
| **VIDI** (github.com/vididataset/VIDI, Sesver et al. IVMSP 2022) | 4534 clips, clase `snowslide avalanche` (~107) + confundibles (`landslide`, `rockfall`, `mudslide`, `ice_storm`, `snow_covered`, `fog`) | CC BY-NC-ND 4.0 (videos: YouTube original) | Descargando (`scripts/fetch_vidi.py`, 360p, secciones) |
| **Incidents / Incidents1M** (MIT) | 1.1M / 1.8M fotos, clase `snowslide avalanche` | Imágenes según origen; formulario MIT | Pendiente (fotos, volumen útil ~10k avalancha) |
| **Maryland dynamic scenes** | 13 clases × 10 videos, incluye `avalanche` | Investigación | Sitio caído: buscar espejo o contactar autores |
| **ZenithsArch/Avalanche_balanced_dataset** (HF) | UIBK reempaquetado: 7548 ej. balanceados glide/loose/none/slab | SIN declarar (no usar sin verificar) | Candidato, verificar licencia |

### Distractores/fondos verificados
| Fuente | Contenido | Licencia |
|---|---|---|
| **SkyFinder** (Zenodo 5884485, DOI 10.5281/zenodo.5884485) | 90k fotos 53 webcams + máscaras cielo/suelo | CC-BY-4.0 (zips por cámara, 30–585 MB c/u) |
| **YUP++** (York, cse.yorku.ca/vision/WebShare/YUP++.zip) | 20 clases × 60 videos 5 s (incl. `snowing`), cámara fija+móvil | Investigación |
| **Kinetics/UCF101** | Clips esquí/snowboard (deporte nieve, sin avalancha) | Anotaciones CC-BY; videos YouTube |

### SAR/satélite (robustez multifuente, no video terrestre)
Hafner/ETH SPOT outlines (EnviDat, 18k+6k avalanchas), Kneib S1 Zenodo 10895011
(CC-BY-4.0), Bianchi-Grahn Noruega 4507 SAR, Copernicus libre. Vía futura, no hoy.

### Catálogos fecha+lugar (para minería dirigida de footage)
CAIC Colorado (API MIT + assets media), SLF Suiza (CC-BY), Avalanche Canada MIN,
EAWS. Permiten pipeline evento → búsqueda de video → pareo S1/S2.

SkyFinder (repos caídos), CCSN/Snow100K/WADS (sin registro verificado), AMOS/EarthCam
(TOS restrictivo), Kaggle avalanche (tabular o login), noticias Andina/TV (copyright),
Pixabay/Archive.org links sueltos (403/404 al verificar).

## Orden de adquisición propuesto

1. Tier 0 foto + Wikimedia (hoy; ~GBs bajos, script `scripts/fetch_tier0.py` pendiente).
2. Armar `data/distractors/{clouds,fog,blizzard,clear_mountain}/` + `SOURCES.md` por lote.
3. Timelapse UFS/Sonnblick como negativos de video (muestreo horario → 2 FPS).
4. Paralelo: carta INAIGEM + mail autores DRAD (plantillas pendientes).
5. Etiquetado por humano (Edson): intervalos en positivos nuevos, `ambiguous` sin forzar.

## Qué necesita del humano (verificación y etiquetas)

- Aprobar descargas Tier 0 (algunas implican GBs y registro: ACDC/Cityscapes solo-investigación).
- Marcar intervalos/ambiguos en cada video nuevo (único aporte irreemplazable).
- Gestionar INAIGEM (convenio) y permisos SLF (firma institucional).
