# Día 15 · México bajo cero

Dos vistas de la elevación de México, con la misma escala e iluminación. En la segunda se aplica z′ = −z. Los dos cortes muestran cómo cambia el perfil de la Sierra Madre Occidental y del Eje Neovolcánico.

- [Mapa PNG de 1080 × 1350](maps/dia-15-mexico-bajo-cero.png)
- [Mapa SVG](maps/dia-15-mexico-bajo-cero.svg), con sombreado ráster incrustado y trazos y gráficos vectoriales
- [Cuaderno de Google Colab](dia-15-colab.ipynb)
- [Código](scripts/build.py)
- [Paquete reproducible](dia-15-paquete.zip)

## Fuentes y uso

- **Elevación.** NOAA NCEI, ETOPO 2022, cuadrícula de 60 segundos de arco, metros respecto a EGM2008. El NetCDF incluido es la descarga regional entre 13° y 34° N y 119° y 85° O, solicitada en longitudes 241° a 275° E. Los metadatos permiten el uso y la redistribución gratuitos y señalan que los datos no están destinados a usos legales. [Producto NOAA](https://www.ncei.noaa.gov/products/etopo-global-relief-model) · [Metadatos y condiciones](https://oceanwatch.pifsc.noaa.gov/erddap/info/ETOPO_2022_v1_60s/index.html) · [Descarga exacta](https://oceanwatch.pifsc.noaa.gov/erddap/griddap/ETOPO_2022_v1_60s.nc?z%5B(13):(34)%5D%5B(241):(275)%5D)
- **Límites.** INEGI, Marco Geoestadístico 2025, capa nacional de áreas geoestadísticas estatales. Fuente y edición atribuidas conforme a los términos del INEGI. [Producto](https://www.inegi.org.mx/temas/mg/) · [Términos de libre uso](https://www.inegi.org.mx/inegi/terminos.html)

## Método

Se reproyecta ETOPO mediante interpolación bilineal a México ITRF2008 / LCC (EPSG:6372), con celdas de 2 km. Las 32 entidades definen la máscara terrestre de las dos cuadrículas. La comparación usa un azimut de 315°, altura de luz de 30° y exageración vertical de 12× para el sombreado. Los paneles usan proyección ortográfica, cámara a 30° sobre el horizonte y azimut de −78°, escala vertical exagerada y colores distintos para identificar cada superficie. Se muestra una malla muestreada cada 6 km; los GeoTIFF mantienen las celdas de 2 km. La exageración visual no modifica los valores guardados.

Cada corte sigue un segmento recto en la proyección del mapa. Se muestrean 210 puntos por corte en la celda que los contiene. Las distancias se miden en el plano proyectado. Los perfiles representan transectos y su resolución limita el detalle que pueden mostrar.

`data/source/` contiene el NetCDF y el ZIP estatal originales. `data/processed/` incluye ambos GeoTIFF, las entidades reproyectadas en GeoPackage y los perfiles en CSV con coordenadas proyectadas y elevaciones en metros.

## Reproducción

Descarga el paquete y súbelo cuando el cuaderno de Colab lo solicite. Para ejecutar localmente, extrae el paquete y ejecuta `python -m pip install -r requirements.txt` seguido de `python scripts/build.py` desde el directorio extraído.
