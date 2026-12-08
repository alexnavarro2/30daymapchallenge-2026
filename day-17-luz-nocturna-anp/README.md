# Día 17 · ¿Dónde termina el resplandor?

Radiancia nocturna en las áreas naturales protegidas federales de México. El mapa nacional muestra los 232 polígonos de la CONANP y amplía dos ejemplos, Cumbres de Monterrey y El Pinacate.

## Fuentes

- **VIIRS 2025.** Se usó el compuesto anual VNL V2.2 `average_masked` producido por el Earth Observation Group, Payne Institute for Public Policy, Colorado School of Mines. Se recortó la copia COG de data-geo sin cambiar la cuadrícula nativa de 15 segundos de arco ni las unidades de nW/cm²/sr. Los metadatos del GeoTIFF identifican el archivo original `VNL_npp_2025_global_vcmslcfg_v2_c202604011200.average_masked.dat.tif`. [Producto EOG](https://eogdata.mines.edu/products/vnl/) · [COG original](https://data-geo.baobabtech.app/vnl/v22/2025/average_masked.tif) · [Licencia CC BY 4.0](https://eogdata.mines.edu/files/EOG_products_CC_License.pdf) · [Elvidge et al., 2021](https://doi.org/10.3390/rs13050922)
- **Áreas protegidas.** CONANP, 232 áreas naturales protegidas federales, edición de junio de 2026. [Portal oficial](https://sig.conanp.gob.mx/snd/shape) · [ZIP original](https://sig.conanp.gob.mx/storage/descargas/files/shape/232-ANP_ITRF08_19162026.zip) · [Publicación de datos abiertos de CONANP](https://www.datos.gob.mx/dataset/informacion_monitoreo_evaluacion_para_conservacion/resource/22d1e908-3f8f-4cbb-987b-587b14cedb25)
- **Máscara terrestre y límites estatales.** INEGI, Marco Geoestadístico 2025. [Producto](https://www.inegi.org.mx/temas/mg/) · [Términos de libre uso](https://www.inegi.org.mx/inegi/terminos.html)

## Método

Se intersectó cada polígono federal con la unión de las 32 áreas geoestadísticas estatales de INEGI para delimitar la porción terrestre. Se incluyeron celdas por su centro y se ponderaron por el coseno de su latitud como aproximación al área. Se calculó la radiancia media y la fracción con señal usando los valores positivos de `average_masked`. La fracción sin señal corresponde a celdas con valor cero según la máscara de fondo de EOG. Esta medida se refiere a la radiancia del compuesto vista desde el satélite. El brillo del cielo observado desde el suelo requiere otra medición.

Las ANP sin celdas terrestres válidas conservan valores vacíos. Los porcentajes del mapa usan la cuadrícula nativa. El panel nacional reduce el raster para visualización y atenúa la radiancia fuera de la máscara terrestre mexicana, y los tres paneles comparten una escala logarítmica aproximada de 0.08 a 50 nW/cm²/sr. El mapa cruza el compuesto de 2025 con los límites disponibles de junio de 2026.

## Archivos y reproducción

El ZIP incluye el GeoTIFF recortado, las capas originales de CONANP e INEGI, el GeoPackage con indicadores, el CSV por área, el mapa PNG de 1080 × 1350, el SVG con imágenes ráster incrustadas, el código y el cuaderno para Google Colab.

En Colab abre `dia-17-colab.ipynb` y sube `dia-17-paquete.zip` cuando se solicite. Para reproducción local, extrae el paquete, instala `python -m pip install -r requirements.txt` y ejecuta `python scripts/build.py`. Para generar el recorte desde el COG global, usa `python scripts/build.py --global-raster ruta/al/archivo.tif`.
