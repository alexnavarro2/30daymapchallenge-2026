# Día 01/30 · El mapa invisible del agua en Sonora

**Points · #30DayMapChallenge 2026**

El mapa describe la distribución de 6,198 registros de aprovechamientos subterráneos con `ID_EDO = 26` en la captura disponible. Público urbano es el valor más frecuente del campo `USO`: 3,447 registros (55.6%). Le siguen agrícola (1,146), pecuario (1,139) y otros usos (466).

## Fuentes y fechas

- **CONAGUA, Sistema de Información Geográfica del Agua.** Los registros proceden del [Localizador REPDA (LOCREPDA)](https://sigagis.conagua.gob.mx/locrepda20/), capa [APROV_SUBTERRÁNEOS_NACIONAL, índice 0](https://sigagis.conagua.gob.mx/ArcGIS/rest/services/REPDA_21/A_Subterr%C3%A1neos_enero_2021/MapServer/0). El servicio lleva el corte nominal de **enero de 2021**. La captura de las respuestas del visor se hizo el **20 de noviembre de 2026**. El mapa se elaboró en noviembre de 2026.
- **Natural Earth.** Límites generalizados Admin 1, versión 5.1.1, escala 1:10 millones, [archivo original](https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_1_states_provinces.zip). Sus datos vectoriales están en el [dominio público](https://www.naturalearthdata.com/about/terms-of-use/).

La ficha de la capa de CONAGUA deja vacío el campo de derechos de autor. [CONAGUA enlaza otros productos del REPDA como datos abiertos](https://app.conagua.gob.mx/transparencia/Contenido.aspx?n1=8&n2=212), pero no se verificaron términos de redistribución aplicables a esta captura histórica del servicio cartográfico. Los archivos registro por registro y los mapas se entregan en el paquete local. Verifica los términos de esta capa antes de redistribuirlos públicamente. Los datos de terceros conservan sus condiciones originales.

## Método y cobertura

1. El GeoPackage suministrado conserva dos capas EPSG:4326. La extracción original combinó cuerpos de consulta distintos del HAR, deduplicó por `FID` y reproyectó las geometrías de EPSG:3857 a EPSG:4326. El informe original registra 30,236 filas antes de deduplicar y 29,026 FID únicos.
2. Se verificaron la integridad SQLite, el CRS, los FID únicos y la igualdad de la capa Sonora con el subconjunto administrativo `ID_EDO = 26`. Sonora contiene 6,198 puntos válidos en 6,108 pares de coordenadas exactos y 68 códigos municipales distintos en los atributos.
3. La comparación espacial usa el polígono cartográfico generalizado de Natural Earth. De los registros identificados como Sonora, 6,157 quedan sobre el límite o dentro y 41 fuera. Se conservaron los 41 y se marcaron con `dentro_ne = false`. El indicador mide coincidencia con ese límite generalizado y deja abierta la causa de cada discrepancia.
4. Se normalizó el campo `USO` para agrupar mayúsculas, espacios y tildes. Los tres usos más frecuentes se muestran por separado y las demás etiquetas se agruparon en “Otros usos”. Esta clasificación corresponde al campo `USO`, sin incorporar `USO2` ni `USO3`. Los porcentajes usan 6,198 como denominador. Se usa un símbolo por FID y algunos símbolos se superponen. El dibujo usa una proyección azimutal equidistante centrada en 29.7° N, 111° O. La escala gráfica es aproximada en el encuadre.
5. Diez cuerpos de consulta distintos contienen exactamente 2,500 filas. Esto es compatible con truncamiento. La prueba de conteo del servicio no devolvió un conteo JSON verificable. La cobertura estatal y nacional queda sin establecer, y los espacios con pocos puntos deben leerse en ese contexto. Los conteos describen registros de la captura. El mapa no estima extracción, disponibilidad, pozos físicos únicos ni vigencia actual de los derechos.

Consulta [la auditoría reproducible](data/processed/audit.json) y [el informe de la captura](data/source/validacion.json).

## Inventario del paquete local

| Ruta | Contenido |
| --- | --- |
| `data/source/LOCREPDA_HAR.gpkg` | GeoPackage original sin cambios. Capas `subterraneos_captura` y `subterraneos_sonora` |
| `data/source/subterraneos_{captura,sonora}.csv` | Ambos CSV originales con coordenadas WGS84 |
| `data/source/natural-earth-admin1.zip` | Shapefile original de límites de referencia |
| `data/processed/sonora.gpkg` | Tres capas EPSG:4326. `aprovechamientos_sonora`, `limite_sonora` y `limites_contexto` |
| `data/processed/*.geojson` | Las tres capas procesadas en archivos individuales |
| `maps/sonora-day-01.{png,svg,pdf}` | Póster vertical de 1080 × 1350 píxeles y versiones vectoriales |
| `Day_01_Sonora.ipynb` | Notebook para Google Colab |
| `scripts/build_map.py` | Auditoría, exportación GIS y renderizado |
| `scripts/extraer_locrepda_har.py` | Extracción original, si se dispone del HAR |

## Reproducción

En [Google Colab](https://colab.research.google.com/) sube [Day_01_Sonora.ipynb](Day_01_Sonora.ipynb), ejecuta las celdas y selecciona `day-01-sonora.zip` cuando se solicite. El notebook ejecuta el mismo script que se usa localmente, muestra el PNG y ofrece un ZIP con los resultados regenerados.

Desde esta carpeta, con Python 3.11 o posterior:

```sh
python -m pip install -r requirements.txt
python scripts/build_map.py
```

Para reconstruir desde el HAR original si lo tienes, ejecuta `python scripts/extraer_locrepda_har.py captura.har nueva_carpeta`. La reproducción del mapa comienza en el GeoPackage entregado. El HAR original con los cuerpos de respuesta no está entre los archivos disponibles.

## English summary

The poster maps 6,198 groundwater-use records tagged as Sonora in a partial snapshot from CONAGUA's LOCREPDA viewer. The nominal data vintage is January 2021. The viewer responses were captured on November 20, 2026. Public urban use is the most frequent primary-use label (3,447 records, 55.6%). Coverage is unverified, and the records describe the supplied capture rather than present-day water withdrawals. The original capture, processed GIS layers and poster are available in the local package. Public redistribution terms for this exact CONAGUA layer remain unverified.
