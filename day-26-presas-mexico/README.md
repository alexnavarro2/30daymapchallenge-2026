# Día 26 — México, gota a gota

Mapa de alcance nacional con una selección de 36 presas y corte de datos 14–17 de diciembre de 2026. Cada vaso es una presa; la altura azul representa el porcentaje reportado, con cuatro tamaños según la capacidad de referencia (<100, 100–<500, 500–<1000, ≥1000 hm³). Los porcentajes superiores a 100 se conservan en las etiquetas. La ubicación se representa a nivel de entidad, sin coordenadas individuales.

## Fuentes y cobertura

Fuente primaria de almacenamiento: Comisión Nacional del Agua, Sistema de Información Hidrológica (https://sih.conagua.gob.mx/presas.html). La descarga nacional directa no estuvo disponible el 18 de diciembre de 2026. Se transcribieron valores numéricos de reportes regionales que atribuyen explícitamente las cifras a CONAGUA, conservando la fecha y fuente por registro (véase data/source/fuentes.csv). El total nacional de 74,825 hm³ en 210 embalses corresponde a la sesión del 15 de diciembre, publicado por La Jornada. No se utilizan datos faltantes como ceros. No se infiere un ranking nacional ni se considera la selección representativa. Sinaloa incluye 11 presas de riego activo y dos adicionales mencionadas en el mismo reporte. El embalse Guadalupe está en Chihuahua. El Bosque está en Michoacán. Los porcentajes de referencia provienen de los reportes, no se recalculan. Las capacidades de Sonora y Chihuahua corresponden al NAMO publicado; para las demás se estiman dividiendo volumen entre fracción de llenado de la fuente, con la fecha documentada por fila. Para Durango se utiliza el reporte regional del 1 de diciembre (capacidad de referencia, no lectura de llenado del mapa). Las cifras se muestran redondeadas a hm³. Los tamaños son clases graduadas para conservar legibilidad.

Fuentes geográficas: INEGI, Marco Geoestadístico 2025, https://www.inegi.org.mx/temas/mg/ . Se incluye el archivo ZIP original de límites de entidades. La proyección es la original de INEGI. El script simplifica la representación de anillos para visualización.

Las cifras son datos factuales transcritos, sin reproducir los artículos. La autorización general para redistribución de los materiales de terceros no se pudo verificar. INEGI publica términos de libre uso con atribución en https://www.inegi.org.mx/inegi/terminos.html. Consultar los términos de cada fuente para reutilización.

## Reproducción

Desde la carpeta del día, instalar las dependencias de requirements.txt y ejecutar `python scripts/mapa.py`. También se puede cargar día-26-paquete.zip en Google Colab y ejecutar las celdas de dia-26-colab.ipynb. El CSV identifica los registros utilizados y el archivo cartográfico original se incluye entre las fuentes. Los productos se guardan en maps/.

## Descargas / Downloads

- [Mapa PNG (1080 × 1350)](maps/mexico-gota-a-gota.png) · [SVG](maps/mexico-gota-a-gota.svg)
- [Datos de presas y capacidades](data/source/presas.csv) · [Fuentes](data/source/fuentes.csv)
- [Límites de entidades INEGI](data/source/marco-2025-entidades.zip) · [Tabla de cobertura](data/processed/cobertura-entidades.csv)
- [Código](scripts/mapa.py) · [Google Colab](https://colab.research.google.com/github/alexnavarro2/30daymapchallenge-2026/blob/main/day-26-presas-mexico/dia-26-colab.ipynb)
- [Paquete ZIP completo](dia-26-paquete.zip)
