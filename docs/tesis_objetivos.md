# Objetivos de la tesis (transcripción literal)

**Documento fuente:** `Formulario_Inscripcion_Diseño y desarrollo de un modelo de
aprendizaje profundo para la detección de avalanchas en secuencias de vídeo mediante
transfer learning.pdf`

Transcripción de las secciones 2.2 (objetivos), 2.4 (metas) y 2.5 (metodología). Se cita
literalmente para que el reporte de avance no dependa de interpretaciones.

## 2.2 Objetivo general

> Diseñar y desarrollar un modelo de aprendizaje profundo especializado para la detección
> de avalanchas en secuencias de vídeo mediante transfer learning, evaluando su desempeño
> en la identificación de eventos y su capacidad para reducir falsas alarmas.

## 2.2.1 Objetivos específicos

> 1. Identificar y preparar los datos de investigación mediante la revisión y selección de
>    conjuntos de datos disponibles que contengan secuencias de vídeo de avalanchas y
>    escenas visualmente similares, estableciendo criterios de selección, anotación y
>    división de los datos para la evaluación experimental.
> 2. Diseñar y desarrollar el modelo de detección de avalanchas mediante técnicas de
>    transfer learning, explorando la incorporación de información temporal para reconocer
>    la evolución de los eventos en secuencias de vídeo.
> 3. Evaluar experimentalmente el desempeño del modelo desarrollado mediante métricas
>    apropiadas para la detección de avalanchas, considerando la identificación de eventos,
>    las falsas alarmas y la comparación con modelos de referencia.
> 4. Analizar la robustez y las limitaciones del modelo propuesto frente a condiciones
>    visuales que puedan generar falsas detecciones, considerando los resultados
>    experimentales y la viabilidad de su aplicación en sistemas de monitorización de
>    avalanchas.

## 2.4 Metas específicas

> 1. Identificar, seleccionar y preparar conjuntos de datos disponibles que permitan
>    estudiar la detección de avalanchas en secuencias de vídeo, considerando la
>    disponibilidad de escenas positivas, negativas y anotaciones pertinentes.
> 2. Desarrollar un modelo de aprendizaje profundo basado en transfer learning que permita
>    detectar avalanchas en secuencias de vídeo y explorar mecanismos de incorporación de
>    información temporal.
> 3. Evaluar experimentalmente el desempeño del modelo mediante métricas de detección de
>    eventos y falsas alarmas, comparando sus resultados con modelos de referencia.
> 4. Analizar las limitaciones del modelo frente a condiciones visuales que puedan generar
>    falsas detecciones y documentar su viabilidad para aplicaciones de monitorización de
>    avalanchas.

## 2.5 Metodología (fases)

> 1. Diseño metodológico y revisión de literatura.
> 2. Identificación y selección de conjuntos de base de datos.
> 3. Preprocesamiento y preparación de los vídeos (incluida anotación temporal cuando sea
>    necesario, y escenas negativas visualmente similares).
> 4. Diseño y desarrollo del modelo mediante transfer learning, explorando información
>    temporal.
> 5. Experimentación y evaluación comparativa (precisión, exhaustividad, F1, identificación
>    de eventos, falsas alarmas), con particiones que eviten fuga entre entrenamiento y
>    prueba.
> 6. Análisis de resultados y documentación de fortalezas, limitaciones y viabilidad.

## Nota sobre la hipótesis

El documento establece que la investigación busca aportar evidencia experimental sobre
transfer learning y modelado temporal **"sin asumir de antemano una mejora del desempeño
que deberá ser demostrada mediante los experimentos"**. El reporte de avance respeta ese
criterio: reporta también los resultados que no mejoraron.
