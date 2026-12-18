# Día 27/30 · México en piezas de dominó

Tema: Nueva herramienta. Escena 3D y animación creadas con Blender 4.5.17 LTS, utilizando Python y datos geográficos oficiales.

## Datos y resultados

La Encuesta Intercensal 2025 (EIC), levantada en octubre–noviembre de 2025 y divulgada el 22 de septiembre de 2026, estima la población en viviendas particulares habitadas. Se utilizó el indicador POBTOT, estimador Valor, para los totales municipales (CVE_MUN distinta de 000 y CVE_LOC=0000). Se validaron 2,478 claves únicas, una unión 1:1 con los límites municipales y una suma igual al total nacional publicado: 130,393,389 habitantes. Los tres mayores según la estimación puntual municipal son Tijuana, 1,999,816; Iztapalapa, 1,877,417; y León, 1,811,061. El universo excluye a residentes en viviendas colectivas. Las estimaciones de encuesta tienen incertidumbre y las diferencias cercanas no implican necesariamente significancia estadística.

## Fuentes

- INEGI, Encuesta Intercensal 2025, principales resultados por localidad de 50,000 y más habitantes, conjunto 105 (incluye totales nacionales, estatales y municipales). [Programa](https://www.inegi.org.mx/programas/eic/2025/) · [ZIP oficial de datos abiertos](https://www.inegi.org.mx/contenidos/programas/eic/2025/datosabiertos/conjunto_de_datos_eic2025_105_csv.zip). El ZIP incluye el descriptor y metadatos.
- INEGI, Marco Geoestadístico Integrado 2025, capas 00mun y 00ent. [Ficha oficial](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163061) · [Descarga original](https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/geografia/marcogeo/794551163061/mg_2025_integrado.zip). Se incluyen las dos capas originales extraídas de la distribución.
- Los insumos de INEGI se reutilizan con atribución de acuerdo con los [Términos de libre uso de INEGI](https://www.inegi.org.mx/inegi/terminos.html).
- [Blender 4.5 LTS](https://www.blender.org/releases/4-5/).

## Método de visualización

1. Unión territorial mediante CVEGEO de cinco dígitos. Proyección EPSG:6372.
2. Se calcula un punto interior por municipio. Para facilitar la lectura, se ubican las fichas en una retícula libre de colisiones en pie, con celdas de 8 × 10 km. El desplazamiento mediano es 3.83 km y el máximo 47.45 km. Las posiciones de la escena son esquemáticas; las capas GIS conservan las referencias originales.
3. Altura en las unidades del modelo: 0.12 + 1.70 × raíz cuadrada de (POBTOT / POBTOT máxima). Esta transformación evita que las fichas de municipios pequeños desaparezcan. Los colores indican cinco clases de población. Los puntos decorativos de cada ficha no codifican una variable.
4. La caída va de oeste a este, según la coordenada X de la escena, y se anima rotando cada objeto 82 grados sobre su base. Es una coreografía ilustrativa programada con fotogramas clave; las fichas pueden solaparse en la caída y no hay simulación física ni causalidad entre municipios.
5. El acercamiento en la animación se centra en la región central y muestra los detalles de las fichas. El póster y el video se componen con los fotogramas reales de Blender.

El GeoPackage contiene los polígonos municipales generalizados a 250 m con los atributos, y puntos interiores geográficos calculados sobre las geometrías originales. Las geometrías completas del Marco se incluyen en el ZIP de fuente. La tabla CSV incluye las coordenadas geográficas originales en metros y las coordenadas esquemáticas, atributos y tiempo de caída, y el archivo JSON contiene los datos simplificados de base de la escena.

## Reproducción

1. Instalar las dependencias: `python -m pip install -r requirements.txt`.
2. Ejecutar `python scripts/preparar.py`.
3. Con Blender 4.5 LTS instalado, ejecutar `blender -b -t 6 --python scripts/escena_blender.py -- --animar`. El render Workbench requiere un entorno gráfico compatible con Blender.
4. Ejecutar `python scripts/componer.py` para producir el PNG final y el MP4 vertical de 1080 × 1350.

El cuaderno de Google Colab reproduce el procesamiento GIS y prepara los archivos de la escena. Incluye una celda opcional para descargar Blender y renderizar bajo Linux; su disponibilidad depende del entorno gráfico de Colab. La ejecución local fue verificada de extremo a extremo en Blender 4.5.17 para Apple Silicon. El archivo BLEND permite editar y reproducir la animación sin reconstruir los datos.

## Archivos

- [Póster PNG](maps/dia-27-mexico-domino.png)
- [Animación MP4](maps/dia-27-mexico-domino.mp4)
- [Escena editable de Blender](maps/mexico-domino.blend)
- [GeoPackage](data/processed/domino-municipios.gpkg) · [CSV](data/processed/domino-municipios.csv) · [Auditoría](data/processed/auditoria.json)
- [Población original](data/source/eic2025-105.zip) · [Límites municipales](data/source/marco-2025-municipios.zip) · [Límites estatales](data/source/marco-2025-entidades.zip)
- [Abrir notebook en Google Colab](https://colab.research.google.com/github/alexnavarro2/30daymapchallenge-2026/blob/main/day-27-domino-mexico/dia-27-colab.ipynb) · [Notebook descargable](dia-27-colab.ipynb) · [Scripts](scripts/) · [Paquete reproducible](dia-27-paquete.zip)
