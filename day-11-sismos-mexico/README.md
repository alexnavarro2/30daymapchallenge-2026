# Día 11/30 · México en 30 segundos de sismos

Sonificación de 230 registros de magnitud 4.0 o superior de México y alrededores, del 1 de enero al 31 de diciembre de 2025 en UTC. La ventana de consulta abarca 14°–33° N y 119°–86° O. Incluye epicentros mar adentro y en países vecinos. La selección refleja el catálogo, los filtros y el umbral especificados.

## Fuentes

- U.S. Geological Survey, Earthquake Catalog, consulta efectuada el 30 de noviembre de 2026. El CSV fuente incluido es un extracto de la respuesta. Conserva las filas con red, fuente de magnitud y fuente de localización USGS, identificadas con el código us. Se conservaron los campos originales. Los datos producidos por el USGS son de dominio público en EE. UU. y se atribuyen al organismo. [Consulta exacta en CSV](https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=2025-01-01&endtime=2026-01-01&minlatitude=14&maxlatitude=33&minlongitude=-119&maxlongitude=-86&minmagnitude=4&eventtype=earthquake&orderby=time-asc) · [Condiciones del USGS](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)
- INEGI, Marco Geoestadístico Integrado 2025, capa estatal 00ent. Su reutilización requiere reconocer la fuente. [Ficha oficial](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163061) · [Términos del INEGI](https://www.inegi.org.mx/inegi/terminos.html)
- La descarga del catálogo del Servicio Sismológico Nacional no respondió durante la preparación. El conjunto utilizado procede del USGS.

## Cómo se hizo

Se comprobó la unicidad del identificador, el rango de fechas, los límites espaciales, el umbral de magnitud y la procedencia. La hora UTC de cada evento determina el segundo en el video mediante una escala lineal de 365 días a 30 segundos. Cada epicentro se acumula en pantalla y recibe un anillo momentáneo al aparecer.

Se generó un pulso senoidal sintetizado por evento, con duración de hasta 130 ms. La frecuencia pasa de 920 Hz a 170 Hz al aumentar la profundidad de 0 a 300 km. Fuera de ese tramo se mantiene la frecuencia del extremo correspondiente. La amplitud base aumenta con la magnitud antes de mezclar y normalizar todos los pulsos. El audio se generó a partir de datos de catálogo. Los puntos se colorean en tres rangos de profundidad y su tamaño se calcula con el cuadrado de la magnitud menos tres.

El PNG resume el año con todos los epicentros y el conteo mensual. El GeoPackage contiene los epicentros y la capa estatal. Las magnitudes conservan su tipo original y los conteos describen la selección, con las limitaciones de detección y cobertura del catálogo.

## Archivos

- [Video vertical con audio](maps/dia-11-mexico-en-30-segundos.mp4) · [Audio WAV](maps/dia-11-sonificacion.wav)
- [PNG de 1080 × 1350](maps/dia-11-mexico-en-30-segundos.png) · [SVG](maps/dia-11-mexico-en-30-segundos.svg)
- [GeoPackage](data/processed/epicentros-2025.gpkg) · [GeoJSON](data/processed/epicentros-2025.geojson) · [CSV procesado](data/processed/epicentros.csv)
- [Extracto fuente del USGS](data/source/usgs-2025.csv) · [Capa fuente del INEGI](data/source/marco-2025-entidades.zip)
- [Paquete completo](resultados-dia-11.zip) · [Cuaderno para Google Colab](Dia_11_Colab.ipynb) · [Script](scripts/build.py)

Para reproducir el proyecto, instala las dependencias con python -m pip install -r requirements.txt y ejecuta python scripts/build.py. En Colab, abre el cuaderno y sube el paquete ZIP cuando se solicite.
