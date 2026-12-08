# Día 16 · México en foco

Mapa nacional de observaciones de naturaleza con fotografía e identificación comunitaria. El indicador divide las observaciones registradas en cada entidad entre su población estimada y multiplica por 100. Los registros pueden proceder de residentes o visitantes.

## Datos y método

- [iNaturalist](https://www.inaturalist.org/) y su [API pública v1](https://api.inaturalist.org/v1/docs/). Consulta del 8 de diciembre de 2026. Se seleccionaron registros georreferenciados con foto y [grado de investigación](https://help.inaturalist.org/en/support/solutions/articles/151000169936), observados y subidos hasta el 7 de diciembre de 2026. La clasificación de calidad corresponde al momento de consulta.
- El ranking usa el total devuelto por la API para cada uno de los 32 lugares estatales de iNaturalist, con todas las licencias de registro. Son conteos independientes por lugar. Los límites que usa iNaturalist para sus consultas pueden diferir de la cartografía del INEGI usada como base visual.
- El denominador procede de la [Encuesta Intercensal 2025, tabulado Vivienda, hoja 02](https://www.inegi.org.mx/contenidos/programas/eic/2025/tabulados/eic2025_vivienda.xlsx). Se extrae la columna de ocupantes de las filas Total / Valor y se une por clave de entidad. El universo es la población estimada en viviendas particulares habitadas. Las 32 estimaciones suman 130,393,389. Se ordena por tasa sin redondear y se muestran números enteros en el mapa y se conserva la precisión en el CSV.
- El mapa dibuja las coordenadas de una muestra del [archivo abierto de iNaturalist en AWS](https://github.com/inaturalist/inaturalist-open-data/blob/main/Metadata/README.md), actualizado el 27 de noviembre de 2026. Se filtra grado de investigación y se verifica la ubicación contra la unión de los polígonos estatales del INEGI. Se deduplican los UUID y se toman las primeras observaciones que cumplen el filtro en el orden del archivo hasta alcanzar el 10% de la suma de los conteos estatales de referencia. Es una muestra no aleatoria con un corte de archivo anterior a la consulta del ranking. La superposición de marcas transparentes muestra concentración visual.
- `naturalista-puntos.csv.gz` contiene UUID, latitud, longitud y fecha de las observaciones dibujadas. La ficha de cada observación se puede abrir en `https://www.inaturalist.org/observations/{observation_uuid}`. Conservamos el archivo original de la cuadrícula como capa auxiliar.
- El GeoJSON de puntos conserva como archivo auxiliar la muestra de hasta 200 registros recientes por entidad con coordenadas públicas y licencia de registro CC0 o CC BY. Esta capa corresponde a la primera versión del proyecto.
- En el GeoJSON auxiliar, cada punto incluye el autor del registro, el taxón, la licencia del registro y un enlace a su página original con la fotografía. El paquete no copia fotografías. Cada fotografía conserva su licencia propia. [Licencias de iNaturalist](https://www.inaturalist.org/pages/help#license)
- Límites base del [Marco Geoestadístico 2025 del INEGI](https://www.inegi.org.mx/temas/mg/), con atribución conforme a sus [términos de libre uso](https://www.inegi.org.mx/inegi/terminos.html). El mapa usa EPSG:3857 y las capas GeoJSON usan WGS 84.

## Archivos

- `data/source/naturalista.json` guarda los conteos y la selección de campos que usó el mapa.
- `data/source/marco-2025-entidades.zip` contiene la capa estatal original del INEGI. El Excel oficial `eic2025_vivienda.xlsx` está en la misma carpeta.
- `data/processed/observaciones.geojson` incluye los puntos de la muestra auxiliar y sus enlaces. `entidades.geojson` incorpora el ranking a la capa estatal y `ranking-estatal.csv` contiene la tabla completa.
- `maps/` contiene PNG de 1080 × 1350 y SVG con los puntos incrustados como ráster. Los límites y el texto son vectoriales.

## Reproducción

Extrae el paquete, instala las dependencias con `python -m pip install -r requirements.txt` y ejecuta `python scripts/build.py`. También puedes abrir `dia-16-colab.ipynb` en Google Colab y subir el ZIP cuando lo solicite.

Para volver a consultar iNaturalist, ejecuta `python scripts/download.py` y luego `python scripts/download_points.py` antes de reconstruir el mapa. La nueva consulta actualiza la copia local del JSON y puede devolver un resultado distinto del archivado.
