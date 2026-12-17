# Día 25 · América Latina sobre un mantel

El tamaño de cada marca de taza representa la producción de café y el tono indica el consumo interno por habitante. La posición de los países es esquemática, con espacio adicional en Centroamérica y el Caribe para que se lean las marcas. Se cubren los mismos 20 países del Día 23.

## Fuentes y método

- [USDA, informe del 16 de diciembre de 2026](https://fas-prod.azureedge.us/data/coffee-world-markets-and-trade-12162026) y [archivo oficial PSD de café](https://apps.fas.usda.gov/psdonline/downloads/psd_coffee_csv.zip), descargado el 17 de diciembre. La comparación usa el archivo de julio archivado en el Día 23 y el de diciembre. Ambos cortes corresponden al pronóstico de la temporada 2026/27.
- Se comparan los atributos Production y Domestic Consumption del producto 0711100. Para consumo por habitante, se convierten miles de sacos de 60 kg a kg en equivalente de café verde y se dividen entre la misma población 2025 de [Banco Mundial](https://data.worldbank.org/indicator/SP.POP.TOTL) en ambos cortes.
- Haití y Paraguay tienen balances con todos sus atributos en cero y se muestran con una cruz. El ranking usa los 18 balances con valores utilizables. Los países con producción cero y consumo registrado se muestran con un punto. Los puestos se calculan antes de redondear.
- La superficie encerrada por el contorno de referencia de cada anillo es proporcional a la producción. La textura de la marca varía con una semilla fija. El GeoPackage usa límites de [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/).

## Resultado

México conserva el 5.º lugar en producción, con 4,135 millones de sacos de 60 kg, y el 8.º en consumo por habitante, con 1,47 kg. Los valores de México coinciden en ambos cortes. Entre las revisiones regionales, la producción de Brasil sube de 71,9 a 72,5 millones de sacos.

## Reproducción

Instala dependencias con `python -m pip install -r requirements.txt` y ejecuta `python scripts/build.py`. En Colab, abre `dia-25-colab.ipynb` y carga el paquete ZIP. Se incluyen ambos cortes, los límites, el GeoPackage y la tabla comparativa.
