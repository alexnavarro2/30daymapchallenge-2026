# Día 24 · México, sin escalas

Rutas de servicio regular entre México y América Latina, con Belice incluido como parte de Centroamérica. El grosor de la línea indica pasajeros registrados en ambos sentidos.

## Fuentes y método

- [Catálogo oficial AFAC](https://www.gob.mx/afac/acciones-y-programas/estadisticas-280404) y [archivo de origen–destino de octubre de 2026](https://www.gob.mx/cms/uploads/attachment/file/1118403/sase-octubre-2026-27112026.xlsx), último corte por par de ciudades localizado en el catálogo al 17 de diciembre de 2026. La comparación usa el mismo mes del [archivo oficial de 2025](https://www.gob.mx/cms/uploads/attachment/file/1055167/sase-diciembre-2025-05022026h.xlsx).
- Se usa la hoja REG INT de ambos libros y la columna de pasajeros de octubre. Se suman los sentidos de cada par y se trazan los pares con pasajeros en octubre de 2026. La tabla incluye también las rutas con pasajeros solo en el mes de referencia de 2025.
- Los códigos IATA y las coordenadas de [OurAirports](https://ourairports.com/data/) representan los extremos cartográficos de los pares de ciudades de la AFAC. «MÉXICO» corresponde al AICM y «SANTA LUCÍA» al AIFA. Las líneas son geodésicas entre los aeropuertos de referencia. Los límites son de [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/).
- El conteo mide pasajeros por tramo. Una persona que hizo un viaje de ida y vuelta aporta dos registros.

## Reproducción

Instala las dependencias con `python -m pip install -r requirements.txt` y ejecuta `python scripts/build.py`. El GeoPackage contiene rutas, aeropuertos y límites. El CSV compara los pasajeros y vuelos de cada ruta para octubre de ambos años. El paquete incluye los insumos y el cuaderno de Colab.
