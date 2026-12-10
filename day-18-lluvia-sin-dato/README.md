# Día 18 · ¿No llovió o faltó el dato?

Mapa nacional de los ceros publicados y los datos faltantes de precipitación en 95 estaciones mexicanas. El mapa principal presenta el último día con un valor aceptado en la descarga. El gráfico compara los meses cerrados de enero a noviembre sobre el mismo conjunto de estaciones.

## Fuentes y corte

- **NOAA NCEI, Synoptic Summary of the Day v2.** Se consultaron el 10 de diciembre de 2026 todos los CSV de 2026 con identificador mexicano `MX`. El ZIP conserva los 95 CSV originales. El inventario XML conserva los nombres y fechas de modificación publicados por NOAA. Se usa el total diario en mm de los resúmenes sinópticos, referidos a días UTC. NOAA destaca que estas series pueden subestimar la precipitación diaria. [Ficha, cita y condiciones de uso](https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc:C01690/html) · [Catálogo de descarga](https://www.ncei.noaa.gov/oa/synoptic-summary-of-the-day/index.html#v2/access/by-year/2026/csv/) · [Documentación de códigos](https://www.ncei.noaa.gov/oa/synoptic-summary-of-the-day/v2/doc/ssodv2_DOCUMENTATION.pdf)
- **INEGI.** Marco Geoestadístico 2025 para límites estatales. [Fuente](https://www.inegi.org.mx/temas/mg/) · [Términos de libre uso](https://www.inegi.org.mx/inegi/terminos.html)
- **Fuentes comparadas.** Se descargó GHCN-Daily del 10 de diciembre. El extracto PRCP mexicano tuvo 597 filas de 52 estaciones con datos hasta el 5 de diciembre y todas llevaban código H. El SSOD v2 aportó fechas más recientes y distingue los ceros publicados de las filas ausentes. Las solicitudes a archivos CSV históricos del SIH de CONAGUA devolvieron redirecciones repetidas o un error de acceso. [GHCN-Daily, archivo anual](https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_year/2026.csv.gz) · [CONAGUA, catálogo SIH](https://sih.conagua.gob.mx/climas.html)

## Clasificación

Se acepta un total de precipitación no negativo con código numérico 1 a 24, que indica el número de reportes horarios sumados, o con los códigos D, F o G para acumulaciones que cubren 24 horas. Los códigos subdiarios A, B, C y E, los códigos H e I, y los centinelas negativos se excluyen. Los ceros de reportes horarios representan el total publicado de los reportes incluidos por NOAA. El número de reportes puede ser menor que 24.

Para el último día, un total positivo se clasifica como precipitación, un total cero como cero registrado y la ausencia de un total aceptado como sin dato válido. Para el gráfico mensual:

- **Con precipitación.** Todos los días tienen un total aceptado y la suma supera cero.
- **Cero registrado.** Todos los días tienen un total aceptado y la suma es cero.
- **Registro incompleto.** Al menos un día tiene un total aceptado y falta uno o más días.
- **Sin dato válido.** Ningún día tiene un total aceptado.

El acumulado queda vacío si falta algún día. Los estados del gráfico se refieren a la disponibilidad en la descarga y pueden cambiar si NOAA agrega observaciones. La cobertura corresponde a las estaciones de SSOD v2, una selección de la red meteorológica mexicana.

## Archivos y reproducción

El ZIP contiene el PNG 1080 × 1350, SVG, GeoPackage y CSV del último día, tabla estación-mes, archivos originales de las estaciones y su inventario, límites estatales, scripts y cuaderno. El GeoPackage usa EPSG:6372.

Extrae el ZIP, ejecuta `python -m pip install -r requirements.txt` y después `python scripts/build.py`. En Google Colab, abre `dia-18-colab.ipynb` y sube el ZIP cuando se solicite. Para renovar los datos NOAA, ejecuta `python scripts/download_ssod.py` antes de reconstruir el mapa.
