# Día 09/30 · La brecha de internet, estado por estado

Mapa nacional del 30DayMapChallenge 2026 sobre la diferencia entre el porcentaje de viviendas particulares habitadas con internet en localidades de 2 500 habitantes o más y el porcentaje en localidades de menos de 2 500 habitantes, dentro de cada entidad federativa.

La brecha nacional estimada fue de **29.5 puntos porcentuales** (81.7% urbano y 52.2% rural). Sonora registró la mayor brecha puntual, **41.2 puntos** (83.8% urbano y 42.6% rural). Los intervalos aproximados de Sonora y Nuevo León se superponen, por lo que el orden de sus estimaciones puntuales debe interpretarse con cautela.

## Archivos

| Archivo | Contenido |
| --- | --- |
| [Mapa PNG](maps/dia-09-brecha-internet.png) | Imagen de 1080 × 1350 px para publicar |
| [Mapa SVG](maps/dia-09-brecha-internet.svg) | Arte vectorial |
| [CSV estatal](data/processed/brecha-estatal.csv) | Tasas, totales ponderados, tamaño de muestra y precisión aproximada |
| [GeoPackage](data/processed/brecha-estatal.gpkg) | Límites estatales completos con los indicadores, EPSG:6372 |
| [GeoJSON](data/processed/brecha-estatal.geojson) | Límites con los indicadores, geometría simplificada en WGS 84 |
| [Marco estatal original](data/source/marco-2025-entidades.zip) | Componentes de la capa oficial 00ent |
| [Tabulado de vivienda](data/source/eic2025_vivienda.xlsx) | Series oficiales para validar los resultados |
| [Descriptor](data/source/eic2025_micro_fd.xlsx) | Diccionario oficial |
| [Cuaderno Colab](Dia_09_Colab.ipynb) | Reproducción con descarga directa desde INEGI |
| [Paquete](resultados-dia-09.zip) | Fuentes cartográficas, resultados, metodología y código |

## Método

Se usaron los archivos de viviendas de los 32 paquetes estatales de microdatos. El código 1 de TAMLOC identifica localidades de menos de 2 500 habitantes. Los códigos 2 a 5 forman el grupo de 2 500 habitantes o más. Se sumó FACTOR para obtener el total estimado de viviendas en cada grupo y el total estimado con internet (INTERNET = 7). Se incluyeron los códigos 7, 8 y 9 en el denominador y se excluyeron los blancos por pase, tal como se verifica contra el tabulado.

Cada tasa es el total estimado con internet dividido por el total estimado de viviendas del grupo. La brecha resta la tasa rural de la urbana y se expresa en puntos porcentuales. El cálculo nacional reúne los totales ponderados de todas las entidades. Los tamaños de localidad se refieren a localidades individuales y pueden variar dentro de un municipio.

Las hojas 41 y 42 del tabulado oficial presentan, por separado, los márgenes nacionales por tamaño y los totales por entidad. El proceso comprueba que los microdatos reproduzcan el número de viviendas y los porcentajes de disponibilidad y de respuesta no especificada de ambos cuadros. El cruce estatal por tamaño se estima a partir de los microdatos.

La precisión de la brecha se aproxima mediante linealización de Taylor de las dos tasas a la vez, con conglomerados UPM y estratos. La aproximación con reemplazo omite la corrección por población finita. Las áreas censadas aportan a la estimación puntual y se excluyen del cálculo de varianza. Los estratos de una UPM aparecen en la auditoría y no aportan una varianza estimable. Los intervalos aproximados al 90% son cálculos propios. El mapa representa estimaciones puntuales y la tabla incluye sus intervalos para interpretar diferencias pequeñas.

## Fuentes y uso

- INEGI, Encuesta Intercensal 2025, publicada el 22 de septiembre de 2026. [Programa y microdatos](https://www.inegi.org.mx/programas/eic/2025/#microdatos) · [Vivienda](https://www.inegi.org.mx/contenidos/programas/eic/2025/tabulados/eic2025_vivienda.xlsx) · [Descriptor](https://www.inegi.org.mx/contenidos/programas/eic/2025/microdatos/eic2025_micro_fd.xlsx) · [Diseño de la muestra](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=889463931140)
- INEGI, Marco Geoestadístico Integrado 2025, capa estatal 00ent. [Ficha oficial](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163061) · [Archivo integrado original](https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/geografia/marcogeo/794551163061/mg_2025_integrado.zip)
- Los insumos del INEGI se rigen por sus términos de libre uso, que permiten copia, adaptación y difusión con atribución. El mapa y los indicadores cruzados son de elaboración propia. [Términos de uso](https://www.inegi.org.mx/inegi/terminos.html)

## Reproducción

En Colab, abre el cuaderno y sube el paquete ZIP. Para ejecutar localmente desde esta carpeta:

```sh
python -m pip install -r requirements.txt
python scripts/download_microdata.py ./microdatos
python scripts/build_map.py --microdatos ./microdatos
```

El descargador usa curl para recuperar las tablas de viviendas desde los paquetes oficiales del INEGI y conservarlas en ZIP locales. Las tablas de personas y migración quedan fuera del análisis. El script guarda los productos en data/processed y maps.
