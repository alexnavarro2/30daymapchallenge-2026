# Día 10/30 · México a escala humana

Cartograma de las 32 entidades de México para el tema **Prompting only** del 30DayMapChallenge 2026. Cada círculo tiene un área proporcional a la población estimada en viviendas particulares habitadas. El mapa geográfico al lado muestra los límites estatales y usa los mismos colores para identificar las cuatro entidades destacadas.

## Datos y método

- Población por entidad, columna de ocupantes del renglón Total / Valor en la hoja 02 del tabulado Vivienda. La suma de las 32 entidades coincide con el total publicado para viviendas particulares habitadas, 130,393,389 personas. El universo incluye a las personas que viven en viviendas particulares habitadas. [Tabulado original del INEGI](https://www.inegi.org.mx/contenidos/programas/eic/2025/tabulados/eic2025_vivienda.xlsx) · [Control nacional por entidad, lámina 7](https://www.inegi.org.mx/contenidos/programas/eic/2025/doc/eic2025_tema_pob_0_14.pdf#page=7)
- Límites de la capa estatal 00ent del Marco Geoestadístico Integrado 2025. La unión usa CVE_ENT. Las cuotas territoriales usan áreas en la proyección equivalente EPSG:6933 y el denominador es la suma de las 32 geometrías. El mapa geográfico usa EPSG:6372 y simplifica el contorno para dibujarlo. [Marco Geoestadístico Integrado 2025](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163061)
- Se construye un cartograma de Dorling. Los círculos parten de puntos dentro de las entidades y se desplazan para evitar solapamientos. Sus radios son proporcionales a la raíz cuadrada de la población y sus posiciones finales son esquemáticas. La tabla de coordenadas usa unidades del dibujo.
- Los insumos del INEGI permiten copia, adaptación y difusión con atribución bajo sus términos de libre uso. El cartograma es de elaboración propia. [Términos de uso del INEGI](https://www.inegi.org.mx/inegi/terminos.html)

## Reproducción

Desde esta carpeta, instala las dependencias con python -m pip install -r requirements.txt y ejecuta python scripts/build_map.py. En Colab, abre el cuaderno, sube resultados-dia-10.zip y ejecuta las celdas en orden.

## Archivos

- [PNG para publicar](maps/dia-10-mexico-a-escala-humana.png) · [SVG vectorial](maps/dia-10-mexico-a-escala-humana.svg)
- [GeoPackage estatal](data/processed/mexico-poblacion.gpkg) · [Tabla de población y territorio](data/processed/poblacion-estatal.csv) · [Coordenadas de los círculos](data/processed/cartograma-coordenadas.csv)
- [Tabulado fuente](data/source/eic2025_vivienda.xlsx) · [Capa estatal fuente](data/source/marco-2025-entidades.zip)
- [Colab](Dia_10_Colab.ipynb) · [Script](scripts/build_map.py) · [Instrucción de producción](PROMPT.md) · [Paquete completo](resultados-dia-10.zip)
