# Inventario dataset en bloque — conteos verificados en disco (02/12/2026)

## VIDI — clases de fenómenos (video) — `data/external/vidi/`
Descarga completada: **465 clips, 1.47 GB**, secciones anotadas de YouTube,
resolución variable (1280×720 a 1920×1080).

| Clase | Clips | Rol en la tesis |
|---|---|---|
| snowslide_avalanche | 33 | Positivos reales de avalancha |
| snow_covered | 90 | Distractor: nieve sin evento |
| fog | 90 | Distractor: niebla |
| ice_storm | 50 | Distractor: hielo |
| rockslide_rockfall | 83 | Confundible: deslizamiento de rocas |
| mudslide_mudflow | 72 | Confundible: flujo de lodo |
| landslide | 47 | Confundible: deslizamiento |

- 5 clips no descargables (403 del servidor; videos restringidos). Registro en `failures.csv`.
- **Caveat verificado por muestreo visual:** varias clases están filmadas en entorno
  **urbano** (calle con niebla, estatua nevada). Sirven para aprender "masa blanca no
  equivale a avalancha", pero **no** para calibrar escenas de montaña.
- Licencia: código y anotaciones CC BY-NC-ND 4.0 (Sesver et al., IVMSP 2022);
  los videos mantienen la licencia original de YouTube. Uso académico.

## Fotos UIBK (bootstrap frames) — `data/external/uibk_avalanches/`
- glide 716 / loose 416 / slab 1887 / none 1071 = 4090 fotos
- train.txt 3612 (2662 pos) / test.txt 478 (357 pos), 0 rutas rotas
- annotations: 2496 boxes glide + 1569 loose + 3163 slab (38.6% glide <1% imagen)

## Videos positivos externos — `data/external/positives_video/`
| Archivo | Duración | Licencia |
|---|---|---|
| Avalanche_on_Mount_Rainier.webm (37 MB) | 85.8 s | Dominio público US NPS |
| AvalancheColDesDroites.ogv (9.3 MB) | 41.0 s | CC BY-SA 4.0 |
| Everest_April_18th_2014_Massive_Avalanche_Sweeps.webm (5.5 MB) | 94.3 s | CC BY 3.0 |
- Total: ~221 s de avalancha real. PENDIENTE: anotar intervalos (tarea puntual humana, ~10 min).

## Distractores
- `data/distractors/clouds/`: 7 imgs Mt Shasta con nieve+nubes (CC0/CC BY-SA).
- `data/distractors/fog/`: 205 imgs Zenodo (vis<1000m, CC-BY-4.0, dominio URBANO: robustez a velo, no calibracion).
- `data/distractors/blizzard/`: 2 imgs Zenodo (Dic, T<=1C, vis<3000m + viento/precip, verificado visual).
- `data/distractors/clear_mountain/`: vacio (pendiente USGS o frames INAIGEM despejados).

## Negativos de video — `data/external/timelapse_neg/ufs_2026-11-25/` (36 stills, 5 cámaras)
- Ventisca/ladera cargada Zugspitze. Armar timelapse a 2 FPS para Baseline B.

## Zenodo visibilidad — `data/external/visibility_zenodo/images.zip` (187 MB, CC-BY-4.0)
- PENDIENTE: filtrar niebla/nieve por csv/metadata → `data/distractors/fog|blizzard/`.

## SkyFinder (descartado por muestreo, 25/11/2026)
- 3 zips muestra (858/3888/4795): parking playa nocturno + campus, sin nieve ni
  montana. Camaras mayormente urbanas/costeras; sin mapa de camaras nevadas no
  compensa. Revisitar solo con lista de IDs de montana del paper.

## Huecos (requieren humano o permiso)
- `data/distractors/clear_mountain/`: vacío (pendiente USGS o frames INAIGEM despejados).
- `data/inaigem_extended/`: carta INAIGEM (docs/CARTA_INAIGEM.md).
- DRAD: mail enviado o no (docs/EMAIL_DRAD.md).
- SWIMCAT: formulario jotform (2 min, tarea puntual humana).
