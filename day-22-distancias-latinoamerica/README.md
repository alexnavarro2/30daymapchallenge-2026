# Día 22 · ¿Qué tan lejos queda América Latina?

Dos mapas azimutales equidistantes centrados en los aeropuertos Benito Juárez (MEX) y El Dorado (BOG). Cada mapa tiene la misma escala radial y anillos cada 1 000 km hasta 8 000 km.

## Descargas

- [Mapa PNG](maps/que-tan-lejos-america-latina.png) · [SVG](maps/que-tan-lejos-america-latina.svg)
- [Capas GeoPackage](data/processed/distancias-latinoamerica.gpkg) · [Tabla de distancias](data/processed/distancias.csv)
- [Paquete reproducible](dia-22-paquete.zip) · [Código](scripts/build.py) · [Abrir en Colab](https://colab.research.google.com/github/alexnavarro2/30daymapchallenge-2026/blob/main/day-22-distancias-latinoamerica/dia-22-colab.ipynb)

## Datos y método

- [OurAirports](https://ourairports.com/data/), corte del **10 de diciembre de 2026**. Fuente original archivada como `data/source/ourairports.csv`. La última modificación figura en las cabeceras de descarga. OurAirports publica sus datos en el dominio público.
- Se eligió un aeropuerto de referencia por capital en los mismos 20 países soberanos latinoamericanos del Día 21. Se usa Sucre como capital constitucional de Bolivia y Palmerola como aeropuerto de referencia para Tegucigalpa. Las coordenadas representan aeropuertos, que pueden estar fuera del municipio de la capital. El mapa no implica que exista un vuelo directo.
- [Natural Earth a escala 1:50m](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/), límites administrativos de contexto de [dominio público](https://www.naturalearthdata.com/about/terms-of-use/).
- Cada panel aplica la [proyección azimutal equidistante](https://proj.org/en/stable/operations/projections/aeqd.html) al elipsoide WGS84. Las distancias y rumbos se miden desde el aeropuerto central. Los 38 pares dirigidos se calcularon con geodésicas sobre el elipsoide. Cada anillo conecta puntos a la misma distancia geodésica del centro. Las dos capas de anillos se guardan en sus propias proyecciones centradas para evitar cortes de visualización al cruzar el antimeridiano.

## Reproducción

Instala las dependencias con `python -m pip install -r requirements.txt` y ejecuta `python scripts/build.py`. También puedes abrir `dia-22-colab.ipynb` y cargar el paquete ZIP. El GeoPackage contiene aeropuertos, geodésicas, límites y los anillos de ambos centros. El CSV conserva todas las distancias y rumbos.
