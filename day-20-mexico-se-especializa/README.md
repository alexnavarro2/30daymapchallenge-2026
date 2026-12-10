# Día 20 · México se especializa

Mapa nacional del #30DayMapChallenge 2026. Cada hexágono de 24 km entre caras (aproximadamente 499 km²) muestra el sector que más destaca frente a la mezcla de establecimientos del país.

## Descargas

- [Mapa PNG](maps/mexico-se-especializa.png) · [SVG](maps/mexico-se-especializa.svg)
- [Capas GIS en GeoPackage](data/processed/mexico-se-especializa.gpkg) · [Tabla por hexágono](data/processed/sectores-por-hexagono.csv)
- [Paquete reproducible](dia-20-paquete.zip) · [Código](scripts/build.py) · [Abrir en Colab](https://colab.research.google.com/github/alexnavarro2/30daymapchallenge-2026/blob/main/day-20-mexico-se-especializa/dia-20-colab.ipynb)
- [Descargas originales del DENUE y huellas de la edición](data/processed/fuentes-denue.json)

## Fuentes

- [INEGI, boletín DENUE 11/2026](https://inegi.org.mx/contenidos/saladeprensa/boletines/2026/denue/DENUE2026_11.pdf), publicado el 25 de noviembre de 2026. El boletín reporta 6 148 247 establecimientos. Se usan los 33 ZIP de [Descarga masiva del DENUE](https://www.inegi.org.mx/app/descarga/?ti=6), uno por entidad y dos para el Estado de México. `data/processed/fuentes-denue.json` documenta las URL, las huellas SHA-256 y los conteos por archivo.
- [INEGI, Marco Geoestadístico 2025](https://www.inegi.org.mx/temas/mg/), capa de entidades. El archivo de límites utilizado se incluye en `data/source/marco-2025-entidades.zip`.
- [Términos de Libre Uso de la Información del INEGI](https://www.inegi.org.mx/inegi/terminos.html).

## Método

1. Verificar edición, entidad y unicidad de los identificadores. Comparar el total con el boletín del INEGI. La referencia nacional incluye todos los establecimientos de la descarga.
2. Proyectar las coordenadas plausibles en Albers de área equivalente y asignar cada punto al centro hexagonal más cercano. Los sectores corresponden a los dos primeros dígitos del código SCIAN, agrupados en 31–33 para manufacturas y 48–49 para transporte.
3. Dividir la participación de cada sector en el hexágono entre su participación nacional. Por ejemplo, si el sector representa el 12 % del hexágono y el 4 % de México, su cociente de localización es 3.
4. Colorear por el sector elegible con el mayor cociente. Se exige al menos 50 establecimientos por hexágono, 10 en el sector, 3 % de participación local y un cociente de al menos 1.30. Los empates se resuelven por mayor conteo del sector y luego por código SCIAN ascendente. El gris identifica hexágonos con establecimientos en los que ningún sector pasa todos los filtros. El fondo muestra el territorio sin establecimientos cartografiados.

El resultado describe la composición de los establecimientos registrados. Los cocientes dependen de la escala de la malla y de los filtros. El DENUE excluye localidades rurales muy pequeñas y las unidades de producción agropecuaria objeto del Censo Agropecuario. [Cobertura del directorio](https://www.inegi.org.mx/app/mapa/denue/default.aspx) · [Documento metodológico](https://www.inegi.org.mx/contenidos/temas/directorio/doc/metodologia.pdf#page=10). El mapa no estima empleo, producción ni ventas.

## Resultados verificados

Los 6 148 247 establecimientos fueron asignados a 2 571 hexágonos. En 1 245, al menos un sector cumplió los filtros. Manufacturas fue el sector destacado en 296 celdas, el mayor conteo entre los sectores.

## Reproducción

Abre `dia-20-colab.ipynb` en Google Colab y carga el paquete reproducible. El cuaderno descarga los ZIP del DENUE desde los enlaces oficiales y verifica que coincidan con las huellas de esta edición antes de generar el mapa.

En local, instala las dependencias con `python -m pip install -r requirements.txt`, coloca los ZIP oficiales en `data/source/` y ejecuta `python scripts/build.py`. Los enlaces del DENUE sirven la edición vigente y podrían cambiar. Conserva los ZIP de noviembre de 2026 para reproducciones futuras.
