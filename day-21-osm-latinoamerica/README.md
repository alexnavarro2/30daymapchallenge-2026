# Día 21 · ¿Quién está dibujando América Latina?

México ocupa el **3.º lugar de 20** en total, con **274 cuentas activas**, y el **20.º** por población, con **2,08 cuentas por millón de habitantes**.

## Descargas

- [PNG](maps/quien-dibuja-america-latina.png) · [SVG](maps/quien-dibuja-america-latina.svg)
- [Ranking CSV](data/processed/ranking-osm.csv) · [Capas GeoPackage](data/processed/ranking-osm.gpkg)
- [Paquete reproducible](dia-21-paquete.zip) · [Código](scripts/build.py) · [Abrir en Colab](https://colab.research.google.com/github/alexnavarro2/30daymapchallenge-2026/blob/main/day-21-osm-latinoamerica/dia-21-colab.ipynb)

## Fuentes y método

- [HeiGIT ohsomeNow, OpenAPI](https://stats.now.ohsome.org/api/doc.html). Se consultó `/api/stats/country` con `topics=contributor`, sin filtro de hashtag. Se archivó la respuesta para el intervalo semiabierto `[2026-11-30T00:00:00Z, 2026-12-10T00:00:00Z)`, que cubre los diez días completos más recientes al 10 de diciembre de 2026, en UTC. El metadato de HeiGIT registró datos hasta las 21:02:55 UTC del 10 de diciembre. Se conservó también una consulta independiente del 9 de diciembre como comprobación.
- [Banco Mundial, población total SP.POP.TOTL](https://data.worldbank.org/indicator/SP.POP.TOTL). Se usó el mismo año para todos los países, 2025. La API indica una actualización del 11 de noviembre de 2026 para los datos descargados. La población de referencia de México es 131 946 900.
- [Natural Earth 1:50m, países](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/). Límites administrativos en proyección Equal Earth, EPSG:8857. Los límites de representación proceden de Natural Earth y la atribución de ediciones por país procede de HeiGIT.
- Universo de comparación. 20 Estados soberanos latinoamericanos con lengua de origen latino de uso oficial o predominante (español, portugués o francés). Se incluye Haití. Los territorios dependientes y los demás Estados de América y el Caribe aparecen como contexto fuera del ranking.
- La cuenta se deduplica dentro de cada país durante toda la ventana. Una misma cuenta puede aparecer en más de un país si editó en varios. El país se refiere al lugar editado, no a la residencia del colaborador.
- Tasa = cuentas por país × 1 000 000 / población 2025. Se ordena con la tasa sin redondear. Los empates comparten el mejor puesto.

## Atribución y licencias

© Colaboradores de OpenStreetMap, datos abiertos bajo [ODbL](https://www.openstreetmap.org/copyright). Estadísticas agregadas de HeiGIT ohsomeNow. Población del Banco Mundial, [términos para conjuntos de datos](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets). Geometrías de [Natural Earth, dominio público](https://www.naturalearthdata.com/about/terms-of-use/).

## Reproducción

Instala las dependencias con `python -m pip install -r requirements.txt` y ejecuta `python scripts/build.py`. Los insumos archivados permiten reproducir el mapa sin repetir las consultas. El GeoPackage y el CSV con los 20 países se guardan en `data/processed/`. También puedes abrir `dia-21-colab.ipynb` y cargar el ZIP.
