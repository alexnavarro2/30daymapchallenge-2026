# Día 23 · América Latina en una taza

Comparación de la producción y del consumo interno de café en América Latina. Para la temporada 2026/27, México ocupa el quinto lugar en producción (4,135 millones de sacos de 60 kg) y el octavo por consumo interno por habitante (1,47 kg de café verde equivalente), entre los 18 países con estimación utilizable. Brasil lidera ambas medidas.

## Descargas

- [Mapa PNG](maps/america-latina-en-una-taza.png) · [SVG](maps/america-latina-en-una-taza.svg)
- [Capas GeoPackage](data/processed/cafe-latinoamerica.gpkg) · [Tabla CSV](data/processed/cafe-latinoamerica.csv)
- [Paquete reproducible](dia-23-paquete.zip) · [Código](scripts/build.py) · [Abrir en Colab](https://colab.research.google.com/github/alexnavarro2/30daymapchallenge-2026/blob/main/day-23-cafe-latinoamerica/dia-23-colab.ipynb)

## Fuentes y metodología

- [USDA FAS, Production, Supply and Distribution (PSD)](https://apps.fas.usda.gov/psdonline/). Se descargó [el ZIP oficial de café](https://apps.fas.usda.gov/psdonline/downloads/psd_coffee_csv.zip) el 10 de diciembre de 2026. Los registros de la temporada 2026/27 identifican julio de 2026 como mes de publicación. El [informe de julio](https://apps.fas.usda.gov/psdonline/circulars/2026/07/coffee.pdf) anuncia el siguiente informe para el 16 de diciembre. Las cifras de 2026/27 son pronósticos.
- Se usa el producto `0711100` y los atributos `Production` y `Domestic Consumption`. Ambos vienen en miles de sacos de 60 kg. La cosecha se muestra en millones de sacos. El consumo interno se multiplica por 60 000 y se divide entre la población para obtener kg por persona en equivalente de café verde. Es una estimación de consumo interno del balance, no una encuesta de tazas consumidas. Las temporadas comerciales nacionales pueden comenzar en meses distintos.
- La población de 2025 para los 20 países proviene del [Banco Mundial, SP.POP.TOTL](https://data.worldbank.org/indicator/SP.POP.TOTL).
- El archivo PSD registra todos los atributos de Haití y Paraguay en cero para la temporada. Se conservan los ceros originales en la tabla, se consideran balances sin estimación utilizable y se excluyen del ranking. Los ceros de producción se conservan cuando el balance del país sí tiene otros valores. Los puestos se calculan con valores sin redondear y se comparten en caso de empate.
- Los límites son de [Natural Earth 1:50m](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/), de [dominio público](https://www.naturalearthdata.com/about/terms-of-use/), en Equal Earth (EPSG:8857).

## Reproducción

Instala las dependencias con `python -m pip install -r requirements.txt` y ejecuta `python scripts/build.py`, o abre `dia-23-colab.ipynb` en Colab y carga el ZIP. Se incluyen el archivo original del USDA, la población, los límites, el GeoPackage, el CSV y el mapa en PNG y SVG.
