# Día 13/30 · México se muda

Migración entre entidades entre octubre de 2020 y octubre de 2025. Las flechas representan los ocho flujos dirigidos con mayores estimaciones puntuales. Su grosor aumenta con el número de personas. El color de cada entidad indica el saldo de llegadas menos salidas. El recuadro desglosa los tres mayores flujos en cada dirección para Sonora.

## Datos y método

Se usó la hoja 06 del tabulado de Migración de la Encuesta Intercensal 2025. La entidad anterior es el origen y la entidad de residencia actual es el destino. Se conservaron los 992 pares dirigidos entre entidades distintas y las estimaciones de precisión publicadas. La población de referencia es la de 5 años y más residente en viviendas particulares habitadas en 2025. La comparación describe dónde vivían las personas en las dos fechas de referencia. No observa las mudanzas intermedias, retornos a la misma entidad ni recorridos físicos.

Se validaron las llegadas, salidas y saldos de cada entidad contra la hoja 12. El total de los pares coincide con los 3,579,730 movimientos interestatales estimados en ambos cuadros. Los intervalos de confianza de las estimaciones se incluyen en las tablas. Los puestos se basan en estimaciones puntuales.

El GeoPackage usa EPSG:6372. La capa de flujos enlaza puntos interiores de cada entidad. Las curvas del cartel son esquemáticas. Los 992 pares están disponibles en el GeoPackage y el CSV. La columna visible_mapa identifica las ocho flechas del cartel.

## Fuentes

- INEGI, Encuesta Intercensal 2025, tabulados de Migración, hojas 06 y 12, publicados el 22 de septiembre de 2026. [Programa y tabulados](https://www.inegi.org.mx/programas/eic/2025/#tabulados) · [Excel fuente](https://www.inegi.org.mx/contenidos/programas/eic/2025/tabulados/eic2025_migracion.xlsx)
- INEGI, Marco Geoestadístico Integrado 2025, capa estatal 00ent. [Ficha oficial](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163061)
- Los insumos se reutilizan con atribución al INEGI conforme a sus términos. [Términos de uso](https://www.inegi.org.mx/inegi/terminos.html)

## Archivos

- [Mapa PNG 1080 × 1350](maps/dia-13-mexico-se-muda.png) · [SVG](maps/dia-13-mexico-se-muda.svg)
- [GeoPackage con flujos y saldos](data/processed/mexico-se-muda.gpkg) · [CSV de flujos](data/processed/flujos-interestatales.csv) · [CSV de llegadas, salidas y saldos](data/processed/saldo-estatal.csv)
- [Tabulado fuente](data/source/eic2025_migracion.xlsx) · [Límites estatales](data/source/marco-2025-entidades.zip) · [Auditoría](data/processed/auditoria.json)
- [Paquete ZIP](resultados-dia-13.zip) · [Cuaderno Colab](Dia_13_Colab.ipynb) · [Script](scripts/build.py)

## Reproducir el mapa con otra entidad

Desde la carpeta del Día 13:

```sh
python -m pip install -r requirements.txt
python scripts/build.py --estado 14
```

La clave 14 corresponde a Jalisco y genera dia-13-mexico-se-muda-14.png y su SVG. La clave 26 es Sonora y se usa por defecto. El mapa nacional y las tablas de los 992 flujos se calculan con la misma base en ambos casos. Consulta las claves en la columna CVE_ENT de saldo-estatal.csv.

En Colab, sube resultados-dia-13.zip y modifica la variable ESTADO de la última celda.
