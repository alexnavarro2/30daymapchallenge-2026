# Día 14/30 · Un kilómetro cuadrado, cuatro Méxicos

Cuatro recuadros de 1,000 × 1,000 metros, a la misma escala y orientados al norte. Se eligieron por la variedad de trazados urbanos y por la presencia de calles y huellas de edificios en los cuatro extractos.

| Recuadro | Centro WGS 84 (latitud, longitud) | Huellas de edificios incluidas |
|---|---|---:|
| Hermosillo, Sonora | 29.076, −110.960 | 36 |
| Ciudad de México, Centro Histórico | 19.4326, −99.1332 | 1,090 |
| Cuetzalan, Puebla | 20.017, −97.522 | 34 |
| Celestún, Yucatán | 20.859, −90.4025 | 11 |

Los conteos son huellas cartografiadas que intersectan el recuadro. La cobertura de edificios es desigual y los conteos no miden densidad urbana real. Los espacios sin huellas pueden contener construcciones.

## Datos y método

Se usaron extractos XML de la API pública de OpenStreetMap consultados el 3 de diciembre de 2026. Los límites originales de descarga están en el elemento bounds de cada archivo. Se procesaron vías, senderos, huellas cerradas de edificios, parques y láminas de agua de tipo way. En Celestún se usó la línea de costa para delimitar el mar dentro del recuadro. El procesamiento usa una proyección local equivalente de Lambert por sitio. Cada recuadro tiene exactamente 1,000,000 m² en esa proyección y todas las geometrías se recortan a sus bordes. Las capas registran el identificador OSM de la vía original. El GeoPackage contiene el recuadro, las líneas y las áreas de cada sitio, con su respectiva proyección.

Datos © colaboradores de OpenStreetMap, bajo ODbL 1.0. Se aplicó el recorte y la clasificación documentados aquí. El GeoPackage conserva la atribución y se distribuye bajo ODbL. [OpenStreetMap · Derechos de autor y licencia](https://www.openstreetmap.org/copyright)

## Archivos

- [PNG de 1080 × 1350](maps/dia-14-cuatro-mexicos.png) · [SVG vectorial](maps/dia-14-cuatro-mexicos.svg)
- [GeoPackage de 12 capas](data/processed/cuatro-mexicos.gpkg) · [Extractos fuente OSM](data/source/)
- [Script](scripts/build.py) · [Google Colab](Dia_14_Colab.ipynb) · [Paquete completo](resultados-dia-14.zip)

Para reproducir el mapa, instala las dependencias con python -m pip install -r requirements.txt y ejecuta python scripts/build.py. En Colab, abre el cuaderno y sube el ZIP completo.

## Comparar otra localidad

El comando siguiente conserva Hermosillo, Ciudad de México y Cuetzalan. Sustituye Celestún por un recuadro de 1 km² centrado en Mérida. Usa el nombre y las coordenadas WGS 84 de la localidad que quieras comparar, en orden latitud y longitud.

```sh
python scripts/build.py --localidad "Mérida" 20.9674 -89.5926 --salida personalizado
```

El script usa curl para descargar el XML de OpenStreetMap. Guarda el extracto, el PNG, el SVG y el GeoPackage en personalizado. Con la opción --osm ruta/al/extracto.osm puedes repetir el mapa con el mismo extracto o trabajar sin conexión. El extracto debe cubrir todo el recuadro y su elemento bounds se usa para comprobarlo. En el cuaderno de Colab puedes cambiar la tupla LOCALIDAD.

Si un extracto carece de edificios o parques, el programa dibuja las capas disponibles. Para localidades costeras personalizadas se dibuja la línea de costa cuando está disponible. El relleno marino de Celestún usa la orientación documentada para ese recuadro.
