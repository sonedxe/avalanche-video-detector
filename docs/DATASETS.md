# Cómo conseguir los datos (versionado; los zips y videos NO van a Git).
# Todo lo descargado vive en data/external/ (gitignored via data/*).

## 1. UIBK Avalanche Dataset (bootstrap de frames, ~3.4 GB) — OBLIGATORIO Fase 1
# - Registro DOI: https://researchdata.uibk.ac.at/records/h07f4-qzd17
# - Licencia Apache 2.0 (citar DOI en tesis).
# - Fotos: 4090 (glide 716 / loose 416 / slab 1887 / none 1071),
#   train.txt 3612 + test.txt 478. OJO: train/test usan rutas '/<clase>/x.jpg'
#   pero los archivos viven en images/<clase>/; el loader lo resuelve solo.
# - Annotations: annotations/{glide,loose,slab}/*.json con poligonos +
#   boundingBox de expertos por avalancha (solo positivos). Ver
#   src/avalanche_detector/training/boxes.py. Hallazgo para la tesis:
#   38.6% de los boxes glide y 28.8% de loose ocupan <1% de la imagen
#   (medianas 2.0% y 2.8%; slab 10.9%) -> explica por que las avalanchas
#   pequeñas/lejanas del Exp1 puntuan bajo y justifica la cabeza temporal.
#   Las boxes tambien permiten un futuro baseline de deteccion espacial
#   (formato YOLO via to_yolo_lines, como Fox) sin cambiar el modelo actual.
# - Contenido: 4090 fotos (glide 716 / loose 416 / slab 1887 / none 1071)
#   + boxes poligonales + train.txt / test.txt.
# Descarga manual (recomendado, el zip pesa 3.4 GB):
#   1. Descargar https://researchdata.uibk.ac.at/records/h07f4-qzd17/files/uibk_avalanches.zip
#   2. Descomprimir en data/external/uibk_avalanches/ de modo que exista:
#        data/external/uibk_avalanches/images/{glide,loose,slab,none}/
#        data/external/uibk_avalanches/train.txt
#        data/external/uibk_avalanches/test.txt
# Verificacion:
#   .\.venv\Scripts\python scripts/train_image_classifier.py --config configs/train.yaml --dry-run

## 2. Videos INAIGEM propios (señal temporal + negativos duros) — Fase 2
# - Los 6 videos piloto ya estan en data/exp1/ con verdad de campo en
#   annotations/manifest.yaml (protocolo en annotations/protocol.md).
# - Para la tesis: ampliar a 20-30 eventos + negativos duros estilo video_005.
# - Nunca partir por frames: splits por video completo (y por fuente si hay
#   varias camaras). El piloto actual queda como split: pilot, no se parte.

## 3. Referencias externas (no criticas)
# - j-f-ox/avalanche-detection: codigo de referencia Fox et al. (ResNet/VGG/YOLO).
#   Usar como comparativa, no como dependencia.
# - DRAD 2026: contactar autores por dataset; sin enlace publico verificado.
