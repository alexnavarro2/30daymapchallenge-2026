# Día 19 · ¿Hacia dónde va el olor?

Comparación nacional de dos periodos de viento y de las localidades ubicadas en un sector a sotavento de sitios de disposición final de residuos sólidos urbanos.

## Fuentes y periodos

- **Viento a 10 m.** NOAA CORe, compuestos vectoriales medios de junio–agosto y septiembre–noviembre de 2026. Noviembre era el mes más reciente publicado para CORe en WRIT el 10 de diciembre de 2026. Cada componente se descargó en NetCDF. El archivo `core-consultas.json` conserva las cuatro consultas. Datos proporcionados por NOAA Physical Sciences Laboratory, Boulder, Colorado, Estados Unidos. [CORe y condiciones de uso](https://psl.noaa.gov/data/gridded/data.corepublic.html) · [Servicio WRIT](https://psl.noaa.gov/data/atmoswrit/map/)
- **Sitios.** INEGI, Información sobre la gestión municipal de los residuos sólidos urbanos 2023, vinculada al CNGMD 2023 y a su referencia de 2022. El archivo incluye 2,250 registros distribuidos en 31 entidades. La edición estadística CNGMD 2025, con referencia 2024, se publicó en 2026. La capa de 2023 fue la publicación nacional más reciente con coordenadas verificadas en esta búsqueda. Se conservan 1,995 registros de posición definida para el cruce y 255 de posición aproximada para referencia visual. [Ficha geoespacial](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551132203) · [ZIP original](https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/geografia/tematicas/residuos_solidos_urbanos/794551132203_s.zip) · [CNGMD 2025](https://www.inegi.org.mx/programas/cngmd/2025/)
- **Localidades y límites.** Localidades habitadas con punto y población positiva del ITER 2020 y límites del Marco Geoestadístico 2025, ambos del INEGI. Se excluyen los renglones de totales y las localidades agrupadas sin punto individual. [ITER 2020](https://www.inegi.org.mx/programas/ccpv/2020/#datos_abiertos) · [Marco Geoestadístico](https://www.inegi.org.mx/temas/mg/) · [Términos de libre uso](https://www.inegi.org.mx/inegi/terminos.html)

## Método

El script interpola las componentes este y norte del viento medio de CORe en cada sitio desde su malla regional de aproximadamente 1.9°. Convierte la resultante en rumbo de destino, medido en grados desde el norte verdadero. Se omiten resultantes inferiores a 0.5 m/s. Se identifica cada localidad con centro a una distancia geodésica mayor que cero y menor o igual a 5 km y cuyo rumbo difiere a lo sumo 30° del vector. Los conteos nacionales deduplican la clave de localidad dentro de cada periodo. El ejemplo muestra el relleno sanitario de Tlanalapa, Hidalgo (13072001DF), al noreste de la Ciudad de México. Entre junio–agosto y septiembre–noviembre de 2026, el rumbo medio pasa de 247.6° a 229.5°, un giro de 18.1° hacia el sur. Los sectores contienen una y tres localidades respectivamente. La línea discontinua del segundo recuadro conserva el rumbo del primer periodo como referencia.

Las líneas de flujo del mapa nacional siguen el campo de viento medio interpolado para cada periodo, también sobre el mar cerca de la costa.

El radio de 5 km y el ángulo de 30° son parámetros ilustrativos. El viento medio regional puede diferir del viento local. La geometría describe dirección y cercanía y no estima concentraciones, olores, exposición de personas ni la operación actual de un sitio. Los resultados son sensibles al periodo, la resolución espacial de CORe y las fechas de las capas geográficas.

## Reproducción

El paquete incluye los cuatro NetCDF, los ZIP del INEGI, el GeoPackage con sitios, sectores y localidades, los cruces como CSV, el mapa en PNG y SVG, el script y el cuaderno para Google Colab.

Extrae el ZIP y ejecuta `python -m pip install -r requirements.txt` seguido de `python scripts/build.py`. En Google Colab, abre `dia-19-colab.ipynb` y carga el paquete cuando lo solicite. Para volver a consultar los cuatro compuestos, ejecuta `python scripts/download_wind.py`.
