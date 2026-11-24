# Día 02/30 · Sonora más allá del asfalto

**Líneas · #30DayMapChallenge 2026**

![Póster del Día 02](maps/sonora-day-02.png)

Mapa de las carreteras y caminos que la Red Nacional de Caminos 2025 registra en Sonora. Las líneas se colorean por el campo de administración y las barras resumen la longitud por administración y recubrimiento.

## Fuentes

- [Red Nacional de Caminos 2025](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163030), INEGI, SICT e IMT. Paquete GeoPackage, capa `red_vial`. [Diccionario de datos](https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/nueva_estruc/889463927457.pdf).
- [Marco Geoestadístico 2025, Sonora](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163061), INEGI. Área geoestadística estatal 26, archivo `26ent.shp`.
- Descargas oficiales. [RNC 2025](https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/geografia/caminos/2025/794551163030_gpk.zip) y [Marco Geoestadístico de Sonora](https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/geografia/marcogeo/794551163061/26_sonora.zip). [Términos de Libre Uso de INEGI](https://www.inegi.org.mx/inegi/terminos.html).

## Método

Se seleccionaron los registros de tipo `Carretera` y `Camino`, se recortó su geometría al polígono geoestadístico de Sonora y se conservaron los tramos con longitud positiva. Se excluyeron calles, veredas, enlaces y demás tipos viales. Se incluyeron todas las condiciones de operación presentes en los tipos seleccionados. La longitud se calculó geodésicamente sobre el elipsoide WGS84 después del recorte.

El número de tramos es el número de identificadores `ID_RED` distintos. Un itinerario puede contener muchos tramos y las calzadas separadas se cuentan cuando la RNC las representa por separado. La categoría «Camino» sigue el atributo `TIPO_VIAL`. «Municipal» sigue el campo `ADMINISTRA`, al igual que «Federal» y «Estatal». Se agruparon los valores «Otro» y «Particular» para el póster. Las categorías de recubrimiento siguen el campo `RECUBRI`. Los datos de origen se conservan en el GeoPackage procesado.

## Archivos

- `maps/sonora-day-02.png` · Póster de 1080 × 1350 px.
- `maps/sonora-day-02.svg` y `maps/sonora-day-02.pdf` · Versiones vectoriales.
- `data/processed/red-vial-sonora.gpkg` · Red recortada y límite estatal.
- `data/processed/*.csv` · Kilómetros y tramos por administración, por recubrimiento y por la combinación de ambos con el tipo de vía.

Para reproducir el mapa, guarda ambos ZIP en `data/source` con los nombres `RNC_2025_INEGI.gpk.zip` y `Marco_Geoestadistico_2025_Sonora.zip`. Instala las dependencias con `python -m pip install -r requirements.txt` y ejecuta `python scripts/build_map.py`. Se requiere espacio temporal para descomprimir el GeoPackage nacional.
